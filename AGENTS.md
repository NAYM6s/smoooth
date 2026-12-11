# Smoooth Project Guide

`Smoooth` (`https://github.com/NAYM6s/smoooth`) is a public, sanitized, multi-client proxy configuration repository targeting **Clash (Mihomo / Clash Verge Rev / Stash)**, **FlClash (JS override)**, **Surge (iOS & Mac)**, and **Shadowrocket**.

- **Remote repository:** `https://NAYM6s@github.com/NAYM6s/smoooth.git` (branch: `main`, Public / Plan A sanitized)
- **Current config version:** `Smoooth0.9.0` (controlled by `VERSION` in `scripts/build.py`)

## Core Architecture (Single Source of Truth)

Do **not** manually edit generated files under `rules/`, `Clash/`, `FlClash/`, `Surge/`, or `Shadowrocket/`. Always edit the source files and rebuild:

1. **Custom rule sources (`sources/`):**
   - `sources/HKBank.txt` -> Hong Kong banks (`香港银行`, default `DIRECT`)
   - `sources/Software.txt` -> Software download/update & desktop process routing (`软件分流`, default `DIRECT`; `PROCESS-NAME` is auto-stripped for Shadowrocket)
   - `sources/IPCheck.txt` -> IP/DNS leak detection sites (`IP检测`, default `节点选择`; `DOMAIN`/`DOMAIN-SUFFIX` entries are also auto-injected into Clash/FlClash `dns.nameserver-policy`)
2. **Generator & Validator (`scripts/`):**
   - `scripts/build.py`: Generates all `rules/{Clash,Surge,Shadowrocket}/*`, all 4 client configs (`Smoooth0.9.0.*`), Surge detached profile files (`Surge/Smoooth0.9.0-Local.conf` + `Surge/Smoooth0.9.0-Routing.dconf`), and `Surge/Smoooth0.9.0-Rules.sgmodule`. Automatically removes stale versioned artifacts.
   - `scripts/validate.py`: Enforces zero control characters, secret leak guard, YAML/regex validity, 1:1 provider-rule parity, client format purity, and FlClash JS Node.js runtime tests.
3. **CI/CD (`.github/workflows/`):**
   - `build.yml`: Runs on pushes to `sources/**` or `scripts/**`, builds, validates, auto-commits artifacts (`[skip ci]`), and purges jsDelivr CDN caches.
   - `check-upstream.yml`: Runs weekly (Mon 00:00 UTC / 08:00 CST) to verify all external jsDelivr ruleset URLs return HTTP 200.

## Standard Commands

```bash
# Rebuild all rulesets and 4 client configs
python3 scripts/build.py

# Run strict multi-client validation & secret leak guard
python3 scripts/validate.py
```

## Available Workspace Skills

Invoke via slash commands in Antigravity or plain language:

- `/smoooth-maintain`: Add/edit domains (HK banks, software, IP check, AI, brokers), tweak proxy groups or regex filters, rebuild, validate, and push.
- `/smoooth-release`: Bump `VERSION` (e.g., `0.9.0` -> `0.9.1`), clean stale versioned files, update `README.md`, validate, and release.
- `/smoooth-audit`: Audit upstream ruleset URL health, check DNS/IPv6/UDP anti-leak invariants, and inspect node regex filters.

## Project Context & History

Read `docs/CONTEXT.md` at the start of a new task if you need background on architectural decisions, upstream rule choices, DNS leak troubleshooting, or local macOS Git push settings.
