from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from groups import HK
from render import native
from settings import CONFIG_NAME, REPO_ROOT
from surge_trial import FULL, export, trial_profiles

CLI = Path("/Applications/Surge.app/Contents/Applications/surge-cli")


class SurgeTrialTests(unittest.TestCase):
    def setUp(self):
        self.profile = native()[FULL]

    def test_only_microsoft_changes(self):
        profiles = trial_profiles(self.profile)
        self.assertEqual(len(profiles), 2)
        original = self.profile.splitlines()
        hong_kong, = (x for x in original if x.startswith(f"{HK} = "))
        ms, = (x for x in original if x.startswith("微软服务 = "))
        for mode in ("url-test", "smart"):
            text = profiles[f"{CONFIG_NAME}-HK-{mode}.local.conf"]
            lines = text.splitlines()[1:]
            group, = (x for x in lines if x.startswith("微软服务 = "))
            self.assertTrue(group.startswith(f'微软服务 = {mode}, include-other-group="订阅节点", '))
            self.assertEqual(group.split("policy-regex-filter=")[1].split(", icon-url=")[0],
                             hong_kong.split("policy-regex-filter=")[1].split(", icon-url=")[0])
            for option in ("interval=", "tolerance="):
                self.assertEqual(option in group, mode == "url-test")
            self.assertEqual(group.rsplit(", icon-url=", 1)[1], ms.rsplit(", icon-url=", 1)[1])
            lines[lines.index(group)] = ms
            self.assertEqual(lines, original)
            self.assertEqual(text.count("<YOUR_SUBSCRIPTION_URL>"), 1)
            self.assertIn("[MITM]\nenable = false", text)

    def test_modified_source_is_rejected(self):
        with self.assertRaises(ValueError):
            trial_profiles(self.profile.replace("<YOUR_SUBSCRIPTION_URL>", "private"))

    def test_export_refuses_overwrite_and_public_paths(self):
        with self.assertRaises(ValueError):
            export(REPO_ROOT / "Surge" / "trial")
        with TemporaryDirectory() as d, patch("surge_trial.ROOT", Path(d)):
            source = Path(d) / FULL
            source.parent.mkdir()
            source.write_text(self.profile, encoding="utf-8")
            target = Path(d) / "trial"
            export(target)
            self.assertEqual(len(list(target.glob("*.local.conf"))), 2)
            first = next(target.iterdir())
            first.write_text("edited", encoding="utf-8")
            with self.assertRaises(FileExistsError):
                export(target)
            self.assertEqual(first.read_text(encoding="utf-8"), "edited")

    @unittest.skipUnless(CLI.is_file(), "Surge Mac is optional")
    def test_native_syntax(self):
        with TemporaryDirectory() as d:
            for name, text in trial_profiles(self.profile).items():
                path = Path(d) / name
                path.write_text(text, encoding="utf-8")
                result = subprocess.run([CLI, "--check", path], capture_output=True, text=True, timeout=15)
                self.assertEqual(result.returncode, 0, result.stderr)
                self.assertEqual(result.stdout.strip(), "OK")
