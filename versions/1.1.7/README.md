# Smoooth 1.1.7

[Stable downloads](../../README.md) | [Changelog](../../CHANGELOG.md) | [1.1.7 rules](rules/) | [1.1.7 Surge module](Surge/Smoooth1.1.7-Rules.sgmodule) | [1.1.7 checksums](SHA256SUMS)

## Build and test

Use Python 3.9+ and Node.js 22. Run from this directory.

```sh
python3 -m venv .venv
. .venv/bin/activate
python3 -m pip install -r requirements.txt
python3 scripts/build.py
python3 scripts/validate.py
python3 -m unittest discover -s tests
python3 scripts/build.py --check
```

Edit [sources](sources/), [templates](templates/), or [scripts](scripts/) and rebuild. The active build writes stable files at the repository root and versioned files here. Each tree has its own `SHA256SUMS`. Keep the root filenames and URLs unchanged when moving to a new release.

## Check domain conflicts

Run both online checks from this directory. They read public lists and local sources. They do not require a running client.

```sh
python3 scripts/check_upstream.py
python3 scripts/check_conflicts.py --report /tmp/smoooth-overlaps.txt
```

The [audit](scripts/check_conflicts.py) uses the ordered Clash/FlClash, Surge and Shadowrocket rule tables. It checks exact hosts, suffixes at label boundaries and literal keywords found in rule values. It compares policies, sources, rule order and affected clients against the [baseline](sources/reviewed-overlaps.json). A pair can overlap even if a third, earlier rule wins. First-match probes separately check representative Apple, media, banking, shared SDK and AI requests, including the macOS Gemini signaling and speech conditions.

Clash domain MRS providers use the same upstream's text equivalents, with a YAML fallback for empty or unavailable lists. The audit excludes IP ranges, built-in geodata, private modules and arbitrary process or URL patterns. It cannot predict all possible combinations of keywords or subdomains. Verify actual routing in the client after refresh.

The workflow runs this check on relevant pushes, pull requests, manual runs and Mondays at 00:00 UTC. An unreadable source, a new or changed overlap, or a failed routing probe fails the job. Retired pairs are reported. The workflow retains the detailed report for 14 days when available. The publish job requires both the build and audit to pass.

To review an upstream change, add `--candidate /tmp/smoooth-candidate.json` to the audit command. Inspect NEW entries and resolve incorrect routes first. For intentional changes, review the diff and replace the baseline with the candidate in a separate edit. Rerun the audit and tests. The command never refreshes the baseline automatically.

## Verify Surge on macOS

After loading the hosted profile, wait for its subscription and rulesets to finish downloading. With Surge running in rule mode, run `python3 scripts/check_surge.py`. The check needs a recent Surge Mac CLI with JSON output. Use `--cli /path/to/surge-cli` for a custom installation.

The script checks the standard profile's 27 rulesets, one subscription, the ordered choices of 19 application groups, active selections and 29 sample routes. The checks cover Stitch and the 1Password cache, and compare requests from the macOS Gemini executable and curl for both the signaling and speech hosts. Only the Gemini executable should take the dedicated route for those two hosts. Valid saved selections may differ from the default. Extra modules can change the resource counts. Rule explanations may trigger DNS lookups. The script does not switch profiles, change selections or print private URLs and node names.

Exit code 0 means the checks passed. Review any warnings about unused regions or explicit direct selections. Exit code 1 indicates a failed check and 2 indicates that the CLI or its response could not be read.
