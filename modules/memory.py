import json

import streamlit as st

from core import memory_engine
from database import db


def render():
    st.header("Memory Vault")
    term = st.text_input("Search memories")
    rows = db.run("SELECT * FROM memories WHERE content LIKE ? ORDER BY pinned DESC, id DESC", (f"%{term}%",))
    with st.form("add", clear_on_submit=True):
        text = st.text_input("Add a memory")
        if st.form_submit_button("Save memory"):
            memory_engine.save([{"content": text, "confidence": 1}])
            st.rerun()
    if not rows:
        st.info("No memories to show.")
    for r in rows:
        i = r["id"]
        with st.expander(("📌 " if r["pinned"] else "") + r["content"][:80]):
            st.caption(f"#{i}, {r['category']}, confidence {r['confidence']:.0%}, source chat {r['source']}, created {r['created']}, updated {r['updated']}")
            new = st.text_area("Content", r["content"], key=f"m{i}")
            pin = st.checkbox("Pin", bool(r["pinned"]), key=f"p{i}")
            exp = st.text_input("Expires (YYYY-MM-DD, optional)", r["expires"] or "", key=f"e{i}")
            if st.button("Save changes", key=f"s{i}"):
                db.run("UPDATE OR IGNORE memories SET content=?,pinned=?,expires=?,updated=CURRENT_TIMESTAMP WHERE id=?", (new, int(pin), exp or None, i))
                st.rerun()
            if st.button("Delete", key=f"d{i}"):
                db.run("DELETE FROM memories WHERE id=?", (i,))
                st.rerun()
    st.download_button("Export memories", json.dumps(db.run("SELECT * FROM memories"), indent=2), "memories.json")
    if st.checkbox("I want to erase every memory") and st.button("Clear all memories"):
        db.run("DELETE FROM memories")
        st.rerun()
