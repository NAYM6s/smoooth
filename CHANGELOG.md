# Changelog

## [1.2.3](versions/1.2.3/) · 2026-12-29

- Added a Muse selector between Google Gemini and AI平台. It uses the same ten choices, starting with the US region. Existing group order, defaults, DNS and transport settings are unchanged.
- Routed four exact hosts to Muse across all clients. On macOS, Surge and compatible Clash cores also route `graph.facebook.com` to Muse when the process path matches. Other apps and Shadowrocket keep the existing route for that shared host.
- Added first-match and process checks for Muse. [Upgrade notes](versions/1.2.3/README.md) cover the full and detached profiles, shared manual selection and rollback. These routing changes do not implement WebSocket recovery.

## [1.2.2](versions/1.2.2/) · 2026-12-28

- Embedded all 22 download rules in the Surge full and detached profiles. Three shorter URL searches reduce unnecessary matching work for BitTorrent and 360. Rule order, the software selector and other clients are unchanged. Adapted from [ACL4SSR](https://github.com/ACL4SSR/ACL4SSR/blob/641b39c699024bb2f3815fed2a0e20acae58ab98/Clash/Download.list) under [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/).
- The standard Surge profile now has 26 external rulesets. The daily audit flags any changes to the upstream download rules for review. Release checks compare [matching behavior and performance](versions/1.2.2/README.md#check-surge-download-performance) against the source snapshot.
- Refresh and reload the linked routing file or merge the updated rules into a private copy of the full profile. Updating the optional module alone will leave the old download rules in place. [1.2.1](versions/1.2.1/) remains available for rollback.

## [1.2.1](versions/1.2.1/) · 2026-12-28

- Fixed an iQIYI URL expression that FlClash skipped. The [adapted ChinaMedia list](versions/1.2.1/sources/ChinaMedia.flclash.list) retains all 39 rules from [ACL4SSR](https://github.com/ACL4SSR/ACL4SSR/blob/524095ad7b655144e210ca1f8a8cd3b742f9bc3d/Clash/ChinaMedia.list) under [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/).
- Embedded ChinaMedia and six project lists in the FlClash JS override, reducing HTTP rule providers from 27 to 20. Refresh the [stable JS override](README.md) for these seven lists. Network interruptions can still affect the remaining downloads.
- Added [local native parsing checks](versions/1.2.1/README.md#verify-flclash-on-macos) for the override and expanded classical rules. The daily online audit checks snapshot drift and URL regex syntax.
- Kept the same rule order, exits, DNS, IPv6 and UDP settings. The other clients retain their existing routing. [1.2.0](versions/1.2.0/) remains available for rollback.

## [1.2.0](versions/1.2.0/) · 2026-12-25

- Replaced nine archived AI rule URLs with [project-managed lists](versions/1.2.0/sources/). OpenAI and Claude now use specific Sentry tenants. The OpenAI list no longer claims entire shared services, AS20473 or two legacy IPs. IP-only and shared-host traffic can follow later rules.
- Added exact Google Gemini overrides for both Gemini web API hosts, Antigravity and NotebookLM. Colab uses dedicated domain rules so Ecolab no longer follows Google Gemini. The two macOS process conditions remain in place.
- Routed only `h-netflix.online-metrix.net` ahead of the banking SDK suffix. Other tenants keep their banking rules. The domestic comparison sites `ip.cn` and `ip138.com` now precede external IP check lists.
- Moved Visual Studio downloads, Microsoft packages and the WinGet CDN to software routing. Office CDN remains with Microsoft. These downloads can now consume traffic on a different region or subscription member.
- Added daily archive, ownership, MRS header and first-match checks, including negative keyword cases and an advisory AI comparison. The [Surge verification tool](versions/1.2.0/README.md#verify-surge-on-macos) now checks 44 cases.
- Added [optional Microsoft-only Hong Kong trials](versions/1.2.0/README.md#compare-surge-smart-in-private-copies). Standard groups, US-first ordering, automatic testing, DNS, IPv6 and UDP settings are unchanged.

Refresh the [stable files](README.md) and external rules. Detached Surge users should update and reload the linked routing file. Keep private subscription settings local. The standalone rules module still covers only the original three rule families. [1.1.7](versions/1.1.7/) remains available for rollback.

## [1.1.7](versions/1.1.7/) · 2026-12-25

- Stitch requests to `stitch.googleapis.com` follow Google Gemini across all clients. Only that exact host matches, regardless of which app makes the request.
- The macOS Gemini executable's requests to `speechs3proto2-pa.googleapis.com` now follow Google Gemini in Surge, Clash and FlClash. Other processes keep the previous routing. Shadowrocket omits the process rule.
- The 1Password cache host `cache.agilebits.com` follows the main selector alongside the main 1Password site. Other AgileBits hosts retain their existing routes.
- The [Surge check](versions/1.1.7/README.md#verify-surge-on-macos) now covers 29 cases. The conflict baseline includes four intentional overlaps where the new Gemini rules take priority over generic Google matching.

Group choices, automatic testing, DNS and network settings remain unchanged. Refresh the [stable override or profile](README.md). For detached Surge profiles, update and reload the linked routing file. The custom rules module alone does not include these changes. [1.1.6](versions/1.1.6/) remains available for rollback.

## [1.1.6](versions/1.1.6/) · 2026-12-23

- LAN and IP checks run first. Specific exceptions take priority over finance, advertising and software lists. Software downloads still precede general Apple and Microsoft traffic. Apple location stays with Apple Services and Apple TV stays with international media.
- Google Gemini handles `antigravity.google` and its subdomains. Four Google API hosts remain exact matches. The former catch-all Antigravity keyword for Claude has been removed.
- The main selector handles `crashlytics.com` and its subdomains plus the exact host `cdn.optimizely.com`, even when a bank app calls them. Hong Kong banking sites keep their own group.
- Domestic media precedes the general proxy list. International media handles `bilibili.tv` and its subdomains. The exact host `upos-hz-mirrorakam.akamaized.net` retains the main selector.
- The new [domain audit](versions/1.1.6/README.md#check-domain-conflicts) compares ordered overlaps and checks first matches on release runs and every Monday. The Surge runtime check covers 25 cases.

Group order, default selections, DNS, IPv6 and UDP settings are unchanged. Refresh the [stable configuration](README.md) or update and reload the linked Surge routing file. The optional custom rules module alone cannot apply all priority changes. Restore [1.1.5](versions/1.1.5/) to revert.

## [1.1.5](versions/1.1.5/) · 2026-12-23

- Google Gemini now handles five exact Antigravity endpoints before general keyword and proxy rules. These are `daily-cloudcode-pa.googleapis.com`, `aicode.googleapis.com`, `jetski-webchannel.googleapis.com`, `antigravity.google` and `antigravity.googleapis.com`. Shared storage and other Google APIs keep their existing routing.
- The shared host `signaler-pa.googleapis.com` follows Google Gemini only for the main macOS Gemini executable at `/Applications/Gemini.app/Contents/MacOS/Gemini` in Surge, Clash and FlClash. Shadowrocket omits this process rule.
- Apple Services takes precedence over the media list for `gspe1-ssl.ls.apple.com` only. Its selected exit remains under user control.

Group choices, DNS and network settings are unchanged. A shared policy keeps related requests together. An automatic group may still change nodes during a session. To hold one exit, choose a specific node in the shared manual selector before starting the session.

Refresh the [stable profile](README.md) or update and reload the linked Surge routing file. The optional custom rules module alone does not carry these changes. Use [1.1.4](versions/1.1.4/) to restore the previous routes.

## [1.1.4](versions/1.1.4/) · 2026-12-23

All 19 regional selectors from Broker through the catch-all now use the same ten choices in Clash, FlClash, Surge and Shadowrocket. Each keeps its own selection and defaults to the US group.

United States → Hong Kong → Singapore → Taiwan → Japan → South Korea → United Kingdom → Other Regions → Manual Selection → DIRECT

- The UK has its own group and is excluded from Other Regions. Manual Selection is now named `手动选择`. The main selector remains available for existing rules and DNS. The 19 selectors no longer include the main or automatic selector, or an extra Shadowrocket PROXY entry.
- The new default includes brokerage, Hong Kong banking, cryptocurrency, Microsoft, Apple, downloads, IP checks, domestic media and catch-all traffic. Large updates can use proxy quota. Choose DIRECT explicitly for any group that should connect directly.
- Domain and process rules, DNS, the LAN and China direct groups, and the ad blocking groups are unchanged. FlClash omits missing inline regions and rejects proxy-first requests when there are no usable inline nodes or providers.
- Refresh the FlClash override or update and reload the linked Surge profile using the [stable URLs](README.md). Saved choices may persist. The [Surge check](versions/1.1.4/README.md#verify-surge-on-macos) compares the option order separately from each current selection. [1.1.3](versions/1.1.3/) retains the earlier defaults.

## [1.1.3](versions/1.1.3/) · 2026-12-22

Telegram, Twitter, WhatsApp, YouTube, international media and Google FCM now use the same choices as the four AI groups.

United States → Hong Kong → Singapore → Taiwan → Japan → South Korea → Node Selection → Manual Switch

The US group is the default for these ten groups. International media and Google FCM also keep Other Regions at the end. Finance, direct, IP check and catch-all defaults are unchanged. Clients may keep saved selections after refreshing the [stable profiles](README.md). To restore the earlier behavior for the six groups, choose Node Selection or use [1.1.2](versions/1.1.2/).

## [1.1.2](versions/1.1.2/) · 2026-12-22

The 19 application and service groups now share the same order across Clash, FlClash, Surge and Shadowrocket. Each keeps its existing default first. The remaining choices follow this order, skipping the default and any unavailable inline regions in FlClash.

United States → Hong Kong → Singapore → Taiwan → Japan → South Korea → Node Selection → Manual Switch

Group-specific options follow the shared choices. The main selector, the 33 visible groups, routing rules and DNS settings are unchanged. Refresh the FlClash override or update and reload the linked Surge profile using the [existing URLs](README.md). [1.1.1](versions/1.1.1/) retains the previous order.

## [1.1.1](versions/1.1.1/) · 2026-12-22

Google Gemini now defaults to the United States in Clash, FlClash, Surge and Shadowrocket. Taiwan remains the next option. Other policy groups, routing rules and [stable URLs](README.md) are unchanged.

Refresh the FlClash override or reload the updated Surge linked profile. If the client remembers a previous choice, select the US group once under Google Gemini. To restore the previous default, select Taiwan or use [1.1.0](versions/1.1.0/).

## [1.1.0](versions/1.1.0/) · 2026-12-22

The [stable downloads](README.md) keep their existing URLs. The 33 visible policy groups keep their order and default exits. All four profiles route only the exact host `robinfrontend-pa.googleapis.com` to Google Gemini ahead of the general AI and proxy lists. Other Google APIs keep their existing rules.

### FlClash

- For FlClash 0.9.7, remove the obsolete TUN address and redundant redirect setting. Drop the unsupported `xudp` field on inline AnyTLS nodes while preserving TLS settings, VLESS options and the source subscription. Nodes downloaded separately by a provider are outside the JS override.
- With no usable inline nodes and no provider, proxy-first groups and the DNS selector now reject connections. Direct-first policies keep their defaults. Partially populated inline subscriptions still omit empty regions.
- Dynamic providers keep native filtering. Cores supporting `empty-fallback` reject traffic to an empty group. Select a populated region or refresh the subscription to restore access.

### Surge

- The first [LAN rule](https://manual.nssurge.com/rules/ruleset.html) uses `no-resolve`. Public names that match a domain rule no longer need a lookup for that LAN check. Unmatched names still reach a second LAN check before the China IP and final rules. A private hostname covered by a higher-priority domain rule follows that rule.
- Use the global proxy test URL. The [optional macOS check](versions/1.1.0/README.md#verify-surge-on-macos) reports missing resources, empty selections, unexpected direct fallback and early LAN lookups. [Surge can use DIRECT for an empty group](https://manual.nssurge.com/policy-groups/overview.html). The check reports the problem without changing live traffic.

### Probe timing and network settings

FlClash and Surge use 600 seconds instead of 300 for automatic and regional latency tests. FlClash's hidden DNS selector uses 900 seconds. Longer intervals reduce repeated probes and can delay detection of a slow node. The switching thresholds and the 24-hour ruleset refresh interval stay unchanged. Client IPv6 settings remain disabled. System IPv6 routes outside the tunnel require a separate check.

### Upgrade and rollback

Refresh the FlClash override or the detached Surge routing file. For a private full Surge profile, merge the new General, Proxy Group and Rule settings into a copy while keeping the private subscription and certificates local. Updating only the custom rules module does not update the main policy groups or LAN rules.

To roll back, select the [1.0.0 JS](versions/1.0.0/FlClash/Smoooth1.0.0.js) or restore the previous private Surge configuration. For a detached setup, use all four versioned includes from the [1.0.0 local template](versions/1.0.0/Surge/Smoooth1.0.0-Local.conf). Stable links continue to follow the active release.

## [1.0.0](versions/1.0.0/)

Introduced stable client and ruleset URLs alongside versioned copies. The archived [checksums](versions/1.0.0/SHA256SUMS) cover the pinned files.
