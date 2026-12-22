import copy
import importlib.util
import sys
import tempfile
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
PROFILE = ROOT / "qualifications" / "engram-v3.8.0" / "http-source-profile.json"
MODULE_PATH = ROOT / "scripts" / "validate_engram_v3_8_source_gate.py"
SPEC = importlib.util.spec_from_file_location("validate_engram_v3_8_source_gate", MODULE_PATH)
MODULE = importlib.util.module_from_spec(SPEC)
sys.modules[SPEC.name] = MODULE
SPEC.loader.exec_module(MODULE)


class EngramV38SourceGateTests(unittest.TestCase):
    def setUp(self):
        self.profile = MODULE.load_json(PROFILE)

    def invalid(self, mutate, message):
        candidate = copy.deepcopy(self.profile)
        mutate(candidate)
        with self.assertRaisesRegex(MODULE.SourceGateError, message):
            MODULE.validate(candidate)

    def test_reviewed_profile_is_valid_and_execution_blocked(self):
        MODULE.validate(self.profile)
        self.assertFalse(self.profile["execution_allowed"])
        self.assertEqual(self.profile["decision"], "defer_runtime_trial")

    def test_shared_or_unauthenticated_http_cannot_replace_owned_transport(self):
        self.invalid(
            lambda value: value["candidate_transport"].update({"shared_http_allowed": True}),
            "candidate transport boundary differs",
        )
        self.invalid(
            lambda value: value["candidate_transport"].update({"authentication": "none"}),
            "candidate transport boundary differs",
        )

    def test_contract_operation_addition_or_binding_change_is_rejected(self):
        self.invalid(
            lambda value: value["operations"].append({"name": "mem_delete", "bindings": []}),
            "operation set or order differs",
        )
        self.invalid(
            lambda value: value["operations"][2]["bindings"].pop(),
            "binding differs: mem_save",
        )

    def test_expected_project_cannot_be_promoted_to_revision_evidence(self):
        self.invalid(
            lambda value: value["source_facts"].update({"expected_project_is_revision_token": True}),
            "source facts differ",
        )
        self.invalid(
            lambda value: next(item for item in value["contract_mapping"] if item["behavior"] == "revision conflict refusal").update({"status": "runtime_evidence_required"}),
            "revision conflict must remain source-blocked",
        )

    def test_delete_cannot_be_invented_from_the_core_profile(self):
        self.invalid(
            lambda value: value["source_facts"].update({"core_exposes_delete": True}),
            "source facts differ",
        )
        self.invalid(
            lambda value: next(item for item in value["contract_mapping"] if item["behavior"] == "direct and indexed deletion").update({"status": "adapter_required"}),
            "deletion must remain source-blocked",
        )

    def test_cross_project_exact_id_read_cannot_enter_confined_adapter(self):
        self.invalid(
            lambda value: value["source_facts"].update({"observation_get_honors_project_selector": True}),
            "source facts differ",
        )
        self.invalid(
            lambda value: value["source_facts"].update({"direct_observation_get_allowed_in_confined_adapter": True}),
            "source facts differ",
        )
        self.invalid(
            lambda value: next(item for item in value["contract_mapping"] if item["behavior"] == "project separation").update({"candidate_mechanism": "trust the caller project"}),
            "cross-project exact-ID reads must remain blocked",
        )

    def test_ambiguous_update_404_cannot_be_treated_as_absence(self):
        self.invalid(
            lambda value: value["source_facts"].update({"update_unclassified_error_status": 500}),
            "source facts differ",
        )
        self.invalid(
            lambda value: value["source_facts"].update({"update_404_proves_observation_absent": True}),
            "source facts differ",
        )
        self.invalid(
            lambda value: next(item for item in value["contract_mapping"] if item["behavior"] == "honest backend-outage degradation").update({"candidate_mechanism": "treat 404 as absent"}),
            "ambiguous update 404 must fail closed",
        )

    def test_unknown_fields_and_duplicate_json_names_fail_closed(self):
        self.invalid(lambda value: value.update({"runtime_ready": True}), "root fields differ")
        self.invalid(
            lambda value: value["activation"].update({"runtime_ready": True}),
            "activation must be an object",
        )
        self.invalid(
            lambda value: value["source"]["reviewed_paths"][0].update({"blob": "0" * 40}),
            "reviewed source pins differ",
        )
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "duplicate.json"
            path.write_text('{"schema_version":1,"schema_version":1}\n', encoding="utf-8")
            with self.assertRaisesRegex(MODULE.SourceGateError, "duplicate field"):
                MODULE.load_json(path)

    def test_cli_accepts_only_the_reviewed_profile(self):
        self.assertEqual(MODULE.main(["validator", str(PROFILE)]), 0)
        self.assertEqual(MODULE.main(["validator"]), 2)


if __name__ == "__main__":
    unittest.main()
