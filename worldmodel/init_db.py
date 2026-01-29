#!/usr/bin/env python3
"""Initialize world model SQLite database from schema."""
import os
import sqlite3

SCHEMA_PATH = os.path.join(os.path.dirname(__file__), "schema.sql")


def init_db(db_path: str = "worldmodel.db") -> None:
    with open(SCHEMA_PATH) as f:
        schema = f.read()
    conn = sqlite3.connect(db_path)
    conn.executescript(schema)
    conn.commit()
    conn.close()
    print(f"Initialized {db_path}")


if __name__ == "__main__":
    import sys
    path = sys.argv[1] if len(sys.argv) > 1 else "worldmodel.db"
    init_db(path)
