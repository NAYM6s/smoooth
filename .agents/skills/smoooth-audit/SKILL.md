---
name: smoooth-audit
description: Audit the Smoooth repository for upstream ruleset URL health (HTTP 200), DNS/IPv6/UDP anti-leak regressions, duplicate providers, high-multiplier regex coverage, and accidental secret leaks. Use when the user asks for a periodic health check, maintenance audit, or leak diagnosis.
---

# smoooth-audit

Run a comprehensive health and anti-leak audit on the Smoooth repository.

## Steps

Run commands from the active release directory linked in the repository README.

1. **Run local validator:**
   ```bash
   python3 scripts/validate.py
   ```
2. **Check external upstream ruleset URLs:**
   Run a Python HTTP HEAD check against every `cdn.jsdelivr.net/gh/...` URL referenced in `Clash/*.yml`, `Surge/*.conf`, and `Shadowrocket/*.conf` (excluding `NAYM6s/smoooth`, `fluentui-emoji`, and `PolicyGroupIcons`), reporting any non-200 or timed-out link.
3. **Inspect anti-leak invariants:**
   - Confirm `ipv6` is `false` across all 4 clients (`ipv6-vif = disabled` on Surge, `prefer-ipv6 = false` on Shadowrocket).
   - Confirm every `DOMAIN` / `DOMAIN-SUFFIX` in `sources/IPCheck.txt` is present in Clash and FlClash `dns.nameserver-policy`.
   - Confirm `ChinaMax` and `geosite:cn` are not used in China direct rules.
4. **Summarize findings:**
   Report healthy URL count, any broken or archived upstream repos, and recommended fixes before making edits.
