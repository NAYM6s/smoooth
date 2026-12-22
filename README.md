# Smoooth

**Current release [1.1.3](versions/1.1.3/)** · [Changelog](CHANGELOG.md) · [Checksums](SHA256SUMS)

Use your own proxy subscription with the configuration for your client. These URLs stay the same across releases. If you use a URL containing `/versions/`, switch once to the matching link below to follow future releases.

| Client | Configuration |
| --- | --- |
| Clash / Mihomo / Stash | [YAML override](https://cdn.jsdelivr.net/gh/NAYM6s/smoooth@main/Clash/Smoooth.yml) |
| FlClash | [JS override](https://cdn.jsdelivr.net/gh/NAYM6s/smoooth@main/FlClash/Smoooth.js) |
| Surge | [Detached](https://cdn.jsdelivr.net/gh/NAYM6s/smoooth@main/Surge/Smoooth-Local.conf) / [Full](https://cdn.jsdelivr.net/gh/NAYM6s/smoooth@main/Surge/Smoooth.conf) |
| Shadowrocket | [Profile](https://cdn.jsdelivr.net/gh/NAYM6s/smoooth@main/Shadowrocket/Smoooth.conf) |

For Surge, replace `<YOUR_SUBSCRIPTION_URL>` in a private copy. The detached profile updates its [routing rules](https://cdn.jsdelivr.net/gh/NAYM6s/smoooth@main/Surge/Smoooth-Routing.dconf) separately. To migrate an existing private copy, update all four `#!include` URLs to that routing file. An optional [rules module](https://cdn.jsdelivr.net/gh/NAYM6s/smoooth@main/Surge/Smoooth-Rules.sgmodule) is also available.
