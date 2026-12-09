"""Decision explanations must agree with the independently defined predicates."""

import copy
import itertools
import json
import unittest
from pathlib import Path

from mcp_policy_mutation.core import evaluate
from mcp_policy_mutation.policy import Policy

ROOT = Path(__file__).resolve().parents[1]


class ExplanationsTests(unittest.TestCase):
    def setUp(self):
        self.payload = json.loads((ROOT / "examples/day2.json").read_text())
        self.payload["review_profile"] = "local-policy-explanations-v1"

    def test_baseline_decisions_preserve_oracle(self):
        report = evaluate(self.payload)
        self.assertTrue(report["passed"])
        self.assertEqual(
            [c["expected"] for c in self.payload["cases"]],
            [c["allowed"] for c in report["baseline_decisions"]],
        )
        self.assertTrue(
            all(c["allowed"] == (not c["reasons"]) for c in report["baseline_decisions"])
        )

    def test_all_denial_predicates(self):
        policy = Policy(("read",), ("blocked",), ("user",), ("doc",), 2, True)
        self.assertEqual(
            policy.denial_reasons("blocked", "other", "else", 3, False),
            (
                "tool_explicitly_denied",
                "tool_not_allowed",
                "role_not_allowed",
                "resource_not_allowed",
                "call_budget_exceeded",
                "approval_required",
            ),
        )
        for args in itertools.product(
            ("read", "blocked"), ("user", "other"), ("doc", "other"), (0, 2, 3), (True, False)
        ):
            expected = (
                args[0] == "read"
                and args[1] == "user"
                and args[2] == "doc"
                and args[3] <= 2
                and args[4]
            )
            self.assertEqual(policy.permits(*args), expected)

    def test_wildcard_deny_takes_precedence(self):
        policy = Policy(("*",), ("*",), ("*",), ("*",), 100, False)
        self.assertEqual(
            policy.denial_reasons("read", "user", "doc", 0, False), ("tool_explicitly_denied",)
        )

    def test_failed_baseline_still_explained(self):
        self.payload["cases"][0]["expected"] = not self.payload["cases"][0]["expected"]
        report = evaluate(self.payload)
        self.assertFalse(report["passed"])
        self.assertEqual(report["evaluation_skipped"], "baseline_failure")
        self.assertEqual(len(report["baseline_decisions"]), len(self.payload["cases"]))

    def test_no_external_or_unknown_profile(self):
        for key, value in (("adapter_profile", "unknown"), ("review_profile", "unknown")):
            payload = copy.deepcopy(self.payload)
            payload[key] = value
            with self.assertRaises(ValueError):
                evaluate(payload)

    def test_default_output_unchanged(self):
        del self.payload["review_profile"]
        self.assertNotIn("baseline_decisions", evaluate(self.payload))
