---
name: smoooth-release
description: Bump the Smoooth config version number (for example from 0.9.0 to 0.9.1 or 1.0.0), regenerate all versioned client files, update README links, validate, and prepare a clean Git release commit. Use when the user asks to bump version, cut a new release, or rename Smoooth config outputs.
---

# smoooth-release

Cut a new versioned release of all Smoooth client configurations cleanly.

## Steps

1. **Confirm target version:** Ask or confirm the new version string (e.g., `0.9.1` -> outputs `Smoooth0.9.1.*`).
2. **Update `scripts/build.py`:**
   - Change `VERSION = "<old>"` to `VERSION = "<new>"`.
   - Update the module docstring filenames to match.
3. **Update `README.md` and `AGENTS.md`:**
   - Replace old `Smoooth<old>` URLs and references with `Smoooth<new>`.
4. **Rebuild and validate:**
   ```bash
   python3 scripts/build.py
   python3 scripts/validate.py
   ```
   Confirm `scripts/build.py` removed old versioned files from `Clash/`, `FlClash/`, `Surge/`, and `Shadowrocket/`, and `validate.py` printed `ALL VALIDATIONS PASSED!`.
5. **Commit & push (with user confirmation):**
   - Check `git status` to verify old versioned files show as deleted/renamed and new ones as added.
   - Commit with `chore(release): bump to Smoooth<new>` and push to `origin main`.
   - Remind the user to update the remote URL in Clash / FlClash / Shadowrocket / Surge clients if the filename changed.
