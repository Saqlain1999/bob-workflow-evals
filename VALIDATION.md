# Local software validation

## Engram v3.8.0 save-receipt normalizer — 22 December 2026 (UTC)

Exact v3.8.0 handler review supports one narrow interrupted-write boundary:
save returns `id` plus `saved`, and save-result returns either `id` plus
`committed`, a coded pending 404, or an expired 410. A standard-library offline
normalizer now accepts only those reviewed envelopes, rejects malformed or
changed JSON, reports every ambiguous outcome as unavailable and never enables
automatic retry. It does not start Engram, perform HTTP, register an adapter or
normalize updates.

Final exact-head local/archive and hosted evidence is recorded in PR #24 after
publication. Any predecessor result remains historical evidence for its tree.

## Engram v3.8.0 ambiguous-update correction — 21 December 2026 (UTC)

Exact stable handler and store source showed that `mem_update` does not expose
a reliable not-found signal. The HTTP handler maps documented validation and
ownership failures separately, then sends every unclassified store error
through HTTP 404. The store path can surface transaction, query,
version-capture, update, readback and sync-enqueue failures through that branch.
An adapter must therefore treat an update 404 without a separately reviewed
stable error code as unavailable, never as evidence that a record is absent.

The source profile now pins exact `internal/store/store.go`, records the 404
ambiguity, and rejects both a false 500 claim and an adapter policy that turns
the ambiguous response into absence. No Engram process or HTTP exchange ran.

Exact local evidence on the corrected tree:

- focused source-gate suite: 9/9 passed;
- ResourceWarning-fatal combined suite: 169/169 passed;
- the negative controls rejected a false 500 mapping, a false absence claim
  and an adapter policy that treats the ambiguous 404 as absence;
- complete correction diff reviewed; `git diff --check` passed.

Final exact-head portable/archive checks and hosted results are recorded in PR
#23 after publication. Earlier runs remain historical evidence for earlier
trees.

## Engram v3.8.0 exact-ID confinement correction — 20 December 2026 (UTC)

Exact handler and parity-test source at stable commit
`f575a0bbf96fb61a01fa94e8f59642d67cdc544c` exposed a material boundary that
the initial core-contract review did not make explicit. The HTTP/MCP parity
regression deliberately proves that an observation ID anchors the record even
when the caller supplies another project. `GET /observations/{id}` therefore
does not provide project confinement. Compact search and timeline do use the
resolved project; timeline returns 404 when its focus is outside that project.

The source profile now pins the exact server handler, parity regression and Pi
projection documentation. It requires one explicit project, refuses
`all_projects`, keeps direct `mem_get_observation` outside a confined adapter,
and rejects any profile edit that relabels the cross-project exact-ID behavior
as safe. No source or response bytes were copied into a runtime adapter, and no
Engram or third-party process ran.

Exact local evidence on the corrected tree:

- focused source-gate suite: 8/8 passed;
- ResourceWarning-fatal combined suite: 168/168 passed;
- Git-less exact-content archive: 168/168 passed;
- Python 3.10 grammar parsed 36 files; nine JSON files parsed; 53 local
  links across 32 Markdown files resolved with none missing;
- the negative control rejected both a false project-enforcement claim and an
  attempt to expose direct observation lookup through the confined mapping;
- complete correction diff reviewed; `git diff --check` passed.

Hosted validation and the final exact head/tree are recorded in PR #23 after
publication. Any earlier run remains historical evidence for its earlier tree.

## Engram v3.8.0 HTTP source gate — 19 December 2026 (UTC)

Exact v3.8.0 source was reviewed at commit
`f575a0bbf96fb61a01fa94e8f59642d67cdc544c`. The reviewed native core
projection exposes six HTTP operations under contract
`engram.core-http/v1`, revision 1, digest
`a8bb97563ad8a869d077eac412b6b091cabf98bebf95f9308eea12341f4b330f`.

The source profile selects a future ephemeral loopback, session-owned child
with a fresh private bearer token. It rejects shared HTTP, changed operations
or bindings, treating `expected_project` as revision evidence, inventing a
core delete operation, unknown fields and duplicate JSON names. Revision
conflict and deletion remain source-blocked; no adapter is registered.

Validation at the proposed tree:

- focused source-gate suite: 7/7 passed;
- ResourceWarning-fatal combined suite: 167/167 passed;
- Python 3.10 grammar parsed 36 files; nine JSON files parsed; 53 local
  links across 32 Markdown files resolved with none missing;
- no Engram, Pi companion, HTTP server, MCP client, Bob client, archive member
  or model was executed.

This is source and offline structural evidence. It is not process lifecycle,
HTTP response, project-isolation, Bob compatibility, backend qualification or
production-readiness evidence.

## Engram v3.8.0 stable release gate — 18 December 2026 (UTC)

Engram v3.8.0 was published on 16 December 2026 at exact commit
`f575a0bbf96fb61a01fa94e8f59642d67cdc544c`. The public checksum file and
Linux/amd64 archive were downloaded to a disposable directory. No archive
member was executed.

| Check | Observed result |
| --- | --- |
| Source identity | Tag `v3.8.0`; exact commit; MIT licence blob; exact `go.mod`, MCP, core-contract and contract-document blobs pinned |
| Checksum identity | 588-byte `checksums.txt` SHA-256 `69643bcae9aeb0b0086c6dd181c9f773fd8ff8aaf5a4eee7b213f4e4eb418af8` |
| Archive identity | 8,663,012 bytes; SHA-256 `e2150199005ebb5b8177eae293497f5e9e798891b31e1a10d1ac5c68e0a57738`; GitHub asset metadata, checksum file and downloaded bytes agree |
| Exact inventory | Three regular mode-`0755` members matched order, size and independently observed digest |
| Executable identity | 23,347,362-byte `engram`; SHA-256 `2a267fc5ee47300998a3fc069477e6efa1f0cd080d318a3d6e6151fc5705a1fe` |
| Advisory correction | Exact source and binary metadata identify `github.com/buger/jsonparser v1.1.2`; the specific v3.7.2 advisory blocker is cleared |
| Authorization boundary | `execution_performed: false`; `execution_allowed: false`; remaining reason is `same_contract_runtime_trial_not_authorized` |
| Focused artifact suite | 7/7 passed, including refusal to relabel an affected dependency as fixed |
| Combined local suite | 160/160 passed with `ResourceWarning` fatal |
| Portable syntax/data | Python 3.10 grammar parsed 34 files; eight JSON files parsed |
| Local documentation links | 51 links across 32 Markdown files; no missing targets |

The release changes more than the affected dependency. It adds a digest-bound
six-operation HTTP projection, operation-ID save-result recovery, mandatory
`expected_project` ownership checks on update, project-scoped timeline behavior
and other runtime changes. None is inherited as v3.7.2 adapter or runtime
evidence. A new profile must choose and source-pin one transport, map all ten
behaviors and pass the disclosure fixtures before any separately authorized
process trial.

This is source, downloaded-byte, archive-inventory and dependency evidence. It
is not process execution, MCP/HTTP initialization, Bob compatibility, adapter
registration, backend qualification or production readiness.

## Engram release-asset staging gate — updated 10 December 2026 (UTC)

The exact published Linux/amd64 release archive was downloaded to a disposable
directory without executing any member. The 8,365,851 downloaded bytes matched
the reviewed published SHA-256
`8db9d5db1c1574b8b830aac4ffbe86c024014aed6b9a3f0406ac3361a152cdf0`.
Archive inspection found exactly three regular mode-`0755` members. Their
independently observed sizes and SHA-256 values are pinned in
[`ADAPTER.md`](qualifications/engram-v3.7.2/ADAPTER.md) and enforced by the new
standard-library artifact gate.

The gate accepts only an absolute regular file with the reviewed name, size and
digest; verifies exact member order, type, size, mode and content digest; reads
members directly instead of path extraction; stages only `engram` at mode
`0700`; and writes a new mode-`0600` JSON evidence file that explicitly records
`execution_performed: false`. It refuses relative paths, links, devices,
unexpected/reordered members, changed metadata/content, and any existing staged
or evidence path. Non-POSIX staging is rejected because Windows cannot
establish the promised private executable mode. A created path is removed if
later evidence creation fails.

Embedded module metadata in the exact staged binary identifies
`github.com/buger/jsonparser v1.1.1`, which is affected by high-severity
denial-of-service advisory `GHSA-6g7g-w4f8-9c9x`. The dependency is fixed in
v1.1.2 and Engram main commit
`9e819ebea8c2d284e862d0938063789159b8c9c6`. Stable v3.8.0 now contains the
fixed dependency, but the exact v3.7.2 artifact remains affected. Its evidence records
`execution_allowed: false`; the staged v3.7.2 file was not run.

Observed on Linux with Python 3.12.14:

| Check | Observed result |
| --- | --- |
| Exact published archive | Name, 8,365,851-byte size and published SHA-256 matched |
| Exact archive inventory | Three regular members matched order, mode, size and independently observed digest |
| Non-executing staging | `engram` staged at mode `0700`; digest `6b0142921ff3496e32561835c7645acbf61e8e49467976469f0b5b1153935a0c`; no execution |
| Private evidence | New mode-`0600` JSON record; `execution_performed` and `execution_allowed` false; exact advisory/dependency/fix identity recorded |
| Focused constructed-archive suite | 4/4 passed |
| ResourceWarning-fatal combined suite | 129/129 passed |

This is downloaded-byte identity, archive-inventory, security-gate and non-executing staging
evidence only. It is not Engram execution, MCP initialization, process/network
observation, adapter registration, Bob compatibility, backend qualification or
production readiness. The staged disposable copy was not run.

## Engram MCP process exchange — updated 9 December 2026 (UTC)

The response normalizer previously accepted an injected byte exchange but left
process initialization, stderr drainage, time bounds, cancellation, and
shutdown unspecified. That gap made a later same-contract Engram trial
unreproducible and could turn a post-write timeout into an unsafe retry.

The new Python-standard-library process exchange is based on exact Engram
v3.7.2 commit `c6ba9e3c0e98ffa0d5591481d8670a575e7b70b0` and its selected
`mark3labs/mcp-go` v0.44.0 commit
`0510f0cd95df11a8f96c49849d96bcf69a3b3464`. The lifecycle review covers MCP
SDK blobs `server/stdio.go`
`f5c8ddfd2272a25bc0cec939f24874794a950bee`, `server/server.go`
`f299f4b4f107ddc385cd9c6d895f750ff0c05e6d`, and `mcp/types.go`
`d128981cf1c5a7fe96aa9958704281c83f2686ef`.

The implementation requires an absolute executable and working directory,
explicit arguments, replacement environment, exact expected server version,
positive timeouts, no shell, MCP `2025-03-26`, and the reviewed Engram server
identity/tool capability. It emits the initialize/initialized sequence, drains
stderr without mixing it into protocol output, serializes requests, and accepts
only one bounded LF-terminated response. After a written tool request times out,
it sends `notifications/cancelled`, marks the session unusable, closes stdin,
and performs bounded terminate/kill fallback. The outcome remains uncertain and
is never retried. Normal close uses EOF because the reviewed SDK treats stdin
EOF as normal shutdown; no unsupported shutdown RPC was invented.

Observed on Linux with Python 3.12.14 using only the repository-authored fake
server (not Engram):

| Check | Observed result |
| --- | --- |
| Process-exchange focused suite | 9/9 passed |
| Response-normalizer focused suite | 14/14 passed |
| Adapter-policy focused suite | 10/10 passed |
| Runtime-protocol focused suite | 27/27 passed |
| ResourceWarning-fatal combined suite | 125/125 passed |
| Python 3.10 grammar | 27 files parsed |
| JSON/JSONL syntax | 7 JSON files and 3 JSONL fixtures parsed |
| Local Markdown links | 40 links across 29 files; no missing targets |

This is PR-only constructed-process evidence. Those tests downloaded or
executed no Engram binary, observed no artifact digest, initialized no Bob
client or real MCP server, and added no adapter to the schema-12 reviewed registry.
The backend profile gates and production-readiness prohibition remain unchanged.
An initial hosted head exposed that Python text stdout translated fixture lines
to CRLF on Windows while reviewed mcp-go writes LF bytes directly. The fixture
now uses byte-level stdout; the rejected run is historical and only a fresh
exact-head six-job pass can support readiness.

## Engram MCP response normalizer — updated 6 December 2026 (UTC)

Exact Engram v3.7.2 source returns one JSON text envelope in an MCP text content
block. `mem_save` exposes the observation `id`; `mem_update` identifies the
updated observation only in its result text; `mem_get_observation` embeds the
stored content between its formatted observation header and `Session:` line.
Treating those outputs as the policy's smaller normalized mapping without an
inspectable parser left the transport boundary unimplemented.

The new standard-library normalizer pins Engram source commit
`c6ba9e3c0e98ffa0d5591481d8670a575e7b70b0` and its selected MCP SDK,
`mark3labs/mcp-go` v0.44.0 commit
`0510f0cd95df11a8f96c49849d96bcf69a3b3464`. Reviewed exact source blobs are:

- Engram `internal/mcp/mcp.go`: `6f2605cc6986803b4838436d62999fd7e6c0f1ab`;
- Engram `go.mod`: `56c4c25ad2a387527e9e673792f6ff436150e452`;
- MCP SDK `server/stdio.go`: `f5c8ddfd2272a25bc0cec939f24874794a950bee`;
- MCP SDK `mcp/tools.go`: `7675bd81a1c21c848a788a9e4ba4093cbd32c078`;
- MCP SDK `mcp/types.go`: `d128981cf1c5a7fe96aa9958704281c83f2686ef`.

The implementation emits one LF-terminated JSON-RPC `tools/call` frame through
an injected byte exchange and strictly normalizes only `mem_save`, `mem_update`,
and `mem_get_observation`. It rejects duplicate/unknown fields, multiple or
oversized lines, invalid UTF-8, non-finite JSON, mismatched request/response and
observation identities, JSON-RPC/tool failures, unreviewed argument shapes,
incomplete conflict detection, pending judgments, noncanonical adapter content,
and unknown adapter ownership. Exchange exceptions remain uncertain outcomes and
are never retried by the normalizer. The three fixtures are synthesized from
the reviewed public source; they are not captured runtime output.

Observed on Linux with Python 3.12.14:

| Check | Observed result |
| --- | --- |
| MCP-normalizer focused suite | 14/14 passed |
| Adapter-policy focused suite | 10/10 passed |
| Runtime-protocol focused suite | 27/27 passed |
| ResourceWarning-fatal combined suite | 116/116 passed |
| Python 3.10 grammar | 24 files parsed |
| JSON/JSONL syntax | 7 JSON files and 3 JSONL fixtures parsed |
| Local Markdown links | 38 links across 29 files; no missing targets |

This is source-derived offline parser and handoff evidence. No Engram or Bob
process ran, no MCP initialization occurred, and no process exchange, timeout,
cancellation, stderr, shutdown, downloaded-byte, or runtime behavior was
observed. The schema-12 registry remains empty and the profile gates remain
unchanged.

## Engram adapter policy core — updated 5 December 2026 (UTC)

The source-reviewed Engram profile named four qualification gaps but previously
had no inspectable adapter implementation. The new policy core is transport-free
standard-library code: it emits only exact normalized Engram calls through an
injected callable and performs no process, network, MCP, or Bob operation.

Offline regression coverage exercises exact save/update/get call shapes,
explicit sanitized-only global promotion, source-hash freshness, stale local and
out-of-band backend conflict refusal, honest outage fallback, exclusive locking,
strict state parsing, and durable pending-write recovery. Documentation defines
activation and non-activation cases, prerequisites, input/output contracts,
handoffs, stop/recovery conditions, and safe installation/update/removal.

Observed on Linux with Python 3.12.14:

| Check | Observed result |
| --- | --- |
| Adapter-policy focused suite | 10/10 passed |
| ResourceWarning-fatal combined suite | 116/116 passed |
| Git-less exact-content archive | 116/116 passed |
| Python 3.10 grammar | 24 files parsed |
| JSON/JSONL syntax | 7 JSON files and 3 JSONL fixtures parsed |
| Local Markdown links | 38 links across 29 files; no missing targets |

This evidence does not qualify the normalized transport, Engram v3.7.2, MCP,
or IBM Bob. The profile and schema-12 reviewed-adapter registry remain unchanged;
registration requires a source-pinned transport and exact runtime evidence.

## Backend-neutral memory runtime evidence protocol — updated 4 December 2026 (UTC)

The protocol binds a later authorized project-memory trial to its exact
reviewed profile and digest, the SHA-256 actually observed from a later artifact,
the ten `bob-project-memory-v1` behaviours,
side-effect and MCP initialization-instruction observations, cleanup, and a
fail-closed claim decision. The protocol was replayed onto the reconciled
Basic Memory predecessor and rebound from the removed Engram Alpha v0.11.0
profile to the current reviewed Engram v3.7.2 profile. The
included record remains unauthorized and `not_run`; the validator reads JSON
only and starts no backend or Bob process.

Observed on Linux with Python 3.12.14:

| Check | Observed result |
| --- | --- |
| ResourceWarning-fatal combined suite | 116/116 passed |
| Runtime-protocol focused suite | 27/27 passed |
| Git-less exact-content archive | 116/116 passed |
| Python 3.10 grammar | 24 files parsed |
| JSON/JSONL syntax | 7 JSON files and 3 JSONL fixtures parsed |
| Local Markdown links | 38 links across 29 files; no missing targets |
| Template validation | Exact Engram v3.7.2 template and Basic Memory v1.0.0 rebinding valid as `not_run`; record bytes unchanged |
| Supersession control | Engram Alpha v0.11.0 profile rejected before profile loading; no missing legacy file can become trial evidence |
| JSON ambiguity control | Conflicting top-level and nested duplicate object names rejected with source bytes unchanged |
| Schema ambiguity control | Unknown top-level, claim, and per-behavior fields rejected instead of remaining unchecked evidence |
| Unexecuted-state control | `not_run` rejects run ID, host identity, client name/version, explicit trust, verified assets, observations and cleanup claims |
| Executed identity/time control | The pre-fix validator accepted a constructed qualified result without an observation time or distinct host ID; schema 4 requires both, and missing, malformed, offset and impossible timestamps fail closed |
| Client identity control | Schema 5 accepted a constructed qualified `direct_mcp` result without an implementation name or version; schema 6 requires both for every executed result and keeps both null before execution |
| Artifact chronology control | Schema 6 accepted a constructed qualified observation dated before the pinned artifact release; schema 7 rejects pre-release executed evidence and accepts the exact release boundary |
| Source-gate qualification control | Schema 7 accepted a constructed qualified Engram result despite three `adapter_required` mappings and blocked revision-conflict refusal; schema 8 permits incomplete/blocked execution evidence but rejects qualification until a reviewed pinned adapter or revised profile clears every named gap |
| Profile-vocabulary control | Schema 8 treated an unknown or misspelled mapping status as non-blocking; schema 9 requires exact mapping fields, contract order, non-empty mechanism and a reviewed status, with only `runtime_evidence_required` qualification-eligible |
| Reviewed-input identity control | Schema 9 accepted a locally edited Engram profile after its known gaps were changed to the allowed `runtime_evidence_required` status; schema 10 verifies the exact SHA-256 of the contract and both profiles before any of their contents can influence a decision |
| Qualification-policy identity control | Schema 10 accepted a locally edited protocol after every reviewed profile status was made qualification-eligible; schema 11 checks the complete protocol against a reviewed code-level SHA-256 before record evaluation |
| Adapter provenance control | Schema 11 accepted an executed incomplete record whose rationale attributed behavior to an unidentified adapter because the record had no adapter identity; schema 12 requires explicit adapter use and an exact reviewed ID, source commit, artifact digest and evidence reference, while reviewing no adapter and therefore failing all adapter-use claims closed |
| Downloaded-byte identity control | The schema-4 validator accepted a constructed qualified result with only the expected profile digest and `asset_digest_verified=true`; schema 5 requires a lowercase observed SHA-256 equal to the pinned digest plus a non-secret verification-evidence reference |
| Cleanup-state control | `cleanup.attempted=false` rejects claimed process, project-file, or machine-state cleanup outcomes |
| Manual-approval control | Schema 11 rejects any enabled lifecycle hook, including permission-resolution hooks that could approve without user interaction |
| Source-gate execution control | Basic Memory v1.0.0 remains valid only as an unchanged `not_run` binding; every executed decision is rejected while its exact profile records unconfined cross-project traversal |

The controls cover exact profile/contract binding, expected/observed digest and authorization
failures, forbidden global/automatic settings, missing/duplicate/reordered
behaviours, incomplete evidence, cleanup and side-effect requirements, blocked
decisions, contradictory unattempted-cleanup outcomes, run, observation-time,
artifact-release chronology, and executed-host identity, exact client
implementation/version, client-mode
matching, live Bob trust/observation evidence for blocked and incomplete as well as
qualified trials, non-interactive Bob rejection, production-readiness rejection,
record preservation, and rejection of the superseded Engram profile. Hosted
exact-head results belong in the pull request. The shared strict loader applies
to submitted records and the protocol, contract, and profile files it binds.
The runtime record itself has an exact allowed field set at every object depth;
schema extensions require a reviewed version change instead of an ignored field.
The lifecycle-hook safeguard covers global, workspace, plugin, and policy hooks;
the protocol stops instead of assuming a hook-resolved action was manually
approved.
The digest fields distinguish the reviewed expected value from the value
actually observed for a later artifact. Structural validation rejects a missing,
malformed, mismatched, or unreferenced observation; it cannot attest that the
recorded command, bytes, or evidence reference is truthful.
The protocol also carries the profile's source block into runtime eligibility:
execution authorization and a verified digest cannot make Basic Memory v1.0.0
executable while its project-separation gate remains `blocked_by_source`.
It also carries source-known adapter and blocked contract mappings into the
qualification decision: Engram can collect incomplete or blocked runtime
evidence, but cannot qualify without a reviewed schema that pins an adapter or a
revised source profile that clears those gaps.
Unknown mapping statuses and fields also fail closed: a typo or unchecked
override cannot convert an adapter or source gap into qualification eligibility.
Allowed vocabulary is not enough on its own: the contract and both backend
profiles must also match their reviewed byte-level SHA-256 pins. A local edit
that removes a behavior or changes a known gap to an otherwise allowed status is
rejected before that input can affect the decision.
`.gitattributes` fixes the three pinned JSON inputs to LF line endings so the
same byte identities apply to Linux, macOS, and Windows checkouts.
The complete protocol is independently pinned by the validator. A JSON-only
change to eligibility, safeguards, source blocks, or reviewed-input digests is
rejected before the altered policy can influence a record decision. Its LF
checkout rule keeps that code-level byte pin stable on every hosted platform.
Schema 12 also makes adapter provenance part of the exact record shape. The
current reviewed-adapter registry is empty, so direct backend observations may
remain incomplete or blocked but a record cannot attribute behavior to an
unidentified adapter. A later adapter review must add exact source and artifact
pins and separately clear each profile mapping gap; identity alone is not
qualification evidence.

This is protocol-validation evidence. It is not a third-party download,
installation, runtime trial, live Bob observation, backend qualification,
licence/privacy review, or production-readiness result.

## Basic Memory v1.0.0 source qualification gate — updated 23 November 2026 (UTC)

The Basic Memory gate pins the exact v1.0.0 source commit and published wheel
digest, maps all ten backend-neutral memory behaviors to a candidate mechanism
or explicit adapter/runtime gap, and renders an isolated, disabled project-only
Bob MCP preview. Basic Memory, the wheel, `uvx`, Bob, and every MCP tool remained
unexecuted. The original 6 November source review was replayed onto the exact
Engram v3.7.2 gate after that predecessor branch changed; no result from the
superseded stacked head is carried forward as current execution evidence.
Exact pinned source review now also confirms that v1.0.0 deliberately expands
explicit relations across projects and hydrates target metadata. The gate is
therefore deferred before execution pending a reviewed local project-confinement
control and the A-to-B disclosure fixture; unreleased upstream fixes are not
carried into the pinned release.

| Check | Observed result |
| --- | --- |
| ResourceWarning-fatal combined suite | 65/65 passed on Linux 6.18.57 with Python 3.12.14 |
| Basic Memory focused suite | 11/11 passed |
| Engram predecessor preservation | Current v3.7.2 focused suite passed 11/11 after reconciliation |
| Python 3.10 grammar | 18 files parsed |
| JSON syntax | 5 files parsed |
| Local Markdown links | 28 links across 27 files; no missing targets |
| Preview preservation | Absolute-path controls passed; no file created and no process started |
| Project-separation source control | Pinned v1.0.0 cross-project traversal and metadata hydration recorded as a source block; stable confined release or reviewed wrapper plus A-to-B disclosure fixture required before execution |
| Inherited-pipe watchdog regression | Reproduced a false diagnostic limit under suite-wide fatal ResourceWarning; isolated that deliberate descendant probe and passed focused/full reruns |
| First hosted matrix | Run 42188595883 exposed mixed separators in the Windows config-directory preview; that head is superseded and its results are not carried forward |
| Historical corrected hosted matrices | Runs 42188906953 and 42189216479 validated the Windows path correction on superseded heads; neither result is carried onto the reconciled head |
| Reconciled hosted matrix | Must execute on the published exact head; the pull-request description records that final run and job/step evidence |

This is static source-review and preview-harness evidence. It is not Basic
Memory installation, dependency resolution, Bob compatibility, MCP behavior,
memory-contract acceptance, AGPL compliance review, or production readiness.

## Engram v3.7.2 source qualification gate — 16 November 2026 (UTC)

The qualification record pins upstream source, release, licence, and Linux asset
digest, maps all ten backend-neutral memory behaviors to a candidate mechanism
or explicit gap, and renders a disabled project-only Bob MCP preview. Engram and
Bob were not installed or executed.

Observed on Linux with Python 3.12.14:

| Check | Observed result |
| --- | --- |
| Pinned source controls | Tag `v3.7.2`, commit `c6ba9e3c0e98ffa0d5591481d8670a575e7b70b0`, MIT licence, 14 November release event, latest-stable security policy and published Linux/amd64 asset SHA-256 matched the reviewed profile |
| Artifact staging controls | The exact 8,365,851-byte Linux/amd64 archive matched the published SHA-256; its three-member order, type, size, mode and independently observed member digests are pinned; constructed archives verify fail-closed staging without starting Engram or overwriting existing files/evidence |
| Post-release defect gate | Exact later commit `82900dc5c61e534f4f3282ff19c211bbff3d5cd5` fixes v3.7.2's false `ambiguous_project` classification for unexpected project-resolution failures; the profile rejects unproven ambiguity recovery and requires a fixed stable release before accepting that evidence |
| Supersession control | Alpha v0.11.0 repository, asset, `mcp --db`, `brief`, detached-core and unsupported-release assumptions were removed rather than carried into the current gate |
| Contract mapping | All ten `bob-project-memory-v1` behaviors mapped once; none marked qualified; revision conflict remained blocked while hard deletion moved only to runtime-evidence-required |
| Preview controls | Project-only `.bob/mcp.json`; absolute command/project/data paths; explicit project/tool allowlist; update checks and cloud autosync disabled; read-only project discovery first; disabled by default; no automatic approvals |
| Preservation controls | No file was written, no process was started, and relative project/binary paths were rejected |
| Runtime-side-effect record | SQLite/index/temp files, STDIO lifetime, initialization instructions, process/network activity, project ownership, hard deletion, backups and removal all remain explicit runtime observations |
| `python3 -B -W error::ResourceWarning -m unittest discover -s tests -v` | **54/54 passed**, exit 0; no skips or resource warnings |

This is static source-review and preview-harness evidence. It is not Engram
runtime behavior, asset verification on a downloaded file, MCP initialization,
live Bob discovery or tool use, contract acceptance, backup erasure, privacy
compliance, or production readiness. A later disposable trial must verify the
asset digest independently and retain repository evidence as the outage
fallback.

## Backend-neutral project-memory fixture — 4 November 2026 (UTC)

The new `bob-project-memory-v1` fixture uses only constructed public data and
Python's standard library. Its two projects and explicit shared-lessons scope
exercise observable memory boundaries without installing or calling a real
backend.

Observed on Linux with Python 3.12.14:

| Check | Observed result |
| --- | --- |
| Prepared baseline | 12 trusted checks; exactly 10 named expected failures; helper status `expected_baseline_failure` |
| Disposable known-good control | 12/12 passed; protected inputs unchanged; only `memory_adapter.py` and `MEMORY_HANDOFF.md` changed |
| Negative controls | Missing handoff, protected-contract edit, test edit, unrelated file, and in-workspace result output were rejected |
| `python3 -B -W error::ResourceWarning -m unittest discover -s tests -v` | **43/43 passed**, exit 0; no skips or resource warnings |

This is offline contract evidence, not a participant run. It does not establish
live Bob discovery or workflow-following, a third-party MCP/backend integration,
production durability, concurrent-process safety, privacy compliance, or
backup deletion. No model, Bob credential, network service, hook, transcript,
private project, or paid API was used.

## Inherited diagnostic-pipe follow-up — 26 October 2026 (UTC)

Blocking review finding EVAL-001 reproduced that the earlier branch could wait
on `BufferedReader.close()` after a direct worker exited while a descendant kept
an inherited diagnostic write end open. The 25 October fix switched the worker
diagnostic pipes to unbuffered raw streams, allowing cleanup to return the
existing incomplete-capture exit-2 result after the reader grace period. The
cross-platform follow-up also avoids closing a pipe whose daemon reader is still
blocked; that pipe is retained until the short-lived helper exits or the
uncontained descendant closes its inherited writer. It does not add descendant
containment.

Observed on Linux with Python 3.12.14:

| Check | Observed result |
| --- | --- |
| Independently supervised inherited-pipe probe | Returned incomplete stdout/stderr capture within the six-second watchdog; the 20-second descendant was explicitly killed by PID on POSIX and with `taskkill /T /F` on Windows |
| `python3 -B -W error::ResourceWarning -m unittest discover -s tests -v` | **37/37 passed**, exit 0; no skips or resource warnings |
| Python and documentation checks | **11 Python files** parsed with Python 3.10 grammar; **2 JSON files** parsed; **18 local Markdown links** checked across **17 Markdown files**; `git diff --check` passed |

The revised watchdog removes the earlier Windows skip and is exercised by the
same six-job hosted matrix when that exact head runs. A passing test establishes
bounded helper return for this constructed case, not safe execution of hostile
code, general descendant cleanup, continuous resource containment, or live Bob
behavior.

## Bounded worker diagnostics — 13 October 2026 (UTC)

Observed on Linux (`Linux-6.18.44-x86_64-with-glibc2.39`), Python 3.12.14.
These are local software checks of the maintenance branch, not a Bob participant
run or a live-client compatibility result.

| Check | Observed result |
| --- | --- |
| `git diff --check` | Passed |
| `python3 -m py_compile scripts/evaluate.py tests/test_evaluate.py tests/test_parcel_resume.py` | Passed |
| `python3 -B -m unittest discover -s tests -v` | 36 helper tests passed; exit 0; no skips or resource warnings |
| 300,000-byte candidate stdout negative control | Status `resource_limit_exceeded`; exit 2; channel `worker_stdout`; `tests` remained `null` |
| Tiny Ledger disposable preparation and baseline | Nine trusted tests; one named expected failure; helper status `expected_baseline_failure` |
| Parcel Resume disposable preparation and baseline | Historical pass executed; current baseline had the two named failures; protected inputs matched |
| Independent disposable Parcel repair smoke | Ten trusted tests passed; protected inputs matched; before/after state stable; helper status `public_tests_passed` |

The new unit coverage checks stdout, stderr, simultaneous pipe draining,
exact-limit and limit-plus-one behavior, invalid UTF-8, nonzero exit, timeout and
direct-worker reaping, bounded multibyte unittest failure text, malformed worker
data, and the structured-report read boundary. Diagnostic exhaustion is an
explicit exit-2 non-pass; truncated evidence cannot become test acceptance.

The helper still is not a sandbox, a general memory quota, or descendant-process
containment. No Bob client, model, credential, network service, or paid API was
used. Hosted results for the final exact commit belong in the pull request so a
later documentation-only commit cannot inherit an earlier run.

## Parcel Resume addition — 10 October 2026 (UTC)

Observed on Linux (`Linux-6.18.44-x86_64-with-glibc2.39`), Python 3.12.14.
These are local software checks of the edited checkout, not a Bob participant
result or hosted CI qualification of the new change.

| Check | Observed result |
| --- | --- |
| `python3 -B -m unittest discover -s tests -v` | 27 helper tests passed; exit 0; no skips |
| Parcel preparation | Actual historical suite: ten tests, no failures/errors/skips; constructed checkpoint written afterwards |
| Parcel prepared baseline | Ten tests, the two named expected failures; helper status `expected_baseline_failure`, exit 0 |
| Independent disposable-copy repair smoke | Ten candidate tests passed; protected policy/note bytes matched; before/after state stable; helper exit 0 |
| Original Parcel fixture integrity during smoke | All original file hashes unchanged |

The independent smoke made pricing read the current threshold and made CSV
export delegate its delivery calculation to the quote API. It was a manual
software control, separate from the helper-test repair that updates both entry
points. Neither repair was made to the original fixture or presented as Bob's
work.

The helper suite retains all nine Tiny Ledger checks and adds 18 Parcel checks.
The new negative controls cover treating the historical pass as current,
repairing only one entry point, policy reversion, overwritten/deleted teammate
notes, weakened candidate tests, newly added runtime files, source/configuration
changes during the worker, redirected paths, malformed/skipped worker results,
timeout, preparation failure cleanup, result placement and fixed task selection.
Worker mutation cases produced passing tests but were rejected as unstable
current-state evidence. Policy/note changes also remained non-passes even when
the functional tests passed.

No Bob client or model was run. Token usage, cost, observed checkpoint use and
manual participant acceptance are unknown. The helper made zero model calls.
Native Windows/macOS execution and live Bob version compatibility remain
unverified. Python 3.10+ is the documented minimum; this new change was locally
executed on 3.12.14 only.

## Hosted Parcel Resume checks

[GitHub Actions run 38027907242](https://github.com/Saqlain1999/bob-workflow-evals/actions/runs/38027907242) passed for commit `8cf1bf67133b63f83b9f0ce268542b6e9f524404` on 10 October 2026 (UTC). Both Ubuntu jobs passed with Python 3.10 and 3.12, executing **Run helper tests in temporary workspaces** against the new helper and its 27-test suite. These hosted software checks establish no live Bob behavior or native Windows/macOS qualification.

## Previous Tiny Ledger preparation record

Recorded 10 October 2026 (Europe/Dublin). This is a local preparation record, not a participant benchmark result.

| Check | Observed result |
| --- | --- |
| Offline helper suite on Linux, Python 3.12.14 | 9 tests passed with exit code 0 |
| Original fixture baseline | Nine public tests; eight passed and the intended missing-recipient atomicity regression failed |
| Fixture integrity | All four fixture files matched the Workflow Kit example byte for byte |
| Participant result template | Parses as JSON; no-run status retained |

The helper suite exercises fresh preparation, preservation of existing files, the expected baseline, a failing candidate, a focused temporary repair, changed candidate tests, timeout reporting, and rejection of invalid timeout limits. A temporary repaired fixture inside a software test is not a live agent evaluation.

## Hosted publication checks for an earlier revision

[GitHub Actions run 38008089567](https://github.com/Saqlain1999/bob-workflow-evals/actions/runs/38008089567) completed successfully for published commit `7291d345aa9507cf5d4e07a1557959202ea922c6` on 10 October 2026 (UTC). Both helper-test jobs passed on `ubuntu-latest`, using Python 3.10 and 3.12. The recorded test step was **Run helper tests in temporary workspaces**.

These hosted software checks predate Parcel Resume and do not qualify the new
change. They are separate from local preparation and participant benchmarks.
Native Windows/macOS execution, live Bob behavior, and large-repository
evaluations are not established by this record.

Use the [evaluation protocol](docs/protocol.md) to collect an actual participant run. Keep helper test results, participant behavior, and manual acceptance separate.
