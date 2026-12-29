"""Offline fixtures for the read-only Surge Mac CLI checks."""
import io
import sys
import unittest
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import check_surge as surge

SCOPED_HOSTS = ("signaler-pa.googleapis.com", "speechs3proto2-pa.googleapis.com")


class SurgeRuntimeTests(unittest.TestCase):
    def setUp(self):
        self.groups = {
            name: {"name": name, "selected": "private-node", "options": [{"name": "private-node", "enabled": True}]}
            for name in surge.GROUPS
        }
        for name in surge.APP_ICONS:
            self.groups[name].update(selected=surge.US,
                                     options=[{"name": n, "enabled": True} for n in surge.APP_ORDER])
        self.resources = [{"type": "ruleset", "ready": True} for _ in range(26)]
        self.resources.append({"type": "policy-group", "ready": True})
        self.responses = {
            ("status",): {"profile": "Smoooth-private-name", "mode": "rule"},
            ("external-resource", "list"): {"defines": self.resources},
            ("policy-group", "list"): {"groups": list(self.groups.values())},
        }
        for host, target in surge.PROBES.items():
            policy = "DIRECT" if target in {"局域网", "China Max"} else "private-node"
            self.responses["rule", "explain", host] = {
                "steps": [{"group": target, "selected": policy}], "notes": [], "final": policy,
            }

        self.responses["rule", "explain", "www.ecolab.com"] = {"steps": [{"group": "漏网之鱼"}]}
        for host in SCOPED_HOSTS:
            for path, group in (("/Applications/Gemini.app/Contents/MacOS/Gemini", "Google Gemini"),
                                ("/usr/bin/curl", surge.SELECT)):
                self.responses["rule", "explain", host, "process-path=" + path] = {
                    "steps": [{"group": group, "selected": "private-node"}], "notes": [], "final": "private-node",
                }

        for path, group in (("/Applications/Muse.app/Contents/MacOS/Muse", "Muse"),
                            ("/usr/bin/curl", surge.SELECT)):
            self.responses["rule", "explain", "graph.facebook.com", "process-path=" + path] = {
                "steps": [{"group": group, "selected": "private-node"}], "notes": [], "final": "private-node",
            }

    def verify(self, expected):
        with redirect_stdout(io.StringIO()) as output:
            result = surge.check(lambda *args: self.responses[args])
        text = output.getvalue()
        self.assertNotIn("private", text)
        self.assertEqual(result, expected, text)
        return text

    def test_ready(self):
        output = self.verify(0)
        self.assertNotIn("[WARN]", output)
        self.assertIn("[OK] 规则集就绪 26/26，预期 26", output)
        self.assertIn("[OK] 订阅就绪 1/1，预期 1", output)
        self.assertEqual(output.count(" 首跳"), 50)

    def assert_first_hops(self, cases):
        for host, expected, conflicting in cases:
            with self.subTest(host=host):
                probe = self.responses["rule", "explain", host]
                # Changing only the first hop must fail even when the node is the same.
                with patch.dict(probe["steps"][0], group=conflicting):
                    self.assertIn(f"[FAIL] {host} 首跳应为 {expected}", self.verify(1))

    def test_muse_first_hops_and_shared_host_control(self):
        self.assert_first_hops([
            ("hatch.metaaivm.com", "Muse", surge.SELECT),
            ("hatch-api.meta.ai", "Muse", "AI平台"),
            ("api.meta.ai", "Muse", "AI平台"),
            ("meta.graph.meta.com", "Muse", surge.SELECT),
        ])
        for path, wrong in (("/Applications/Muse.app/Contents/MacOS/Muse", surge.SELECT),
                            ("/usr/bin/curl", "Muse")):
            result = self.responses["rule", "explain", "graph.facebook.com", "process-path=" + path]
            with patch.dict(result["steps"][0], group=wrong):
                self.assertIn("[FAIL] graph.facebook.com", self.verify(1))

    def test_gemini_precedes_broad_keywords(self):
        self.assert_first_hops([
            ("daily-cloudcode-pa.googleapis.com", "Google Gemini", surge.SELECT),
            ("aicode.googleapis.com", "Google Gemini", surge.SELECT),
            ("jetski-webchannel.googleapis.com", "Google Gemini", surge.SELECT),
            ("antigravity.google", "Google Gemini", "Claude"),
            ("www.antigravity.google", "Google Gemini", "Claude"),
            ("antigravity.googleapis.com", "Google Gemini", "Claude"),
        ])

    def test_new_overrides_and_domestic_controls(self):
        self.assert_first_hops([
            ("h-netflix.online-metrix.net", "国外媒体", "香港银行"),
            ("geminiweb-pa.clients6.google.com", "Google Gemini", "AI平台"),
            ("packages.microsoft.com", "软件分流", "微软服务"),
            ("officecdn.microsoft.com", "微软服务", "软件分流"),
            ("ip138.com", "China Max", "节点选择"),
        ])
        with patch.dict(self.responses["rule", "explain", "ip.cn"], final="other"):
            self.assertIn("ip.cn China Max直连", self.verify(1))
        with patch.dict(self.responses["rule", "explain", "www.ecolab.com"]["steps"][0], group="Google Gemini"):
            self.assertIn("[FAIL] www.ecolab.com", self.verify(1))

    def test_stitch_and_1password_cache_leave_their_previous_groups(self):
        self.assert_first_hops([
            ("stitch.googleapis.com", "Google Gemini", surge.SELECT),
            ("cache.agilebits.com", surge.SELECT, "漏网之鱼"),
        ])

    def test_apple_location_tv_and_downloads_stay_separate(self):
        self.assert_first_hops([
            ("gspe1-ssl.ls.apple.com", "苹果服务", "国外媒体"),
            ("www.icloud.com", "苹果服务", "国外媒体"),
            ("swcdn.apple.com", "软件分流", "苹果服务"),
            ("tv.apple.com", "国外媒体", "苹果服务"),
            ("np-edge.itunes.apple.com", "国外媒体", "苹果服务"),
            ("play-edge.itunes.apple.com", "国外媒体", "苹果服务"),
        ])

    def test_media_routes_respect_specific_exceptions(self):
        self.assert_first_hops([
            ("music.youtube.com", "油管视频", "国外媒体"),
            ("bilibili.tv", "国外媒体", surge.SELECT),
            ("www.bilibili.com", "国内媒体", surge.SELECT),
            ("upos-hz-mirrorakam.akamaized.net", surge.SELECT, "国内媒体"),
        ])

    def test_shared_services_do_not_inherit_bank_policy(self):
        self.assert_first_hops([
            ("www.hsbc.com.hk", "香港银行", surge.SELECT),
            ("firebase-settings.crashlytics.com", surge.SELECT, "香港银行"),
            ("cdn.optimizely.com", surge.SELECT, "香港银行"),
        ])

    def test_signaling_and_speech_depend_on_process_even_with_same_exit(self):
        output = self.verify(0)
        path = "process-path=/Applications/Gemini.app/Contents/MacOS/Gemini"
        for host in SCOPED_HOSTS:
            with self.subTest(host=host):
                app = self.responses["rule", "explain", host, path]
                control = self.responses["rule", "explain", host, "process-path=/usr/bin/curl"]
                self.assertIn(f"[OK] {host} (Gemini)", output)
                self.assertIn(f"[OK] {host} (curl)", output)
                with patch.dict(app["steps"][0], group=surge.SELECT):
                    self.assertIn(f"[FAIL] {host} (Gemini)", self.verify(1))
                with patch.dict(control["steps"][0], group="Google Gemini"):
                    self.assertIn(f"[FAIL] {host} (curl)", self.verify(1))
                with patch.dict(control["steps"][0], group="漏网之鱼"):
                    self.verify(0)
                with patch.dict(control, steps=[]):
                    self.assertIn(f"[FAIL] {host} (curl)", self.verify(1))

    def test_app_order_is_checked_independently_of_manual_selection(self):
        self.groups["IP检测"]["selected"] = surge.UK
        self.assertIn("20/20", self.verify(0))
        self.groups["IP检测"]["options"].reverse()
        self.groups["软件分流"]["options"].insert(0, {"name": "DIRECT", "enabled": True})
        self.groups["国外媒体"]["options"].append({"name": surge.OTHER, "enabled": True})
        output = self.verify(1)
        self.assertIn("17/20", output)
        self.assertIn("国外媒体、软件分流、IP检测", output)

    def test_renamed_profile_must_have_core_selectors(self):
        self.responses[("status",)]["profile"] = "private-copy"
        self.verify(0)
        self.responses[("policy-group", "list")]["groups"] = []
        self.assertIn("未识别", self.verify(1))

    def test_mode_and_missing_subscription(self):
        self.responses[("status",)]["mode"] = "global"
        self.resources.pop()
        output = self.verify(1)
        self.assertIn("[FAIL] Smoooth 规则模式", output)
        self.assertIn("[FAIL] 订阅就绪 0/0", output)

    def test_legacy_separate_download_ruleset_fails_even_if_all_ready(self):
        self.resources.append({"type": "ruleset", "ready": True, "url": "private-resource"})
        output = self.verify(1)
        self.assertIn("[FAIL] 规则集就绪 27/27，预期 26", output)
        self.assertIn("Download.list", output)

    def test_missing_ruleset_fails_even_if_all_remaining_are_ready(self):
        self.resources.pop(0)
        self.assertIn("[FAIL] 规则集就绪 25/25，预期 26", self.verify(1))

    def test_incomplete_ruleset_fails_with_expected_count(self):
        self.resources[0].update(ready=False, url="private-resource")
        self.assertIn("[FAIL] 规则集就绪 25/26，预期 26", self.verify(1))

    def test_empty_region_warns_until_selected(self):
        self.groups[surge.OTHER]["options"] = []
        self.assertIn("[WARN] " + surge.OTHER, self.verify(0))
        self.groups[surge.SELECT].update(selected=surge.OTHER, options=[{"name": surge.OTHER, "enabled": True}])
        self.assertIn("[FAIL] " + surge.OTHER, self.verify(1))

    def test_empty_uk_warns_until_selected(self):
        self.groups[surge.UK]["options"] = []
        self.assertIn("[WARN] " + surge.UK, self.verify(0))
        self.groups["IP检测"]["selected"] = surge.UK
        self.assertIn("[FAIL] " + surge.UK, self.verify(1))

    def test_empty_core_group_and_disabled_selection(self):
        self.groups[surge.AUTO]["options"] = []
        self.groups[surge.MANUAL]["options"][0]["enabled"] = False
        output = self.verify(1)
        self.assertIn("[FAIL] " + surge.AUTO, output)
        self.assertIn("[FAIL] " + surge.MANUAL, output)

    def test_old_rules(self):
        probe = self.responses["rule", "explain", "robinfrontend-pa.googleapis.com"]
        probe["steps"][0]["group"] = surge.SELECT
        probe["notes"] = ["Rule evaluating requires DNS lookup for rule: RULE-SET LAN"]
        output = self.verify(1)
        self.assertIn("首跳应为 Google Gemini", output)
        self.assertIn("提前触发 LAN 解析", output)

    def test_direct_selection_and_fallback(self):
        probe = self.responses["rule", "explain", "browserleaks.com"]
        probe["final"] = "DIRECT"
        self.assertIn("意外回退直连", self.verify(1))
        probe["steps"][0]["selected"] = "DIRECT"
        self.assertIn("已选择直连", self.verify(0))

    def test_cli_error_stays_private(self):
        with patch("check_surge.subprocess.run", side_effect=OSError("private")) as run:
            with redirect_stderr(io.StringIO()) as error:
                self.assertEqual(surge.main(["--cli", "/test/surge cli"]), 2)
        self.assertEqual(run.call_args.args[0], ["/test/surge cli", "--raw", "status"])
        self.assertNotIn("private", error.getvalue())
