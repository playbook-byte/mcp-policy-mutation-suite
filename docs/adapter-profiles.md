# Supported local policy adapter profiles

These are bounded interoperability profiles, not MCP or OPA certifications. All fixtures are original synthetic inputs. No external resource operation, model call or production permission enforcement occurs.

## MCP stdio: `mcp-local-stdio-2025-06-18-v1`

Add `adapter_profile` to the unchanged version-2 policy/case envelope. The CLI starts only its bundled Python test-server module. It negotiates MCP `2025-06-18`, sends the initialized notification, discovers a fixed tool set, and collects typed decision results using the original case IDs. The mutation runner uses those actual process responses for baseline and eligible-mutant evaluation.

The server exposes decision-only tools: role, resource, call count and approval are synthetic case fields. They are **not** authenticated principals or real approval records. A denial is a successful policy evaluation whose `allowed` field is false, not a tool execution failure. This adapter does not support arbitrary MCP servers, HTTP transport, resources, prompts, subscriptions or tool effects.

The current pipe selector implementation is tested on POSIX/Linux; Windows stdio is not claimed. The profile accepts at most 256 cases, 64 KiB JSON-line frames, a 20-second cumulative session budget and two-second response waits. The fixed child is closed/killed and its private temporary suite is removed after success or failure. Unknown versions, mismatched IDs, protocol errors, missing decisions and nonboolean results fail explicitly. No protocol error is converted into a successful deny decision.

Primary references: [MCP lifecycle](https://modelcontextprotocol.io/specification/2025-06-18/basic/lifecycle), [MCP tools](https://modelcontextprotocol.io/specification/2025-06-18/server/tools). The implementation uses initialization, tool discovery/calls and structured-content results from that dated profile; it does not claim the latest protocol version.

## Optional OPA CLI: `opa-cli-1.0.1-v1`

Select the OPA profile in JSON **and** explicitly pass `--opa-binary /absolute/path/to/opa`. No executable is selected by fixture content or downloaded at runtime. Version 1.0.1 is required. The adapter evaluates only the bundled `allow.rego` and fixed `data.playbook.decisions` query. It strips inherited `OPA_*` flag overrides and uses finite subprocess/evaluation timeouts. The caller-selected executable remains trusted; the post-read output cap is not a general hostile-process memory sandbox.

The Rego policy independently expresses this repository's finite allow/deny/role/resource/call-limit/approval predicate. Case IDs and boolean outcomes must be complete and exact. An undefined query, partial output or JSON-RPC/tool error is never interpreted as `false`. This is not an adapter for arbitrary Rego packages, remote policy servers, Cedar, custom builtins or real-world authorization context.

```bash
mcp-policy-mutation-suite --input examples/day3.json
mcp-policy-mutation-suite --input examples/day3-opa.json --opa-binary /absolute/path/to/opa
```

OPA 1.0.1 was exercised locally against the synthetic labels and mutation report. Linux CI downloads the official release executable and verifies SHA-256 `6d81be862e412af910eacfad489e3d77afbfcf4b958ea4e839b7f38c9eec4d87`. Do not treat a compatibility-test pin as a recommendation for a production deployment.

Primary references: [OPA 1.0.1 release](https://github.com/open-policy-agent/opa/releases/tag/v1.0.1), [OPA CLI](https://www.openpolicyagent.org/docs/cli). Only local fixed-query evaluation and its JSON result envelope are supported.

## Compatibility and evidence

Unversioned Day 1 and version-2 inputs retain their previous behavior. The new seam validates adapter output before mutation scoring. Baseline failures still suppress coverage scores; local proven-equivalent and invalid operators retain their exclusions. This does not prove equivalence of arbitrary external policy languages.

Expected reports are included for the local MCP and optional OPA examples. Tests cover actual stdio/OPA decisions, lifecycle and case identity, malformed frames, timeouts and cleanup, explicit executable selection, undefined decisions, and existing CLI/file-safety regressions. Days 4–5 corpus expansion and release acceptance remain separate planned milestones.
