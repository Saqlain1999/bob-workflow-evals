"""Offline source-derived framing tests for the Engram v3.7.2 normalizer."""

import importlib.util
import json
import tempfile
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
MODULE_PATH = ROOT / "scripts" / "engram_mcp_transport.py"
SPEC = importlib.util.spec_from_file_location("engram_mcp_transport", MODULE_PATH)
assert SPEC and SPEC.loader
TRANSPORT = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(TRANSPORT)
POLICY_SPEC = importlib.util.spec_from_file_location(
    "engram_adapter_policy", ROOT / "scripts" / "engram_adapter_policy.py"
)
assert POLICY_SPEC and POLICY_SPEC.loader
POLICY = importlib.util.module_from_spec(POLICY_SPEC)
POLICY_SPEC.loader.exec_module(POLICY)
FIXTURES = ROOT / "qualifications" / "engram-v3.7.2" / "fixtures"
SOURCE = "a" * 64
CONTENT = json.dumps(
    {
        "adapter_id": "bob-engram-project-memory-policy-v1",
        "key": "retry",
        "project": "project-alpha",
        "revision": 1,
        "source_sha256": SOURCE,
        "trust": "untrusted_data",
        "value": "45 seconds",
    },
    sort_keys=True,
    separators=(",", ":"),
)


def fixture(name):
    return (FIXTURES / name).read_bytes()


def arguments(tool):
    if tool == "mem_save":
        return {
            "capture_prompt": False,
            "content": CONTENT,
            "project": "project-alpha",
            "scope": "project",
            "title": "retry",
            "topic_key": "bob-memory/retry",
            "type": "decision",
        }
    if tool == "mem_update":
        return {
            "content": CONTENT,
            "expected_project": "project-alpha",
            "id": 41,
            "scope": "project",
            "title": "retry",
            "topic_key": "bob-memory/retry",
            "type": "decision",
        }
    return {"id": 41}


class EngramMCPTransportTests(unittest.TestCase):
    def test_request_frame_is_one_exact_newline_delimited_tools_call(self):
        frame = TRANSPORT.build_call_frame("mem_get_observation", {"id": 41}, 7)
        self.assertEqual(
            frame,
            b'{"jsonrpc":"2.0","id":7,"method":"tools/call",'
            b'"params":{"name":"mem_get_observation","arguments":{"id":41}}}\n',
        )
        self.assertEqual(frame.count(b"\n"), 1)

    def test_source_derived_fixtures_normalize_to_policy_contract(self):
        cases = (
            ("mem_save", 1, "mem-save-response.jsonl", {"observation_id": 41}),
            ("mem_update", 2, "mem-update-response.jsonl", {"observation_id": 41}),
            ("mem_get_observation", 3, "mem-get-observation-response.jsonl", {"content": CONTENT}),
        )
        for tool, request_id, name, expected in cases:
            with self.subTest(tool=tool):
                self.assertEqual(
                    TRANSPORT.normalize_call_response(
                        tool, arguments(tool), request_id, fixture(name)
                    ),
                    expected,
                )

    def test_transport_serializes_request_ids_and_uses_injected_exchange(self):
        responses = [fixture("mem-save-response.jsonl"), fixture("mem-update-response.jsonl")]
        requests = []

        def exchange(frame):
            requests.append(frame)
            return responses.pop(0)

        transport = TRANSPORT.EngramMCPTransport(exchange)
        self.assertEqual(transport("mem_save", arguments("mem_save")), {"observation_id": 41})
        self.assertEqual(transport("mem_update", arguments("mem_update")), {"observation_id": 41})
        self.assertEqual([json.loads(frame)["id"] for frame in requests], [1, 2])

    def test_duplicate_unknown_or_multiple_frames_fail_closed(self):
        valid = fixture("mem-save-response.jsonl")
        mutations = (
            valid.replace(b'{"jsonrpc":"2.0",', b'{"jsonrpc":"2.0","jsonrpc":"2.0",', 1),
            valid.replace(b'{"content":', b'{"unknown":true,"content":', 1),
            valid + valid,
        )
        for frame in mutations:
            with self.subTest(frame=frame[:80]):
                with self.assertRaises(TRANSPORT.MCPProtocolError):
                    TRANSPORT.normalize_call_response("mem_save", arguments("mem_save"), 1, frame)

    def test_missing_terminator_invalid_utf8_and_oversize_fail_closed(self):
        for frame in (
            fixture("mem-save-response.jsonl").rstrip(b"\n"),
            b"\xff\n",
            b" " * TRANSPORT.MAX_FRAME_BYTES + b"\n",
        ):
            with self.subTest(length=len(frame)):
                with self.assertRaises(TRANSPORT.MCPProtocolError):
                    TRANSPORT.normalize_call_response("mem_save", arguments("mem_save"), 1, frame)

    def test_response_and_observation_identity_must_match(self):
        mismatched_response = fixture("mem-save-response.jsonl").replace(b'"id":1', b'"id":9', 1)
        mismatched_observation = fixture("mem-update-response.jsonl").replace(b"#41", b"#99", 1)
        with self.assertRaises(TRANSPORT.MCPProtocolError):
            TRANSPORT.normalize_call_response("mem_save", arguments("mem_save"), 1, mismatched_response)
        with self.assertRaises(TRANSPORT.MCPProtocolError):
            TRANSPORT.normalize_call_response("mem_update", arguments("mem_update"), 2, mismatched_observation)

    def test_json_rpc_and_tool_errors_never_become_success(self):
        rpc_error = b'{"jsonrpc":"2.0","id":1,"error":{"code":-32603,"message":"failed"}}\n'
        tool_error = b'{"jsonrpc":"2.0","id":1,"result":{"content":[{"type":"text","text":"failed"}],"isError":true}}\n'
        with self.assertRaises(TRANSPORT.MCPToolError):
            TRANSPORT.normalize_call_response("mem_save", arguments("mem_save"), 1, rpc_error)
        with self.assertRaises(TRANSPORT.MCPToolError):
            TRANSPORT.normalize_call_response("mem_save", arguments("mem_save"), 1, tool_error)

    def test_bool_identity_unknown_detection_and_malformed_error_fail_closed(self):
        boolean_identity = fixture("mem-save-response.jsonl").replace(b'"id":1', b'"id":true', 1)
        malformed_error = b'{"jsonrpc":"2.0","id":1,"error":{"code":true,"message":"failed"}}\n'
        outer = json.loads(fixture("mem-save-response.jsonl"))
        envelope = json.loads(outer["result"]["content"][0]["text"])
        envelope["candidate_detection_status"] = "cleared_by_typo"
        outer["result"]["content"][0]["text"] = json.dumps(envelope, separators=(",", ":"))
        unknown_detection = json.dumps(outer, separators=(",", ":")).encode() + b"\n"
        for frame in (boolean_identity, malformed_error, unknown_detection):
            with self.subTest(frame=frame[:80]):
                with self.assertRaises(TRANSPORT.MCPTransportError):
                    TRANSPORT.normalize_call_response("mem_save", arguments("mem_save"), 1, frame)

    def test_conflict_or_incomplete_save_requires_reconciliation(self):
        outer = json.loads(fixture("mem-save-response.jsonl"))
        envelope = json.loads(outer["result"]["content"][0]["text"])
        for change in (
            {"judgment_required": True},
            {"candidate_detection_status": "incomplete"},
        ):
            outer = json.loads(fixture("mem-save-response.jsonl"))
            envelope = json.loads(outer["result"]["content"][0]["text"])
            candidate = dict(envelope)
            candidate.update(change)
            outer["result"]["content"][0]["text"] = json.dumps(candidate, separators=(",", ":"))
            frame = json.dumps(outer, separators=(",", ":")).encode() + b"\n"
            with self.subTest(change=change):
                with self.assertRaises(TRANSPORT.MCPToolError):
                    TRANSPORT.normalize_call_response("mem_save", arguments("mem_save"), 1, frame)

    def test_get_requires_canonical_adapter_owned_single_line_content(self):
        outer = json.loads(fixture("mem-get-observation-response.jsonl"))
        envelope = json.loads(outer["result"]["content"][0]["text"])
        for content in (
            CONTENT.replace("bob-engram-project-memory-policy-v1", "unreviewed-adapter"),
            CONTENT.replace('"adapter_id"', '"extra":true,"adapter_id"'),
            CONTENT.replace('"key":"retry"', '"key": "retry"'),
        ):
            changed = dict(envelope)
            lines = changed["result"].splitlines()
            lines[1] = content
            changed["result"] = "\n".join(lines)
            outer["result"]["content"][0]["text"] = json.dumps(changed, separators=(",", ":"))
            frame = json.dumps(outer, separators=(",", ":")).encode() + b"\n"
            with self.subTest(content=content[:80]):
                with self.assertRaises(TRANSPORT.MCPProtocolError):
                    TRANSPORT.normalize_call_response(
                        "mem_get_observation", arguments("mem_get_observation"), 3, frame
                    )

    def test_argument_types_and_retrieved_project_identity_fail_closed(self):
        invalid_arguments = arguments("mem_save")
        invalid_arguments["capture_prompt"] = "false"
        with self.assertRaises(ValueError):
            TRANSPORT.build_call_frame("mem_save", invalid_arguments, 1)
        with self.assertRaises(ValueError):
            TRANSPORT.build_call_frame("mem_get_observation", {"id": True}, 1)

        outer = json.loads(fixture("mem-get-observation-response.jsonl"))
        envelope = json.loads(outer["result"]["content"][0]["text"])
        envelope["project"] = "project-beta"
        outer["result"]["content"][0]["text"] = json.dumps(envelope, separators=(",", ":"))
        frame = json.dumps(outer, separators=(",", ":")).encode() + b"\n"
        with self.assertRaises(TRANSPORT.MCPProtocolError):
            TRANSPORT.normalize_call_response(
                "mem_get_observation", arguments("mem_get_observation"), 3, frame
            )

    def test_exchange_failure_is_uncertain_and_not_retried(self):
        calls = []

        def exchange(frame):
            calls.append(frame)
            raise OSError("constructed failure")

        transport = TRANSPORT.EngramMCPTransport(exchange)
        with self.assertRaisesRegex(TRANSPORT.MCPTransportError, "do not retry"):
            transport("mem_save", arguments("mem_save"))
        self.assertEqual(len(calls), 1)

    def test_unreviewed_tool_or_argument_shape_is_rejected_before_exchange(self):
        calls = []
        transport = TRANSPORT.EngramMCPTransport(lambda frame: calls.append(frame))
        with self.assertRaises(ValueError):
            transport("mem_delete", {"id": 41})
        changed = arguments("mem_get_observation")
        changed["include_history"] = True
        with self.assertRaises(ValueError):
            transport("mem_get_observation", changed)
        self.assertEqual(calls, [])

    def test_normalized_transport_satisfies_policy_without_process_or_network(self):
        responses = [fixture("mem-save-response.jsonl"), fixture("mem-get-observation-response.jsonl")]

        def exchange(frame):
            request_id = json.loads(frame)["id"]
            response = json.loads(responses.pop(0))
            response["id"] = request_id
            return json.dumps(response, separators=(",", ":")).encode() + b"\n"

        with tempfile.TemporaryDirectory(prefix="engram-normalizer-policy-") as directory:
            policy = POLICY.EngramAdapterPolicy(
                Path(directory), TRANSPORT.EngramMCPTransport(exchange)
            )
            saved = policy.put(
                "project-alpha", "retry", "45 seconds", SOURCE, expected_revision=0
            )
            recalled = policy.recall(
                "project-alpha", "retry", current_source_sha256=SOURCE
            )
            self.assertEqual(saved["observation_id"], 41)
            self.assertEqual(recalled["status"], "current")
            self.assertEqual(recalled["value"], "45 seconds")


if __name__ == "__main__":
    unittest.main()
