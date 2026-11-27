"""Export current Git-listed source without local secrets, with SHA-256 verification."""

import argparse
from datetime import UTC, datetime
import hashlib
import json
from pathlib import Path
import shutil
import subprocess

ROOT = Path(__file__).resolve().parent.parent
MANIFEST = "BAN_GIAO.json"


def sha256(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def verify(folder):
    manifest = json.loads((folder / MANIFEST).read_text(encoding="utf-8"))
    for relative, digest in manifest["files"].items():
        path = (folder / relative).resolve()
        if not path.is_relative_to(folder.resolve()) or not path.is_file() or sha256(path) != digest:
            raise ValueError(f"Handover mismatch: {relative}")
    print(f"VERIFIED {len(manifest['files'])} files. Source base: {manifest['base_commit']}.")


def export(folder):
    folder = folder.resolve()
    if folder.exists() and any(folder.iterdir()):
        raise ValueError("Choose a new or empty output folder; existing files will not be overwritten.")
    paths = subprocess.check_output(
        ["git", "ls-files", "-z", "--cached", "--others", "--exclude-standard"], cwd=ROOT,
    ).decode("utf-8").split("\0")
    files = {}
    for relative in sorted(set(paths)):
        if not relative:
            continue
        path = Path(relative)
        if any(part in {".git", ".local", ".venv", "__pycache__"} for part in path.parts):
            continue
        if path.name.startswith(".env") and path.name != ".env.example":
            continue
        source = (ROOT / path).resolve()
        if source.is_relative_to(folder) or not source.is_relative_to(ROOT) or not source.is_file():
            continue
        target = folder / path
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(source, target)
        files[path.as_posix()] = sha256(target)
    manifest = {
        "created_at_utc": datetime.now(UTC).isoformat(),
        "base_commit": subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=ROOT, text=True).strip(),
        "source": "Current workspace including uncommitted M1–M3 changes; not proof of a Git push.",
        "files": files,
    }
    (folder / MANIFEST).write_text(json.dumps(manifest, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    verify(folder)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder", type=Path)
    parser.add_argument("--verify", action="store_true", help="Verify an existing export against its manifest.")
    args = parser.parse_args()
    if args.verify:
        verify(args.folder)
    else:
        export(args.folder)
