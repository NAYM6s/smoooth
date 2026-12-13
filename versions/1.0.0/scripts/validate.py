"""Validate the generated release, then require an exact on-disk match."""
import sys

from build import prepare, publish

if __name__ == "__main__":
    try:
        publish(prepare(), check=True)
    except (ValueError, OSError, KeyError) as exc:
        sys.exit(f"[FAIL] {exc}")
    print("[ok] Sources and nine rulesets, public content, strict YAML")
    print("[ok] Clash and FlClash routing, DNS, Node.js runtime and empty subscriptions")
    print("[ok] Surge profiles and module, Shadowrocket, 33 visible groups")
    print("[ok] All generated files match the sources and SHA256SUMS")
    print("ALL VALIDATIONS PASSED!")
