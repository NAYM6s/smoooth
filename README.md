# smoooth

Multi-client proxy routing configurations and automated release pipeline for **Clash (Mihomo / Clash Verge Rev / Stash)**, **FlClash**, **Surge (iOS & Mac)**, and **Shadowrocket** (public, sanitized edition).

## Key Features

- **Single Source of Truth & Automated CI:** Edit `sources/HKBank.txt` (Hong Kong banks), `sources/Software.txt` (software downloads & desktop process rules), or `sources/IPCheck.txt` (IP/DNS leak testing sites) and push to `main`. GitHub Actions automatically rebuilds all four client configs and rulesets, runs strict syntax/anti-leak/empty-group/secret checks, commits updated artifacts, and purges jsDelivr CDN caches.
- **Mainstream Upstream Rulesets:** Consolidated onto actively maintained upstream repositories — `ACL4SSR@master`, `blackmatrix7@master`, `MetaCubeX@meta` (binary `.mrs` for low mobile memory usage), `forecho/broker-rules@main`, and `onepiece-studio/merry@main` — updated automatically every 24 hours by clients.
- **Strict Anti-Leak Architecture:** Globally disables IPv6, isolates domestic and overseas encrypted DoH resolvers, configures primary/fallback overseas DNS failover, blocks UDP fallback to direct connections, and auto-injects `IPCheck` domains into Clash/FlClash `dns.nameserver-policy`.
- **Privacy-First (Sanitized Public Repo):** Completely decoupled from personal proxy subscriptions and private MITM certificates.

---

## Remote Config & Override URLs (jsDelivr CDN)

| Client | Purpose | Remote URL |
| :--- | :--- | :--- |
| **Clash Verge Rev / Mihomo / Stash** | Global override (YAML) | `https://cdn.jsdelivr.net/gh/NAYM6s/smoooth@main/Clash/Smoooth0.9.0.yml` |
| **FlClash** | Override script (JS) | `https://cdn.jsdelivr.net/gh/NAYM6s/smoooth@main/FlClash/Smoooth0.9.0.js` |
| **Shadowrocket** | Remote configuration (`.conf`) | `https://cdn.jsdelivr.net/gh/NAYM6s/smoooth@main/Shadowrocket/Smoooth0.9.0.conf` |
| **Surge (iOS & Mac)** | Minimal local private shell (Detached Profile, recommended) | `https://cdn.jsdelivr.net/gh/NAYM6s/smoooth@main/Surge/Smoooth0.9.0-Local.conf` |
| **Surge (iOS & Mac)** | Remote detached routing core (`#!include` target) | `https://cdn.jsdelivr.net/gh/NAYM6s/smoooth@main/Surge/Smoooth0.9.0-Routing.dconf` |
| **Surge (iOS & Mac)** | Standalone sanitized full template (all-in-one) | `https://cdn.jsdelivr.net/gh/NAYM6s/smoooth@main/Surge/Smoooth0.9.0.conf` |
| **Surge (iOS & Mac)** | Custom ruleset sync module (`.sgmodule`) | `https://cdn.jsdelivr.net/gh/NAYM6s/smoooth@main/Surge/Smoooth0.9.0-Rules.sgmodule` |

### Standalone Custom Ruleset URLs

- **Hong Kong Banks (`HKBank`):**
  - Clash: `https://cdn.jsdelivr.net/gh/NAYM6s/smoooth@main/rules/Clash/HKBank.yaml`
  - Surge: `https://cdn.jsdelivr.net/gh/NAYM6s/smoooth@main/rules/Surge/HKBank.list`
  - Shadowrocket: `https://cdn.jsdelivr.net/gh/NAYM6s/smoooth@main/rules/Shadowrocket/HKBank.list`
- **Software Routing (`Software`):**
  - Clash: `https://cdn.jsdelivr.net/gh/NAYM6s/smoooth@main/rules/Clash/Software.yaml`
  - Surge: `https://cdn.jsdelivr.net/gh/NAYM6s/smoooth@main/rules/Surge/Software.list`
  - Shadowrocket: `https://cdn.jsdelivr.net/gh/NAYM6s/smoooth@main/rules/Shadowrocket/Software.list`
- **IP & DNS Leak Detection (`IPCheck`):**
  - Clash: `https://cdn.jsdelivr.net/gh/NAYM6s/smoooth@main/rules/Clash/IPCheck.yaml`
  - Surge: `https://cdn.jsdelivr.net/gh/NAYM6s/smoooth@main/rules/Surge/IPCheck.list`
  - Shadowrocket: `https://cdn.jsdelivr.net/gh/NAYM6s/smoooth@main/rules/Shadowrocket/IPCheck.list`

---

## Client Setup Guides

### 1. Clash Verge Rev / Mihomo / Stash
- **Clash Verge Rev:** Go to **Profiles** -> right-click your subscription (or open **Global Extend Config**) -> create a remote Merge/Override pointing to `Clash/Smoooth0.9.0.yml` and enable it.
- **Stash:** Go to **Override** -> add a remote override using the `Clash/Smoooth0.9.0.yml` URL and enable it.

### 2. FlClash
- Import your proxy subscription as usual, then go to **Tools -> Scripts (Override)** -> import the `FlClash/Smoooth0.9.0.js` URL and enable it.

### 3. Shadowrocket
- Add your proxy subscription on the home screen first. Then go to **Config -> `+`** -> paste the `Shadowrocket/Smoooth0.9.0.conf` URL, download it, and tap **Use Config**.
- Make sure **Global Routing** is set to **Config**, and enable **UDP Forwarding** under **Settings -> UDP**.

### 4. Surge (iOS & Mac)
- **Option A — Detached Profile (Recommended, Surge iOS 5.22+ / Mac 6.9+):**
  - Download `Surge/Smoooth0.9.0-Local.conf` locally (sync between Mac & iOS via iCloud Drive), replace `<YOUR_SUBSCRIPTION_URL>` on the single `订阅节点` line with your personal subscription URL, and configure your local `[MITM]` CA certificate on-device.
  - All `[General]`, `[Host]`, 33 `[Proxy Group]` definitions, and `[Rule]` sections are loaded remotely via `#!include` from `Surge/Smoooth0.9.0-Routing.dconf` (`#!MANAGED-CONFIG`, 24-hour auto-update). Future rule, regex, or proxy-group updates sync remotely without ever touching your local subscription URL or MITM certificate.
- **Option B — Standalone Full Template (All-in-One):**
  - Download `Surge/Smoooth0.9.0.conf` locally, replace `<YOUR_SUBSCRIPTION_URL>` under `[Proxy Group]`, and keep your MITM certificate locally. Custom rules still auto-sync daily via `rules/Surge/*.list`.
- **Option C — Ruleset Module Only:**
  - If you already maintain your own Surge profile (with `软件分流`, `IP检测`, and `香港银行` groups) and only want to sync the custom rulesets, install `Smoooth0.9.0-Rules.sgmodule` under **Modules**.

---

## Maintenance Workflow

1. Edit any source file locally or directly on GitHub:
   - `sources/HKBank.txt` — Hong Kong bank domains
   - `sources/Software.txt` — Software download mirrors, update domains, and desktop `PROCESS-NAME` rules
   - `sources/IPCheck.txt` — IP/DNS leak detection domains (automatically synced to Clash & FlClash `dns.nameserver-policy`)
2. Commit and push to `main`.
3. **GitHub Actions handles the rest:** rebuilds all four client configs and rulesets -> runs control-character, regex, empty-group, and secret-leak validations -> auto-commits generated artifacts -> purges jsDelivr CDN caches.
4. Wait for scheduled client updates or manually refresh external resources/overrides to apply immediately.

### Local Build & Validation

```bash
python3 scripts/build.py
python3 scripts/validate.py
```

### Version Bumping

To cut a new version, update `VERSION` at the top of `scripts/build.py` (currently `"0.9.0"`, generating `Smoooth0.9.0.*`), update the versioned URLs in `README.md` / `AGENTS.md`, rebuild, validate, and push to `main`. Stale versioned artifacts are cleaned up automatically by `scripts/build.py`.
