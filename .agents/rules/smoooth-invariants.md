---
trigger: always_on
---

# Smoooth Hard Invariants

Follow these non-negotiable constraints on every edit in this repository:

## 1. Public Repository Security (Plan A: Sanitized)

- Never commit personal airport subscription URLs, tokens, or Surge `[MITM]` `ca-p12` / `ca-passphrase` private certificates.
- Keep `Surge/Smoooth*.conf` using `<YOUR_SUBSCRIPTION_URL>` and `enable = false` under `[MITM]`.
- Keep Clash, FlClash, and Shadowrocket configs decoupled from hardcoded subscriptions.

## 2. Anti-Leak Guarantees

- Keep IPv6 disabled globally (`ipv6: false` in Clash/FlClash; `ipv6 = false` and `ipv6-vif = disabled` in Surge; `ipv6 = false` and `prefer-ipv6 = false` in Shadowrocket).
- Keep `dns.nameserver` (`#DNS 自动选择`) and `dns.fallback` (`#节点选择`) isolated for failover on Clash/FlClash.
- Keep `udp-policy-not-supported-behaviour = REJECT` on Surge and Shadowrocket.
- Never replace `ACL4SSR/Clash/ChinaDomain.list` + `geolocation-cn` with raw `ChinaMax` or `geosite:cn`, because they misclassify `browserleaks.com` and `whatismyip.com` as direct.

## 3. Policy Group Order & Default Exits

- Preserve the exact order of the 33 visible proxy groups unless the user explicitly asks to reorder them.
- Preserve risk-controlled defaults: `香港银行` -> `DIRECT`, `Broker` -> `🇭🇰 香港节点`, `OpenAI` / `Claude` / `AI平台` -> `🇺🇲 美国节点`, `Google Gemini` / `币圈专用` -> `🇹🇼 台湾节点`, `IP检测` / `漏网之鱼` -> `节点选择`.

## 4. Escaping, Syntax & Validation

- In Python string templates inside `scripts/build.py`, always use raw strings (`r"""..."""` or `rf"""..."""`) so regex `\b` never becomes ASCII backspace (`0x08`).
- In Clash YAML, always wrap `filter` and `exclude-filter` regexes in single quotes (`'...'`) and never use YAML `<<:` merge anchors.
- Never put `.mrs`, `.yaml`, `GEOSITE,`, or `bypass-tun` into Surge or Shadowrocket configs; never put `policy-path`, `include-other-group`, or `icon-url` into Shadowrocket configs.
- After any change to `sources/` or `scripts/`, always run `python3 scripts/build.py && python3 scripts/validate.py` and confirm `ALL VALIDATIONS PASSED!` before finishing.
