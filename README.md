# MCP Policy Mutation Coverage Suite

A local fixture entry point for measure whether authorization tests kill policy changes that widen tool scope.

## Current scope

Local policy evaluator, one wildcard operator, independent allow/deny fixture and JSON CLI report.

Day 1 exercises a local two-case allow-list profile and one operator. MCP transport, OPA/Cedar adapters and thirty-operator coverage are planned.

## Run from source

Python 3.10 or later is required. The fixture command uses the standard library.

```bash
PYTHONPATH=src python3 -m mcp_policy_mutation --input examples/sample.json
PYTHONPATH=src python3 -m mcp_policy_mutation --input examples/sample.json --output reports/sample.json
PYTHONPATH=src python3 -m unittest discover -s tests -v
```

An installed package also exposes `mcp-policy-mutation-suite --input examples/sample.json`. Package installation uses the declared setuptools build backend.

The CLI returns 0 for a passed supported evaluation, 1 for a completed evaluation with a failed check, and 2 for invalid input or output failure. JSON reports are deterministic for the same input. An output file is replaced atomically after evaluation. Existing output is retained on input-validation failure. Input and output paths must differ.

## Input and interpretation

A policy object with allow_tools and labeled tool/expected cases. The local evaluator recognizes explicit tool names and a wildcard.

The included fixture is original synthetic data. Keep real credentials, private traces and employer source outside public examples. The current local profile and supported behavior are defined by the source and regression tests. The version is a development checkpoint.

## Provenance and related work

Source and examples in this entry point were newly authored for this project. Existing projects inform the comparison and proposed integration scope. Their license obligations apply to any later reused source or fixtures.

- [MCP Conformance](https://github.com/modelcontextprotocol/conformance)
- [OPA](https://github.com/open-policy-agent/opa)
- [Cedar](https://github.com/cedar-policy/cedar)

## License

Apache-2.0. See LICENSE.
