# Basic Memory v1.1.0 source re-review

This record re-evaluates the exact Basic Memory v1.1.0 release as a candidate
for the project-confined Bob memory journey. It is a source and published-artifact
review only. Basic Memory, its wheel, its skills, and its dependencies were not
downloaded, installed, imported, or executed.

## Reviewed release

- repository: <https://github.com/basicmachines-co/basic-memory>
- tag and commit: `v1.1.0` at
  `51036fbadc850dc1686dcb9c22df76885d153201`
- commit time: 6 December 2026 18:00:37 UTC
- release date: 6 December 2026 UTC
- licence: AGPL-3.0-or-later
- Python requirement: 3.12 or later
- published wheel: `basic_memory-1.1.0-py3-none-any.whl`
- published wheel SHA-256:
  `34038922b28502e047d124728f128740fea82a2dc0eb1ea7267dc19c0baaa80f`
- PyPI provenance binds the wheel to the reviewed GitHub commit and release
  workflow

The exact source files and their Git blob identities are recorded in
[`profile.json`](profile.json). The release changelog, context service and
dependency wiring, context regression, configuration model, project tools, and
skills manual were reviewed. No upstream code or skill content is copied here.

## Findings

### Project confinement is still blocked for local STDIO

v1.1.0 contains the optional cross-project traversal control added after the
v1.0.0 review. That is useful source progress, but it does not clear the Bob
gate. `ContextService` still defaults `cross_project_traversal` to `true` and
describes that default as appropriate for local installs. The ordinary service
wiring constructs it without overriding that argument. The pinned regression
continues to prove that the enabled state expands an explicit relation into the
other project's target and child graph, while only the disabled state prevents
that hydration.

`BASIC_MEMORY_MCP_PROJECT` constrains project routing and project-management
tools, but the reviewed release exposes no local STDIO configuration that
binds the context service's traversal control to `false`. A named project,
project root, or read-only mode therefore does not prove graph-context
confinement. The existing alpha-to-beta disclosure fixture remains a required
pre-execution gate.

### The MCP contract changed

The release removes `bm_project` and `bm_schema` and replaces them with
single-purpose tools. A future preview must start with `bm_project_list`, not
`bm_project(command="list")`, and allowlists or hooks naming the old tools must
be updated deliberately. Read-only mode hides mutation tools but the indexer
can still write frontmatter and run a watcher unless
`BASIC_MEMORY_INDEX_CHANGES=false`; it is not a no-write sandbox by itself.

### Skills add a separate instruction trust boundary

Bundled `memory-*` skills are always served over MCP. Project note skills are
off by default and require a per-project opt-in, which is the right safe
default. If enabled, the note Markdown is served byte-for-byte as instructions,
and the upstream manual explicitly warns that any agent able to write a note
can write a skill. The first Bob trial must therefore keep note skills off and
must not treat bundled-skill discovery as evidence that Bob loaded or followed
them. Any later note-skill evaluation needs a separate writer/reader trust
fixture and explicit activation evidence.

## Decision

**Defer; do not execute, adopt, or repin to v1.1.0.** The release improves
tool discoverability, read-only controls, supply-chain provenance, and the
documentation of skill trust. It does not expose a reviewed fail-closed local
STDIO path for the project-confinement control, so the material cross-project
disclosure blocker remains.

The bounded resolution is unchanged: either a stable release must expose and
default a local STDIO confinement control, or a reviewed project-confined
wrapper must block `bm_context`/`build_context` and filter every cross-project
metadata and content path. The acceptance fixture creates an alpha-authored
relation label distinct from a uniquely named beta target and beta child. An
alpha request may retain its own label, but must reveal no hydrated beta title,
path, external ID, child graph link, or body. Missing confinement or any
disclosure is a stop.

The adjacent [offline wrapper boundary](WRAPPER.md) now implements the first
half of that resolution as a standard-library policy core. It binds four read
tools to one explicit project, blocks graph context and multi-project selectors,
and rejects unknown or cross-project fields from an injected normalized result.
Its source-pinned [MCP normalizer](WRAPPER.md#mcp-framing-and-normalization)
implements the next offline boundary behind an injected byte exchange. It
accepts only newline-delimited `tools/call` responses whose text and structured
payloads agree, maps file-list and entity-search identities into the confined
contract, and rejects the public alpha-to-beta disclosure response. Exact
v1.1.0 `bm_read(output_format="json")` omits the note external ID, so the
normalizer blocks `bm_read` rather than inventing one; projected `bm_find`
fields are likewise outside this record contract. No Basic Memory process is
started and these mapping gaps keep the source gate, adapter registration and
execution authorization blocked.

The reviewed two-step alternative is also blocked. `bm_list` and listing-mode
`bm_find` use the optimized directory service, which omits the file checksum
from its response construction. A listing can supply an external ID, and a
later `bm_read` can supply a checksum and body, but there is no shared revision
token with which to prove that the two responses describe the same accepted
revision. The constructed listing fixtures preserve the exact null checksum;
the normalizer rejects an invented non-null value. This prevents a
time-of-check/time-of-use window from being presented as identity-preserving
read evidence.

## Evidence limits

This record does not establish downloaded-byte identity, dependency closure,
MCP initialization, live tool discovery, runtime response completeness,
`bm_read` identity mapping, Bob compatibility, runtime project separation,
watcher/index behavior, note-skill activation, concurrency, recovery, deletion
convergence, privacy or licence approval, or production readiness. The v1.0.0
protocol pin remains unchanged; v1.1.0 is not an allowed runtime-trial profile.
