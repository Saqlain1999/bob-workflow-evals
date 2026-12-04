# Result records

No participant run or aggregate benchmark result is included yet.

Copy `result-template.json` for each real run. Keep unknown values as `null` and
retain `not_run` or `not_assessed` until evidence exists. The template itself is
not a result.

The template defaults to Tiny Ledger. For Parcel Resume, set `task_id` to
`parcel-resume-v1`, update `procedure.exact_prompt_file` to
`tasks/parcel-resume/AGENT_PROMPT.md`, and identify the checkpoint origin as
`constructed_by_preparation_helper`. Use `recovery` to link the real historical
check, preparation record and file fingerprints. Keep checkpoint usefulness
and observed stale-evidence rechecking `not_assessed` until a human can support
those findings. A helper pass alone is not that observation.

The offline helper writes a separate evidence report for baseline and candidate
checks. Reference those reports from the participant record; do not confuse
their test duration with the agent's task duration.

Generated local workspaces and reports can live under the git-ignored `runs/`
directory. Before contributing a record, remove credentials, confidential code,
private paths, and unrelated conversation content. Explain redactions and
include enough evidence to assess the specific claim. Review the participant's
code and test changes before recording manual acceptance.

Memory backend runtime evidence uses the separate
[`memory-runtime-trial-template.json`](memory-runtime-trial-template.json) and
the [runtime protocol](../qualifications/memory-runtime-trial-v1/README.md).
That template is not participant evidence and defaults to an unauthorized,
unexecuted Engram v3.7.2 result. Rebind all profile, qualification, commit and
asset-digest fields together to inspect Basic Memory v1.0.0 as `not_run`; its
source gate blocks every executed decision until project confinement is
reviewed. Superseded profiles are rejected. Validate a completed copy outside
the candidate workspace; the validator confirms claim consistency, rejects
duplicate JSON object names, and rejects fields outside the reviewed schema
rather than ignoring typoed or extra claims. A `not_run` record cannot carry
run, observation-time, host, client-name/version, trust, side-effect, cleanup,
or behavior observations. Every executed record must name a distinct
non-secret host identifier, a valid second-precision RFC 3339 UTC observation
time at or after the pinned artifact's recorded release, and the observed
client implementation and version. A generic client category is not a
reproducible client identity. The
source section must also record the lowercase SHA-256 actually observed from
the artifact and a non-secret evidence reference for that verification; the
observed digest must equal the reviewed profile digest. A Boolean verification
claim alone is rejected. The validator does not run or qualify a backend. The
record also declares adapter use explicitly. Adapter-backed evidence requires
an ID, source commit and artifact digest matching a reviewed protocol pin plus a
non-secret identity-evidence reference. Schema 12 reviews no adapter, so an
adapter-use claim is rejected; direct backend evidence keeps the adapter fields
null. The current schema also requires
lifecycle hooks to be disabled so a permission hook cannot substitute for a
manual approval. Cleanup outcomes are
valid only when `cleanup.attempted=true`; an unattempted cleanup cannot claim
that processes stopped, files were removed, or machine state was cleaned.
Engram execution can currently produce only incomplete or blocked evidence:
its pinned profile still marks three behaviors `adapter_required` and revision
conflict refusal `blocked`. A structurally complete runtime assertion cannot
override those source findings. A later `qualified` adapter result requires a
reviewed schema that pins the adapter identity and clears each named gap.
The profile mapping itself is fail-closed evidence: every entry must retain the
reviewed three fields, a non-empty candidate mechanism, contract order, and a
status from the protocol vocabulary. A typo or unreviewed field cannot become a
qualification escape hatch.
The protocol additionally pins the exact SHA-256 of the contract and both
profiles. Even an allowed status such as `runtime_evidence_required` cannot be
substituted locally for a reviewed gap without an explicit schema and pin change.
The validator also code-pins the complete protocol: changing eligibility or
safeguard policy in JSON alone invalidates the protocol before record evaluation.
