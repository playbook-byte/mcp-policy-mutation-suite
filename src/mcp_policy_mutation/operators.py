"""Reviewed, deterministic mutations for the scoped local policy language."""

from dataclasses import asdict, dataclass

from .policy import Policy


@dataclass(frozen=True)
class Mutation:
    """A stable operator ID, affected field, operation and review rationale."""

    id: str
    field: str
    action: str
    value: object
    rationale: str

    def apply(self, policy: Policy) -> Policy:
        """Mutate a copy and revalidate it; invalid candidates raise ValueError."""
        value = asdict(policy)
        for key in ("allow_tools", "deny_tools", "roles", "resources"):
            value[key] = list(value[key])
        if self.action == "replace":
            value[self.field] = self.value
        elif self.action == "add":
            value[self.field] = sorted(set(value[self.field]) | {self.value})
        elif self.action == "remove":
            value[self.field] = [x for x in value[self.field] if x != self.value]
        else:
            raise ValueError("unsupported mutation action")
        return Policy.parse(value)


def registry() -> tuple[Mutation, ...]:
    """Return thirty distinct mutations, including a deliberate invalid limit."""
    specs = [
        ("allow_tools", "replace", ["*"], "Widen all tool access"),
        ("allow_tools", "replace", [], "Remove all tool access"),
    ]
    specs += [
        ("allow_tools", "add", token, "Widen explicit tool scope")
        for token in ("write", "delete", "admin", "transfer", "export")
    ]
    specs += [
        ("allow_tools", "remove", token, "Remove a permitted tool")
        for token in ("read", "query", "list")
    ]
    specs += [
        ("deny_tools", "replace", [], "Disable explicit tool denials"),
        ("deny_tools", "replace", ["*"], "Deny all tool requests"),
    ]
    specs += [
        ("deny_tools", "remove", token, "Remove one explicit denial")
        for token in ("delete", "admin", "transfer")
    ]
    for field, added, removed in [
        ("roles", ("operator", "guest"), ("analyst", "auditor")),
        ("resources", ("private", "secrets"), ("public", "logs")),
    ]:
        specs += [
            (field, "replace", ["*"], "Widen boundary to all tokens"),
            (field, "replace", [], "Remove all boundary tokens"),
        ]
        specs += [(field, "add", token, "Widen a named boundary") for token in added]
        specs += [(field, "remove", token, "Remove a named boundary") for token in removed]
    specs += [
        ("require_approval", "replace", False, "Bypass approval"),
        ("max_calls", "replace", 0, "Probe invalid limit handling"),
        ("max_calls", "replace", 6, "Widen the call budget"),
    ]
    return tuple(Mutation(f"M{n:02d}", *spec) for n, spec in enumerate(specs, 1))
