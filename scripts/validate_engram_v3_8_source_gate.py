#!/usr/bin/env python3
"""Validate the reviewed, non-executing Engram v3.8.0 HTTP source gate."""

from __future__ import annotations

import json
import re
import sys
from pathlib import Path


class SourceGateError(ValueError):
    """The source profile does not match the reviewed fail-closed boundary."""


ROOT_KEYS = [
    "schema_version", "backend", "qualification_id", "decision", "evidence_level",
    "execution_allowed", "source", "candidate_transport", "operations", "source_facts",
    "contract_mapping", "activation", "stop_conditions", "unverified",
]
SOURCE_KEYS = ["repository", "tag", "commit", "release_published_utc", "license", "reviewed_paths"]
TRANSPORT_KEYS = [
    "kind", "contract_id", "contract_revision", "contract_digest", "bind",
    "authentication", "child_lifetime", "shared_http_allowed", "reason",
]
OPERATION_NAMES = [
    "mem_context", "mem_get_observation", "mem_save", "mem_search", "mem_timeline", "mem_update",
]
BEHAVIORS = [
    "fresh-session recall", "project separation", "explicit sanitized promotion",
    "supersession with history", "source freshness", "revision conflict refusal",
    "interrupted-write recovery", "hostile content remains untrusted data",
    "direct and indexed deletion", "honest backend-outage degradation",
]
STATUSES = {"runtime_evidence_required", "adapter_required", "blocked_by_source"}
SHA40 = re.compile(r"[0-9a-f]{40}")
REVIEWED_PATHS = [
    ("plugin/pi/core-http-v1.json", "c50516b02857ec07811d63d1c8bd3ad0c09e02e3"),
    ("internal/server/core_contract.go", "92520a2139b9a28bd8f3ff961b77abebbf48edaf"),
    ("internal/server/runtime_contract.go", "b1376a31995b2527c8fe7fb01a20f0e06293d5a0"),
    ("internal/server/server.go", "70e679b20c321fc82e3a11507b3a2c77e1bb67cf"),
    ("internal/store/store.go", "4c36c2bd9ae3e0f779e2562aac4c5a08665a686b"),
    ("internal/mcp/read_parity_test.go", "9593fa68bb21d762ae721fc362d9e6518c9a197c"),
    ("docs/RUNTIME-CONTRACT.md", "fbfb2958fe2df68c42f7a442d389a10041ae08f2"),
    ("docs/PI-TOOL-PROJECTIONS.md", "e61219d30de55ccdeabbbfe03920801a50fba6a9"),
    ("plugin/pi/index.ts", "e743b7f1f0daee97ad249cbc8d9ee0d9d326a7b2"),
    ("plugin/pi/README.md", "1e042f2c6b359fca3676f5ba8beab412edf7a1dc"),
    ("cmd/engram/main.go", "97750e47b10b99833dba782b43edaff83e870b40"),
    ("cmd/engram/serve_owned_test.go", "6110ab8ebf3815252c237ba8841cb73dc96fb59f"),
]


def exact_keys(value: dict[str, object], expected: list[str], label: str) -> None:
    if list(value) != expected:
        raise SourceGateError(f"{label} fields differ")


def load_json(path: Path) -> dict[str, object]:
    def reject_duplicate(pairs: list[tuple[str, object]]) -> dict[str, object]:
        result: dict[str, object] = {}
        for key, value in pairs:
            if key in result:
                raise SourceGateError(f"duplicate field: {key}")
            result[key] = value
        return result

    try:
        value = json.loads(path.read_text(encoding="utf-8"), object_pairs_hook=reject_duplicate)
    except (OSError, UnicodeError, json.JSONDecodeError) as error:
        raise SourceGateError(f"profile cannot be read: {error}") from error
    if not isinstance(value, dict):
        raise SourceGateError("profile root must be an object")
    return value


def validate(profile: dict[str, object]) -> None:
    exact_keys(profile, ROOT_KEYS, "root")
    if (
        profile["schema_version"] != 1
        or profile["backend"] != "Engram"
        or profile["qualification_id"] != "engram-v3.8.0-http-source-gate"
        or profile["decision"] != "defer_runtime_trial"
        or profile["evidence_level"] != "source_reviewed_contract_only"
        or profile["execution_allowed"] is not False
    ):
        raise SourceGateError("root decision boundary differs")

    source = profile["source"]
    if not isinstance(source, dict):
        raise SourceGateError("source must be an object")
    exact_keys(source, SOURCE_KEYS, "source")
    if (
        source["repository"] != "https://github.com/Gentleman-Programming/engram"
        or source["tag"] != "v3.8.0"
        or source["commit"] != "f575a0bbf96fb61a01fa94e8f59642d67cdc544c"
        or source["release_published_utc"] != "2026-12-16T21:31:43Z"
        or source["license"] != "MIT"
        or not isinstance(source["reviewed_paths"], list)
        or len(source["reviewed_paths"]) != 12
    ):
        raise SourceGateError("source identity differs")
    observed_paths = []
    for item in source["reviewed_paths"]:
        if not isinstance(item, dict) or list(item) != ["path", "blob"]:
            raise SourceGateError("reviewed path shape differs")
        if not isinstance(item["path"], str) or not item["path"] or SHA40.fullmatch(str(item["blob"])) is None:
            raise SourceGateError("reviewed path identity differs")
        observed_paths.append((item["path"], item["blob"]))
    if observed_paths != REVIEWED_PATHS:
        raise SourceGateError("reviewed source pins differ")

    transport = profile["candidate_transport"]
    if not isinstance(transport, dict):
        raise SourceGateError("candidate transport must be an object")
    exact_keys(transport, TRANSPORT_KEYS, "candidate transport")
    if (
        transport["kind"] != "session_owned_loopback_http"
        or transport["contract_id"] != "engram.core-http/v1"
        or transport["contract_revision"] != 1
        or transport["contract_digest"] != "a8bb97563ad8a869d077eac412b6b091cabf98bebf95f9308eea12341f4b330f"
        or transport["bind"] != "ephemeral_loopback_only"
        or transport["authentication"] != "fresh_private_256_bit_bearer_token"
        or transport["child_lifetime"] != "non_detached_stdin_owned"
        or transport["shared_http_allowed"] is not False
        or not isinstance(transport["reason"], str)
        or not transport["reason"]
    ):
        raise SourceGateError("candidate transport boundary differs")

    operations = profile["operations"]
    if not isinstance(operations, list) or [item.get("name") for item in operations if isinstance(item, dict)] != OPERATION_NAMES:
        raise SourceGateError("operation set or order differs")
    expected = {
        "mem_context": [("GET", "/context", "context/v1")],
        "mem_get_observation": [("GET", "/observations/{id}", "observation-get/v1")],
        "mem_save": [("POST", "/observations", "observation-add/v1"), ("GET", "/observations/save-result", "observation-save-result/v1")],
        "mem_search": [("GET", "/search", "search/v1")],
        "mem_timeline": [("GET", "/timeline", "timeline/v1")],
        "mem_update": [("PATCH", "/observations/{id}", "observation-update/v1")],
    }
    for operation in operations:
        if not isinstance(operation, dict) or list(operation) != ["name", "bindings"]:
            raise SourceGateError("operation shape differs")
        bindings = operation["bindings"]
        if not isinstance(bindings, list):
            raise SourceGateError("operation bindings must be a list")
        observed = []
        for binding in bindings:
            if not isinstance(binding, dict) or list(binding) != ["method", "path", "server_contract"]:
                raise SourceGateError("binding shape differs")
            observed.append((binding["method"], binding["path"], binding["server_contract"]))
        if observed != expected[operation["name"]]:
            raise SourceGateError(f"binding differs: {operation['name']}")

    facts = profile["source_facts"]
    expected_facts = {
        "update_required_query": ["expected_project"],
        "expected_project_is_revision_token": False,
        "save_operation_id_receipt": True,
        "update_operation_id_receipt": False,
        "core_exposes_delete": False,
        "contract_certifies_response_shapes": False,
        "observation_get_honors_project_selector": False,
        "compact_search_honors_project_selector": True,
        "timeline_honors_project_selector": True,
        "core_all_projects_selector_exists": True,
        "direct_observation_get_allowed_in_confined_adapter": False,
        "update_unclassified_error_status": 404,
        "update_404_proves_observation_absent": False,
        "stored_content_is_trusted_instruction": False,
    }
    if not isinstance(facts, dict) or list(facts) != list(expected_facts):
        raise SourceGateError("source fact shape differs")
    if facts != expected_facts:
        raise SourceGateError("source facts differ")

    mappings = profile["contract_mapping"]
    if not isinstance(mappings, list) or len(mappings) != len(BEHAVIORS):
        raise SourceGateError("contract mapping count differs")
    for expected_behavior, mapping in zip(BEHAVIORS, mappings):
        if not isinstance(mapping, dict) or list(mapping) != ["behavior", "candidate_mechanism", "status"]:
            raise SourceGateError("contract mapping shape differs")
        if mapping["behavior"] != expected_behavior or not isinstance(mapping["candidate_mechanism"], str) or not mapping["candidate_mechanism"]:
            raise SourceGateError("contract mapping identity differs")
        if mapping["status"] not in STATUSES:
            raise SourceGateError("contract mapping status differs")
    status_by_behavior = {item["behavior"]: item["status"] for item in mappings}
    if status_by_behavior["revision conflict refusal"] != "blocked_by_source":
        raise SourceGateError("revision conflict must remain source-blocked")
    if status_by_behavior["direct and indexed deletion"] != "blocked_by_source":
        raise SourceGateError("deletion must remain source-blocked")
    separation = next(item for item in mappings if item["behavior"] == "project separation")
    if separation["status"] != "adapter_required" or "blocks mem_get_observation" not in separation["candidate_mechanism"]:
        raise SourceGateError("cross-project exact-ID reads must remain blocked")
    outage = next(item for item in mappings if item["behavior"] == "honest backend-outage degradation")
    if outage["status"] != "adapter_required" or "never as proof of absence" not in outage["candidate_mechanism"]:
        raise SourceGateError("ambiguous update 404 must fail closed")

    activation = profile["activation"]
    if not isinstance(activation, dict) or list(activation) != ["activates_for", "does_not_activate"]:
        raise SourceGateError("activation must be an object")
    if (
        not isinstance(activation["activates_for"], str)
        or not activation["activates_for"]
        or not isinstance(activation["does_not_activate"], list)
        or not activation["does_not_activate"]
        or any(not isinstance(item, str) or not item for item in activation["does_not_activate"])
    ):
        raise SourceGateError("activation boundary differs")
    for key in ("stop_conditions", "unverified"):
        value = profile[key]
        if not isinstance(value, list) or not value or any(not isinstance(item, str) or not item for item in value):
            raise SourceGateError(f"{key} must be a non-empty string list")


def main(argv: list[str]) -> int:
    if len(argv) != 2:
        print("usage: validate_engram_v3_8_source_gate.py PROFILE.json", file=sys.stderr)
        return 2
    try:
        validate(load_json(Path(argv[1])))
    except SourceGateError as error:
        print(f"invalid: {error}", file=sys.stderr)
        return 1
    print("valid: source-reviewed and execution-blocked")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv))
