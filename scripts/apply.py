"""Load the numbered schema files into MySQL. Run after schema/starter.sql.

    python scripts/apply.py            # load into an empty database
    python scripts/apply.py --reset    # DROP the database, then load it again

Works on Windows, macOS and Linux (Python 3.11+, PyMySQL).
Connects as a MySQL admin, because creating triggers and functions can
require more privileges than the app account has.
"""
import argparse
import getpass
import re
import sys
import tomllib
from pathlib import Path

import pymysql

ROOT = Path(__file__).resolve().parent.parent


def statements(path):
    """Split a .sql file into statements, honouring DELIMITER lines."""
    delimiter, buffer = ";", []
    for line in path.read_text(encoding="utf-8-sig").splitlines():
        stripped = line.strip()
        if not stripped or stripped.startswith("--"):
            continue
        if stripped.upper().startswith("DELIMITER "):
            delimiter = stripped.split()[1]
            continue
        code = re.sub(r"\s--\s.*$", "", line).rstrip()  # drop trailing comment
        if code.endswith(delimiter):
            buffer.append(code[: -len(delimiter)])
            yield "\n".join(buffer)
            buffer = []
        else:
            buffer.append(code)
    if buffer:
        sys.exit(f"{path.name}: last statement doesn't end with '{delimiter}'. "
                 "Check its DELIMITER lines.")


def main():
    parser = argparse.ArgumentParser(description="Load the hospital schema.")
    parser.add_argument("--user", default="root", help="MySQL admin user (default: root)")
    parser.add_argument("--reset", action="store_true",
                        help="drop the database first (deletes all data)")
    args = parser.parse_args()

    with open(ROOT / ".streamlit" / "secrets.toml", "rb") as f:
        config = tomllib.load(f)["mysql"]
    database = config["database"]

    # Parse everything before touching the server.
    files = sorted((ROOT / "schema").glob("[0-9]*.sql"))
    if not files:
        sys.exit("No numbered .sql files found in schema/.")
    scripts = [(path.name, list(statements(path))) for path in files]

    conn = pymysql.connect(
        host=config["host"], port=int(config["port"]), user=args.user,
        password=getpass.getpass(f"MySQL password for {args.user}: "),
        charset="utf8mb4", autocommit=True,
    )
    with conn, conn.cursor() as cur:
        if args.reset:
            if input(f"Type '{database}' to delete it and all its data: ") != database:
                sys.exit("Cancelled.")
            cur.execute(f"DROP DATABASE IF EXISTS `{database}`")
        cur.execute(f"CREATE DATABASE IF NOT EXISTS `{database}` "
                    "CHARACTER SET utf8mb4 COLLATE utf8mb4_0900_ai_ci")
        cur.execute(f"USE `{database}`")
        cur.execute("SHOW TABLES")
        if cur.fetchall():
            sys.exit(f"'{database}' already has tables. Use --reset to rebuild it.")

        for name, script in scripts:
            for number, sql in enumerate(script, 1):
                try:
                    cur.execute(sql)
                except pymysql.MySQLError as error:
                    sys.exit(f"{name}, statement {number} failed: {error}\n"
                             "Fix it, then run again with --reset.")
            print(f"Applied {name}")
    print("Schema loaded.")


if __name__ == "__main__":
    main()