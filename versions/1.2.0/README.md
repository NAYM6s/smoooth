# Smoooth 1.2.0

[Stable downloads](../../README.md) | [Changelog](../../CHANGELOG.md) | [1.2.0 rules](rules/) | [1.2.0 Surge module](Surge/Smoooth1.2.0-Rules.sgmodule) | [1.2.0 checksums](SHA256SUMS)

## Upgrade from 1.1.7

Refresh the stable profile or JS override, then refresh the external resources. For a private detached Surge profile, update and reload its linked routing file. Keep your local subscription and certificates. There are still 27 Surge rulesets. The optional three-list module continues to supply only IP checks, banking and downloads. Updating it alone cannot migrate AI providers.

The project now maintains [OpenAI](sources/OpenAI.txt), [Claude](sources/Claude.txt) and [Gemini](sources/Gemini.txt) as separate lists. The three client formats share the same source files. The standard selectors and regional testing settings are unchanged. The dedicated AI lists use service domains and specific shared hosts. Broad OpenAI matches for shared payment and telemetry services, the two legacy IP addresses and AS20473 have been removed. Shared hosts and IP-only connections now continue to later rules unless another service rule matches. Verify sign-in, voice and payment flows after updating.

For rollback, use the [1.1.7 files](../1.1.7/) together. In the detached Surge profile use the old routing URL in all four includes. Rolling third-party subscriptions may still change independently.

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

The script checks the standard profile's 27 rulesets, one subscription, the ordered choices of 19 application groups, active selections and 44 routing cases. The checks cover domestic IP controls, Gemini web services, Colab and Ecolab, Netflix, software downloads, Stitch and the 1Password cache, and compare requests from the macOS Gemini executable and curl for both the signaling and speech hosts. Only the Gemini executable should take the dedicated route for those two hosts. Valid saved selections may differ from the default. Extra modules can change the resource counts. Rule explanations may trigger DNS lookups. The script does not switch profiles, change selections or print private URLs and node names.

Exit code 0 means the checks passed. Review any warnings about unused regions or explicit direct selections. Exit code 1 indicates a failed check and 2 indicates that the CLI or its response could not be read.

## Compare Surge Smart in private copies

After building, run `python3 scripts/surge_trial.py ../../.local-backups/Smoooth1.2.0-Surge-Trial` with a new directory. Keep the resulting files private. Each copy replaces just the Microsoft selector with the same Hong Kong subscription filter. One uses url-test and one uses Smart. The standard subscription, shared Hong Kong group and Broker selector are unchanged. The normal 19-selector check intentionally flags the Microsoft group in these copies.

1. Set your subscription only in private copies. Confirm the trial Microsoft group has usable Hong Kong members before sending traffic. An empty group can fall back to DIRECT. Match the other saved choices in both copies.
2. Compare similar Microsoft workloads over 24–48 hours per profile. Record connection attempts, timeouts, repeated failures, connection latency and sign-in issues. No decryption is required. The three new software download hosts use the software group and should be excluded from this comparison.
3. Switch back to the standard profile after testing or if sign-in or connection reliability worsens. Smart can change the exit for new connections. See the [Surge Smart documentation](https://manual.nssurge.com/policy-groups/smart.html).
