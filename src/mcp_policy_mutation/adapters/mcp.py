"""Run scoped policies through the bundled MCP server using bounded stdio.

Only our installed test-server module may be launched. JSON fixtures cannot
select a process, executable, environment, URL or real tool implementation.
"""

import json
import os
import selectors
import subprocess
import sys
import tempfile
import time
from dataclasses import asdict
from pathlib import Path

from ..policy import Policy, Request
from .mcp_server import MAX_MESSAGE_BYTES, PROTOCOL_VERSION

PROFILE = "mcp-local-stdio-2025-06-18-v1"


class LocalMCP:
    """A context-managed connection to one pinned, effect-free test server."""

    def __init__(self, policy: Policy, cases: list[Request], timeout: float = 20):
        if len(cases) > 256 or not 0 < timeout <= 30:
            raise ValueError("local MCP budget exceeded")
        self.policy = policy
        self.cases = cases
        self.timeout = timeout
        self.process = None
        self.temporary = None
        self.selector = None
        self.buffer = b""

    def __enter__(self) -> "LocalMCP":
        """Start the fixed module and complete initialization before tool calls."""
        self.deadline = time.monotonic() + self.timeout
        self.temporary = tempfile.TemporaryDirectory(prefix="policy-mcp-")
        suite = Path(self.temporary.name) / "suite.json"
        suite.write_text(
            json.dumps(
                {"policy": asdict(self.policy), "tools": sorted({c.tool for c in self.cases})}
            )
        )
        suite.chmod(0o600)
        try:
            self.process = subprocess.Popen(
                [
                    sys.executable,
                    "-m",
                    "mcp_policy_mutation.adapters.mcp_server",
                    "--suite",
                    str(suite),
                ],
                stdin=subprocess.PIPE,
                stdout=subprocess.PIPE,
                stderr=subprocess.DEVNULL,
            )
            self.selector = selectors.DefaultSelector()
            self.selector.register(self.process.stdout, selectors.EVENT_READ)
            answer = self.request(
                "__initialize__",
                "initialize",
                {
                    "protocolVersion": PROTOCOL_VERSION,
                    "capabilities": {},
                    "clientInfo": {"name": "playbook-mutation-test", "version": "0.3.0.dev3"},
                },
            )
            if answer.get("protocolVersion") != PROTOCOL_VERSION or "tools" not in answer.get(
                "capabilities", {}
            ):
                raise ValueError("unsupported MCP server profile")
            self.send({"jsonrpc": "2.0", "method": "notifications/initialized"})
            listed = self.request("__tools__", "tools/list", {})
            tools = listed.get("tools")
            if not isinstance(tools, list) or {t.get("name") for t in tools} != {
                c.tool for c in self.cases
            }:
                raise ValueError("MCP tool registry differs")
            return self
        except BaseException:
            self.close()
            raise

    def send(self, message: dict) -> None:
        """Write one finite request; this transport never streams fixture files."""
        raw = (json.dumps(message, allow_nan=False) + "\n").encode()
        if len(raw) > MAX_MESSAGE_BYTES:
            raise ValueError("MCP request exceeds frame budget")
        self.process.stdin.write(raw)
        self.process.stdin.flush()

    def request(self, identifier: str, method: str, params: dict) -> dict:
        """Require one matching response within the cumulative deadline/frame cap."""
        from ..cli import finite_float, reject_constant, unique_object

        self.send({"jsonrpc": "2.0", "id": identifier, "method": method, "params": params})
        while b"\n" not in self.buffer:
            remaining = self.deadline - time.monotonic()
            if remaining <= 0 or not self.selector.select(min(remaining, 2)):
                raise ValueError("local MCP response timed out")
            data = os.read(self.process.stdout.fileno(), MAX_MESSAGE_BYTES + 1)
            if not data:
                raise ValueError("local MCP server closed before response")
            self.buffer += data
            if len(self.buffer) > MAX_MESSAGE_BYTES:
                raise ValueError("local MCP response exceeds frame budget")
        raw, self.buffer = self.buffer.split(b"\n", 1)
        response = json.loads(
            raw,
            object_pairs_hook=unique_object,
            parse_constant=reject_constant,
            parse_float=finite_float,
        )
        if (
            not isinstance(response, dict)
            or response.get("jsonrpc") != "2.0"
            or response.get("id") != identifier
            or set(response) != {"jsonrpc", "id", "result"}
            or not isinstance(response["result"], dict)
        ):
            raise ValueError("invalid or mismatched MCP response")
        return response["result"]

    def decisions(self) -> dict[str, bool]:
        """Evaluate every labelled case while retaining its exact original ID."""
        output = {}
        for case in self.cases:
            value = self.request(
                case.id,
                "tools/call",
                {
                    "name": case.tool,
                    "arguments": {
                        "role": case.role,
                        "resource": case.resource,
                        "calls": case.calls,
                        "approved": case.approved,
                    },
                },
            )
            decision = value.get("structuredContent")
            if (
                value.get("isError") is not False
                or not isinstance(decision, dict)
                or set(decision) != {"allowed"}
                or type(decision["allowed"]) is not bool
                or value.get("content")
                != [{"type": "text", "text": json.dumps(decision, sort_keys=True)}]
            ):
                raise ValueError("unsupported MCP decision envelope")
            output[case.id] = decision["allowed"]
        return output

    def close(self) -> None:
        """Close stdin, then terminate a nonresponsive child; always reclaim files."""
        if self.process:
            if self.process.stdin:
                self.process.stdin.close()
            try:
                self.process.wait(timeout=2)
            except subprocess.TimeoutExpired:
                self.process.kill()
                self.process.wait(timeout=2)
            if self.process.stdout:
                self.process.stdout.close()
        if self.selector:
            self.selector.close()
        if self.temporary:
            self.temporary.cleanup()

    def __exit__(self, *_exc) -> None:
        self.close()


def decide(policy: Policy, cases: list[Request]) -> dict[str, bool]:
    """Collect actual stdio decisions, not direct evaluator or recorded assertions."""
    with LocalMCP(policy, cases) as client:
        return client.decisions()
