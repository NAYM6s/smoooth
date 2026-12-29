# Smoooth 1.2.3 维护说明

本目录是当前发布版本的唯一维护入口。请在本目录下运行构建和校验脚本。不要清空目录、手工改动生成文件，或将个人订阅、私钥和证书放入仓库。

- 版本和 CDN 地址由 `scripts/settings.py` 定义，版本应当与目录名一致。新版本另建目录并配置独立的工作流。
- 日常入口为 `sources/`、`scripts/`、`templates/`。新增域名时保留现有优先级与 35 个可见组顺序。IP 检测域名会同步到两端 DNS 策略，国内对照站点保持直连。
- 依赖与客户端说明见 [README.md](README.md)。从本目录运行以下命令，确认输出包含 `ALL VALIDATIONS PASSED!`。

```bash
python3 scripts/build.py
python3 scripts/validate.py
python3 -m unittest discover -s tests
python3 scripts/build.py --check
swift scripts/check_download.swift
```

发布前运行 `python3 scripts/check_upstream.py` 和 `python3 scripts/check_conflicts.py --compare-ai --report /tmp/smoooth-overlaps.txt` 在线检查域名重叠和关键业务首跳。新增冲突需对照报告逐项复核，不要自动覆盖 `sources/reviewed-overlaps.json`。

仅 Surge 在软件分流与 OpenAI 之间嵌入下载规则。保留 `sources/Download.list` 的原始有效行与出处，改写只在 `scripts/surge_download.py` 进行。若上游变化，复核快照、三处正则替换和首跳优先级。用 Swift Foundation 在生成配置上比较匹配结果和耗时，不要自动接受变化或改回远程引用。

Muse 的四个精确主机由所有客户端共用。仅为可识别的 Muse 主进程增加 graph.facebook.com 例外，Shadowrocket 跳过该条件。禁止扩大为 Meta 或 Facebook 后缀匹配。

在安装 FlClash 的本机运行 `python3 scripts/check_flclash_core.py`，检查完整覆写和逐条展开后的 classical 规则。FlClash JS 内嵌 6 份自有规则及 `sources/ChinaMedia.flclash.list`。更新国内媒体快照时检查授权与来源，复核上游改动并保留兼容正则。不要直接运行带有特权位的核心。

提交托管文件前核对 `SHA256SUMS`。如需分发本地试用包，运行 `python3 scripts/package_local.py`，已有压缩包内容不同时传入新的文件名。不要将试用包或本地环境提交进仓库。
