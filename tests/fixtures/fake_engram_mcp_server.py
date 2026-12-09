"""Repository-authored fake used only to exercise the process lifecycle."""

import json
import os
import sys
import time


def emit(value):
    # mcp-go writes JSON bytes plus LF directly to os.Stdout. Avoid Python's
    # Windows text-mode CRLF translation so this fixture models that boundary.
    os.write(1, json.dumps(value, separators=(",", ":")).encode() + b"\n")


mode = sys.argv[1]
marker = sys.argv[2] if len(sys.argv) > 2 else ""
initialize = json.loads(sys.stdin.readline())
if mode == "init-timeout":
    time.sleep(30)
    raise SystemExit
result = {
    "protocolVersion": initialize["params"]["protocolVersion"],
    "capabilities": {"tools": {"listChanged": True}},
    "serverInfo": {"name": "engram", "version": "3.7.2"},
    "instructions": "constructed fixture; not Engram runtime output",
}
if mode == "wrong-init":
    result["serverInfo"]["name"] = "not-engram"
emit({"jsonrpc": "2.0", "id": initialize["id"], "result": result})
json.loads(sys.stdin.readline())
if mode == "stderr":
    os.write(2, b"x" * 70000)
for line in sys.stdin:
    request = json.loads(line)
    if request.get("method") == "notifications/cancelled":
        if marker:
            with open(marker, "w", encoding="utf-8") as handle:
                handle.write(str(request["params"]["requestId"]))
        continue
    if mode == "tool-timeout":
        continue
    if mode == "fixture":
        with open(marker, "rb") as handle:
            response = json.loads(handle.read())
        response["id"] = request["id"]
        emit(response)
        continue
    if mode == "wrong-id":
        request["id"] += 1
    emit({"jsonrpc": "2.0", "id": request["id"], "result": {"content": [{"type": "text", "text": "constructed"}]}})
