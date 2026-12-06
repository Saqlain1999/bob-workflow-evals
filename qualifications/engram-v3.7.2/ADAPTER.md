# Engram project-memory adapter policy slice

Status: **offline policy and response-normalizer implementation; process exchange
and runtime unqualified**.

This bounded slice implements the policy core needed to close four source-known
Engram v3.7.2 gaps without starting Engram or claiming MCP/Bob compatibility.
[`engram_adapter_policy.py`](../../scripts/engram_adapter_policy.py) owns only
project-local policy state. The adjacent
[`engram_mcp_transport.py`](../../scripts/engram_mcp_transport.py) constructs and
normalizes one source-reviewed newline-delimited `tools/call` frame through an
injected byte exchange; it does not launch Engram or open a pipe or socket.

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
  `mcp/types.go`, and `LICENSE`;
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
remains injected: no child process, initialization handshake, stderr handling,
cancellation, timeout, or shutdown path is implemented or claimed. A future
process exchange must retain uncertain mutation outcomes and prove the same
mapping against exact v3.7.2 execution before registration.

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

There is no installer. Both modules use Python 3.10+ standard library only and
are not wired into `.bob/mcp.json`. For a future disposable trial, copy the exact
reviewed modules into the project, pin their source commit and file SHA-256, and
place policy state under the disposable project. Updating requires new reviewed
source/digest pins and full contract replay.

Removal requires first reconciling any `pending` operation and removing the
corresponding backend observations using the separately reviewed deletion
procedure. Only then remove the project-local adapter state and module. Deleting
local state alone does not delete Engram observations, indexes, or backups.

## Evidence and remaining gates

Offline policy tests use a fake normalized transport. Normalizer tests use the
three synthesized fixtures and injected byte exchanges. Together they exercise
exact call and frame shapes, policy-to-normalizer handoff, sanitized-only
promotion, freshness, lost-update and out-of-band conflict refusal, outage
fallback, lock contention, strict state loading, JSON ambiguity, identity and
content boundaries, MCP/tool errors, and uncertain write recovery. They do not
run Engram, an MCP process, IBM Bob, or a third-party script.

The slice therefore advances the decision from an unspecified adapter idea to
an inspectable policy implementation, but it does **not** clear the profile's
`adapter_required` or blocked statuses. Registration remains gated on a reviewed
process exchange and initialization/shutdown contract, source/artifact pins,
observed downloaded bytes, disposable Engram v3.7.2 execution,
interruption/recovery observation, and the schema-12 runtime record. Production
readiness remains out of scope.
