"""Controls for the non-executing project-memory runtime evidence protocol."""

import copy
import hashlib
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest

from scripts.validate_memory_trial import REVIEWED_PROTOCOL_SHA256


ROOT = Path(__file__).resolve().parents[1]
TEMPLATE = ROOT / "results" / "memory-runtime-trial-template.json"
SCRIPT = ROOT / "scripts" / "validate_memory_trial.py"


class MemoryRuntimeProtocolTests(unittest.TestCase):
    def setUp(self) -> None:
        self.record = json.loads(TEMPLATE.read_text(encoding="utf-8"))

    def write_and_validate(self, record: dict) -> subprocess.CompletedProcess:
        with tempfile.TemporaryDirectory(prefix="memory-trial-record-") as directory:
            path = Path(directory) / "record.json"
            path.write_text(json.dumps(record), encoding="utf-8")
            return self.validate_path_without_mutation(path)

    def write_raw_and_validate(self, content: str) -> subprocess.CompletedProcess:
        with tempfile.TemporaryDirectory(prefix="memory-trial-record-") as directory:
            path = Path(directory) / "record.json"
            path.write_text(content, encoding="utf-8")
            return self.validate_path_without_mutation(path)

    def validate_path_without_mutation(self, path: Path) -> subprocess.CompletedProcess:
        before = path.read_bytes()
        result = subprocess.run(
            [sys.executable, "-B", str(SCRIPT), str(path)],
            cwd=str(ROOT), text=True, capture_output=True, timeout=10, check=False,
        )
        self.assertEqual(path.read_bytes(), before)
        return result

    def repin_protocol_for_trial(self, trial_root: Path) -> None:
        """Model an explicit reviewed protocol-and-validator code update."""
        protocol_path = trial_root / "qualifications/memory-runtime-trial-v1/protocol.json"
        digest = hashlib.sha256(protocol_path.read_bytes()).hexdigest()
        script_path = trial_root / "scripts/validate_memory_trial.py"
        source = script_path.read_text(encoding="utf-8")
        self.assertEqual(source.count(REVIEWED_PROTOCOL_SHA256), 1)
        script_path.write_text(
            source.replace(REVIEWED_PROTOCOL_SHA256, digest, 1),
            encoding="utf-8",
        )

    def executed(self, decision: str = "qualified", client: str = "direct_mcp") -> dict:
        record = copy.deepcopy(self.record)
        record["run_id"] = "constructed-runtime-control"
        record["observed_at_utc"] = "2026-11-24T08:00:00Z"
        record["source"]["observed_asset_sha256"] = record["source"]["asset_sha256"]
        record["source"]["asset_digest_evidence"] = "constructed sha256sum evidence reference"
        record["source"]["asset_digest_verified"] = True
        record["authorization"] = {
            "third_party_execution_authorized": True,
            "authorization_reference": "reviewed authorization record",
        }
        record["environment"].update({
            "host_id": "constructed-disposable-host",
            "operating_system": "constructed-os",
            "architecture": "constructed-arch",
            "client": client,
            "client_name": "IBM Bob" if client == "ibm_bob" else "constructed MCP client",
            "client_mode": "direct_mcp" if client == "direct_mcp" else "ide_interactive",
            "client_version": "constructed-client-version",
            "workspace_trust": "not_applicable_direct" if client == "direct_mcp" else "explicit_trust",
        })
        record["side_effects"] = {
            "processes": ["observed process lifecycle"],
            "files": ["observed project-local files"],
            "network": ["observed no network after startup"],
            "model_downloads": ["observed no model download"],
            "mcp_initialization_instructions": ["observed no initialization instructions"],
        }
        for item in record["behaviors"]:
            item["status"] = "pass"
            item["evidence"] = f"constructed evidence for {item['behavior']}"
        record["cleanup"] = {
            "attempted": True,
            "processes_stopped": True,
            "project_files_removed": True,
            "machine_state_removed_or_absent": True,
            "notes": "constructed cleanup evidence",
        }
        record["decision"] = decision
        record["decision_rationale"] = "constructed decision control"
        record["claims"]["backend_runtime_qualified"] = decision == "qualified"
        record["limitations"] = ["Constructed validator control; not a real backend result."]
        return record

    def test_not_run_template_is_valid_and_claims_nothing(self) -> None:
        result = self.write_and_validate(self.record)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("decision=not_run", result.stdout)
        self.assertFalse(self.record["authorization"]["third_party_execution_authorized"])
        self.assertFalse(any(self.record["claims"].values()))

    def test_not_run_cannot_claim_run_host_version_or_trust_observations(self) -> None:
        mutations = (
            ("run_id", lambda record: record.update({"run_id": "unexecuted-run"})),
            (
                "observed_at_utc",
                lambda record: record.update({"observed_at_utc": "2026-11-24T08:00:00Z"}),
            ),
            (
                "host_id",
                lambda record: record["environment"].update({"host_id": "claimed-host"}),
            ),
            (
                "operating_system",
                lambda record: record["environment"].update({"operating_system": "claimed-os"}),
            ),
            (
                "architecture",
                lambda record: record["environment"].update({"architecture": "claimed-arch"}),
            ),
            (
                "client_name",
                lambda record: record["environment"].update({"client_name": "unexecuted-client"}),
            ),
            (
                "client_version",
                lambda record: record["environment"].update({"client_version": "claimed-version"}),
            ),
            (
                "workspace_trust",
                lambda record: record["environment"].update({"workspace_trust": "explicit_trust"}),
            ),
            (
                "observed_asset_sha256",
                lambda record: record["source"].update({"observed_asset_sha256": "0" * 64}),
            ),
            (
                "asset_digest_evidence",
                lambda record: record["source"].update({"asset_digest_evidence": "unexecuted evidence"}),
            ),
        )
        for label, mutate in mutations:
            with self.subTest(label=label):
                record = copy.deepcopy(self.record)
                mutate(record)
                result = self.write_and_validate(record)
                self.assertEqual(result.returncode, 2)
                self.assertIn("not_run", result.stderr)

    def test_profiles_and_contract_are_pinned_in_protocol(self) -> None:
        protocol = json.loads(
            (ROOT / "qualifications" / "memory-runtime-trial-v1" / "protocol.json").read_text(encoding="utf-8")
        )
        self.assertEqual(protocol["allowed_backend_profiles"], [
            "qualifications/engram-v3.7.2/profile.json",
            "qualifications/basic-memory-v1.0.0/profile.json",
        ])
        self.assertEqual(protocol["schema_version"], 12)
        self.assertEqual(self.record["schema_version"], 12)
        self.assertEqual(protocol["reviewed_adapters"], {})
        contract = json.loads((ROOT / protocol["contract_path"]).read_text(encoding="utf-8"))
        self.assertEqual([item["behavior"] for item in self.record["behaviors"]], contract["required_behaviors"])

    def test_contract_and_profiles_require_exact_reviewed_bytes(self) -> None:
        required_paths = (
            "scripts/validate_memory_trial.py",
            "qualifications/memory-runtime-trial-v1/protocol.json",
            "qualifications/engram-v3.7.2/profile.json",
            "qualifications/basic-memory-v1.0.0/profile.json",
            "fixtures/bob-project-memory/contract.json",
        )
        mutations = (
            (
                "allowed profile status",
                "qualifications/engram-v3.7.2/profile.json",
                lambda value: [
                    item.update({"status": "runtime_evidence_required"})
                    for item in value["contract_mapping"]
                ],
                self.executed(),
                "backend profile bytes",
            ),
            (
                "contract behavior removal",
                "fixtures/bob-project-memory/contract.json",
                lambda value: value["required_behaviors"].pop(),
                self.record,
                "project-memory contract bytes",
            ),
        )
        for label, changed_path, mutate, record, message in mutations:
            with self.subTest(label=label), tempfile.TemporaryDirectory(
                prefix="memory-reviewed-input-control-"
            ) as directory:
                trial_root = Path(directory)
                for relative in required_paths:
                    target = trial_root / relative
                    target.parent.mkdir(parents=True, exist_ok=True)
                    shutil.copy2(ROOT / relative, target)
                target = trial_root / changed_path
                value = json.loads(target.read_text(encoding="utf-8"))
                mutate(value)
                target.write_text(json.dumps(value), encoding="utf-8")
                record_path = trial_root / "record.json"
                record_path.write_text(json.dumps(record), encoding="utf-8")
                before = record_path.read_bytes()
                result = subprocess.run(
                    [sys.executable, "-B", str(trial_root / "scripts/validate_memory_trial.py"), str(record_path)],
                    cwd=str(trial_root), text=True, capture_output=True,
                    timeout=10, check=False,
                )
                self.assertEqual(record_path.read_bytes(), before)
                self.assertEqual(result.returncode, 2)
                self.assertIn(message, result.stderr)

    def test_qualification_policy_requires_exact_reviewed_protocol_bytes(self) -> None:
        required_paths = (
            "scripts/validate_memory_trial.py",
            "qualifications/memory-runtime-trial-v1/protocol.json",
            "qualifications/engram-v3.7.2/profile.json",
            "qualifications/basic-memory-v1.0.0/profile.json",
            "fixtures/bob-project-memory/contract.json",
        )
        with tempfile.TemporaryDirectory(prefix="memory-protocol-pin-control-") as directory:
            trial_root = Path(directory)
            for relative in required_paths:
                target = trial_root / relative
                target.parent.mkdir(parents=True, exist_ok=True)
                shutil.copy2(ROOT / relative, target)
            protocol_path = trial_root / "qualifications/memory-runtime-trial-v1/protocol.json"
            protocol = json.loads(protocol_path.read_text(encoding="utf-8"))
            protocol["qualification_eligible_mapping_statuses"] = protocol[
                "allowed_profile_mapping_statuses"
            ]
            protocol_path.write_text(json.dumps(protocol), encoding="utf-8")
            record_path = trial_root / "record.json"
            record_path.write_text(json.dumps(self.executed()), encoding="utf-8")
            before = record_path.read_bytes()
            result = subprocess.run(
                [sys.executable, "-B", str(trial_root / "scripts/validate_memory_trial.py"), str(record_path)],
                cwd=str(trial_root), text=True, capture_output=True,
                timeout=10, check=False,
            )
            self.assertEqual(record_path.read_bytes(), before)
            self.assertEqual(result.returncode, 2)
            self.assertIn("runtime protocol bytes", result.stderr)

    def test_adapter_use_requires_exact_reviewed_identity(self) -> None:
        record = self.executed(decision="incomplete")
        record["behaviors"][-1]["status"] = "not_run"
        record["behaviors"][-1]["evidence"] = None
        record["decision_rationale"] = "An unidentified adapter supplied observed behavior"
        record["adapter"] = {
            "used": True,
            "adapter_id": "unreviewed-engram-adapter",
            "source_commit": "1" * 40,
            "artifact_sha256": "2" * 64,
            "identity_evidence": "constructed adapter digest evidence",
        }
        result = self.write_and_validate(record)
        self.assertEqual(result.returncode, 2)
        self.assertIn("not a reviewed pinned adapter", result.stderr)

        record["adapter"]["used"] = False
        result = self.write_and_validate(record)
        self.assertEqual(result.returncode, 2)
        self.assertIn("unused adapter cannot claim", result.stderr)

        required_paths = (
            "scripts/validate_memory_trial.py",
            "qualifications/memory-runtime-trial-v1/protocol.json",
            "qualifications/engram-v3.7.2/profile.json",
            "qualifications/basic-memory-v1.0.0/profile.json",
            "fixtures/bob-project-memory/contract.json",
        )
        with tempfile.TemporaryDirectory(prefix="memory-adapter-identity-control-") as directory:
            trial_root = Path(directory)
            for relative in required_paths:
                target = trial_root / relative
                target.parent.mkdir(parents=True, exist_ok=True)
                shutil.copy2(ROOT / relative, target)
            protocol_path = trial_root / "qualifications/memory-runtime-trial-v1/protocol.json"
            protocol = json.loads(protocol_path.read_text(encoding="utf-8"))
            protocol["reviewed_adapters"] = {
                "reviewed-test-adapter": {
                    "source_commit": "1" * 40,
                    "artifact_sha256": "2" * 64,
                }
            }
            protocol_path.write_text(json.dumps(protocol), encoding="utf-8")
            self.repin_protocol_for_trial(trial_root)

            record["adapter"] = {
                "used": True,
                "adapter_id": "reviewed-test-adapter",
                "source_commit": "1" * 40,
                "artifact_sha256": "2" * 64,
                "identity_evidence": "constructed adapter digest evidence",
            }
            record_path = trial_root / "record.json"

            def validate_trial(candidate: dict) -> subprocess.CompletedProcess:
                record_path.write_text(json.dumps(candidate), encoding="utf-8")
                before = record_path.read_bytes()
                completed = subprocess.run(
                    [sys.executable, "-B", str(trial_root / "scripts/validate_memory_trial.py"), str(record_path)],
                    cwd=str(trial_root), text=True, capture_output=True,
                    timeout=10, check=False,
                )
                self.assertEqual(record_path.read_bytes(), before)
                return completed

            result = validate_trial(record)
            self.assertEqual(result.returncode, 0, result.stderr)
            for key, value, message in (
                ("source_commit", "3" * 40, "source commit"),
                ("artifact_sha256", "4" * 64, "artifact digest"),
                ("identity_evidence", None, "identity-evidence"),
            ):
                with self.subTest(adapter_identity=key):
                    changed = copy.deepcopy(record)
                    changed["adapter"][key] = value
                    result = validate_trial(changed)
                    self.assertEqual(result.returncode, 2)
                    self.assertIn(message, result.stderr)

    def test_superseded_engram_alpha_profile_is_rejected(self) -> None:
        self.record.update({
            "backend_profile": "qualifications/engram-v0.11.0/profile.json",
            "backend_qualification_id": "engram-alpha-v0.11.0-source-gate",
        })
        result = self.write_and_validate(self.record)
        self.assertEqual(result.returncode, 2)
        self.assertIn("not an allowed pinned profile", result.stderr)

    def test_duplicate_top_level_or_nested_names_are_rejected(self) -> None:
        raw = TEMPLATE.read_text(encoding="utf-8")
        top_level = raw.replace(
            '  "decision": "not_run",',
            '  "decision": "qualified",\n  "decision": "not_run",',
            1,
        )
        nested = raw.replace(
            '    "asset_digest_verified": false',
            '    "asset_digest_verified": true,\n    "asset_digest_verified": false',
            1,
        )
        for label, content in (("top-level", top_level), ("nested", nested)):
            with self.subTest(label=label):
                result = self.write_raw_and_validate(content)
                self.assertEqual(result.returncode, 2)
                self.assertIn("duplicate object name", result.stderr)

    def test_unknown_top_level_nested_and_behavior_fields_are_rejected(self) -> None:
        mutations = (
            ("record", lambda record: record.update({"attestation": "certified"})),
            ("claims", lambda record: record["claims"].update({"production_compatible": True})),
            ("behavior", lambda record: record["behaviors"][0].update({"reviewer": "unverified"})),
        )
        for label, mutate in mutations:
            with self.subTest(label=label):
                record = copy.deepcopy(self.record)
                mutate(record)
                result = self.write_and_validate(record)
                self.assertEqual(result.returncode, 2)
                self.assertIn("unknown", result.stderr)

    def test_wrong_profile_digest_is_rejected(self) -> None:
        self.record["source"]["asset_sha256"] = "0" * 64
        result = self.write_and_validate(self.record)
        self.assertEqual(result.returncode, 2)
        self.assertIn("asset digest", result.stderr)

    def test_same_template_can_bind_exact_basic_memory_profile(self) -> None:
        self.record.update({
            "backend_profile": "qualifications/basic-memory-v1.0.0/profile.json",
            "backend_qualification_id": "basic-memory-v1.0.0-source-gate",
        })
        self.record["source"].update({
            "commit": "c9bd187b83baba549d5cd16bacc180f8023d51c8",
            "asset_sha256": "a2d2c1589616c9599aec9edd6597d508028c5af88632312fc0990dcaccf02867",
        })
        result = self.write_and_validate(self.record)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("decision=not_run", result.stdout)

    def test_source_blocked_basic_memory_profile_cannot_execute(self) -> None:
        for decision in ("incomplete", "blocked", "qualified"):
            with self.subTest(decision=decision):
                record = self.executed(decision=decision)
                record.update({
                    "backend_profile": "qualifications/basic-memory-v1.0.0/profile.json",
                    "backend_qualification_id": "basic-memory-v1.0.0-source-gate",
                })
                record["source"].update({
                    "commit": "c9bd187b83baba549d5cd16bacc180f8023d51c8",
                    "asset_sha256": "a2d2c1589616c9599aec9edd6597d508028c5af88632312fc0990dcaccf02867",
                })
                result = self.write_and_validate(record)
                self.assertEqual(result.returncode, 2)
                self.assertIn("blocked before execution", result.stderr)
                self.assertIn("not project-confined", result.stderr)

    def test_unauthorized_execution_claim_is_rejected(self) -> None:
        record = self.executed()
        record["authorization"] = {
            "third_party_execution_authorized": False,
            "authorization_reference": None,
        }
        result = self.write_and_validate(record)
        self.assertEqual(result.returncode, 2)
        self.assertIn("explicit third-party execution authorization", result.stderr)

    def test_executed_record_requires_observed_matching_digest_and_evidence(self) -> None:
        mutations = (
            (
                "missing observed digest",
                lambda record: record["source"].update({"observed_asset_sha256": None}),
                "observed_asset_sha256",
            ),
            (
                "malformed observed digest",
                lambda record: record["source"].update({"observed_asset_sha256": "A" * 64}),
                "observed_asset_sha256",
            ),
            (
                "mismatched observed digest",
                lambda record: record["source"].update({"observed_asset_sha256": "0" * 64}),
                "does not match",
            ),
            (
                "missing evidence reference",
                lambda record: record["source"].update({"asset_digest_evidence": None}),
                "evidence reference",
            ),
        )
        for label, mutate, message in mutations:
            with self.subTest(label=label):
                record = self.executed()
                mutate(record)
                result = self.write_and_validate(record)
                self.assertEqual(result.returncode, 2)
                self.assertIn(message, result.stderr)

    def test_executed_record_requires_time_host_and_matching_client_mode(self) -> None:
        record = self.executed()
        record["run_id"] = None
        result = self.write_and_validate(record)
        self.assertEqual(result.returncode, 2)
        self.assertIn("non-empty run_id", result.stderr)
        for value in (None, "not-a-timeZ", "2026-11-24T08:00:00+00:00", "2026-02-30T08:00:00Z"):
            with self.subTest(observed_at_utc=value):
                record = self.executed()
                record["observed_at_utc"] = value
                result = self.write_and_validate(record)
                self.assertEqual(result.returncode, 2)
                self.assertIn("observed_at_utc", result.stderr)
        for key in ("host_id", "operating_system", "architecture"):
            with self.subTest(key=key):
                record = self.executed()
                record["environment"][key] = None
                result = self.write_and_validate(record)
                self.assertEqual(result.returncode, 2)
                self.assertIn(f"environment.{key}", result.stderr)
        record = self.executed()
        record["environment"]["client_mode"] = "ide_interactive"
        result = self.write_and_validate(record)
        self.assertEqual(result.returncode, 2)
        self.assertIn("direct_mcp client requires direct_mcp client_mode", result.stderr)

    def test_executed_observation_cannot_predate_pinned_artifact_release(self) -> None:
        record = self.executed(decision="incomplete")
        record["behaviors"][-1]["status"] = "not_run"
        record["behaviors"][-1]["evidence"] = None
        record["observed_at_utc"] = "2026-11-14T00:26:07Z"
        result = self.write_and_validate(record)
        self.assertEqual(result.returncode, 2)
        self.assertIn("cannot predate", result.stderr)

        record["observed_at_utc"] = "2026-11-14T00:26:08Z"
        result = self.write_and_validate(record)
        self.assertEqual(result.returncode, 0, result.stderr)

    def test_source_known_adapter_and_blocked_gaps_prevent_qualification(self) -> None:
        record = self.executed()
        result = self.write_and_validate(record)
        self.assertEqual(result.returncode, 2)
        self.assertIn("unresolved qualification gates", result.stderr)
        self.assertIn("explicit sanitized promotion (adapter_required)", result.stderr)
        self.assertIn("revision conflict refusal (blocked)", result.stderr)

        record = self.executed(decision="incomplete")
        record["behaviors"][-1]["status"] = "not_run"
        record["behaviors"][-1]["evidence"] = None
        result = self.write_and_validate(record)
        self.assertEqual(result.returncode, 0, result.stderr)

    def test_profile_mapping_shape_and_status_vocabulary_fail_closed(self) -> None:
        cases = (
            (
                "unreviewed status",
                lambda profile: profile["contract_mapping"][1].update(
                    {"status": "cleared_by_typo"}
                ),
                "unreviewed status",
            ),
            (
                "unknown field",
                lambda profile: profile["contract_mapping"][1].update(
                    {"qualification_override": True}
                ),
                "unknown qualification_override",
            ),
            (
                "empty mechanism",
                lambda profile: profile["contract_mapping"][1].update(
                    {"candidate_mechanism": ""}
                ),
                "requires a candidate_mechanism",
            ),
        )
        required_paths = (
            "scripts/validate_memory_trial.py",
            "qualifications/memory-runtime-trial-v1/protocol.json",
            "qualifications/engram-v3.7.2/profile.json",
            "fixtures/bob-project-memory/contract.json",
        )
        for label, mutate, message in cases:
            with self.subTest(label=label), tempfile.TemporaryDirectory(
                prefix="memory-profile-control-"
            ) as directory:
                trial_root = Path(directory)
                for relative in required_paths:
                    target = trial_root / relative
                    target.parent.mkdir(parents=True, exist_ok=True)
                    shutil.copy2(ROOT / relative, target)
                profile_path = trial_root / "qualifications/engram-v3.7.2/profile.json"
                profile = json.loads(profile_path.read_text(encoding="utf-8"))
                mutate(profile)
                profile_path.write_text(json.dumps(profile), encoding="utf-8")
                protocol_path = trial_root / "qualifications/memory-runtime-trial-v1/protocol.json"
                protocol = json.loads(protocol_path.read_text(encoding="utf-8"))
                protocol["reviewed_input_sha256"][
                    "qualifications/engram-v3.7.2/profile.json"
                ] = hashlib.sha256(profile_path.read_bytes()).hexdigest()
                protocol_path.write_text(json.dumps(protocol), encoding="utf-8")
                self.repin_protocol_for_trial(trial_root)
                record_path = trial_root / "record.json"
                record_path.write_text(json.dumps(self.executed()), encoding="utf-8")
                before = record_path.read_bytes()
                result = subprocess.run(
                    [sys.executable, "-B", str(trial_root / "scripts/validate_memory_trial.py"), str(record_path)],
                    cwd=str(trial_root), text=True, capture_output=True,
                    timeout=10, check=False,
                )
                self.assertEqual(record_path.read_bytes(), before)
                self.assertEqual(result.returncode, 2)
                self.assertIn(message, result.stderr)

    def test_every_executed_record_requires_client_name_and_version(self) -> None:
        for client in ("direct_mcp", "ibm_bob"):
            for key in ("client_name", "client_version"):
                with self.subTest(client=client, key=key):
                    record = self.executed(client=client)
                    record["environment"][key] = None
                    if client == "ibm_bob":
                        record["claims"]["live_bob_observed"] = True
                    result = self.write_and_validate(record)
                    self.assertEqual(result.returncode, 2)
                    self.assertIn(f"environment.{key}", result.stderr)

    def test_global_settings_automatic_approval_or_hooks_are_rejected(self) -> None:
        for safeguard in (
            "global_settings_changed",
            "automatic_tool_approval",
            "lifecycle_hooks_enabled",
        ):
            with self.subTest(safeguard=safeguard):
                record = copy.deepcopy(self.record)
                record["safeguards"][safeguard] = True
                result = self.write_and_validate(record)
                self.assertEqual(result.returncode, 2)
                self.assertIn(safeguard, result.stderr)

    def test_missing_duplicate_or_reordered_behaviors_are_rejected(self) -> None:
        for behaviors in (
            self.record["behaviors"][:-1],
            self.record["behaviors"][:-1] + [copy.deepcopy(self.record["behaviors"][0])],
            list(reversed(self.record["behaviors"])),
        ):
            with self.subTest(length=len(behaviors), first=behaviors[0]["behavior"]):
                record = copy.deepcopy(self.record)
                record["behaviors"] = behaviors
                result = self.write_and_validate(record)
                self.assertEqual(result.returncode, 2)
                self.assertIn("contract order", result.stderr)

    def test_qualified_requires_all_pass_with_evidence(self) -> None:
        for mutation in ("blocked_status", "missing_evidence"):
            with self.subTest(mutation=mutation):
                record = self.executed()
                if mutation == "blocked_status":
                    record["behaviors"][5]["status"] = "blocked"
                else:
                    record["behaviors"][5]["evidence"] = ""
                result = self.write_and_validate(record)
                self.assertEqual(result.returncode, 2)
                self.assertTrue("every contract behavior" in result.stderr or "requires evidence" in result.stderr)

    def test_qualified_requires_side_effects_and_complete_cleanup(self) -> None:
        for field in ("network", "model_downloads", "mcp_initialization_instructions"):
            with self.subTest(field=field):
                record = self.executed()
                record["side_effects"][field] = []
                result = self.write_and_validate(record)
                self.assertEqual(result.returncode, 2)
                self.assertIn("requires process, file, network", result.stderr)
        record = self.executed()
        record["cleanup"]["machine_state_removed_or_absent"] = False
        result = self.write_and_validate(record)
        self.assertEqual(result.returncode, 2)
        self.assertIn("complete observed cleanup", result.stderr)

    def test_unattempted_cleanup_cannot_claim_cleanup_outcomes(self) -> None:
        for field in (
            "processes_stopped",
            "project_files_removed",
            "machine_state_removed_or_absent",
        ):
            with self.subTest(field=field):
                record = self.executed(decision="blocked")
                record["behaviors"][8]["status"] = "blocked"
                record["behaviors"][8]["evidence"] = "indexed deletion remained visible"
                record["cleanup"] = {
                    "attempted": False,
                    "processes_stopped": False,
                    "project_files_removed": False,
                    "machine_state_removed_or_absent": False,
                    "notes": None,
                }
                record["cleanup"][field] = True
                result = self.write_and_validate(record)
                self.assertEqual(result.returncode, 2)
                self.assertIn("unattempted cleanup cannot claim cleanup outcomes", result.stderr)

    def test_blocked_record_requires_a_named_nonpass(self) -> None:
        record = self.executed(decision="blocked")
        result = self.write_and_validate(record)
        self.assertEqual(result.returncode, 2)
        self.assertIn("failed or blocked behavior", result.stderr)
        record["behaviors"][8]["status"] = "blocked"
        record["behaviors"][8]["evidence"] = "indexed deletion remained visible"
        result = self.write_and_validate(record)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("decision=blocked", result.stdout)

    def test_any_executed_bob_record_requires_version_trust_and_live_observation(self) -> None:
        record = self.executed(decision="blocked", client="ibm_bob")
        record["behaviors"][8]["status"] = "blocked"
        record["behaviors"][8]["evidence"] = "indexed deletion remained visible"
        record["claims"]["live_bob_observed"] = True
        record["environment"]["client_version"] = "constructed-version"
        for section, key, value, message in (
            ("environment", "client_version", None, "environment.client_version"),
            ("environment", "workspace_trust", "not_assessed", "explicit workspace trust"),
            ("claims", "live_bob_observed", False, "live_bob_observed true"),
        ):
            with self.subTest(key=key):
                candidate = copy.deepcopy(record)
                candidate[section][key] = value
                result = self.write_and_validate(candidate)
                self.assertEqual(result.returncode, 2)
                self.assertIn(message, result.stderr)
        result = self.write_and_validate(record)
        self.assertEqual(result.returncode, 0, result.stderr)

        incomplete = copy.deepcopy(record)
        incomplete["decision"] = "incomplete"
        incomplete["decision_rationale"] = "constructed incomplete Bob observation"
        result = self.write_and_validate(incomplete)
        self.assertEqual(result.returncode, 0, result.stderr)

        noninteractive = copy.deepcopy(record)
        noninteractive["environment"]["client_mode"] = "shell_non_interactive"
        result = self.write_and_validate(noninteractive)
        self.assertEqual(result.returncode, 2)
        self.assertIn("pre-approves tools", result.stderr)

    def test_production_readiness_can_never_be_claimed(self) -> None:
        record = self.executed()
        record["claims"]["production_ready"] = True
        result = self.write_and_validate(record)
        self.assertEqual(result.returncode, 2)
        self.assertIn("cannot establish production readiness", result.stderr)


if __name__ == "__main__":
    unittest.main()
