import os

import streamlit as st

from core import backup
from database import db


def render():
    st.header("Settings and Privacy")
    st.caption("The API key, learning switch and wallpaper are in the sidebar. A backup holds all your private data.")
    if st.button("Prepare backup"):
        st.download_button("Download backup", backup.dump(), "auramind-backup.db")
    up = None if os.getenv("MULTI_USER") == "true" else st.file_uploader("Restore from a backup (replaces current data)", ["db"])
    if up and st.checkbox("Replace my current data") and st.button("Restore"):
        try:
            backup.restore(up.getvalue())
            st.success("Restored.")
        except Exception as e:
            st.error(f"Restore failed: {e}")
    sure = st.checkbox("I understand that clearing cannot be undone")
    for label, table in (("Clear conversation history", "conversations"), ("Clear memories", "memories"), ("Clear journal", "journal_entries")):
        if st.button(label, disabled=not sure):
            db.run(f"DELETE FROM {table}")
            st.session_state.pop("cid", None)
            st.success("Cleared.")
