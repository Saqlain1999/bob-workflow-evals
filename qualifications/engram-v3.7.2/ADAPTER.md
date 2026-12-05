# Engram project-memory adapter policy slice

Status: **offline policy implementation; transport and runtime unqualified**.

This bounded slice implements the policy core needed to close four source-known
Engram v3.7.2 gaps without starting Engram or claiming MCP/Bob compatibility.
[`engram_adapter_policy.py`](../../scripts/engram_adapter_policy.py) accepts an
injected, reviewed transport and owns only project-local policy state.

## Reviewed basis and decision

- Engram tag `v3.7.2`, commit
  `c6ba9e3c0e98ffa0d5591481d8670a575e7b70b0`, committed and released
  14 November 2026 (UTC), MIT;
- reviewed source paths: `internal/mcp/mcp.go`,
  `internal/mcp/testdata/tool-contract-v1.json`,
  `docs/contracts/agent-contract-v1.json`, and `LICENSE`;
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

The injected transport accepts `(tool_name, arguments)` and returns a mapping:

- `mem_save` and `mem_update`: `{"observation_id": <positive integer>}`;
- `mem_get_observation`: `{"content": <exact adapter envelope string>}`.

This normalized boundary is intentionally smaller than MCP. No transport is
included, no child process is launched, no JSON-RPC framing is claimed, and no
Engram result parser has been accepted. A later transport must be source-pinned,
must preserve unknown/uncertain mutation outcomes, and must prove its mapping
against the exact v3.7.2 MCP responses before this policy can be registered as a
reviewed runtime adapter.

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

There is no installer. The module uses Python 3.10+ standard library only and is
not wired into `.bob/mcp.json`. For a future disposable trial, copy the exact
reviewed module into the project, pin its source commit and file SHA-256, and
place its state directory under the disposable project. Updating requires a new
reviewed source/digest pin and full contract replay.

Removal requires first reconciling any `pending` operation and removing the
corresponding backend observations using the separately reviewed deletion
procedure. Only then remove the project-local adapter state and module. Deleting
local state alone does not delete Engram observations, indexes, or backups.

## Evidence and remaining gates

Offline tests use a fake normalized transport and exercise exact call shapes,
sanitized-only promotion, freshness, lost-update and out-of-band conflict
refusal, outage fallback, lock contention, strict state loading, and uncertain
write recovery. They do not run Engram, MCP, IBM Bob, or a third-party script.

The slice therefore advances the decision from an unspecified adapter idea to
an inspectable policy implementation, but it does **not** clear the profile's
`adapter_required` or blocked statuses. Registration remains gated on an exact
transport implementation, source/artifact pins, observed downloaded bytes,
disposable Engram v3.7.2 execution, interruption/recovery observation, and the
schema-12 runtime record. Production readiness remains out of scope.
