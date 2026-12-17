"""Collect and verify per-machine DT05 evidence without changing the development DB."""

import argparse
from datetime import datetime, timedelta, timezone
import hashlib
import json
import os
from pathlib import Path
import platform
import re
import subprocess
import sys
import uuid


ROOT = Path(__file__).resolve().parent.parent
SHARED = ROOT / "PHOI_HOP_AI"
SOURCE_PATHS = ["manage.py", "requirements.txt", "config", "lichca", "scripts", "templates",
                "HO_SO_DT05/du_lieu_mau.json", "HO_SO_DT05/du_lieu_mau_mo_rong.json"]
TEXT_TYPES = {".py", ".html", ".css", ".js", ".sql", ".json", ".ps1", ".cmd", ".txt"}
BASE_CHECKS = ["python", "django_check", "migrations", "model_check", "pip_check"]


def timestamp():
    return datetime.now(timezone(timedelta(hours=7))).isoformat(timespec="seconds")


def digest(data):
    # Git checkouts can use CRLF or LF; compare the same canonical text on both PCs.
    return hashlib.sha256(data.replace(b"\r\n", b"\n")).hexdigest()


def git(*args):
    return subprocess.check_output(["git", *args], cwd=ROOT, stderr=subprocess.DEVNULL).decode("utf-8").rstrip("\r\n")


def source_snapshot():
    paths = git("ls-files", "-z", "--cached", "--others", "--exclude-standard", "--", *SOURCE_PATHS).split("\0")
    files = {}
    for relative in sorted(set(paths)):
        if not relative or Path(relative).suffix.lower() not in TEXT_TYPES:
            continue
        path = (ROOT / relative).resolve()
        if not path.is_relative_to(ROOT) or not path.is_file():
            raise ValueError(f"Runtime source missing or outside repository: {relative}")
        files[relative.replace("\\", "/")] = digest(path.read_bytes())
    payload = json.dumps(files, sort_keys=True, ensure_ascii=True).encode("utf-8")
    return files, digest(payload)


def secret_values():
    values = dict(os.environ)
    try:
        from dotenv import dotenv_values
        configured = dotenv_values(ROOT / (os.getenv("DT05_ENV_FILE") or ".env"))
        values = {**configured, **values}
    except ImportError:
        pass
    return [str(values[key]) for key in ("DJANGO_SECRET_KEY", "DT05_SQL_PASSWORD")
            if values.get(key)]


def redact(text, secrets):
    for value in sorted(secrets, key=len, reverse=True):
        text = text.replace(value, "[REDACTED]")
    return text


def assess(check_id, returncode, output):
    if returncode != 0:
        return False
    if check_id == "migrations":
        return bool(re.search(r"\[X\]\s+0006_merge_assignment_codes\b", output)) and "[ ]" not in output
    if check_id == "django_tests":
        count = re.search(r"(?m)^Ran (\d+) tests?\b", output)
        return bool(count and int(count[1]) > 0 and re.search(r"(?m)^OK\s*$", output))
    if check_id == "retired_sql_guard":
        return "PASS: historical SQL installer refuses execution without touching a database." in output.splitlines()
    if check_id == "sql_import":  # historical evidence only
        return len(re.findall(r"(?m)^PASS ", output)) == 7 and "Removed disposable database " in output
    return True


def run_check(check_id, argv, folder, secrets, timeout=120):
    env = {**os.environ, "PYTHONIOENCODING": "utf-8", "PYTHONUTF8": "1"}
    try:
        completed = subprocess.run(argv, cwd=ROOT, env=env, stdout=subprocess.PIPE,
                                   stderr=subprocess.STDOUT, text=True, encoding="utf-8",
                                   errors="replace", timeout=timeout, check=False)
        output, returncode = completed.stdout, completed.returncode
    except subprocess.TimeoutExpired as error:
        partial = error.stdout or b""
        output = partial.decode("utf-8", "replace") if isinstance(partial, bytes) else partial
        output += f"\nTIMEOUT after {timeout} seconds.\n"
        returncode = 124
    output = redact(output, secrets)
    log = f"{check_id}.txt"
    (folder / log).write_bytes(output.encode("utf-8"))
    status = "DAT" if assess(check_id, returncode, output) else "LOI"
    print(f"{check_id}: {status}", flush=True)
    return {"id": check_id, "argv": argv, "returncode": returncode, "status": status,
            "log": log, "sha256": digest(output.encode("utf-8"))}


def collect(machine, level):
    files, fingerprint = source_snapshot()
    commit = git("rev-parse", "HEAD")
    run_id = datetime.now(timezone(timedelta(hours=7))).strftime("%Y%m%d-%H%M%S") + "-" + uuid.uuid4().hex[:6]
    folder = SHARED / machine / "bang_chung" / run_id
    folder.mkdir(parents=True, exist_ok=False)
    report = {"schema_version": 1, "machine": machine, "hostname": platform.node(),
              "started_at": timestamp(), "level": level, "source_commit": commit,
              "tracked_changes": git("status", "--porcelain", "--untracked-files=no"),
              "runtime_changes": git("status", "--porcelain", "--untracked-files=all", "--", *SOURCE_PATHS),
              "source_fingerprint": fingerprint, "source_files": files,
              "collector_sha256": digest(Path(__file__).read_bytes()), "checks": []}
    secrets = secret_values()
    py = sys.executable
    environment_probe = """
import os, platform, sys
print('Machine:', platform.node(), flush=True)
print('Python:', sys.version.split()[0], flush=True)
import django, pyodbc
print('Django:', django.get_version(), flush=True)
print('Available ODBC:', pyodbc.drivers(), flush=True)
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'config.settings')
django.setup()
from django.conf import settings
from django.db import connection
print('Configured ODBC:', settings.DATABASES['default']['OPTIONS']['driver'], flush=True)
with connection.cursor() as cursor:
    cursor.execute("SELECT @@SERVERNAME, DB_NAME(), CONVERT(nvarchar(128), SERVERPROPERTY('ProductVersion')), CONVERT(nvarchar(128), SERVERPROPERTY('Edition'))")
    print('SQL server/database/version/edition:', cursor.fetchone(), flush=True)
connection.close()
"""
    commands = [
        ("python", [py, "-u", "-c", environment_probe]),
        ("django_check", [py, "manage.py", "check", "--database", "default"]),
        ("migrations", [py, "manage.py", "showmigrations", "lichca"]),
        ("model_check", [py, "manage.py", "makemigrations", "--check", "--dry-run"]),
        ("pip_check", [py, "-m", "pip", "check"]),
    ]
    for check_id, argv in commands:
        report["checks"].append(run_check(check_id, argv, folder, secrets))
    if level == "day-du":
        if all(row["status"] == "DAT" for row in report["checks"]):
            database = "test_DT05_AI_" + uuid.uuid4().hex[:12]
            runner = ("import os; os.environ.setdefault('DJANGO_SETTINGS_MODULE','config.settings'); "
                      "from django.conf import settings; "
                      "settings.DATABASE_CONNECTION_POOLING = False; "
                      "settings.DATABASES['default']['OPTIONS']['connection_timeout'] = 30; "
                      f"settings.DATABASES['default'].setdefault('TEST', {{}})['NAME'] = '{database}'; "
                      "from django.core.management import execute_from_command_line; "
                      "execute_from_command_line(['manage.py','test','lichca','--noinput','--verbosity','1'])")
            report["checks"].append(run_check("django_tests", [py, "-u", "-c", runner], folder, secrets, 1800))
            report["checks"].append(run_check("retired_sql_guard", [py, "-u", "scripts/verify_sql_import.py"], folder, secrets, 600))
        else:
            for check_id in ("django_tests", "retired_sql_guard"):
                report["checks"].append({"id": check_id, "status": "CHUA_CHAY", "reason": "Environment checks failed."})
    _, after = source_snapshot()
    report["source_unchanged_during_run"] = after == fingerprint and git("rev-parse", "HEAD") == commit
    report["finished_at"] = timestamp()
    report["all_requested_checks_passed"] = report["source_unchanged_during_run"] and all(
        row["status"] == "DAT" for row in report["checks"])
    manifest = folder / "ket_qua.json"
    manifest.write_bytes((json.dumps(report, ensure_ascii=False, indent=2) + "\n").encode("utf-8"))
    lines = [f"# Kết quả tự động: {machine}", "", f"- Máy: `{report['hostname']}`",
             f"- Mức: `{level}`", f"- Commit: `{commit}`", f"- Bắt đầu: {report['started_at']}",
             f"- Kết thúc: {report['finished_at']}", f"- Dấu vân tay mã chạy: `{fingerprint}`",
             f"- Mã nguồn giữ nguyên trong lượt: {report['source_unchanged_during_run']}", "",
             "| Kiểm tra | Kết quả |", "|---|---|"]
    lines += [f"| {row['id']} | {row['status']} |" for row in report["checks"]]
    lines += ["", "Chỉ xác nhận các lệnh đã chạy. UI, người chạy và nghiệm thu ghi riêng trong TRANG_THAI.md.",
              "Xem ket_qua.json và từng tệp .txt để đối chiếu."]
    (folder / "KET_QUA.md").write_bytes(("\n".join(lines) + "\n").encode("utf-8"))
    print("Evidence:", manifest.relative_to(ROOT).as_posix(), flush=True)
    return 0 if report["all_requested_checks_passed"] else 1


def verify(manifest):
    manifest = manifest.resolve()
    folder = manifest.parent
    if not folder.is_relative_to(SHARED.resolve()):
        raise ValueError("Evidence must be inside PHOI_HOP_AI.")
    report = json.loads(manifest.read_text(encoding="utf-8"))
    if report.get("schema_version") != 1 or report.get("machine") not in {"hiep", "chung"}:
        raise ValueError("Unknown evidence format or machine.")
    if not folder.is_relative_to((SHARED / report["machine"] / "bang_chung").resolve()):
        raise ValueError("Machine does not match evidence folder.")
    commit = report.get("source_commit", "")
    if not re.fullmatch(r"[0-9a-f]{40}", commit) or git("cat-file", "-t", commit) != "commit":
        raise ValueError("Reported source commit is not available in this clone.")
    level = report.get("level")
    if level not in {"moi-truong", "day-du"}:
        raise ValueError("Unknown check level.")
    expected = BASE_CHECKS + (["django_tests", "retired_sql_guard"] if level == "day-du" else [])
    if [row["id"] for row in report["checks"]] != expected:
        raise ValueError("Missing, repeated or unexpected check entries.")
    for row in report["checks"]:
        if row["status"] == "CHUA_CHAY":
            continue
        path = (folder / row["log"]).resolve()
        if not path.is_relative_to(folder) or digest(path.read_bytes()) != row["sha256"]:
            raise ValueError(f"Evidence log mismatch: {row['id']}")
        passed = assess(row["id"], row["returncode"], path.read_text(encoding="utf-8"))
        if (row["status"] == "DAT") != passed:
            raise ValueError(f"Result contradicts log: {row['id']}")
    files, fingerprint = source_snapshot()
    if report["source_files"] != files or report["source_fingerprint"] != fingerprint:
        raise ValueError("Runtime source differs; inspect the reported commit/working tree before comparing results.")
    if not report["runtime_changes"]:
        subprocess.run(["git", "diff", "--quiet", commit, "--", *SOURCE_PATHS], cwd=ROOT, check=True)
    passed = report["source_unchanged_during_run"] and all(row["status"] == "DAT" for row in report["checks"])
    if passed != report["all_requested_checks_passed"]:
        raise ValueError("Summary contradicts detailed check results.")
    print(f"VERIFIED logs and runtime source. Machine={report['machine']} commit={commit} level={level}")
    print("Uncommitted runtime changes in reported run:", bool(report["runtime_changes"]))
    print("RESULT:", "DAT" if passed else "CON_LOI_HOAC_CHUA_CHAY")
    return 0 if passed else 1


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--may", choices=["hiep", "chung"])
    parser.add_argument("--muc", choices=["moi-truong", "day-du"], default="moi-truong")
    parser.add_argument("--verify", type=Path, help="Verify logs, result consistency and current runtime fingerprint.")
    args = parser.parse_args()
    try:
        if args.verify:
            return verify(args.verify)
        if not args.may:
            parser.error("--may is required when collecting evidence.")
        return collect(args.may, args.muc)
    except (OSError, ValueError, KeyError, subprocess.CalledProcessError) as error:
        print(f"ERROR: {error}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
