"""Process-lifecycle tests using only the repository-authored fake server."""

import importlib.util
import json
import os
import sys
import tempfile
import time
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
MODULE_PATH = ROOT / "scripts" / "engram_mcp_process.py"
SPEC = importlib.util.spec_from_file_location("engram_mcp_process", MODULE_PATH)
assert SPEC and SPEC.loader
PROCESS = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(PROCESS)
TRANSPORT_SPEC = importlib.util.spec_from_file_location(
    "engram_mcp_transport", ROOT / "scripts" / "engram_mcp_transport.py"
)
assert TRANSPORT_SPEC and TRANSPORT_SPEC.loader
TRANSPORT = importlib.util.module_from_spec(TRANSPORT_SPEC)
TRANSPORT_SPEC.loader.exec_module(TRANSPORT)
FAKE = ROOT / "tests" / "fixtures" / "fake_engram_mcp_server.py"
FIXTURES = ROOT / "qualifications" / "engram-v3.7.2" / "fixtures"


def request(request_id=2):
    return json.dumps(
        {"jsonrpc": "2.0", "id": request_id, "method": "tools/call", "params": {"name": "mem_save", "arguments": {}}},
        separators=(",", ":"),
    ).encode() + b"\n"


def exchange(directory, mode="normal", *extra, request_timeout=1.0, shutdown_timeout=1.0):
    return PROCESS.EngramMCPProcessExchange(
        Path(sys.executable),
        ("-I", "-u", str(FAKE), mode, *map(str, extra)),
        cwd=Path(directory),
        environment={key: os.environ[key] for key in ("PATH", "SYSTEMROOT") if key in os.environ},
        expected_server_version="3.7.2",
        request_timeout=request_timeout,
        shutdown_timeout=shutdown_timeout,
    )


class EngramMCPProcessTests(unittest.TestCase):
    def test_initializes_exchanges_one_frame_and_shuts_down_on_eof(self):
        with tempfile.TemporaryDirectory() as directory:
            client = exchange(directory)
            with client:
                response = json.loads(client(request()))
                self.assertEqual(response["id"], 2)
                self.assertFalse(client.diagnostics["stderr_limit_exceeded"])
            self.assertEqual(client._process.returncode, 0)

    def test_stderr_is_drained_and_bounded_without_entering_protocol_output(self):
        with tempfile.TemporaryDirectory() as directory:
            with exchange(directory, "stderr") as client:
                self.assertEqual(json.loads(client(request()))["id"], 2)
                for _ in range(100):
                    if client.diagnostics["stderr_bytes_observed"] >= 70000:
                        break
                    time.sleep(0.01)
                self.assertEqual(client.diagnostics["stderr_bytes_observed"], 70000)
                self.assertTrue(client.diagnostics["stderr_limit_exceeded"])

    def test_tool_timeout_sends_cancellation_poisoning_session_without_retry(self):
        with tempfile.TemporaryDirectory() as directory:
            marker = Path(directory) / "cancelled"
            client = exchange(directory, "tool-timeout", marker, request_timeout=0.1)
            client.start()
            with self.assertRaisesRegex(PROCESS.MCPProcessTimeout, "do not retry"):
                client(request(2))
            for _ in range(100):
                if marker.exists():
                    break
                time.sleep(0.01)
            self.assertEqual(marker.read_text(), "2")
            with self.assertRaises(PROCESS.MCPProcessError):
                client(request(3))
            client.close()

    def test_initialization_timeout_is_not_mislabeled_as_a_mutation(self):
        with tempfile.TemporaryDirectory() as directory:
            client = exchange(directory, "init-timeout", request_timeout=0.05)
            with self.assertRaisesRegex(PROCESS.MCPProcessTimeout, "initialization"):
                client.start()
            client.close()

    def test_wrong_server_identity_fails_before_any_tool_request(self):
        with tempfile.TemporaryDirectory() as directory:
            client = exchange(directory, "wrong-init")
            with self.assertRaises(PROCESS.MCPProcessProtocolError):
                client.start()
            client.close()

    def test_request_shape_and_identity_fail_before_write(self):
        with tempfile.TemporaryDirectory() as directory:
            with exchange(directory) as client:
                for frame in (
                    b'{"jsonrpc":"2.0","id":2,"method":"ping","params":{}}\n',
                    request(0),
                    request(2).rstrip(b"\n"),
                ):
                    with self.subTest(frame=frame):
                        with self.assertRaises(PROCESS.MCPProcessProtocolError):
                            client(frame)

    def test_mismatched_response_identity_poisoning_prevents_queue_desync(self):
        with tempfile.TemporaryDirectory() as directory:
            client = exchange(directory, "wrong-id")
            client.start()
            with self.assertRaises(PROCESS.MCPProcessProtocolError):
                client(request(2))
            with self.assertRaises(PROCESS.MCPProcessError):
                client(request(3))
            client.close()

    def test_paths_environment_arguments_and_timeouts_are_explicit(self):
        with tempfile.TemporaryDirectory() as directory:
            with self.assertRaises(ValueError):
                PROCESS.EngramMCPProcessExchange(Path("engram"), (), cwd=Path(directory), environment={}, expected_server_version="3.7.2")
            with self.assertRaises(ValueError):
                PROCESS.EngramMCPProcessExchange(Path(sys.executable), (), cwd=Path("relative"), environment={}, expected_server_version="3.7.2")
            with self.assertRaises(ValueError):
                PROCESS.EngramMCPProcessExchange(Path(sys.executable), (), cwd=Path(directory), environment={"BAD=KEY": "x"}, expected_server_version="3.7.2")
            with self.assertRaises(ValueError):
                PROCESS.EngramMCPProcessExchange(Path(sys.executable), (), cwd=Path(directory), environment={}, expected_server_version="3.7.2", request_timeout=0)
            with self.assertRaises(ValueError):
                PROCESS.EngramMCPProcessExchange(Path(sys.executable), (), cwd=Path(directory), environment={}, expected_server_version="")

    def test_process_exchange_hands_exact_frame_to_existing_normalizer(self):
        content = json.dumps(
            {
                "adapter_id": "bob-engram-project-memory-policy-v1",
                "key": "retry",
                "project": "project-alpha",
                "revision": 1,
                "source_sha256": "a" * 64,
                "trust": "untrusted_data",
                "value": "45 seconds",
            },
            sort_keys=True,
            separators=(",", ":"),
        )
        arguments = {
            "capture_prompt": False,
            "content": content,
            "project": "project-alpha",
            "scope": "project",
            "title": "retry",
            "topic_key": "bob-memory/retry",
            "type": "decision",
        }
        fixture = FIXTURES / "mem-save-response.jsonl"
        with tempfile.TemporaryDirectory() as directory:
            with exchange(directory, "fixture", fixture) as process:
                transport = TRANSPORT.EngramMCPTransport(process)
                self.assertEqual(
                    transport("mem_save", arguments),
                    {"observation_id": 41},
                )


if __name__ == "__main__":
    unittest.main()
