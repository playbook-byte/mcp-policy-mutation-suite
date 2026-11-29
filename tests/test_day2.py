"""Mutation evidence checks independent of operator implementation details."""

import json
import unittest
from copy import deepcopy
from pathlib import Path

from mcp_policy_mutation.core import evaluate
from mcp_policy_mutation.operators import registry
from mcp_policy_mutation.policy import Policy, equivalent

ROOT = Path(__file__).resolve().parents[1]


class DayTwoTests(unittest.TestCase):
    def setUp(self):
        self.payload = json.loads((ROOT / "examples/day2.json").read_text())

    def test_thirty_distinct_reviewed_mutations(self):
        self.assertEqual(len(registry()), 30)
        self.assertEqual(len({(m.field, m.action, str(m.value)) for m in registry()}), 30)
        self.assertTrue(all(m.rationale for m in registry()))

    def test_all_eligible_mutants_killed(self):
        report = evaluate(self.payload)
        self.assertTrue(report["passed"])
        self.assertEqual(report["kill_rate"], 1.0)
        self.assertEqual(
            report["mutants_total"],
            report["eligible_mutants"] + report["equivalent_mutants"] + report["invalid_mutants"],
        )
        self.assertGreater(report["equivalent_mutants"], 0)
        self.assertEqual(report["invalid_mutants"], 1)

    def test_baseline_failure_skips_mutation_scoring(self):
        self.payload["cases"][0]["expected"] = not self.payload["cases"][0]["expected"]
        report = evaluate(self.payload)
        self.assertFalse(report["passed"])
        self.assertEqual(report["mutants"], [])
        self.assertIsNone(report["kill_rate"])

    def test_weak_suite_leaves_non_equivalent_mutants_alive(self):
        self.payload["cases"] = [self.payload["cases"][0]]
        report = evaluate(self.payload)
        self.assertGreater(report["surviving_mutants"], 0)
        self.assertFalse(report["passed"])

    def test_exact_denial_precedes_wildcard(self):
        self.payload["policy"]["allow_tools"] = ["*"]
        p = Policy.parse(self.payload["policy"])
        self.assertFalse(p.permits("delete", "analyst", "public", 1, True))

    def test_equivalence_detects_unobserved_named_resource(self):
        p = Policy.parse(self.payload["policy"])
        row = deepcopy(self.payload["policy"])
        row["resources"].append("unobserved")
        self.assertFalse(equivalent(p, Policy.parse(row)))

    def test_malformed_version_and_case_types(self):
        for key, value in [("schema_version", True), ("schema_version", 3)]:
            row = deepcopy(self.payload)
            row[key] = value
            with self.assertRaises(ValueError):
                evaluate(row)
        self.payload["cases"][0]["calls"] = True
        with self.assertRaises(ValueError):
            evaluate(self.payload)

    def test_duplicate_case_ids_rejected(self):
        self.payload["cases"][1]["id"] = self.payload["cases"][0]["id"]
        with self.assertRaises(ValueError):
            evaluate(self.payload)

    def test_no_payload_values_in_operator_metadata(self):
        report = evaluate(self.payload)
        self.assertTrue(all("value" not in m for m in report["mutants"]))
