# Smoooth 1.1.5

[Stable downloads](../../README.md) | [Changelog](../../CHANGELOG.md) | [1.1.5 rules](rules/) | [1.1.5 Surge module](Surge/Smoooth1.1.5-Rules.sgmodule) | [1.1.5 checksums](SHA256SUMS)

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

## Verify Surge on macOS

After loading the hosted profile, wait for its subscription and rulesets to finish downloading. With Surge running in rule mode, run `python3 scripts/check_surge.py`. The check needs a recent Surge Mac CLI with JSON output. Use `--cli /path/to/surge-cli` for a custom installation.

The script checks the standard profile's 27 rulesets, one subscription, the ordered choices of 19 application groups, active selections and 12 sample routes. The checks compare the same signaling host from the macOS Gemini executable and curl to verify that only the Gemini process takes the dedicated route. Valid saved selections may differ from the default. Extra modules can change the resource counts. Rule explanations may trigger DNS lookups. The script does not switch profiles, change selections or print private URLs and node names.

Exit code 0 means the checks passed. Review any warnings about unused regions or explicit direct selections. Exit code 1 indicates a failed check and 2 indicates that the CLI or its response could not be read.
