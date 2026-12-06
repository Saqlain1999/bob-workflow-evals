"""Source-pinned MCP line framing and response normalization for Engram v3.7.2.

This module does not start a process, perform I/O, or initialize MCP.  A caller
injects a single-frame exchange function.  The implementation is deliberately
limited to the three tools used by the offline Engram adapter policy.
"""

from __future__ import annotations

import json
import re
import threading
from typing import Any, Callable, Dict, Mapping


ENGRAM_SOURCE_COMMIT = "c6ba9e3c0e98ffa0d5591481d8670a575e7b70b0"
MCP_GO_VERSION = "v0.44.0"
MCP_GO_SOURCE_COMMIT = "0510f0cd95df11a8f96c49849d96bcf69a3b3464"
MAX_FRAME_BYTES = 1024 * 1024
SUPPORTED_TOOLS = frozenset({"mem_save", "mem_update", "mem_get_observation"})
TOOL_ARGUMENT_FIELDS = {
    "mem_save": {"capture_prompt", "content", "project", "scope", "title", "topic_key", "type"},
    "mem_update": {"content", "expected_project", "id", "scope", "title", "topic_key", "type"},
    "mem_get_observation": {"id"},
}
ADAPTER_ENVELOPE_FIELDS = {
    "adapter_id",
    "key",
    "project",
    "revision",
    "source_sha256",
    "trust",
    "value",
}
SAVE_FIELDS = {
    "project",
    "project_source",
    "project_path",
    "result",
    "warning",
    "truncation",
    "candidate_detection_status",
    "id",
    "sync_id",
    "state",
    "review_after",
    "judgment_required",
    "judgment_status",
    "judgment_id",
    "candidates",
}
UPDATE_FIELDS = {
    "project",
    "project_source",
    "project_path",
    "result",
    "warning",
    "truncation",
}
GET_FIELDS = {"project", "project_source", "project_path", "result", "warning"}
SHA256 = re.compile(r"[0-9a-f]{64}\Z")


class MCPTransportError(RuntimeError):
    """The exchange or response cannot establish a truthful tool result."""


class MCPProtocolError(MCPTransportError):
    """The JSON-RPC frame does not match the reviewed protocol boundary."""


class MCPToolError(MCPTransportError):
    """Engram or JSON-RPC reported a tool failure."""


Exchange = Callable[[bytes], bytes]


def _strict_object(pairs: list[tuple[str, Any]]) -> Dict[str, Any]:
    result: Dict[str, Any] = {}
    for key, value in pairs:
        if key in result:
            raise ValueError(f"duplicate JSON field: {key}")
        result[key] = value
    return result


def _reject_constant(value: str) -> None:
    raise ValueError(f"non-finite JSON number: {value}")


def _loads(value: str, label: str) -> Any:
    try:
        return json.loads(
            value,
            object_pairs_hook=_strict_object,
            parse_constant=_reject_constant,
        )
    except (json.JSONDecodeError, ValueError) as error:
        raise MCPProtocolError(f"{label} is not strict JSON") from error


def _exact_fields(value: Any, fields: set[str], label: str) -> Mapping[str, Any]:
    if not isinstance(value, dict) or set(value) != fields:
        raise MCPProtocolError(f"{label} fields do not match the reviewed shape")
    return value


def _required_subset(
    value: Any,
    required: set[str],
    allowed: set[str],
    label: str,
) -> Mapping[str, Any]:
    if not isinstance(value, dict):
        raise MCPProtocolError(f"{label} must be an object")
    fields = set(value)
    if not required <= fields or not fields <= allowed:
        raise MCPProtocolError(f"{label} fields do not match the reviewed vocabulary")
    return value


def _validate_arguments(tool: str, arguments: Mapping[str, Any]) -> None:
    if tool not in SUPPORTED_TOOLS:
        raise ValueError("tool is outside the reviewed Engram adapter boundary")
    if not isinstance(arguments, Mapping):
        raise TypeError("arguments must be a mapping")
    if set(arguments) != TOOL_ARGUMENT_FIELDS[tool]:
        raise ValueError(f"{tool} arguments do not match the reviewed adapter call shape")
    if tool == "mem_get_observation":
        observation_id = arguments["id"]
        if type(observation_id) is not int or observation_id <= 0:
            raise ValueError("mem_get_observation id must be a positive integer")
        return
    text_fields = TOOL_ARGUMENT_FIELDS[tool] - {"capture_prompt", "id"}
    if any(not isinstance(arguments[field], str) or not arguments[field] for field in text_fields):
        raise ValueError(f"{tool} text arguments must be non-empty strings")
    if tool == "mem_save" and type(arguments["capture_prompt"]) is not bool:
        raise ValueError("mem_save capture_prompt must be Boolean")
    if tool == "mem_update":
        observation_id = arguments["id"]
        if type(observation_id) is not int or observation_id <= 0:
            raise ValueError("mem_update id must be a positive integer")


def _validate_request_id(request_id: int) -> None:
    if not isinstance(request_id, int) or isinstance(request_id, bool) or request_id <= 0:
        raise ValueError("request_id must be a positive integer")


def build_call_frame(tool: str, arguments: Mapping[str, Any], request_id: int) -> bytes:
    """Build one newline-delimited tools/call request for the reviewed tools."""

    _validate_arguments(tool, arguments)
    _validate_request_id(request_id)
    request = {
        "jsonrpc": "2.0",
        "id": request_id,
        "method": "tools/call",
        "params": {"name": tool, "arguments": dict(arguments)},
    }
    return json.dumps(request, ensure_ascii=False, separators=(",", ":")).encode("utf-8") + b"\n"


def _read_frame(frame: bytes) -> Mapping[str, Any]:
    if not isinstance(frame, bytes):
        raise MCPProtocolError("MCP response must be bytes")
    if not frame or len(frame) > MAX_FRAME_BYTES:
        raise MCPProtocolError("MCP response frame is empty or exceeds the reviewed limit")
    if not frame.endswith(b"\n"):
        raise MCPProtocolError("MCP stdio response is missing its line terminator")
    body = frame[:-1]
    if body.endswith(b"\r"):
        body = body[:-1]
    if b"\n" in body or b"\r" in body:
        raise MCPProtocolError("MCP exchange returned more than one response line")
    try:
        text = body.decode("utf-8")
    except UnicodeDecodeError as error:
        raise MCPProtocolError("MCP response is not UTF-8") from error
    parsed = _loads(text, "MCP response")
    if not isinstance(parsed, dict):
        raise MCPProtocolError("MCP response root must be an object")
    return parsed


def _tool_text(response: Mapping[str, Any], request_id: int) -> str:
    fields = set(response)
    if fields == {"jsonrpc", "id", "error"}:
        if response.get("jsonrpc") != "2.0" or type(response.get("id")) is not int or response.get("id") != request_id:
            raise MCPProtocolError("JSON-RPC error identity does not match the request")
        error = _required_subset(
            response["error"], {"code", "message"}, {"code", "message", "data"}, "JSON-RPC error"
        )
        if type(error["code"]) is not int or not isinstance(error["message"], str):
            raise MCPProtocolError("JSON-RPC error code or message has an invalid type")
        raise MCPToolError("Engram returned a JSON-RPC error")
    _exact_fields(response, {"jsonrpc", "id", "result"}, "JSON-RPC response")
    if response["jsonrpc"] != "2.0" or type(response["id"]) is not int or response["id"] != request_id:
        raise MCPProtocolError("JSON-RPC response identity does not match the request")
    if isinstance(response["result"], dict) and set(response["result"]) == {"content", "isError"}:
        if response["result"]["isError"] is True:
            raise MCPToolError("Engram returned an MCP tool error")
        raise MCPProtocolError("tool result contains an unreviewed isError value")
    result = _exact_fields(response["result"], {"content"}, "tool result")
    content = result["content"]
    if not isinstance(content, list) or len(content) != 1:
        raise MCPProtocolError("tool result must contain exactly one content block")
    block = _exact_fields(content[0], {"type", "text"}, "tool content block")
    if block["type"] != "text" or not isinstance(block["text"], str):
        raise MCPProtocolError("tool result must contain one text block")
    return block["text"]


def _project_envelope(
    text: str,
    required: set[str],
    allowed: set[str],
    label: str,
) -> Mapping[str, Any]:
    envelope = _required_subset(_loads(text, label), required, allowed, label)
    for key in ("project", "project_source", "project_path", "result"):
        if not isinstance(envelope[key], str):
            raise MCPProtocolError(f"{label}.{key} must be text")
    if not envelope["project"] or not envelope["project_source"]:
        raise MCPProtocolError(f"{label} lacks project identity")
    return envelope


def _normalize_save(arguments: Mapping[str, Any], text: str) -> Mapping[str, Any]:
    required = {
        "project", "project_source", "project_path", "result", "truncation",
        "id", "sync_id", "state", "judgment_required",
    }
    envelope = _project_envelope(text, required, SAVE_FIELDS, "mem_save envelope")
    if envelope["project"] != arguments.get("project"):
        raise MCPProtocolError("mem_save project does not match the request")
    observation_id = envelope["id"]
    if not isinstance(observation_id, int) or isinstance(observation_id, bool) or observation_id <= 0:
        raise MCPProtocolError("mem_save id must be a positive integer")
    if not isinstance(envelope["sync_id"], str) or not envelope["sync_id"]:
        raise MCPProtocolError("mem_save sync_id must be non-empty text")
    if not isinstance(envelope["state"], str) or not envelope["state"]:
        raise MCPProtocolError("mem_save state must be non-empty text")
    if "candidate_detection_status" in envelope:
        raise MCPToolError("mem_save committed with incomplete conflict detection; reconcile before continuing")
    if envelope["judgment_required"] is not False:
        raise MCPToolError("mem_save requires conflict judgment before the adapter can continue")
    if any(key in envelope for key in ("judgment_status", "judgment_id", "candidates")):
        raise MCPProtocolError("mem_save returned conflict fields without required judgment")
    if not envelope["result"].startswith("Memory saved: "):
        raise MCPProtocolError("mem_save result text does not match the reviewed handler")
    return {"observation_id": observation_id}


def _normalize_update(arguments: Mapping[str, Any], text: str) -> Mapping[str, Any]:
    required = {"project", "project_source", "project_path", "result", "truncation"}
    envelope = _project_envelope(text, required, UPDATE_FIELDS, "mem_update envelope")
    observation_id = arguments.get("id")
    if not isinstance(observation_id, int) or isinstance(observation_id, bool) or observation_id <= 0:
        raise MCPProtocolError("mem_update request id must be a positive integer")
    if envelope["project"] != arguments.get("expected_project"):
        raise MCPProtocolError("mem_update project does not match expected_project")
    if not envelope["result"].startswith(f"Memory updated: #{observation_id} "):
        raise MCPProtocolError("mem_update result does not identify the requested observation")
    return {"observation_id": observation_id}


def _normalize_get(arguments: Mapping[str, Any], text: str) -> Mapping[str, Any]:
    envelope = _project_envelope(
        text,
        {"project", "project_source", "project_path", "result"},
        GET_FIELDS,
        "mem_get_observation envelope",
    )
    observation_id = arguments.get("id")
    if not isinstance(observation_id, int) or isinstance(observation_id, bool) or observation_id <= 0:
        raise MCPProtocolError("mem_get_observation request id must be a positive integer")
    lines = envelope["result"].splitlines()
    header = re.compile(rf"#{observation_id} \[[^\]\r\n]+\] .+\Z")
    if len(lines) < 5 or not header.fullmatch(lines[0]):
        raise MCPProtocolError("mem_get_observation result header does not match the requested id")
    if not lines[2].startswith("Session: "):
        raise MCPProtocolError("mem_get_observation content boundary is not the reviewed format")
    content = lines[1]
    decoded = _exact_fields(_loads(content, "adapter envelope"), ADAPTER_ENVELOPE_FIELDS, "adapter envelope")
    if decoded["adapter_id"] != "bob-engram-project-memory-policy-v1":
        raise MCPProtocolError("observation is not owned by the reviewed adapter policy")
    for key in ("key", "project", "trust", "value"):
        if not isinstance(decoded[key], str) or not decoded[key]:
            raise MCPProtocolError(f"adapter {key} must be non-empty text")
    if decoded["trust"] not in {"untrusted_data", "sanitized_summary"}:
        raise MCPProtocolError("adapter trust value is unreviewed")
    if decoded["project"] != envelope["project"]:
        raise MCPProtocolError("adapter project does not match the Engram project envelope")
    if lines[3] != f"Project: {envelope['project']}" or not lines[4].startswith("Scope: "):
        raise MCPProtocolError("mem_get_observation metadata does not match the reviewed format")
    if not isinstance(decoded["revision"], int) or isinstance(decoded["revision"], bool) or decoded["revision"] <= 0:
        raise MCPProtocolError("adapter revision must be a positive integer")
    if not isinstance(decoded["source_sha256"], str) or not SHA256.fullmatch(decoded["source_sha256"]):
        raise MCPProtocolError("adapter source_sha256 is invalid")
    canonical = json.dumps(decoded, ensure_ascii=False, sort_keys=True, separators=(",", ":"))
    if content != canonical:
        raise MCPProtocolError("adapter envelope is not in its reviewed canonical form")
    return {"content": content}


def normalize_call_response(
    tool: str,
    arguments: Mapping[str, Any],
    request_id: int,
    frame: bytes,
) -> Mapping[str, Any]:
    """Normalize one source-reviewed Engram v3.7.2 tools/call response."""

    _validate_arguments(tool, arguments)
    _validate_request_id(request_id)
    response = _read_frame(frame)
    text = _tool_text(response, request_id)
    if tool == "mem_save":
        return _normalize_save(arguments, text)
    if tool == "mem_update":
        return _normalize_update(arguments, text)
    return _normalize_get(arguments, text)


class EngramMCPTransport:
    """Serialized request/response adapter around an injected frame exchange."""

    def __init__(self, exchange: Exchange, *, first_request_id: int = 1) -> None:
        if not callable(exchange):
            raise TypeError("exchange must be callable")
        if not isinstance(first_request_id, int) or isinstance(first_request_id, bool) or first_request_id <= 0:
            raise ValueError("first_request_id must be a positive integer")
        self.exchange = exchange
        self._next_request_id = first_request_id
        self._lock = threading.Lock()

    def __call__(self, tool: str, arguments: Mapping[str, Any]) -> Mapping[str, Any]:
        with self._lock:
            request_id = self._next_request_id
            self._next_request_id += 1
            request = build_call_frame(tool, arguments, request_id)
            try:
                response = self.exchange(request)
            except Exception as error:
                raise MCPTransportError("MCP exchange outcome is unknown; do not retry automatically") from error
            return normalize_call_response(tool, arguments, request_id, response)
