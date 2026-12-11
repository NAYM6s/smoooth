# Smoooth Client-Specific Reference

## Clash / Mihomo / Clash Verge Rev / Stash (`Clash/Smoooth<VER>.yml`)
- Subscription-free global override (`include-all-proxies: true`, `exclude-type: "Direct"`).
- `ipv6: false`, `tun.stack: mixed`, `dns.enhanced-mode: fake-ip`, `respect-rules: true`.
- `nameserver` -> `#DNS 自动选择`, `fallback` -> `#节点选择`, `nameserver-policy` puts `IPCheck` domains above `geosite:private,geolocation-cn`.
- Single-quote all regexes; no `<<:` YAML merge anchors.

## FlClash (`FlClash/Smoooth<VER>.js`)
- `const main = (config) => { ... return config; };` JS override.
- `tun.device: "FlClash"`, `tun.stack: "gvisor"`, `mtu: 1280`, `sniffer` enabled, `ntp` enabled.
- Auto-patches `skip-cert-verify: true` for known relay domains (`gomiedns.com`, `gocmydns.com`, `paolu.co`) while keeping self-hosted nodes strict.
- Dynamically prunes empty region groups via `filterExisting()` and falls back safely to `["DIRECT"]` on empty subscriptions.

## Surge iOS & Mac (`Surge/Smoooth<VER>.conf`, `Smoooth<VER>-Local.conf`, `Smoooth<VER>-Routing.dconf`, `Smoooth<VER>-Rules.sgmodule`)
- Detached Profile mode (recommended, Surge iOS 5.22+ / Mac 6.9+): `Smoooth<VER>-Local.conf` holds only `订阅节点` (`policy-path=<YOUR_SUBSCRIPTION_URL>`) and local `[MITM]` (`enable = false`), loading `[General]`, `[Host]`, 33 `[Proxy Group]`s, and `[Rule]` from remote `Smoooth<VER>-Routing.dconf` via `#!include`.
- Standalone template (`Smoooth<VER>.conf`): all-in-one sanitized fallback (`policy-path=<YOUR_SUBSCRIPTION_URL>`, `[MITM] enable = false`).
- `ipv6 = false`, `ipv6-vif = disabled`, `udp-policy-not-supported-behaviour = REJECT`, `tun-excluded-routes` (never `bypass-tun`).
- Native `.list` `RULE-SET` lines with `,no-resolve,update-interval=86400`; ends with `FINAL,漏网之鱼,dns-failed`.

## Shadowrocket (`Shadowrocket/Smoooth<VER>.conf`)
- Decoupled from subscriptions (no `policy-path`, `include-other-group`, or `icon-url`).
- `dns-server` & `fallback-dns-server` append `#proxy`; `dns-direct-system = false`, `dns-fallback-system = false`, `dns-direct-fallback-proxy = true`.
- Uses `policy-regex-filter`, `policy-select-name=...`, and built-in `PROXY` fallback.
- `Software.list` strips `PROCESS-NAME` automatically.
