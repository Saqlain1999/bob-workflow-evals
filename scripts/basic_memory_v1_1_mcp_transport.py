"""Source-pinned MCP framing for the Basic Memory v1.1.0 read boundary.

This module never starts or imports Basic Memory.  A caller injects one byte
exchange.  Only result shapes that carry the identity required by the adjacent
project-confinement policy are normalized; ``bm_read`` is deliberately blocked
because the reviewed v1.1.0 JSON result omits the note external ID.
"""

from __future__ import annotations

import json
import math
import threading
from typing import Any, Callable, Dict, Mapping


BASIC_MEMORY_SOURCE_COMMIT = "51036fbadc850dc1686dcb9c22df76885d153201"
FASTMCP_VERSION = "4.2.6"
MCP_PYTHON_SDK_VERSION = "2.3.0"
MAX_FRAME_BYTES = 1024 * 1024
SUPPORTED_TOOLS = frozenset({"bm_list", "bm_find", "bm_search"})
SOURCE_KNOWN_BUT_UNMAPPABLE = frozenset({"bm_read"})
TOOL_ARGUMENT_FIELDS = {
    "bm_list": {"path", "glob", "sort", "page", "page_size", "output_format", "project"},
    "bm_find": {
        "path", "name", "filters", "fields", "depth", "page", "page_size",
        "output_format", "project",
    },
    "bm_search": {
        "query", "mode", "filters", "note_types", "items", "categories", "since",
        "lines", "max_matches", "identifier", "path", "compact", "valid_at",
        "valid_overlaps", "time_kind", "min_similarity", "page", "page_size",
        "output_format", "project",
    },
}
LIST_FIELDS = {"nodes", "page", "page_size", "total", "has_more"}
NODE_FIELDS = {
    "name", "file_path", "directory_path", "type", "children", "title",
    "permalink", "external_id", "entity_id", "note_type", "content_type",
    "format", "updated_at", "checksum",
}
SEARCH_FIELDS = {
    "results", "current_page", "page_size", "total", "total_is_exact",
    "has_more", "query_hint", "temporal_applied", "semantic_index_current_as_of",
    "guidance",
}
SEARCH_REQUIRED = {"results", "current_page", "page_size", "total", "total_is_exact", "has_more"}
ROW_FIELDS = {
    "title", "type", "score", "entity", "external_id", "permalink", "content",
    "content_length", "content_truncated", "matched_chunk", "file_path", "updated_at",
    "metadata", "entity_id", "observation_id", "relation_id", "category",
    "from_entity", "to_entity", "relation_type", "temporal", "project_id",
    "project_external_id", "project", "fields",
}
Exchange = Callable[[bytes], bytes]


class BasicMemoryTransportError(RuntimeError):
    """The injected exchange did not establish a confined result."""


class BasicMemoryProtocolError(BasicMemoryTransportError):
    """The response does not match the reviewed MCP or Basic Memory shape."""


class BasicMemoryToolError(BasicMemoryTransportError):
    """The JSON-RPC or MCP tool result reported an error."""


class BasicMemoryMappingGap(BasicMemoryTransportError):
    """Reviewed source does not expose enough identity to normalize safely."""


def _strict_object(pairs: list[tuple[str, Any]]) -> Dict[str, Any]:
    value: Dict[str, Any] = {}
    for key, item in pairs:
        if key in value:
            raise ValueError(f"duplicate JSON field: {key}")
        value[key] = item
    return value


def _reject_constant(value: str) -> None:
    raise ValueError(f"non-finite JSON number: {value}")


def _loads(value: str, label: str) -> Any:
    try:
        return json.loads(value, object_pairs_hook=_strict_object, parse_constant=_reject_constant)
    except (json.JSONDecodeError, ValueError) as error:
        raise BasicMemoryProtocolError(f"{label} is not strict JSON") from error


def _object(value: Any, required: set[str], allowed: set[str], label: str) -> Mapping[str, Any]:
    if not isinstance(value, dict):
        raise BasicMemoryProtocolError(f"{label} must be an object")
    fields = set(value)
    if not required <= fields or not fields <= allowed:
        raise BasicMemoryProtocolError(f"{label} fields do not match the reviewed shape")
    return value


def _positive(value: Any, label: str, *, allow_zero: bool = False) -> int:
    minimum = 0 if allow_zero else 1
    if type(value) is not int or value < minimum:
        raise BasicMemoryProtocolError(f"{label} must be an integer of at least {minimum}")
    return value


def _validate_call(tool: str, arguments: Mapping[str, Any], project: str) -> Dict[str, Any]:
    if tool in SOURCE_KNOWN_BUT_UNMAPPABLE:
        raise BasicMemoryMappingGap(
            "bm_read JSON omits the note external ID; refusing a synthetic identity"
        )
    if tool not in SUPPORTED_TOOLS:
        raise BasicMemoryMappingGap("tool is outside the reviewed normalizer boundary")
    if not isinstance(arguments, Mapping):
        raise TypeError("arguments must be a mapping")
    checked = dict(arguments)
    unknown = set(checked) - TOOL_ARGUMENT_FIELDS[tool]
    if unknown:
        raise BasicMemoryProtocolError(f"unreviewed call arguments: {sorted(unknown)!r}")
    if checked.get("project") != project:
        raise BasicMemoryProtocolError("call does not name the bound project")
    output_format = checked.get("output_format")
    if output_format not in (None, "json"):
        raise BasicMemoryProtocolError("only output_format=json can be normalized")
    checked["output_format"] = "json"
    if tool == "bm_find" and checked.get("fields") is not None:
        raise BasicMemoryMappingGap("bm_find projected fields are outside the normalized record contract")
    return checked


def build_call_frame(tool: str, arguments: Mapping[str, Any], request_id: int, project: str) -> bytes:
    checked = _validate_call(tool, arguments, project)
    _positive(request_id, "request id")
    request = {
        "jsonrpc": "2.0",
        "id": request_id,
        "method": "tools/call",
        "params": {"name": tool, "arguments": checked},
    }
    return json.dumps(request, ensure_ascii=False, separators=(",", ":")).encode("utf-8") + b"\n"


def _read_frame(frame: bytes) -> Mapping[str, Any]:
    if not isinstance(frame, bytes) or not frame or len(frame) > MAX_FRAME_BYTES:
        raise BasicMemoryProtocolError("response must be non-empty bounded bytes")
    if not frame.endswith(b"\n"):
        raise BasicMemoryProtocolError("response is missing its LF terminator")
    body = frame[:-1]
    if b"\n" in body or b"\r" in body:
        raise BasicMemoryProtocolError("response contains more than one line or CR framing")
    try:
        text = body.decode("utf-8")
    except UnicodeDecodeError as error:
        raise BasicMemoryProtocolError("response is not UTF-8") from error
    parsed = _loads(text, "MCP response")
    if not isinstance(parsed, dict):
        raise BasicMemoryProtocolError("MCP response root must be an object")
    return parsed


def _payload(response: Mapping[str, Any], request_id: int) -> Any:
    if set(response) == {"jsonrpc", "id", "error"}:
        if response.get("jsonrpc") != "2.0" or type(response.get("id")) is not int or response["id"] != request_id:
            raise BasicMemoryProtocolError("JSON-RPC error identity does not match the request")
        error = _object(response["error"], {"code", "message"}, {"code", "message", "data"}, "JSON-RPC error")
        if type(error["code"]) is not int or not isinstance(error["message"], str):
            raise BasicMemoryProtocolError("JSON-RPC error fields have invalid types")
        raise BasicMemoryToolError("Basic Memory returned a JSON-RPC error")
    response = _object(response, {"jsonrpc", "id", "result"}, {"jsonrpc", "id", "result"}, "JSON-RPC response")
    if response["jsonrpc"] != "2.0" or type(response["id"]) is not int or response["id"] != request_id:
        raise BasicMemoryProtocolError("JSON-RPC response identity does not match the request")
    result = _object(
        response["result"],
        {"content", "structuredContent"},
        {"content", "structuredContent", "isError", "_meta"},
        "MCP tool result",
    )
    if result.get("isError", False) is not False:
        if result.get("isError") is True:
            raise BasicMemoryToolError("Basic Memory returned an MCP tool error")
        raise BasicMemoryProtocolError("MCP isError must be Boolean false when present")
    if "_meta" in result and result["_meta"] != {"fastmcp": {"wrap_result": True}}:
        raise BasicMemoryProtocolError("FastMCP result metadata does not match the reviewed wrapper")
    blocks = result["content"]
    if not isinstance(blocks, list) or len(blocks) != 1:
        raise BasicMemoryProtocolError("tool result must contain exactly one content block")
    block = _object(blocks[0], {"type", "text"}, {"type", "text"}, "tool content block")
    if block["type"] != "text" or not isinstance(block["text"], str):
        raise BasicMemoryProtocolError("tool result must contain one text block")
    structured = _object(result["structuredContent"], {"result"}, {"result"}, "structured content")
    text_payload = _loads(block["text"], "text content")
    if text_payload != structured["result"]:
        raise BasicMemoryProtocolError("text and structured result payloads disagree")
    return structured["result"]


def _record(project: str, title: Any, path: Any, external_id: Any, body: Any) -> Dict[str, Any]:
    if not all(isinstance(item, str) and item for item in (title, path, external_id)):
        raise BasicMemoryProtocolError("record title, path and external ID must be non-empty text")
    if body is not None and not isinstance(body, str):
        raise BasicMemoryProtocolError("record body must be text or null")
    return {
        "project": project,
        "title": title,
        "path": path,
        "external_id": external_id,
        "body": body,
        "authored_relation_labels": [],
    }


def _listing(payload: Any, project: str) -> list[Dict[str, Any]]:
    value = _object(payload, LIST_FIELDS, LIST_FIELDS, "directory listing")
    for key in ("page", "page_size"):
        _positive(value[key], f"directory listing {key}")
    _positive(value["total"], "directory listing total", allow_zero=True)
    if type(value["has_more"]) is not bool or not isinstance(value["nodes"], list):
        raise BasicMemoryProtocolError("directory listing pagination or nodes have invalid types")
    records = []
    for node in value["nodes"]:
        node = _object(node, NODE_FIELDS, NODE_FIELDS, "directory node")
        if node["type"] == "directory":
            if node["file_path"] is not None or node["external_id"] is not None:
                raise BasicMemoryProtocolError("directory node carries an unreviewed file identity")
            continue
        if node["type"] != "file" or node["children"] != []:
            raise BasicMemoryProtocolError("directory node type or children do not match the reviewed shape")
        if node["checksum"] is not None:
            raise BasicMemoryProtocolError(
                "exact v1.1 optimized directory results do not carry a revision checksum"
            )
        records.append(_record(project, node["title"], node["file_path"], node["external_id"], None))
    return records


def _search(payload: Any, project: str, project_external_id: str) -> list[Dict[str, Any]]:
    value = _object(payload, SEARCH_REQUIRED, SEARCH_FIELDS, "search result")
    for key in ("current_page", "page_size"):
        _positive(value[key], f"search {key}")
    _positive(value["total"], "search total", allow_zero=True)
    if type(value["total_is_exact"]) is not bool or type(value["has_more"]) is not bool:
        raise BasicMemoryProtocolError("search pagination flags must be Boolean")
    if not isinstance(value["results"], list):
        raise BasicMemoryProtocolError("search results must be a list")
    records = []
    for row in value["results"]:
        row = _object(
            row,
            {"title", "type", "score", "external_id", "file_path", "project_external_id"},
            ROW_FIELDS,
            "search row",
        )
        if row["type"] != "entity":
            raise BasicMemoryProtocolError("only note/entity rows fit the confined record contract")
        if row["project_external_id"] != project_external_id:
            raise BasicMemoryProtocolError("search row belongs to another project external ID")
        if "project" in row and row["project"] != project:
            raise BasicMemoryProtocolError("search row names another project")
        if (
            not isinstance(row["score"], (int, float))
            or isinstance(row["score"], bool)
            or not math.isfinite(row["score"])
        ):
            raise BasicMemoryProtocolError("search score must be numeric")
        if "metadata" in row:
            metadata = _object(row["metadata"], set(), {"note_type"}, "search metadata")
            if "note_type" in metadata and not isinstance(metadata["note_type"], str):
                raise BasicMemoryProtocolError("search note_type metadata must be text")
        if any(key in row for key in ("observation_id", "relation_id", "from_entity", "to_entity", "relation_type", "category", "fields")):
            raise BasicMemoryProtocolError("search row contains an unmapped graph or projection field")
        records.append(_record(project, row["title"], row["file_path"], row["external_id"], row.get("content")))
    return records


def normalize_call_response(
    tool: str,
    arguments: Mapping[str, Any],
    request_id: int,
    frame: bytes,
    project: str,
    project_external_id: str,
) -> Dict[str, Any]:
    checked = _validate_call(tool, arguments, project)
    _positive(request_id, "request id")
    raw = _payload(_read_frame(frame), request_id)
    if tool == "bm_list" or (tool == "bm_find" and checked.get("filters") is None):
        records = _listing(raw, project)
    else:
        records = _search(raw, project, project_external_id)
    return {
        "schema_version": 1,
        "tool": tool,
        "project": project,
        "project_external_id": project_external_id,
        "records": records,
    }


class BasicMemoryMCPTransport:
    """Serialize calls through an injected one-frame exchange."""

    def __init__(self, project: str, project_external_id: str, exchange: Exchange) -> None:
        if not isinstance(project, str) or not project:
            raise ValueError("project must be non-empty text")
        if not isinstance(project_external_id, str) or not project_external_id:
            raise ValueError("project_external_id must be non-empty text")
        if not callable(exchange):
            raise TypeError("exchange must be callable")
        self.project = project
        self.project_external_id = project_external_id
        self.exchange = exchange
        self._request_id = 0
        self._lock = threading.Lock()

    def __call__(self, tool: str, arguments: Mapping[str, Any]) -> Dict[str, Any]:
        with self._lock:
            self._request_id += 1
            request_id = self._request_id
            frame = build_call_frame(tool, arguments, request_id, self.project)
            try:
                response = self.exchange(frame)
            except Exception as error:
                raise BasicMemoryTransportError("exchange failed; no result is available") from error
            return normalize_call_response(
                tool, arguments, request_id, response, self.project, self.project_external_id
            )
