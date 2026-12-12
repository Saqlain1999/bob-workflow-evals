"""Fail-closed project boundary for a future Basic Memory v1.1 read adapter.

This module does not start Basic Memory or speak MCP.  It accepts an injected
transport whose output has already been normalized to the small contract below.
That separation is deliberate: a future source-pinned MCP normalizer must prove
that it maps every identity-bearing backend field before this policy can be used
with a process.
"""

from __future__ import annotations

from pathlib import PurePosixPath
import re
from typing import Any, Callable, Dict, List, Mapping


PROJECT = re.compile(r"[A-Za-z0-9][A-Za-z0-9._-]{0,127}\Z")
Transport = Callable[[str, Mapping[str, Any]], Mapping[str, Any]]

ALLOWED_ARGUMENTS = {
    "bm_read": {
        "identifier", "section", "start_line", "end_line", "max_tokens",
        "include_frontmatter", "include_content", "output_format", "project",
    },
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
RECORD_FIELDS = {
    "project", "title", "path", "external_id", "body", "authored_relation_labels",
}


class ConfinementError(RuntimeError):
    """The request or result crossed the reviewed confinement boundary."""


class BackendUnavailable(ConfinementError):
    """The normalized transport did not establish a usable result."""


def _project(value: Any) -> str:
    if not isinstance(value, str) or not PROJECT.fullmatch(value):
        raise ConfinementError("project must be one unqualified project identifier")
    return value


def _relative(
    label: str,
    value: Any,
    *,
    root_allowed: bool = False,
    allowed_roots: frozenset[str] = frozenset(),
) -> str:
    if not isinstance(value, str) or not value:
        raise ConfinementError(f"{label} must be non-empty text")
    if value == "/" and root_allowed:
        return value
    if value.startswith(("/", "\\")) or "://" in value or "\\" in value:
        raise ConfinementError(f"{label} must be an unqualified project-relative value")
    parts = PurePosixPath(value).parts
    if not parts or any(part in {"", ".", ".."} for part in parts):
        raise ConfinementError(f"{label} must stay inside the bound project")
    if len(parts) > 1 and parts[0] not in allowed_roots:
        raise ConfinementError(f"{label} does not start in a reviewed project-local root")
    return value


class BasicMemoryConfinement:
    """Allow four read tools for exactly one project and validate normalized output.

    The transport result must contain exactly ``schema_version``, ``tool``,
    ``project``, ``project_external_id`` and ``records``.  Every record carries
    the same project identity and only the reviewed record fields.  Unknown
    fields fail closed so a backend graph or workspace identity cannot silently
    enter the result.
    """

    def __init__(
        self,
        project: str,
        project_external_id: str,
        allowed_roots: frozenset[str],
        transport: Transport,
    ) -> None:
        self.project = _project(project)
        if not isinstance(project_external_id, str) or not project_external_id:
            raise ValueError("project_external_id must be non-empty text")
        self.project_external_id = project_external_id
        if not isinstance(allowed_roots, frozenset) or not allowed_roots:
            raise ValueError("allowed_roots must be a non-empty frozen set")
        if any(not PROJECT.fullmatch(item) for item in allowed_roots):
            raise ValueError("each allowed root must be an unqualified identifier")
        self.allowed_roots = allowed_roots
        self.transport = transport

    def call(self, tool: str, arguments: Mapping[str, Any]) -> Dict[str, Any]:
        allowed = ALLOWED_ARGUMENTS.get(tool)
        if allowed is None:
            raise ConfinementError(f"tool {tool!r} is not in the confined read allowlist")
        if not isinstance(arguments, Mapping):
            raise ConfinementError("arguments must be an object")
        unknown = set(arguments) - allowed
        if unknown:
            raise ConfinementError(f"unreviewed arguments: {sorted(unknown)!r}")
        if arguments.get("project") != self.project:
            raise ConfinementError("every call must explicitly name the bound project")

        checked: Dict[str, Any] = dict(arguments)
        if tool == "bm_read":
            checked["identifier"] = _relative(
                "identifier", checked.get("identifier"), allowed_roots=self.allowed_roots
            )
        elif tool in {"bm_list", "bm_find"}:
            checked["path"] = _relative(
                "path",
                checked.get("path", "/"),
                root_allowed=True,
                allowed_roots=self.allowed_roots,
            )
        elif tool == "bm_search":
            for key in ("identifier", "path"):
                if checked.get(key) is not None:
                    checked[key] = _relative(
                        key, checked[key], allowed_roots=self.allowed_roots
                    )
            query = checked.get("query")
            if isinstance(query, str) and query.startswith("memory://"):
                raise ConfinementError("memory URLs are outside the confined search contract")

        try:
            response = self.transport(tool, checked)
        except Exception as error:
            raise BackendUnavailable("transport failed; no confined result is available") from error
        return self._validate_response(tool, response)

    def _validate_response(self, tool: str, response: Mapping[str, Any]) -> Dict[str, Any]:
        if not isinstance(response, Mapping):
            raise BackendUnavailable("normalized response must be an object")
        expected = {"schema_version", "tool", "project", "project_external_id", "records"}
        if set(response) != expected:
            raise ConfinementError("normalized response has an unreviewed shape")
        if response["schema_version"] != 1 or response["tool"] != tool:
            raise ConfinementError("normalized response is not bound to this call")
        if response["project"] != self.project:
            raise ConfinementError("response names a different project")
        if response["project_external_id"] != self.project_external_id:
            raise ConfinementError("response names a different project external ID")
        records = response["records"]
        if not isinstance(records, list):
            raise ConfinementError("records must be a list")

        checked_records: List[Dict[str, Any]] = []
        for record in records:
            if not isinstance(record, Mapping) or set(record) != RECORD_FIELDS:
                raise ConfinementError("record has an unreviewed identity or graph field")
            if record["project"] != self.project:
                raise ConfinementError("record belongs to a different project")
            for key in ("title", "external_id"):
                if not isinstance(record[key], str) or not record[key]:
                    raise ConfinementError(f"record {key} must be non-empty text")
            _relative("record path", record["path"], allowed_roots=self.allowed_roots)
            if record["body"] is not None and not isinstance(record["body"], str):
                raise ConfinementError("record body must be text or null")
            labels = record["authored_relation_labels"]
            if not isinstance(labels, list) or not all(isinstance(item, str) for item in labels):
                raise ConfinementError("authored relation labels must be a text list")
            checked_records.append(dict(record))

        return {
            "schema_version": 1,
            "tool": tool,
            "project": self.project,
            "project_external_id": self.project_external_id,
            "records": checked_records,
        }
