"""Reusable checks for the synthetic SQL Server/private-file restore rehearsal."""

from hashlib import file_digest, sha256
import json
import os
from pathlib import Path, PurePosixPath
import re
import subprocess


def require(condition, message):
    if not condition:
        raise RuntimeError(message)


def digest(path):
    with path.open("rb") as handle:
        return file_digest(handle, "sha256").hexdigest()


def json_digest(value):
    payload = json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=True)
    return sha256(payload.encode("ascii")).hexdigest()


def case_path(name):
    relative = PurePosixPath(name)
    require(
        name and not relative.is_absolute() and "\\" not in name and ":" not in name
        and not any(part in {".", ".."} or part.endswith((" ", ".")) for part in relative.parts)
        and relative.as_posix() == name and name != ".",
        "Unsafe private file reference.",
    )
    return name.casefold()


def attachment_inventory(root):
    """Read only regular files within the explicitly supplied synthetic snapshot."""
    require(root.is_dir() and not root.is_symlink() and not root.is_junction(),
            "Private evidence snapshot is missing or is a link.")
    inventory = {}
    seen = set()

    def fail_walk(error):
        raise error

    for directory, subdirs, files in os.walk(root, followlinks=False, onerror=fail_walk):
        for name in subdirs + files:
            path = Path(directory) / name
            require(not path.is_symlink() and not path.is_junction(), "Private snapshot cannot contain links.")
        for filename in files:
            path = Path(directory) / filename
            require(path.is_file(), "Private snapshot contains a non-regular file.")
            relative = path.relative_to(root).as_posix()
            key = case_path(relative)
            require(key not in seen, "Duplicate path under Windows file naming rules.")
            seen.add(key)
            inventory[relative] = {"bytes": path.stat().st_size, "sha256": digest(path)}
    return inventory


def verify_pair(references, root, expected_inventory, expected_snapshot):
    """Require exact file membership and bytes; a SQL-only or stale snapshot fails."""
    keys = [case_path(name) for name in references]
    require(len(set(keys)) == len(keys), "Private file references contain duplicate paths.")
    actual = attachment_inventory(root)
    expected_names = set(references)
    require(set(expected_inventory) == expected_names, "Source database and private snapshot reference different files.")
    missing = expected_names - actual.keys()
    extra = actual.keys() - expected_names
    require(not missing and not extra, f"Private pair mismatch: missing={len(missing)} extra={len(extra)}.")
    changed = [path for path in actual if actual[path] != expected_inventory[path]]
    require(not changed, f"Private pair content mismatch: changed={len(changed)}.")
    require(json_digest(actual) == expected_snapshot, "Private snapshot manifest checksum differs.")
    return len(actual)


def checkout_state(root, expected_sha=None):
    """Bind evidence to a Git commit and to the exact runtime files used in the drill."""
    from PHOI_HOP_AI.kiem_tra_may import source_snapshot

    def git(*args):
        return subprocess.check_output(
            ["git", "--no-optional-locks", *args], cwd=root, text=True, encoding="utf-8",
        ).strip()

    head = git("rev-parse", "HEAD")
    require(re.fullmatch(r"[0-9a-f]{40}", head), "Invalid Git revision.")
    dirty = bool(git("status", "--porcelain=v1", "--untracked-files=normal"))
    if expected_sha is not None:
        require(re.fullmatch(r"[0-9a-f]{40}", expected_sha), "Supply a full 40-character --expected-sha.")
        require(not dirty and head == expected_sha, "The release drill requires a clean checkout at --expected-sha.")
    _, runtime_checksum = source_snapshot()
    return {
        "head_sha": head, "checkout_clean": not dirty, "runtime_sha256": runtime_checksum,
        "requested_sha": expected_sha,
    }