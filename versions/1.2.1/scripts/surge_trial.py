"""Export a private pair of Surge profiles to compare Hong Kong routing for Microsoft.

Run after building the release. Supply a new directory outside the checkout or in
.local-backups. Set the subscription only in private copies and confirm that both
Microsoft groups have usable Hong Kong members before testing. Empty groups can
fall back to DIRECT. Return to the regular profile to restore the region selector.
"""
import argparse
from pathlib import Path

from checks import check_public, require
from groups import HK
from render import native
from settings import CONFIG_NAME, REPO_ROOT, ROOT

FULL = f"Surge/{CONFIG_NAME}.conf"


def trial_profiles(profile: str) -> dict[str, str]:
    """Only the two trial copies replace the Microsoft selector with a regional group."""
    require(profile == native()[FULL], "Expected the unmodified public profile. Run scripts/build.py first.")
    check_public(FULL, profile)
    groups = profile.split("[Proxy Group]\n", 1)[1].split("\n[Rule]", 1)[0].splitlines()
    hong_kong, = (line for line in groups if line.startswith(f"{HK} = url-test, "))
    microsoft, = (line for line in groups if line.startswith("微软服务 = select, "))
    # Reuse the release's subscription filter verbatim, including escaped word boundaries.
    fields = hong_kong.split(" = ", 1)[1].rsplit(", icon-url=", 1)[0].split(", ")
    require(any(f.startswith("policy-regex-filter=") for f in fields)
            and 'include-other-group="订阅节点"' in fields, "Missing Hong Kong subscription filter")
    fields.append("icon-url=" + microsoft.rsplit(", icon-url=", 1)[1])
    out = {}
    for mode in ("url-test", "smart"):
        options = fields[1:]
        if mode == "smart":
            options = [f for f in options if not f.startswith(("interval=", "tolerance="))]
        group = "微软服务 = " + ", ".join([mode, *options])
        note = "# Local trial only. Microsoft uses Hong Kong. Check members before use.\n"
        out[f"{CONFIG_NAME}-HK-{mode}.local.conf"] = note + profile.replace(microsoft, group, 1)
    return out


def export(target: Path) -> None:
    require(not target.is_symlink(), "Choose a new directory")
    target = target.resolve()
    require(not target.is_relative_to(REPO_ROOT) or target.is_relative_to(REPO_ROOT / ".local-backups"),
            "Choose a directory outside the repository or under .local-backups")
    profiles = trial_profiles((ROOT / FULL).read_text(encoding="utf-8"))
    target.mkdir(mode=0o700, exist_ok=False)
    for name, text in profiles.items():
        path = target / name
        with path.open("x", encoding="utf-8") as stream:
            path.chmod(0o600)
            stream.write(text)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path, help="New directory for the two private templates")
    target = parser.parse_args().output
    try:
        export(target)
    except (OSError, ValueError) as exc:
        parser.error(str(exc))
    print(f"Exported two Microsoft trials to {target}. Verify nonempty Hong Kong groups before use.")


if __name__ == "__main__":
    main()
