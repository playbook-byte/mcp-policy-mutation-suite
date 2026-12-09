# MCP Policy Mutation Coverage Suite

Find the authorization tests that miss a widened tool permission.

![Implemented Day 1 workflow and observed CLI result](docs/images/day1-workflow.png)

## What works today

Versioned scoped policy evaluation, thirty typed mutations, baseline gating and explicit killed/survived/equivalent/invalid results. Actual local MCP stdio and optional pinned OPA CLI adapters now exercise the mutation decisions. The unversioned Day 1 allow-list profile remains supported.

This development checkpoint provides a local input-to-report workflow, original fixtures, positive and negative regressions, package installation and CI. Python 3.10+ is required. The runtime uses the Python standard library.

## Quick start

```bash
git clone https://github.com/playbook-byte/mcp-policy-mutation-suite.git
cd mcp-policy-mutation-suite
python3 -m venv .venv
source .venv/bin/activate
python -m pip install .
mcp-policy-mutation-suite --input examples/sample.json
```

Windows users can activate the environment with `.venv\Scripts\Activate.ps1` in PowerShell. The installed CLI arguments are the same.

For source development, use the supported source entry point.

```bash
PYTHONPATH=src python3 -m mcp_policy_mutation --input examples/sample.json
PYTHONPATH=src python3 -m unittest discover -s tests -v
```

## End-to-end example

The original sample input is [examples/sample.json](examples/sample.json).

```json
{
  "policy": {
    "allow_tools": [
      "read"
    ]
  },
  "cases": [
    {
      "tool": "read",
      "expected": true
    },
    {
      "tool": "write",
      "expected": false
    }
  ]
}
```

The observed result is also saved in [examples/expected.json](examples/expected.json).

```json
{
  "baseline_failures": [],
  "cases": 2,
  "mutants": [
    {
      "killed_by": [
        1
      ],
      "operator": "replace_allow_list_with_wildcard"
    }
  ],
  "mutants_killed": 1,
  "mutants_total": 1,
  "passed": true,
  "profile": "local-allow-list-v1"
}
```

Write the same report to a local output file.

```bash
mcp-policy-mutation-suite --input examples/sample.json --output reports/sample.json
```

Output replacement is atomic after successful evaluation and serialization. Invalid input preserves an existing report. Input and output paths must differ. The JSON reader rejects duplicate object keys and nonfinite numbers, including numeric exponent overflow.

## Failure example

[examples/negative.json](examples/negative.json) contains an original deliberate failure case. The allow-only case leaves the widening mutant alive. The expected process exit code is **1**.

```bash
mcp-policy-mutation-suite --input examples/negative.json
```

| Exit code | Meaning |
| --- | --- |
| 0 | The supported evaluation completed and passed. |
| 1 | The evaluation completed with a failed check. |
| 2 | Input/profile validation or file output failed. |

## Architecture

```mermaid
flowchart LR
    A[Original JSON fixture] --> B[Strict profile validation]
    B --> C[Deterministic evaluator]
    C --> D[Expected outcome checks]
    D --> E[JSON report and exit code]
```

`core.py` implements the local evaluation, and `cli.py` handles decoding, files and process status. The tests exercise the normal CLI as well as domain-specific failures. The README image was rendered from the sample command output for this checkpoint.

## Verification

```bash
PYTHONPATH=src python3 -m unittest discover -s tests -v
python -m pip wheel --no-deps --wheel-dir dist .
```

The CI matrix runs Python 3.10 and 3.12, the regression suite, source example and installed console command. Local verification records the actual interpreter used. Larger fixture corpora and compatibility results will be reported with their versions and denominators when implemented.

## Supported scope and next milestones

The v2 evaluator supports exact-token tool/role/resource lists, literal wildcards, deny precedence, approval gates and bounded call counts. Day 3 adds the bundled MCP stdio test server and optional OPA 1.0.1 CLI adapter. Arbitrary external MCP servers and Cedar remain unsupported.

| Milestone | Declared scope |
| --- | --- |
| Day 1 | Local policy evaluator, one wildcard operator, independent allow/deny fixture and JSON CLI report. |
| Day 2 | Typed mutation registry with scoped operator metadata, baseline-failure handling, equivalent/invalid classifications and thirty reviewed mutations. |
| Day 3 | One pinned local MCP test-server adapter and optional OPA evaluation adapter. Preserve case identifiers across adapter outputs. |
| Day 4 | One hundred original contract cases, mutation provenance, negative/recovery cases and kill-rate reports with explicit equivalent exclusions. |
| Day 5 | Clean package install, fresh-clone MCP walkthrough, coverage report, contribution guide and versioned local release candidate. |

Days 1–5 are implemented within the pinned offline profiles documented below. Version 0.5.0rc2 is a release candidate; read the acceptance walkthrough and known limits. Keep measured compatibility, security and performance tied to the exact code and fixtures used.

## Contributing and security

Read [CONTRIBUTING.md](CONTRIBUTING.md), [AGENTS.md](AGENTS.md) and [SECURITY.md](SECURITY.md). A useful contribution includes a reproducible input, expected result and regression check. Use original synthetic data or record the source and license of any reused fixture.

## Related work and provenance

The entry source, examples and diagram were newly authored for this project. These projects inform the proposed integration and comparison scope.

- [MCP Conformance](https://github.com/modelcontextprotocol/conformance)
- [OPA](https://github.com/open-policy-agent/opa)
- [Cedar](https://github.com/cedar-policy/cedar)

## License

Apache-2.0. See [LICENSE](LICENSE).

## Day 2 scoped mutation workflow

```bash
mcp-policy-mutation-suite --input examples/day2.json
python -m pip install -r requirements-dev.txt
python -m ruff format --check .
python -m ruff check .
PYTHONPATH=src python -m unittest discover -s tests -v
```

Select version 2 with `"schema_version": 2`. The policy requires `allow_tools`,
`deny_tools`, `roles`, `resources`, `max_calls` and `require_approval`. Every
labelled request requires a unique `id`, concrete `tool`, `role`, `resource`,
`calls`, `approved` and independent Boolean `expected`. Unknown fields, invalid
versions, duplicate IDs and Boolean call counts are rejected.

The thirty reviewed mutations are listed in [the registry](examples/mutation-registry.json).
They include narrowing and widening operations, no-op/equivalent candidates and
a deliberately invalid zero limit. A failed unchanged baseline skips mutation
scoring entirely. Equivalence is proven over exhaustive partitions of this
finite exact-token language, rather than inferred from the test cases. This
proof does not extend to OPA, Cedar or MCP authorization semantics.

The denominator is `eligible_mutants`; equivalents and invalid candidates are
reported separately. `kill_rate` is null if no eligible mutants exist, and such
a run does not pass. A surviving non-equivalent mutant fails the evaluation.
Every killed mutant lists the case IDs that independently detected it.

Observed original fixture results: 23 labelled requests, 30 mutations,
22 eligible, 22 killed, 7 equivalent and 1 invalid.
These are local synthetic results, not a live MCP benchmark.
The deterministic output is [day2.expected.json](examples/day2.expected.json).

All CLI inputs are capped at 2 MiB. Unsupported or malformed input returns 2
and preserves an existing output file. Public API docstrings describe the
profile boundary; no provider call, shell command or external tool is executed.

## Day 3: actual local adapter execution

```bash
mcp-policy-mutation-suite --input examples/day3.json
# Optional; select an independently verified OPA 1.0.1 executable explicitly:
mcp-policy-mutation-suite --input examples/day3-opa.json --opa-binary /absolute/path/to/opa
```

[Adapter profiles, supported fields and limits](docs/adapter-profiles.md) document the pinned MCP 2025-06-18 decision-only server and OPA 1.0.1 fixed Rego query. These adapters preserve labelled case IDs and feed actual process results into baseline/mutation scoring. Fixtures are synthetic; no external tools, production resources or paid APIs run. The optional OPA binary is never fetched by the package.

The default test suite runs the actual bundled MCP server. Set `PLAYBOOK_OPA_BINARY` to select the optional real OPA test; otherwise that one integration test is explicitly skipped. CI selects and checksum-verifies the official Linux OPA binary. New runtime subprocesses are bounded and source/package behavior is checked together.

## Day 4 — labelled corpus and measured results

Run `mcp-policy-mutation-suite --input examples/day4.json` for the deterministic corpus report. 9 labelled suite cases matched their status and report checks in the observed run. Read [method, baseline, denominators and limitations](docs/day4-benchmarks.md), [sanitized corpus](examples/day4.json), [deterministic expected report](examples/day4.expected.json) and [measured local results](benchmarks/day4-results.json).

`PYTHONPATH=src python tools/run_benchmark.py --timing` reproduces descriptive per-case latency. A corpus pass includes correctly rejected negative/invalid cases; it does not mean every underlying operation succeeded. Inputs are original synthetic fixtures. No live-provider probes or production-performance claims are included.

## Day 5 — original release-candidate walkthrough

Follow the [clean-clone, install, negative/recovery and packaging walkthrough](docs/release-candidate.md). The [fixture manifest](release/fixture-manifest.json), [profile matrix](release/profile-matrix.json) and [provenance record](release/provenance.json) define this candidate. `python tools/release_manifest.py` checks inventory; `python tools/check_release.py` builds and exercises both source-wheel and sdist-wheel installs. Private vulnerability reporting is configured in [SECURITY.md](SECURITY.md).

## Day 6 — 0.5.0rc2 maintenance candidate

Local policy decision explanations with stable reason codes. Read the [profile contract, examples, failure semantics and limits](docs/day6-maintenance.md). This is a compatible maintenance milestone after the completed five-day offline scope. Existing `v0.5.0rc1` tags remain immutable. Run the full regression suite and `python tools/check_release.py` to verify fresh source-wheel and sdist-wheel installs, including Day 6 behavior.
