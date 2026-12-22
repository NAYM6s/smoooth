"""Regression checks against in-memory mutations of generated native profiles."""
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

from groups import clash_groups
from native_checks import validate_native
from settings import CONFIG_NAME

SURGE = f"Surge/{CONFIG_NAME}"
FULL = SURGE + ".conf"
LOCAL = SURGE + "-Local.conf"
REMOTE = SURGE + "-Routing.dconf"
MODULE = SURGE + "-Rules.sgmodule"
SHADOW = f"Shadowrocket/{CONFIG_NAME}.conf"


class NativeChecksTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.files = {key: (ROOT / key).read_text(encoding="utf-8")
                     for key in (FULL, LOCAL, REMOTE, MODULE, SHADOW)}
        cls.names = [g["name"] for g in clash_groups() if not g.get("hidden")]

    def rejected(self, key, before, after, reason):
        self.assertIn(before, self.files[key])
        changed = self.files[key].replace(before, after, 1)
        with self.assertRaisesRegex(ValueError, reason):
            validate_native({**self.files, key: changed}, self.names)

    def test_real_headers_only(self):
        comment = "# [General] [Proxy Group] [Rule] [MITM]\n"
        files = {**self.files, FULL: comment + self.files[FULL]}
        validate_native(files, self.names)
        broken = files[FULL].replace("DOMAIN-KEYWORD,openai,OpenAI", "DOMAIN-KEYWORD,openai,missing")
        with self.assertRaisesRegex(ValueError, "unknown target"):
            validate_native({**files, FULL: broken}, self.names)
        self.rejected(FULL, "\n[Rule]\n", "\n[Rule]\n[Rule]\n", "duplicate")

    def test_native_invariants(self):
        for case in (
            (SHADOW, "#proxy,", ",", "proxied DoH"),
            (SHADOW, "prefer-ipv6 = false", "prefer-ipv6 = true", "prefer-ipv6"),
            (SHADOW, "policy-select-name=自动选择", "policy-select-name=DIRECT", "default"),
            (SHADOW, "policy-regex-filter=(?i)", "policy-regex-filter=(?i)(", "invalid regex"),
            (SHADOW, "Software.list", "Software.yaml", "forbidden"),
            (FULL, "ipv6-vif = disabled", "ipv6-vif = auto", "ipv6-vif"),
            (FULL, "behaviour = REJECT", "behaviour = DIRECT", "udp-policy"),
            (FULL, "hidden=true", "hidden=false", "placeholder"),
            (FULL, "RULE-SET,LAN,局域网,no-resolve", "RULE-SET,LAN,局域网", "defer DNS"),
            (FULL, "RULE-SET,LAN,局域网\n", "", "defer DNS"),
            (FULL, "robinfrontend-pa.googleapis.com,Google Gemini",
             "robinfrontend-pa.googleapis.com,节点选择", "Gemini API"),
            (FULL, "enable = false", "enable = true", "MITM"),
            (FULL, "香港银行 = select, DIRECT", "香港银行 = select, 节点选择", "first choice"),
            (FULL, "Google Gemini = select, 🇺🇲 美国节点, 🇭🇰 香港节点",
             "Google Gemini = select, 🇭🇰 香港节点, 🇺🇲 美国节点", "first choice"),
            (REMOTE, "GEOIP,CN,China Max", "GEOIP,CN,REJECT", "differs"),
            (MODULE, "HKBank.list,香港银行", "HKBank.list,REJECT", "custom rules"),
        ):
            with self.subTest(case=case):
                self.rejected(*case)

    def test_social_and_media_defaults_cannot_revert_to_main_selector(self):
        for name in ("Telegram", "Twitter", "Whatsapp", "油管视频", "国外媒体", "谷歌FCM"):
            with self.subTest(group=name):
                self.rejected(FULL, f"{name} = select, 🇺🇲 美国节点", f"{name} = select, 节点选择",
                              "first choice")

    def test_four_includes_must_be_in_the_right_sections(self):
        # Keep all four URL occurrences, but move General's include to Host.
        url = next(s for s in self.files[LOCAL].splitlines() if s.startswith("#!include"))
        changed = self.files[LOCAL].replace(url, "", 1).replace("\n[Host]\n", f"\n[Host]\n{url}\n")
        self.assertEqual(changed.count(url), 4)
        with self.assertRaisesRegex(ValueError, "includes"):
            validate_native({**self.files, LOCAL: changed}, self.names)
