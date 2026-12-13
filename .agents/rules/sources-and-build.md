---
trigger: glob
globs:
  - "versions/*/sources/**"
  - "versions/*/scripts/**"
  - "versions/*/templates/**"
---

# Sources and Build Pipeline Rules

Paths below are relative to the active release directory.

- Supported rule prefixes in `sources/*.txt`: `DOMAIN`, `DOMAIN-SUFFIX`, `DOMAIN-KEYWORD`, `IP-CIDR`, `IP-CIDR6`, `PROCESS-NAME`.
- Do not add mainland China IP check sites (such as `ip.cn` or `ip138.com`) to `sources/IPCheck.txt`; they must remain direct for domestic vs. overseas split-routing comparison on `ip.skk.moe` and `ipcheck.ing`.
- Whenever `sources/IPCheck.txt` is modified, run `python3 scripts/build.py` so the updated domains are also injected into Clash and FlClash `dns.nameserver-policy`.
- Whenever new external rulesets are added in `scripts/routing.py`, use mainstream sources (`ACL4SSR@master`, `blackmatrix7@master`, `MetaCubeX@meta`, `forecho/broker-rules@main`, `onepiece-studio/merry@main`) served over `https://cdn.jsdelivr.net/gh/...` with short, clean provider keys.
- Run `python3 scripts/build.py && python3 scripts/validate.py` after every edit to `sources/` or `scripts/`.
