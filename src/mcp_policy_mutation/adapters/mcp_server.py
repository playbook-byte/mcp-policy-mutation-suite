"""Bundled effect-free MCP stdio test server pinned to 2025-06-18.

Request role/resource/approval fields are synthetic test inputs, not a production
identity or authorization mechanism. This server never reads user resources or
executes named tools; it returns the local policy's decision only.
"""

import argparse
import json
import sys
from pathlib import Path

from ..policy import Policy

PROTOCOL_VERSION = "2025-06-18"
SERVER_VERSION = "0.3.0.dev3"
MAX_MESSAGE_BYTES = 65536


class TestPolicyServer:
    """Enforce initialization and expose a finite decision-only tools surface."""

    def __init__(self, policy: Policy, tools: list[str]):
        self.policy = policy
        self.tools = tuple(sorted(set(tools)))
        self.initialized = False
        self.ready = False

    def handle(self, message: dict) -> dict | None:
        """Return JSON-RPC results/errors with the exact original request ID."""
        if not isinstance(message, dict):
            return self.error(None, -32600)
        identifier = message.get("id")
        if type(identifier) not in (str, int):
            identifier = None
        if (
            message.get("jsonrpc") != "2.0"
            or set(message) - {"jsonrpc", "id", "method", "params"}
            or not isinstance(message.get("method"), str)
        ):
            return self.error(identifier, -32600)
        method = message["method"]
        if method == "notifications/initialized" and "id" not in message:
            if self.initialized:
                self.ready = True
            return None
        if type(identifier) not in (str, int):
            return self.error(None, -32600)
        params = message.get("params", {})
        if not isinstance(params, dict):
            return self.error(identifier, -32602)
        if method == "initialize":
            if (
                self.initialized
                or params.get("protocolVersion") != PROTOCOL_VERSION
                or not isinstance(params.get("capabilities"), dict)
                or not isinstance(params.get("clientInfo"), dict)
            ):
                return self.error(identifier, -32602)
            self.initialized = True
            return self.result(
                identifier,
                {
                    "protocolVersion": PROTOCOL_VERSION,
                    "capabilities": {"tools": {"listChanged": False}},
                    "serverInfo": {"name": "playbook-policy-test", "version": SERVER_VERSION},
                },
            )
        if not self.ready:
            return self.error(identifier, -32000)
        if method == "ping":
            return self.result(identifier, {})
        if method == "tools/list":
            if params:
                return self.error(identifier, -32602)
            return self.result(
                identifier,
                {
                    "tools": [
                        {
                            "name": name,
                            "description": "Synthetic policy decision only; no resource access.",
                            "inputSchema": {
                                "type": "object",
                                "required": ["role", "resource", "calls", "approved"],
                                "properties": {
                                    "role": {"type": "string"},
                                    "resource": {"type": "string"},
                                    "calls": {"type": "integer", "minimum": 0, "maximum": 200},
                                    "approved": {"type": "boolean"},
                                },
                                "additionalProperties": False,
                            },
                        }
                        for name in self.tools
                    ]
                },
            )
        if method == "tools/call":
            if set(params) != {"name", "arguments"} or params["name"] not in self.tools:
                return self.error(identifier, -32602)
            arguments = params["arguments"]
            if (
                not isinstance(arguments, dict)
                or set(arguments) != {"role", "resource", "calls", "approved"}
                or any(
                    not isinstance(arguments.get(key), str) or not 1 <= len(arguments[key]) <= 64
                    for key in ("role", "resource")
                )
                or type(arguments.get("calls")) is not int
                or not 0 <= arguments["calls"] <= 200
                or type(arguments.get("approved")) is not bool
            ):
                return self.error(identifier, -32602)
            allowed = self.policy.permits(params["name"], **arguments)
            structured = {"allowed": allowed}
            return self.result(
                identifier,
                {
                    "content": [{"type": "text", "text": json.dumps(structured, sort_keys=True)}],
                    "structuredContent": structured,
                    "isError": False,
                },
            )
        return self.error(identifier, -32601)

    @staticmethod
    def error(identifier: str | int | None, code: int) -> dict:
        """Avoid reflecting policy or untrusted request values in diagnostics."""
        return {
            "jsonrpc": "2.0",
            "id": identifier,
            "error": {"code": code, "message": "Unsupported local test request"},
        }

    @staticmethod
    def result(identifier: str | int, value: dict) -> dict:
        """Wrap a protocol result without altering case identity."""
        return {"jsonrpc": "2.0", "id": identifier, "result": value}


def main() -> int:
    """Serve bounded JSON lines until EOF; stdout contains protocol frames only."""
    from ..cli import finite_float, reject_constant, unique_object

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--suite", type=Path, required=True)
    args = parser.parse_args()
    try:
        raw = args.suite.read_bytes()
        if len(raw) > 2 * 1024 * 1024:
            raise ValueError("oversize suite")
        config = json.loads(raw, object_pairs_hook=unique_object)
        tools = config["tools"]
        if (
            not isinstance(tools, list)
            or not 1 <= len(tools) <= 256
            or any(not isinstance(t, str) or not 1 <= len(t) <= 64 for t in tools)
        ):
            raise ValueError("invalid tools")
        server = TestPolicyServer(Policy.parse(config["policy"]), tools)
        while True:
            line = sys.stdin.buffer.readline(MAX_MESSAGE_BYTES + 1)
            if not line:
                return 0
            if len(line) > MAX_MESSAGE_BYTES or not line.endswith(b"\n"):
                return 2
            try:
                message = json.loads(
                    line,
                    object_pairs_hook=unique_object,
                    parse_constant=reject_constant,
                    parse_float=finite_float,
                )
                response = server.handle(message)
            except (ValueError, TypeError, KeyError, RecursionError):
                response = server.error(None, -32700)
            if response is not None:
                sys.stdout.write(json.dumps(response, sort_keys=True, allow_nan=False) + "\n")
                sys.stdout.flush()
    except (ValueError, OSError, TypeError, KeyError):
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
