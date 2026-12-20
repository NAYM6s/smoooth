# Smoooth 1.0.0

[Stable downloads](../../README.md) | [1.0.0 rules](rules/) | [1.0.0 Surge module](Surge/Smoooth1.0.0-Rules.sgmodule) | [1.0.0 checksums](SHA256SUMS)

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
