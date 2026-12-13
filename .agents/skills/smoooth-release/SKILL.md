---
name: smoooth-release
description: Bump the Smoooth config version number, regenerate all versioned client files, update README links, validate, and prepare a clean Git release commit. Use when the user asks to bump version, cut a new release, or rename Smoooth config outputs.
---

# smoooth-release

Cut a new versioned release of all Smoooth client configurations cleanly.

## Steps

1. **Confirm target version:** Ask or confirm the new version string.
2. **Prepare the version directory.** Use `versions/<version>/` and keep `VERSION` in `scripts/settings.py` consistent with the directory name. Start from the active sources, scripts, templates, tests and dependency files, without carrying over generated outputs or their manifest.
3. **Update release paths.** Align the workflow, README links, and AGENTS.md with the new release. Keep only the current release in the published tree. Preserve private files and Git history.
4. **Rebuild and validate** from the new version directory.
   ```bash
   python3 scripts/build.py
   python3 scripts/validate.py
   python3 -m unittest discover -s tests
   python3 scripts/build.py --check
   ```
   Confirm `ALL VALIDATIONS PASSED!` and check the new manifest. The builder does not delete older directories.
5. **Commit & push (with user confirmation):**
   - Check `git status` to verify old versioned files show as deleted/renamed and new ones as added.
   - Commit with `chore(release): bump to Smoooth<new>` and push to `origin main`.
   - Remind the user to update the remote URL in Clash / FlClash / Shadowrocket / Surge clients if the filename changed.
