import sqlite3
from pathlib import Path

PATH = Path(__file__).with_name("auramind.db")


def run(sql, args=(), path=None):
    """Run one parameterized statement; return rows for SELECT, else the new row id."""
    con = sqlite3.connect(path or PATH, timeout=10)
    con.row_factory = sqlite3.Row
    try:
        with con:
            con.execute("PRAGMA foreign_keys=ON")
            cur = con.execute(sql, args)
            return [dict(r) for r in cur.fetchall()] if cur.description else cur.lastrowid
    finally:
        con.close()


def init(path=None):
    for stmt in Path(__file__).with_name("schema.sql").read_text().split(";"):
        if stmt.strip():
            run(stmt, path=path)
