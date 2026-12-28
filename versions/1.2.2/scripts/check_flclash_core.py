"""Compile the FlClash override and effective classical rules with the installed core."""
import argparse
from concurrent.futures import ThreadPoolExecutor
from contextlib import contextmanager
from http.client import HTTPException
import json
from pathlib import Path
import re
import shutil
import subprocess
import sys
from tempfile import TemporaryDirectory
from urllib.request import HTTPRedirectHandler, build_opener

from check_upstream import RULE_URL
from checks import require, run_flclash
from render import render
from serialization import load_yaml
from settings import VERSIONED
from yaml import YAMLError

CORE = Path("/Applications/FlClash.app/Contents/MacOS/FlClashCore")
LIMIT = 8 * 1024 * 1024


class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, *args):
        return None


def fetch(url):
    # External text only. Never follow a redirect to a different host or scheme.
    for attempt in range(2):
        try:
            with build_opener(NoRedirect).open(url, timeout=20) as response:
                data = response.read(LIMIT + 1)
                require(response.status == 200 and len(data) <= LIMIT, "Invalid HTTP response")
                return data.decode("utf-8-sig")
        except (OSError, HTTPException):
            if attempt:
                raise


def entries(name, provider, files, loader):
    """Keep provider name and row number for native errors (payload index for YAML)."""
    sources = []
    if provider["type"] == "http":
        url = provider["url"]
        require(RULE_URL.fullmatch(url) and url.endswith((".list", ".yaml")) and ".." not in url,
                f"{name}: unsupported rule URL")
        path = url.removeprefix(VERSIONED.cdn + "/")
        text = files[path] if path != url else loader(url)
        if provider["format"] == "yaml":
            try:
                doc = load_yaml(text)
            except (ValueError, YAMLError) as exc:
                raise ValueError(f"{name}: malformed YAML ({exc})") from exc
            rows = doc.get("payload") if isinstance(doc, dict) else None
        else:
            require(provider["format"] == "text", f"{name}: unsupported rule format")
            rows = text.splitlines()
        sources.append((name, rows))
    else:
        require(provider["type"] == "inline", f"{name}: unsupported rule provider")
    if provider["type"] == "inline" or "payload" in provider:
        sources.append((f"{name}.payload", provider.get("payload")))

    out = []
    for source, rows in sources:
        require(isinstance(rows, list), f"{source}: expected a list of rules")
        before = len(out)
        for i, row in enumerate(rows, 1):
            where = f"{source}:{i}"
            require(isinstance(row, str), f"{where}: expected text")
            row = row.strip()
            if not row or row.startswith(("#", ";", "//")):
                continue
            # External rules lack a policy. Keep no-resolve after the inserted target.
            fields = [part.strip() for part in row.split(",")]
            require(len(fields) >= 2 and fields[1], f"{where}: malformed rule")
            fields.insert(2, "REJECT")
            out.append((where, ",".join(fields)))
        require(len(out) > before, f"{source}: empty ruleset")
    return out


@contextmanager
def private_core(core):
    """Copy without carrying setuid/setgid bits or writing into an app bundle."""
    with TemporaryDirectory() as tmp:
        exe = Path(tmp) / core.name
        shutil.copyfile(core, exe)
        exe.chmod(0o700)
        lib = core.with_name("libconcord_tsnet.dylib")
        if lib.is_file():
            shutil.copyfile(lib, exe.with_name(lib.name))
        yield exe


def compile_config(exe, config, locations):
    result = subprocess.run([str(exe), "-t", "-c", "/dev/stdin"], cwd=exe.parent,
                            input=json.dumps(config).encode(), capture_output=True, timeout=30)
    reply = json.loads(result.stdout)
    if result.returncode or reply.get("error") or reply.get("warnings"):
        msg = str(reply.get("error") or reply.get("warnings") or "native check failed")
        pos = re.search(r"rules\[(\d+)\]", msg)
        source = locations[int(pos[1])] if pos and int(pos[1]) < len(locations) else "configuration"
        raise ValueError(f"{source}: {msg[:400]}")


def audit(core=CORE):
    files = render()
    config = run_flclash(files[f"FlClash/{VERSIONED.name}.js"])
    # run_flclash supplies only synthetic nodes. Complete the dummy Trojan profiles for -t.
    for node in config["proxies"]:
        node.update(port=443, password="example")
    providers = config["rule-providers"]
    names = [key for key, provider in providers.items() if provider["behavior"] == "classical"]
    require(names, "No classical rulesets found")
    for name, provider in providers.items():
        require(name in names or provider.get("format") == "mrs", f"{name}: untested provider type")
    with private_core(core) as exe:
        compile_config(exe, config, [f"override:{i}" for i in range(1, len(config["rules"]) + 1)])

        # The native configuration check does not load external lists. Make their
        # contents top-level rules in a second, isolated parser-only run.
        def read(name):
            try:
                return entries(name, providers[name], files, fetch)
            except (OSError, HTTPException) as exc:
                raise ValueError(f"{name}: download failed ({exc})") from exc

        with ThreadPoolExecutor(max_workers=5) as pool:
            rows = [row for group in pool.map(read, names) for row in group]
        compile_config(exe, {"rules": [rule for _, rule in rows]}, [source for source, _ in rows])
    print(f"FlClash core: override and {len(rows)} rows from {len(names)} classical providers passed. "
          f"{len(providers) - len(names)} non-classical providers excluded.")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--core", type=Path, default=CORE, help="Path to an installed FlClashCore")
    try:
        audit(parser.parse_args().core)
    except (ValueError, KeyError, OSError, subprocess.SubprocessError) as exc:
        sys.exit(f"[FAIL] {exc}")


if __name__ == "__main__":
    main()
