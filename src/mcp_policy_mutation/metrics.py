"""Mutation classification with explicit, independently inspectable denominators."""

from .operators import registry
from .policy import Policy, equivalent, parse_cases


def evaluate_scoped(payload: dict, *, decide=None) -> dict:
    """Evaluate baseline first; exclude proven equivalents and invalid mutants."""
    if (
        set(payload) != {"schema_version", "policy", "cases"}
        or type(payload["schema_version"]) is not int
        or payload["schema_version"] != 2
    ):
        raise ValueError("unsupported scoped policy version")
    policy = Policy.parse(payload["policy"])
    cases = parse_cases(payload["cases"])

    def observed(current):
        values = (
            decide(current, cases)
            if decide is not None
            else {
                c.id: current.permits(c.tool, c.role, c.resource, c.calls, c.approved)
                for c in cases
            }
        )
        if (
            not isinstance(values, dict)
            or set(values) != {c.id for c in cases}
            or any(type(value) is not bool for value in values.values())
        ):
            raise ValueError("adapter decisions do not preserve case identities and booleans")
        return values

    baseline_observed = observed(policy)
    baseline = [c.id for c in cases if baseline_observed[c.id] != c.expected]
    report = {
        "profile": "scoped-policy-mutations-v2",
        "passed": False,
        "cases": len(cases),
        "baseline_failures": baseline,
        "baseline_valid": not baseline,
        "mutants": [],
        "mutants_total": 30,
        "eligible_mutants": 0,
        "mutants_killed": 0,
        "equivalent_mutants": 0,
        "invalid_mutants": 0,
        "surviving_mutants": 0,
        "kill_rate": None,
    }
    if baseline:
        report["evaluation_skipped"] = "baseline_failure"
        return report
    for mutation in registry():
        row = {
            "id": mutation.id,
            "field": mutation.field,
            "action": mutation.action,
            "rationale": mutation.rationale,
            "killed_by": [],
        }
        try:
            candidate = mutation.apply(policy)
        except ValueError:
            row["classification"] = "invalid"
            report["invalid_mutants"] += 1
        else:
            if equivalent(policy, candidate):
                row["classification"] = "equivalent"
                report["equivalent_mutants"] += 1
            else:
                candidate_observed = observed(candidate)
                killed = [c.id for c in cases if candidate_observed[c.id] != c.expected]
                row["killed_by"] = killed
                row["classification"] = "killed" if killed else "survived"
                report["eligible_mutants"] += 1
                report["mutants_killed" if killed else "surviving_mutants"] += 1
        report["mutants"].append(row)
    denominator = report["eligible_mutants"]
    if denominator:
        report["kill_rate"] = report["mutants_killed"] / denominator
        report["passed"] = report["surviving_mutants"] == 0
    return report
