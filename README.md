# MCP Policy Mutation Coverage Suite

Find the authorization tests that miss a widened tool permission.

![Implemented Day 1 workflow and observed CLI result](docs/images/day1-workflow.png)

## What works today

Local policy evaluator, one wildcard operator, independent allow/deny fixture and JSON CLI report.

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

The current evaluator implements a local allow-list profile and one widening operator. MCP transport, OPA/Cedar integration and the thirty-mutation target are future milestones.

| Milestone | Declared scope |
| --- | --- |
| Day 1 | Local policy evaluator, one wildcard operator, independent allow/deny fixture and JSON CLI report. |
| Day 2 | Typed mutation registry with scoped operator metadata, baseline-failure handling, equivalent/invalid classifications and thirty reviewed mutations. |
| Day 3 | One pinned local MCP test-server adapter and optional OPA evaluation adapter. Preserve case identifiers across adapter outputs. |
| Day 4 | One hundred original contract cases, mutation provenance, negative/recovery cases and kill-rate reports with explicit equivalent exclusions. |
| Day 5 | Clean package install, fresh-clone MCP walkthrough, coverage report, contribution guide and versioned local release candidate. |

The later rows describe planned work. Keep measured compatibility, security and performance tied to the exact code and fixtures used.

## Contributing and security

Read [CONTRIBUTING.md](CONTRIBUTING.md), [AGENTS.md](AGENTS.md) and [SECURITY.md](SECURITY.md). A useful contribution includes a reproducible input, expected result and regression check. Use original synthetic data or record the source and license of any reused fixture.

## Related work and provenance

The entry source, examples and diagram were newly authored for this project. These projects inform the proposed integration and comparison scope.

- [MCP Conformance](https://github.com/modelcontextprotocol/conformance)
- [OPA](https://github.com/open-policy-agent/opa)
- [Cedar](https://github.com/cedar-policy/cedar)

## License

Apache-2.0. See [LICENSE](LICENSE).
