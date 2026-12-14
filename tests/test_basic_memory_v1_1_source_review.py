"""Fail-closed controls for the non-executing Basic Memory v1.1 source review."""

import json
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
PROFILE_PATH = ROOT / "qualifications" / "basic-memory-v1.1.0" / "profile.json"
PROTOCOL_PATH = ROOT / "qualifications" / "memory-runtime-trial-v1" / "protocol.json"


class BasicMemoryV11SourceReviewTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.profile = json.loads(PROFILE_PATH.read_text(encoding="utf-8"))
        cls.protocol = json.loads(PROTOCOL_PATH.read_text(encoding="utf-8"))

    def test_exact_release_and_published_provenance_are_pinned(self) -> None:
        source = self.profile["source"]
        self.assertEqual(source["tag"], "v1.1.0")
        self.assertEqual(source["commit"], "51036fbadc850dc1686dcb9c22df76885d153201")
        self.assertEqual(source["license"], "AGPL-3.0-or-later")
        self.assertEqual(source["python_requires"], ">=3.12")
        self.assertEqual(
            source["asset"]["published_sha256"],
            "34038922b28502e047d124728f128740fea82a2dc0eb1ea7267dc19c0baaa80f",
        )
        self.assertFalse(source["asset"]["downloaded_and_observed"])

        reviewed = {entry["path"]: entry["git_blob_sha1"] for entry in source["reviewed_paths"]}
        self.assertEqual(
            reviewed["src/basic_memory/services/context_service.py"],
            "54d5d50506f7d7250bbfe9aad0a895e5bfa0d9e4",
        )
        self.assertEqual(
            reviewed["src/basic_memory/man/man7/skills(7).md"],
            "8ac6b2bab4f78ff550bb2b20ade111fbf1b0550f",
        )
        self.assertEqual(
            {
                path: reviewed[path]
                for path in (
                    "src/basic_memory/mcp/tools/read.py",
                    "src/basic_memory/mcp/tools/listing.py",
                    "src/basic_memory/mcp/tools/find_files.py",
                    "src/basic_memory/mcp/clients/directory.py",
                    "src/basic_memory/services/directory_service.py",
                    "src/basic_memory/mcp/tools/ranked_search.py",
                    "src/basic_memory/mcp/tools/context.py",
                )
            },
            {
                "src/basic_memory/mcp/tools/read.py": "d9028fbf2fc56f6e06e29c54ee180c9515c920ee",
                "src/basic_memory/mcp/tools/listing.py": "bcc50c380b24277fcb75bf0a0e6185b657910297",
                "src/basic_memory/mcp/tools/find_files.py": "35a9e89536c513d2f09c962d9fd3ca118b099ebb",
                "src/basic_memory/mcp/clients/directory.py": "a71ee9aa314a771e66fc3ff48d5418f7d98d6bea",
                "src/basic_memory/services/directory_service.py": "1dbeb1a9930dd5f2932a1edf075cd078c4bf26f8",
                "src/basic_memory/mcp/tools/ranked_search.py": "47071bf77aba768d17deea6c5b16a0cc2101e8d7",
                "src/basic_memory/mcp/tools/context.py": "64d50596297156935e68140c2eee4e9551c8b417",
            },
        )

    def test_local_stdio_confinement_remains_a_stop(self) -> None:
        gate = self.profile["project_separation_gate"]
        self.assertEqual(gate["state"], "blocked_by_source_and_wiring")
        evidence = " ".join(gate["source_evidence"])
        self.assertIn("defaults cross_project_traversal to true", evidence)
        self.assertIn("without overriding that default", evidence)
        self.assertIn("not wired to the context traversal control", evidence)
        self.assertIn("hydrated beta title", gate["acceptance_fixture"]["stop"])
        self.assertFalse(self.profile["execution_gate"]["authorized"])

    def test_breaking_tool_and_skill_boundaries_are_explicit(self) -> None:
        compatibility = self.profile["compatibility"]
        self.assertEqual(compatibility["removed_tools"], ["bm_project", "bm_schema"])
        self.assertEqual(
            compatibility["first_read_only_call_if_unblocked"],
            {"tool": "bm_project_list", "arguments": {}},
        )
        self.assertIn("BASIC_MEMORY_INDEX_CHANGES=false", compatibility["read_only_caveat"])

        skills = self.profile["skill_trust_gate"]
        self.assertEqual(skills["note_skills_default"], "off")
        self.assertIn("Any agent that can write a note", skills["risk"])
        self.assertIn("keep note skills disabled", skills["first_trial_policy"])

    def test_v1_1_cannot_silently_enter_schema_12_runtime_protocol(self) -> None:
        allowed_profiles = self.protocol["allowed_backend_profiles"]
        self.assertNotIn("qualifications/basic-memory-v1.1.0/profile.json", allowed_profiles)
        self.assertFalse(self.profile["execution_gate"]["profile_allowed_by_memory_runtime_protocol"])
        self.assertEqual(
            self.profile["decision"], "defer_pending_local_stdio_project_confinement"
        )

        wrapper = self.profile["offline_wrapper_gate"]
        self.assertTrue(wrapper["implemented"])
        self.assertFalse(wrapper["runtime_registered"])
        self.assertTrue(wrapper["source_pinned_mcp_normalizer_implemented"])
        self.assertEqual(
            wrapper["normalized_tools"],
            ["bm_list", "bm_find without projected fields", "bm_search entity rows"],
        )
        self.assertIn("bm_read JSON omits", wrapper["mapping_gaps"][0])
        self.assertIn("projected frontmatter", wrapper["mapping_gaps"][1])
        self.assertIn("revision checksum", wrapper["mapping_gaps"][2])
        self.assertEqual(
            wrapper["normalizer_source_dependencies"]["fastmcp"]["version"], "4.2.6"
        )
        self.assertEqual(
            wrapper["normalizer_source_dependencies"]["mcp_python_sdk"]["version"],
            "2.3.0",
        )


if __name__ == "__main__":
    unittest.main()
