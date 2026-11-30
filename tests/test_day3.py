"""Protocol and integration regressions with independent labelled outcomes."""

import json
import os
import unittest
from dataclasses import replace
from pathlib import Path
from unittest.mock import patch

from mcp_policy_mutation.adapters.mcp import LocalMCP, decide
from mcp_policy_mutation.adapters.mcp_server import PROTOCOL_VERSION, TestPolicyServer
from mcp_policy_mutation.adapters.opa import OPAAdapter, parse_decisions
from mcp_policy_mutation.core import evaluate
from mcp_policy_mutation.metrics import evaluate_scoped
from mcp_policy_mutation.policy import Policy, parse_cases

ROOT = Path(__file__).resolve().parents[1]


class DayThreeTests(unittest.TestCase):
    def setUp(self):
        self.payload = json.loads((ROOT / "examples/day2.json").read_text())
        self.policy = Policy.parse(self.payload["policy"])
        self.cases = parse_cases(self.payload["cases"])

    def test_actual_stdio_decisions_match_independent_labels(self):
        actual = decide(self.policy, self.cases)
        self.assertEqual(actual, {case.id: case.expected for case in self.cases})

    def test_mutation_changes_are_observed_through_stdio(self):
        widened = replace(self.policy, allow_tools=("*",))
        outcomes = decide(widened, self.cases)
        self.assertTrue(outcomes["case-013"])
        self.assertFalse(outcomes["case-015"])
        self.assertFalse(outcomes["case-023"])

    def test_full_mutation_report_preserves_case_ids(self):
        request = {**self.payload, "adapter_profile": "mcp-local-stdio-2025-06-18-v1"}
        report = evaluate(request)
        self.assertTrue(report["passed"])
        self.assertEqual(report["external_effects"], 0)
        self.assertTrue(
            all(set(m["killed_by"]) <= {c.id for c in self.cases} for m in report["mutants"])
        )
        self.assertEqual(report["mutants_total"], 30)

    def test_baseline_failure_remains_a_gate(self):
        self.payload["cases"][0]["expected"] = False
        report = evaluate({**self.payload, "adapter_profile": "mcp-local-stdio-2025-06-18-v1"})
        self.assertEqual(report["baseline_failures"], ["case-001"])
        self.assertEqual(report["mutants"], [])

    def test_adapter_missing_duplicate_or_nonboolean_decisions_rejected(self):
        for result in [
            {},
            {c.id: 1 for c in self.cases},
            {**{c.id: True for c in self.cases}, "extra": True},
        ]:
            with self.subTest(result_type=type(result).__name__), self.assertRaises(ValueError):
                evaluate_scoped(self.payload, decide=lambda _policy, _cases, r=result: r)

    def test_invalid_rpc_identity_is_not_reflected_as_an_object(self):
        server = TestPolicyServer(self.policy, ["read"])
        response = server.handle(
            {"jsonrpc": "invalid", "id": {"private": "value"}, "method": "ping"}
        )
        self.assertIsNone(response["id"])
        self.assertNotIn("private", json.dumps(response))

    def test_local_server_requires_initialization(self):
        server = TestPolicyServer(self.policy, ["read"])
        response = server.handle({"jsonrpc": "2.0", "id": "case-X", "method": "tools/list"})
        self.assertEqual(response["id"], "case-X")
        self.assertIn("error", response)

    def test_local_server_negotiates_exact_version_and_ready_notification(self):
        server = TestPolicyServer(self.policy, ["read"])
        params = {
            "protocolVersion": PROTOCOL_VERSION,
            "capabilities": {},
            "clientInfo": {"name": "test", "version": "1"},
        }
        bad = server.handle(
            {
                "jsonrpc": "2.0",
                "id": 1,
                "method": "initialize",
                "params": {**params, "protocolVersion": "other"},
            }
        )
        self.assertIn("error", bad)
        good = server.handle({"jsonrpc": "2.0", "id": 2, "method": "initialize", "params": params})
        self.assertEqual(good["result"]["protocolVersion"], PROTOCOL_VERSION)
        self.assertIsNone(server.handle({"jsonrpc": "2.0", "method": "notifications/initialized"}))
        self.assertEqual(
            len(
                server.handle({"jsonrpc": "2.0", "id": 3, "method": "tools/list"})["result"][
                    "tools"
                ]
            ),
            1,
        )

    def test_unknown_tool_and_ill_typed_arguments_fail_as_protocol_errors(self):
        with LocalMCP(self.policy, self.cases) as client:
            with self.assertRaises(ValueError):
                client.request(
                    "case-X", "tools/call", {"name": "read", "arguments": {"approved": "true"}}
                )

    def test_frame_case_and_time_budgets(self):
        with self.assertRaises(ValueError):
            LocalMCP(self.policy, self.cases, timeout=0)
        with self.assertRaises(ValueError):
            LocalMCP(self.policy, self.cases * 12)
        with LocalMCP(self.policy, self.cases) as client:
            with self.assertRaises(ValueError):
                client.send({"oversized": "x" * 70000})

    def test_timeout_cleans_up_process_and_private_suite(self):
        with LocalMCP(self.policy, self.cases) as client:
            temporary = client.temporary.name
            with (
                patch(
                    "mcp_policy_mutation.adapters.mcp.time.monotonic",
                    return_value=client.deadline + 1,
                ),
                self.assertRaises(ValueError),
            ):
                client.request("expired", "ping", {})
        self.assertIsNotNone(client.process.poll())
        self.assertFalse(Path(temporary).exists())

    def test_opa_requires_explicit_selected_binary(self):
        with self.assertRaises(ValueError):
            evaluate({**self.payload, "adapter_profile": "opa-cli-1.0.1-v1"})
        with self.assertRaises(ValueError):
            evaluate({**self.payload, "adapter_profile": "remote-arbitrary-server"})

    def test_opa_result_does_not_confuse_undefined_with_false(self):
        valid = {
            "result": [
                {"expressions": [{"value": {"case-a": False}, "text": "data.playbook.decisions"}]}
            ]
        }
        self.assertEqual(parse_decisions(valid, ["case-a"]), {"case-a": False})
        for bad in [
            {},
            {"result": []},
            {"result": [{"expressions": []}]},
            {
                "result": [
                    {
                        "expressions": [
                            {"value": {"case-a": "false"}, "text": "data.playbook.decisions"}
                        ]
                    }
                ]
            },
        ]:
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                parse_decisions(bad, ["case-a"])

    @unittest.skipUnless(
        os.environ.get("PLAYBOOK_OPA_BINARY"), "optional real OPA binary not selected"
    )
    def test_real_pinned_opa_matches_labels_and_mutation_report(self):
        binary = Path(os.environ["PLAYBOOK_OPA_BINARY"])
        adapter = OPAAdapter(binary)
        self.assertEqual(adapter(self.policy, self.cases), {c.id: c.expected for c in self.cases})
        request = {**self.payload, "adapter_profile": "opa-cli-1.0.1-v1"}
        report = evaluate(request, opa_binary=binary)
        self.assertTrue(report["passed"])
        self.assertEqual(report["mutants_total"], 30)
