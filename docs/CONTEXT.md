# 项目背景与上下文交接 (Context Handoff)

本文档汇总了 `Smoooth` 项目从零搭建到 `Smoooth0.9.0` 自动化发布架构的全部决策、避坑记录与当前进度，供 Antigravity Agent 接手时快速对齐上下文。

## 1. 项目基础信息

- **GitHub 仓库：** `https://github.com/NAYM6s/smoooth`（Public 公开仓库，采用 **方案 A：完全脱敏**）
- **当前版本命名：** `Smoooth0.9.0`
  - `Clash/Smoooth0.9.0.yml`（Clash Verge Rev / Mihomo / Stash 全局扩展覆写）
  - `FlClash/Smoooth0.9.0.js`（FlClash JS 覆写脚本）
  - `Surge/Smoooth0.9.0.conf`（Surge iOS & Mac 脱敏完整模板）
  - `Surge/Smoooth0.9.0-Rules.sgmodule`（Surge 自定义规则同步模块）
  - `Shadowrocket/Smoooth0.9.0.conf`（Shadowrocket 在线远程配置）

## 2. 关键架构决策记录

1. **订阅与规则解耦（脱敏原则）：**
   - Clash 使用 `include-all-proxies: true` + `exclude-type: "Direct"` 动态接管订阅。
   - FlClash 使用 `const main = (config) => { ... }` 读取 `config.proxies` 动态分组，并在缺少某地区节点时自动裁剪空组防止 Mihomo 启动报错。
   - Shadowrocket 使用原生 `policy-regex-filter` + `policy-select-name` 匹配 App 内订阅节点。
   - Surge 公开模板使用 `<YOUR_SUBSCRIPTION_URL>` 占位符并关闭 MITM；用户本地保留个人订阅链接与 MITM 证书（通过 iCloud 在 Mac/iOS 同步），并在线拉取本仓库 `rules/Surge/*.list` 实现规则自动更新。

2. **规则源收敛（去小众、去锁死旧 Commit）：**
   - 摒弃了 `Perfect-Rules` 与锁死旧 commit 的 `pengchujin/tower` 规则集，统一收敛至主流维护源并通过 `cdn.jsdelivr.net` 分发：
     - `ACL4SSR@master`
     - `blackmatrix7/ios_rule_script@master`
     - `MetaCubeX/meta-rules-dat@meta`（`.mrs` 二进制，适配移动端低内存）
     - `forecho/broker-rules@main`（券商 + 银行补充）
     - `onepiece-studio/merry@main`（Surge/Shadowrocket `IPCheck.list` 补充）

3. **解决 `browserleaks.com` 误命中 `China Max` 的根因与修复：**
   - 实测发现 `ChinaMax` 与基于它编译的 `geosite:cn` 误收录了 `browserleaks.com`、`whatismyip.com`，导致网页走国内流量卡直连而 DNS 走美国 DoH 的分离现象。
   - **修复方案：** 国内直连规则改用纯净的 `ACL4SSR/Clash/ChinaDomain.list` + `GEOSITE,geolocation-cn` + `GEOIP,CN,no-resolve`；同时新增高优先级的 **「IP检测」** 分组，并在构建时把 `sources/IPCheck.txt` 域名自动注入 Clash/FlClash 的 `dns.nameserver-policy` 强制走海外代理 DoH。

4. **新增高敏业务分组与默认防风控出口：**
   - 新增 **「香港银行」**（民生香港、汇丰、ZA Bank、中银香港、恒生、Livi 及主流港银，默认 `DIRECT`，备选港美及手动/自动）与 **「IP检测」**。
   - `Broker` 默认 `🇭🇰 香港节点`；`OpenAI` / `Claude` / `AI平台` 默认 `🇺🇲 美国节点`；`Google Gemini` / `币圈专用` 默认 `🇹🇼 台湾节点`；`漏网之鱼` 固定首位为 `节点选择`（白名单模式）。

5. **单一数据源自动化（`sources/` -> CI）：**
   - `sources/HKBank.txt`、`sources/Software.txt`、`sources/IPCheck.txt` 为日常唯一编辑入口。
   - 推送至 `main` 后，`.github/workflows/build.yml` 自动执行 `scripts/build.py` -> `scripts/validate.py` -> 回写产物 -> 刷新 jsDelivr CDN 缓存；`.github/workflows/check-upstream.yml` 每周一巡检上游规则链接。

## 3. 已知踩坑与本地环境说明

- **YAML 控制字符报错（`yaml: control characters are not allowed`）：** Python 非原始字符串会把正则 `\b` 转义成 ASCII 退格 `0x08`；`build.py` 必须坚持使用 raw string，且 `validate.py` 会逐字节扫描拦截。
- **macOS 本地推送注意事项：**
  - 如在 macOS 使用 **Shadowrocket**（VPN 接管模式，默认不监听 `7890`），需要本地 HTTP 代理端口时可在 Shadowrocket「设置 -> 代理 -> 代理共享」开启共享（默认 `1082`）。
  - 若 macOS 钥匙串中缓存了其他 GitHub 账号凭据，向 `NAYM6s/smoooth` 推送时可能报 `403 Permission denied`。务必确保远程地址带用户名 `https://NAYM6s@github.com/NAYM6s/smoooth.git`，并使用勾选了 **`repo` + `workflow`** 权限的 `NAYM6s` Personal Access Token（或配置独立 SSH Host 别名）。

## 4. 当前进度与待办

- [x] 本地项目根目录已完成 Git 初始化、配置 `NAYM6s` 隐私 `noreply` 邮箱并推送至 `https://github.com/NAYM6s/smoooth` 的 `main` 分支。
- [x] GitHub 仓库的 **Settings -> Actions -> General -> Workflow permissions** 已开启 **Read and write permissions**。
- [ ] 在四端代理客户端分别导入 `Smoooth0.9.0` 对应的 jsDelivr 在线地址，并用 `browserleaks.com/dns` 与香港银行 App 完成端到端验证。
