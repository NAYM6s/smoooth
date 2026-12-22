"""Shared policy order, defaults, icons and subscription filters for all four clients."""

from dataclasses import dataclass
from urllib.parse import quote


def _icon(asset: str) -> str:
    filename = asset.lower().replace(" ", "_") + "_3d.png"
    return (
        "https://cdn.jsdelivr.net/gh/microsoft/fluentui-emoji@1ffb34c752ecf5d402f04cfb4b392c77f57c54bc/"
        f"assets/{quote(asset)}/3D/{filename}"
    )


_FLAGS = (
    "https://cdn.jsdelivr.net/gh/pengchujin/tower@425b0a7acce67b19f442d01a0722c2ae4cf8a477/"
    "Rulesets/PolicyGroupIcons/ac7e0eb3259eb62aa6100c435607e2fe03896a97/"
)
_TEST_HOST = "cp.cloudflare.com/generate_204"
_INTERVAL = 300
# Reuse probe results longer on FlClash and Surge. Keep refresh of rule lists independent.
_TEST_INTERVAL = 600
_DNS_TEST_INTERVAL = 900

# These fragments are shared by Python, JavaScript and the native config formats.
# Subscription metadata is excluded. Price, multiplier and speed tags are allowed.
_INFO = (
    r"官网|流量|剩余|到期|过期|套餐|订阅|重置|traffic|expire|expired|subscription|reset|official|website"
)
_AUTO_EXCLUDE = (
    _INFO + r"|俄罗斯|俄羅斯|印度|印尼|尼日利亚|阿根廷|土耳其|巴西|墨西哥|沙特|迪拜|越南|菲律宾|泰国"
    r"|马来西亚|澳洲|澳大利亚|新西兰|英国|德国|法国|意大利|加拿大"
)


@dataclass(frozen=True)
class _Group:
    name: str
    icon: str
    members: tuple[str, ...] = ()  # First member is the default. Empty means a subscription filter.
    include: str = ""
    exclude: str = ""
    tolerance: int = 0  # Positive values select url-test.
    shadow_proxy: bool = False  # Add Shadowrocket's built-in PROXY option.

    @property
    def kind(self) -> str:
        return "url-test" if self.tolerance else "select"


HK, US, TW = "🇭🇰 香港节点", "🇺🇲 美国节点", "🇹🇼 台湾节点"
SG, JP, KR = "🇸🇬 狮城节点", "🇯🇵 日本节点", "🇰🇷 韩国节点"
OTHER = "🌍 其他地区"


def _region(name: str, flag: str, include: str, tolerance: int = 50) -> _Group:
    return _Group(name, _FLAGS + flag + ".png", include=include, exclude=_INFO, tolerance=tolerance)


_REGIONS = (
    _region(HK, "hk", r"🇭🇰|香港|港|\bHK\b|\bHKG\b|Hong[ -]?Kong"),
    _region(
        US, "us",
        r"🇺🇸|🇺🇲|美国|美|波特兰|达拉斯|俄勒冈|凤凰城|费利蒙|硅谷|拉斯维加斯|洛杉矶|圣何塞|"
        r"圣克拉拉|西雅图|芝加哥|\bUS\b|\bUSA\b|United[ -]?States|America|Los[ -]?Angeles|"
        r"New[ -]?York|San[ -]?Francisco|rack",
        tolerance=150,
    ),
    _region(TW, "cn", r"🇹🇼|🇼🇸|台湾|台灣|台|新北|彰化|\bTW\b|\bTWN\b|Taiwan|Taipei"),
    _region(SG, "sg", r"🇸🇬|新加坡|坡|狮城|新国|\bSG\b|\bSGP\b|Singapore"),
    _region(JP, "jp", r"🇯🇵|日本|川日|东京|大阪|泉日|埼玉|沪日|深日|\bJP\b|\bJPN\b|Japan|Tokyo|Osaka"),
    _region(KR, "kr", r"🇰🇷|韩国|韓|韩|首尔|\bKR\b|\bKOR\b|Korea"),
)
_MAJOR = tuple(region.name for region in _REGIONS)
_OTHER_EXCLUDE = "|".join([_INFO] + [region.include for region in _REGIONS])

SELECT, AUTO, MANUAL = "节点选择", "自动选择", "手动切换"
_APP_ORDER = (US, HK, SG, TW, JP, KR, SELECT, MANUAL)


def _select(name: str, icon: str, members: tuple[str, ...], *, shadow_proxy: bool = True) -> _Group:
    return _Group(name, _icon(icon), members, shadow_proxy=shadow_proxy)


def _app(name: str, icon: str, default: str, *extras: str, shadow_proxy: bool = True) -> _Group:
    """Keep the default first, then the common choices, then group-specific options."""
    choices = tuple(option for option in _APP_ORDER if option != default)
    return _select(name, icon, (default, *choices, *extras), shadow_proxy=shadow_proxy)


_VISIBLE = (
    _select(SELECT, "Rocket", (AUTO, *_MAJOR, OTHER, MANUAL, "DIRECT")),
    _Group(AUTO, _icon("Recycling symbol"), exclude=_AUTO_EXCLUDE, tolerance=50),
    _Group(MANUAL, _icon("Rocket"), exclude=_INFO, shadow_proxy=True),
    _app("Broker", "Chart increasing", HK),
    _app("香港银行", "Bank", "DIRECT", AUTO),
    _app("币圈专用", "Coin", TW, OTHER),
    _app("OpenAI", "Robot", US),
    _app("Claude", "Sparkles", US),
    _app("Google Gemini", "Large blue diamond", US),
    _app("AI平台", "Speech balloon", US),
    _app("Telegram", "Airplane", SELECT),
    _app("Twitter", "Dove", SELECT),
    _app("Whatsapp", "Speech balloon", SELECT),
    _app("油管视频", "Video camera", SELECT),
    _app("国外媒体", "Globe showing europe-africa", SELECT, OTHER),
    _app("谷歌FCM", "Loudspeaker", SELECT, OTHER),
    _app("微软服务", "Circled m", "DIRECT", OTHER),
    _app("苹果服务", "Red apple", "DIRECT", OTHER),
    _app("软件分流", "Desktop computer", "DIRECT", OTHER),
    _app("IP检测", "Magnifying glass tilted left", SELECT, AUTO, OTHER, "DIRECT"),
    _app("国内媒体", "Globe showing asia-australia", "DIRECT", OTHER, shadow_proxy=False),
    _select("China Max", "Bullseye", ("DIRECT",), shadow_proxy=False),
    _select("局域网", "House", ("DIRECT",), shadow_proxy=False),
    _select("广告拦截", "Stop sign", ("REJECT", "DIRECT"), shadow_proxy=False),
    _select("应用净化", "Leaf fluttering in wind", ("REJECT", "DIRECT"), shadow_proxy=False),
    _app("漏网之鱼", "Fish", SELECT, OTHER, "DIRECT"),
    *_REGIONS,
    _Group(OTHER, _icon("Globe showing americas"), exclude=_OTHER_EXCLUDE),
)
_DNS = _Group("DNS 自动选择", "", exclude=_AUTO_EXCLUDE, tolerance=50)


def clash_groups(*, flclash: bool = False) -> list[dict]:
    """Build fresh objects for the YAML profile and the FlClash runtime."""
    groups = []
    for group in (*_VISIBLE, _DNS):
        data: dict = {"name": group.name, "type": group.kind}
        if group.members:
            data["proxies"] = list(group.members)
        else:
            data["include-all-proxies"] = True
            data["include-all-providers"] = True
            data["exclude-type"] = "Direct"
            if group.include:
                data["filter"] = "(?i)" + group.include
            # Use the union of positive filters for OTHER. No lookahead is needed.
            data["exclude-filter"] = f"(?i)({group.exclude})"
        if group.tolerance:
            interval = _INTERVAL
            if flclash:
                interval = _DNS_TEST_INTERVAL if group is _DNS else _TEST_INTERVAL
            data.update(url="https://" + _TEST_HOST, interval=interval, tolerance=group.tolerance, lazy=True)
        if group is _DNS:
            data["hidden"] = True
        else:
            data["icon"] = group.icon
        groups.append(data)
    return groups


def native_groups(client: str) -> str:
    """Return the visible portion of [Proxy Group] for a native client."""
    if client not in ("Surge", "Shadowrocket"):
        raise ValueError(f"Unknown native client: {client}")
    shadow = client == "Shadowrocket"
    lines = []
    for group in _VISIBLE:
        fields = [group.kind, *group.members]
        if shadow and group.shadow_proxy:
            # Keep a final DIRECT fallback last.
            index = len(fields) - 1 if fields[-1] == "DIRECT" else len(fields)
            fields.insert(index, "PROXY")
        if group.members:
            if shadow:
                fields.append("policy-select-name=" + group.members[0])
        else:
            if not shadow:
                fields.append('include-other-group="订阅节点"')
            if group.tolerance:
                # Surge uses proxy-test-url in [General], not the legacy per-group URL.
                if shadow:
                    fields.append("url=http://" + _TEST_HOST)
                fields.extend((f"interval={_INTERVAL if shadow else _TEST_INTERVAL}",
                               f"tolerance={group.tolerance}"))
                if shadow:
                    fields.append("timeout=5")
            match = f"({group.include}).*" if group.include else ""
            fields.append(f"policy-regex-filter=(?i)^(?!.*({group.exclude})).*{match}$")
        if not shadow:
            fields.append("icon-url=" + group.icon)
        lines.append(f"{group.name} = {', '.join(fields)}")
    return "\n".join(lines)
