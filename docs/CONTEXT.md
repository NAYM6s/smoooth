# Smoooth 项目背景

当前版本为 [Smoooth 1.2.3](../versions/1.2.3/)。客户端链接见[仓库首页](../README.md)。所有源码、模板、规则和测试都在 `versions/1.2.3/` 下，仓库根目录发布固定链接，版本目录保留原有链接。两套文件分别引用各自的规则和 Surge 路由，各有一份 `SHA256SUMS`。升级时仅由当前版本的构建流程更新根目录，[1.0.0](../versions/1.0.0/)、[1.1.0](../versions/1.1.0/)、[1.1.1](../versions/1.1.1/)、[1.1.2](../versions/1.1.2/)、[1.1.3](../versions/1.1.3/)、[1.1.4](../versions/1.1.4/)、[1.1.5](../versions/1.1.5/)、[1.1.6](../versions/1.1.6/)、[1.1.7](../versions/1.1.7/)、[1.2.0](../versions/1.2.0/)、[1.2.1](../versions/1.2.1/) 和 [1.2.2](../versions/1.2.2/) 原目录保留，请勿从归档目录构建，以免覆盖固定链接的内容。详见[更新记录](../CHANGELOG.md)。

## 分流与隐私

- `scripts/groups.py` 定义 35 个可见策略组。Broker 至漏网之鱼范围内的 20 个多地区组均独立选择，默认美国，选项依次为美国、香港、狮城、台湾、日本、韩国、英国、其他地区、手动选择、DIRECT。香港银行、券商、币圈专用、国内媒体、软件分流、IP 检测和漏网之鱼也遵循这一顺序。
- 顶层「节点选择」和「自动选择」保留给现有规则和 DNS 使用。China Max 与局域网只直连，广告拦截与应用净化默认拒绝。英国节点从其他地区中单独筛出。Shadowrocket 的原生 PROXY 只保留在主选择器和手动选择组。
- 更新、下载和国内媒体流量命中多地区组时可能消耗代理流量。IP 检测展示所选组的实际出口。已有客户端可能保留手动选择，应通过运行时检查区分默认项和当前选择。
- `scripts/routing.py` 统一规则优先级。上游包括 ACL4SSR、blackmatrix7、MetaCubeX、forecho 和 fuyoapp。国内直连采用 ChinaDomain 等规则，避免将 browserleaks.com 和 whatismyip.com 错判为直连。
- Muse 策略组位于 Google Gemini 与 AI平台之间。四个客户端均将 `hatch.metaaivm.com`、`hatch-api.meta.ai`、`api.meta.ai` 和 `meta.graph.meta.com` 精确分给 Muse，所有进程访问这四个主机都适用。仅在能识别 macOS Muse 主进程时，才能将共享的 `graph.facebook.com` 交给 Muse。Shadowrocket 省略进程规则。默认使用美国节点，若要固定成员需自行选择共享的「手动选择」组。
- OpenAI、Claude 和 Gemini 使用项目自管的三份清单。Gemini 网页接口、Antigravity、NotebookLM 和 Stitch 的指定主机优先匹配 Google Gemini。Colab 按专用域名匹配。共享的 `signaler-pa.googleapis.com` 和 `speechs3proto2-pa.googleapis.com` 只对可识别的 macOS Gemini 主进程使用该策略。Shadowrocket 省略两条进程规则。Apple 定位域名 `gspe1-ssl.ls.apple.com` 在 ProxyMedia 之前匹配苹果服务。
- `ip.cn` 和 `ip138.com` 是直连对照站点。`h-netflix.online-metrix.net` 优先于银行 SDK 后缀走国外媒体。Visual Studio、微软软件包和 WinGet 三个精确下载主机走软件分流。Office CDN 仍走微软服务。
- 局域网、IP 检测和明确的域名例外先于金融、广告和软件分流。Apple TV 继续匹配国外媒体，更新下载仍走软件分流。`crashlytics.com` 及其子域名与精确主机 `cdn.optimizely.com` 走节点选择，银行应用发起的同名请求也适用。
- 1Password 缓存地址 `cache.agilebits.com` 交给「节点选择」，不扩大到其他 AgileBits 主机。
- 国内媒体先于通用代理。`bilibili.tv` 及其子域名走国外媒体，`upos-hz-mirrorakam.akamaized.net` 保留节点选择。
- Gemini 与相关代码接口可通过同一组选择出口。若需固定节点，可在客户端为该组选择「手动选择」并保持节点不变。此手动组由各业务组共享，切换前注意其他引用它的应用。自动测速组仍可能切换节点。
- `sources/IPCheck.txt` 中的域名同步至 Clash 和 FlClash 的 DNS 策略。国内对照站点保持直连。两个客户端的 DNS 仅监听本机，主备加密 DNS 分组独立。
- FlClash 的 JS 内嵌六份自有规则和修正过爱奇艺正则的国内媒体快照，共 7 份。更新这部分需要刷新 JS，其他 20 份规则仍依赖网络。每日检查比较媒体快照和上游内容，遇到额外差异时需人工复核。发布前在本机运行 `python3 scripts/check_flclash_core.py`，展开 24 份 classical 规则交给 FlClash 核心解析，另 3 份 MRS 仅由上游检查验证文件头。
- FlClash 保留订阅的 TLS 设置。内联节点按地区筛选并移除空组，内联订阅无可用节点时代理优先组只保留 REJECT。动态代理集合由内核筛选，空组使用 `empty-fallback: REJECT`。Shadowrocket 的自定义列表移除进程规则。
- Surge 在软件分流清单和 OpenAI 清单之间内嵌 22 条下载规则。构建时将 `sources/Download.list` 的一条 BT 和两条 360 正则按方案 B 优化，保留原规则顺序和出口。完整配置和分离配置都保留 26 份外部规则集。单独更新三清单模块不会更新内嵌下载规则。其他客户端仍使用上游下载清单。
- Surge 的私人副本保留订阅和证书，远程路由文件只提供公开配置。公开模板默认关闭 MITM。首条 LAN 规则不主动解析域名，域名规则未命中时在 GEOIP 前再检查 LAN。Surge 空组可能直连，加载后可运行 `python3 scripts/check_surge.py` 检查 50 个分流样例。
- FlClash 和 Surge 的自动及地区测速间隔为 600 秒，FlClash 隐藏 DNS 组为 900 秒。两端维持原切换阈值。配置中的 IPv6 开关只作用于客户端，无法保证系统物理网卡的 IPv6 路由状态。

## 构建与验证

依赖与命令见[构建说明](../versions/1.2.3/README.md)。构建器只更新受管理的文件，遇到本地改动会停止。不要清空目录或手工修改产物。验证器会检查 YAML、正则、控制字符、敏感信息、策略引用及 FlClash 运行结果。

[GitHub Actions](../.github/workflows/smoooth-1.2.3.yml) 校验发布文件，每天北京时间 08:00 检查外部规则地址、仓库归档与归属、MRS 压缩头和域名重叠。blackmatrix7 已归档，暂时保留微软、媒体和币圈的 10 个引用。每日比较上游 Download.list 与快照的有效行和顺序，差异需人工审核。发布前运行 `swift scripts/check_download.swift` 比较 28,512 项合成匹配结果及长网址的未命中耗时。发布时也运行 `scripts/check_conflicts.py`，按来源、策略、顺序和客户端对比基线，并检查关键域名首跳。新增或变化的重叠需要复核，已移除的仅报告。`--compare-ai` 对照 MetaCubeX 的候选域名，只出报告。香港 Smart 仅供独立副本对照，正式配置继续使用 url-test。范围与复核步骤见[冲突检测说明](../versions/1.2.3/README.md#check-domain-conflicts)。客户端验收还需检查节点加载、出口、DNS 和银行应用分流。
