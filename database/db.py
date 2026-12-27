import hashlib
import os
import sqlite3
import tempfile
from pathlib import Path

PATH = Path(__file__).with_name("auramind.db")


def user_path(email):
    folder = PATH.parent / "users"
    folder.mkdir(exist_ok=True)
    return folder / (hashlib.sha256(email.strip().lower().encode()).hexdigest() + ".db")


class DailyLimitReached(Exception):
    pass


def use_quota(limit, path=None):
    run("CREATE TABLE IF NOT EXISTS ai_usage(day TEXT PRIMARY KEY, n INTEGER)", path=path)
    run("INSERT INTO ai_usage VALUES(date('now'),1) ON CONFLICT(day) DO UPDATE SET n=n+1", path=path)
    if run("SELECT n FROM ai_usage WHERE day=date('now')", path=path)[0]["n"] > limit:
        raise DailyLimitReached


def current():
    """In public demo mode each browser session gets its own temporary database."""
    if os.getenv("MULTI_USER") == "true":
        import streamlit as st
        if not st.user.is_logged_in:
            raise PermissionError("Sign in first")
        return user_path(st.user.email)
    if os.getenv("PUBLIC_DEMO") != "true":
        return PATH
    import streamlit as st
    if "db_path" not in st.session_state:
        st.session_state.db_path = Path(tempfile.mkdtemp()) / "visitor.db"
    return st.session_state.db_path


def run(sql, args=(), path=None):
    """Run one parameterized statement; return rows for SELECT, else the new row id."""
    con = sqlite3.connect(path or current(), timeout=10)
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
