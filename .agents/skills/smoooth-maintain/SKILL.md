---
name: smoooth-maintain
description: Maintain, update, and synchronize multi-client proxy configurations in the Smoooth repository (Clash, FlClash, Surge, Shadowrocket). Use when adding or removing domains (HK banks, software, IP check, AI, brokers, crypto), updating node regex filters, modifying policy groups, or rebuilding and validating all client artifacts.
---

# smoooth-maintain

Maintain and synchronize all four proxy client configurations from this repository's single source of truth.

## Reference Docs

Load on demand when modifying groups, regexes, or client-specific syntax:

- `references/architecture.md`: Canonical 33 visible proxy groups, node filters, mainstream rule source matrix, and priority order.
- `references/client-specs.md`: Client-specific anti-leak templates and validation rules.

## Workflow

Run commands from the active release directory linked in the repository README.

1. **Classify the requested change:**
   - **Custom domain/process edit (`HKBank`, `Software`, `IPCheck`):** Edit `sources/HKBank.txt`, `sources/Software.txt`, or `sources/IPCheck.txt`.
   - **Structural edit (new policy group, new upstream ruleset, regex/multiplier tweak, DNS/TUN parameter):** Edit `scripts/groups.py`, `scripts/routing.py`, `scripts/network.py` or the relevant client template. Keep the Surge rules module aligned with the shared routes.
2. **Rebuild all artifacts:**
   ```bash
   python3 scripts/build.py
   ```
3. **Validate strictly:**
   ```bash
   python3 scripts/validate.py
   ```
   Verify output ends with `ALL VALIDATIONS PASSED!`.
4. **Review diff & push (when user asks to publish):**
   - Run `git status` and `git diff --stat` to confirm no personal secrets or stale files are staged.
   - Verify remote is `https://NAYM6s@github.com/NAYM6s/smoooth.git` (avoid wrong-account 403 keychain mismatch).
   - Commit and push to `main`. GitHub Actions will re-validate and purge jsDelivr CDN caches automatically.
