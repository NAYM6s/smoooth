from io import BytesIO
from pathlib import Path
import sys
import unittest
from zipfile import ZipFile

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from package_local import package
from routing import native_rules
from serialization import load_yaml
from settings import CONFIG_NAME, REPO_CDN
from sources import read_sources


class PackageTests(unittest.TestCase):
    def test_local_imports_and_priority(self):
        sources = read_sources()
        with ZipFile(BytesIO(package())) as archive:
            self.assertIsNone(archive.testzip())
            self.assertEqual(len(archive.namelist()), 5)
            for client, ext in (("Clash", "yml"), ("Surge", "conf"), ("Shadowrocket", "conf")):
                text = archive.read(f"{client}/{CONFIG_NAME}.{ext}").decode()
                self.assertNotIn(REPO_CDN, text)
                if client == "Clash":
                    config = load_yaml(text)
                    rules = config["rules"]
                    self.assertEqual(len(config["rule-providers"]), 21)
                else:
                    rules = text.split("[Rule]\n")[1].split("\n\n")[0].splitlines()
                starts = []
                for key, target in (("IPCheck", "IP检测"), ("HKBank", "香港银行"), ("Software", "软件分流"),
                                    ("OpenAI", "OpenAI"), ("Claude", "Claude"), ("Gemini", "Google Gemini")):
                    expected = []
                    for row in sources[key]:
                        kind, value, *flags = row.split(",")
                        if client != "Shadowrocket" or kind != "PROCESS-NAME":
                            expected.append(",".join([kind, value, target, *flags]))
                    start = rules.index(expected[0])
                    self.assertEqual(rules[start:start + len(expected)], expected)
                    starts.append(start)
                self.assertEqual(rules[0].split(",")[2], "局域网")
                self.assertGreater(starts[0], 0)
                ad = next(i for i, r in enumerate(rules) if ",应用净化" in r)
                self.assertLess(starts[1], ad)
                self.assertLess(ad, starts[2])
                self.assertEqual(starts, sorted(starts))

    def test_local_flags_and_process_rules(self):
        sources = read_sources()
        sources["Software"].extend(["PROCESS-NAME,Example", "IP-CIDR,192.0.2.0/24,no-resolve"])
        for client in ("Surge", "Shadowrocket"):
            rules = native_rules(client, embedded=sources).splitlines()
            self.assertEqual("PROCESS-NAME,Example,软件分流" in rules, client == "Surge")
            self.assertIn("IP-CIDR,192.0.2.0/24,软件分流,no-resolve", rules)
