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

    def test_audit_rejects_modified_process_conditions(self):
        from check_conflicts import domain_rules
        from routing import GEMINI_SPEECH, gemini_process_rules

        rule = gemini_process_rules("Surge")[GEMINI_SPEECH]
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
