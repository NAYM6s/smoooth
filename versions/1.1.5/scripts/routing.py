"""Ordered first-match routes and their rule providers for all four clients."""

from dataclasses import dataclass
from typing import Iterator, Union

from settings import Layout, VERSIONED

CDN = "https://cdn.jsdelivr.net/gh"
ACL = f"{CDN}/ACL4SSR/ACL4SSR@master/Clash"
META = f"{CDN}/MetaCubeX/meta-rules-dat@meta/geo"
BM7 = f"{CDN}/blackmatrix7/ios_rule_script@master/rule"
BROKER = f"{CDN}/forecho/broker-rules@main/rule"
IP_CHECK = f"{CDN}/onepiece-studio/merry@main/Surge/IPCheck.list"
UPDATE_INTERVAL = 86400

# Keep these exceptions exact. Other Google API hosts can serve unrelated apps.
GEMINI_HOSTS = (
    "daily-cloudcode-pa.googleapis.com",
    "aicode.googleapis.com",
    "jetski-webchannel.googleapis.com",
    "antigravity.google",
    "antigravity.googleapis.com",
)
GEMINI_SIGNAL = "signaler-pa.googleapis.com"
GEMINI_PROCESS = "/Applications/Gemini.app/Contents/MacOS/Gemini"
APPLE_LOCATION = "gspe1-ssl.ls.apple.com"


def gemini_signal_rule(client: str) -> str:
    """Scope the shared signaling host to the Gemini executable on macOS."""
    process = {"Surge": "PROCESS-NAME", "Clash": "PROCESS-PATH"}[client]
    return f"AND,((DOMAIN,{GEMINI_SIGNAL}),({process},{GEMINI_PROCESS})),Google Gemini"


@dataclass(frozen=True)
class RuleSet:
    key: str
    target: str
    url: str
    behavior: str = "classical"

    def provider(self, layout: Layout = VERSIONED) -> dict:
        extension = self.url.rsplit(".", 1)[-1]
        return {
            "type": "http",
            "behavior": self.behavior,
            "format": {"list": "text", "yaml": "yaml", "mrs": "mrs"}[extension],
            "url": self.url,
            "path": f"./ruleset/{layout.name}/{self.key}.{extension}",
            "interval": UPDATE_INTERVAL,
        }

    def rule(self, client: str) -> str:
        if client == "Clash":
            suffix = ",no-resolve" if self.behavior == "ipcidr" else ""
            return f"RULE-SET,{self.key},{self.target}{suffix}"
        suffix = f",no-resolve,update-interval={UPDATE_INTERVAL}" if client == "Surge" else ""
        return f"RULE-SET,{self.url},{self.target}{suffix}"


def _routes(client: str, layout: Layout) -> Iterator[Union[RuleSet, str]]:
    """Keep regional overrides before broad lists. FlClash shares the Clash table."""
    clash = client == "Clash"
    ext = "yaml" if clash else "list"
    local = f"{layout.cdn}/rules/{client}"

    def bm7(name: str) -> str:
        return f"{BM7}/{client}/{name}/{name}.{ext}"

    # 1. Software and LAN
    yield RuleSet("software", "软件分流", f"{local}/Software.{ext}")
    yield RuleSet("download", "软件分流", f"{ACL}/Download.list")
    if client == "Surge":
        # Match LAN literals and .local without looking up every public hostname.
        yield "RULE-SET,LAN,局域网,no-resolve"
    yield RuleSet("lan", "局域网", f"{ACL}/LocalAreaNetwork.list")
    if clash:
        yield "GEOSITE,private,局域网"
        yield "GEOIP,private,局域网,no-resolve"

    # 2. IP / DNS checks
    yield RuleSet("ipcheck-custom", "IP检测", f"{local}/IPCheck.{ext}")
    if clash:
        yield RuleSet("ipcheck", "IP检测", f"{META}/geosite/category-ip-geo-detect.mrs", "domain")
    else:
        yield RuleSet("ipcheck", "IP检测", IP_CHECK)

    # 3. Finance
    yield RuleSet("broker", "Broker", f"{BROKER}/{client}/Broker.{ext}")
    yield RuleSet("hkbank", "香港银行", f"{local}/HKBank.{ext}")
    yield RuleSet("bank-ext", "香港银行", f"{BROKER}/{client}/Bank.{ext}")
    if clash:
        yield RuleSet("crypto", "币圈专用", f"{META}/geosite/category-cryptocurrency.mrs", "domain")
    else:
        yield RuleSet("crypto", "币圈专用", bm7("Cryptocurrency"))

    # 4. Ads
    yield RuleSet("ads", "广告拦截", f"{ACL}/BanAD.list")
    yield RuleSet("programad", "应用净化", f"{ACL}/BanProgramAD.list")

    # 5. AI providers
    yield RuleSet("openai", "OpenAI", bm7("OpenAI"))
    yield "DOMAIN-KEYWORD,openai,OpenAI"
    yield RuleSet("claude", "Claude", bm7("Claude"))
    yield "DOMAIN-KEYWORD,anthropic,Claude"
    yield "DOMAIN-KEYWORD,claude,Claude"
    # Specific Google APIs take precedence over both the old keyword and AI.list.
    for host in GEMINI_HOSTS:
        yield f"DOMAIN,{host},Google Gemini"
    yield "DOMAIN-KEYWORD,antigravity,Claude"
    yield "DOMAIN-SUFFIX,clau.de,Claude"
    yield "DOMAIN-SUFFIX,claude.com,Claude"
    yield "DOMAIN-SUFFIX,claudeusercontent.com,Claude"
    yield RuleSet("gemini", "Google Gemini", bm7("Gemini"))
    yield "DOMAIN,robinfrontend-pa.googleapis.com,Google Gemini"
    if client in ("Clash", "Surge"):
        yield gemini_signal_rule(client)
    yield "DOMAIN,aistudio.google.com,Google Gemini"
    yield "DOMAIN,notebooklm.google.com,Google Gemini"
    yield "DOMAIN-SUFFIX,notebooklm.google,Google Gemini"
    yield RuleSet("ai", "AI平台", f"{ACL}/Ruleset/AI.list")
    yield "DOMAIN-SUFFIX,grok.com,AI平台"
    yield "DOMAIN-SUFFIX,x.ai,AI平台"
    yield "DOMAIN-SUFFIX,cursor.com,AI平台"
    yield "DOMAIN-SUFFIX,cursor.sh,AI平台"

    # 6. International services
    yield RuleSet("telegram", "Telegram", f"{ACL}/Telegram.list")
    if clash:
        yield "GEOSITE,telegram,Telegram"
    yield RuleSet("twitter", "Twitter", f"{ACL}/Ruleset/Twitter.list")
    yield RuleSet("whatsapp", "Whatsapp", f"{ACL}/Ruleset/Whatsapp.list")
    yield RuleSet("fcm", "谷歌FCM", f"{ACL}/Ruleset/GoogleFCM.list")
    yield RuleSet("youtube", "油管视频", bm7("YouTube"))
    yield "DOMAIN-KEYWORD,youtube,油管视频"
    if not clash:
        yield RuleSet("netflix", "国外媒体", bm7("Netflix"))
    # ProxyMedia includes this one Apple location host. Leave the rest in place.
    yield f"DOMAIN,{APPLE_LOCATION},苹果服务"
    yield RuleSet("proxymedia", "国外媒体", f"{ACL}/ProxyMedia.list")
    if clash:
        yield "GEOSITE,netflix,国外媒体"
    yield RuleSet("microsoft", "微软服务", bm7("Microsoft"))
    if clash:
        yield "GEOSITE,microsoft,微软服务"
    yield RuleSet("apple", "苹果服务", f"{ACL}/Apple.list")
    yield RuleSet("gfw", "节点选择", f"{ACL}/ProxyGFWlist.list")

    # 7. Domestic services and direct routing
    yield RuleSet("chinamedia", "国内媒体", f"{ACL}/ChinaMedia.list")
    yield RuleSet("china-domain", "China Max", f"{ACL}/ChinaDomain.list")
    if clash:
        yield "GEOSITE,geolocation-cn,China Max"
        yield RuleSet("china-ip", "China Max", f"{META}/geoip/cn.mrs", "ipcidr")
    if client == "Surge":
        # Resolve only unmatched hosts here. Preserve private names and the CN IP fallback.
        yield "RULE-SET,LAN,局域网"
    yield "GEOIP,CN,China Max,no-resolve"

    # 8. Catch-all
    if clash:
        yield "MATCH,漏网之鱼"
    else:
        yield "FINAL,漏网之鱼,dns-failed" if client == "Surge" else "FINAL,漏网之鱼"


def _compiled(client, embedded, layout):
    """For local imports, expand just the project's own lists in their original slots."""
    for route in _routes(client, layout):
        if embedded is None or not isinstance(route, RuleSet) or not route.url.startswith(layout.cdn + "/"):
            yield route
            continue
        name = route.url.rsplit("/", 1)[1].split(".")[0]
        for row in embedded[name]:
            kind, value, *flags = row.split(",")
            if client == "Shadowrocket" and kind == "PROCESS-NAME":
                continue
            yield ",".join([kind, value, route.target, *flags])


def clash_providers(embedded=None, layout: Layout = VERSIONED) -> dict[str, dict]:
    providers = {}
    for route in _compiled("Clash", embedded, layout):
        if isinstance(route, RuleSet):
            if route.key in providers:
                raise ValueError(f"Duplicate provider key: {route.key}")
            providers[route.key] = route.provider(layout)
    return providers


def clash_rules(embedded=None, layout: Layout = VERSIONED) -> list[str]:
    return [r.rule("Clash") if isinstance(r, RuleSet) else r for r in _compiled("Clash", embedded, layout)]


def native_rules(client: str, embedded=None, layout: Layout = VERSIONED) -> str:
    if client not in ("Surge", "Shadowrocket"):
        raise ValueError(f"Unsupported native client: {client}")
    return "\n".join(r.rule(client) if isinstance(r, RuleSet) else r for r in _compiled(client, embedded, layout))


def module_rules(layout: Layout = VERSIONED) -> str:
    return "\n".join(
        r.rule("Surge") for r in _routes("Surge", layout)
        if isinstance(r, RuleSet) and r.url.startswith(f"{layout.cdn}/rules/Surge/")
    )
