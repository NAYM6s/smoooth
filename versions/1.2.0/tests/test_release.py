"""Exercise the publisher in isolated directories. Never edit checked-in profiles."""
import os
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from build import MANIFEST, digest, publish
from checks import check_public, validate_release
from render import render
from serialization import load_yaml
from settings import CONFIG_NAME, VERSION


def candidate(value):
    files = {"Clash/current.yml": value, "Surge/current.conf": value}
    files[MANIFEST] = "".join(f"{digest(value)}  {name}\n" for name in files).encode()
    return files


class PublishTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.original = candidate(b"1")
        self.next = candidate(b"2")
        self.assertEqual(publish(self.original, self.root), 3)

    def test_unrelated_files_and_idempotence(self):
        files = [self.root / path for path in ("Clash/private.yml", "Surge/Smoooth-previous.conf")]
        for file in files:
            file.write_bytes(b"private")
        with patch("build.os.replace") as replace:
            self.assertEqual(publish(self.original, self.root), 0)
            replace.assert_not_called()
        self.assertEqual(publish(self.next, self.root), 3)
        for file in files:
            self.assertEqual(file.read_bytes(), b"private")

    def test_manual_or_unmanaged_edit_aborts_before_any_write(self):
        changed = self.root / "Surge/current.conf"
        changed.write_bytes(b"local")
        with self.assertRaisesRegex(ValueError, "locally modified"):
            publish(self.next, self.root)
        self.assertEqual(changed.read_bytes(), b"local")
        self.assertEqual((self.root / "Clash/current.yml").read_bytes(), b"1")
        self.assertEqual((self.root / MANIFEST).read_bytes(), self.original[MANIFEST])
        (self.root / MANIFEST).unlink()
        with self.assertRaisesRegex(ValueError, "unmanaged"):
            publish(self.next, self.root)

    def test_check_only_and_restore_missing_output(self):
        missing = self.root / "Surge/current.conf"
        missing.unlink()
        with self.assertRaisesRegex(ValueError, "Missing or stale"):
            publish(self.original, self.root, check=True)
        self.assertFalse(missing.exists())
        self.assertEqual(publish(self.original, self.root), 1)
        self.assertEqual(publish(self.original, self.root, check=True), 0)

    def test_rollback_on_write_failure(self):
        replace = os.replace

        def fail_second(source, target):
            if target.name == "current.conf":
                raise OSError("simulated failure")
            replace(source, target)

        with patch("build.os.replace", side_effect=fail_second):
            with self.assertRaisesRegex(OSError, "simulated failure"):
                publish(self.next, self.root)
        self.assertEqual(publish(self.original, self.root, check=True), 0)

    def test_new_ai_outputs_require_the_complete_predecessor_manifest(self):
        added = {f"rules/{client}/{name}.{ext}": b"host" for client, ext in
                 (("Clash", "yaml"), ("Surge", "list"), ("Shadowrocket", "list"))
                 for name in ("OpenAI", "Claude", "Gemini")}
        expanded = {**self.original, **added}
        expanded[MANIFEST] += b"".join(f"{digest(data)}  {name}\n".encode() for name, data in added.items())
        old = self.root / MANIFEST
        old.write_bytes(self.original[MANIFEST].splitlines(keepends=True)[0])
        with self.assertRaisesRegex(ValueError, "Incomplete"):
            publish(expanded, self.root, versioned=expanded)
        old.write_bytes(self.original[MANIFEST])
        manual = self.root / next(iter(added))
        manual.parent.mkdir(parents=True)
        manual.write_bytes(b"personal")
        with self.assertRaisesRegex(ValueError, "Incomplete"):
            publish(expanded, self.root, versioned=expanded)
        self.assertEqual(manual.read_bytes(), b"personal")
        manual.unlink()
        publish(expanded, self.root, versioned=expanded)
        self.assertEqual(manual.read_bytes(), b"host")
        self.assertEqual(old.read_bytes(), expanded[MANIFEST])

    def test_both_trees_checked_before_writing(self):
        publish(self.original, self.root, versioned=self.original)
        version = self.root / "versions" / VERSION
        edited = version / "Clash/current.yml"
        edited.write_bytes(b"local")
        with self.assertRaisesRegex(ValueError, "locally modified"):
            publish(self.next, self.root, versioned=self.next)
        self.assertEqual(edited.read_bytes(), b"local")
        self.assertEqual(publish(self.original, self.root, check=True), 0)

    def test_both_trees_roll_back_together(self):
        publish(self.original, self.root, versioned=self.original)
        replace = os.replace

        def fail_last(source, target):
            if target == self.root / "versions" / VERSION / MANIFEST:
                raise OSError("second manifest")
            replace(source, target)

        with patch("build.os.replace", side_effect=fail_last):
            with self.assertRaisesRegex(OSError, "second manifest"):
                publish(self.next, self.root, versioned=self.next)
        self.assertEqual(publish(self.original, self.root, versioned=self.original, check=True), 0)

    def test_symlink_and_invalid_manifest(self):
        link = self.root / "Clash"
        link.rename(self.root / "original")
        link.symlink_to(self.root / "original", target_is_directory=True)
        with self.assertRaisesRegex(ValueError, "symlink"):
            publish(self.next, self.root)
        self.assertEqual((link / "current.yml").read_bytes(), b"1")
        link.unlink()
        (self.root / MANIFEST).write_bytes(b"bad manifest")
        with self.assertRaisesRegex(ValueError, "SHA256SUMS"):
            publish(self.next, self.root)


class ValidationTests(unittest.TestCase):
    def test_duplicate_yaml_keys(self):
        with self.assertRaisesRegex(ValueError, "duplicate"):
            load_yaml("dns:\n  ipv6: true\n  ipv6: false\n")

    def test_secret_and_control_guards(self):
        for item in ("ca-passphrase" + " = example", "ghp_" + "A" * 30, "a\x08b", "?token=" + "x" * 20):
            with self.assertRaisesRegex(ValueError, "source.txt:2"):
                check_public("source.txt", "first\n" + item)

    def test_broken_policy_rejected(self):
        files = render()
        path = f"Clash/{CONFIG_NAME}.yml"
        for before, after, error in (
            ("+.browserleaks.com:", "+.example.org:", "IPCheck"),
            ("ipv6: false", "ipv6: true", "IPv6"),
            ("#DNS 自动选择", "#节点选择", "nameserver"),
            ("MATCH,漏网之鱼", "MATCH,DIRECT", "routing"),
        ):
            with self.subTest(before=before):
                self.assertIn(before, files[path])
                changed = files[path].replace(before, after, 1)
                with self.assertRaisesRegex(ValueError, error):
                    validate_release({**files, path: changed})
