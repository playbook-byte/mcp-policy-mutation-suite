"""Opt-in, value-free explanations of the local mutation baseline."""

from .metrics import evaluate_scoped
from .policy import Policy, parse_cases

PROFILE = "local-policy-explanations-v1"


def evaluate_explanations(payload: dict) -> dict:
    """Attach stable reason codes after validating the ordinary scoped request."""
    if payload.get("review_profile") != PROFILE:
        raise ValueError("unsupported explanation profile")
    request = {key: value for key, value in payload.items() if key != "review_profile"}
    report = evaluate_scoped(request)
    policy = Policy.parse(request["policy"])
    decisions = []
    for case in parse_cases(request["cases"]):
        reasons = policy.denial_reasons(
            case.tool, case.role, case.resource, case.calls, case.approved
        )
        decisions.append({"case_id": case.id, "allowed": not reasons, "reasons": list(reasons)})
    return {
        **report,
        "profile": PROFILE,
        "decision_source": "local-finite-policy",
        "baseline_decisions": decisions,
    }
