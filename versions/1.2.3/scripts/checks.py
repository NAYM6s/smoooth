"""Release checks run on the candidate in memory before writing any configuration."""
import json
import re
import shutil
import subprocess

from flclash_rules import media_rules
from groups import APP_ICONS, APP_ORDER
from native_checks import validate_native
from serialization import load_yaml
from settings import AI_SOURCES, Layout, ROOT, SOURCES, VERSIONED
from sources import dns_keys, read_sources

_CONTROLS = re.compile(r"[\x00-\x08\x0b\x0c\x0e-\x1f\x7f-\x9f]")
_SECRET = re.compile(
    r"policy-path\s*=\s*https?://|ca-(?:p12|passphrase)\s*=\s*\S+"
    r"|/api/v[0-9]+/client/subscribe|[?&]token=[A-Za-z0-9_-]{16,}"
    r"|(?:ghp_|github_pat_)[A-Za-z0-9_]{20,}|-----BEGIN [A-Z ]*PRIVATE KEY-----", re.I,
)


def require(condition, message: str):
    if not condition:
        raise ValueError(message)


def check_public(path: str, text: str):
    for pattern, label in ((_CONTROLS, "control character"), (_SECRET, "possible secret")):
        match = pattern.search(text)
        if match:
            line = text.count("\n", 0, match.start()) + 1
            raise ValueError(f"{path}:{line}: {label}")


def run_flclash(script: str) -> dict:
    node = shutil.which("node")
    require(node, "Node.js is required for FlClash runtime checks")
    result = subprocess.run(
        [node, str(ROOT / "scripts/check_flclash.js")], input=script, text=True,
        capture_output=True, timeout=12, encoding="utf-8",
    )
    require(result.returncode == 0, f"FlClash runtime check failed: {result.stderr.strip()}")
    return json.loads(result.stdout)


def _network(client: str, config: dict, keys: list[str]):
    dns, tun = config["dns"], config["tun"]
    require(config["ipv6"] is False and dns["ipv6"] is False, f"{client}: IPv6")
    require(tun["enable"] and tun["strict-route"] and set(tun["dns-hijack"]) == {"any:53", "tcp://any:53"},
            f"{client}: TUN / DNS hijack")
    require(dns["enable"] and dns["respect-rules"] and dns["enhanced-mode"] == "fake-ip"
            and dns["listen"] == "127.0.0.1:1053", f"{client}: DNS settings")
    for name, group in (("nameserver", "DNS 自动选择"), ("fallback", "节点选择")):
        require(len(dns[name]) >= 2 and all(
            re.fullmatch(r"https://[^#\s]+#" + group, entry) for entry in dns[name]
        ), f"{client}: {name} must use {group}")
    policy = dns["nameserver-policy"]
    local = "geosite:private,geolocation-cn"
    require(list(policy) == keys + [local] and all(policy[key] == dns["nameserver"] for key in keys),
            f"{client}: IPCheck DNS policy mismatch")
    require(policy[local] == dns["direct-nameserver"] == dns["proxy-server-nameserver"]
            and all(re.fullmatch(r"https://[^#\s]+", url) for url in policy[local]),
            f"{client}: direct DNS policy mismatch")


def check_flclash_routes(clash, fl, local=False):
    original, actual = clash["rule-providers"], fl["rule-providers"]
    require(fl["rules"] == clash["rules"] and list(actual) == list(original), "FlClash routing mismatch")
    inline = {"chinamedia": media_rules()}
    if not local:
        for name, rows in read_sources().items():
            inline["ipcheck-custom" if name == "IPCheck" else name.lower()] = rows
    require(inline.keys() <= actual.keys(), "Missing embedded FlClash provider")
    for key, provider in original.items():
        expected = ({"type": "inline", "behavior": "classical", "payload": inline[key]}
                    if key in inline else provider)
        require(actual[key] == expected, f"FlClash provider mismatch: {key}")


def _mihomo(files: dict[str, str], keys: list[str], layout: Layout) -> list[str]:
    text = files[f"Clash/{layout.name}.yml"]
    for line in text.splitlines():
        if line.strip().startswith(("filter:", "exclude-filter:")):
            require(line.partition(":")[2].strip().startswith("'"), "Unquoted regex")
    clash = load_yaml(text)
    fl = run_flclash(files[f"FlClash/{layout.name}.js"])
    for client, config in (("Clash", clash), ("FlClash", fl)):
        _network(client, config, keys)
    groups = clash["proxy-groups"]
    names = [g["name"] for g in groups]
    require(len(set(names)) == len(names) == 36 and names[-1] == "DNS 自动选择"
            and [g["name"] for g in groups if g.get("hidden")] == [names[-1]], "Clash group layout")
    require([g["name"] for g in fl["proxy-groups"]] == names, "FlClash group layout")
    targets = set(names) | {"DIRECT", "REJECT"}
    for group, dynamic in zip(groups, fl["proxy-groups"]):
        name = group["name"]
        if name in APP_ICONS:
            require(group.get("proxies") == list(APP_ORDER) and group["type"] == dynamic["type"] == "select",
                    f"Incorrect app choices: {name}")
        if "proxies" in group:
            members = group["proxies"]
            require(members and set(members) <= targets - {name} and dynamic["proxies"] == members,
                    f"Unexpected group members: {name}")
        else:
            require(group["include-all-proxies"] and group["include-all-providers"]
                    and group["exclude-type"] == "Direct", f"{name} filter")
            for key in ("filter", "exclude-filter"):
                if key in group:
                    re.compile(group[key])
    providers, rules = clash["rule-providers"], clash["rules"]
    check_flclash_routes(clash, fl)
    refs = [r.split(",")[1] for r in rules if r.startswith("RULE-SET,")]
    require(list(providers) == refs, "Provider order, duplication or reference mismatch")
    require(rules[-1] == "MATCH,漏网之鱼" and "GEOSITE,geolocation-cn,China Max" in rules,
            "Invalid China or final routing")
    for rule in rules:
        target = rule.removesuffix(",no-resolve").split(",")[-1]
        require(target in targets and not rule.lower().startswith("geosite,cn,"), f"Invalid route: {rule}")
    for key, provider in providers.items():
        require("chinamax" not in provider["url"].lower()
                and provider["path"].startswith(f"./ruleset/{layout.name}/"), f"Invalid provider {key}")
    for key, source in (("hkbank", "HKBank"), ("software", "Software"), ("ipcheck-custom", "IPCheck")):
        require(providers[key]["url"] == f"{layout.cdn}/rules/Clash/{source}.yaml", f"Invalid {key} URL")
    for source in AI_SOURCES:
        require(providers[source.lower()]["url"] == f"{layout.cdn}/rules/Clash/{source}.yaml",
                f"Invalid {source} URL")
    return names[:-1]


def validate_release(files: dict[str, str], layout: Layout = VERSIONED):
    require(len(files) == 7 + 3 * len(SOURCES), "Incomplete client or ruleset output")
    for path, text in files.items():
        check_public(path, text)
    for pattern in ("sources/*.txt", "sources/*.list", "sources/*.json", "templates/*.in", "scripts/*.py", "scripts/*.js", "scripts/*.swift", "tests/*.py", "*.md"):
        for path in ROOT.glob(pattern):
            check_public(str(path), path.read_text(encoding="utf-8"))
    sources = read_sources()
    for name, rows in sources.items():
        data = load_yaml(files[f"rules/Clash/{name}.yaml"])
        require(data == {"payload": rows}, f"Clash: incorrect {name} payload")
        for client in ("Surge", "Shadowrocket"):
            raw = files[f"rules/{client}/{name}.list"]
            actual = [line for line in raw.splitlines() if line and not line.startswith("#")]
            expected = [r for r in rows if client == "Surge" or not r.startswith("PROCESS-NAME,")]
            require(actual == expected, f"{client}: incorrect {name} payload")
    names = _mihomo(files, dns_keys(sources["IPCheck"]), layout)
    validate_native(files, names, layout)
