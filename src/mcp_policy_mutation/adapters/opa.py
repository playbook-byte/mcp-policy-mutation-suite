"""Optional explicit OPA 1.0.1 CLI adapter for the bundled finite Rego policy.

No binary is downloaded, searched on PATH or selected by JSON. The caller must
supply its executable explicitly. Only the bundled Rego and fixed query run.
"""

import json
import os
import subprocess
from dataclasses import asdict
from pathlib import Path

from ..policy import Policy, Request

PROFILE = "opa-cli-1.0.1-v1"
OPA_VERSION = "1.0.1"


def parse_decisions(value: object, case_ids: list[str]) -> dict[str, bool]:
    """Reject undefined, partial, duplicate or nonboolean decision documents."""
    if not isinstance(value, dict) or set(value) - {"result", "metrics"}:
        raise ValueError("unsupported OPA result envelope")
    results = value.get("result")
    if not isinstance(results, list) or len(results) != 1 or set(results[0]) != {"expressions"}:
        raise ValueError("OPA query was undefined or ambiguous")
    expressions = results[0]["expressions"]
    if not isinstance(expressions, list) or len(expressions) != 1:
        raise ValueError("unsupported OPA expression results")
    expression = expressions[0]
    if not isinstance(expression, dict) or set(expression) - {"value", "text", "location"}:
        raise ValueError("unsupported OPA expression metadata")
    if expression.get("text") != "data.playbook.decisions":
        raise ValueError("unexpected OPA query identity")
    decisions = expression.get("value")
    if (
        not isinstance(decisions, dict)
        or set(decisions) != set(case_ids)
        or any(type(result) is not bool for result in decisions.values())
    ):
        raise ValueError("OPA lost case identity or boolean decisions")
    return decisions


class OPAAdapter:
    """Validate the selected version once, then evaluate fixed offline queries."""

    def __init__(self, binary: Path):
        self.binary = binary.expanduser().resolve(strict=True)
        if not self.binary.is_file():
            raise ValueError("OPA executable must be a file")
        self.environment = {k: v for k, v in os.environ.items() if not k.startswith("OPA_")}
        version = subprocess.run(
            [str(self.binary), "version"],
            capture_output=True,
            timeout=3,
            check=True,
            env=self.environment,
        )
        if len(version.stdout) > 4096 or f"Version: {OPA_VERSION}\n" not in version.stdout.decode():
            raise ValueError("unsupported OPA binary version")

    def __call__(self, policy: Policy, cases: list[Request]) -> dict[str, bool]:
        """Return one actual OPA decision per case; never execute supplied rules."""
        from ..cli import finite_float, reject_constant, unique_object

        if len(cases) > 256:
            raise ValueError("OPA case budget exceeded")
        data = json.dumps({"policy": asdict(policy), "cases": [asdict(c) for c in cases]}).encode()
        if len(data) > 2 * 1024 * 1024:
            raise ValueError("OPA input budget exceeded")
        result = subprocess.run(
            [
                str(self.binary),
                "eval",
                "--format=json",
                "--strict",
                "--timeout=2s",
                "--stdin-input",
                "--data",
                str(Path(__file__).with_name("allow.rego")),
                "data.playbook.decisions",
            ],
            input=data,
            capture_output=True,
            timeout=3,
            check=True,
            env=self.environment,
        )
        if len(result.stdout) > 2 * 1024 * 1024:
            raise ValueError("OPA output budget exceeded")
        value = json.loads(
            result.stdout,
            object_pairs_hook=unique_object,
            parse_constant=reject_constant,
            parse_float=finite_float,
        )
        return parse_decisions(value, [c.id for c in cases])
