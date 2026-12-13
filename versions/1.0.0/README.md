# Smoooth 1.0.0

[Client downloads](../../README.md) | [Rules](rules/) | [Surge module](Surge/Smoooth1.0.0-Rules.sgmodule) | [Checksums](SHA256SUMS)

## Build and test

Use Python 3.9+ and Node.js 22. Run from this directory.

```sh
python3 -m venv .venv
. .venv/bin/activate
python3 -m pip install -r requirements.txt
python3 scripts/build.py
python3 scripts/validate.py
python3 -m unittest discover -s tests
```

Edit [sources](sources/), [templates](templates/), or [scripts](scripts/) and rebuild.
