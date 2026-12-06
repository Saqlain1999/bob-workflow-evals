# Contributing

This repository contains three small, public coding tasks. Contributions should
improve repeatability or add well-defined tasks, not imply benchmark coverage
that has not been measured.

## Improve the helper or documentation

Use Python 3.10+ and the standard library. Preserve the existing commands and
report semantics unless a change is explicitly documented. Add a meaningful
test for changed behaviour, then run from the repository root:

```sh
python -m unittest discover -s tests -v
```

Keep helper tests separate from fixture tests, which deliberately contain a
baseline failure or acquire known failures during preparation. Do not repair
the original fixtures as incidental cleanup. Tiny Ledger is the default task;
Parcel Resume uses `--task parcel-resume`, and Bob Project Memory uses
`--task project-memory`.

Worker stdout, stderr, unittest diagnostics, and the structured worker report
have documented byte limits. A limit regression must remain an explicit exit-2
non-pass, preserve bounded evidence, drain both process pipes, and cover the
exact-limit boundary. A descendant that inherits a diagnostic write end must not
make the helper block while closing its buffered reader; exercise that condition
under an independent watchdog and clean up the probe explicitly. Do not replace
these limits with silent truncation.

For changes to Parcel Resume, verify that preparation executes its real
historical check, both expected current failures reproduce, protected policy
and note bytes survive, and new/changed runtime files affect the state check.
Keep constructed handoffs, helper checks and live participant observations
distinct. This helper is not an extensible task platform or process sandbox.

For Project Memory, preserve `contract.json`, both project evidence files, and
the trusted tests. Candidate scope is exactly `memory_adapter.py` and
`MEMORY_HANDOFF.md`. Keep hostile stored text inert, cross-project promotion
explicit and sanitized, stale/conflicting evidence non-current, and outage
fallback honest. The local control is not a production backend or live Bob
qualification.

For backend qualification records, pin an exact source commit, release event,
licence, and reviewed asset digest when one exists. Map every Project Memory
behavior to evidence, adapter work, or a named block. Preview helpers must be
non-mutating and must not install or execute a backend, edit global Bob settings,
grant automatic approval, capture transcripts, or turn missing runtime evidence
into a compatibility claim. Package-based records must also expose interpreter
and dependency requirements, avoid unversioned resolution, isolate backend
state, and keep licence obligations distinct from technical compatibility.
Project separation covers metadata as well as note bodies: an explicit relation
must not reveal another project's title, path, external ID, or graph links.
Treat source-supported cross-project traversal as a block until the exact
artifact or reviewed wrapper provides a fail-closed confinement control.

Runtime trial records must use the shared memory protocol, bind to one allowed
profile and exact digest, retain constructed public data and manual approvals,
and record process, file, network, model-download, MCP initialization-instruction
and cleanup observations. Keep the schema exact: missing, misspelled, and
unrecognized fields must fail rather than becoming unchecked evidence.
For an executed result, record the SHA-256 actually observed from the artifact
and a non-secret verification-evidence reference; a Boolean assertion alone is
not downloaded-byte evidence. The observed digest must match the reviewed
profile digest. Keep both observation fields null before execution.
Never turn a structurally valid `not_run`, `incomplete`, or `blocked` record into
a qualification claim. A runtime record does not establish production
readiness. Keep `not_run` free of run, observation-time, host, client-name/version,
trust, side-effect, cleanup, and behavior observations. Every executed record
must name a distinct non-secret host identifier and a valid second-precision
RFC 3339 UTC observation time that does not predate the pinned artifact's
recorded release event. It must also name the observed client
implementation and version; a generic `direct_mcp` category is not a
reproducible client identity. Every executed IBM Bob record, even when blocked
or incomplete, must name an interactive client mode, record
explicit workspace trust, and set the live-observation marker. Non-interactive
Bob Shell is outside this manual-approval protocol. Global, workspace, plugin,
and policy lifecycle hooks must also be disabled; a hook-resolved permission is
not manual approval. Cleanup outcome flags are observations: keep them false
when cleanup was not attempted, or set `attempted=true` and record notes for the
actual cleanup attempt.
An allowed profile may remain available for a reproducible `not_run` binding
while its source gate blocks execution. The protocol must reject every executed
decision for that profile until a reviewed confined artifact or wrapper clears
the named gate; authorization and a matching digest cannot override a source
block.
Likewise, runtime assertions cannot turn source-known `adapter_required` or
`blocked` contract mappings into a backend qualification. Keep execution
available only for incomplete or blocked evidence where the profile permits it.
A later adapter-based qualification needs a reviewed schema that pins the exact
adapter identity and clears each named source gap.
Every runtime record must declare adapter use explicitly. An adapter-backed
record needs an ID, exact source commit and artifact digest matching a reviewed
protocol pin, plus a non-secret identity-evidence reference. Do not hide an
unreviewed adapter behind behavior evidence or decision rationale. Until a
schema reviews an adapter, keep `adapter.used=false` and all identity fields
null; direct backend evidence may still be recorded as incomplete or blocked.
Profile contract mappings are trusted qualification inputs: preserve their exact
three-field shape, contract order, non-empty mechanism, and reviewed status
vocabulary. Unknown, misspelled, empty, or extra mapping values must fail closed;
they cannot silently become evidence that a source gap was cleared.
The runtime protocol also pins the exact bytes of the backend-neutral contract
and each allowed backend profile. Recalculate those SHA-256 values only as part
of an explicit reviewed schema change; never let a local profile or contract edit
change an evidence decision implicitly.
The validator also pins the complete protocol bytes in reviewed code. Any
qualification-policy change therefore requires an explicit protocol schema and
validator pin update; do not make a data-only edit to loosen an evidence gate.

An adapter-policy contribution must keep backend transport separate from policy,
stage a durable pending marker before a mutation, refuse stale local or observed
backend state, and never retry an uncertain write automatically. Offline fake
transport tests are policy evidence only; registering an adapter additionally
requires exact source/artifact pins and same-contract backend execution.

A transport-normalizer contribution must pin both the backend and protocol SDK
source, use strict duplicate-rejecting JSON, bind request and response identity,
accept only reviewed tool and argument shapes, and preserve tool, framing,
parsing, timeout, cancellation, and exchange failures as non-success outcomes.
Synthesized source-derived fixtures must be labeled as such; they are not
captured runtime evidence. Do not add a process launcher or adapter registry
entry until initialization, lifecycle, shutdown, and same-contract execution
have separate review evidence.

Explain the problem, the proposed change, and the observed checks. Avoid
unnecessary package dependencies, model SDKs, credentials, and network calls.

## Propose a task

A task contribution needs:

- A clearly licensed, self-contained starting fixture.
- A task identifier and observable acceptance criteria.
- A reproducible faulty or incomplete baseline.
- A prompt describing the problem without giving the patch.
- Checks that detect the target failure and a manual review checklist.
- A description of what the task does and does not measure.

Keep fixtures small enough to inspect. If a task requires services or special
hardware, state that before anyone begins. Do not claim a task represents
large-repository work merely because it generates many files.

## Submit a participant run

Use `results/result-template.json` and follow `docs/protocol.md`. Report the
condition, client/version information that is actually visible, the prompt,
fresh-start procedure, attempts, interventions, validation evidence, and
limitations. Include failed and abandoned attempts in comparisons.

Use `null` for unavailable measurements. Test time, agent wall time, token usage,
and cost are different measurements. Do not substitute one for another.

Share only material you are entitled to publish. Remove credentials, private
paths, organization data, and conversation content that is not part of the
public exercise. Record any redactions so reviewers understand the evidence
limits. A result report is a claim to review, not a trusted leaderboard entry.

## Licensing and attribution

Your original contribution is offered under this repository's MIT License.
Keep third-party notices intact and identify the source and license of any
copied material. Product names and links do not imply vendor endorsement.
