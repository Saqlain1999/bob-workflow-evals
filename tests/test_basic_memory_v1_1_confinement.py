"""Offline tests for the Basic Memory v1.1 project-confinement boundary."""

import unittest

from scripts.basic_memory_v1_1_confinement import (
    BackendUnavailable,
    BasicMemoryConfinement,
    ConfinementError,
)


def record(**changes):
    value = {
        "project": "project-alpha",
        "title": "Alpha decision",
        "path": "decisions/alpha.md",
        "external_id": "alpha-note-1",
        "body": "Alpha-owned body",
        "authored_relation_labels": ["depends on beta service"],
    }
    value.update(changes)
    return value


def response(tool, records=None, **changes):
    value = {
        "schema_version": 1,
        "tool": tool,
        "project": "project-alpha",
        "project_external_id": "alpha-external-id",
        "records": [record()] if records is None else records,
    }
    value.update(changes)
    return value


class BasicMemoryConfinementTests(unittest.TestCase):
    def make_policy(self, transport=None):
        if transport is None:
            transport = lambda tool, arguments: response(tool)
        return BasicMemoryConfinement(
            "project-alpha", "alpha-external-id", frozenset({"decisions"}), transport
        )

    def test_bound_read_tools_preserve_exact_project_and_alpha_label(self):
        calls = []

        def transport(tool, arguments):
            calls.append((tool, dict(arguments)))
            return response(tool)

        policy = self.make_policy(transport)
        cases = [
            ("bm_read", {"identifier": "decisions/alpha.md", "project": "project-alpha"}),
            ("bm_list", {"path": "/", "project": "project-alpha"}),
            ("bm_find", {"path": "decisions", "name": "*.md", "project": "project-alpha"}),
            ("bm_search", {"query": "decision", "project": "project-alpha"}),
        ]
        for tool, arguments in cases:
            result = policy.call(tool, arguments)
            self.assertEqual(result["records"][0]["authored_relation_labels"], ["depends on beta service"])
        self.assertEqual(calls, cases)

    def test_context_and_every_unreviewed_tool_stop_before_transport(self):
        calls = []
        policy = self.make_policy(lambda tool, args: calls.append((tool, args)))
        for tool in ("bm_context", "build_context", "bm_recent", "bm_project_list", "bm_write"):
            with self.subTest(tool=tool), self.assertRaises(ConfinementError):
                policy.call(tool, {"project": "project-alpha"})
        self.assertEqual(calls, [])

    def test_missing_wrong_or_qualified_project_stops_before_transport(self):
        calls = []
        policy = self.make_policy(lambda tool, args: calls.append((tool, args)))
        for project in (None, "project-beta", "workspace/project-alpha", "memory://project-alpha"):
            arguments = {"identifier": "alpha.md"}
            if project is not None:
                arguments["project"] = project
            with self.subTest(project=project), self.assertRaises(ConfinementError):
                policy.call("bm_read", arguments)
        self.assertEqual(calls, [])

    def test_paths_and_memory_urls_cannot_escape_or_select_another_project(self):
        policy = self.make_policy()
        for tool, arguments in (
            ("bm_read", {"identifier": "../project-beta/secret.md", "project": "project-alpha"}),
            ("bm_read", {"identifier": "/project-beta/secret.md", "project": "project-alpha"}),
            ("bm_read", {"identifier": "memory://project-beta/secret", "project": "project-alpha"}),
            ("bm_read", {"identifier": "project-beta/secret.md", "project": "project-alpha"}),
            ("bm_list", {"path": "..", "project": "project-alpha"}),
            ("bm_search", {"query": "memory://project-beta/*", "project": "project-alpha"}),
        ):
            with self.subTest(tool=tool, arguments=arguments), self.assertRaises(ConfinementError):
                policy.call(tool, arguments)

    def test_multi_project_search_controls_and_unknown_arguments_fail_closed(self):
        policy = self.make_policy()
        for extra in ({"projects": ["project-alpha"]}, {"all_projects": True}, {"unknown": True}):
            with self.subTest(extra=extra), self.assertRaises(ConfinementError):
                policy.call("bm_search", {"query": "decision", "project": "project-alpha", **extra})

    def test_beta_project_identity_and_external_id_are_rejected(self):
        for changed in (
            {"project": "project-beta"},
            {"project_external_id": "beta-external-id"},
        ):
            policy = self.make_policy(lambda tool, args, changed=changed: response(tool, **changed))
            with self.subTest(changed=changed), self.assertRaises(ConfinementError):
                policy.call("bm_search", {"query": "decision", "project": "project-alpha"})

    def test_hydrated_beta_title_path_external_id_or_body_is_rejected(self):
        beta = record(
            project="project-beta",
            title="Unique beta target",
            path="beta/secret.md",
            external_id="beta-note-9",
            body="Unique beta body",
        )
        policy = self.make_policy(lambda tool, args: response(tool, records=[record(), beta]))
        with self.assertRaises(ConfinementError):
            policy.call("bm_search", {"query": "decision", "project": "project-alpha"})

    def test_child_graph_or_unknown_identity_field_is_rejected(self):
        exposed = record()
        exposed["child_graph_links"] = ["memory://project-beta/child"]
        policy = self.make_policy(lambda tool, args: response(tool, records=[exposed]))
        with self.assertRaises(ConfinementError):
            policy.call("bm_read", {"identifier": "alpha.md", "project": "project-alpha"})

    def test_wrong_tool_missing_identity_and_unknown_envelope_field_fail_closed(self):
        variants = [
            response("bm_find"),
            {"schema_version": 1, "tool": "bm_read", "records": []},
            {**response("bm_read"), "workspace": "shared"},
        ]
        for value in variants:
            policy = self.make_policy(lambda tool, args, value=value: value)
            with self.subTest(value=value), self.assertRaises(ConfinementError):
                policy.call("bm_read", {"identifier": "alpha.md", "project": "project-alpha"})

    def test_transport_failure_is_unavailable_not_success(self):
        def failed(tool, arguments):
            raise OSError("offline")

        with self.assertRaises(BackendUnavailable):
            self.make_policy(failed).call(
                "bm_search", {"query": "decision", "project": "project-alpha"}
            )


if __name__ == "__main__":
    unittest.main()
