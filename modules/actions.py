import json
import re

import streamlit as st

from core import ai_engine, learning_engine as le
from database import db

TODO = 'List the action items. Reply ONLY with a JSON list: [{"title":"...","priority":"High|Medium|Low"}]'
NOTES = ("Write markdown notes with: title, key ideas, explanations, action items, useful code and conclusions. "
         "Use only what is in the conversation.")


def render(key, cid, msgs):
    a, b, c = st.columns(3)
    todo, cards, notes = a.button("Extract to-do list"), b.button("Make flashcards"), c.button("Export chat notes")
    if (todo or cards or notes) and not key:
        st.warning("Add your Groq API key in the sidebar.")
    elif todo or cards or notes:
        chat = "\n".join(f"{m['role']}: {m['content']}" for m in msgs)[-12000:]
        try:
            with st.spinner("Working"):
                out = ai_engine.complete(key, ai_engine.SMART, TODO if todo else le.CARDS if cards else NOTES, chat)
            if todo:
                items = json.loads(re.search(r"\[.*\]", out, re.S).group())
                titles = [i for i in items if str(i.get("title", "")).strip()]
                for i in titles:
                    p = i.get("priority") if i.get("priority") in ("High", "Low") else "Medium"
                    db.run("INSERT INTO tasks(title,priority) VALUES(?,?)", (str(i["title"]), p))
                st.success(f"Added {len(titles)} tasks. Edit them in Productivity Hub.")
            elif cards:
                topic = db.run("SELECT title FROM conversations WHERE id=?", (cid,))[0]["title"]
                for x in le.parse(out, ("front", "back")):
                    db.run("INSERT OR IGNORE INTO flashcards(topic,difficulty,front,back) VALUES(?,?,?,?)", (topic, "Medium", str(x["front"]), str(x["back"])))
                st.success("Flashcards saved. Review them in Learning Lab.")
            else:
                st.session_state.notes = (cid, out)
        except Exception as e:
            st.error(f"That did not work ({type(e).__name__}). Try again.")
    if st.session_state.get("notes", (None,))[0] == cid:
        st.download_button("Download notes (.md)", st.session_state.notes[1], "notes.md")
