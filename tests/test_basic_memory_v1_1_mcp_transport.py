"""Offline source-derived tests for the Basic Memory v1.1.0 normalizer."""

import json
import unittest
from pathlib import Path

from scripts.basic_memory_v1_1_confinement import BasicMemoryConfinement, BackendUnavailable
from scripts.basic_memory_v1_1_mcp_transport import (
    MAX_FRAME_BYTES,
    BasicMemoryMCPTransport,
    BasicMemoryMappingGap,
    BasicMemoryProtocolError,
    BasicMemoryToolError,
    BasicMemoryTransportError,
    build_call_frame,
    normalize_call_response,
)


ROOT = Path(__file__).resolve().parents[1]
FIXTURES = ROOT / "qualifications" / "basic-memory-v1.1.0" / "fixtures"
PROJECT = "project-alpha"
PROJECT_ID = "11111111-1111-4111-8111-111111111111"


def fixture(name):
    return (FIXTURES / name).read_bytes()


def arguments(tool):
    if tool == "bm_list":
        return {"path": "decisions", "project": PROJECT}
    if tool == "bm_find":
        return {"path": "decisions", "name": "*.md", "project": PROJECT}
    return {"query": "decision", "mode": "text", "project": PROJECT}


class BasicMemoryMCPTransportTests(unittest.TestCase):
    def test_exact_lf_tools_call_injects_json_output(self):
        self.assertEqual(
            build_call_frame("bm_list", arguments("bm_list"), 7, PROJECT),
            b'{"jsonrpc":"2.0","id":7,"method":"tools/call","params":{"name":"bm_list",'
            b'"arguments":{"path":"decisions","project":"project-alpha","output_format":"json"}}}\n',
        )

    def test_source_derived_listing_and_search_fixtures_normalize(self):
        cases = (
            ("bm_list", "bm-list-response.jsonl"),
            ("bm_find", "bm-find-response.jsonl"),
            ("bm_search", "bm-search-response.jsonl"),
        )
        for request_id, (tool, name) in enumerate(cases, 1):
            with self.subTest(tool=tool):
                value = normalize_call_response(
                    tool, arguments(tool), request_id, fixture(name), PROJECT, PROJECT_ID
                )
                self.assertEqual(value["project"], PROJECT)
                self.assertEqual(value["project_external_id"], PROJECT_ID)
                self.assertEqual(value["records"][0]["external_id"], "aaaaaaaa-aaaa-4aaa-8aaa-aaaaaaaaaaaa")

    def test_exact_v1_1_listing_has_no_revision_token_for_a_later_read(self):
        for name in ("bm-list-response.jsonl", "bm-find-response.jsonl"):
            with self.subTest(name=name):
                value = json.loads(fixture(name))
                node = value["result"]["structuredContent"]["result"]["nodes"][0]
                self.assertIsNone(node["checksum"])

                node["checksum"] = "c" * 64
                payload = value["result"]["structuredContent"]["result"]
                value["result"]["content"][0]["text"] = json.dumps(
                    payload, separators=(",", ":")
                )
                frame = json.dumps(value, separators=(",", ":")).encode() + b"\n"
                tool = "bm_list" if name.startswith("bm-list") else "bm_find"
                with self.assertRaisesRegex(BasicMemoryProtocolError, "revision checksum"):
                    normalize_call_response(
                        tool,
                        arguments(tool),
                        1 if tool == "bm_list" else 2,
                        frame,
                        PROJECT,
                        PROJECT_ID,
                    )

    def test_text_and_structured_payload_must_match(self):
        value = json.loads(fixture("bm-search-response.jsonl"))
        value["result"]["content"][0]["text"] = "{}"
        with self.assertRaises(BasicMemoryProtocolError):
            normalize_call_response(
                "bm_search", arguments("bm_search"), 3,
                json.dumps(value, separators=(",", ":")).encode() + b"\n", PROJECT, PROJECT_ID,
            )

    def test_read_is_blocked_before_exchange_because_external_id_is_absent(self):
        calls = []
        transport = BasicMemoryMCPTransport(PROJECT, PROJECT_ID, lambda frame: calls.append(frame))
        with self.assertRaisesRegex(BasicMemoryMappingGap, "external ID"):
            transport("bm_read", {"identifier": "decisions/alpha.md", "project": PROJECT})
        self.assertEqual(calls, [])

    def test_projected_find_and_unknown_tool_stop_before_exchange(self):
        calls = []
        transport = BasicMemoryMCPTransport(PROJECT, PROJECT_ID, lambda frame: calls.append(frame))
        with self.assertRaises(BasicMemoryMappingGap):
            transport("bm_find", {"path": "decisions", "filters": {"status": "open"}, "fields": ["status"], "project": PROJECT})
        with self.assertRaises(BasicMemoryMappingGap):
            transport("bm_context", {"identifier": "decisions/alpha.md", "project": PROJECT})
        with self.assertRaises(BasicMemoryProtocolError):
            transport("bm_search", {"query": "decision", "projects": [PROJECT], "project": PROJECT})
        self.assertEqual(calls, [])

    def test_duplicate_unknown_multiline_cr_and_nonfinite_frames_fail_closed(self):
        valid = fixture("bm-search-response.jsonl")
        mutations = (
            valid.replace(b'{"jsonrpc":"2.0",', b'{"jsonrpc":"2.0","jsonrpc":"2.0",', 1),
            valid.replace(b'{"content":', b'{"unknown":true,"content":', 1),
            valid + valid,
            valid.replace(b'\n', b'\r\n'),
            valid.replace(b'"score":1.0', b'"score":NaN'),
        )
        for frame in mutations:
            with self.subTest(frame=frame[:80]), self.assertRaises(BasicMemoryProtocolError):
                normalize_call_response("bm_search", arguments("bm_search"), 3, frame, PROJECT, PROJECT_ID)

    def test_missing_lf_invalid_utf8_oversize_and_wrong_id_fail_closed(self):
        frames = (
            fixture("bm-search-response.jsonl").rstrip(b"\n"),
            b"\xff\n",
            b" " * MAX_FRAME_BYTES + b"\n",
            fixture("bm-search-response.jsonl").replace(b'"id":3', b'"id":30', 1),
        )
        for frame in frames:
            with self.subTest(length=len(frame)), self.assertRaises(BasicMemoryProtocolError):
                normalize_call_response("bm_search", arguments("bm_search"), 3, frame, PROJECT, PROJECT_ID)

    def test_json_rpc_and_tool_errors_never_become_success(self):
        rpc = b'{"jsonrpc":"2.0","id":3,"error":{"code":-32603,"message":"failed"}}\n'
        tool = b'{"jsonrpc":"2.0","id":3,"result":{"content":[{"type":"text","text":"failed"}],"structuredContent":{"result":{}},"isError":true}}\n'
        with self.assertRaises(BasicMemoryToolError):
            normalize_call_response("bm_search", arguments("bm_search"), 3, rpc, PROJECT, PROJECT_ID)
        with self.assertRaises(BasicMemoryToolError):
            normalize_call_response("bm_search", arguments("bm_search"), 3, tool, PROJECT, PROJECT_ID)

    def test_beta_external_id_disclosure_fixture_fails_closed(self):
        with self.assertRaisesRegex(BasicMemoryProtocolError, "another project"):
            normalize_call_response(
                "bm_search", arguments("bm_search"), 4,
                fixture("bm-search-beta-disclosure-response.jsonl"), PROJECT, PROJECT_ID,
            )

    def test_graph_rows_and_unmapped_fields_fail_closed(self):
        for change in ({"relation_type": "depends_on"}, {"metadata": {"workspace": "shared"}}):
            value = json.loads(fixture("bm-search-response.jsonl"))
            payload = value["result"]["structuredContent"]["result"]
            payload["results"][0].update(change)
            value["result"]["content"][0]["text"] = json.dumps(payload, separators=(",", ":"))
            frame = json.dumps(value, separators=(",", ":")).encode() + b"\n"
            with self.subTest(change=change), self.assertRaises(BasicMemoryProtocolError):
                normalize_call_response("bm_search", arguments("bm_search"), 3, frame, PROJECT, PROJECT_ID)

    def test_request_ids_are_serialized_and_exchange_failure_is_unavailable(self):
        responses = [fixture("bm-list-response.jsonl"), fixture("bm-find-response.jsonl")]
        requests = []
        def exchange(frame):
            requests.append(frame)
            response = json.loads(responses.pop(0))
            response["id"] = json.loads(frame)["id"]
            return json.dumps(response, separators=(",", ":")).encode() + b"\n"
        transport = BasicMemoryMCPTransport(PROJECT, PROJECT_ID, exchange)
        transport("bm_list", arguments("bm_list"))
        transport("bm_find", arguments("bm_find"))
        self.assertEqual([json.loads(item)["id"] for item in requests], [1, 2])
        failed = BasicMemoryMCPTransport(PROJECT, PROJECT_ID, lambda frame: (_ for _ in ()).throw(OSError("offline")))
        with self.assertRaises(BasicMemoryTransportError):
            failed("bm_search", arguments("bm_search"))

    def test_normalizer_hands_confined_alpha_records_to_policy(self):
        def exchange(frame):
            response = json.loads(fixture("bm-search-response.jsonl"))
            response["id"] = json.loads(frame)["id"]
            return json.dumps(response, separators=(",", ":")).encode() + b"\n"
        policy = BasicMemoryConfinement(
            PROJECT, PROJECT_ID, frozenset({"decisions"}),
            BasicMemoryMCPTransport(PROJECT, PROJECT_ID, exchange),
        )
        result = policy.call("bm_search", arguments("bm_search"))
        self.assertEqual(result["records"][0]["body"], "Alpha-owned body with label: depends on beta service")
        self.assertEqual(result["records"][0]["authored_relation_labels"], [])

    def test_mapping_gap_surfaces_as_backend_unavailable_through_policy(self):
        policy = BasicMemoryConfinement(
            PROJECT, PROJECT_ID, frozenset({"decisions"}),
            BasicMemoryMCPTransport(PROJECT, PROJECT_ID, lambda frame: b""),
        )
        with self.assertRaises(BackendUnavailable):
            policy.call("bm_read", {"identifier": "decisions/alpha.md", "project": PROJECT})


if __name__ == "__main__":
    unittest.main()
