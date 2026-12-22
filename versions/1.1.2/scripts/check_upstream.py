"""Probe external rulesets in all rendered clients, excluding personal and icon URLs."""
import re
from concurrent.futures import ThreadPoolExecutor
from urllib.error import URLError
from urllib.request import Request, urlopen

from settings import ROOT

RULE_URL = re.compile(r'https://cdn\.jsdelivr\.net/gh/[\w./@-]+\.(?:yaml|list|mrs)\b')


def urls(root=ROOT):
    result = set()
    for folder, extensions in {
        "Clash": {".yml"}, "FlClash": {".js"}, "Surge": {".conf", ".dconf", ".sgmodule"},
        "Shadowrocket": {".conf"},
    }.items():
        for path in (root / folder).glob("Smoooth*"):
            if path.suffix in extensions:
                result.update(RULE_URL.findall(path.read_text(encoding="utf-8")))
    return sorted(u for u in result if "/NAYM6s/smoooth@" not in u)


def probe(url):
    for attempt in range(2):
        try:
            with urlopen(Request(url, method="HEAD"), timeout=15) as reply:
                if reply.status == 200:
                    return True, url
                reason = f"HTTP {reply.status}"
        except (OSError, URLError) as error:
            reason = str(error)
    return False, f"{url} ({reason})"


def main():
    targets = urls()
    if not targets:
        raise SystemExit("No external rulesets found")
    with ThreadPoolExecutor(max_workers=6) as pool:
        results = list(pool.map(probe, targets))
    for ok, message in results:
        print("[200]" if ok else "[failed]", message)
    passed = sum(ok for ok, _ in results)
    print(f"{passed}/{len(results)} upstream URLs returned HTTP 200")
    return int(passed != len(results))


if __name__ == "__main__":
    raise SystemExit(main())
