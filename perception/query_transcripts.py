#!/usr/bin/env python3
"""CLI to query recent transcripts from the world model DB."""
import os
import sqlite3
import sys
from pathlib import Path


def get_default_db() -> Path:
    for p in (
        Path(__file__).parent / "config.yaml",
        Path(__file__).parent.parent / "worldmodel" / "worldmodel.db",
        Path("worldmodel.db"),
    ):
        if p.name == "config.yaml" and p.exists():
            try:
                import yaml
                with open(p) as f:
                    cfg = yaml.safe_load(f) or {}
                db = cfg.get("worldmodel_db") or os.environ.get("WORLDMODEL_DB", "worldmodel.db")
                if not os.path.isabs(db):
                    db = Path(__file__).parent / db
                return Path(db)
            except Exception:
                pass
        if p.suffix == ".db" and p.exists():
            return p
    return Path(__file__).parent.parent / "worldmodel" / "worldmodel.db"


def main() -> None:
    db_path = os.environ.get("WORLDMODEL_DB") or str(get_default_db())
    limit = 10
    if len(sys.argv) > 1:
        try:
            limit = int(sys.argv[1])
        except ValueError:
            pass
    if len(sys.argv) > 2:
        db_path = sys.argv[2]

    if not Path(db_path).exists():
        print(f"DB not found: {db_path}", file=sys.stderr)
        sys.exit(1)

    conn = sqlite3.connect(db_path)
    conn.row_factory = sqlite3.Row
    rows = conn.execute(
        "SELECT id, timestamp, room, speaker, utterance FROM transcripts ORDER BY timestamp DESC LIMIT ?",
        (limit,),
    ).fetchall()
    conn.close()

    for r in rows:
        speaker = r["speaker"] or "?"
        print(f"[{r['room']}, {r['timestamp']}] {speaker}: {r['utterance'][:100]}")


if __name__ == "__main__":
    main()
