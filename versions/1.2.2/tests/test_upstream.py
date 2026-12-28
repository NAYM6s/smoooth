"""Offline checks for public URL discovery and upstream health signals."""
from contextlib import redirect_stdout
from io import BytesIO, StringIO
import json
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import check_upstream as audit


CDN = "https://cdn.jsdelivr.net/gh/"
LIST = CDN + "example/project@master/data.list"
MRS = CDN + "example/project@meta/geoip/cn.mrs"


def reply(data=b"", status=200):
    response = BytesIO(data)
    response.status = status
    return response


class UpstreamTests(unittest.TestCase):
    def test_discovery_deduplicates_and_excludes_icons_local_and_subscription_urls(self):
        with TemporaryDirectory() as tmp:
            unversioned = CDN + "example/project/file.yaml"
            root = Path(tmp)
            (root / "Surge").mkdir()
            (root / "Surge" / "Smoooth-Routing.dconf").write_text(
                "\n".join([LIST, MRS, LIST, unversioned, CDN + "NAYM6s/smoooth@main/rules/Surge/Software.list",
                           CDN + "example/icons@v1/test.png", "https://example.org/path/sample.yaml"]),
                encoding="utf-8")
            self.assertEqual(audit.urls(root), sorted([LIST, MRS, unversioned]))

    def test_only_reviewed_archive_and_move_are_allowed(self):
        old = "onepiece-studio/merry"
        new = "fuyoapp/merry"
        archived = "blackmatrix7/ios_rule_script"
        for requested, canonical, frozen, expected in [
            (archived, archived, True, "warning"), (old, new, False, "warning"),
            (new, new, False, "ok"), (old, old, False, "failed"),
            (old, new, True, "failed"), (archived, "new/project", True, "failed"),
            ("EXAMPLE/Project", "example/project", False, "ok"),
            ("other/repo", "other/repo", True, "failed"),
            ("other/repo", "elsewhere/repo", False, "failed"),
        ]:
            with self.subTest(requested=requested, canonical=canonical, frozen=frozen):
                doc = json.dumps({"full_name": canonical, "archived": frozen}).encode()
                with patch.object(audit, "urlopen", return_value=reply(doc)) as get:
                    self.assertEqual(audit.check_repository(requested)[0], expected)
                    self.assertEqual(get.call_args.args[0].full_url, "https://api.github.com/repos/" + requested)

    def test_invalid_or_unavailable_github_metadata_fails_closed(self):
        for doc in (b"not json", b"[]", b'{"full_name":"a/b"}',
                    b'{"full_name":"a/b","archived":false,"disabled":true}'):
            with patch.object(audit, "urlopen", return_value=reply(doc)):
                self.assertEqual(audit.check_repository("a/b")[0], "failed")
        with patch.object(audit, "urlopen", side_effect=TimeoutError()):
            self.assertEqual(audit.check_repository("a/b")[0], "failed")

    def test_head_only_recovers_transient_errors_and_reports_persistent_failure(self):
        with patch.object(audit, "urls", return_value=[LIST]), redirect_stdout(StringIO()):
            with patch.object(audit, "urlopen", side_effect=[TimeoutError(), reply()]) as head:
                self.assertEqual(audit.main(["--urls-only"]), 0)
                self.assertEqual([c.args[0].get_method() for c in head.call_args_list], ["HEAD", "HEAD"])
            with patch.object(audit, "urlopen", side_effect=[reply(status=404), reply(status=404)]):
                self.assertEqual(audit.main(["--urls-only"]), 1)

    def test_daily_audit_checks_repo_once_and_rejects_broken_mrs(self):
        for data, status, result in [(b"", "ok", 1), (b"<html>error</html>", "ok", 1),
                                     (audit.ZSTD_MAGIC, "ok", 1), (audit.ZSTD_MAGIC + bytes(8), "warning", 0),
                                     (audit.ZSTD_MAGIC + bytes(8), "failed", 1)]:
            with patch.object(audit, "urls", return_value=[LIST, MRS]), redirect_stdout(StringIO()), \
                    patch.object(audit, "check_repository", return_value=(status, "checked")) as metadata, \
                    patch.object(audit, "urlopen", side_effect=[reply(), reply(), reply(data)]) as get:
                self.assertEqual(audit.main([]), result)
                metadata.assert_called_once_with("example/project")
                self.assertEqual(get.call_args.args[0].get_method(), "GET")
                self.assertEqual(get.call_args.args[0].full_url, MRS)
