"""Check public download links against both on-disk releases without network access."""
import hashlib
from pathlib import Path
import re
import unittest

RELEASE = Path(__file__).resolve().parents[1]
REPO = RELEASE.parents[1]
CDN = "https://cdn.jsdelivr.net/gh/NAYM6s/smoooth@main/"
LINKS = re.compile(re.escape(CDN) + r"""([^\s,)"']+)""")
DOWNLOADS = {
    "Clash/Smoooth.yml", "FlClash/Smoooth.js", "Shadowrocket/Smoooth.conf",
    "Surge/Smoooth-Local.conf", "Surge/Smoooth.conf",
}
ARTIFACTS = DOWNLOADS | {"Surge/Smoooth-Routing.dconf", "Surge/Smoooth-Rules.sgmodule"} | {
    f"rules/{client}/{rule}.{ext}"
    for client, ext in (("Clash", "yaml"), ("Surge", "list"), ("Shadowrocket", "list"))
    for rule in ("HKBank", "Software", "IPCheck", "OpenAI", "Claude", "Gemini")
}


class StableLinksTest(unittest.TestCase):
    def test_readme_downloads(self):
        readme = (REPO / "README.md").read_text(encoding="utf-8")
        self.assertIn(RELEASE.name, readme)
        links = set(LINKS.findall(readme))
        self.assertTrue(DOWNLOADS <= links, DOWNLOADS - links)
        for link in links:
            self.assertNotIn(RELEASE.name, link)
            self.assertTrue((REPO / link).is_file(), link)

    def test_manifests_and_internal_links(self):
        for root in (REPO, RELEASE):
            prefix = "" if root == REPO else f"versions/{RELEASE.name}/"
            name = "Smoooth" if root == REPO else f"Smoooth{RELEASE.name}"
            paths = {p.replace("Smoooth", name) for p in ARTIFACTS}
            targets = {prefix + p for p in paths}
            lines = (root / "SHA256SUMS").read_text(encoding="ascii").splitlines()
            expected = []
            for path in sorted(paths):
                with self.subTest(root=root, path=path):
                    data = (root / path).read_bytes()
                    expected.append(f"{hashlib.sha256(data).hexdigest()}  {path}")
                    for target in LINKS.findall(data.decode("utf-8")):
                        self.assertIn(target, targets)
            self.assertCountEqual(lines, expected)

            remote = f"Surge/{name}-Routing.dconf"
            local = f"Surge/{name}-Local.conf"
            module = f"Surge/{name}-Rules.sgmodule"
            url = CDN + prefix + remote
            self.assertEqual((root / remote).read_text(encoding="utf-8").splitlines()[0],
                             f"#!MANAGED-CONFIG {url} interval=86400 strict=false")
            self.assertEqual((root / local).read_text(encoding="utf-8").splitlines().count(f"#!include {url}"), 4)
            self.assertIn(f"#!url={CDN}{prefix}{module}", (root / module).read_text(encoding="utf-8").splitlines())
