"""Audit ordered, cross-policy domain overlaps without contacting a proxy or a subscriber."""
import argparse
from collections import defaultdict
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass
import hashlib
import json
from pathlib import Path
import re
import sys
from urllib.request import Request, urlopen

from check_surge import PROBES
from flclash_rules import MEDIA_URL, check_media_sync, check_regex
from routing import (APPLE_LOCATION, DOWNLOAD_URL, GEMINI_PROCESS, META, MUSE_PROCESS,
                     SCOPED_ROUTES, RuleSet, _routes, process_rules)
from serialization import load_yaml
from settings import ROOT, VERSIONED
from sources import read_sources
from surge_download import check_download_sync

CLIENTS = ("Clash", "Surge", "Shadowrocket")  # FlClash uses the Clash table.
# ChinaMedia is checked against its reviewed FlClash copy instead of compiling
# the unmodified provider that other clients still consume.
FLCLASH_HTTP = {r.url for r in _routes("Clash", VERSIONED)
                if isinstance(r, RuleSet) and r.behavior == "classical"
                and not r.url.startswith(VERSIONED.cdn + "/") and r.url != MEDIA_URL}
KINDS = {"DOMAIN", "DOMAIN-SUFFIX", "DOMAIN-KEYWORD"}
NON_DOMAIN = {"PROCESS-NAME", "PROCESS-PATH", "IP-CIDR", "IP-CIDR6", "IP-ASN", "URL-REGEX", "USER-AGENT"}
BASELINE = ROOT / "sources" / "reviewed-overlaps.json"


@dataclass(frozen=True)
class Domain:
    kind: str
    value: str
    source: str
    target: str
    process: str = ""


def parse_provider(url, text):
    """Read classical ACL/YAML or MetaCubeX's plain-text companion to a domain MRS."""
    text = text.lstrip("\ufeff")
    if url.endswith(".yaml"):
        data = load_yaml(text)
        rows = data.get("payload") if isinstance(data, dict) else None
        if not isinstance(rows, list):
            raise ValueError(f"{url}: missing YAML payload")
    else:
        rows = text.splitlines()
    parsed = []
    media = []
    seen = False
    for i, row in enumerate(rows, 1):
        if not isinstance(row, str):
            raise ValueError(f"{url}:{i}: expected a string")
        row = row.partition("#")[0].strip()
        if not row or row.startswith((";", "//")):
            continue
        if url == MEDIA_URL:
            media.append(row)
        elif url in FLCLASH_HTTP and row.startswith("URL-REGEX,"):
            check_regex(row, f"{url}:{i}")
        kind, _, rest = row.partition(",")
        if "/geosite/" in url:
            if "." not in row.removeprefix("+."):
                raise ValueError(f"{url}:{i}: expected a geosite domain")
            kind = "DOMAIN-SUFFIX" if row.startswith("+.") else "DOMAIN"
            rest = row.removeprefix("+.")
        value = rest.split(",")[0].strip().lower()
        if kind in ("DOMAIN", "DOMAIN-SUFFIX"):
            value = value.removesuffix(".")
        if not value or kind not in KINDS | NON_DOMAIN:
            raise ValueError(f"{url}:{i}: invalid or unsupported rule")
        seen = True
        if kind in KINDS:
            if (len(value) > 253 or not re.fullmatch(r"[\w.-]+", value, re.ASCII)
                    or (kind != "DOMAIN-KEYWORD" and (value.startswith(".") or ".." in value))):
                raise ValueError(f"{url}:{i}: invalid domain")
            parsed.append((kind, value))
    if not seen:
        raise ValueError(f"{url}: empty ruleset")
    if url == MEDIA_URL:
        check_media_sync(media)
    if url == DOWNLOAD_URL:
        # All three Surge rewrites are URL-only. Domain rules are shared
        # with other clients only after the complete source passes this check.
        check_download_sync(text)
    return parsed


def first_match(rules, host, process=""):
    host = host.lower().rstrip(".")
    for rule in rules:
        if rule.process and process != rule.process:
            continue
        if (host == rule.value or (rule.kind == "DOMAIN-SUFFIX" and host.endswith("." + rule.value))
                or (rule.kind == "DOMAIN-KEYWORD" and rule.value in host)):
            return rule
    return None


def first_policy(rules, host, process=""):
    rule = first_match(rules, host, process)
    return rule.target if rule else None


def overlaps(rules):
    """Find both broad-first shadowing and specific-first exceptions, in rule order."""
    suffixes, exact, keywords = defaultdict(list), defaultdict(list), []
    for i, rule in enumerate(rules):
        if rule.kind == "DOMAIN-KEYWORD":
            keywords.append(i)
        elif rule.kind == "DOMAIN-SUFFIX":
            suffixes[rule.value].append(i)
        else:
            exact[rule.value].append(i)

    # Walk ancestors of the more specific entry. No all-pairs scan of the large lists.
    emitted = set()
    for i, rule in enumerate(rules):
        candidates = [j for j in keywords if rules[j].value in rule.value]
        if rule.kind != "DOMAIN-KEYWORD":
            labels = rule.value.split(".")
            for k in range(len(labels)):
                candidates.extend(suffixes.get(".".join(labels[k:]), ()))
            if rule.kind == "DOMAIN":
                candidates.extend(exact[rule.value])
        for j in candidates:
            other = rules[j]
            if other.target == rule.target or (rule.process and other.process and rule.process != other.process):
                continue
            pair = (rule, other) if i < j else (other, rule)
            if pair not in emitted:
                emitted.add(pair)
                yield pair


def provider_url(route):
    if route.behavior == "ipcidr":
        return None
    if route.url.startswith(VERSIONED.cdn + "/"):
        return None
    if route.url.endswith(".mrs"):
        if route.behavior != "domain" or "/geosite/" not in route.url:
            raise ValueError(f"Missing text equivalent of {route.key}")
        return route.url[:-4] + ".list"
    return route.url


def fetch(url):
    # Some CDN edges return an empty .list. Only these two geosite companions
    # have a verified equivalent YAML payload. A second failure is fatal.
    fallback = url[:-5] + ".yaml" if "/geosite/" in url and url.endswith(".list") else url
    for attempt, url in enumerate((url, fallback)):
        try:
            with urlopen(Request(url), timeout=20) as reply:
                if reply.status != 200:
                    raise ValueError(f"{url}: HTTP {reply.status}")
                limit = 8 * 1024 * 1024
                data = reply.read(limit + 1)
                if len(data) > limit:
                    raise ValueError(f"{url}: oversized ruleset")
                return parse_provider(url, data.decode("utf-8-sig"))
        except (OSError, ValueError):
            if attempt:
                raise
            if url != fallback:
                print(f"Retrying domain list with {fallback}")


def domain_rules(client, routes, providers, local):
    scoped = process_rules(client)
    for route in routes:
        if isinstance(route, RuleSet):
            if route.behavior == "ipcidr":
                continue
            url = provider_url(route)
            if url is None:
                rows = (row.split(",")[:2] for row in local[Path(route.url).stem])
            else:
                rows = providers[url]
            for kind, value in rows:
                if kind in KINDS:
                    yield Domain(kind, value, route.key, route.target)
        elif route.startswith("AND,"):
            if route not in scoped:
                raise ValueError("Unrecognized conditional domain rule")
            scope = scoped[route]
            yield Domain("DOMAIN", scope.host, "inline", scope.target, scope.process)
        else:
            parts = route.split(",")
            if parts[0] in KINDS:
                yield Domain(*parts[:2], "inline", parts[2])


# A label explains a reviewed routing decision. It never hides a newly added pair.
INTENTIONAL = {
    ("proxymedia", "apple"): "Apple TV precedes general Apple services",
    ("youtube", "proxymedia"): "Dedicated YouTube service before general media",
    ("software", "apple"): "System downloads precede Apple services",
    ("software", "microsoft"): "Software downloads precede Microsoft services",
    ("inline", "bank-ext"): "Shared third-party hosts before banking",
    ("inline", "chinamedia"): "International and shared media exceptions",
    ("inline", "proxymedia"): "Dedicated hosts before general media",
}


def describe(rule):
    app = Path(rule.process).name
    return f"{rule.source} [{rule.target}] {rule.kind},{rule.value}" + (f" ({app} only)" if app else "")


def snapshot(pairs):
    """One fingerprint per ordered pair and set of affected clients, independent of row numbers."""
    grouped = defaultdict(list)
    entries = {}
    for (a, b), clients in pairs.items():
        label = f"{a.source} [{a.target}] > {b.source} [{b.target}]"
        detail = f"{','.join(sorted(clients))} | {describe(a)} > {describe(b)}"
        key = hashlib.sha256(detail.encode()).hexdigest()[:24]
        note = INTENTIONAL.get((a.source, b.source))
        if a.source == "proxymedia" and b.source == "apple" and a.value == APPLE_LOCATION:
            note = "An earlier exact Apple location rule takes priority over both"
        entries[key] = detail + (f" | {note}" if note else "")
        grouped[label].append(key)
    return {k: sorted(v) for k, v in grouped.items()}, entries


# Domain-only controls supplement the runtime probes. None means no text domain
# rule should claim the host. IP, GEOSITE and final policies are outside this audit.
REVIEWED_HOSTS = {
    "www.futunn.com": "Broker",
    "www.bochk.com": "香港银行",
    "other.online-metrix.net": "香港银行",
    "www.binance.com": "币圈专用",
    "www.netflix.com": "国外媒体",
    "login.microsoftonline.com": "微软服务",
    "officecdn.microsoft.com": "微软服务",
    "persistent.oaistatic.com": "OpenAI",
    "auth.openai.com": "OpenAI",
    "downloads.claude.ai": "Claude",
    "api.anthropic.com": "Claude",
    "o1158394.ingest.us.sentry.io": "Claude",
    "o207216.ingest.us.sentry.io": "OpenAI",
    "www.stripe.com": "节点选择",
    "gemini.google.com": "Google Gemini",
    "generativelanguage.googleapis.com": "Google Gemini",
    "colab.googleusercontent.com": "Google Gemini",
    "downloads.cursor.com": "AI平台",
    "colab.research.google.com": "Google Gemini",
    "www.ecolab.com": None,
    "mycolab.example": None,
    "storage.googleapis.com": "节点选择",
}
FINANCE = {"Broker", "香港银行", "币圈专用"}


def route_probes(client):
    for host, want in {**PROBES, **REVIEWED_HOSTS}.items():
        if want != "局域网":  # The LAN IP probe needs the client engine.
            yield host, "", want
    for scope in SCOPED_ROUTES:
        yield scope.host, scope.process, "节点选择" if client == "Shadowrocket" else scope.target
        yield scope.host, "/usr/bin/curl", "节点选择"


def probe_failures(client, rules, report=None):
    """Compare the first effective domain rule to the reviewed service policy."""
    failures = []
    for host, process, want in route_probes(client):
        rule = first_match(rules, host, process)
        got = rule.target if rule else None
        context = ""
        if process:
            context = f" ({Path(process).name})" if process in (GEMINI_PROCESS, MUSE_PROCESS) else " (unrelated process)"
        result = f"{client} {host}{context} | {want or 'unmatched'} -> {got or 'unmatched'}"
        if rule:
            result += " | " + describe(rule)
        if got == want:
            if report is not None:
                report.append(result)
            continue
        risks = []
        if got in FINANCE or want in FINANCE:
            risks.append("finance")
        if got in {"DIRECT", "China Max", "局域网"}:
            risks.append("direct")
        if got in {"REJECT", "广告拦截", "应用净化"}:
            risks.append("reject-default")
        failures.append(("HIGH " + ",".join(risks) + " | " if risks else "") + result)
    return failures


AI_FEEDS = {"openai": "OpenAI", "anthropic": "Claude", "google-gemini": "Google Gemini"}


def ai_candidates(client, rules, feeds):
    """Check one sample per candidate domain. Suggestions never update sources."""
    for key, rows in feeds.items():
        for kind, host in rows:
            got = first_policy(rules, host)
            if got != AI_FEEDS[key]:
                yield f"{client} {kind},{host} | {got or 'unmatched'} -> {AI_FEEDS[key]}"


def audit(loader=fetch, passed=None, suggestions=None):
    tables = {c: list(_routes(c, VERSIONED)) for c in CLIENTS}
    urls = sorted({url for routes in tables.values() for r in routes
                   if isinstance(r, RuleSet) and (url := provider_url(r))})
    with ThreadPoolExecutor(max_workers=6) as pool:
        providers = dict(zip(urls, pool.map(loader, urls)))
    print(f"Read {len(urls)} public lists (including domain MRS text equivalents) and local rules.")
    pairs = defaultdict(set)
    failures = []
    local = read_sources()
    feeds = {}
    if suggestions is not None:
        for name in AI_FEEDS:
            url = f"{META}/geosite/{name}.list"
            try:
                feeds[name] = loader(url)
            except (OSError, ValueError) as exc:
                # These lists are advisory only. They are never loaded by clients.
                suggestions.append(f"UNAVAILABLE {name}: {exc}")
                print(f"[WARN] AI comparison unavailable for {name}")
    for client, routes in tables.items():
        rules = list(domain_rules(client, routes, providers, local))
        if suggestions is not None:
            suggestions.extend(ai_candidates(client, rules, feeds))
        found = list(overlaps(rules))
        for pair in found:
            pairs[pair].add(client)
        issues = probe_failures(client, rules, passed)
        failures.extend(issues)
        probes = sum(1 for _ in route_probes(client))
        print(f"{client}: {len(rules)} domain rules, {len(found)} cross-policy overlaps, "
              f"{probes - len(issues)}/{probes} reviewed routes passed")
    failures.sort(key=lambda issue: not issue.startswith("HIGH "))
    return (*snapshot(pairs), failures)


def compare(current, baseline):
    """Compare membership within a labeled pair, including additions with unchanged counts."""
    return {key for label, keys in current.items() for key in set(keys) - set(baseline.get(label, []))}


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--report", type=Path, help="Write first-match comparisons and ordered overlaps")
    parser.add_argument("--compare-ai", action="store_true", help="Include advisory MetaCubeX AI differences in --report")
    parser.add_argument("--candidate", type=Path, help="Write a proposed snapshot separately for review")
    args = parser.parse_args(argv)
    for path in (args.report, args.candidate):
        if path and path.resolve() == BASELINE.resolve():
            parser.error("Review changes separately before replacing the checked-in baseline")
    passed = []
    if args.compare_ai and not args.report:
        parser.error("--compare-ai requires --report")
    suggestions = [] if args.compare_ai else None
    current, entries, failures = audit(passed=passed, suggestions=suggestions)
    baseline = json.loads(BASELINE.read_text(encoding="utf-8"))
    new = compare(current, baseline)
    removed = compare(baseline, current)
    print(f"{len(entries)} distinct ordered pairs, {len(new)} new/changed, {len(removed)} retired.")
    if args.report:
        with args.report.open("w", encoding="utf-8") as report:
            for issue in failures:
                print("ROUTE", issue, file=report)
            for route in passed:
                print("ROUTE-OK", route, file=report)
            for suggestion in suggestions or []:
                print("AI-REVIEW", suggestion, file=report)
            for key in sorted(entries, key=lambda k: (k not in new, entries[k])):
                print("NEW" if key in new else "KNOWN", key, entries[key], file=report)
            for key in sorted(removed):
                print("RETIRED", key, file=report)
    if args.candidate:
        args.candidate.write_text(json.dumps(current, ensure_ascii=False, indent=2, sort_keys=True) + "\n",
                                  encoding="utf-8")
    for issue in failures:
        print("[FAIL]", issue)
    for key in sorted(new)[:20]:
        print("[NEW]", entries[key])
    return int(bool(new or failures))


if __name__ == "__main__":
    try:
        sys.exit(main())
    except (OSError, ValueError) as exc:
        sys.exit(f"[FAIL] Incomplete conflict audit: {exc}")
