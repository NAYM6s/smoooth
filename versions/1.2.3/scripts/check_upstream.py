"""Check public ruleset URLs and ownership. check_conflicts.py parses the text lists."""
import argparse
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from http.client import HTTPException
import json
import os
import re
from urllib.request import Request, urlopen

from settings import ROOT

RULE_URL = re.compile(
    r'https://cdn\.jsdelivr\.net/gh/(?P<repo>[\w.-]+/[\w.-]+)(?:@[\w.-]+)?/[\w./@-]+\.(?:yaml|list|mrs)\b'
)
# These exceptions only apply to the reviewed repository and condition.
KNOWN_ARCHIVED = {"blackmatrix7/ios_rule_script"}
KNOWN_MOVES = {"onepiece-studio/merry": "fuyoapp/merry"}
ZSTD_MAGIC = bytes.fromhex("28b52ffd")


def urls(root=ROOT):
    result = set()
    for folder, extensions in {
        "Clash": {".yml"}, "FlClash": {".js"}, "Surge": {".conf", ".dconf", ".sgmodule"},
        "Shadowrocket": {".conf"},
    }.items():
        for path in (root / folder).glob("Smoooth*"):
            if path.suffix in extensions:
                for match in RULE_URL.finditer(path.read_text(encoding="utf-8")):
                    if match["repo"].lower() != "naym6s/smoooth":
                        result.add(match[0])
    return sorted(result)


def request(url, method, limit=0):
    for attempt in range(2):
        try:
            with urlopen(Request(url, method=method), timeout=15) as reply:
                if reply.status != 200:
                    raise OSError(f"HTTP {reply.status}")
                return reply.read(limit) if limit else b""
        except (OSError, HTTPException):
            if attempt:
                raise


def probe(url):
    try:
        request(url, "HEAD")
    except (OSError, HTTPException) as error:
        return False, f"{url} ({error})"
    return True, url


def check_repository(repo):
    """Check the canonical name after GitHub redirects, including old names being reused."""
    try:
        info = json.loads(request(f"https://api.github.com/repos/{repo}", "GET", 256 * 1024))
        if (not isinstance(info, dict) or not isinstance(info.get("full_name"), str)
                or not isinstance(info.get("archived"), bool)):
            raise ValueError("invalid GitHub repository metadata")
    except (ValueError, OSError, HTTPException) as error:
        return "failed", f"metadata unavailable ({error})"
    canonical = info["full_name"].lower()
    expected = KNOWN_MOVES.get(repo.lower(), repo.lower())
    if canonical != expected:
        return "failed", f"expected {expected}, got {canonical}"
    if info.get("disabled"):
        return "failed", "repository disabled"
    if info["archived"]:
        return ("warning" if canonical in KNOWN_ARCHIVED else "failed"), "repository archived"
    if canonical != repo.lower():
        return "warning", f"repository moved to {canonical}"
    return "ok", "not archived"


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--urls-only", action="store_true", help="Run only the HTTP HEAD probes")
    args = parser.parse_args(argv)
    targets = urls()
    if not targets:
        raise SystemExit("No external rulesets found")
    with ThreadPoolExecutor(max_workers=6) as pool:
        results = list(pool.map(probe, targets))
    for ok, message in results:
        print("[200]" if ok else "[failed]", message)
    passed = sum(ok for ok, _ in results)
    print(f"{passed}/{len(results)} upstream URLs returned HTTP 200")
    failed = passed != len(results)
    if args.urls_only:
        return int(failed)

    # The text equivalents audited by check_conflicts cannot detect an empty
    # binary or an HTML error page served with status 200 at the MRS URL.
    for url in targets:
        if url.endswith(".mrs"):
            try:
                prefix = request(url, "GET", 12)
                if len(prefix) < 12 or not prefix.startswith(ZSTD_MAGIC):
                    raise ValueError("missing or invalid MRS compression header")
            except (OSError, HTTPException, ValueError) as error:
                failed = True
                print("[failed]", url, error)

    counts = Counter(RULE_URL.fullmatch(url)["repo"] for url in targets)
    for repo, count in sorted(counts.items()):
        status, detail = check_repository(repo)
        label = "::warning::" if status == "warning" and os.getenv("GITHUB_ACTIONS") else f"[{status}]"
        print(f"{label} {repo} ({count} URLs) {detail}")
        failed |= status == "failed"
    return int(failed)


if __name__ == "__main__":
    raise SystemExit(main())
