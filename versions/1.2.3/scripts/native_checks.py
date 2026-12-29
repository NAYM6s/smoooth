"""Validate active Surge and Shadowrocket directives, including detached profiles."""
import re

from groups import APP_ICONS, APP_ORDER
from routing import ACL, BROKER, DOWNLOAD_URL, IP_CHECK, SCOPED_ROUTES, process_rules, priority_rules
from settings import Layout, MODULE_SOURCES, VERSIONED
from surge_download import download_rules

_DEFAULTS = {"节点选择": "自动选择", **dict.fromkeys(APP_ICONS, "🇺🇲 美国节点")}
_CUSTOM = {"IPCheck": "IP检测", "HKBank": "香港银行", "Software": "软件分流",
           "OpenAI": "OpenAI", "Claude": "Claude", "Gemini": "Google Gemini"}
_LINKED = ("General", "Host", "Proxy Group", "Rule")


def _require(condition, message: str) -> None:
    if not condition:
        raise ValueError(message)


def _sections(text: str, path: str) -> dict[str, list[str]]:
    # A header mentioned in a comment is not a section. A DoH #proxy fragment
    # and a #!include directive are both significant and must survive parsing.
    sections = {}
    current = None
    forbidden = ("bypass-tun", ".mrs", ".yaml", "geosite,", "chinamax")
    if path.startswith("Shadowrocket/"):
        forbidden += ("policy-path", "include-other-group", "icon-url")
    elif path.endswith((".dconf", ".sgmodule")):
        forbidden += ("policy-path",)
    for n, raw in enumerate(text.splitlines(), 1):
        line = raw.strip()
        if not line or (line.startswith("#") and not line.startswith("#!include")):
            continue
        header = re.fullmatch(r"\[([^\[\]]+)\]", line)
        if header:
            current = header[1]
            _require(current not in sections, f"{path}:{n} duplicate [{current}]")
            sections[current] = []
        else:
            _require(current is not None, f"{path}:{n} directive outside a section")
            _require(not any(bad in line.lower() for bad in forbidden), f"{path}:{n} forbidden syntax")
            sections[current].append(line)
    return sections


def _pairs(lines: list[str], context: str) -> dict[str, str]:
    result = {}
    for line in lines:
        key, _, value = map(str.strip, line.partition("="))
        _require(key and value and key not in result, f"{context} invalid or duplicate key {key}")
        result[key] = value
    return result


def _general(client: str, lines: list[str]) -> None:
    settings = _pairs(lines, f"{client} [General]")
    expected = {"ipv6": "false", "udp-policy-not-supported-behaviour": "REJECT"}
    if client == "Surge":
        expected["ipv6-vif"] = "disabled"
        expected["proxy-test-url"] = "http://cp.cloudflare.com/generate_204"
        direct = ["encrypted-dns-server"]
    else:
        expected.update({"prefer-ipv6": "false", "dns-direct-system": "false",
                         "dns-fallback-system": "false", "dns-direct-fallback-proxy": "true"})
        direct = ["direct-dns-server", "proxy-dns-server"]
        for key in ("dns-server", "fallback-dns-server"):
            entries = settings.get(key, "").split(",")
            _require(all(re.fullmatch(r"https://[^#\s]+#proxy", s.strip()) for s in entries),
                     f"{client} {key} must use proxied DoH")
    for key, value in expected.items():
        _require(settings.get(key) == value, f"{client} expected {key} = {value}")
    for key in direct:
        entries = settings.get(key, "").split(",")
        _require(all(re.fullmatch(r"https://[^#\s]+", s.strip()) for s in entries),
                 f"{client} {key} must use direct DoH")


def _groups(client: str, lines: list[str], names: list[str], policies: set[str]) -> None:
    definitions = _pairs(lines, f"{client} [Proxy Group]")
    _require(list(definitions) == names, f"{client} group names or order changed")
    for name, definition in definitions.items():
        where = f"{client} group {name}"
        kind, *parts = map(str.strip, definition.split(","))
        members = [part for part in parts if "=" not in part]
        opts = _pairs([part for part in parts if "=" in part], where)
        _require(kind in {"select", "url-test"} and not {"policy-path", "hidden"} & opts.keys(),
                 f"{where} invalid visible group")
        for member in members:
            _require(member in policies and member != name, f"{where} invalid member {member}")
        if "policy-regex-filter" in opts:
            try:
                re.compile(opts["policy-regex-filter"])
            except re.error as exc:
                raise ValueError(f"{where} invalid regex: {exc}") from exc
            if client == "Surge":
                _require(opts.get("include-other-group", "").strip('"') == "订阅节点",
                         f"{where} missing subscription reference")
        else:
            _require(members and "include-other-group" not in opts, f"{where} invalid static members")
        if "policy-select-name" in opts:
            _require(opts["policy-select-name"] in members, f"{where} invalid policy-select-name")
        if name in _DEFAULTS:
            default = _DEFAULTS[name]
            _require(members and members[0] == default, f"{where} first choice must be {default}")
            if client == "Shadowrocket":
                _require(opts.get("policy-select-name") == default, f"{where} wrong default")
        if name in APP_ICONS:
            _require(kind == "select" and tuple(members) == APP_ORDER, f"{where} incorrect app choices")


def _rules(client: str, lines: list[str], policies: set[str], layout: Layout) -> list[str]:
    surge = client == "Surge"
    final = "FINAL,漏网之鱼,dns-failed" if surge else "FINAL,漏网之鱼"
    _require(lines and lines[-1] == final, f"{client} missing {final}")
    flags = ["no-resolve", "update-interval=86400"] if surge else []
    custom = []
    # Commas in a logical rule also delimit its nested predicates. Accept only the
    # scoped Surge rules emitted by this release, never a domain-only substitute.
    expected_scoped = process_rules(client)
    for route in SCOPED_ROUTES:
        matches = [r for r in lines if route.host in r]
        expected = [route.rule(client)] if surge else []
        _require(matches == expected, f"{client} invalid {route.target} process scope")
    for n, rule in enumerate(lines[:-1], 1):
        where = f"{client} [Rule] #{n}"
        if rule.startswith("AND,"):
            _require(rule in expected_scoped and rule.rsplit(",", 1)[1] in policies,
                     f"{where} invalid logical rule")
            continue
        parts = [part.strip() for part in rule.split(",")]
        _require(len(parts) >= 3 and parts[0] != "FINAL" and parts[1], f"{where} malformed rule")
        kind, source, target, *options = parts
        _require(target in policies, f"{where} unknown target {target}")
        if kind == "RULE-SET" and not (surge and source == "LAN"):
            _require(source.startswith("https://") and source.endswith(".list") and options == flags,
                     f"{where} invalid remote ruleset")
            if source.startswith(f"{layout.cdn}/rules/"):
                custom.append(rule)

    def remote(url: str, target: str) -> str:
        return ",".join(["RULE-SET", url, target, *flags])

    expected = [remote(f"{layout.cdn}/rules/{client}/{key}.list", dest)
                for key, dest in _CUSTOM.items()]
    _require(custom == expected, f"{client} custom ruleset URL, target or priority changed")
    ipcheck = lines.index(expected[0])
    checks = remote(IP_CHECK, "IP检测")
    broker = remote(f"{BROKER}/{client}/Broker.list", "Broker")
    _require(lines.count(broker) == 1
             and lines[ipcheck + 1:lines.index(broker)] == [checks, *priority_rules(client)]
             and not any(r.startswith("DOMAIN-KEYWORD,antigravity,") for r in lines),
             f"{client} invalid priority rules between IP checks and finance")
    media = remote(f"{ACL}/ChinaMedia.list", "国内媒体")
    proxy = remote(f"{ACL}/ProxyGFWlist.list", "节点选择")
    _require(lines.count(media) == lines.count(proxy) == 1 and lines.index(media) < lines.index(proxy),
             f"{client} ChinaMedia must precede ProxyGFWlist")
    gemini = "DOMAIN,robinfrontend-pa.googleapis.com,Google Gemini"
    ai = next((i for i, r in enumerate(lines) if r.split(",")[2] == "AI平台"), -1)
    _require(lines.count(gemini) == 1 and ipcheck < lines.index(gemini) < ai,
             f"{client} missing or misplaced Gemini API rule")
    lan_prefix = [remote(f"{ACL}/LocalAreaNetwork.list", "局域网")]
    if surge:
        lan = [r for r in lines if r.startswith("RULE-SET,LAN,")]
        early = "RULE-SET,LAN,局域网,no-resolve"
        late = "RULE-SET,LAN,局域网"
        lan_prefix.insert(0, early)
        _require(lan == [early, late]
                 and lines[-3:-1] == [late, "GEOIP,CN,China Max,no-resolve"],
                 "Surge LAN must defer DNS until just before GEOIP")
    controls = ["DOMAIN-SUFFIX,ip.cn,China Max", "DOMAIN-SUFFIX,ip138.com,China Max"]
    _require(lines[:ipcheck] == lan_prefix + controls, f"{client} LAN and controls must precede IP checks")
    first_ai = lines.index(expected[len(MODULE_SOURCES)])
    _require(first_ai < lines.index(expected[-1]) < ai, f"{client} incorrect AI priority")
    download = download_rules() if surge else [remote(DOWNLOAD_URL, "软件分流")]
    start = lines.index(expected[2]) + 1
    _require(lines[start:first_ai] == download and all(lines.count(rule) == 1 for rule in download),
             f"{client} unexpected Download.list content or position")
    _require(sum(line.startswith("RULE-SET,https://") for line in lines) == (26 if surge else 27)
             and (not surge or not any(DOWNLOAD_URL in line for line in lines)),
             f"{client} unexpected external rulesets")
    return custom[:len(MODULE_SOURCES)]


def validate_native(files: dict[str, str], visible_names: list[str], layout: Layout = VERSIONED) -> None:
    _require(len(set(visible_names)) == len(visible_names) == 35, "Expected 35 visible groups")
    for client in ("Surge", "Shadowrocket"):
        path = f"{client}/{layout.name}.conf"
        profile = _sections(files[path], path)
        _require(set(_LINKED) | {"MITM"} <= profile.keys(), f"{path} missing required sections")
        _require(not profile.get("Proxy"), f"{path} embedded proxies")
        _require(_pairs(profile["MITM"], path).get("enable") == "false", f"{path} MITM enabled")
        _general(client, profile["General"])
        policies = set(visible_names) | {"DIRECT", "REJECT"}
        groups = profile["Proxy Group"]
        if client == "Shadowrocket":
            policies.add("PROXY")
        else:
            _require(groups, "Surge missing subscription group")
            subscription, *groups = groups
            _require(re.fullmatch(r"订阅节点\s*=\s*select,\s*policy-path=<YOUR_SUBSCRIPTION_URL>,"
                                  r"\s*update-interval=86400,\s*hidden=true", subscription),
                     "Surge missing hidden subscription placeholder")
        _groups(client, groups, visible_names, policies)
        custom = _rules(client, profile["Rule"], policies, layout)
        if client == "Surge":
            _detached(files, profile, custom, layout)


def _detached(files: dict[str, str], full: dict[str, list[str]], custom: list[str], layout: Layout) -> None:
    base = f"Surge/{layout.name}"
    remote, local, module = (base + ext for ext in ("-Routing.dconf", "-Local.conf", "-Rules.sgmodule"))
    url = f"{layout.cdn}/{remote}"
    _require(files[remote].startswith(f"#!MANAGED-CONFIG {url} interval=86400 strict=false\n"),
             f"{remote} invalid managed URL or interval")
    # Compare parsed directives so validation of the full profile also covers
    # the remote sections. Only the private shell owns the subscription and MITM.
    core = {section: full[section] for section in _LINKED}
    core["Proxy Group"] = full["Proxy Group"][1:]
    _require(_sections(files[remote], remote) == core, f"{remote} differs from public routing")
    shell = {section: [f"#!include {url}"] for section in _LINKED}
    shell["Proxy Group"].insert(0, full["Proxy Group"][0])
    shell.update({"Proxy": [], "MITM": full["MITM"]})
    _require(_sections(files[local], local) == shell, f"{local} invalid private shell or includes")
    urls = [s for s in files[module].splitlines() if s.startswith("#!url=")]
    _require(urls == [f"#!url={layout.cdn}/{module}"], f"{module} wrong URL")
    _require(_sections(files[module], module) == {"Rule": custom}, f"{module} custom rules differ")
