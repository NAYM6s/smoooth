# Smoooth

**Current release [1.2.0](versions/1.2.0/)** · [Changelog](CHANGELOG.md) · [Checksums](SHA256SUMS)

Use your own proxy subscription with the configuration for your client. These URLs stay the same across releases. If you use a URL containing `/versions/`, switch once to the matching link below to follow future releases.

| Client | Configuration |
| --- | --- |
| Clash / Mihomo / Stash | [YAML override](https://cdn.jsdelivr.net/gh/NAYM6s/smoooth@main/Clash/Smoooth.yml) |
| FlClash | [JS override](https://cdn.jsdelivr.net/gh/NAYM6s/smoooth@main/FlClash/Smoooth.js) |
| Surge | [Detached](https://cdn.jsdelivr.net/gh/NAYM6s/smoooth@main/Surge/Smoooth-Local.conf) / [Full](https://cdn.jsdelivr.net/gh/NAYM6s/smoooth@main/Surge/Smoooth.conf) |
| Shadowrocket | [Profile](https://cdn.jsdelivr.net/gh/NAYM6s/smoooth@main/Shadowrocket/Smoooth.conf) |

For Surge, replace `<YOUR_SUBSCRIPTION_URL>` in a private copy. The detached profile updates its [routing rules](https://cdn.jsdelivr.net/gh/NAYM6s/smoooth@main/Surge/Smoooth-Routing.dconf) separately. To migrate an existing private copy, update all four `#!include` URLs to that routing file. After upgrading, reload the linked routing file and refresh external rules. The optional [rules module](https://cdn.jsdelivr.net/gh/NAYM6s/smoooth@main/Surge/Smoooth-Rules.sgmodule) supplies banking, software and IP checks only. See [upgrade notes and optional Smart trials](versions/1.2.0/README.md).
