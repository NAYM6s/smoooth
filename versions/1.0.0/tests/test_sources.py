from pathlib import Path
import sys
import tempfile
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from render import rulesets
from serialization import load_yaml
from sources import dns_keys, normalize, parse_source


class SourceTests(unittest.TestCase):
    def parse(self, text):
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp) / "IPCheck.txt"
            path.write_text(text, encoding="utf-8")
            return parse_source(path)

    def test_first_occurrence_and_dns_keys(self):
        rows = self.parse(
            "\ufeff# Example\n DOMAIN, Example.org # comment\nDOMAIN-SUFFIX,test.org\n"
            "DOMAIN,example.org\nIP-CIDR,192.0.2.0/24,no-resolve\nDOMAIN-KEYWORD,example"
        )
        self.assertEqual(rows, ["DOMAIN,example.org", "DOMAIN-SUFFIX,test.org",
                                "IP-CIDR,192.0.2.0/24,no-resolve", "DOMAIN-KEYWORD,example"])
        self.assertEqual(dns_keys(rows), ["example.org", "+.test.org"])

    def test_invalid_or_empty_input(self):
        for row in ("DOMAIN,", "DOMAIN,host name", "DOMAIN,example.net,DIRECT", "FAKE,foo",
                    "IP-CIDR,::/0", "IP-CIDR6,192.0.2.0/24", "IP-CIDR,192.0.2.1/24",
                    "DOMAIN-SUFFIX,ip.cn", "DOMAIN,sub.ip138.com"):
            with self.subTest(row=row):
                with self.assertRaisesRegex(ValueError, "IPCheck.txt:2"):
                    self.parse("# rules\n" + row)
        with self.assertRaisesRegex(ValueError, "no active"):
            self.parse("# empty")
        self.assertEqual(normalize("IP-CIDR6,2001:db8::/32"), "IP-CIDR6,2001:db8::/32")

    def test_process_removed_only_on_shadowrocket(self):
        rows = ["DOMAIN,example.org", "PROCESS-NAME,Example App"]
        out = rulesets({"Software": rows})
        self.assertEqual(load_yaml(out["rules/Clash/Software.yaml"])["payload"], rows)
        self.assertIn(rows[1], out["rules/Surge/Software.list"])
        self.assertNotIn(rows[1], out["rules/Shadowrocket/Software.list"])
