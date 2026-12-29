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
            (FULL, "香港银行 = select, 🇺🇲 美国节点", "香港银行 = select, 节点选择", "first choice"),
            (FULL, "Google Gemini = select, 🇺🇲 美国节点, 🇭🇰 香港节点",
             "Google Gemini = select, 🇭🇰 香港节点, 🇺🇲 美国节点", "first choice"),
            (REMOTE, "GEOIP,CN,China Max", "GEOIP,CN,REJECT", "differs"),
            (MODULE, "HKBank.list,香港银行", "HKBank.list,REJECT", "custom rules"),
        ):
            with self.subTest(case=case):
                self.rejected(*case)

    def test_gemini_signaling_and_speech_require_both_predicates(self):
        path = "/Applications/Gemini.app/Contents/MacOS/Gemini"
        for host in ("signaler-pa.googleapis.com", "speechs3proto2-pa.googleapis.com"):
            rule = f"AND,((DOMAIN,{host}),(PROCESS-NAME,{path})),Google Gemini"
            for change in ("", f"DOMAIN,{host},Google Gemini", rule.replace("AND,", "OR,"),
                           rule.replace("DOMAIN,", "DOMAIN-SUFFIX,"), rule.replace(path, "/usr/bin/curl"),
                           rule.replace("Gemini.app", "*.app"), rule.replace("Google Gemini", "Claude")):
                with self.subTest(host=host, change=change):
                    self.rejected(FULL, rule, change, "Gemini process scope")
            self.rejected(SHADOW, "[Rule]\n", "[Rule]\n" + rule + "\n", "Gemini process scope")

    def test_muse_requires_exact_hosts_and_process_scope(self):
        rule = "AND,((DOMAIN,graph.facebook.com),(PROCESS-NAME,/Applications/Muse.app/Contents/MacOS/Muse)),Muse"
        for change in ("", "DOMAIN,graph.facebook.com,Muse", rule.replace("Muse.app", "*.app"),
                       rule.replace("PROCESS-NAME", "PROCESS-PATH"), rule.replace("AND,", "OR,")):
            self.rejected(FULL, rule, change, "Muse process scope")
        self.rejected(SHADOW, "[Rule]\n", "[Rule]\n" + rule + "\n", "Muse process scope")
        for key in (FULL, SHADOW):
            self.rejected(key, "DOMAIN,hatch-api.meta.ai,Muse", "DOMAIN-SUFFIX,meta.ai,Muse", "priority rules")

    def test_priority_exceptions_cannot_be_broadened_or_reassigned(self):
        for key in (FULL, SHADOW):
            for before, after in (
                ("DOMAIN-SUFFIX,antigravity.google,", "DOMAIN,antigravity.google,"),
                ("DOMAIN,antigravity.googleapis.com,", "DOMAIN-SUFFIX,googleapis.com,"),
                ("DOMAIN,h-netflix.online-metrix.net,", "DOMAIN-SUFFIX,online-metrix.net,"),
                ("DOMAIN,geminiweb-pa.clients6.google.com,", "DOMAIN-SUFFIX,clients6.google.com,"),
                ("DOMAIN,stitch.googleapis.com,", "DOMAIN-SUFFIX,stitch.googleapis.com,"),
                ("stitch.googleapis.com,Google Gemini", "stitch.googleapis.com,节点选择"),
                ("DOMAIN,cache.agilebits.com,", "DOMAIN-SUFFIX,agilebits.com,"),
                ("cache.agilebits.com,节点选择", "cache.agilebits.com,漏网之鱼"),
                ("DOMAIN-KEYWORD,claude,Claude", "DOMAIN-KEYWORD,antigravity,Claude"),
                ("DOMAIN,gspe1-ssl.ls.apple.com,", "DOMAIN-SUFFIX,ls.apple.com,"),
                ("crashlytics.com,节点选择", "crashlytics.com,香港银行"),
                ("DOMAIN,cdn.optimizely.com,", "DOMAIN-SUFFIX,optimizely.com,"),
                ("bilibili.tv,国外媒体", "bilibili.tv,国内媒体"),
                ("DOMAIN,upos-hz-mirrorakam.akamaized.net,", "DOMAIN-SUFFIX,akamaized.net,"),
            ):
                with self.subTest(profile=key, before=before):
                    self.rejected(key, before, after, "priority rules")

    def test_china_media_cannot_move_behind_general_proxy(self):
        for key in (FULL, SHADOW):
            lines = self.files[key].splitlines()
            media = next(r for r in lines if "/ChinaMedia.list," in r)
            proxy = next(r for r in lines if "/ProxyGFWlist.list," in r)
            self.rejected(key, media + "\n" + proxy, proxy + "\n" + media, "ChinaMedia")

    def test_app_defaults_cannot_revert_to_main_selector(self):
        for name in ("Broker", "香港银行", "币圈专用", "国内媒体", "漏网之鱼",
                     "Telegram", "Twitter", "Whatsapp", "油管视频", "国外媒体", "谷歌FCM",
                     "微软服务", "苹果服务", "软件分流", "IP检测"):
            with self.subTest(group=name):
                self.rejected(FULL, f"{name} = select, 🇺🇲 美国节点", f"{name} = select, 节点选择",
                              "first choice")

    def test_app_extra_choices_rejected_even_when_default_is_us(self):
        for name, option in (("国外媒体", "节点选择"), ("谷歌FCM", "🌍 其他地区"),
                             ("软件分流", "DIRECT"), ("IP检测", "自动选择")):
            start = f"{name} = select, 🇺🇲 美国节点, "
            for profile in (FULL, SHADOW):
                with self.subTest(group=name, profile=profile):
                    self.rejected(profile, start, start + option + ", ", "incorrect app choices")

    def test_four_includes_must_be_in_the_right_sections(self):
        # Keep all four URL occurrences, but move General's include to Host.
        url = next(s for s in self.files[LOCAL].splitlines() if s.startswith("#!include"))
        changed = self.files[LOCAL].replace(url, "", 1).replace("\n[Host]\n", f"\n[Host]\n{url}\n")
        self.assertEqual(changed.count(url), 4)
        with self.assertRaisesRegex(ValueError, "includes"):
            validate_native({**self.files, LOCAL: changed}, self.names)
