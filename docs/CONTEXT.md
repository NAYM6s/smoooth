# Smoooth 项目背景

当前版本为 [Smoooth 1.0.0](../versions/1.0.0/)。客户端链接见[仓库首页](../README.md)。所有源码、模板、规则和测试都在 `versions/1.0.0/` 下，仓库根目录发布固定链接，版本目录保留原有链接。两套文件分别引用各自的规则和 Surge 路由，各有一份 `SHA256SUMS`。升级时仅由当前版本的构建流程更新根目录，旧版本的链接继续指向原目录。

## 分流与隐私

- `scripts/groups.py` 统一定义 33 个可见策略组。香港银行与软件默认直连，券商优先香港，OpenAI、Claude 和 AI 平台优先美国，Gemini 和币圈优先台湾。IP 检测和漏网之鱼跟随节点选择。
- `scripts/routing.py` 统一规则优先级。上游包括 ACL4SSR、blackmatrix7、MetaCubeX、forecho 和 onepiece-studio。国内直连采用 ChinaDomain 等规则，避免将 browserleaks.com 和 whatismyip.com 错判为直连。
- `sources/IPCheck.txt` 中的域名同步至 Clash 和 FlClash 的 DNS 策略。国内对照站点保持直连。两个客户端的 DNS 仅监听本机，主备加密 DNS 分组独立。
- FlClash 保留订阅的 TLS 设置。内联节点按地区筛选并移除空组，代理集合交由内核动态筛选。Shadowrocket 的自定义列表移除进程规则。
- Surge 的私人副本保留订阅和证书，远程路由文件只提供公开配置。公开模板默认关闭 MITM。

## 构建与验证

依赖与命令见[构建说明](../versions/1.0.0/README.md)。构建器只更新受管理的文件，遇到本地改动会停止。不要清空目录或手工修改产物。验证器会检查 YAML、正则、控制字符、敏感信息、策略引用及 FlClash 运行结果。

[GitHub Actions](../.github/workflows/smoooth-1.0.0.yml) 校验发布文件，每周一新加坡时间 08:00 检查外部规则地址。客户端验收还需检查节点加载、出口、DNS 和银行应用分流。
