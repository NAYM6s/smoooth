"""Offline checks for the optional Concord release gate."""
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import Mock, patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))

from check_flclash_core import CORE, VERSIONED, audit, compile_config, entries, private_core

OLD = r"URL-REGEX,^https?:\/\/int[\w-\.]+iqiyi\.com"
FIXED = r"URL-REGEX,^https?:\/\/int[\w.\-]+iqiyi\.com"
HTTP = {"type": "http", "format": "text", "url": "https://cdn.jsdelivr.net/gh/example/rules@main/data.list"}


class CoreTests(unittest.TestCase):
    def test_text_rows_preserve_positions_flags_and_regex(self):
        rows = entries("media", HTTP, {}, lambda url: "# Test\n\nIP-CIDR,192.0.2.0/24,no-resolve\n" + OLD)
        self.assertEqual(rows, [
            ("media:3", "IP-CIDR,192.0.2.0/24,REJECT,no-resolve"),
            ("media:4", OLD + ",REJECT"),
        ])

    def test_unpublished_rule_files_and_fallback_are_tested_locally(self):
        path = "rules/Clash/Software.yaml"
        provider = dict(HTTP, format="yaml", url=f"{VERSIONED.cdn}/{path}", payload=["DOMAIN,backup.test"])
        rows = entries("software", provider, {path: "payload:\n  - DOMAIN,example.test\n"}, None)
        self.assertEqual(rows, [("software:1", "DOMAIN,example.test,REJECT"),
                                ("software.payload:1", "DOMAIN,backup.test,REJECT")])

    def test_rejects_unknown_sources_and_empty_payloads(self):
        for provider in (dict(HTTP, url="https://example.com/rules.list"), {"type": "file"},
                         {"type": "inline", "payload": []}, {"type": "inline", "payload": ["# empty"]},
                         {"type": "inline", "payload": [42]}):
            with self.subTest(provider=provider), self.assertRaises(ValueError):
                entries("bad", provider, {}, None)

    def test_malformed_yaml_is_attributed_to_the_provider(self):
        with self.assertRaisesRegex(ValueError, "example: malformed YAML"):
            entries("example", dict(HTTP, format="yaml"), {}, lambda url: "payload: [")

    def test_audit_parses_inline_and_remote_rules_but_skips_binary_sources(self):
        config = {
            "proxies": [], "rules": ["MATCH,REJECT"],
            "rule-providers": {
                "first": dict(HTTP, behavior="classical"),
                "media": {"type": "inline", "behavior": "classical", "payload": [FIXED]},
                "binary": {"type": "http", "behavior": "domain", "format": "mrs"},
            },
        }
        with patch("check_flclash_core.render", return_value={f"FlClash/{VERSIONED.name}.js": ""}), \
                patch("check_flclash_core.run_flclash", return_value=config), \
                patch("check_flclash_core.private_core"), patch("builtins.print"), \
                patch("check_flclash_core.fetch", return_value="DOMAIN,example.org") as fetch, \
                patch("check_flclash_core.compile_config") as compile_mock:
            audit()
        fetch.assert_called_once_with(HTTP["url"])
        self.assertEqual(compile_mock.call_count, 2)
        self.assertEqual(compile_mock.call_args.args[1:], (
            {"rules": ["DOMAIN,example.org,REJECT", FIXED + ",REJECT"]}, ["first:1", "media.payload:1"],
        ))

    def test_native_diagnostic_maps_rule_index_to_original_source(self):
        reply = Mock(returncode=1, stdout=b'{"error":"rules[1] malformed"}')
        with patch("check_flclash_core.subprocess.run", return_value=reply):
            with self.assertRaisesRegex(ValueError, "media:41: rules"):
                compile_config(CORE, {}, ["bank:1", "media:41"])

    def test_private_copy_has_no_special_mode_bits(self):
        with TemporaryDirectory() as d:
            original = Path(d) / "sample"
            original.write_bytes(b"sample")
            with private_core(original) as path:
                self.assertNotEqual(path, original)
                self.assertEqual(path.stat().st_mode & 0o7777, 0o700)
            self.assertFalse(path.exists())

    @unittest.skipUnless(CORE.is_file(), "Local FlClash application is optional")
    def test_concord_rejects_old_iqiyi_class_and_accepts_fixed_form(self):
        with private_core(CORE) as exe:
            for row in (OLD, FIXED):
                items = entries("media", {"type": "inline", "payload": [row]}, {}, None)
                config = {"rules": [items[0][1]]}
                if row == OLD:
                    with self.assertRaisesRegex(ValueError, r"media\.payload:1: .*regex"):
                        compile_config(exe, config, [items[0][0]])
                else:
                    compile_config(exe, config, [items[0][0]])
