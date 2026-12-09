# Local decision explanations

Opt in with `review_profile: "local-policy-explanations-v1"` on a schema-2 local request. Run `python -m mcp_policy_mutation --input examples/day6.json`.

`baseline_decisions` preserves case IDs and contains an allowed boolean and every failed predicate in fixed order: explicit denial, missing tool allow, role, resource, budget, approval. No tool, role or resource value is copied into reasons. Case IDs remain caller supplied and should be synthetic. Reasons explain the baseline even if its oracle fails; mutation scores and denominators retain their original meaning.

This profile cannot be combined with MCP/OPA adapters or corpus requests. It explains this package’s finite local language, not a provider’s authorization internals. Existing profiles and expected outputs are unchanged. Tests cover all six predicates, wildcard precedence, baseline failure and compatibility.
