"""Read each custom list once. Keep first-match order and reject ambiguous input."""
import ipaddress
import re
from pathlib import Path

from settings import ROOT, SOURCES

_TYPES = {"DOMAIN", "DOMAIN-SUFFIX", "DOMAIN-KEYWORD", "PROCESS-NAME", "IP-CIDR", "IP-CIDR6"}
_LABEL = re.compile(r"[a-z0-9_](?:[a-z0-9_-]{0,61}[a-z0-9_])?")


def normalize(line: str) -> str:
    fields = [field.strip() for field in line.split(",")]
    if len(fields) < 2 or fields[0] not in _TYPES or not fields[1]:
        raise ValueError("expected a supported rule type and a nonempty value")
    kind, value, *flags = fields
    if kind in ("IP-CIDR", "IP-CIDR6"):
        if flags not in ([], ["no-resolve"]) or "/" not in value:
            raise ValueError("expected a CIDR and optionally no-resolve")
        network = ipaddress.ip_network(value)
        if network.version != (6 if kind == "IP-CIDR6" else 4):
            raise ValueError("wrong address family")
        value = str(network)
    elif flags:
        raise ValueError("unexpected extra fields")
    elif kind in ("DOMAIN", "DOMAIN-SUFFIX"):
        value = value.lower()
        if len(value) > 253 or not all(_LABEL.fullmatch(part) for part in value.split(".")):
            raise ValueError("invalid domain (use ASCII or punycode)")
    elif kind == "DOMAIN-KEYWORD":
        if any(c.isspace() or c in "/:" for c in value):
            raise ValueError("invalid domain keyword")
        value = value.lower()
    return ",".join([kind, value, *flags])


def parse_source(path: Path) -> list[str]:
    rows = {}
    for number, raw in enumerate(path.read_text(encoding="utf-8-sig").splitlines(), 1):
        line = raw.partition("#")[0].strip()
        if not line:
            continue
        try:
            row = normalize(line)
            kind, value = row.split(",")[:2]
            if path.stem == "IPCheck" and kind.startswith("DOMAIN") and any(
                value == site or value.endswith("." + site) for site in ("ip.cn", "ip138.com")
            ):
                raise ValueError("domestic comparison sites must stay direct")
        except ValueError as exc:
            raise ValueError(f"{path.name}:{number}: {exc}") from exc
        rows[row] = None
    if not rows:
        raise ValueError(f"{path.name}: no active rules")
    return list(rows)


def read_sources(root: Path = ROOT) -> dict[str, list[str]]:
    return {name: parse_source(root / "sources" / f"{name}.txt") for name in SOURCES}


def dns_keys(rows: list[str]) -> list[str]:
    prefixes = {"DOMAIN": "", "DOMAIN-SUFFIX": "+."}
    return [
        prefixes[kind] + value
        for kind, value, *_ in (row.split(",") for row in rows)
        if kind in prefixes
    ]
