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

Do not activate it as a Basic Memory process launcher, Bob plugin, general
read-only proxy, or instruction-skill filter. The adjacent parser described
below accepts an injected byte exchange; it does not provide a process or
initialization path. Note skills remain out of scope and must stay disabled in
a future trial.

## Prerequisites and contracts

The input is a reviewed tool name plus an argument object. The output transport
must already have normalized every backend result to the exact envelope and
record fields enforced by
[`basic_memory_v1_1_confinement.py`](../../scripts/basic_memory_v1_1_confinement.py).
Each envelope binds the tool, project and project external ID; each record binds
the project, title, relative path, external ID, optional body, and caller-owned
relation labels. Unknown envelope, identity, workspace, graph, or record fields
fail closed.

The source-pinned transport now supplies only the shapes it can map without
loss. It does not clear the process gate: merely relabelling beta content as
alpha would defeat a structural validator, so same-contract execution and the
disclosure fixture remain essential.

## MCP framing and normalization

[`basic_memory_v1_1_mcp_transport.py`](../../scripts/basic_memory_v1_1_mcp_transport.py)
uses only Python's standard library and accepts a caller-injected single-frame
byte exchange. It emits exactly one UTF-8, LF-terminated JSON-RPC `tools/call`
request, injects `output_format="json"`, serializes request IDs, and accepts
only one bounded LF-terminated response. Duplicate keys, CR or multiple frames,
invalid UTF-8, non-finite numbers, wrong IDs, JSON-RPC/tool errors, unknown
fields and disagreement between FastMCP text and structured content fail closed.

The reviewed Basic Memory functions return a union, so FastMCP 4.2.6 wraps the
structured result under `result`. Directory listings map only file nodes with
non-empty title, path and external ID; directories are not memory records.
Search maps only entity rows with the exact bound project external ID. Graph
rows, arbitrary metadata, projected frontmatter and another project's ID fail.
The checked output is the exact envelope consumed by the confinement policy.

Two source-known gaps remain explicit. Basic Memory v1.1.0's JSON `bm_read`
payload includes title, permalink, file path, content/frontmatter and checksum,
but not the note external ID required by the confined record. The transport
therefore refuses `bm_read` before exchange. `bm_find(fields=...)` can return
arbitrary projected frontmatter that has no reviewed destination in the record
contract and is also refused. No permalink or path is substituted as an
external ID.

A prior `bm_list` or listing-mode `bm_find` result cannot safely fill this gap.
Both tools call the optimized directory service, whose file-node construction
omits the checksum even though the response schema permits that optional field.
The exact v1.1 response therefore carries an external ID but no accepted-revision
token to compare with `bm_read`'s checksum. A list-then-read sequence could race a
change or bind an unconfirmed identifier to a different revision. The fixtures keep
that checksum `null`, and the normalizer rejects a non-null value as outside the
reviewed release shape. `bm_read` stays excluded until one response or an atomic
backend operation supplies both identity and accepted revision.

The four JSONL responses under `fixtures/` are constructed from the pinned
public result schemas and FastMCP/MCP source. They are not captured runtime
output. Three demonstrate the accepted listing/find/search shapes; listing and
find file nodes deliberately carry a null checksum because that is the
optimized v1.1 directory response. The fourth
contains a uniquely named beta result and must fail before it reaches the
policy. Passing these offline fixtures proves parser behavior, not a Basic
Memory server response.

## Handoff, stop, and recovery

The policy returns a checked result or raises a fail-closed error. An exchange
exception or mapping gap becomes `BackendUnavailable` at the policy boundary;
callers must report the repository evidence path rather than inventing recall.
Stop before execution if project identity is missing, a tool or field is
outside the mapped subset, a response cannot be mapped without loss, or any
beta identity/content appears.

The public acceptance fixture keeps an alpha-authored relation label but gives
the beta target and child unique identities. Alpha may retain its own label. It
must reveal no hydrated beta title, path, external ID, child graph link, or
body. There is no write or retry path in this slice, so recovery is to discard
the failed result, preserve evidence, and correct the reviewed normalizer or
source boundary before retrying.

## Safe installation, update, and removal

The policy and parser use only Python's standard library and have no installer.
Copying or registering them as a live adapter is not approved. Update requires
re-reviewing the exact Basic Memory, FastMCP and MCP SDK sources, argument
shapes, output mapping and fixtures, then rerunning the complete suite. Removal
is deletion of the repository-authored modules, fixtures and tests; they create
no backend, project, user-setting, hook, credential, or cache state.

## Reviewed source and evidence limits

The boundary was designed against Basic Memory v1.1.0 at commit
`51036fbadc850dc1686dcb9c22df76885d153201`, released 6 December 2026 under
AGPL-3.0-or-later. Exact reviewed Git blobs are recorded in `profile.json`,
including `bm_read`, `bm_list`, `bm_find`, `bm_search`, and `bm_context`.

Additional reviewed source pins are recorded in `profile.json`: Basic Memory's
server/CLI, tool, note-read and directory schemas; FastMCP 4.2.6 result wrapping;
and MCP Python SDK 2.3.0 newline stdio framing. Offline tests establish request
allowlisting, strict framing, text/structured agreement, project binding,
traversal refusal, alpha result preservation, beta disclosure rejection,
explicit `bm_read`/projection gaps and honest transport failure. They do not
establish downloaded-wheel identity, dependency closure, runtime response
completeness, MCP initialization, runtime tool behavior, Bob compatibility,
watcher/index side effects, skill discovery, privacy/licence approval, or
production readiness. The v1.1.0 decision remains defer/no execution/no
adoption.
