"""Fail-closed staging for the reviewed Engram v3.7.2 Linux/amd64 archive.

This module verifies local bytes and stages the reviewed executable without
starting it.  Downloading is intentionally outside this boundary.
"""

from __future__ import annotations

import hashlib
import json
import os
import re
import stat
import tarfile
import tempfile
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path
from typing import BinaryIO, Sequence


SHA256 = re.compile(r"[0-9a-f]{64}\Z")
UTC_SECONDS = re.compile(r"\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}Z\Z")
COPY_CHUNK = 1024 * 1024
SECURITY_ADVISORY = "GHSA-6g7g-w4f8-9c9x"
SECURITY_DEPENDENCY = "github.com/buger/jsonparser"
SECURITY_AFFECTED_VERSION = "v1.1.1"
SECURITY_FIXED_VERSION = "v1.1.2"
ENGRAM_UPSTREAM_FIX_COMMIT = "9e819ebea8c2d284e862d0938063789159b8c9c6"


class ArtifactGateError(RuntimeError):
    """The local archive cannot be bound to the reviewed artifact."""


@dataclass(frozen=True)
class ReviewedMember:
    name: str
    size: int
    mode: int
    sha256: str


@dataclass(frozen=True)
class ArtifactProfile:
    filename: str
    size: int
    sha256: str
    executable_member: str
    members: Sequence[ReviewedMember]


ENGRAM_V3_7_2_LINUX_AMD64 = ArtifactProfile(
    filename="engram_3.7.2_linux_amd64.tar.gz",
    size=8_365_851,
    sha256="8db9d5db1c1574b8b830aac4ffbe86c024014aed6b9a3f0406ac3361a152cdf0",
    executable_member="engram",
    members=(
        ReviewedMember(
            "tools/cloud-sync-projects.ps1",
            4_980,
            0o755,
            "1faaa01141a6d4d3a3bd10f69f39a2c4b9ad94afa0bd3ef8cb6d80860be3a732",
        ),
        ReviewedMember(
            "tools/cloud-sync-projects.sh",
            3_340,
            0o755,
            "24f81e118feaa38c288bb5769ae394b17ceace3e21a6fb7bf095b6747c928456",
        ),
        ReviewedMember(
            "engram",
            22_569_122,
            0o755,
            "6b0142921ff3496e32561835c7645acbf61e8e49467976469f0b5b1153935a0c",
        ),
    ),
)


def _digest(stream: BinaryIO) -> str:
    value = hashlib.sha256()
    while True:
        chunk = stream.read(COPY_CHUNK)
        if not chunk:
            return value.hexdigest()
        value.update(chunk)


def _regular_file(path: Path, label: str) -> os.stat_result:
    try:
        metadata = path.lstat()
    except OSError as error:
        raise ArtifactGateError(f"{label} is not available") from error
    if not stat.S_ISREG(metadata.st_mode):
        raise ArtifactGateError(f"{label} must be a regular file, not a link or device")
    return metadata


def _existing_directory(path: Path, label: str) -> None:
    try:
        metadata = path.lstat()
    except OSError as error:
        raise ArtifactGateError(f"{label} is not available") from error
    if not stat.S_ISDIR(metadata.st_mode):
        raise ArtifactGateError(f"{label} must be an existing real directory")


def _validate_profile(profile: ArtifactProfile) -> None:
    if (
        not profile.filename
        or Path(profile.filename).name != profile.filename
        or profile.size <= 0
        or SHA256.fullmatch(profile.sha256) is None
        or not profile.executable_member
        or not profile.members
    ):
        raise ArtifactGateError("artifact profile is incomplete")
    names = [member.name for member in profile.members]
    if len(names) != len(set(names)) or profile.executable_member not in names:
        raise ArtifactGateError("artifact profile member identity is ambiguous")
    for member in profile.members:
        path = Path(member.name)
        if (
            path.is_absolute()
            or ".." in path.parts
            or member.size < 0
            or member.mode != 0o755
            or SHA256.fullmatch(member.sha256) is None
        ):
            raise ArtifactGateError("artifact profile contains an unsafe member")


def _inspect(archive: Path, profile: ArtifactProfile) -> tuple[dict[str, str], tarfile.TarInfo]:
    metadata = _regular_file(archive, "artifact archive")
    if archive.name != profile.filename:
        raise ArtifactGateError("artifact filename does not match the reviewed profile")
    if metadata.st_size != profile.size:
        raise ArtifactGateError("artifact size does not match the reviewed profile")
    with archive.open("rb") as source:
        if _digest(source) != profile.sha256:
            raise ArtifactGateError("artifact SHA-256 does not match the reviewed profile")

    try:
        bundle = tarfile.open(archive, mode="r:gz")
    except (OSError, tarfile.TarError) as error:
        raise ArtifactGateError("artifact is not the reviewed gzip tar boundary") from error
    with bundle:
        actual = bundle.getmembers()
        expected = list(profile.members)
        if [member.name for member in actual] != [member.name for member in expected]:
            raise ArtifactGateError("archive member order or names do not match the reviewed inventory")
        digests: dict[str, str] = {}
        executable: tarfile.TarInfo | None = None
        for member, pin in zip(actual, expected):
            if not member.isfile() or member.size != pin.size or member.mode != pin.mode:
                raise ArtifactGateError(f"archive member metadata differs: {pin.name}")
            stream = bundle.extractfile(member)
            if stream is None:
                raise ArtifactGateError(f"archive member cannot be read: {pin.name}")
            with stream:
                digest = _digest(stream)
            if digest != pin.sha256:
                raise ArtifactGateError(f"archive member SHA-256 differs: {pin.name}")
            digests[pin.name] = digest
            if pin.name == profile.executable_member:
                executable = member
        if executable is None:
            raise ArtifactGateError("reviewed executable member is absent")
        return digests, executable


def verify_and_stage(
    archive: Path,
    destination_directory: Path,
    evidence_path: Path,
    observed_at_utc: str,
    *,
    profile: ArtifactProfile = ENGRAM_V3_7_2_LINUX_AMD64,
) -> dict[str, object]:
    """Verify exact bytes and stage the executable without executing it.

    Existing destination or evidence files are never replaced.  The evidence
    record deliberately states that no execution occurred.
    """

    archive = Path(archive)
    destination_directory = Path(destination_directory)
    evidence_path = Path(evidence_path)
    if os.name != "posix":
        raise ArtifactGateError("Linux/amd64 staging requires POSIX permission semantics")
    if not archive.is_absolute() or not destination_directory.is_absolute() or not evidence_path.is_absolute():
        raise ArtifactGateError("archive, destination and evidence paths must be absolute")
    if UTC_SECONDS.fullmatch(observed_at_utc) is None:
        raise ArtifactGateError("observation time must be second-precision RFC 3339 UTC")
    try:
        datetime.strptime(observed_at_utc, "%Y-%m-%dT%H:%M:%SZ")
    except ValueError as error:
        raise ArtifactGateError("observation time is not a real UTC date") from error
    _validate_profile(profile)
    _existing_directory(destination_directory, "destination directory")
    _existing_directory(evidence_path.parent, "evidence directory")
    final_path = destination_directory / profile.executable_member
    if final_path.exists() or final_path.is_symlink() or evidence_path.exists() or evidence_path.is_symlink():
        raise ArtifactGateError("staged executable and evidence paths must not already exist")

    member_digests, _ = _inspect(archive, profile)
    temporary: Path | None = None
    staged = False
    try:
        with tarfile.open(archive, mode="r:gz") as bundle:
            member = bundle.getmember(profile.executable_member)
            source = bundle.extractfile(member)
            if source is None:
                raise ArtifactGateError("reviewed executable member cannot be read")
            with source, tempfile.NamedTemporaryFile(
                mode="wb", prefix=".engram-stage-", dir=destination_directory, delete=False
            ) as target:
                temporary = Path(target.name)
                while True:
                    chunk = source.read(COPY_CHUNK)
                    if not chunk:
                        break
                    target.write(chunk)
                target.flush()
                os.fsync(target.fileno())
        assert temporary is not None
        os.chmod(temporary, 0o700)
        with temporary.open("rb") as staged_stream:
            staged_digest = _digest(staged_stream)
        expected_executable = next(
            member for member in profile.members if member.name == profile.executable_member
        )
        if staged_digest != expected_executable.sha256:
            raise ArtifactGateError("staged executable digest differs after copy")
        try:
            os.link(temporary, final_path)
        except FileExistsError as error:
            raise ArtifactGateError("staged executable appeared during verification; refusing overwrite") from error
        temporary.unlink()
        temporary = None
        staged = True

        evidence: dict[str, object] = {
            "schema_version": 1,
            "observed_at_utc": observed_at_utc,
            "artifact": {
                "name": profile.filename,
                "size_bytes": profile.size,
                "observed_sha256": profile.sha256,
            },
            "members": [
                {
                    "name": member.name,
                    "size_bytes": member.size,
                    "mode": format(member.mode, "04o"),
                    "observed_sha256": member_digests[member.name],
                }
                for member in profile.members
            ],
            "staged_executable": {
                "path": str(final_path),
                "mode": "0700",
                "observed_sha256": staged_digest,
            },
            "execution_performed": False,
            "execution_allowed": False,
            "execution_blocker": {
                "advisory": SECURITY_ADVISORY,
                "dependency": SECURITY_DEPENDENCY,
                "observed_version": SECURITY_AFFECTED_VERSION,
                "fixed_version": SECURITY_FIXED_VERSION,
                "engram_upstream_fix_commit": ENGRAM_UPSTREAM_FIX_COMMIT,
                "fixed_stable_release": None,
            },
        }
        payload = (json.dumps(evidence, indent=2, sort_keys=True) + "\n").encode("utf-8")
        descriptor = os.open(evidence_path, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
        try:
            with os.fdopen(descriptor, "wb") as output:
                output.write(payload)
                output.flush()
                os.fsync(output.fileno())
        except Exception:
            evidence_path.unlink(missing_ok=True)
            raise
        return evidence
    except Exception:
        if temporary is not None:
            temporary.unlink(missing_ok=True)
        if staged:
            final_path.unlink(missing_ok=True)
        raise
