"""Release and local FlClash overrides must agree with the shared route table."""
import copy
from pathlib import Path
import re
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))

from check_conflicts import parse_provider
from checks import check_flclash_routes, run_flclash
from flclash_rules import MEDIA_URL, NEW_IQIYI, OLD_IQIYI, media_rules
from render import local_profiles, render
from routing import ACL
from serialization import load_yaml
from settings import STABLE, VERSIONED
from sources import read_sources


class FlClashRulesTests(unittest.TestCase):
    def test_http_dependencies_and_payloads(self):
        for layout, local in ((STABLE, False), (VERSIONED, False), (VERSIONED, True)):
            with self.subTest(layout=layout.name, local=local):
                files = local_profiles() if local else render(layout)
                clash = load_yaml(files[f"Clash/{layout.name}.yml"])
                fl = run_flclash(files[f"FlClash/{layout.name}.js"])
                check_flclash_routes(clash, fl, local)
                original, revised = clash["rule-providers"], fl["rule-providers"]
                self.assertEqual(original["chinamedia"]["url"], MEDIA_URL)
                self.assertEqual(len(original), 21 if local else 27)
                inline = {k: p["payload"] for k, p in revised.items() if p["type"] == "inline"}
                self.assertEqual(inline.pop("chinamedia"), media_rules())
                self.assertEqual(len(inline), 0 if local else 6)
                if not local:
                    for name, rows in read_sources().items():
                        self.assertEqual(inline["ipcheck-custom" if name == "IPCheck" else name.lower()], rows)
                http = {k: p for k, p in revised.items() if p["type"] == "http"}
                self.assertEqual(len(http), 20)
                for key, spec in http.items():
                    self.assertEqual(spec, original[key])
                    self.assertFalse(spec["url"].startswith(STABLE.cdn + "/"))

    def test_rejects_drift_and_unexpected_route_changes(self):
        files = render()
        clash = load_yaml(files[f"Clash/{VERSIONED.name}.yml"])
        original = run_flclash(files[f"FlClash/{VERSIONED.name}.js"])
        for key in ("gemini", "chinamedia", "gfw"):
            fl = copy.deepcopy(original)
            fl["rule-providers"][key]["url"] = "https://example.org/bad.yaml"
            with self.assertRaisesRegex(ValueError, key):
                check_flclash_routes(clash, fl)
        original["rules"].reverse()
        with self.assertRaisesRegex(ValueError, "routing"):
            check_flclash_routes(clash, original)

    def test_reviewed_media_matches_and_character_class(self):
        rows = media_rules()
        self.assertEqual(len(rows), 39)
        self.assertEqual(sum(row.startswith("IP-CIDR,") for row in rows), 7)
        pattern = re.compile(NEW_IQIYI.split(",", 1)[1])
        for scheme, host in (("http", "intl"), ("https", "intel-cache.video"), ("https", "int_01")):
            self.assertTrue(pattern.match(f"{scheme}://{host}.iqiyi.com/watch"))
        for url in ("https://example.com/intl.iqiyi.com", "https://int/foo.iqiyi.com", "https://www.iqiyi.com"):
            self.assertFalse(pattern.match(url))

    def test_upstream_sync_accepts_only_reviewed_difference(self):
        current = "\n".join(media_rules())
        old = current.replace(NEW_IQIYI, OLD_IQIYI)
        self.assertNotEqual(current, old)
        self.assertEqual(len(parse_provider(MEDIA_URL, old)), 31)
        self.assertEqual(parse_provider(MEDIA_URL, current), parse_provider(MEDIA_URL, old))
        for changed in (old + "\nDOMAIN,new.example", old.replace("23.40.241.251", "23.40.241.250"),
                        old.replace(OLD_IQIYI, "URL-REGEX,["), "\n".join(reversed(old.splitlines()))):
            with self.assertRaisesRegex(ValueError, "ChinaMedia changed"):
                parse_provider(MEDIA_URL, changed)

    def test_remote_regexes_are_checked_in_daily_audit(self):
        for filename in ("Download", "ProxyMedia"):
            with self.assertRaisesRegex(ValueError, "invalid FlClash URL-REGEX"):
                parse_provider(f"{ACL}/{filename}.list", OLD_IQIYI)
