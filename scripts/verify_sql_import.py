"""Verify that the historical standalone SQL installer cannot write to a database."""

from pathlib import Path
import re
import sys


SQL_FILE = Path(__file__).resolve().with_name("auto_import.sql")


def main():
    sql = SQL_FILE.read_text(encoding="utf-8-sig")
    statements = "\n".join(line for line in sql.splitlines() if not line.lstrip().startswith("--")).strip()
    if not re.fullmatch(r"THROW 51000, N'[^'\r\n]+', 1;", statements):
        sys.exit("FAIL: retired auto_import.sql must contain exactly one error statement and no SQL writes.")
    print("PASS: historical SQL installer refuses execution without touching a database.")


if __name__ == "__main__":
    main()