# Smoooth

**Current release [1.2.3](versions/1.2.3/)** · [Changelog](CHANGELOG.md) · [Checksums](SHA256SUMS)

Use your own proxy subscription with the configuration for your client. These URLs stay the same across releases. If you use a URL containing `/versions/`, switch once to the matching link below to follow future releases.

| Client | Configuration |
| --- | --- |
| Clash / Mihomo / Stash | [YAML override](https://cdn.jsdelivr.net/gh/NAYM6s/smoooth@main/Clash/Smoooth.yml) |
| FlClash | [JS override](https://cdn.jsdelivr.net/gh/NAYM6s/smoooth@main/FlClash/Smoooth.js) |
| Surge | [Detached](https://cdn.jsdelivr.net/gh/NAYM6s/smoooth@main/Surge/Smoooth-Local.conf) / [Full](https://cdn.jsdelivr.net/gh/NAYM6s/smoooth@main/Surge/Smoooth.conf) |
| Shadowrocket | [Profile](https://cdn.jsdelivr.net/gh/NAYM6s/smoooth@main/Shadowrocket/Smoooth.conf) |

For FlClash, refresh the JS override to update the six project lists and the embedded ChinaMedia rules. The other 20 lists still update over the network.

For Surge, replace `<YOUR_SUBSCRIPTION_URL>` in a private copy. The detached profile updates its [routing rules](https://cdn.jsdelivr.net/gh/NAYM6s/smoooth@main/Surge/Smoooth-Routing.dconf) separately. To migrate an existing private copy, update all four `#!include` URLs to that routing file. After upgrading, reload the linked routing file and refresh external rules. Smoooth 1.2.3 adds the Muse selector. For a full private profile, merge both `[Proxy Group]` and `[Rule]` to enable it. The optional [rules module](https://cdn.jsdelivr.net/gh/NAYM6s/smoooth@main/Surge/Smoooth-Rules.sgmodule) supplies banking, software and IP checks only. See [upgrade notes and optional Smart trials](versions/1.2.3/README.md).
