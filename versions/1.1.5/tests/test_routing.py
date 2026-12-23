import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))

from routing import clash_providers, clash_rules, module_rules, native_rules
from settings import CONFIG_NAME, REPO_CDN


class RoutingTests(unittest.TestCase):
    def test_clash_provider_order_and_cache(self):
        providers = clash_providers()
        keys = [r.split(",")[1] for r in clash_rules() if r.startswith("RULE-SET,")]
        self.assertEqual(keys, list(providers))
        self.assertEqual(len(keys), 27)
        for key, provider in providers.items():
            with self.subTest(provider=key):
                ext = provider["url"].rsplit(".", 1)[1]
                self.assertEqual(provider["path"], f"./ruleset/{CONFIG_NAME}/{key}.{ext}")
                self.assertEqual(provider["format"], "text" if ext == "list" else ext)
                self.assertEqual(provider["interval"], 86400)
        self.assertEqual(
            {k: p["behavior"] for k, p in providers.items() if p["format"] == "mrs"},
            {"ipcheck": "domain", "crypto": "domain", "china-ip": "ipcidr"},
        )

    def test_route_priority_across_clients(self):
        routes = [clash_rules()] + [native_rules(c).splitlines() for c in ("Surge", "Shadowrocket")]
        priority = ["软件分流", "局域网", "IP检测", "Broker", "香港银行", "币圈专用", "广告拦截",
                    "OpenAI", "Claude", "Google Gemini", "AI平台", "Telegram", "国内媒体", "China Max"]
        for rules in routes:
            targets = [r.split(",")[2] for r in rules[:-1]]
            positions = [targets.index(group) for group in priority]
            self.assertEqual(positions, sorted(positions))
            self.assertEqual(rules[-2], "GEOIP,CN,China Max,no-resolve")
            self.assertIn("DOMAIN,notebooklm.google.com,Google Gemini", rules)
            self.assertIn("DOMAIN-KEYWORD,antigravity,Claude", rules)
        self.assertEqual(routes[0][-1], "MATCH,漏网之鱼")
        self.assertEqual(routes[1][-1], "FINAL,漏网之鱼,dns-failed")
        self.assertEqual(routes[2][-1], "FINAL,漏网之鱼")

    def test_gemini_exact_host_precedes_generic_rules(self):
        exact = "DOMAIN,robinfrontend-pa.googleapis.com,Google Gemini"
        for rules in (clash_rules(), *(native_rules(c).splitlines() for c in ("Surge", "Shadowrocket"))):
            self.assertEqual(rules.count(exact), 1)
            self.assertFalse(any(r.startswith("DOMAIN-SUFFIX,googleapis.com,") for r in rules))
            for target in ("AI平台", "节点选择"):
                self.assertLess(rules.index(exact), next(i for i, r in enumerate(rules)
                                                         if r.split(",")[2] == target))

    def test_exact_overrides_precede_keywords_and_media_lists(self):
        gemini_hosts = ("daily-cloudcode-pa.googleapis.com", "aicode.googleapis.com",
                        "jetski-webchannel.googleapis.com", "antigravity.google",
                        "antigravity.googleapis.com")
        for embedded in (None, {"Software": [], "IPCheck": [], "HKBank": []}):
            for client in ("Clash", "Surge", "Shadowrocket"):
                with self.subTest(client=client, local=embedded is not None):
                    rules = (clash_rules(embedded) if client == "Clash"
                             else native_rules(client, embedded).splitlines())
                    keyword = rules.index("DOMAIN-KEYWORD,antigravity,Claude")
                    for host in gemini_hosts:
                        rule = f"DOMAIN,{host},Google Gemini"
                        self.assertEqual(rules.count(rule), 1)
                        self.assertLess(rules.index(rule), keyword)
                    apple = "DOMAIN,gspe1-ssl.ls.apple.com,苹果服务"
                    media = next(i for i, r in enumerate(rules)
                                 if r.startswith("RULE-SET,proxymedia,") or "/ProxyMedia.list," in r)
                    self.assertEqual(rules.count(apple), 1)
                    self.assertLess(rules.index(apple), media)
                    for host in ("googleapis.com", "googleusercontent.com", "ls.apple.com", "apple.com"):
                        self.assertFalse(any(r.startswith(f"DOMAIN-SUFFIX,{host},") for r in rules))
                    self.assertFalse(any("storage.googleapis.com" in r for r in rules))

    def test_shared_signaling_is_scoped_to_gemini_on_mac(self):
        host = "signaler-pa.googleapis.com"
        path = "/Applications/Gemini.app/Contents/MacOS/Gemini"
        for embedded in (None, {"Software": [], "IPCheck": [], "HKBank": []}):
            for rules, kind in ((clash_rules(embedded), "PROCESS-PATH"),
                                (native_rules("Surge", embedded).splitlines(), "PROCESS-NAME")):
                expected = f"AND,((DOMAIN,{host}),({kind},{path})),Google Gemini"
                self.assertEqual([r for r in rules if host in r or path in r], [expected])
                self.assertLess(rules.index(expected), next(i for i, r in enumerate(rules)
                                                            if r.split(",")[2] == "AI平台"))
            shadow = native_rules("Shadowrocket", embedded)
            self.assertNotIn(host, shadow)
            self.assertNotIn(path, shadow)

    def test_surge_deferred_lan_lookup(self):
        early, late = "RULE-SET,LAN,局域网,no-resolve", "RULE-SET,LAN,局域网"
        for embedded in (None, {"Software": ["PROCESS-NAME,test"], "IPCheck": ["DOMAIN,check.test"],
                                "HKBank": ["DOMAIN,bank.test"]}):
            rules = native_rules("Surge", embedded).splitlines()
            self.assertEqual([r for r in rules if r.startswith("RULE-SET,LAN,")], [early, late])
            self.assertLess(rules.index(early), next(i for i, r in enumerate(rules) if ",IP检测" in r))
            self.assertTrue(all(",no-resolve" in r for r in rules[:-3] if r.startswith("RULE-SET,")))
            self.assertEqual(rules[-3:], [late, "GEOIP,CN,China Max,no-resolve", "FINAL,漏网之鱼,dns-failed"])

    def test_native_rules_and_module(self):
        surge = native_rules("Surge").splitlines()
        shadowrocket = native_rules("Shadowrocket").splitlines()
        self.assertIn("RULE-SET,LAN,局域网", surge)
        self.assertNotIn("RULE-SET,LAN,局域网", shadowrocket)
        suffix = ",no-resolve,update-interval=86400"
        for rules, client in ((surge, "Surge"), (shadowrocket, "Shadowrocket")):
            remote = [r for r in rules if r.startswith("RULE-SET,https://")]
            self.assertEqual(len(remote), 27)
            for rule in remote:
                self.assertTrue(rule.split(",")[1].endswith(".list"))
                self.assertEqual(rule.endswith(suffix), client == "Surge")
            local = [r for r in remote if r.startswith(f"RULE-SET,{REPO_CDN}/rules/")]
            self.assertEqual(local, [
                f"RULE-SET,{REPO_CDN}/rules/{client}/{name}.list,{group}"
                + (suffix if client == "Surge" else "")
                for name, group in (("Software", "软件分流"), ("IPCheck", "IP检测"), ("HKBank", "香港银行"))
            ])
            if client == "Surge":
                self.assertEqual(module_rules().splitlines(), local)
        with self.assertRaises(ValueError):
            native_rules("Clash")
