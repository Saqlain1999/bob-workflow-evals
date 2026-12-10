# Engram project-memory adapter policy slice

Status: **offline policy, response normalizer, constructed-fake process
exchange, and non-executing artifact staging; Engram runtime unqualified**.

This bounded slice implements the policy core needed to close four source-known
Engram v3.7.2 gaps without starting Engram or claiming MCP/Bob compatibility.
[`engram_adapter_policy.py`](../../scripts/engram_adapter_policy.py) owns only
project-local policy state. The adjacent
[`engram_mcp_transport.py`](../../scripts/engram_mcp_transport.py) constructs and
normalizes one source-reviewed newline-delimited `tools/call` frame through an
injected byte exchange. The adjacent
[`engram_mcp_process.py`](../../scripts/engram_mcp_process.py) supplies a bounded
stdio lifecycle, but its executable tests launch only a repository-authored fake
server, never Engram. The adjacent
[`engram_artifact_gate.py`](../../scripts/engram_artifact_gate.py) verifies and
stages exact local release bytes without starting the staged executable.

## Reviewed basis and decision

- Engram tag `v3.7.2`, commit
  `c6ba9e3c0e98ffa0d5591481d8670a575e7b70b0`, committed and released
  14 November 2026 (UTC), MIT;
- reviewed source paths: `internal/mcp/mcp.go`,
  `internal/mcp/testdata/tool-contract-v1.json`,
  `docs/contracts/agent-contract-v1.json`, and `LICENSE`;
- exact Engram `go.mod` selects `github.com/mark3labs/mcp-go v0.44.0`.
  The reviewed SDK tag resolves to commit
  `0510f0cd95df11a8f96c49849d96bcf69a3b3464`, tagged 15 February
  2026 (UTC), MIT. Review covered `server/stdio.go`, `mcp/tools.go`,
  `mcp/types.go`, and `LICENSE`. The process slice additionally reviews the
  initialize handler and stdio EOF/cancellation paths in those same exact files;
- native alternative: direct v3.7.2 `mem_save`, `mem_update`,
  `mem_get_observation`, and global scope without adapter policy. It does not
  provide an accepted expected-revision write precondition, sanitized-promotion
  boundary, source-freshness decision, or repository-evidence outage result;
- decision: **build the bounded offline policy core; defer the transport and
  runtime registration**. The user benefit is an inspectable fail-closed
  contract for the four missing behaviors. The observable acceptance boundary
  is the fake-transport suite below plus a later exact v3.7.2 same-contract
  trial; offline success alone does not clear a profile status.

## Purpose and activation

Activate the policy only for the public `bob-project-memory-v1` contract, an
explicit project and key, a constructed-data workspace, and a transport that
normalizes the exact reviewed Engram tool calls. Do not activate it for passive
transcript capture, private repositories, arbitrary stored instructions, global
Bob configuration, non-interactive Bob, or another backend/version.

The policy covers:

- explicit, confirmed promotion of only the supplied sanitized summary to
  Engram global scope;
- a lowercase source SHA-256 in every adapter envelope and a `current`/`stale`
  recall decision;
- expected local revision plus a pre-update exact-content digest check, so stale
  or out-of-band writes fail before `mem_update`;
- an honest `unavailable` recall with the repository evidence path when the
  backend result cannot be established;
- a durable `pending` marker before every backend mutation. An exception,
  missing acknowledgement, changed observation ID, or interruption stops later
  writes until a human reconciles backend and adapter state.

## Input/output and transport contract

Identifiers are limited to 1–128 ASCII letters, digits, dots, underscores, or
hyphens and cannot begin with punctuation. Source identity is exactly one
lowercase SHA-256. `put` requires an expected revision, non-empty value, source
digest, and explicit project/key. `promote` additionally requires explicit
confirmation and receives only the caller-authored sanitized summary.

The policy transport accepts `(tool_name, arguments)` and returns a mapping:

- `mem_save` and `mem_update`: `{"observation_id": <positive integer>}`;
- `mem_get_observation`: `{"content": <exact adapter envelope string>}`.

The offline normalizer now implements the smaller boundary for exactly these
three call shapes. It emits strict JSON-RPC 2.0 `tools/call` bytes with one LF
terminator, serializes request IDs, accepts one bounded UTF-8 response line,
rejects duplicate or unknown fields, binds the response ID to its request, and
requires one text content block. It then validates the exact v3.7.2 JSON text
envelopes. Save requires a positive ID and rejects pending conflict judgment or
incomplete candidate detection; update binds the returned message and project to
the requested observation; get accepts only the canonical one-line adapter
envelope embedded between the reviewed header and `Session:` boundary.

The three [source-derived fixtures](fixtures/) are synthesized from the exact
handler and MCP SDK source, not captured runtime output. The exchange callable
can now be backed by the bounded process exchange. It starts only an absolute
executable in an absolute working directory with explicit arguments, an exact
expected server version, and a replacement environment (never a shell),
negotiates MCP `2025-03-26`, requires
Engram's reviewed identity and tool capability, emits `notifications/initialized`,
serializes tool calls, drains stderr to a bounded diagnostic count, and stops on
EOF/error/timeout. A post-write timeout sends `notifications/cancelled`, poisons
the session, closes stdin, then terminates or kills after bounded waits; the
mutation remains uncertain and must not be retried. Closing stdin is the
reviewed mcp-go v0.44.0 shutdown path because its stdio server treats EOF as
normal termination; this slice does not invent a shutdown RPC.

## Handoffs and stop/recovery conditions

Stop without a backend retry when any of these occurs:

- the exclusive project-local lock already exists;
- state has duplicate, missing, extra, or unsupported fields;
- an earlier `pending` operation exists;
- expected revision or exact backend-content digest differs;
- the transport raises, returns an unreviewed shape, omits a positive
  observation ID, or changes an ID during update;
- an identifier, source digest, scope, trust label, or promotion confirmation
  is invalid.

For an unresolved `pending` operation, compare the recorded content SHA-256,
logical key, revision, and tool with the exact backend observation. Do not infer
rollback from an exception and do not delete the marker merely to continue. A
reviewed recovery tool is intentionally deferred until the exact transport and
backend acknowledgement shapes are qualified.

## Installation, update, and removal

There is no downloader or automatic installer. The modules use Python 3.10+
standard library only and are not wired into `.bob/mcp.json`. The artifact gate
accepts only an absolute regular file named
`engram_3.7.2_linux_amd64.tar.gz`, exact size 8,365,851 and published SHA-256
`8db9d5db1c1574b8b830aac4ffbe86c024014aed6b9a3f0406ac3361a152cdf0`.
The independently observed archive inventory is exactly:

| Member | Size | Mode | Observed SHA-256 |
|---|---:|---:|---|
| `tools/cloud-sync-projects.ps1` | 4,980 | `0755` | `1faaa01141a6d4d3a3bd10f69f39a2c4b9ad94afa0bd3ef8cb6d80860be3a732` |
| `tools/cloud-sync-projects.sh` | 3,340 | `0755` | `24f81e118feaa38c288bb5769ae394b17ceace3e21a6fb7bf095b6747c928456` |
| `engram` | 22,569,122 | `0755` | `6b0142921ff3496e32561835c7645acbf61e8e49467976469f0b5b1153935a0c` |

The exact binary's embedded Go module metadata also names
`github.com/buger/jsonparser v1.1.1`. That version is in the affected range for
high-severity denial-of-service advisory `GHSA-6g7g-w4f8-9c9x`; v1.1.2 is the
fixed dependency version. Engram main commit
`9e819ebea8c2d284e862d0938063789159b8c9c6` updated the dependency on
9 December 2026, but no reviewed stable Engram release containing that change
exists. The gate therefore records `execution_allowed: false` and the complete
blocker identity. Staging for inspection remains safe; do not execute v3.7.2.

The Linux/amd64 gate rejects non-POSIX hosts because Windows cannot establish
the promised private executable mode. It also rejects links, devices,
extra/reordered members, metadata or digest changes, relative paths, and
existing destination/evidence files. It reads the
member directly rather than using archive path extraction, stages only
`engram` at mode `0700`, writes private JSON evidence at mode `0600`, and sets
`execution_performed` and `execution_allowed` to false. It never invokes the
staged file. A future disposable trial requires a reviewed stable Engram release
containing the dependency fix, new source/archive/member pins, and must then
separately bind the staged executable to the process
exchange, observe process/network/filesystem effects, and retain the exact
evidence record. Updating requires new reviewed source, archive/member pins and
full contract replay.

Removal requires first reconciling any `pending` operation and removing the
corresponding backend observations using the separately reviewed deletion
procedure. Only then remove the project-local adapter state and module. Deleting
local state alone does not delete Engram observations, indexes, or backups.

## Evidence and remaining gates

Offline policy tests use a fake normalized transport. Normalizer tests use the
three synthesized fixtures and injected byte exchanges. Process tests start
only [`fake_engram_mcp_server.py`](../../tests/fixtures/fake_engram_mcp_server.py),
a repository-authored construction that is not Engram output. Together they exercise
exact call and frame shapes, policy-to-normalizer handoff, sanitized-only
promotion, freshness, lost-update and out-of-band conflict refusal, outage
fallback, lock contention, strict state loading, JSON ambiguity, identity and
content boundaries, MCP/tool errors, initialization identity, stderr draining,
timeout cancellation, uncertain write recovery, EOF shutdown, and forced
teardown. They do not run Engram, IBM Bob, or a third-party script.

The slice therefore advances the decision from an unspecified adapter idea to
an inspectable policy implementation, but it does **not** clear the profile's
`adapter_required` or blocked statuses. Registration remains gated on source/artifact pins,
an advisory-cleared stable Engram same-contract execution,
interruption/recovery observation, and the schema-12 runtime record. Production
readiness remains out of scope.
