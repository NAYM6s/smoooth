# Smoooth 1.0.0 维护说明

本目录独立维护。仓库根目录的生成器、规则和客户端文件仍属于 0.9.0，维护新版时只运行当前目录下的脚本。不要清空目录、手工改动生成文件，或将个人订阅、私钥和证书放入仓库。

- 版本和 CDN 地址由 `scripts/settings.py` 定义，版本应当与目录名一致。新版本另建目录并配置独立的工作流。
- 日常入口为 `sources/`、`scripts/`、`templates/`。新增域名时保留现有优先级与 33 个可见组顺序。IP 检测域名会同步到两端 DNS 策略，国内对照站点保持直连。
- 依赖与客户端说明见 [README.md](README.md)。从本目录运行以下命令，确认输出包含 `ALL VALIDATIONS PASSED!`。

```bash
python3 scripts/build.py
python3 scripts/validate.py
python3 -m unittest discover -s tests
python3 scripts/build.py --check
```

提交托管文件前核对 `SHA256SUMS`。如需分发本地试用包，运行 `python3 scripts/package_local.py`，已有压缩包内容不同时传入新的文件名。不要将试用包或本地环境提交进仓库。
