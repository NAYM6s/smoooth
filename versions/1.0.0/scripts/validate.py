"""Validate the generated release, then require an exact on-disk match."""
import sys

from build import build

if __name__ == "__main__":
    try:
        build(check=True)
    except (ValueError, OSError, KeyError) as exc:
        sys.exit(f"[FAIL] {exc}")
    print("[ok] Sources and nine rulesets, public content, strict YAML")
    print("[ok] Clash and FlClash routing, DNS, Node.js runtime and empty subscriptions")
    print("[ok] Surge profiles and module, Shadowrocket, 33 visible groups")
    print("[ok] Stable and versioned files match the sources and both SHA256SUMS manifests")
    print("ALL VALIDATIONS PASSED!")
