"""Mutation corpus labels, provenance, baseline gates and runner regressions."""

import json
import unittest
from copy import deepcopy
from pathlib import Path

from mcp_policy_mutation.core import evaluate

ROOT = Path(__file__).resolve().parents[1]


class DayFourTests(unittest.TestCase):
    def setUp(self):
        self.p = json.loads((ROOT / "examples/day4.json").read_text())

    def test_hundred_distinct_request_tuples_and_declared_partition(self):
        rows = self.p["cases"][0]["input"]["cases"]
        self.assertEqual(len(rows), 100)
        self.assertEqual(
            len(
                {
                    tuple(r[k] for k in ("tool", "role", "resource", "calls", "approved"))
                    for r in rows
                }
            ),
            100,
        )
        self.assertEqual(sum(r["expected"] for r in rows), 36)

    def test_corpus_outcomes_and_denominators(self):
        r = evaluate(self.p)
        self.assertTrue(r["passed"])
        m = r["mutation_coverage"]
        self.assertEqual(
            m["mutants_total"],
            m["eligible_mutants"] + m["equivalent_mutants"] + m["invalid_mutants"],
        )
        self.assertEqual(m["kill_rate"], m["mutants_killed"] / m["eligible_mutants"])
        self.assertEqual(len(r["mutation_provenance"]), 30)
        self.assertLess(r["allow_only_baseline"]["accuracy"], 1)

    def test_mislabelling_is_visible(self):
        self.p["cases"][0]["expected_status"] = "fail"
        self.assertFalse(evaluate(self.p)["passed"])

    def test_wrong_report_check_does_not_pass(self):
        self.p["cases"][0]["checks"]["/cases"] = 99
        self.assertFalse(evaluate(self.p)["passed"])

    def test_duplicate_nested_and_bad_version_rejected(self):
        for key, value in [("schema_version", True), ("cases", [])]:
            p = deepcopy(self.p)
            p[key] = value
            with self.assertRaises(ValueError):
                evaluate(p)
        self.p["cases"][1]["id"] = self.p["cases"][0]["id"]
        with self.assertRaises(ValueError):
            evaluate(self.p)

    def test_source_input_not_mutated_and_deterministic(self):
        before = deepcopy(self.p)
        r = evaluate(self.p)
        self.assertEqual(before, self.p)
        self.assertEqual(r, evaluate(self.p))

    def test_unsafe_check_expressions_rejected(self):
        self.p["cases"][0]["checks"] = {"not-a-pointer": True}
        with self.assertRaises(ValueError):
            evaluate(self.p)

    def test_unexpected_evaluator_bug_is_not_scored_as_invalid(self):
        from mcp_policy_mutation.corpus import evaluate_corpus

        def broken(_):
            raise AssertionError("bug")

        with self.assertRaises(AssertionError):
            evaluate_corpus(self.p, broken)
