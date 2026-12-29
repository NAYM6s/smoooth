# Smoooth Project Guide

Smoooth publishes sanitized configurations for Clash, FlClash, Surge and Shadowrocket. The public repository is `https://github.com/NAYM6s/smoooth` on `main`.

The only active release is [Smoooth 1.2.3](versions/1.2.3/). Keep published version paths intact. The [1.0.0](versions/1.0.0/), [1.1.0](versions/1.1.0/), [1.1.1](versions/1.1.1/), [1.1.2](versions/1.1.2/), [1.1.3](versions/1.1.3/), [1.1.4](versions/1.1.4/), [1.1.5](versions/1.1.5/), [1.1.6](versions/1.1.6/), [1.1.7](versions/1.1.7/), [1.2.0](versions/1.2.0/), [1.2.1](versions/1.2.1/) and [1.2.2](versions/1.2.2/) archives are frozen. Only the active build may update the stable files. Run all project commands from that directory. See [maintenance instructions](versions/1.2.3/AGENTS.md) and [project context](docs/CONTEXT.md).

- Edit `sources/` for custom rules, `scripts/` for shared policies and routing, and `templates/` for client-specific settings. The version and CDN base are in `scripts/settings.py`.
- Never edit generated files in `rules/`, `Clash/`, `FlClash/`, `Surge/` or `Shadowrocket/` by hand. Keep subscriptions, credentials and certificates private.
- Preserve policy order, default exits, DNS separation, IPv6 settings and UDP rejection. Rebuild and validate after changes.

```sh
cd versions/1.2.3
python3 scripts/build.py
python3 scripts/validate.py
python3 -m unittest discover -s tests
python3 scripts/build.py --check
swift scripts/check_download.swift
```

The [release workflow](.github/workflows/smoooth-1.2.3.yml) validates changes, publishes the current artifacts and checks upstream rules daily. Keep the published files, SHA256SUMS, workflow paths and English download links aligned.
