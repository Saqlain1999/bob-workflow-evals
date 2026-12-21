# Backend qualification records

These records turn the backend-neutral
[`bob-project-memory-v1`](../fixtures/bob-project-memory/README.md) contract into
reviewable backend-specific gates. A record is not an installer, endorsement,
live Bob result, or production-readiness claim.

Each backend record must pin the reviewed source and release, state its licence,
map every contract behaviour to evidence or a named gap, and keep installation
and execution outside this repository's offline test suite. Preview helpers may
render configuration, but must not write Bob settings, start a server, download
a binary, or call a model.

| Record | Decision | Evidence boundary |
| --- | --- | --- |
| [`engram-v3.8.0`](engram-v3.8.0/README.md) | Security blocker cleared; HTTP runtime qualification deferred | Current stable source and downloaded Linux/amd64 bytes use the fixed dependency; the private session-owned HTTP source gate also blocks cross-project exact-ID reads, ambiguous update 404s, revision conflict and deletion |
| [`engram-v3.7.2`](engram-v3.7.2/README.md) | Superseded and execution-blocked | Historical source-reviewed profile, non-mutating preview, offline adapter policy and response normalizer; its exact binary contains the affected dependency and must not run |
| [`basic-memory-v1.0.0`](basic-memory-v1.0.0/README.md) | Defer pending project confinement | Exact source shows explicit-relation context traversal can expose another project's metadata; preview remains non-mutating and no Basic Memory or Bob execution occurred |
| [`basic-memory-v1.1.0`](basic-memory-v1.1.0/README.md) | Defer; local STDIO confinement still absent | Exact release source adds an internal traversal switch but leaves it enabled by default and unwired for local STDIO; breaking tool names and note-skill trust are recorded without downloading or executing the release |

Use the backend-neutral
[`memory-runtime-trial-v1`](memory-runtime-trial-v1/README.md) protocol for a
later authorized runtime trial. Its fail-closed validator binds a record to one
of these pinned profiles and the same ten contract behaviours. Adding the
protocol does not authorize or perform a download, installation, or execution.
