# Smoooth Architecture Reference

## 1. Canonical Visible Proxy Groups Order (33 Visible + Optional Hidden)

- **Clash & FlClash hidden group (end of list):** `DNS 自动选择` (`url-test`, `hidden: true`)
- **Surge hidden group (top of list):** `订阅节点` (`select`, `policy-path=<YOUR_SUBSCRIPTION_URL>`, `hidden=true`)

Visible order (1 to 33):
1. `节点选择` (default: `自动选择`)
2. `自动选择` (`url-test`, tolerance 50, excludes info/high-multiplier/rate-limited/special/minor regions)
3. `手动切换` (`select`, excludes info nodes)
4. `Broker` (default: `🇭🇰 香港节点`)
5. `香港银行` (default: `DIRECT`)
6. `币圈专用` (default: `🇹🇼 台湾节点`)
7. `OpenAI` (default: `🇺🇲 美国节点`)
8. `Claude` (default: `🇺🇲 美国节点`)
9. `Google Gemini` (default: `🇹🇼 台湾节点`)
10. `AI平台` (default: `🇺🇲 美国节点`)
11. `Telegram` (default: `节点选择`)
12. `Twitter` (default: `节点选择`)
13. `Whatsapp` (default: `节点选择`)
14. `油管视频` (default: `节点选择`)
15. `国外媒体` (default: `节点选择`)
16. `谷歌FCM` (default: `节点选择`)
17. `微软服务` (default: `DIRECT`)
18. `苹果服务` (default: `DIRECT`)
19. `软件分流` (default: `DIRECT`)
20. `IP检测` (default: `节点选择`)
21. `国内媒体` (default: `DIRECT`)
22. `China Max` (default: `DIRECT`)
23. `局域网` (default: `DIRECT`)
24. `广告拦截` (default: `REJECT`)
25. `应用净化` (default: `REJECT`)
26. `漏网之鱼` (default: `节点选择`)
27. `🇭🇰 香港节点` (`url-test`, tolerance 50)
28. `🇺🇲 美国节点` (`url-test`, tolerance 150)
29. `🇹🇼 台湾节点` (`url-test`, tolerance 50)
30. `🇸🇬 狮城节点` (`url-test`, tolerance 50)
31. `🇯🇵 日本节点` (`url-test`, tolerance 50)
32. `🇰🇷 韩国节点` (`url-test`, tolerance 50)
33. `🌍 其他地区` (`select`, negative lookahead excluding 6 major regions + info nodes)

## 2. Mainstream Upstream Rule Sources (via jsDelivr CDN)

- **Self-hosted custom (`NAYM6s/smoooth@main/rules/`):** `Software`, `IPCheck`, `HKBank`
- **ACL4SSR (`ACL4SSR/ACL4SSR@master/Clash/`):** `Download`, `LocalAreaNetwork`, `BanAD`, `BanProgramAD`, `Ruleset/AI`, `Telegram`, `Ruleset/Twitter`, `Ruleset/Whatsapp`, `Ruleset/GoogleFCM`, `ProxyMedia`, `Apple`, `ProxyGFWlist`, `ChinaMedia`, `ChinaDomain`
- **blackmatrix7 (`blackmatrix7/ios_rule_script@master/rule/{Clash,Surge,Shadowrocket}/`):** `OpenAI`, `Claude`, `Gemini`, `YouTube`, `Microsoft`, plus Surge/Shadowrocket `Netflix` & `Cryptocurrency`
- **MetaCubeX (`MetaCubeX/meta-rules-dat@meta/geo/` — Clash/FlClash `.mrs`):** `geosite/category-cryptocurrency.mrs`, `geosite/category-ip-geo-detect.mrs`, `geoip/cn.mrs`
- **forecho (`forecho/broker-rules@main/rule/{Clash,Surge,Shadowrocket}/`):** `Broker`, `Bank`
- **onepiece-studio (`onepiece-studio/merry@main/Surge/IPCheck.list`):** Surge & Shadowrocket IPCheck supplement

## 3. Canonical Rule Evaluation Priority

1. Software & LAN / Private (`software`, `download`, `lan`, `private`)
2. IP & DNS Leak Detection (`ipcheck-custom`, `ipcheck`)
3. Financial Services (`broker`, `hkbank`, `bank-ext`, `crypto`)
4. Ad Blocking & Privacy (`ads`, `programad`)
5. Independent AI (`openai`, `claude`, `gemini`, `ai`)
6. Overseas Services (`telegram`, `twitter`, `whatsapp`, `fcm`, `youtube`, `proxymedia`/`netflix`, `microsoft`, `apple`, `gfw`)
7. Domestic Media & Pure China Direct (`chinamedia`, `china-domain`, `geolocation-cn`, `china-ip`, `GEOIP,CN,no-resolve`)
8. Final Catch-All (`MATCH,漏网之鱼` / `FINAL,漏网之鱼,dns-failed`)
