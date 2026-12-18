"""Tests for exact-byte staging without executing third-party content."""

import hashlib
import importlib.util
import io
import json
import os
import sys
import tarfile
import tempfile
import unittest
from dataclasses import replace
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
SPEC = importlib.util.spec_from_file_location(
    "engram_artifact_gate", ROOT / "scripts" / "engram_artifact_gate.py"
)
assert SPEC and SPEC.loader
GATE = importlib.util.module_from_spec(SPEC)
sys.modules[SPEC.name] = GATE
SPEC.loader.exec_module(GATE)


def sha(value):
    return hashlib.sha256(value).hexdigest()


CONTENTS = {
    "tools/cloud-sync-projects.ps1": b"ps1\n",
    "tools/cloud-sync-projects.sh": b"sh\n",
    "engram": b"constructed executable bytes\n",
}


def write_archive(path, *, members=None):
    selected = members or [
        ("tools/cloud-sync-projects.ps1", CONTENTS["tools/cloud-sync-projects.ps1"], 0o755, tarfile.REGTYPE),
        ("tools/cloud-sync-projects.sh", CONTENTS["tools/cloud-sync-projects.sh"], 0o755, tarfile.REGTYPE),
        ("engram", CONTENTS["engram"], 0o755, tarfile.REGTYPE),
    ]
    with tarfile.open(path, "w:gz", format=tarfile.PAX_FORMAT) as bundle:
        for name, content, mode, kind in selected:
            info = tarfile.TarInfo(name)
            info.type = kind
            info.mode = mode
            info.size = len(content) if kind == tarfile.REGTYPE else 0
            info.mtime = 0
            bundle.addfile(info, io.BytesIO(content) if kind == tarfile.REGTYPE else None)


def profile(path):
    return GATE.ArtifactProfile(
        release_version="v0.0.0",
        source_commit="0" * 40,
        filename=path.name,
        size=path.stat().st_size,
        sha256=sha(path.read_bytes()),
        executable_member="engram",
        members=tuple(
            GATE.ReviewedMember(name, len(content), 0o755, sha(content))
            for name, content in CONTENTS.items()
        ),
        security_dependency_version=GATE.SECURITY_AFFECTED_VERSION,
        security_status="affected",
        fixed_stable_release=None,
    )


class EngramArtifactGateTests(unittest.TestCase):
    def test_exact_archive_is_staged_without_execution_and_evidence_is_private(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            archive = root / "constructed.tar.gz"
            destination = root / "stage"
            destination.mkdir()
            evidence_path = root / "evidence.json"
            write_archive(archive)
            if os.name != "posix":
                with self.assertRaisesRegex(GATE.ArtifactGateError, "POSIX"):
                    GATE.verify_and_stage(
                        archive,
                        destination,
                        evidence_path,
                        "2026-12-10T08:00:00Z",
                        profile=profile(archive),
                    )
                self.assertEqual(list(destination.iterdir()), [])
                self.assertFalse(evidence_path.exists())
                return
            result = GATE.verify_and_stage(
                archive,
                destination,
                evidence_path,
                "2026-12-10T08:00:00Z",
                profile=profile(archive),
            )
            staged = destination / "engram"
            self.assertEqual(staged.read_bytes(), CONTENTS["engram"])
            self.assertEqual(staged.stat().st_mode & 0o777, 0o700)
            self.assertEqual(evidence_path.stat().st_mode & 0o777, 0o600)
            self.assertFalse(result["execution_performed"])
            self.assertFalse(result["execution_allowed"])
            self.assertEqual(result["schema_version"], 2)
            self.assertEqual(result["security_review"]["status"], "affected")
            self.assertEqual(result["execution_blocker"]["reason"], "affected_dependency")
            self.assertEqual(result["execution_blocker"]["advisory"], "GHSA-6g7g-w4f8-9c9x")
            self.assertEqual(result["execution_blocker"]["observed_version"], "v1.1.1")
            self.assertIsNone(result["execution_blocker"]["fixed_stable_release"])
            self.assertEqual(json.loads(evidence_path.read_text()), result)

    def test_archive_and_member_identity_fail_closed(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            good = root / "constructed.tar.gz"
            write_archive(good)
            reviewed = profile(good)
            cases = {
                "wrong filename": (root / "renamed.tar.gz", None),
                "extra member": (
                    root / "extra.tar.gz",
                    [(name, value, 0o755, tarfile.REGTYPE) for name, value in CONTENTS.items()]
                    + [("extra", b"x", 0o755, tarfile.REGTYPE)],
                ),
                "link member": (
                    root / "link.tar.gz",
                    [
                        ("tools/cloud-sync-projects.ps1", CONTENTS["tools/cloud-sync-projects.ps1"], 0o755, tarfile.REGTYPE),
                        ("tools/cloud-sync-projects.sh", CONTENTS["tools/cloud-sync-projects.sh"], 0o755, tarfile.REGTYPE),
                        ("engram", b"", 0o755, tarfile.SYMTYPE),
                    ],
                ),
                "wrong mode": (
                    root / "mode.tar.gz",
                    [
                        (name, value, 0o700 if name == "engram" else 0o755, tarfile.REGTYPE)
                        for name, value in CONTENTS.items()
                    ],
                ),
            }
            for label, (archive, members) in cases.items():
                with self.subTest(label=label):
                    if label == "wrong filename":
                        archive.write_bytes(good.read_bytes())
                    else:
                        write_archive(archive, members=members)
                    destination = root / (label.replace(" ", "-") + "-stage")
                    destination.mkdir()
                    with self.assertRaises(GATE.ArtifactGateError):
                        GATE.verify_and_stage(
                            archive,
                            destination,
                            root / (label.replace(" ", "-") + ".json"),
                            "2026-12-10T08:00:00Z",
                            profile=reviewed,
                        )
                    self.assertEqual(list(destination.iterdir()), [])

    def test_tampering_reuse_and_unsafe_paths_are_rejected_without_overwrite(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            archive = root / "constructed.tar.gz"
            write_archive(archive)
            reviewed = profile(archive)
            destination = root / "stage"
            destination.mkdir()
            evidence = root / "evidence.json"

            with self.assertRaises(GATE.ArtifactGateError):
                GATE.verify_and_stage(
                    Path("relative.tar.gz"), destination, evidence, "2026-12-10T08:00:00Z", profile=reviewed
                )
            with self.assertRaises(GATE.ArtifactGateError):
                GATE.verify_and_stage(
                    archive, destination, evidence, "2026-12-10T08:00:00+00:00", profile=reviewed
                )
            with self.assertRaises(GATE.ArtifactGateError):
                GATE.verify_and_stage(
                    archive, destination, evidence, "2026-99-10T08:00:00Z", profile=reviewed
                )

            (destination / "engram").write_bytes(b"preserve me")
            with self.assertRaises(GATE.ArtifactGateError):
                GATE.verify_and_stage(
                    archive, destination, evidence, "2026-12-10T08:00:00Z", profile=reviewed
                )
            self.assertEqual((destination / "engram").read_bytes(), b"preserve me")

            (destination / "engram").unlink()
            evidence.write_text("preserve evidence")
            with self.assertRaises(GATE.ArtifactGateError):
                GATE.verify_and_stage(
                    archive, destination, evidence, "2026-12-10T08:00:00Z", profile=reviewed
                )
            self.assertEqual(evidence.read_text(), "preserve evidence")

    def test_published_v3_7_2_profile_pins_observed_archive_inventory(self):
        reviewed = GATE.ENGRAM_V3_7_2_LINUX_AMD64
        self.assertEqual(reviewed.size, 8_365_851)
        self.assertEqual(
            reviewed.sha256,
            "8db9d5db1c1574b8b830aac4ffbe86c024014aed6b9a3f0406ac3361a152cdf0",
        )
        self.assertEqual(
            [(member.name, member.size, member.mode, member.sha256) for member in reviewed.members],
            [
                ("tools/cloud-sync-projects.ps1", 4_980, 0o755, "1faaa01141a6d4d3a3bd10f69f39a2c4b9ad94afa0bd3ef8cb6d80860be3a732"),
                ("tools/cloud-sync-projects.sh", 3_340, 0o755, "24f81e118feaa38c288bb5769ae394b17ceace3e21a6fb7bf095b6747c928456"),
                ("engram", 22_569_122, 0o755, "6b0142921ff3496e32561835c7645acbf61e8e49467976469f0b5b1153935a0c"),
            ],
        )

    def test_published_v3_8_0_profile_pins_fixed_observed_archive_inventory(self):
        reviewed = GATE.ENGRAM_V3_8_0_LINUX_AMD64
        self.assertEqual(reviewed.source_commit, "f575a0bbf96fb61a01fa94e8f59642d67cdc544c")
        self.assertEqual(reviewed.size, 8_663_012)
        self.assertEqual(
            reviewed.sha256,
            "e2150199005ebb5b8177eae293497f5e9e798891b31e1a10d1ac5c68e0a57738",
        )
        self.assertEqual(reviewed.security_dependency_version, "v1.1.2")
        self.assertEqual(reviewed.security_status, "fixed")
        self.assertEqual(reviewed.fixed_stable_release, "v3.8.0")
        self.assertEqual(
            [(member.name, member.size, member.mode, member.sha256) for member in reviewed.members],
            [
                ("tools/cloud-sync-projects.ps1", 4_980, 0o755, "1faaa01141a6d4d3a3bd10f69f39a2c4b9ad94afa0bd3ef8cb6d80860be3a732"),
                ("tools/cloud-sync-projects.sh", 3_340, 0o755, "24f81e118feaa38c288bb5769ae394b17ceace3e21a6fb7bf095b6747c928456"),
                ("engram", 23_347_362, 0o755, "2a267fc5ee47300998a3fc069477e6efa1f0cd080d318a3d6e6151fc5705a1fe"),
            ],
        )

    def test_fixed_profile_clears_advisory_but_not_runtime_authorization(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            archive = root / "constructed.tar.gz"
            destination = root / "stage"
            destination.mkdir()
            write_archive(archive)
            reviewed = profile(archive)
            reviewed = replace(
                reviewed,
                security_dependency_version=GATE.SECURITY_FIXED_VERSION,
                security_status="fixed",
                fixed_stable_release=reviewed.release_version,
            )
            if os.name != "posix":
                with self.assertRaisesRegex(GATE.ArtifactGateError, "POSIX"):
                    GATE.verify_and_stage(
                        archive,
                        destination,
                        root / "evidence.json",
                        "2026-12-18T08:00:00Z",
                        profile=reviewed,
                    )
                return
            result = GATE.verify_and_stage(
                archive,
                destination,
                root / "evidence.json",
                "2026-12-18T08:00:00Z",
                profile=reviewed,
            )
            self.assertEqual(result["security_review"]["status"], "fixed")
            self.assertFalse(result["execution_performed"])
            self.assertFalse(result["execution_allowed"])
            self.assertEqual(
                result["execution_blocker"],
                {
                    "reason": "same_contract_runtime_trial_not_authorized",
                    "security_advisory_status": "fixed_in_observed_artifact",
                },
            )

    def test_security_status_cannot_clear_an_affected_dependency(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            archive = root / "constructed.tar.gz"
            destination = root / "stage"
            destination.mkdir()
            write_archive(archive)
            reviewed = replace(
                profile(archive),
                security_status="fixed",
                fixed_stable_release="v0.0.0",
            )
            with self.assertRaisesRegex(GATE.ArtifactGateError, "profile is incomplete"):
                GATE.verify_and_stage(
                    archive,
                    destination,
                    root / "evidence.json",
                    "2026-12-18T08:00:00Z",
                    profile=reviewed,
                )
            self.assertEqual(list(destination.iterdir()), [])


if __name__ == "__main__":
    unittest.main()
