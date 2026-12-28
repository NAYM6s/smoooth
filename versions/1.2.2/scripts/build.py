"""Build both public layouts without cleaning directories or replacing local edits."""
import argparse
import hashlib
import os
from pathlib import Path
import re
import sys
from tempfile import TemporaryDirectory
from typing import Optional

from checks import validate_release
from render import render
from settings import AI_SOURCES, CONFIG_NAME, Layout, REPO_ROOT, ROOT, STABLE, VERSION, VERSIONED

MANIFEST = "SHA256SUMS"


def digest(content: bytes) -> str:
    return hashlib.sha256(content).hexdigest()


def prepare(layout: Layout = VERSIONED) -> dict[str, bytes]:
    files = render(layout)
    validate_release(files, layout)
    output = {name: text.encode("utf-8") for name, text in sorted(files.items())}
    output[MANIFEST] = "".join(
        f"{digest(data)}  {name}\n" for name, data in output.items()
    ).encode("ascii")
    return output


def _current(root: Path, name: str):
    path = root
    if Path(name).is_absolute() or ".." in Path(name).parts:
        raise ValueError(f"Unsafe output path: {name}")
    for part in Path(name).parts:
        path /= part
        if path.is_symlink():
            raise ValueError(f"Refusing symlink at {path}")
    return path.read_bytes() if path.exists() else None


def _previous(content: bytes, known: set[str]) -> dict[str, str]:
    if content is None:
        return {}
    entries = {}
    for line in content.decode("ascii").splitlines():
        checksum, _, name = line.partition("  ")
        if name not in known or name in entries or not re.fullmatch("[0-9a-f]{64}", checksum):
            raise ValueError("Unexpected SHA256SUMS format or entry")
        entries[name] = checksum
    if set(entries) != known:
        raise ValueError("Incomplete SHA256SUMS")
    return entries


def publish(output: dict[str, bytes], root: Path = ROOT, *, check: bool = False,
            versioned: Optional[dict[str, bytes]] = None) -> int:
    """Check each manifest independently and publish both trees in one transaction."""
    trees = {"": output}
    if versioned is not None:
        trees[f"versions/{VERSION}/"] = versioned
    output = {prefix + name: data for prefix, tree in trees.items() for name, data in tree.items()}
    current = {name: _current(root, name) for name in output}
    changes = [name for name in output if current[name] != output[name]]
    if not changes:
        return 0
    if check:
        raise ValueError("Missing or stale outputs: " + ", ".join(changes))
    previous = {}
    manifests = {prefix + MANIFEST for prefix in trees}
    for prefix, tree in trees.items():
        expected = set(tree) - {MANIFEST}
        # Only the 1.1.7 stable layout lacks the nine new files. Never adopt a
        # partial manifest or a pre-existing, unmanaged copy of a new ruleset.
        if not prefix and versioned is not None and current[MANIFEST] is not None:
            added = {f"rules/{client}/{name}.{ext}" for name in AI_SOURCES
                     for client, ext in (("Clash", "yaml"), ("Surge", "list"), ("Shadowrocket", "list"))}
            if added <= expected and all(current[p] is None for p in added):
                if all(f"  {p}\n".encode() not in current[MANIFEST] for p in added):
                    expected -= added
        hashes = _previous(current[prefix + MANIFEST], expected)
        previous.update({prefix + name: checksum for name, checksum in hashes.items()})
    changes.sort(key=lambda name: name in manifests)
    for name in changes:
        old = current[name]
        if name not in manifests and old is not None and previous.get(name) != digest(old):
            raise ValueError(f"Refusing to replace a locally modified or unmanaged file: {name}")

    with TemporaryDirectory(prefix=".build-", dir=root) as temp:
        stage = Path(temp)
        for name in changes:
            (stage / name).parent.mkdir(parents=True, exist_ok=True)
            (stage / name).write_bytes(output[name])
        committed = []
        try:
            for name in changes:
                if _current(root, name) != current[name]:
                    raise ValueError(f"Output changed during build: {name}")
                path = root / name
                path.parent.mkdir(parents=True, exist_ok=True)
                os.replace(stage / name, path)
                committed.append(name)
        except BaseException:
            for name in reversed(committed):
                if current[name] is None:
                    (root / name).unlink()
                else:
                    (stage / name).write_bytes(current[name])
                    os.replace(stage / name, root / name)
            raise
    return len(changes)


def build(*, check: bool = False) -> int:
    if ROOT.name != VERSION or ROOT.parent.name != "versions":
        raise ValueError(f"This build belongs in versions/{VERSION}/")
    return publish(prepare(STABLE), REPO_ROOT, versioned=prepare(VERSIONED), check=check)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true", help="Verify all outputs without writing")
    args = parser.parse_args()
    changed = build(check=args.check)
    print(f"{CONFIG_NAME}: stable and versioned outputs, {changed} files changed")


if __name__ == "__main__":
    try:
        main()
    except (ValueError, OSError, KeyError) as exc:
        sys.exit(f"[FAIL] {exc}")
