"""Typed, finite allow-list policy used by the offline mutation profile.

Wildcard matching is deliberately limited to the literal ``*`` token. This is
not an MCP authorization specification or an OPA/Cedar interpreter.
"""

from dataclasses import dataclass
from itertools import product


@dataclass(frozen=True)
class Request:
    """A labelled authorization request; ``expected`` is an independent oracle."""

    id: str
    tool: str
    role: str
    resource: str
    calls: int
    approved: bool
    expected: bool


@dataclass(frozen=True)
class Policy:
    """Immutable policy whose deny list takes precedence over allow entries."""

    allow_tools: tuple[str, ...]
    deny_tools: tuple[str, ...]
    roles: tuple[str, ...]
    resources: tuple[str, ...]
    max_calls: int
    require_approval: bool

    @classmethod
    def parse(cls, value: object) -> "Policy":
        """Reject incomplete, unknown or mistyped policy fields."""
        fields = {
            "allow_tools",
            "deny_tools",
            "roles",
            "resources",
            "max_calls",
            "require_approval",
        }
        if not isinstance(value, dict) or set(value) != fields:
            raise ValueError("unsupported policy fields")
        lists = {}
        for key in ("allow_tools", "deny_tools", "roles", "resources"):
            items = value[key]
            if not isinstance(items, list) or len(items) > 32:
                raise ValueError("invalid token list")
            if any(not isinstance(x, str) or not x or len(x) > 64 for x in items):
                raise ValueError("invalid token")
            if len(set(items)) != len(items):
                raise ValueError("duplicate token")
            lists[key] = tuple(items)
        if type(value["max_calls"]) is not int or not 1 <= value["max_calls"] <= 100:
            raise ValueError("invalid call limit")
        if type(value["require_approval"]) is not bool:
            raise ValueError("invalid approval flag")
        return cls(
            **lists, max_calls=value["max_calls"], require_approval=value["require_approval"]
        )

    def permits(self, tool: str, role: str, resource: str, calls: int, approved: bool) -> bool:
        """Evaluate exactly one request; explicit denials win over wildcards."""
        return not self.denial_reasons(tool, role, resource, calls, approved)

    def denial_reasons(
        self, tool: str, role: str, resource: str, calls: int, approved: bool
    ) -> tuple[str, ...]:
        """Return every failed local predicate in stable order, without request values.

        These reasons describe this finite local language only. They are not
        explanations of an external authorization engine's internal decisions.
        """
        predicates = (
            (tool in self.deny_tools or "*" in self.deny_tools, "tool_explicitly_denied"),
            (tool not in self.allow_tools and "*" not in self.allow_tools, "tool_not_allowed"),
            (role not in self.roles and "*" not in self.roles, "role_not_allowed"),
            (resource not in self.resources and "*" not in self.resources, "resource_not_allowed"),
            (not 0 <= calls <= self.max_calls, "call_budget_exceeded"),
            (self.require_approval and not approved, "approval_required"),
        )
        return tuple(reason for failed, reason in predicates if failed)


def parse_cases(value: object) -> list[Request]:
    """Validate bounded unique case IDs and strictly typed request labels."""
    if not isinstance(value, list) or not 1 <= len(value) <= 10000:
        raise ValueError("nonempty bounded cases required")
    cases = []
    seen = set()
    fields = {"id", "tool", "role", "resource", "calls", "approved", "expected"}
    for row in value:
        if not isinstance(row, dict) or set(row) != fields:
            raise ValueError("invalid case fields")
        for key in ("id", "tool", "role", "resource"):
            if not isinstance(row[key], str) or not row[key] or len(row[key]) > 64:
                raise ValueError("invalid case token")
        if row["id"] in seen or row["tool"] == "*" or row["role"] == "*" or row["resource"] == "*":
            raise ValueError("case IDs must be unique and requests concrete")
        if type(row["calls"]) is not int or not 0 <= row["calls"] <= 200:
            raise ValueError("invalid case count")
        if type(row["expected"]) is not bool or type(row["approved"]) is not bool:
            raise ValueError("case flags must be booleans")
        seen.add(row["id"])
        cases.append(Request(**row))
    return cases


def equivalent(left: Policy, right: Policy) -> bool:
    """Prove equivalence by exhaustive partitions of this finite predicate.

    Exact-token lists distinguish named tokens and one fresh other token. The
    numeric predicate changes only at the two call limits. These partitions are
    complete for this local language, not for external policy languages.
    """
    dimensions = []
    for fields in (("allow_tools", "deny_tools"), ("roles",), ("resources",)):
        tokens = set()
        for policy in (left, right):
            for field in fields:
                tokens.update(getattr(policy, field))
        tokens.discard("*")
        sentinel = "__other__"
        while sentinel in tokens:
            sentinel += "_"
        dimensions.append(sorted(tokens | {sentinel}))
    limits = sorted({0, left.max_calls, right.max_calls, left.max_calls + 1, right.max_calls + 1})
    for args in product(*dimensions, limits, (False, True)):
        if left.permits(*args) != right.permits(*args):
            return False
    return True
