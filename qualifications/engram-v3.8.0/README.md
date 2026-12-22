# Engram v3.8.0 release gate

Decision date: **18 December 2026**

Decision: **security blocker cleared; runtime qualification still deferred**.
The exact stable release replaces the affected dependency found in v3.7.2, but
it also changes project, update, response and runtime-contract surfaces. Do not
inherit the v3.7.2 profile, adapter, transport fixtures or process evidence.

No archive member, script, package, Engram process, MCP server, Bob client or
model was executed.

The adjacent
[HTTP source profile](http-source-profile.json) selects the smallest acceptable
future transport boundary: an ephemeral loopback, session-owned HTTP child with
a fresh private bearer token and the exact six-operation core contract. The
standard-library [validator](../../scripts/validate_engram_v3_8_source_gate.py)
keeps that source decision fail closed. It does not start the server or register
an adapter.

The [save-receipt normalizer](SAVE-RECEIPT-NORMALIZER.md) implements only the
source-defined save and save-result envelopes behind caller-supplied HTTP
status/body bytes. It keeps a missing receipt pending, makes every ambiguous
result unavailable and never authorizes automatic retry. It does not perform an
exchange or clear the update, deletion, project-confinement or adapter gates.

## Exact source and release

- Repository: <https://github.com/Gentleman-Programming/engram>
- Tag: `v3.8.0`
- Commit: `f575a0bbf96fb61a01fa94e8f59642d67cdc544c`
- Commit event: 16 December 2026 at 20:55:52 UTC
- Release event: 16 December 2026 at 21:31:43 UTC
- Licence: MIT; exact `LICENSE` blob
  `5fac9d86f341b8b16cd2bbf6f76a503d9cf26ac8`
- Exact `go.mod` blob:
  `a6e3fb39799ecbde4d91509c8a260a5aba1d9bda`
- Exact `internal/mcp/mcp.go` blob:
  `be966cd3d055b4263224f19880b94ec34fa579f2`
- Exact `internal/store/store.go` blob:
  `4c36c2bd9ae3e0f779e2562aac4c5a08665a686b`
- Exact core HTTP projection blob:
  `c50516b02857ec07811d63d1c8bd3ad0c09e02e3`
- Exact runtime-contract documentation blob:
  `fbfb2958fe2df68c42f7a442d389a10041ae08f2`

## Observed Linux/amd64 artifact

The public release archive and checksum file were downloaded to a disposable
directory. Members were read as bytes and were not started.

| Boundary | Observed identity |
| --- | --- |
| Checksum file | `checksums.txt`; 588 bytes; SHA-256 `69643bcae9aeb0b0086c6dd181c9f773fd8ff8aaf5a4eee7b213f4e4eb418af8` |
| Archive | `engram_3.8.0_linux_amd64.tar.gz`; 8,663,012 bytes; SHA-256 `e2150199005ebb5b8177eae293497f5e9e798891b31e1a10d1ac5c68e0a57738` |
| `tools/cloud-sync-projects.ps1` | 4,980 bytes; mode `0755`; SHA-256 `1faaa01141a6d4d3a3bd10f69f39a2c4b9ad94afa0bd3ef8cb6d80860be3a732` |
| `tools/cloud-sync-projects.sh` | 3,340 bytes; mode `0755`; SHA-256 `24f81e118feaa38c288bb5769ae394b17ceace3e21a6fb7bf095b6747c928456` |
| `engram` | 23,347,362 bytes; mode `0755`; SHA-256 `2a267fc5ee47300998a3fc069477e6efa1f0cd080d318a3d6e6151fc5705a1fe` |

The checksum file, GitHub release-asset metadata and independently downloaded
archive agree on the archive digest. The archive contains exactly the three
regular members above in that order. The repository's artifact gate pins the
complete observed boundary and still stages no executable on non-POSIX hosts.

## Security correction

The v3.7.2 binary embedded `github.com/buger/jsonparser v1.1.1`, in the affected
range for `GHSA-6g7g-w4f8-9c9x`. Exact v3.8.0 source and downloaded binary
metadata both identify v1.1.2, the fixed version. The release therefore clears
that specific execution blocker.

Clearing one dependency advisory is not execution authorization. Artifact
evidence keeps `execution_performed` and `execution_allowed` false and records
the remaining blocker as `same_contract_runtime_trial_not_authorized`.

## Compatibility findings

The release is not a packaging-only replacement for the reviewed v3.7.2
runtime boundary:

- `mem_update` requires caller-supplied `expected_project` and checks ownership
  atomically with the mutation. This is an ownership assertion, not an
  accepted-revision or content-digest conflict token.
- The generated `engram.core-http/v1` projection exposes six operations and a
  digest-bound HTTP binding. It is a promising alternative to maintaining a
  hand-written response map, but matching metadata alone does not certify
  behavior or Bob compatibility.
- `mem_save` supports an operation ID and a separate save-result lookup for
  uncertain-write recovery on the HTTP route. The v3.7.2 STDIO adapter and
  process fixtures did not qualify that path.
- Project resolution, project-scoped timelines, cancellation, store readiness,
  integration startup and response contracts changed across the release.
- Exact source and the HTTP/MCP parity regression show that
  `GET /observations/{id}` is identity-anchored: supplying another project does
  not constrain the returned record. In contrast, compact search and timeline
  use the resolved project, and timeline returns 404 for a focus outside it.
  A confined adapter must therefore refuse `all_projects`, require one explicit
  project for context/search/timeline and keep direct `mem_get_observation`
  disabled until the server enforces project ownership for exact-ID reads.
- The update handler distinguishes its documented input and ownership errors,
  but sends every other error through HTTP 404. The store path can return
  transaction, query, version-capture, update, readback and sync-enqueue
  failures through that default branch. An adapter therefore cannot treat an
  update 404 as proof that an observation is absent; without a separately
  reviewed stable error code it must fail closed as unavailable.

The v3.7.2 policy ideas may inform a future adapter, but their exact fixtures,
source pins and runtime protocol cannot be relabelled as v3.8.0 evidence.

## Transport decision

Adopt the native core HTTP contract as **reviewed metadata**, but defer its
runtime adapter. A future first trial must use the session-owned mode rather
than shared HTTP: the reviewed companion launches a non-detached child on an
ephemeral loopback address, retains its stdin ownership pipe and supplies a
fresh private 256-bit bearer token. Shared, detached, non-loopback,
unauthenticated or inherited-token variants are outside this gate.

The native projection removes a hand-maintained route list, but it deliberately
does not certify handler response shapes or general MCP parity. Exact handler
and parity-test review also found a cross-project exact-ID disclosure boundary.
Five product gaps remain:

- `expected_project` is an atomic ownership assertion, not an accepted-revision
  token, so it cannot prove revision-conflict refusal;
- the `operation_id` and save-result receipt resolve uncertain saves, but the
  update route exposes no equivalent idempotent receipt;
- the six-operation core profile omits deletion;
- `mem_get_observation` returns the ID-selected record even when the caller
  supplies a different project, so it cannot enter a project-confined adapter;
- unclassified update/store failures share HTTP 404 with missing-record
  outcomes, so absence and outage are not source-distinguishable; and
- sanitized promotion, source freshness, project-selector confinement and
  honest outage degradation still require adapter policy.

The source profile maps all ten backend-neutral behaviors and keeps revision
conflict and deletion source-blocked. It is not added to schema 12's reviewed
adapter registry.

## Activation and stop conditions

This record activates only when deciding whether the exact v3.8.0
Linux/amd64 release is eligible for a later same-contract trial. It does not
activate installation or execution.

Before a runtime trial:

1. source-review the exact six operations used by the candidate adapter;
2. choose and pin one transport contract rather than mixing MCP and HTTP
   assumptions;
3. map every backend-neutral behavior to the v3.8.0 response and conflict
   semantics, including revision-conflict refusal;
4. add a new reviewed runtime profile and adapter identity without weakening
   the existing schema-12 gates;
5. compare the current native core HTTP projection with the custom adapter and
   prefer the smaller boundary when it passes the same disclosure fixtures;
6. obtain separate authorization before any process starts; and
7. retain the interactive, explicitly trusted, manual-approval, hook-free and
   MCP-auto-approval-free Bob protocol.

Stop if an artifact byte differs, the contract digest is unknown, project
identity cannot be bound, a mutation outcome is uncertain without its original
operation ID, an adapter exposes the cross-project exact-ID read, an ambiguous
update 404 is treated as proof of absence, or any required behavior needs an
unreviewed inference.

## Evidence limits

This is source, downloaded-byte, archive-inventory and dependency evidence. It
does not establish installed behavior, process lifecycle, MCP initialization,
HTTP authentication, project isolation, revision safety, Bob discovery,
adapter registration, backup erasure, privacy approval, performance,
reliability, production readiness or a completed project-delivery journey.
