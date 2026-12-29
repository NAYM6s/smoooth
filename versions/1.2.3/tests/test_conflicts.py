"""Offline checks for domain overlaps and first-match routing."""
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from check_conflicts import Domain, first_policy, overlaps, parse_provider


class ConflictTests(unittest.TestCase):
    def test_exact_duplicates_only_conflict_across_policies(self):
        a = Domain("DOMAIN", "x.example", "first", "A")
        b = Domain("DOMAIN", "x.example", "second", "A")
        c = Domain("DOMAIN", "x.example", "third", "B")
        self.assertCountEqual(overlaps([a, b, c]), [(a, c), (b, c)])

    def test_suffix_overlap_respects_labels_and_rule_order(self):
        tv = Domain("DOMAIN-SUFFIX", "tv.apple.com", "media", "国外媒体")
        apple = Domain("DOMAIN-SUFFIX", "apple.com", "apple", "苹果服务")
        host = Domain("DOMAIN", "play.tv.apple.com", "video", "国外媒体")
        other = Domain("DOMAIN", "pineapple.com", "other", "C")
        self.assertCountEqual(overlaps([tv, apple, host, other]), [(tv, apple), (apple, host)])
        self.assertEqual(first_policy([tv, apple], "TV.Apple.COM"), "国外媒体")
        self.assertEqual(first_policy([apple, tv], host.value), "苹果服务")
        self.assertIsNone(first_policy([apple], other.value))

    def test_keyword_can_shadow_an_exact_hostname_or_suffix(self):
        keyword = Domain("DOMAIN-KEYWORD", "antigravity", "legacy", "Claude")
        api = Domain("DOMAIN", "antigravity.googleapis.com", "api", "Google Gemini")
        site = Domain("DOMAIN-SUFFIX", "antigravity.google", "site", "Google Gemini")
        self.assertCountEqual(overlaps([keyword, api, site]), [(keyword, api), (keyword, site)])
        self.assertEqual(first_policy([keyword, site], "www.antigravity.google"), "Claude")
        self.assertEqual(first_policy([site, keyword], "www.antigravity.google"), "Google Gemini")

    def test_process_override_falls_through_for_other_apps(self):
        host = "signaler-pa.googleapis.com"
        path = "/Applications/Gemini.app/Contents/MacOS/Gemini"
        rules = [Domain("DOMAIN", host, "app", "Google Gemini", path),
                 Domain("DOMAIN-SUFFIX", "googleapis.com", "fallback", "节点选择")]
        self.assertEqual(first_policy(rules, host, path), "Google Gemini")
        self.assertEqual(first_policy(rules, host, "/usr/bin/curl"), "节点选择")
        self.assertEqual(first_policy(rules, host), "节点选择")
        self.assertEqual(first_policy(rules, "other.googleapis.com", path), "节点选择")

    def test_priority_rules_preserve_other_apps_and_shared_domains(self):
        from check_conflicts import CLIENTS, domain_rules
        from routing import GEMINI_PROCESS, priority_rules

        for client in CLIENTS:
            with self.subTest(client=client):
                rules = list(domain_rules(client, priority_rules(client), {}, {}))
                rules.append(Domain("DOMAIN-SUFFIX", "googleapis.com", "gfw", "节点选择"))
                self.assertEqual(first_policy(rules, "stitch.googleapis.com"), "Google Gemini")
                self.assertEqual(first_policy(rules, "storage.googleapis.com", GEMINI_PROCESS), "节点选择")
                self.assertEqual(first_policy(rules, "cache.agilebits.com"), "节点选择")
                self.assertIsNone(first_policy(rules, "other.agilebits.com"))
                for host in ("speechs3proto2-pa.googleapis.com", "signaler-pa.googleapis.com"):
                    wanted = "节点选择" if client == "Shadowrocket" else "Google Gemini"
                    self.assertEqual(first_policy(rules, host, GEMINI_PROCESS), wanted)
                    self.assertEqual(first_policy(rules, host, "/usr/bin/curl"), "节点选择")
                    self.assertEqual(first_policy(rules, host), "节点选择")

    def test_muse_exact_matches_and_shared_graph_endpoint(self):
        from check_conflicts import CLIENTS, domain_rules
        from routing import MUSE_PROCESS, priority_rules

        for client in CLIENTS:
            rules = list(domain_rules(client, priority_rules(client), {}, {}))
            rules.append(Domain("DOMAIN-SUFFIX", "facebook.com", "gfw", "节点选择"))
            for host in ("hatch.metaaivm.com", "hatch-api.meta.ai", "api.meta.ai", "meta.graph.meta.com"):
                self.assertEqual(first_policy(rules, host), "Muse")
                self.assertIsNone(first_policy(rules, "other." + host, MUSE_PROCESS))
            for host in ("www.meta.ai", "meta.com", "other.metaaivm.com", "muse.ai"):
                self.assertIsNone(first_policy(rules, host, MUSE_PROCESS))
            expected = "节点选择" if client == "Shadowrocket" else "Muse"
            self.assertEqual(first_policy(rules, "graph.facebook.com", MUSE_PROCESS), expected)
            for path in ("", "/usr/bin/curl", "/Applications/Other.app/Contents/MacOS/Muse"):
                self.assertEqual(first_policy(rules, "graph.facebook.com", path), "节点选择")
            self.assertEqual(first_policy(rules, "www.facebook.com", MUSE_PROCESS), "节点选择")

    def test_audit_rejects_modified_process_conditions(self):
        from check_conflicts import domain_rules
        from routing import GEMINI_SPEECH, process_rules

        rule = next(s for s, scope in process_rules("Surge").items() if scope.host == GEMINI_SPEECH)
        for client, invalid in (("Shadowrocket", rule), ("Clash", rule),
                                ("Surge", rule.replace("Gemini.app", "Other.app"))):
            with self.subTest(client=client), self.assertRaisesRegex(ValueError, "conditional domain"):
                list(domain_rules(client, [invalid], {}, {}))

    def test_classical_list_ignores_non_domain_rules(self):
        text = ("# Sample\nDOMAIN,cdn.example.org\nIP-CIDR,192.0.2.0/24,no-resolve\n"
                "PROCESS-NAME,Example\nDOMAIN-KEYWORD,stream\n")
        self.assertEqual(parse_provider("https://example.org/media.list", text),
                         [("DOMAIN", "cdn.example.org"), ("DOMAIN-KEYWORD", "stream")])

    def test_classical_yaml_payload(self):
        text = "payload:\n  - 'DOMAIN-SUFFIX,example.org'\n  - DOMAIN,cdn.example.net\n"
        self.assertEqual(parse_provider("https://example.org/media.yaml", text),
                         [("DOMAIN-SUFFIX", "example.org"), ("DOMAIN", "cdn.example.net")])

    def test_geosite_list(self):
        text = "cdn.example.net\n+.example.org\n"
        self.assertEqual(parse_provider("https://example.org/geosite/media.list", text),
                         [("DOMAIN", "cdn.example.net"), ("DOMAIN-SUFFIX", "example.org")])

    def test_empty_or_invalid_sources_cannot_pass_as_clean(self):
        for name, text in (("media.list", "# empty\n"), ("media.list", "<html>Unavailable</html>"),
                           ("media.yaml", "payload: []"), ("media.yaml", "error: unavailable")):
            with self.subTest(name=name, text=text), self.assertRaises(ValueError):
                parse_provider("https://example.org/" + name, text)

    def test_expected_services_are_not_exempt_from_changes(self):
        from check_conflicts import compare, snapshot

        youtube = Domain("DOMAIN-SUFFIX", "youtube.com", "youtube", "油管视频")
        video = Domain("DOMAIN-SUFFIX", "youtube.com", "proxymedia", "国外媒体")
        base, _ = snapshot({(youtube, video): {"Surge", "Clash"}})
        cases = [
            {(video, youtube): {"Surge", "Clash"}},
            {(youtube, video): {"Clash"}},
            {(youtube, Domain("DOMAIN", "music.youtube.com", "proxymedia", "国外媒体")): {"Surge", "Clash"}},
            {(youtube, Domain("DOMAIN-SUFFIX", "youtube.com", "proxymedia", "节点选择")): {"Surge", "Clash"}},
        ]
        self.assertFalse(compare(base, base))
        for changed in cases:
            self.assertEqual(len(compare(snapshot(changed)[0], base)), 1)

    def test_masked_process_and_missing_service_mapping_fail(self):
        from check_conflicts import probe_failures
        from routing import GEMINI_SIGNAL

        rules = [Domain("DOMAIN-KEYWORD", "apple", "media", "国外媒体"),
                 Domain("DOMAIN", "gspe1-ssl.ls.apple.com", "inline", "苹果服务"),
                 Domain("DOMAIN", GEMINI_SIGNAL, "inline", "Google Gemini")]
        failed = "\n".join(probe_failures("Surge", rules))
        self.assertIn("gspe1-ssl.ls.apple.com", failed)
        self.assertIn("unrelated process", failed)
        self.assertIn("www.antigravity.google", failed)

    def test_keyword_false_positive_without_any_rule_overlap_is_detected(self):
        from check_conflicts import probe_failures

        broad = Domain("DOMAIN-KEYWORD", "colab", "legacy", "Google Gemini")
        self.assertFalse(list(overlaps([broad])))
        failures = "\n".join(probe_failures("Surge", [broad]))
        self.assertIn("www.ecolab.com | unmatched -> Google Gemini", failures)
        self.assertIn("mycolab.example | unmatched -> Google Gemini", failures)
        self.assertIn("legacy [Google Gemini] DOMAIN-KEYWORD,colab", failures)
        narrow = Domain("DOMAIN", "colab.research.google.com", "gemini", "Google Gemini")
        passed = []
        assets = Domain("DOMAIN-SUFFIX", "colab.googleusercontent.com", "gemini", "Google Gemini")
        failures = probe_failures("Surge", [narrow, assets], passed)
        self.assertFalse(any("colab" in issue for issue in failures))
        self.assertEqual(sum("colab" in row for row in passed), 4)

    def test_finance_changes_and_unexpected_direct_or_blocking_are_prioritized(self):
        from check_conflicts import probe_failures

        for policy, label in (("DIRECT", "direct"), ("China Max", "direct"),
                              ("REJECT", "reject-default"), ("广告拦截", "reject-default")):
            with self.subTest(policy=policy):
                host = "www.bochk.com"
                rules = [Domain("DOMAIN-SUFFIX", "bochk.com", "new", policy),
                         Domain("DOMAIN", host, "hkbank", "香港银行")]
                issues = probe_failures("Surge", rules)
                change = next(issue for issue in issues if host in issue)
                self.assertIn(f"HIGH finance,{label}", change)
                self.assertIn(f"香港银行 -> {policy}", change)
                self.assertIn(f"new [{policy}] DOMAIN-SUFFIX,bochk.com", change)

    def test_all_reviewed_routes_cover_process_scope_and_disappearing_rules(self):
        from check_conflicts import CLIENTS, probe_failures, route_probes
        from routing import GEMINI_SIGNAL

        for client in CLIENTS:
            with self.subTest(client=client):
                probes = list(route_probes(client))
                rules = [Domain("DOMAIN", host, "fixture", policy, process)
                         for host, process, policy in probes if policy]
                passed = []
                self.assertEqual(probe_failures(client, rules, passed), [])
                self.assertEqual(len(passed), len(probes))
                self.assertTrue(any(GEMINI_SIGNAL in r and "unrelated process" in r for r in passed))
                rules = [r for r in rules if r.value != "auth.openai.com"]
                issues = probe_failures(client, rules)
                self.assertEqual(len(issues), 1)
                self.assertIn("auth.openai.com | OpenAI -> unmatched", issues[0])

    def test_regression_fails_cli_without_a_new_overlap(self):
        from contextlib import redirect_stdout
        from io import StringIO
        from tempfile import TemporaryDirectory
        from unittest.mock import patch
        import check_conflicts as audit

        # A standalone keyword introduces no overlapping policy pair.
        keyword = "DOMAIN-KEYWORD,colab,Google Gemini"
        probes = [("www.ecolab.com", "", None), ("colab.research.google.com", "", "Google Gemini")]
        with TemporaryDirectory() as d:
            baseline = Path(d) / "baseline.json"
            baseline.write_text("{}", encoding="utf-8")
            report = Path(d) / "report.txt"
            with patch.object(audit, "BASELINE", baseline), patch.object(audit, "_routes", return_value=[keyword]), \
                    patch.object(audit, "route_probes", return_value=probes), \
                    patch.object(audit, "read_sources", return_value={}), redirect_stdout(StringIO()):
                self.assertEqual(audit.main(["--report", str(report)]), 1)
            text = report.read_text(encoding="utf-8")
            self.assertIn("ROUTE Surge www.ecolab.com | unmatched -> Google Gemini", text)
            self.assertIn("ROUTE-OK Surge colab.research.google.com | Google Gemini -> Google Gemini", text)
            self.assertNotIn("NEW ", text)

    def test_ai_reference_is_advisory_and_skips_covered_hosts(self):
        from check_conflicts import ai_candidates
        rules = [Domain("DOMAIN-SUFFIX", "openai.com", "openai", "OpenAI"),
                 Domain("DOMAIN", "shared.test", "general", "AI平台")]
        entries = {"openai": [("DOMAIN", "auth.openai.com"), ("DOMAIN", "shared.test")],
                   "anthropic": [("DOMAIN-SUFFIX", "missing.test")]}
        self.assertEqual(list(ai_candidates("Surge", rules, entries)), [
            "Surge DOMAIN,shared.test | AI平台 -> OpenAI",
            "Surge DOMAIN-SUFFIX,missing.test | unmatched -> Claude"])
        self.assertEqual(first_policy(rules, "shared.test"), "AI平台")

    def test_audit_exit_and_report_on_regression(self):
        from contextlib import redirect_stdout
        from io import StringIO
        from tempfile import TemporaryDirectory
        from unittest.mock import patch
        import check_conflicts as audit

        with TemporaryDirectory() as d:
            baseline = Path(d) / "baseline.json"
            baseline.write_text('{"rules": ["existing"]}', encoding="utf-8")
            report = Path(d) / "report.txt"
            candidate = Path(d) / "candidate.json"
            for key, issues, status in (("existing", [], 0), ("new", [], 1), ("existing", ["wrong policy"], 1)):
                result = ({"rules": [key]}, {key: "test overlap"}, issues)
                with patch.object(audit, "BASELINE", baseline), patch.object(audit, "audit", return_value=result), \
                        redirect_stdout(StringIO()):
                    self.assertEqual(audit.main(["--report", str(report), "--candidate", str(candidate)]), status)
                self.assertIn("NEW" if key == "new" else "KNOWN", report.read_text(encoding="utf-8"))
                self.assertIn(key, candidate.read_text(encoding="utf-8"))
                self.assertEqual(baseline.read_text(encoding="utf-8"), '{"rules": ["existing"]}')

    def test_geosite_empty_list_uses_equivalent_yaml_and_fails_if_both_empty(self):
        from io import BytesIO
        from unittest.mock import patch
        from check_conflicts import fetch

        def response(data):
            reply = BytesIO(data)
            reply.status = 200
            return reply

        url = "https://example.org/geosite/service.list"
        payload = b"payload:\n  - '+.example.org'\n"
        with patch("check_conflicts.urlopen", side_effect=[response(b""), response(payload)]) as get:
            self.assertEqual(fetch(url), [("DOMAIN-SUFFIX", "example.org")])
            self.assertEqual(get.call_args.args[0].full_url, "https://example.org/geosite/service.yaml")
        with patch("check_conflicts.urlopen", side_effect=[response(b""), response(b"")]):
            with self.assertRaisesRegex(ValueError, "empty ruleset|missing YAML payload"):
                fetch(url)
