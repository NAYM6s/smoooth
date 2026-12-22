"""Cross-client policy and filter regression tests, independent of generated files."""

import re
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from groups import clash_groups, native_groups


def native_fields(client):
    return {
        name: body.split(", ")
        for name, body in (line.split(" = ", 1) for line in native_groups(client).splitlines())
    }


def native_pattern(fields):
    pattern = next(field for field in fields if field.startswith("policy-regex-filter="))
    return re.compile(pattern.partition("=")[2])


class GroupTests(unittest.TestCase):
    def setUp(self):
        self.clash = {group["name"]: group for group in clash_groups()}
        self.surge = native_fields("Surge")
        self.shadow = native_fields("Shadowrocket")

    def test_same_visible_order_and_options(self):
        visible = [name for name, data in self.clash.items() if not data.get("hidden")]
        self.assertEqual(len(visible), 33)
        self.assertEqual(list(self.surge), visible)
        self.assertEqual(list(self.shadow), visible)
        self.assertTrue(self.clash["DNS 自动选择"]["hidden"])
        for name in visible:
            data = self.clash[name]
            self.assertIn("icon-url=" + data["icon"], self.surge[name])
            for client in (self.surge, self.shadow):
                fields = client[name]
                self.assertEqual(fields[0], data["type"])
                if "tolerance" in data:
                    self.assertIn(f"tolerance={data['tolerance']}", fields)
                if "proxies" in data:
                    options = [s for s in fields[1:] if "=" not in s and s != "PROXY"]
                    self.assertEqual(options, data["proxies"], name)
                    self.assertIn("policy-select-name=" + options[0], self.shadow[name])

    def test_probe_intervals_preserve_other_clients_and_exit_preferences(self):
        fl = {group["name"]: group for group in clash_groups(flclash=True)}
        self.assertEqual(list(fl), list(self.clash))
        for name, group in self.clash.items():
            expected = group.copy()
            if group["type"] == "url-test":
                self.assertEqual(group["interval"], 300)
                expected["interval"] = 900 if group.get("hidden") else 600
                if not group.get("hidden"):
                    self.assertIn("interval=600", self.surge[name])
                    self.assertFalse(any(opt.startswith("url=") for opt in self.surge[name]))
                    self.assertIn("interval=300", self.shadow[name])
                    self.assertTrue(any(opt.startswith("url=") for opt in self.shadow[name]))
            self.assertEqual(fl[name], expected)

    def test_gemini_defaults_to_us_and_preserves_other_regions(self):
        gemini = "Google Gemini"
        expected = ["🇺🇲 美国节点", "🇹🇼 台湾节点", "🇯🇵 日本节点", "🇸🇬 狮城节点", "🇰🇷 韩国节点",
                    "节点选择", "手动切换", "🇭🇰 香港节点"]
        self.assertEqual(self.clash[gemini]["proxies"], expected)
        self.assertEqual(self.clash["币圈专用"]["proxies"][0], "🇹🇼 台湾节点")
        self.assertEqual(self.surge[gemini][1:1 + len(expected)], expected)
        self.assertIn("policy-select-name=" + expected[0], self.shadow[gemini])

    def test_shadowrocket_proxy_fallback(self):
        self.assertIn("PROXY", self.shadow["手动切换"])
        self.assertNotIn("PROXY", self.shadow["局域网"])
        self.assertEqual(self.shadow["漏网之鱼"][-3:], ["PROXY", "DIRECT", "policy-select-name=节点选择"])
        with self.assertRaises(ValueError):
            native_groups("Clash")

    def test_matching_consistency(self):
        samples = {
            "🇭🇰 香港节点": ("HKG", "港 [5.0x]", "Hong-Kong"),
            "🇺🇲 美国节点": ("US-Home [10.0][限速]", "西雅图", "波特兰", "🇺🇸"),
            "🇹🇼 台湾节点": ("Taipei", "新北", "台 02"),
            "🇸🇬 狮城节点": ("SGP", "新国", "Singapore"),
            "🇯🇵 日本节点": ("埼玉", "沪日", "Tokyo"),
            "🇰🇷 韩国节点": ("🇰🇷", "Korea", "首尔"),
            "🌍 其他地区": ("London", "德国", "AUS"),
        }
        dynamic = [name for name in self.surge if "proxies" not in self.clash[name]]
        native = {
            name: [native_pattern(client[name]) for client in (self.surge, self.shadow)]
            for name in dynamic
        }
        for name in dynamic:
            data = self.clash[name]
            for key in ("filter", "exclude-filter"):
                self.assertNotIn("(?!", data.get(key, ""))
        for region, aliases in {**samples, None: ("US 流量", "官网", "HK Subscription")}.items():
            for alias in aliases:
                with self.subTest(alias=alias):
                    selected = set()
                    for name in dynamic:
                        data = self.clash[name]
                        included = re.search(data.get("filter", ".*"), alias)
                        excluded = re.search(data["exclude-filter"], alias)
                        matched = bool(included and not excluded)
                        for pattern in native[name]:
                            self.assertEqual(bool(pattern.search(alias)), matched, name)
                        if matched:
                            selected.add(name)
                    self.assertEqual(selected.intersection(samples), {region} if region else set())
                    self.assertEqual("手动切换" in selected, bool(region))
                    self.assertEqual("自动选择" in selected, bool(region) and alias != "德国")

    def test_rendered_groups_are_independent(self):
        self.clash["节点选择"]["proxies"].clear()
        self.assertEqual(clash_groups()[0]["proxies"][0], "自动选择")
