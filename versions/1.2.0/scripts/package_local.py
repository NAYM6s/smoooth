"""Export importable profiles that do not depend on the unpublished versioned CDN paths."""
import argparse
from io import BytesIO
from pathlib import Path
from zipfile import ZIP_DEFLATED, ZipFile, ZipInfo

from build import prepare
from checks import check_public, require, run_flclash
from render import local_profiles
from serialization import load_yaml
from settings import CONFIG_NAME, REPO_CDN, ROOT

NOTE = """本地试用版

解压到新文件夹，保留客户端中已有的配置。先导入自己的节点订阅。
Clash 使用 YAML 覆写，FlClash 使用 JS 覆写，Shadowrocket 导入对应的 conf。
Surge 使用完整模板，请先在私人副本中替换 <YOUR_SUBSCRIPTION_URL>。MITM 默认关闭。
本包内嵌香港银行、软件分流、IP 检测和三个 AI 服务的规则。其他上游规则仍需联网。
切换回原来的客户端配置即可回退。请勿分享含有真实订阅的私人副本。
"""


def package() -> bytes:
    prepare()  # Apply the same source, configuration and runtime checks as the managed release.
    files = local_profiles()
    for name, text in files.items():
        check_public(name, text)
        require(REPO_CDN not in text and "#!include" not in text, f"{name} still needs the hosted release")
    clash = load_yaml(files[f"Clash/{CONFIG_NAME}.yml"])
    fl = run_flclash(files[f"FlClash/{CONFIG_NAME}.js"])
    for key in ("rules", "rule-providers"):
        require(clash[key] == fl[key], f"Local FlClash {key} mismatch")
    buf = BytesIO()
    with ZipFile(buf, "w") as archive:
        for name, text in {**files, "README.txt": NOTE}.items():
            info = ZipInfo(name)
            info.external_attr = 0o100644 << 16
            archive.writestr(info, text.encode("utf-8"), compress_type=ZIP_DEFLATED)
    return buf.getvalue()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", nargs="?", type=Path, default=ROOT / f"{CONFIG_NAME}-Local.zip")
    target = parser.parse_args().output
    data = package()
    if target.exists() and target.read_bytes() == data:
        print(f"Up to date: {target}")
        return
    try:
        with target.open("xb") as stream:
            stream.write(data)
    except FileExistsError:
        raise SystemExit(f"Refusing to replace {target}. Specify a new ZIP path.")
    print(f"Created {target}")


if __name__ == "__main__":
    main()
