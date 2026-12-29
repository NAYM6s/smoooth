import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))

from routing import clash_providers, clash_rules, module_rules, native_rules
from settings import CONFIG_NAME, REPO_CDN
from sources import read_sources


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
        priority = ["局域网", "IP检测", "Google Gemini", "Broker", "香港银行", "币圈专用",
                    "广告拦截", "应用净化", "软件分流", "OpenAI", "Claude", "AI平台",
                    "Telegram", "国内媒体", "China Max"]
        for rules in routes:
            targets = [r.split(",")[2] for r in rules[:-1]]
            self.assertEqual(targets[0], "局域网")
            self.assertLess(targets.index("China Max"), targets.index("IP检测"))
            positions = [targets.index(group) for group in priority[:-1]]
            positions.append(len(targets) - 1 - targets[::-1].index("China Max"))
            self.assertEqual(positions, sorted(positions))
            self.assertEqual(rules[-2], "GEOIP,CN,China Max,no-resolve")
            self.assertIn("DOMAIN,notebooklm.google.com,Google Gemini", rules)
            self.assertFalse(any(r.startswith("DOMAIN-KEYWORD,antigravity,") for r in rules))
        self.assertEqual(routes[0][-1], "MATCH,漏网之鱼")
        self.assertEqual(routes[1][-1], "FINAL,漏网之鱼,dns-failed")
        self.assertEqual(routes[2][-1], "FINAL,漏网之鱼")

    def test_domestic_controls_and_ai_sources(self):
        src = read_sources()
        for name in ("OpenAI", "Claude", "Gemini"):
            self.assertIn(f"/rules/Clash/{name}.yaml", clash_providers()[name.lower()]["url"])
            self.assertTrue(all(row.startswith(("DOMAIN,", "DOMAIN-SUFFIX,")) for row in src[name]))
        for table in (clash_rules(src), *(native_rules(c, src).splitlines() for c in ("Surge", "Shadowrocket"))):
            ipcheck = next(i for i, row in enumerate(table) if ",IP检测" in row)
            for suffix in ("ip.cn", "ip138.com"):
                self.assertLess(table.index(f"DOMAIN-SUFFIX,{suffix},China Max"), ipcheck)
            self.assertNotIn("DOMAIN-KEYWORD,colab,Google Gemini", table)
            self.assertNotIn("DOMAIN-SUFFIX,sentry.io,OpenAI", table)
            self.assertIn("DOMAIN-SUFFIX,colab.research.google.com,Google Gemini", table)
            self.assertNotIn("DOMAIN-SUFFIX,online-metrix.net,国外媒体", table)

    def test_gemini_exact_host_precedes_generic_rules(self):
        exact = "DOMAIN,robinfrontend-pa.googleapis.com,Google Gemini"
        for rules in (clash_rules(), *(native_rules(c).splitlines() for c in ("Surge", "Shadowrocket"))):
            self.assertEqual(rules.count(exact), 1)
            self.assertFalse(any(r.startswith("DOMAIN-SUFFIX,googleapis.com,") for r in rules))
            for target in ("AI平台", "节点选择"):
                self.assertLess(rules.index(exact), next(i for i, r in enumerate(rules)
                                                         if r.startswith("RULE-SET,") and r.split(",")[2] == target))

    def test_narrow_overrides_between_ip_checks_and_finance(self):
        overrides = (
            "DOMAIN,daily-cloudcode-pa.googleapis.com,Google Gemini",
            "DOMAIN,aicode.googleapis.com,Google Gemini",
            "DOMAIN,jetski-webchannel.googleapis.com,Google Gemini",
            "DOMAIN,stitch.googleapis.com,Google Gemini",
            "DOMAIN,antigravity-pa.googleapis.com,Google Gemini",
            "DOMAIN,geminiweb-pa.clients.google.com,Google Gemini",
            "DOMAIN,geminiweb-pa.clients6.google.com,Google Gemini",
            "DOMAIN,notebooklm-pa.googleapis.com,Google Gemini",
            "DOMAIN,h-netflix.online-metrix.net,国外媒体",
            "DOMAIN,cache.agilebits.com,节点选择",
            "DOMAIN-SUFFIX,antigravity.google,Google Gemini",
            "DOMAIN,antigravity.googleapis.com,Google Gemini",
            "DOMAIN,gspe1-ssl.ls.apple.com,苹果服务",
            "DOMAIN-SUFFIX,crashlytics.com,节点选择",
            "DOMAIN,cdn.optimizely.com,节点选择",
            "DOMAIN-SUFFIX,bilibili.tv,国外媒体",
            "DOMAIN,upos-hz-mirrorakam.akamaized.net,节点选择",
        )
        for embedded in (None, {**read_sources(), "Software": ["DOMAIN,software.test"], "IPCheck": ["DOMAIN,ip.test"],
                                "HKBank": ["DOMAIN,bank.test"]}):
            for client in ("Clash", "Surge", "Shadowrocket"):
                with self.subTest(client=client, local=embedded is not None):
                    rules = (clash_rules(embedded) if client == "Clash"
                             else native_rules(client, embedded).splitlines())
                    ipcheck = max(i for i, r in enumerate(rules) if ",IP检测" in r)
                    broker = next(i for i, r in enumerate(rules) if ",Broker" in r)
                    for rule in overrides:
                        host = rule.split(",")[1]
                        self.assertEqual([r for r in rules if f",{host}," in r], [rule])
                        self.assertLess(ipcheck, rules.index(rule))
                        self.assertLess(rules.index(rule), broker)
                    for host in ("googleapis.com", "googleusercontent.com", "ls.apple.com", "apple.com",
                                 "optimizely.com", "akamaized.net", "bilibili.com", "agilebits.com"):
                        self.assertFalse(any(r.startswith(f"DOMAIN-SUFFIX,{host},") for r in rules))
                    self.assertFalse(any("storage.googleapis.com" in r for r in rules))

    def test_media_lists_precede_general_proxy_before_china_domain(self):
        for rules in (clash_rules(), *(native_rules(c).splitlines() for c in ("Surge", "Shadowrocket"))):
            targets = [r.split(",")[2] for r in rules if r.startswith("RULE-SET,")]
            priority = ["国外媒体", "国内媒体", "节点选择", "China Max"]
            positions = [targets.index(group) for group in priority]
            self.assertEqual(positions, sorted(positions))
            self.assertLess(rules.index("DOMAIN-SUFFIX,bilibili.tv,国外媒体"),
                            next(i for i, r in enumerate(rules) if ",国内媒体" in r))

    def test_shared_signaling_and_speech_are_scoped_to_gemini_on_mac(self):
        hosts = ("signaler-pa.googleapis.com", "speechs3proto2-pa.googleapis.com")
        path = "/Applications/Gemini.app/Contents/MacOS/Gemini"
        for embedded in (None, {**read_sources(), "Software": [], "IPCheck": [], "HKBank": []}):
            for rules, kind in ((clash_rules(embedded), "PROCESS-PATH"),
                                (native_rules("Surge", embedded).splitlines(), "PROCESS-NAME")):
                expected = [f"AND,((DOMAIN,{host}),({kind},{path})),Google Gemini" for host in hosts]
                scoped = [r for r in rules if path in r or any(host in r for host in hosts)]
                self.assertCountEqual(scoped, expected)
                ipcheck = max(i for i, r in enumerate(rules) if ",IP检测" in r)
                broker = next(i for i, r in enumerate(rules) if ",Broker" in r)
                for rule in expected:
                    self.assertLess(ipcheck, rules.index(rule))
                    self.assertLess(rules.index(rule), broker)
            shadow = native_rules("Shadowrocket", embedded)
            for host in hosts:
                self.assertNotIn(host, shadow)
            self.assertNotIn(path, shadow)

    def test_muse_priority_and_process_scope_in_both_distributions(self):
        path = "/Applications/Muse.app/Contents/MacOS/Muse"
        for embedded in (None, read_sources()):
            for client, rules in (("Clash", clash_rules(embedded)),
                                  ("Surge", native_rules("Surge", embedded).splitlines()),
                                  ("Shadowrocket", native_rules("Shadowrocket", embedded).splitlines())):
                with self.subTest(client=client, embedded=bool(embedded)):
                    expected = [f"DOMAIN,{host},Muse" for host in
                                ("hatch.metaaivm.com", "hatch-api.meta.ai", "api.meta.ai", "meta.graph.meta.com")]
                    if client != "Shadowrocket":
                        kind = "PROCESS-PATH" if client == "Clash" else "PROCESS-NAME"
                        expected.append(f"AND,((DOMAIN,graph.facebook.com),({kind},{path})),Muse")
                    self.assertEqual([r for r in rules if r.endswith(",Muse")], expected)
                    self.assertLess(max(i for i, r in enumerate(rules) if ",IP检测" in r), rules.index(expected[0]))
                    self.assertLess(rules.index(expected[-1]), next(i for i, r in enumerate(rules) if ",Broker" in r))
                    if client == "Shadowrocket":
                        self.assertFalse(any(path in r or "graph.facebook.com" in r for r in rules))

    def test_surge_deferred_lan_lookup(self):
        early, late = "RULE-SET,LAN,局域网,no-resolve", "RULE-SET,LAN,局域网"
        for embedded in (None, {**read_sources(), "Software": ["PROCESS-NAME,test"], "IPCheck": ["DOMAIN,check.test"],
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
            self.assertEqual(len(remote), 26 if client == "Surge" else 27)
            for rule in remote:
                self.assertTrue(rule.split(",")[1].endswith(".list"))
                self.assertEqual(rule.endswith(suffix), client == "Surge")
            local = [r for r in remote if r.startswith(f"RULE-SET,{REPO_CDN}/rules/")]
            self.assertEqual(local, [
                f"RULE-SET,{REPO_CDN}/rules/{client}/{name}.list,{group}"
                + (suffix if client == "Surge" else "")
                for name, group in (("IPCheck", "IP检测"), ("HKBank", "香港银行"), ("Software", "软件分流"),
                                    ("OpenAI", "OpenAI"), ("Claude", "Claude"), ("Gemini", "Google Gemini"))
            ])
            if client == "Surge":
                self.assertEqual(module_rules().splitlines(), local[:3])
        with self.assertRaises(ValueError):
            native_rules("Clash")
