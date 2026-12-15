"""Inspect a snapshot or seed the volume from a verified read-only copy."""

import argparse
from contextlib import closing
import json
import os
from pathlib import Path
import shutil
import sqlite3
import tempfile


VOLUME_DB = Path("/srv/cineinfo/data/db.sqlite3")


def database_state(path):
    uri = path.resolve().as_uri() + "?mode=ro"
    with closing(sqlite3.connect(uri, uri=True)) as db, db:
        db.execute("BEGIN")
        if db.execute("PRAGMA integrity_check").fetchall() != [("ok",)]:
            raise ValueError("SQLite integrity_check failed")
        if db.execute("PRAGMA foreign_key_check").fetchone() is not None:
            raise ValueError("SQLite foreign_key_check failed")
        schema = db.execute(
            "SELECT type, name, tbl_name, sql FROM sqlite_master ORDER BY type, name"
        ).fetchall()
        counts = {}
        for kind, name, _, _ in schema:
            if kind == "table":
                quoted_name = '"' + name.replace('"', '""') + '"'
                counts[name] = db.execute("SELECT count(*) FROM " + quoted_name).fetchone()[0]
    return {"integrity": "ok", "schema": schema, "counts": counts}


def seed(source):
    for suffix in ("-journal", "-wal", "-shm"):
        if os.path.lexists(str(source) + suffix):
            raise ValueError("Import requires a standalone snapshot")
    if VOLUME_DB.exists():
        raise FileExistsError("The SQLite volume already has a database")
    with tempfile.NamedTemporaryFile(dir=str(VOLUME_DB.parent), prefix=".import-") as handle:
        with source.open("rb") as snapshot:
            header = snapshot.read(100)
            if header[:16] != b"SQLite format 3\x00" or header[18:20] != b"\x01\x01":
                raise ValueError("Import requires a rollback-mode SQLite snapshot")
            handle.write(header)
            shutil.copyfileobj(snapshot, handle)
        handle.flush()
        os.fsync(handle.fileno())
        state = database_state(Path(handle.name))
        os.link(handle.name, str(VOLUME_DB))
        return state


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("database", type=Path)
    parser.add_argument("--seed", action="store_true")
    args = parser.parse_args()
    print(json.dumps(seed(args.database) if args.seed else database_state(args.database),
                     indent=2, sort_keys=True))
