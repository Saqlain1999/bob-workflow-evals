# Project-confined read-wrapper boundary

This offline policy core narrows the reviewed Basic Memory v1.1.0 source into a
single-project, read-only contract. It addresses the concrete adoption blocker:
the release's local STDIO path does not fail-close graph traversal across
projects. It does **not** download, import, start, initialize, or communicate
with Basic Memory.

## Activation and non-activation

Activate the policy only after a caller has selected one explicit project and
its exact external ID and a non-empty frozen set of reviewed project-local root
folders. The allowlist is `bm_read`, `bm_list`, `bm_find`, and `bm_search`.
Every call must explicitly repeat the same project. Multi-segment request and
result paths must start in one of those roots, so another project prefix cannot
be treated as a folder. The policy
blocks `bm_context`/`build_context`, project enumeration and management,
`bm_recent`, schema tools, mutations, unknown tools, multi-project search,
memory URLs, absolute paths, parent traversal, and unknown arguments before an
injected transport is called.

Do not activate it as a Basic Memory process launcher, MCP parser, Bob plugin,
general read-only proxy, or instruction-skill filter. It provides none of those
functions. Note skills remain out of scope and must stay disabled in a future
trial.

## Prerequisites and contracts

The input is a reviewed tool name plus an argument object. The output transport
must already have normalized every backend result to the exact envelope and
record fields enforced by
[`basic_memory_v1_1_confinement.py`](../../scripts/basic_memory_v1_1_confinement.py).
Each envelope binds the tool, project and project external ID; each record binds
the project, title, relative path, external ID, optional body, and caller-owned
relation labels. Unknown envelope, identity, workspace, graph, or record fields
fail closed.

That normalized transport is intentionally absent. Before process use, a
separate source-pinned parser must prove that every identity-bearing v1.1.0 MCP
field maps into this contract. Merely relabelling beta content as alpha would
defeat a structural validator, so same-contract execution and the disclosure
fixture remain essential.

## Handoff, stop, and recovery

The policy returns a checked result or raises a fail-closed error. A transport
exception is `BackendUnavailable`; callers must report the repository evidence
path rather than inventing recall. Stop before execution if project identity is
missing, a tool or field is outside the allowlist, a response cannot be mapped
without loss, or any beta identity/content appears.

The public acceptance fixture keeps an alpha-authored relation label but gives
the beta target and child unique identities. Alpha may retain its own label. It
must reveal no hydrated beta title, path, external ID, child graph link, or
body. There is no write or retry path in this slice, so recovery is to discard
the failed result, preserve evidence, and correct the reviewed normalizer or
source boundary before retrying.

## Safe installation, update, and removal

The policy uses only Python's standard library and has no installer. Copying or
registering it as a live adapter is not approved. Update requires re-reviewing
the exact Basic Memory source, argument shapes and output mapping, then rerunning
the complete suite. Removal is deletion of the repository-authored module and
tests; it creates no backend, project, user-setting, hook, credential, or cache
state.

## Reviewed source and evidence limits

The boundary was designed against Basic Memory v1.1.0 at commit
`51036fbadc850dc1686dcb9c22df76885d153201`, released 6 December 2026 under
AGPL-3.0-or-later. Exact reviewed Git blobs are recorded in `profile.json`,
including `bm_read`, `bm_list`, `bm_find`, `bm_search`, and `bm_context`.

Offline tests establish request allowlisting, project binding, traversal
refusal, strict normalized result shape, alpha-label preservation, beta
disclosure rejection, and honest transport failure. They do not establish
downloaded-wheel identity, dependency closure, response-normalizer completeness,
MCP initialization, runtime tool behavior, Bob compatibility, watcher/index
side effects, skill discovery, privacy/licence approval, or production
readiness. The v1.1.0 decision remains defer/no execution/no adoption.
