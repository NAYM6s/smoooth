"""Shared DNS and TUN choices, plus the FlClash-specific interface settings."""
from sources import dns_keys

PRIMARY = ["https://8.8.8.8/dns-query#DNS 自动选择", "https://1.1.1.1/dns-query#DNS 自动选择"]
FALLBACK = ["https://dns.google/dns-query#节点选择", "https://cloudflare-dns.com/dns-query#节点选择"]
DIRECT = ["https://223.5.5.5/dns-query", "https://doh.pub/dns-query"]


def network(ipcheck: list[str], *, mobile: bool = False) -> dict:
    policies = {key: PRIMARY for key in dns_keys(ipcheck)}
    policies["geosite:private,geolocation-cn"] = DIRECT
    dns = {
        "enable": True,
        "listen": "127.0.0.1:1053",
        "ipv6": False,
        "enhanced-mode": "fake-ip",
        "fake-ip-range": "198.18.0.1/16",
        "use-hosts": True,
        "respect-rules": True,
        "fake-ip-filter-mode": "blacklist",
        "fake-ip-filter": [
            "*.lan", "+.local", "+.msftconnecttest.com", "+.msftncsi.com",
            "time.*.com", "ntp.*.com", "+.pool.ntp.org", "+.weixin.com", "+.qq.com",
            "+.push.apple.com", "+.apple.com", "+.icloud.com", "geosite:private", "geosite:geolocation-cn",
        ],
        "default-nameserver": ["223.5.5.5", "119.29.29.29"],
        "proxy-server-nameserver": DIRECT,
        "direct-nameserver": DIRECT,
        "direct-nameserver-follow-policy": True,
        "nameserver": PRIMARY,
        "fallback": FALLBACK,
        "fallback-filter": {"geoip": True, "geoip-code": "CN", "ipcidr": ["240.0.0.0/4", "0.0.0.0/32"]},
        "nameserver-policy": policies,
    }
    tun = {
        "enable": True, "stack": "mixed", "auto-route": True,
        "auto-detect-interface": True, "strict-route": True,
        "dns-hijack": ["any:53", "tcp://any:53"],
    }
    if mobile:
        dns["prefer-h3"] = False
        dns["fake-ip-filter"].extend([
            "+.localhost", "+.home.arpa", "time.*.gov", "captive.apple.com",
            "connectivitycheck.gstatic.com", "connectivitycheck.android.com",
        ])
        tun.update({
            "device": "FlClash", "stack": "gvisor", "mtu": 1280, "inet4-address": ["172.19.0.1/30"],
            "auto-redirect": False, "disable-icmp-forwarding": True,
        })
    return {"ipv6": False, "tun": tun, "dns": dns}
