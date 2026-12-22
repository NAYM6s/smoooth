# Smoooth 项目背景

当前版本为 [Smoooth 1.1.3](../versions/1.1.3/)。客户端链接见[仓库首页](../README.md)。所有源码、模板、规则和测试都在 `versions/1.1.3/` 下，仓库根目录发布固定链接，版本目录保留原有链接。两套文件分别引用各自的规则和 Surge 路由，各有一份 `SHA256SUMS`。升级时仅由当前版本的构建流程更新根目录，[1.0.0](../versions/1.0.0/)、[1.1.0](../versions/1.1.0/)、[1.1.1](../versions/1.1.1/) 和 [1.1.2](../versions/1.1.2/) 原目录保留，请勿从归档目录构建，以免覆盖固定链接的内容。详见[更新记录](../CHANGELOG.md)。

## 分流与隐私

- `scripts/groups.py` 统一定义 33 个可见策略组。香港银行与软件默认直连，券商优先香港，OpenAI、Claude、Google Gemini 和 AI 平台优先美国，币圈优先台湾。IP 检测和漏网之鱼跟随节点选择。
- Telegram、Twitter、Whatsapp、油管视频、国外媒体和谷歌FCM 与四个 AI 组均默认美国。19 个应用及业务组先列出各自默认项，其他候选依次按美国、香港、狮城、台湾、日本、韩国、节点选择、手动切换排列。每项只出现一次，额外选项放在末尾。顶层「节点选择」保持原顺序。
- `scripts/routing.py` 统一规则优先级。上游包括 ACL4SSR、blackmatrix7、MetaCubeX、forecho 和 onepiece-studio。国内直连采用 ChinaDomain 等规则，避免将 browserleaks.com 和 whatismyip.com 错判为直连。
- `sources/IPCheck.txt` 中的域名同步至 Clash 和 FlClash 的 DNS 策略。国内对照站点保持直连。两个客户端的 DNS 仅监听本机，主备加密 DNS 分组独立。
- FlClash 保留订阅的 TLS 设置。内联节点按地区筛选并移除空组，内联订阅无可用节点时代理优先组只保留 REJECT。动态代理集合由内核筛选，空组使用 `empty-fallback: REJECT`。Shadowrocket 的自定义列表移除进程规则。
- Surge 的私人副本保留订阅和证书，远程路由文件只提供公开配置。公开模板默认关闭 MITM。首条 LAN 规则不主动解析域名，域名规则未命中时在 GEOIP 前再检查 LAN。Surge 空组可能直连，加载后可运行 `python3 scripts/check_surge.py` 检查。
- FlClash 和 Surge 的自动及地区测速间隔为 600 秒，FlClash 隐藏 DNS 组为 900 秒。两端维持原切换阈值。配置中的 IPv6 开关只作用于客户端，无法保证系统物理网卡的 IPv6 路由状态。

## 构建与验证

依赖与命令见[构建说明](../versions/1.1.3/README.md)。构建器只更新受管理的文件，遇到本地改动会停止。不要清空目录或手工修改产物。验证器会检查 YAML、正则、控制字符、敏感信息、策略引用及 FlClash 运行结果。

[GitHub Actions](../.github/workflows/smoooth-1.1.3.yml) 校验发布文件，每周一新加坡时间 08:00 检查外部规则地址。客户端验收还需检查节点加载、出口、DNS 和银行应用分流。
