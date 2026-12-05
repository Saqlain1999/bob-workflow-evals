"""Fail-closed policy core for a future Engram project-memory adapter.

This module does not start Engram, speak MCP, or perform network I/O. A caller
must provide a reviewed transport that normalizes tool results to the small
contract documented by :class:`EngramAdapterPolicy`.
"""

from __future__ import annotations

from contextlib import contextmanager
import hashlib
import json
import os
from pathlib import Path
import re
from typing import Any, Callable, Dict, Iterator, Mapping, Optional


ADAPTER_ID = "bob-engram-project-memory-policy-v1"
IDENTIFIER = re.compile(r"[A-Za-z0-9][A-Za-z0-9._-]{0,127}\Z")
SHA256 = re.compile(r"[0-9a-f]{64}\Z")


class AdapterError(RuntimeError):
    """Base class for fail-closed adapter outcomes."""


class BackendUnavailable(AdapterError):
    """The transport could not establish a truthful backend result."""


class RevisionConflict(AdapterError):
    """The caller or backend state is not the revision the adapter reviewed."""


class RecoveryRequired(AdapterError):
    """A prior write may have reached the backend and must be reconciled."""


class AdapterBusy(AdapterError):
    """Another adapter operation holds the project-local lock."""


Transport = Callable[[str, Mapping[str, Any]], Mapping[str, Any]]


def _strict_object(pairs: list[tuple[str, Any]]) -> Dict[str, Any]:
    result: Dict[str, Any] = {}
    for key, value in pairs:
        if key in result:
            raise ValueError(f"duplicate JSON field: {key}")
        result[key] = value
    return result


def _canonical(value: Mapping[str, Any]) -> str:
    return json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":"))


def _digest_text(value: str) -> str:
    return hashlib.sha256(value.encode("utf-8")).hexdigest()


def _identifier(label: str, value: str) -> str:
    if not isinstance(value, str) or not IDENTIFIER.fullmatch(value):
        raise ValueError(f"{label} must match {IDENTIFIER.pattern}")
    return value


def _source_digest(value: str) -> str:
    if not isinstance(value, str) or not SHA256.fullmatch(value):
        raise ValueError("source_sha256 must be a lowercase SHA-256")
    return value


class EngramAdapterPolicy:
    """Project-local policy and recovery state around normalized Engram calls.

    The injected transport accepts a tool name and arguments. ``mem_save`` and
    ``mem_update`` must return ``{"observation_id": positive-int}``.
    ``mem_get_observation`` must return ``{"content": exact-string}``.
    A transport exception is an uncertain backend outcome: the adapter never
    retries it automatically.
    """

    def __init__(self, state_directory: Path, transport: Transport) -> None:
        self.directory = Path(state_directory)
        self.state_path = self.directory / "state.json"
        self.lock_path = self.directory / "operation.lock"
        self.transport = transport

    @contextmanager
    def _locked(self) -> Iterator[None]:
        self.directory.mkdir(parents=True, exist_ok=True)
        try:
            descriptor = os.open(self.lock_path, os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o600)
        except FileExistsError as error:
            raise AdapterBusy("adapter lock already exists; inspect before removal") from error
        try:
            os.write(descriptor, f"pid={os.getpid()}\n".encode("ascii"))
            os.close(descriptor)
            yield
        finally:
            try:
                self.lock_path.unlink()
            except FileNotFoundError:
                pass

    @staticmethod
    def _empty_state() -> Dict[str, Any]:
        return {"schema_version": 1, "pending": None, "records": {}}

    def _load(self) -> Dict[str, Any]:
        if not self.state_path.exists():
            return self._empty_state()
        try:
            state = json.loads(
                self.state_path.read_text(encoding="utf-8"),
                object_pairs_hook=_strict_object,
            )
        except (OSError, UnicodeError, json.JSONDecodeError, ValueError) as error:
            raise RecoveryRequired("adapter state is unreadable; do not infer backend state") from error
        if not isinstance(state, dict) or set(state) != {"schema_version", "pending", "records"}:
            raise RecoveryRequired("adapter state has an unreviewed shape")
        if state["schema_version"] != 1 or not isinstance(state["records"], dict):
            raise RecoveryRequired("adapter state has an unsupported version")
        if state["pending"] is not None:
            raise RecoveryRequired("an earlier backend write has an unresolved outcome")
        return state

    def _write(self, state: Mapping[str, Any]) -> None:
        payload = json.dumps(state, indent=2, ensure_ascii=False, sort_keys=True) + "\n"
        temporary = self.directory / "state.json.tmp"
        with temporary.open("w", encoding="utf-8", newline="\n") as stream:
            stream.write(payload)
            stream.flush()
            os.fsync(stream.fileno())
        os.replace(temporary, self.state_path)

    @staticmethod
    def _record_key(project: str, key: str) -> str:
        return f"{_identifier('project', project)}:{_identifier('key', key)}"

    @staticmethod
    def _content(
        project: str,
        key: str,
        value: str,
        source_sha256: str,
        revision: int,
        trust: str,
    ) -> str:
        return _canonical({
            "adapter_id": ADAPTER_ID,
            "key": key,
            "project": project,
            "revision": revision,
            "source_sha256": source_sha256,
            "trust": trust,
            "value": value,
        })

    def _call(self, tool: str, arguments: Mapping[str, Any]) -> Mapping[str, Any]:
        try:
            result = self.transport(tool, arguments)
        except Exception as error:
            raise BackendUnavailable(f"{tool} outcome is unknown; do not retry automatically") from error
        if not isinstance(result, Mapping):
            raise BackendUnavailable(f"{tool} returned an unreviewed result shape")
        return result

    def put(
        self,
        project: str,
        key: str,
        value: str,
        source_sha256: str,
        *,
        expected_revision: Optional[int],
        scope: str = "project",
        trust: str = "untrusted_data",
    ) -> Dict[str, Any]:
        """Save or update one logical record after a local revision assertion."""

        record_key = self._record_key(project, key)
        source_sha256 = _source_digest(source_sha256)
        if scope not in {"project", "global"}:
            raise ValueError("scope must be project or global")
        if trust not in {"untrusted_data", "sanitized_summary"}:
            raise ValueError("trust must be untrusted_data or sanitized_summary")
        if not isinstance(value, str) or not value:
            raise ValueError("value must be non-empty text")

        with self._locked():
            state = self._load()
            previous = state["records"].get(record_key)
            current_revision = 0 if previous is None else previous["revision"]
            if expected_revision != current_revision:
                raise RevisionConflict(
                    f"expected revision {expected_revision!r}; current revision is {current_revision}"
                )

            if previous is not None:
                observed = self._call("mem_get_observation", {"id": previous["observation_id"]})
                observed_content = observed.get("content")
                if not isinstance(observed_content, str):
                    raise BackendUnavailable("mem_get_observation did not return exact content")
                if _digest_text(observed_content) != previous["backend_content_sha256"]:
                    raise RevisionConflict("backend content changed outside the reviewed adapter state")

            revision = current_revision + 1
            content = self._content(project, key, value, source_sha256, revision, trust)
            state["pending"] = {
                "content_sha256": _digest_text(content),
                "key": record_key,
                "revision": revision,
                "tool": "mem_save" if previous is None else "mem_update",
            }
            self._write(state)

            if previous is None:
                arguments: Dict[str, Any] = {
                    "capture_prompt": False,
                    "content": content,
                    "project": project,
                    "scope": scope,
                    "title": key,
                    "topic_key": f"bob-memory/{key}",
                    "type": "decision",
                }
                result = self._call("mem_save", arguments)
            else:
                arguments = {
                    "content": content,
                    "expected_project": project,
                    "id": previous["observation_id"],
                    "scope": scope,
                    "title": key,
                    "topic_key": f"bob-memory/{key}",
                    "type": "decision",
                }
                result = self._call("mem_update", arguments)

            observation_id = result.get("observation_id")
            if not isinstance(observation_id, int) or isinstance(observation_id, bool) or observation_id <= 0:
                raise RecoveryRequired("backend acknowledgement lacks a positive observation_id")
            if previous is not None and observation_id != previous["observation_id"]:
                raise RecoveryRequired("backend update changed observation identity")

            state["records"][record_key] = {
                "backend_content_sha256": _digest_text(content),
                "key": key,
                "observation_id": observation_id,
                "project": project,
                "revision": revision,
                "source_sha256": source_sha256,
            }
            state["pending"] = None
            self._write(state)
            return {
                "observation_id": observation_id,
                "project": project,
                "key": key,
                "revision": revision,
                "source_sha256": source_sha256,
                "status": "current",
                "trust": trust,
                "value": value,
            }

    def recall(
        self,
        project: str,
        key: str,
        *,
        current_source_sha256: Optional[str] = None,
    ) -> Dict[str, Any]:
        """Read one adapter-owned observation and report current/stale status."""

        record_key = self._record_key(project, key)
        if current_source_sha256 is not None:
            current_source_sha256 = _source_digest(current_source_sha256)
        with self._locked():
            state = self._load()
            record = state["records"].get(record_key)
            if record is None:
                return {"status": "missing", "repository_evidence": f"projects/{project}/EVIDENCE.md"}
            try:
                observed = self._call("mem_get_observation", {"id": record["observation_id"]})
            except BackendUnavailable as error:
                return {
                    "status": "unavailable",
                    "reason": str(error),
                    "repository_evidence": f"projects/{project}/EVIDENCE.md",
                }
            content = observed.get("content")
            if not isinstance(content, str):
                raise BackendUnavailable("mem_get_observation did not return exact content")
            if _digest_text(content) != record["backend_content_sha256"]:
                raise RevisionConflict("backend content changed outside the reviewed adapter state")
            try:
                envelope = json.loads(content, object_pairs_hook=_strict_object)
            except (json.JSONDecodeError, ValueError) as error:
                raise RevisionConflict("backend content is not the adapter envelope") from error
            result = dict(envelope)
            result["observation_id"] = record["observation_id"]
            result["status"] = "current"
            if current_source_sha256 is not None and current_source_sha256 != record["source_sha256"]:
                result["status"] = "stale"
                result["current_source_sha256"] = current_source_sha256
                result["recorded_source_sha256"] = record["source_sha256"]
            return result

    def promote(
        self,
        project: str,
        key: str,
        sanitized_summary: str,
        source_sha256: str,
        *,
        expected_revision: Optional[int],
        confirmed: bool,
    ) -> Dict[str, Any]:
        """Write only an explicitly confirmed sanitized summary to global scope."""

        _identifier("source project", project)
        if not confirmed:
            raise ValueError("promotion requires explicit confirmation")
        if not isinstance(sanitized_summary, str) or not sanitized_summary.strip():
            raise ValueError("sanitized_summary must be non-empty text")
        source = self.recall(project, key, current_source_sha256=source_sha256)
        if source["status"] != "current":
            raise RevisionConflict("promotion source must exist and be current")
        return self.put(
            "shared-lessons",
            key,
            sanitized_summary,
            source_sha256,
            expected_revision=expected_revision,
            scope="global",
            trust="sanitized_summary",
        )
