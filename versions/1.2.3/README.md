# Smoooth 1.2.3

[Stable downloads](../../README.md) | [Changelog](../../CHANGELOG.md) | [1.2.3 rules](rules/) | [1.2.3 Surge module](Surge/Smoooth1.2.3-Rules.sgmodule) | [1.2.3 checksums](SHA256SUMS)

## Upgrade from 1.2.2

Refresh the FlClash JS override, Clash YAML or Shadowrocket profile at its stable URL. In Surge, update and reload the detached routing file or merge both `[Proxy Group]` and `[Rule]` into a full private copy. Preserve your subscription, certificates and personal overrides. The optional three-list module does not define the Muse group. To roll back, restore the previous private copy or use the [1.2.2 files](../1.2.2/). For a detached rollback, point all four includes to the 1.2.2 routing file.

## Muse routing

The Muse selector appears between Google Gemini and AI平台. Its first choice is the US group. A regional group can switch members after latency tests. To keep one node, choose 手动选择 in Muse and pick a node there. Other groups using 手动选择 share this selection.

| Destination | Scope |
| --- | --- |
| `hatch.metaaivm.com`, `hatch-api.meta.ai`, `api.meta.ai`, `meta.graph.meta.com` | Exact host matches for all processes on all four clients |
| `graph.facebook.com` | Only when Surge or the Clash/FlClash core identifies `/Applications/Muse.app/Contents/MacOS/Muse` |

Shadowrocket skips the process condition. Unidentified processes, helpers and other apps keep their usual rules for the shared Facebook host. No entire Meta or Facebook domain is reassigned. Routing cannot restart a failed WebSocket or verify instruction delivery.

## Surge download rules

The full and detached profiles embed all 22 download rules after Software and before OpenAI. They still use the software selector in the original order. One BitTorrent expression omits redundant optional wildcards. Two 360 expressions now use bounded prefixes. The [source snapshot](sources/Download.list) comes from [ACL4SSR](https://github.com/ACL4SSR/ACL4SSR/blob/641b39c699024bb2f3815fed2a0e20acae58ab98/Clash/Download.list). The download rules and the [adaptation](scripts/surge_download.py) are provided under [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/).

These rules update with the Surge routing file or full profile. The daily upstream audit compares all active rows and their order, including process rules and URL expressions. If a change appears, review the upstream revision, update the snapshot and attribution, then rerun the build and regression checks. No upstream change is adopted automatically.

Clash, FlClash and Shadowrocket retain their existing providers. The proxy test URL, DNS, IPv6, UDP, existing selector order and defaults are unchanged.

## Build and test

Use Python 3.9+, Node.js 22 and Swift with Foundation. Run from this directory.

```sh
python3 -m venv .venv
. .venv/bin/activate
python3 -m pip install -r requirements.txt
python3 scripts/build.py
python3 scripts/validate.py
python3 -m unittest discover -s tests
python3 scripts/build.py --check
swift scripts/check_download.swift
```

Edit [sources](sources/), [templates](templates/), or [scripts](scripts/) and rebuild. The active build writes stable files at the repository root and versioned files here. Each tree has its own `SHA256SUMS`. Keep the root filenames and URLs unchanged when moving to a new release.

## Check Surge download performance

The [Swift check](scripts/check_download.swift) compares 28,512 boolean results across the three changed expressions, including case sensitivity, punctuation and Unicode. It measures five scans of a synthetic 2,048-character URL that matches none of the seven download expressions. The median for each changed expression and for the complete scan must be at least four times faster than the original on the same runner, in both case modes. These timings describe the parser workload only. Mobile performance depends on the device and traffic.

## Verify FlClash on macOS

Run `python3 scripts/check_flclash_core.py` with the FlClash application installed, or pass `--core PATH`. The script uses a private unprivileged copy of the core, synthetic nodes and public rule data. It first validates the rendered override. A second pass expands the 24 classical providers into ordinary rules so the parser checks their contents and can identify a failing provider and row. The temporary target in that pass is used only for syntax checking. The three binary MRS providers are excluded. This test does not connect to subscription nodes or measure Android startup behavior.

The daily online audit compares the ordered ChinaMedia snapshot with upstream, allowing the reviewed iQIYI fix. Any further difference needs review. It also checks the syntax of remote FlClash URL expressions with Python. Run the local core check before release for native parser coverage.

## Check domain conflicts

Run both online checks from this directory. They read public lists and local sources. They do not require a running client.

```sh
python3 scripts/check_upstream.py
python3 scripts/check_conflicts.py --compare-ai --report /tmp/smoooth-overlaps.txt
```

The [upstream check](scripts/check_upstream.py) probes public URLs and MRS compression headers and verifies GitHub repository ownership and archive status. The known blackmatrix7 archive generates a warning while the legacy media, Microsoft and cryptocurrency rules are being reviewed. An unrecognized archive, unexpected owner or unavailable dependency fails the job. Use `--urls-only` for a quick HEAD check.

The [audit](scripts/check_conflicts.py) uses the ordered Clash/FlClash, Surge and Shadowrocket rule tables. It checks exact hosts, suffixes at label boundaries and literal keywords found in rule values. It compares policies, sources, rule order and affected clients against the [baseline](sources/reviewed-overlaps.json). A pair can overlap even if a third, earlier rule wins. First-match probes separately check representative Apple, media, banking, shared SDK and AI requests, including the macOS Gemini signaling and speech conditions.

Clash domain MRS providers use the same upstream's text equivalents, with a YAML fallback for empty or unavailable lists. The audit excludes IP ranges, built-in geodata, private modules and arbitrary process or URL patterns. It cannot predict all possible combinations of keywords or subdomains. Verify actual routing in the client after refresh.

Each `ROUTE` entry compares the reviewed policy with the actual first match and names the winning source. Finance changes and unexpected direct or default-block policies are highlighted. Negative controls include Ecolab and a synthetic name containing the Colab substring. A text-only result of `unmatched` leaves IP and fallback processing to the client.

With `--compare-ai`, the report lists differences from the [MetaCubeX AI data](https://github.com/MetaCubeX/meta-rules-dat/tree/meta/geo/geosite). Each candidate domain or suffix is sampled at its own name. `AI-REVIEW` entries are advisory, including unavailable comparison feeds. They never modify rules. Check whether a candidate is shared across applications before adding it.

The workflow runs both checks on relevant pushes, pull requests, manual runs and daily at 00:00 UTC. An unreadable source, a new or changed overlap, or a failed routing probe fails the job. Retired pairs are reported. The workflow retains the detailed report for 14 days when available. The publish job requires the build, upstream and routing checks to pass.

To review an upstream change, add `--candidate /tmp/smoooth-candidate.json` to the audit command. Inspect NEW entries and resolve incorrect routes first. For intentional changes, review the diff and replace the baseline with the candidate in a separate edit. Rerun the audit and tests. The command never refreshes the baseline automatically.

## Verify Surge on macOS

After loading the hosted profile, wait for its subscription and rulesets to finish downloading. With Surge running in rule mode, run `python3 scripts/check_surge.py`. The check needs a recent Surge Mac CLI with JSON output. Use `--cli /path/to/surge-cli` for a custom installation.

The script checks the standard profile's 26 external rulesets, one subscription, the ordered choices of 20 application groups, active selections and 50 routing cases. Muse checks cover four exact hosts and compare the shared Facebook host for Muse and curl. The checks cover domestic IP controls, Gemini web services, Colab and Ecolab, Netflix, software downloads, Stitch and the 1Password cache, and compare requests from the macOS Gemini executable and curl for both the signaling and speech hosts. Only the Gemini executable should take the dedicated route for those two hosts. Valid saved selections may differ from the default. Extra modules can change the resource counts. Rule explanations may trigger DNS lookups. The script does not switch profiles, change selections or print private URLs and node names.

Exit code 0 means the checks passed. Review any warnings about unused regions or explicit direct selections. Exit code 1 indicates a failed check and 2 indicates that the CLI or its response could not be read.

## Compare Surge Smart in private copies

After building, run `python3 scripts/surge_trial.py ../../.local-backups/Smoooth1.2.3-Surge-Trial` with a new directory. Keep the resulting files private. Each copy replaces just the Microsoft selector with the same Hong Kong subscription filter. One uses url-test and one uses Smart. The standard subscription, shared Hong Kong group and Broker selector are unchanged. The normal 19-selector check intentionally flags the Microsoft group in these copies.

1. Set your subscription only in private copies. Confirm the trial Microsoft group has usable Hong Kong members before sending traffic. An empty group can fall back to DIRECT. Match the other saved choices in both copies.
2. Compare similar Microsoft workloads over 24–48 hours per profile. Record connection attempts, timeouts, repeated failures, connection latency and sign-in issues. No decryption is required. The three new software download hosts use the software group and should be excluded from this comparison.
3. Switch back to the standard profile after testing or if sign-in or connection reliability worsens. Smart can change the exit for new connections. See the [Surge Smart documentation](https://manual.nssurge.com/policy-groups/smart.html).
