"""Bounded stdio process exchange for the reviewed Engram v3.7.2 MCP server.

The class in this module owns one subprocess and performs the MCP initialize /
initialized handshake before accepting the newline-delimited frames produced by
``engram_mcp_transport``.  It does not choose, download, or verify an Engram
binary and it does not register an adapter with the runtime qualification
protocol.
"""

from __future__ import annotations

import json
import os
import queue
import subprocess
import threading
from pathlib import Path
from typing import Any, Mapping, Optional, Sequence


ENGRAM_SOURCE_COMMIT = "c6ba9e3c0e98ffa0d5591481d8670a575e7b70b0"
MCP_GO_SOURCE_COMMIT = "0510f0cd95df11a8f96c49849d96bcf69a3b3464"
PROTOCOL_VERSION = "2025-03-26"
CLIENT_NAME = "bob-workflow-evals-engram-adapter"
CLIENT_VERSION = "offline-process-contract-v1"
MAX_FRAME_BYTES = 1024 * 1024
MAX_STDERR_BYTES = 64 * 1024


class MCPProcessError(RuntimeError):
    """The child-process lifecycle cannot establish a trustworthy result."""


class MCPProcessProtocolError(MCPProcessError):
    """Initialization or line framing differs from the reviewed source."""


class MCPProcessTimeout(MCPProcessError):
    """A written request has an uncertain outcome and must not be retried."""


def _strict_object(pairs: list[tuple[str, Any]]) -> dict[str, Any]:
    result: dict[str, Any] = {}
    for key, value in pairs:
        if key in result:
            raise ValueError(f"duplicate JSON field: {key}")
        result[key] = value
    return result


def _strict_json(frame: bytes, label: str) -> Mapping[str, Any]:
    if not isinstance(frame, bytes) or not frame.endswith(b"\n"):
        raise MCPProcessProtocolError(f"{label} is not one LF-terminated frame")
    body = frame[:-1]
    if not body or len(frame) > MAX_FRAME_BYTES or b"\n" in body or b"\r" in body:
        raise MCPProcessProtocolError(f"{label} violates the reviewed line boundary")
    try:
        value = json.loads(
            body.decode("utf-8"),
            object_pairs_hook=_strict_object,
            parse_constant=lambda token: (_ for _ in ()).throw(ValueError(token)),
        )
    except (UnicodeDecodeError, json.JSONDecodeError, ValueError) as error:
        raise MCPProcessProtocolError(f"{label} is not strict UTF-8 JSON") from error
    if not isinstance(value, dict):
        raise MCPProcessProtocolError(f"{label} root is not an object")
    return value


class EngramMCPProcessExchange:
    """Single-process, serialized MCP stdio exchange with fail-closed teardown."""

    def __init__(
        self,
        executable: Path,
        arguments: Sequence[str],
        *,
        cwd: Path,
        environment: Mapping[str, str],
        expected_server_version: str,
        request_timeout: float = 5.0,
        shutdown_timeout: float = 2.0,
    ) -> None:
        executable = Path(executable)
        cwd = Path(cwd)
        if not executable.is_absolute() or not cwd.is_absolute():
            raise ValueError("executable and cwd must be absolute")
        if not cwd.is_dir():
            raise ValueError("cwd must be an existing directory")
        if not isinstance(arguments, Sequence) or isinstance(arguments, (str, bytes)):
            raise TypeError("arguments must be a sequence of strings")
        if any(not isinstance(value, str) or "\x00" in value for value in arguments):
            raise ValueError("arguments must be NUL-free strings")
        if not isinstance(environment, Mapping) or any(
            not isinstance(key, str)
            or not key
            or "=" in key
            or "\x00" in key
            or not isinstance(value, str)
            or "\x00" in value
            for key, value in environment.items()
        ):
            raise ValueError("environment must contain explicit NUL-free text entries")
        if request_timeout <= 0 or shutdown_timeout <= 0:
            raise ValueError("timeouts must be positive")
        if not isinstance(expected_server_version, str) or not expected_server_version:
            raise ValueError("expected_server_version must be non-empty text")
        self._command = (str(executable), *tuple(arguments))
        self._cwd = str(cwd)
        self._environment = dict(environment)
        self._request_timeout = float(request_timeout)
        self._shutdown_timeout = float(shutdown_timeout)
        self._expected_server_version = expected_server_version
        self._process: Optional[subprocess.Popen[bytes]] = None
        self._stdout: queue.Queue[object] = queue.Queue()
        self._stderr_bytes = 0
        self._stderr_overflow = False
        self._stderr_lock = threading.Lock()
        self._lock = threading.Lock()
        self._poisoned = False

    @property
    def diagnostics(self) -> Mapping[str, Any]:
        with self._stderr_lock:
            return {
                "stderr_bytes_observed": self._stderr_bytes,
                "stderr_limit_exceeded": self._stderr_overflow,
            }

    def start(self) -> None:
        with self._lock:
            if self._process is not None:
                raise MCPProcessError("process exchange is already started")
            try:
                process = subprocess.Popen(
                    self._command,
                    cwd=self._cwd,
                    env=self._environment,
                    stdin=subprocess.PIPE,
                    stdout=subprocess.PIPE,
                    stderr=subprocess.PIPE,
                    shell=False,
                    bufsize=0,
                )
            except OSError as error:
                raise MCPProcessError("reviewed MCP process could not be started") from error
            self._process = process
            assert process.stdout is not None and process.stderr is not None
            threading.Thread(target=self._read_stdout, daemon=True).start()
            threading.Thread(target=self._drain_stderr, daemon=True).start()
            initialize = {
                "jsonrpc": "2.0",
                "id": 0,
                "method": "initialize",
                "params": {
                    "protocolVersion": PROTOCOL_VERSION,
                    "capabilities": {},
                    "clientInfo": {"name": CLIENT_NAME, "version": CLIENT_VERSION},
                },
            }
            try:
                self._write(self._encode(initialize), uncertain=False)
                response = self._receive(self._request_timeout, uncertain=False)
                self._validate_initialize(response)
                initialized = {
                    "jsonrpc": "2.0",
                    "method": "notifications/initialized",
                    "params": {},
                }
                self._write(self._encode(initialized), uncertain=False)
            except Exception:
                self._poisoned = True
                self._stop_locked()
                raise

    def _encode(self, value: Mapping[str, Any]) -> bytes:
        return json.dumps(value, ensure_ascii=False, separators=(",", ":")).encode("utf-8") + b"\n"

    def _read_stdout(self) -> None:
        assert self._process is not None and self._process.stdout is not None
        stream = self._process.stdout
        try:
            while True:
                line = stream.readline(MAX_FRAME_BYTES + 1)
                if not line:
                    self._stdout.put(EOFError())
                    return
                if len(line) > MAX_FRAME_BYTES or not line.endswith(b"\n"):
                    self._stdout.put(MCPProcessProtocolError("stdout frame exceeds the reviewed boundary"))
                    return
                self._stdout.put(line)
        except (OSError, ValueError) as error:
            self._stdout.put(error)

    def _drain_stderr(self) -> None:
        assert self._process is not None and self._process.stderr is not None
        stream = self._process.stderr
        try:
            while True:
                chunk = stream.read(4096)
                if not chunk:
                    return
                with self._stderr_lock:
                    self._stderr_bytes += len(chunk)
                    if self._stderr_bytes > MAX_STDERR_BYTES:
                        self._stderr_overflow = True
        except (OSError, ValueError):
            return

    def _write(self, frame: bytes, *, uncertain: bool) -> None:
        process = self._process
        if process is None or process.stdin is None or process.poll() is not None:
            self._poisoned = True
            raise MCPProcessError("MCP process is not available")
        try:
            process.stdin.write(frame)
            process.stdin.flush()
        except (BrokenPipeError, OSError, ValueError) as error:
            self._poisoned = True
            message = "MCP mutation outcome is unknown; do not retry automatically" if uncertain else "MCP lifecycle write failed"
            raise MCPProcessError(message) from error

    def _receive(self, timeout: float, *, uncertain: bool) -> bytes:
        try:
            value = self._stdout.get(timeout=timeout)
        except queue.Empty as error:
            self._poisoned = True
            message = "MCP mutation timed out after write; outcome unknown; do not retry automatically" if uncertain else "MCP initialization timed out"
            raise MCPProcessTimeout(message) from error
        if isinstance(value, bytes):
            return value
        self._poisoned = True
        message = "MCP process ended after request write; outcome unknown; do not retry automatically" if uncertain else "MCP process ended during initialization"
        cause = value if isinstance(value, BaseException) else None
        raise MCPProcessError(message) from cause

    def _validate_initialize(self, frame: bytes) -> None:
        response = _strict_json(frame, "initialize response")
        if set(response) != {"jsonrpc", "id", "result"} or response.get("jsonrpc") != "2.0" or response.get("id") != 0:
            raise MCPProcessProtocolError("initialize response identity does not match")
        result = response["result"]
        if not isinstance(result, dict) or set(result) != {"protocolVersion", "capabilities", "serverInfo", "instructions"}:
            raise MCPProcessProtocolError("initialize result shape is not the reviewed Engram shape")
        if result["protocolVersion"] != PROTOCOL_VERSION:
            raise MCPProcessProtocolError("server selected an unreviewed MCP protocol version")
        if result["capabilities"] != {"tools": {"listChanged": True}}:
            raise MCPProcessProtocolError("server capabilities do not match reviewed Engram configuration")
        info = result["serverInfo"]
        if not isinstance(info, dict) or info != {"name": "engram", "version": self._expected_server_version}:
            raise MCPProcessProtocolError("server identity does not match reviewed Engram")
        if not isinstance(result["instructions"], str) or not result["instructions"]:
            raise MCPProcessProtocolError("Engram initialization instructions are missing")

    def __call__(self, frame: bytes) -> bytes:
        request = _strict_json(frame, "tool request")
        if set(request) != {"jsonrpc", "id", "method", "params"} or request.get("method") != "tools/call":
            raise MCPProcessProtocolError("process exchange accepts only reviewed tools/call requests")
        request_id = request.get("id")
        if type(request_id) is not int or request_id <= 0:
            raise MCPProcessProtocolError("tool request id must follow initialization")
        with self._lock:
            if self._process is None or self._poisoned:
                raise MCPProcessError("process exchange is not usable")
            self._write(frame, uncertain=True)
            try:
                response = self._receive(self._request_timeout, uncertain=True)
                parsed = _strict_json(response, "tool response")
                if (
                    set(parsed) not in ({"jsonrpc", "id", "result"}, {"jsonrpc", "id", "error"})
                    or parsed.get("jsonrpc") != "2.0"
                    or type(parsed.get("id")) is not int
                    or parsed.get("id") != request_id
                ):
                    raise MCPProcessProtocolError(
                        "tool response identity does not match the written request"
                    )
                return response
            except MCPProcessTimeout:
                cancellation = {
                    "jsonrpc": "2.0",
                    "method": "notifications/cancelled",
                    "params": {"requestId": request_id, "reason": "bounded client timeout"},
                }
                try:
                    self._write(self._encode(cancellation), uncertain=True)
                except MCPProcessError:
                    pass
                self._stop_locked()
                raise
            except MCPProcessError:
                self._poisoned = True
                self._stop_locked()
                raise

    def _stop_locked(self) -> None:
        process = self._process
        if process is None:
            return
        if process.stdin is not None and not process.stdin.closed:
            try:
                process.stdin.close()
            except OSError:
                pass
        try:
            process.wait(timeout=self._shutdown_timeout)
        except subprocess.TimeoutExpired:
            process.terminate()
            try:
                process.wait(timeout=self._shutdown_timeout)
            except subprocess.TimeoutExpired:
                process.kill()
                process.wait(timeout=self._shutdown_timeout)
        for stream in (process.stdout, process.stderr):
            if stream is not None and not stream.closed:
                stream.close()

    def close(self) -> None:
        with self._lock:
            self._poisoned = True
            self._stop_locked()

    def __enter__(self) -> "EngramMCPProcessExchange":
        self.start()
        return self

    def __exit__(self, _type: object, _value: object, _traceback: object) -> None:
        self.close()
