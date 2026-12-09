# 0.5.0rc2 release candidate

This candidate extends the completed bounded five-day offline scope with Day 6 maintenance. It is a prerelease of the documented profiles, not certification of production readiness, full provider compatibility or general security coverage. The accepted Git tag is `v0.5.0rc2`; exact revision and CI receipts accompany the local handoff. No PyPI upload or paid/live provider probe is part of this release.

## Clean-clone walkthrough

```bash
git clone https://github.com/playbook-byte/mcp-policy-mutation-suite.git
cd mcp-policy-mutation-suite
git checkout v0.5.0rc2
python3 -m venv .venv
.venv/bin/python -m pip install .
.venv/bin/mcp-policy-mutation-suite --input examples/day5.json
.venv/bin/mcp-policy-mutation-suite --input examples/day5-negative.json
# The preceding deliberately rejected evaluation returns 1.
.venv/bin/mcp-policy-mutation-suite --input examples/day5-recovery.json
.venv/bin/mcp-policy-mutation-suite --input examples/day4.json
```

Use a separate output path with `--output`; malformed input returns 2 and must preserve an existing report. `mcp-policy-mutation-suite` is the installed console entry point. v1/v2 and the dated recorded adapters remain supported; changing the package version does not change their schema selectors.

The day5 fixture executes the actual bundled MCP stdio server, including initialization, tool discovery, case identity and mutation evaluation. The negative fixture deliberately corrupts a baseline label and must stop scoring; recovery restores the label. release/coverage.json records contract/mutation coverage (not source-line coverage): 100 labelled requests and exact equivalent/invalid exclusions from the Day 4 observed corpus. For optional OPA, run the examples/day3-opa.json CLI with --opa-binary pointing at the selected verified 1.0.1 binary.

## Packaging acceptance

Install `requirements-dev.txt` and `requirements-release.txt` in a development environment. Run Ruff format/check, unittest, `python tools/release_manifest.py` and `python tools/check_release.py`. The latter builds a wheel and sdist, checks license/version/data inclusion, unpacks only safe members, builds again from the sdist, installs both wheels into separate fresh environments and executes positive/negative/recovery/corpus walkthroughs outside the source tree. Runtime installs use local wheels with --no-index/--no-deps; acquisition of build tools is a separate setup step. Existing optional adapters have separate selected-dependency tests.

`release/fixture-manifest.json` inventories every shipped example/benchmark file by bytes/SHA-256 and records actual corpus denominators. `--write` explicitly regenerates it after an intentional fixture edit; CI defaults to checking. `release/profile-matrix.json` records exact supported pins, and `release/provenance.json` states original material and dependency-lock limits. Hashes establish content identity, not signer trust. Build receipts record artifact hashes; bit-for-bit archive reproducibility is not claimed.

## Compatibility and known limits

Finite exact-token local policy semantics only. The MCP server is fixed and effect-free; arbitrary servers and Cedar are unsupported. OPA is an optional trusted executable, selected explicitly with --opa-binary and exact version 1.0.1. Wildcards are literal tokens; this is not a production authorization service.

See docs/adapter-profiles.md for complete field/encoding boundaries and docs/day4-benchmarks.md for measured baselines, denominators and latency limits. The bundled benchmark receipt is one observed local run, not a production SLA. The default runtime uses the Python standard library; optional external components are explicitly selected. No personal traces, secrets or private planning belong in a distribution.

## Maintainer and disclosure

Maintainer: [playbook-byte](https://github.com/playbook-byte). General questions and contribution proposals use this repository's issues. Vulnerability details use [private reporting](https://github.com/playbook-byte/mcp-policy-mutation-suite/security/advisories/new), which is enabled for this candidate. Do not open a public issue containing sensitive reproduction data. Include the affected tag/commit and a minimal synthetic case. There is no promised response SLA.

## Day 6 candidate changes

The current candidate is 0.5.0rc2; v0.5.0rc1 is preserved. See [Day 6 scope and limits](day6-maintenance.md). The release checker runs new fixtures from both installed wheel paths; new negative fixtures retain their documented failure exits. Live probes and unsigned-integrity limits retain their original status.
