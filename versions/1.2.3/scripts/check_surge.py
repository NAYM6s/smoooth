"""Read-only Surge Mac checks. Rule explanations can trigger DNS lookups."""
import argparse
import json
import shutil
import subprocess
import sys
from pathlib import Path

from groups import APP_ICONS, APP_ORDER, AUTO, HK, JP, KR, MANUAL, OTHER, SELECT, SG, TW, UK, US, native_groups
from routing import APPLE_LOCATION, SCOPED_ROUTES
from settings import VERSION

CLI = "/Applications/Surge.app/Contents/Applications/surge-cli"
REGIONS = {HK, JP, KR, OTHER, SG, TW, UK, US}
GROUPS = ["订阅节点"] + [line.partition(" = ")[0] for line in native_groups("Surge").splitlines()]
# Keep the sample hosts independent of how the rules are expressed. A suffix
# replacing an exact match must still route both the apex and its subdomains.
PROBES = {
    "hatch.metaaivm.com": "Muse",
    "hatch-api.meta.ai": "Muse",
    "api.meta.ai": "Muse",
    "meta.graph.meta.com": "Muse",
    "chatgpt.com": "OpenAI",
    "auth.openai.com": "OpenAI",
    "api.anthropic.com": "Claude",
    "colab.research.google.com": "Google Gemini",
    "geminiweb-pa.clients.google.com": "Google Gemini",
    "geminiweb-pa.clients6.google.com": "Google Gemini",
    "antigravity-pa.googleapis.com": "Google Gemini",
    "notebooklm-pa.googleapis.com": "Google Gemini",
    "h-netflix.online-metrix.net": "国外媒体",
    "download.visualstudio.microsoft.com": "软件分流",
    "packages.microsoft.com": "软件分流",
    "cdn.winget.microsoft.com": "软件分流",
    "officecdn.microsoft.com": "微软服务",
    "ip.cn": "China Max",
    "ip138.com": "China Max",
    "robinfrontend-pa.googleapis.com": "Google Gemini",
    "daily-cloudcode-pa.googleapis.com": "Google Gemini",
    "aicode.googleapis.com": "Google Gemini",
    "jetski-webchannel.googleapis.com": "Google Gemini",
    "stitch.googleapis.com": "Google Gemini",
    "antigravity.googleapis.com": "Google Gemini",
    "antigravity.google": "Google Gemini",
    "www.antigravity.google": "Google Gemini",
    APPLE_LOCATION: "苹果服务",
    "www.icloud.com": "苹果服务",
    "swcdn.apple.com": "软件分流",
    "tv.apple.com": "国外媒体",
    "np-edge.itunes.apple.com": "国外媒体",
    "play-edge.itunes.apple.com": "国外媒体",
    "music.youtube.com": "油管视频",
    "bilibili.tv": "国外媒体",
    "www.bilibili.com": "国内媒体",
    "upos-hz-mirrorakam.akamaized.net": SELECT,
    "www.hsbc.com.hk": "香港银行",
    "firebase-settings.crashlytics.com": SELECT,
    "cdn.optimizely.com": SELECT,
    "cache.agilebits.com": SELECT,
    "browserleaks.com": "IP检测",
    "192.168.1.1": "局域网",
}


def check(read):
    """Print only public group names, probe hosts and counts, never CLI values."""
    failed = False

    def report(ok, label):
        nonlocal failed
        print("[OK]" if ok else "[FAIL]", label)
        failed = failed or not ok

    status = read("status")
    groups = {g["name"]: g for g in read("policy-group", "list")["groups"]}
    # Local copies are often renamed. Require the core selectors in that case.
    if not status["profile"].lower().startswith("smoooth") and not {SELECT, AUTO, MANUAL} <= groups.keys():
        print("[FAIL] 未识别出 Smoooth 配置。")
        return 1
    report(status["mode"] == "rule", "Smoooth 规则模式")

    resources = read("external-resource", "list")["defines"]
    # Download.list is now embedded at its original software routing position.
    for kind, label, expected in (("ruleset", "规则集", 26), ("policy-group", "订阅", 1)):
        items = [item for item in resources if item["type"] == kind]
        ready = sum(item.get("ready") is True for item in items)
        report(ready == len(items) == expected, f"{label}就绪 {ready}/{len(items)}，预期 {expected}")
        if kind == "ruleset" and len(items) == expected + 1:
            print("请检查是否仍引用旧版 Download.list，或有额外模块加载了规则集。")

    # Saved selections can differ from the first choice. Check their validity separately.
    mismatches = [name for name in APP_ICONS
                  if tuple(o["name"] for o in (groups.get(name, {}).get("options") or [])) != APP_ORDER]
    report(not mismatches, f"应用组选项顺序 {len(APP_ICONS) - len(mismatches)}/{len(APP_ICONS)}")
    if mismatches:
        print("请更新并重载关联配置，以下组的选项与发布版不一致", "、".join(mismatches))

    selected = {g.get("selected") for g in groups.values()}
    for name in GROUPS:
        group = groups.get(name, {})
        enabled = [o["name"] for o in (group.get("options") or []) if o.get("enabled") is True]
        if not enabled and name in REGIONS and name not in selected and group:
            print(f"[WARN] {name} 暂无可用成员，当前未选中")
            continue
        choice = group.get("selected")
        valid = bool(choice) and choice in enabled and choice != "SUBSTITUTE"
        if not valid or name in ("订阅节点", SELECT, MANUAL, AUTO, OTHER):
            report(valid, f"{name} 启用成员 {len(enabled)}，" + ("选择有效" if valid else "缺少有效选择"))

    def check_route(label, result, target, excluded=None):
        steps = result["steps"]
        final = result["final"]
        first = steps[0]["group"] if steps else None
        if target is None:
            # Other processes may follow different rules, even if they share an exit.
            report(bool(first) and first != excluded, f"{label} 首跳不应为 {excluded}")
        else:
            report(first == target, f"{label} 首跳应为 {target}")
        if target in {"局域网", "China Max"}:
            report(final == "DIRECT", f"{label} {target}直连")
            return
        explicit_direct = steps and steps[-1].get("selected") == "DIRECT"
        if not final or final in ("SUBSTITUTE", "REJECT") or (final == "DIRECT" and not explicit_direct):
            report(False, f"{label} 出口无效或意外回退直连")
        elif final == "DIRECT":
            print(f"[WARN] {label} 已选择直连")
        if any("DNS lookup" in note and "RULE-SET LAN" in note for note in result["notes"]):
            report(False, f"{label} 提前触发 LAN 解析，请检查 no-resolve")

    for host, target in PROBES.items():
        check_route(host, read("rule", "explain", host), target)
    # This negative control can legitimately reach the late LAN/IP fallback.
    host = "www.ecolab.com"
    steps = read("rule", "explain", host)["steps"]
    report(bool(steps) and steps[0]["group"] != "Google Gemini", f"{host} 首跳不应为 Google Gemini")
    for scope in SCOPED_ROUTES:
        host = scope.host
        for path, target in ((scope.process, scope.target), ("/usr/bin/curl", None)):
            app = Path(path).name
            result = read("rule", "explain", host, "process-path=" + path)
            check_route(f"{host} ({app})", result, target, excluded=scope.target)

    if failed:
        print(f"请确认已加载 Smoooth {VERSION} 并等待订阅和规则集就绪后复查。")
    return int(failed)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--cli", default=shutil.which("surge-cli") or CLI, help="surge-cli 可执行文件路径")
    args = parser.parse_args(argv)

    def read(*command):
        proc = subprocess.run([args.cli, "--raw", *command], capture_output=True, check=True, timeout=15)
        return json.loads(proc.stdout)

    try:
        return check(read)
    except (OSError, subprocess.SubprocessError, ValueError, KeyError, TypeError, AttributeError):
        # CLI replies and exception messages can contain private URLs or node names.
        print("无法读取 Surge 状态，请检查客户端运行状态及 surge-cli 的 --raw 支持。", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
