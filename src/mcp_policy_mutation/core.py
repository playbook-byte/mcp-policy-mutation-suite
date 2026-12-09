"""A local allow-list mutation example with an independent case oracle."""

from copy import deepcopy
from pathlib import Path


def evaluate_legacy(payload):
    """Preserve the original allow-list fixture contract."""
    policy = payload.get("policy")
    cases = payload.get("cases")
    if not isinstance(policy, dict) or not isinstance(cases, list) or not cases:
        raise ValueError("policy and nonempty cases are required")
    allowed = policy.get("allow_tools")
    if not isinstance(allowed, list) or not all(isinstance(x, str) for x in allowed):
        raise ValueError("allow_tools must be a list of tool names")
    for case in cases:
        if not isinstance(case, dict) or not isinstance(case.get("tool"), str):
            raise ValueError("each case requires a tool name")
        if type(case.get("expected")) is not bool:
            raise ValueError("expected must be a JSON boolean")

    def permits(current, tool):
        return tool in current["allow_tools"] or "*" in current["allow_tools"]

    baseline_failures = [
        i for i, case in enumerate(cases) if permits(policy, case["tool"]) != case["expected"]
    ]
    mutant = deepcopy(policy)
    mutant["allow_tools"] = ["*"]
    killed_by = [
        i for i, case in enumerate(cases) if permits(mutant, case["tool"]) != case["expected"]
    ]
    return {
        "profile": "local-allow-list-v1",
        "passed": not baseline_failures and bool(killed_by),
        "baseline_failures": baseline_failures,
        "mutants": [{"operator": "replace_allow_list_with_wildcard", "killed_by": killed_by}],
        "cases": len(cases),
        "mutants_killed": int(bool(killed_by)),
        "mutants_total": 1,
    }


def evaluate(payload: dict, *, opa_binary: Path | None = None) -> dict:
    """Dispatch explicit v2 requests while preserving unversioned Day 1 inputs."""
    if "review_profile" in payload:
        if opa_binary is not None or "adapter_profile" in payload or "corpus_profile" in payload:
            raise ValueError("local explanations cannot describe external adapter decisions")
        from .explanations import evaluate_explanations

        return evaluate_explanations(payload)
    if "corpus_profile" in payload:
        from .corpus import evaluate_corpus

        return evaluate_corpus(payload, lambda value: evaluate(value))
    if "adapter_profile" in payload:
        from .adapters.mcp import PROFILE, decide
        from .adapters.opa import PROFILE as OPA_PROFILE
        from .adapters.opa import OPAAdapter
        from .metrics import evaluate_scoped

        if payload["adapter_profile"] not in {PROFILE, OPA_PROFILE}:
            raise ValueError("unsupported mutation adapter")
        if payload["adapter_profile"] == OPA_PROFILE:
            if opa_binary is None:
                raise ValueError("OPA profile requires an explicit selected binary")
            evaluator = OPAAdapter(opa_binary)
        else:
            if opa_binary is not None:
                raise ValueError("OPA binary only applies to the OPA profile")
            evaluator = decide
        request = {k: v for k, v in payload.items() if k != "adapter_profile"}
        report = evaluate_scoped(request, decide=evaluator)
        report.update(
            profile="adapter-policy-mutations-v3",
            adapter_profile=payload["adapter_profile"],
            integration="actual-local-process",
            external_effects=0,
        )
        return report
    if opa_binary is not None:
        raise ValueError("OPA binary requires an explicit OPA adapter profile")
    if "schema_version" in payload:
        from .metrics import evaluate_scoped

        return evaluate_scoped(payload)
    return evaluate_legacy(payload)
