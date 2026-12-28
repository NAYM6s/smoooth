"""Keep the reviewed Download snapshot scoped to Surge and in its original slot."""
from pathlib import Path
import sys
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))

from check_conflicts import parse_provider
from checks import run_flclash
from groups import clash_groups
from native_checks import validate_native
from render import local_profiles, render
from routing import DOWNLOAD_URL
from serialization import load_yaml
from settings import STABLE, VERSIONED
from surge_download import SNAPSHOT, download_rules


class SurgeDownloadTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.source = SNAPSHOT.read_text(encoding="utf-8")
        cls.original = [s for s in cls.source.splitlines() if s and not s.startswith("#")]
        cls.block = download_rules()

    def test_only_three_url_searches_change(self):
        self.assertEqual(len(self.block), 22)
        self.assertTrue(all(row.endswith(",软件分流") for row in self.block))
        rows = [row.rsplit(",", 1)[0] for row in self.block]
        changes = [(a, b) for a, b in zip(self.original, rows) if a != b]
        self.assertEqual(len(changes), 3)
        self.assertEqual(changes[0][1], changes[0][0].replace("(.+.|^)", "(..|^)"))
        self.assertEqual(changes[1][1], changes[1][0].replace("(.+.)?", "").removesuffix("(..+)?"))
        self.assertEqual(changes[2][1], changes[2][0].replace(r"(.+\.|^)", r"(.\.|^)"))
        self.assertTrue(all(a.startswith("URL-REGEX,") for a, _ in changes))

    def test_upstream_drift_is_checked_before_domain_only_comparison(self):
        expected = [("DOMAIN-SUFFIX", "smtp"), ("DOMAIN-KEYWORD", "aria2")]
        self.assertEqual(parse_provider(DOWNLOAD_URL, "\ufeff# header\n" + self.source), expected)
        for kind in ("URL-REGEX", "DOMAIN-KEYWORD", "PROCESS-NAME"):
            row = next(r for r in self.original if r.startswith(kind + ","))
            for change in (row + "x", "", row + "\n" + row):
                with self.subTest(kind=kind, change=change), self.assertRaisesRegex(ValueError, "Download.list"):
                    parse_provider(DOWNLOAD_URL, self.source.replace(row, change))
        with self.assertRaisesRegex(ValueError, "Download.list"):
            parse_provider(DOWNLOAD_URL, "\n".join(reversed(self.original)))

    def test_build_rejects_an_unreviewed_snapshot(self):
        for replacement in ("DOMAIN-SUFFIX,a,REJECT", "URL-REGEX,[", "RULE-SET,private",
                            self.original[1], "DOMAIN-KEYWORD,tracker"):
            key = self.original[0] if replacement != "DOMAIN-KEYWORD,tracker" else next(
                r for r in self.original if "(torrent|" in r)
            with self.subTest(row=replacement), patch("surge_download.SNAPSHOT") as snapshot:
                snapshot.read_text.return_value = self.source.replace(key, replacement)
                with self.assertRaisesRegex(ValueError, "Download.list"):
                    download_rules()

    def test_surge_only_and_same_slot_across_builds(self):
        for layout, local in ((STABLE, False), (VERSIONED, False), (VERSIONED, True)):
            files = local_profiles() if local else render(layout)
            name = layout.name
            base = f"Surge/{name}"
            clash = load_yaml(files[f"Clash/{name}.yml"])
            fl = run_flclash(files[f"FlClash/{name}.js"])
            for cfg in (clash, fl):
                self.assertEqual(cfg["rule-providers"]["download"]["url"], DOWNLOAD_URL)
            self.assertIn(f"RULE-SET,{DOWNLOAD_URL},软件分流", files[f"Shadowrocket/{name}.conf"])
            if not local:
                self.assertNotIn(DOWNLOAD_URL, files[f"{base}-Rules.sgmodule"])
            for ext in ((".conf",) if local else (".conf", "-Routing.dconf")):
                profile = files[base + ext]
                self.assertIn("CC BY-SA 4.0", profile)
                self.assertNotIn(DOWNLOAD_URL, profile)
                lines = profile.split("[Rule]\n")[1].splitlines()
                start = lines.index(self.block[0])
                stop = start + len(self.block)
                self.assertEqual(lines[start:stop], self.block)
                self.assertEqual(lines[start - 1].split(",")[2], "软件分流")
                self.assertEqual(lines[stop].split(",")[2], "OpenAI")
                self.assertEqual(sum(r.startswith("RULE-SET,https://") for r in lines), 20 if local else 26)

    def test_detect_tampering_even_when_detached_and_full_match(self):
        files = render()
        before = "\n".join(self.block)
        names = [g["name"] for g in clash_groups() if not g.get("hidden")]
        for after in (before.replace("(torrent|", "(.+.)?(torrent|"), before.replace("软件分流", "OpenAI", 1),
                      "\n".join(reversed(self.block)), before + "\n" + self.block[0], "",
                      before + f"\nRULE-SET,{DOWNLOAD_URL},软件分流,no-resolve,update-interval=86400"):
            changed = {k: v.replace(before, after) for k, v in files.items()}
            with self.assertRaisesRegex(ValueError, "Download.list"):
                validate_native(changed, names)
