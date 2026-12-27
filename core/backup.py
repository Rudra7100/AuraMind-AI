import sqlite3
import tempfile
from pathlib import Path

from database import db


def copy(source, target):
    a, b = sqlite3.connect(source), sqlite3.connect(target)
    try:
        a.backup(b)
    finally:
        a.close()
        b.close()


def dump(path=None):
    with tempfile.TemporaryDirectory() as folder:
        out = Path(folder) / "backup.db"
        copy(path or db.current(), out)
        return out.read_bytes()


def restore(data, path=None):
    if not data.startswith(b"SQLite format 3\x00"):
        raise ValueError("Not a SQLite backup.")
    with tempfile.TemporaryDirectory() as folder:
        src = Path(folder) / "in.db"
        src.write_bytes(data)
        check = sqlite3.connect(src)
        try:
            ok = check.execute("PRAGMA integrity_check").fetchone()[0] == "ok"
            items = check.execute("SELECT type,name FROM sqlite_master").fetchall()
        finally:
            check.close()
        names = {n for _, n in items}
        if not ok or not {"conversations", "messages", "memories"} <= names or any(t in ("trigger", "view") for t, _ in items):
            raise ValueError("This is not a valid AuraMind backup.")
        copy(src, path or db.current())
    db.init(path)
