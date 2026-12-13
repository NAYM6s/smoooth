# Smoooth 1.0.0

四端共用一份分流顺序和一份策略组定义。这个目录包含独立的源码、模板、测试和生成文件，可以与仓库根目录的 0.9.0 并存。两版各自维护自定义规则，使用不同的 CDN 地址和 Clash 规则缓存路径。

## 发布前试用

解压 `Smoooth1.0.0-Local.zip` 到新目录，在客户端中新增一份配置，保留原配置以便随时切回。压缩包内嵌香港银行、软件分流、IP 检测三份规则。**外部上游规则仍需联网**。试用包不会自动接收这三份规则的更新。

| 客户端 | 压缩包中的文件 | 接入方式 |
| --- | --- | --- |
| Clash / Mihomo | `Clash/Smoooth1.0.0.yml` | 在订阅上应用 YAML 覆写 |
| FlClash | `FlClash/Smoooth1.0.0.js` | 导入订阅并启用 JS 覆写 |
| Surge | `Surge/Smoooth1.0.0.conf` | 将模板另存到私人目录，替换 `<YOUR_SUBSCRIPTION_URL>` |
| Shadowrocket | `Shadowrocket/Smoooth1.0.0.conf` | 在首页添加订阅，导入配置并选用配置分流 |

仓库不保存真实订阅、令牌或证书。Surge 模板默认关闭 MITM。各客户端实际可用的功能取决于所用内核和版本。

## 托管版

将新版文件发布到 `main` 且 CDN 可访问后，才能使用下列托管文件。其路径都相对于 `https://cdn.jsdelivr.net/gh/NAYM6s/smoooth@main/versions/1.0.0/`。请先核对要使用的文件与自定义规则链接，保留原先 0.9.0 的配置。

| 文件 | 用途 |
| --- | --- |
| [Clash/Smoooth1.0.0.yml](Clash/Smoooth1.0.0.yml) | YAML 覆写，与 FlClash 共用 27 个规则提供者 |
| [FlClash/Smoooth1.0.0.js](FlClash/Smoooth1.0.0.js) | JS 覆写 |
| [Shadowrocket/Smoooth1.0.0.conf](Shadowrocket/Smoooth1.0.0.conf) | 在线配置 |
| [Surge/Smoooth1.0.0-Local.conf](Surge/Smoooth1.0.0-Local.conf) | 分离模式的本地模板，订阅和证书放在个人副本中 |
| [Surge/Smoooth1.0.0-Routing.dconf](Surge/Smoooth1.0.0-Routing.dconf) | 分离模式从此处加载通用配置、Host、策略组和规则 |
| [Surge/Smoooth1.0.0.conf](Surge/Smoooth1.0.0.conf) | 完整模板，远程同步自定义规则 |
| [Surge/Smoooth1.0.0-Rules.sgmodule](Surge/Smoooth1.0.0-Rules.sgmodule) | 只同步三份自定义规则，要求主配置已定义对应策略组 |

`rules/Clash/` 下有三个 YAML 文件，`rules/Surge/` 和 `rules/Shadowrocket/` 下各有三个 LIST 文件。共 16 个托管产物，由 [SHA256SUMS](SHA256SUMS) 记录哈希。试用 ZIP 与 Surge 的 `-Local.conf` 用途不同，后者依赖已发布的路由文件。

## 从 0.9.0 迁移

- 33 个可见组保持原顺序。香港银行和软件默认直连，券商优先香港，OpenAI、Claude 和 AI平台优先美国，Gemini 和币圈优先台湾。IP 检测与兜底跟随“节点选择”。
- “其他地区”直接复用六个主要地区的匹配条件做排除。保留带倍率、限速标记的节点。Clash 和 FlClash 同时识别节点与代理集合，字段含义见 [Mihomo 代理组文档](https://wiki.metacubex.one/config/proxy-groups/)。
- FlClash 在只有内联节点时清理分组内重复名称、移除空地区。没有可用节点且没有代理集合时，自动、手动和 DNS 组沿用直连回退。只要有代理集合，就让内核动态筛选。需要代理时先确认订阅已加载且目标组有可用节点。
- FlClash 保留订阅中的证书校验设置，不再针对特定服务器自动跳过校验。依赖旧例外的节点可能连接失败，请检查服务端证书与订阅配置。
- Clash 和 FlClash 的 DNS 改为仅监听 `127.0.0.1:1053`。原先依赖局域网访问此端口的设备需要另行配置。主备代理 DNS 继续分组，IP 检测域名在国内直连策略之前匹配。
- Shadowrocket 的 Google 中国域名重写增加域名边界检查，避免误匹配前缀相同的其他域名。

## 在本地构建

从仓库根目录开始。需要 Python 3.9 或更高版本和 Node.js 22。PyYAML 与 Node.js 都参与校验，缺失时构建会报错。

```bash
cd versions/1.0.0
python3 -m venv .venv
source .venv/bin/activate
python3 -m pip install -r requirements.txt
python3 scripts/build.py
python3 scripts/validate.py
python3 -m unittest discover -s tests
```

| 操作 | 命令 |
| --- | --- |
| 只读比对全部产物和清单 | `python3 scripts/build.py --check` |
| 在 macOS 核对文件哈希 | `shasum -a 256 -c SHA256SUMS` |
| 导出试用包 | `python3 scripts/package_local.py` |
| 另存试用包，不覆盖已有 ZIP | `python3 scripts/package_local.py ~/Downloads/Smoooth-test.zip` |
| 在线检查外部规则地址 | `python3 scripts/check_upstream.py` |

构建先在内存中生成和校验全部内容，再检查目标路径和上一次的哈希。只替换受管理且内容变化的文件，保留其他文件。出现手工修改、同名未知文件或符号链接时会停止。先把私人文件移到仓库外，再从版本控制恢复公开模板和清单。写入采用逐文件原子替换，常规写入异常会尝试回滚，断电或强制终止后请运行只读比对。

## 维护入口

- [sources/](sources/) 维护 `HKBank.txt`、`Software.txt` 和 `IPCheck.txt`。域名可使用 ASCII 或 Punycode。支持 DOMAIN、DOMAIN-SUFFIX、DOMAIN-KEYWORD、IP-CIDR、IP-CIDR6 和 PROCESS-NAME。只有 CIDR 支持附加 no-resolve。Shadowrocket 自动移除进程规则。
- [scripts/groups.py](scripts/groups.py) 维护策略组、首选项、正则和图标。[scripts/routing.py](scripts/routing.py) 维护上游与匹配顺序。[scripts/network.py](scripts/network.py) 维护 Clash 和 FlClash 的 DNS、TUN。
- [templates/](templates/) 放置各客户端特有配置。[scripts/render.py](scripts/render.py) 将数据渲染为托管版或本地版。不要手工编辑生成文件。
- [新版工作流](../../.github/workflows/smoooth-1.0.0.yml) 单独检查此目录。合并至 main 后可回写新版产物，并尝试刷新对应 CDN 缓存。每周一新加坡时间 08:00 检查外部规则链接。HTTP 200 只表明当次请求成功。
- 客户端验收应分别检查导入、节点可用性、IP 检测站点的出口与 DNS、香港银行和国内网站的分流，再测试切回原配置。构建测试无法代替真机验证。
