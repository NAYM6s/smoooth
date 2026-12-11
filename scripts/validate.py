#!/usr/bin/env python3
"""
Strict validator for NAYM6s/smoooth:
  1. Zero forbidden control characters (catches \x08 from unescaped \b)
  2. Public-repo secret guard (forbids real subscription URLs and MITM private keys)
  3. Clash YAML syntax, single-quoted regex safety, 1-to-1 provider/rule parity
  4. Surge & Shadowrocket format purity, regex compilation, policy target integrity
  5. FlClash JS syntax, provider parity, and Node.js runtime test (when node is present)
"""

from pathlib import Path
import re
import shutil
import subprocess
import sys

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(Path(__file__).resolve().parent))
from build import CONFIG_NAME, REPO_CDN  # noqa: E402


def check_no_control_chars(path: Path, text: str) -> None:
    for idx, ch in enumerate(text):
        c = ord(ch)
        if (c < 0x20 and c not in (0x09, 0x0A, 0x0D)) or (0x7F <= c <= 0x9F):
            raise AssertionError(f"{path}: forbidden control char U+{c:04X} at offset {idx}")


def check_no_secrets(path: Path, text: str) -> None:
    if re.search(r"policy-path\s*=\s*https?://", text, re.I):
        raise AssertionError(f"{path}: real subscription URL found in public repo!")
    if re.search(r"ca-p12\s*=\s*MII", text):
        raise AssertionError(f"{path}: private MITM ca-p12 certificate found in public repo!")
    if re.search(r"ca-passphrase\s*=\s*\S+", text, re.I):
        raise AssertionError(f"{path}: private MITM ca-passphrase found in public repo!")
    if re.search(r"/api/v1/client/subscribe|[?&]token=[a-zA-Z0-9_-]{16,}", text, re.I):
        raise AssertionError(f"{path}: personal subscription URL/token leaked!")
    if re.search(r"ghp_[A-Za-z0-9]{20,}|github_pat_[A-Za-z0-9_]{20,}|-----BEGIN [A-Z ]*PRIVATE KEY-----", text):
        raise AssertionError(f"{path}: private token or key leaked!")


def validate_clash() -> None:
    path = ROOT / "Clash" / f"{CONFIG_NAME}.yml"
    text = path.read_text(encoding="utf-8")
    check_no_control_chars(path, text)
    check_no_secrets(path, text)

    for lno, line in enumerate(text.splitlines(), 1):
        for m in re.finditer(r'"([^"]*)"', line):
            if "\\" in m.group(1):
                raise AssertionError(f"{path}:{lno}: backslash inside double quotes: {line}")

    try:
        import yaml  # type: ignore
        data = yaml.safe_load(text)
        assert isinstance(data, dict)
    except ImportError:
        pass

    pg_names = re.findall(r'^\s*-\s*name:\s*"([^"]+)"', text, re.M)
    assert len(pg_names) == len(set(pg_names)), "Duplicate proxy-group name in Clash/{CONFIG_NAME}.yml"
    valid_targets = set(pg_names) | {"DIRECT", "REJECT"}

    for m in re.finditer(r"(?:exclude-filter|filter):\s*'([^']+)'", text):
        re.compile(m.group(1))

    rp_sec = text[text.index("rule-providers:"):text.index("\nrules:")]
    rules_sec = text[text.index("\nrules:"):]
    rp_keys = re.findall(r"^  ([a-zA-Z0-9_-]+):", rp_sec, re.M)
    rs_refs = re.findall(r"RULE-SET,([a-zA-Z0-9_-]+),", rules_sec)
    assert len(rp_keys) == len(set(rp_keys)), "Duplicate rule-provider key in Clash/{CONFIG_NAME}.yml"
    assert set(rp_keys) == set(rs_refs), f"Clash provider mismatch: {set(rp_keys) ^ set(rs_refs)}"

    for line in rules_sec.splitlines():
        s = line.strip()
        if s.startswith("- "):
            parts = s[2:].split(",")
            target = parts[-2] if parts[-1] == "no-resolve" else parts[-1]
            assert target in valid_targets, f"Unknown Clash rule target '{target}' in: {s}"

    print(f"[ok] Clash/{CONFIG_NAME}.yml ({len(pg_names)} groups, {len(rp_keys)} providers)")


def validate_conf(rel_path: str, is_shadowrocket: bool) -> None:
    path = ROOT / rel_path
    text = path.read_text(encoding="utf-8")
    check_no_control_chars(path, text)
    check_no_secrets(path, text)

    pg_sec = text[text.index("[Proxy Group]"):text.index("[Rule]")]
    rule_end = text.index("[Host]", text.index("[Rule]")) if is_shadowrocket else text.index("[MITM]")
    rule_sec = text[text.index("[Rule]"):rule_end]

    groups = []
    for line in pg_sec.splitlines():
        s = line.strip()
        if s and not s.startswith("#") and "=" in s:
            groups.append(s.split("=", 1)[0].strip())
    assert len(groups) == len(set(groups)), f"Duplicate group in {rel_path}"

    valid_policies = set(groups) | {"DIRECT", "REJECT"}
    if is_shadowrocket:
        valid_policies.add("PROXY")
        for forbidden in ("policy-path", "include-other-group", "icon-url"):
            assert forbidden not in text, f"Forbidden Surge syntax '{forbidden}' in {rel_path}"
    else:
        assert "bypass-tun" not in text, f"Legacy bypass-tun in {rel_path}"

    for line in pg_sec.splitlines():
        s = line.strip()
        if not s or s.startswith("#") or "=" not in s:
            continue
        _, rhs = s.split("=", 1)
        rm = re.search(r"policy-regex-filter=([^,]+)", rhs)
        if rm:
            re.compile(rm.group(1).strip())
        for p in [x.strip() for x in rhs.split(",")[1:]]:
            if "=" in p:
                if p.startswith("policy-select-name="):
                    sel = p.split("=", 1)[1].strip()
                    assert sel in valid_policies, f"Invalid policy-select-name '{sel}' in {rel_path}"
                continue
            assert p in valid_policies, f"Unknown group member '{p}' in {rel_path}: {s}"

    for line in rule_sec.splitlines():
        s = line.strip()
        if not s or s.startswith("#") or s.startswith("["):
            continue
        assert ".mrs" not in s and ".yaml" not in s and "GEOSITE," not in s, (
            f"Non-native Clash rule syntax in {rel_path}: {s}"
        )
        parts = [x.strip() for x in s.split(",")]
        target = parts[1] if parts[0] == "FINAL" else parts[2]
        assert target in valid_policies, f"Unknown target '{target}' in {rel_path}: {s}"

    print(f"[ok] {rel_path} ({len(groups)} groups)")


def validate_flclash() -> None:
    path = ROOT / "FlClash" / f"{CONFIG_NAME}.js"
    text = path.read_text(encoding="utf-8")
    check_no_control_chars(path, text)
    check_no_secrets(path, text)

    rp_sec = text[text.index('config["rule-providers"]'):text.index('config["rules"]')]
    rules_sec = text[text.index('config["rules"]'):]
    rp_keys = re.findall(r'^\s*"([a-zA-Z0-9_-]+)":\s*mkProvider', rp_sec, re.M)
    rs_refs = re.findall(r'"RULE-SET,([a-zA-Z0-9_-]+),', rules_sec)
    assert len(rp_keys) == len(set(rp_keys)), "Duplicate FlClash provider key"
    assert set(rp_keys) == set(rs_refs), f"FlClash provider mismatch: {set(rp_keys) ^ set(rs_refs)}"

    node_bin = shutil.which("node")
    if node_bin:
        test_js = f"""
        const fs = require('fs');
        const code = fs.readFileSync({str(path)!r}, 'utf8');
        const fn = new Function(code + '; return main;')();
        const mock = {{
          proxies: [
            {{ name: '剩余流量：100GB', type: 'trojan', server: 'info.test' }},
            {{ name: '🇭🇰 HongKong [1.0]', type: 'trojan', server: 'hk.example.com', 'skip-cert-verify': false }},
            {{ name: '🇺🇸 USA [1.0]', type: 'trojan', server: 'us.example.com', 'skip-cert-verify': false }},
            {{ name: '🇺🇸 US-Home [10.0][限速]', type: 'trojan', server: 'us2.example.com', 'skip-cert-verify': false }},
            {{ name: '🇹🇼 Taiwan [1.0]', type: 'trojan', server: 'tw.example.com', 'skip-cert-verify': false }},
            {{ name: '🇸🇬 Singapore [1.0]', type: 'trojan', server: 'sg.example.com', 'skip-cert-verify': false }},
            {{ name: '🇯🇵 Japan [1.0]', type: 'trojan', server: 'jp.example.com', 'skip-cert-verify': false }},
            {{ name: '🇬🇧 UK [1.0]', type: 'trojan', server: 'uk.example.com', 'skip-cert-verify': false }},
          ]
        }};
        const out = fn(mock);
        const names = new Set(out['proxy-groups'].map(g => g.name));
        if (names.has('🇰🇷 韩国节点')) throw new Error('Empty KR group should have been pruned!');
        for (const g of out['proxy-groups']) {{
          if (!g.proxies || g.proxies.length === 0) throw new Error('Empty group: ' + g.name);
        }}
        const outEmpty = fn({{ proxies: [] }});
        for (const g of outEmpty['proxy-groups']) {{
          if (!g.proxies || g.proxies.length === 0) throw new Error('Empty fallback group: ' + g.name);
        }}
        """
        res = subprocess.run([node_bin, "-e", test_js], capture_output=True, text=True)
        if res.returncode != 0:
            raise AssertionError(f"FlClash JS Node test failed:\n{res.stderr}")
        print(f"[ok] FlClash/{CONFIG_NAME}.js (Node runtime + empty-region test passed, {len(rp_keys)} providers)")
    else:
        print(f"[ok] FlClash/{CONFIG_NAME}.js (static checks passed, {len(rp_keys)} providers)")


def validate_rulesets() -> None:
    for p in sorted((ROOT / "rules").rglob("*")):
        if not p.is_file():
            continue
        text = p.read_text(encoding="utf-8")
        check_no_control_chars(p, text)
        check_no_secrets(p, text)
        if p.parent.name == "Shadowrocket":
            assert "PROCESS-NAME," not in text, f"PROCESS-NAME leaked into {p}"
        if p.suffix == ".yaml":
            assert "payload:" in text, f"Missing payload: header in {p}"
    print("[ok] All rules/{Clash,Surge,Shadowrocket}/* validated")


def validate_agent_docs() -> None:
    targets = [ROOT / "AGENTS.md"]
    for folder in (".agents", "docs"):
        d = ROOT / folder
        if d.exists():
            targets.extend(sorted(p for p in d.rglob("*") if p.is_file()))
    for p in targets:
        if not p.exists():
            continue
        text = p.read_text(encoding="utf-8")
        check_no_control_chars(p, text)
        check_no_secrets(p, text)
    # Verify every rule under .agents/rules/*.md starts with YAML trigger frontmatter
    rules_dir = ROOT / ".agents" / "rules"
    if rules_dir.exists():
        for rp in sorted(rules_dir.glob("*.md")):
            rt = rp.read_text(encoding="utf-8")
            assert rt.startswith("---\n") and re.search(r"^trigger:\s*(always_on|glob|manual|model_decision)\b", rt, re.M), (
                f"{rp}: Antigravity rule must start with valid YAML trigger frontmatter!"
            )
    print(f"[ok] Antigravity workspace files ({len(targets)} files) validated")


def validate_surge_detached() -> None:
    routing_url = f"{REPO_CDN}/Surge/{CONFIG_NAME}-Routing.dconf"

    # 1. Validate remote detached routing core
    dconf = ROOT / "Surge" / f"{CONFIG_NAME}-Routing.dconf"
    dtext = dconf.read_text(encoding="utf-8")
    check_no_control_chars(dconf, dtext)
    check_no_secrets(dconf, dtext)
    assert dtext.startswith(f"#!MANAGED-CONFIG {routing_url} interval=86400 strict=false\n"), (
        f"{dconf}: missing or mismatched #!MANAGED-CONFIG header"
    )
    assert not re.search(r"^\[MITM\]\s*$", dtext, re.M), f"Forbidden [MITM] section in {dconf}"
    for forbidden in ("policy-path", "bypass-tun", ".mrs", ".yaml", "GEOSITE,"):
        assert forbidden not in dtext, f"Forbidden token '{forbidden}' in {dconf}"

    pg_sec = dtext[dtext.index("\n[Proxy Group]\n"):dtext.index("\n[Rule]\n")]
    rule_sec = dtext[dtext.index("\n[Rule]\n"):]

    groups = []
    for line in pg_sec.splitlines():
        s = line.strip()
        if s and not s.startswith("#") and "=" in s:
            groups.append(s.split("=", 1)[0].strip())
    assert len(groups) == 33, f"Expected 33 visible groups in {dconf}, got {len(groups)}"
    assert len(groups) == len(set(groups)), f"Duplicate group in {dconf}"

    valid_policies = set(groups) | {"DIRECT", "REJECT", "订阅节点"}
    for line in pg_sec.splitlines():
        s = line.strip()
        if not s or s.startswith("#") or "=" not in s:
            continue
        _, rhs = s.split("=", 1)
        rm = re.search(r"policy-regex-filter=([^,]+)", rhs)
        if rm:
            re.compile(rm.group(1).strip())
        for p in [x.strip() for x in rhs.split(",")[1:]]:
            if "=" in p:
                continue
            assert p in valid_policies, f"Unknown group member '{p}' in {dconf}: {s}"

    for line in rule_sec.splitlines():
        s = line.strip()
        if not s or s.startswith("#") or s.startswith("["):
            continue
        parts = [x.strip() for x in s.split(",")]
        target = parts[1] if parts[0] == "FINAL" else parts[2]
        assert target in valid_policies, f"Unknown target '{target}' in {dconf}: {s}"

    print(f"[ok] Surge/{CONFIG_NAME}-Routing.dconf ({len(groups)} visible groups)")

    # 2. Validate minimal local private shell
    local_conf = ROOT / "Surge" / f"{CONFIG_NAME}-Local.conf"
    ltext = local_conf.read_text(encoding="utf-8")
    check_no_control_chars(local_conf, ltext)
    check_no_secrets(local_conf, ltext)
    assert "policy-path=<YOUR_SUBSCRIPTION_URL>" in ltext, f"{local_conf}: missing sanitized placeholder"
    assert "[MITM]" in ltext and "enable = false" in ltext, f"{local_conf}: MITM must default to disabled"
    include_count = ltext.count(f"#!include {routing_url}")
    assert include_count == 4, f"{local_conf}: expected 4 #!include directives, found {include_count}"
    print(f"[ok] Surge/{CONFIG_NAME}-Local.conf (4 remote #!include sections)")


def main() -> None:
    validate_rulesets()
    validate_clash()
    validate_conf(f"Surge/{CONFIG_NAME}.conf", is_shadowrocket=False)
    validate_surge_detached()
    validate_conf(f"Shadowrocket/{CONFIG_NAME}.conf", is_shadowrocket=True)
    validate_flclash()
    sgm = ROOT / "Surge" / f"{CONFIG_NAME}-Rules.sgmodule"
    sgm_text = sgm.read_text(encoding="utf-8")
    check_no_control_chars(sgm, sgm_text)
    check_no_secrets(sgm, sgm_text)
    print(f"[ok] Surge/{CONFIG_NAME}-Rules.sgmodule validated")
    validate_agent_docs()
    print("ALL VALIDATIONS PASSED!")


if __name__ == "__main__":
    try:
        main()
    except Exception as exc:
        print(f"[FAIL] {exc}", file=sys.stderr)
        sys.exit(1)
