import json
import time

import pandas as pd
import plotly.express as px
import streamlit as st

from core import ai_engine
from database import db

SCORES = ["relevance", "accuracy", "completeness", "instructions", "hallucination"]


def chart(title, sql):
    rows = db.run(sql)
    st.subheader(title)
    if rows:
        st.plotly_chart(px.bar(pd.DataFrame(rows), x="x", y="y", labels={"x": "", "y": ""}))
    else:
        st.caption("No data yet.")


def analytics():
    st.header("Analytics Dashboard")
    for col, table in zip(st.columns(4), ["conversations", "memories", "tasks", "documents"]):
        col.metric(table.title(), db.run(f"SELECT COUNT(*) n FROM {table}")[0]["n"])
    chart("Messages you sent per day (UTC)", "SELECT date(created) x, COUNT(*) y FROM messages WHERE role='user' GROUP BY x")
    chart("Memories added per day", "SELECT date(created) x, COUNT(*) y FROM memories GROUP BY x")
    chart("Tasks", "SELECT CASE done WHEN 1 THEN 'Done' ELSE 'Open' END x, COUNT(*) y FROM tasks GROUP BY x")
    chart("Learning answers per day", "SELECT day x, COUNT(*) y FROM flashcard_reviews GROUP BY x")
    chart("Accuracy by topic (%)", "SELECT topic x, 100.0*AVG(correct) y FROM flashcard_reviews GROUP BY x")


def journal(key):
    st.header("Journal")
    st.caption("Optional. Entries stay in your database unless you ask for a summary, which sends them to Groq.")
    with st.form("journal", clear_on_submit=True):
        text = st.text_area("Today's entry", max_chars=5000)
        if st.form_submit_button("Save entry") and text.strip():
            db.run("INSERT INTO journal_entries(content) VALUES(?)", (text.strip(),))
    if st.button("Summarize the last 7 days"):
        rows = db.run("SELECT day,content FROM journal_entries WHERE day>=date('now','-6 days')")
        if not key or not rows:
            st.warning("You need a Groq API key and a recent entry.")
        else:
            try:
                st.markdown(ai_engine.complete(key, ai_engine.SMART, "Summarize progress and recurring challenges stated in these entries. "
                    "Do not diagnose or infer sensitive traits.", json.dumps(rows)))
            except Exception as e:
                st.error(f"Request failed ({type(e).__name__}).")
    term = st.text_input("Search entries")
    for r in db.run("SELECT * FROM journal_entries WHERE content LIKE ? ORDER BY id DESC", (f"%{term}%",)):
        with st.expander(f"{r['day']}: {r['content'][:50]}"):
            st.text(r["content"])
            if st.button("Delete", key=f"j{r['id']}"):
                db.run("DELETE FROM journal_entries WHERE id=?", (r["id"],))
                st.rerun()


def graph():
    st.header("Knowledge Graph")
    edges = []
    for r in db.run("SELECT g.title a, t.title b FROM tasks t JOIN goals g ON g.id=t.goal_id LIMIT 60"):
        edges.append(("Goal: " + r["a"], "Task: " + r["b"]))
    for r in db.run("SELECT c.title a, m.content b FROM memories m JOIN conversations c ON c.id=m.source LIMIT 40"):
        edges.append(("Chat: " + r["a"], "Memory: " + r["b"]))
    for r in db.run("SELECT topic a, front b FROM flashcards LIMIT 40"):
        edges.append(("Topic: " + r["a"], "Card: " + r["b"]))
    if not edges:
        st.info("Links appear once you have goal tasks, learned memories or flashcards.")
        return
    q = lambda s: json.dumps(s[:50], ensure_ascii=False)
    st.graphviz_chart("digraph{rankdir=LR;node[shape=box];" + "".join(f"{q(a)}->{q(b)};" for a, b in edges) + "}")


def evaluation(key):
    st.header("AI Evaluation Lab")
    st.caption("Scores are your own judgement, not an objective measure of accuracy.")
    past = [r["question"] for r in db.run("SELECT DISTINCT question FROM model_evaluations")]
    reuse = st.selectbox("Saved test case", ["New question", *past])
    question = st.text_area("Question", "" if reuse == "New question" else reuse, max_chars=4000)
    if st.button("Compare both models") and question.strip():
        if not key:
            st.warning("Add your Groq API key in the sidebar.")
        else:
            try:
                for model in (ai_engine.FAST, ai_engine.SMART):
                    start = time.perf_counter()
                    answer = ai_engine.complete(key, model, "Answer the question.", question)
                    db.run("INSERT INTO model_evaluations(question,model,answer,seconds) VALUES(?,?,?,?)",
                           (question, model, answer, time.perf_counter() - start))
            except Exception as e:
                st.error(f"Request failed ({type(e).__name__}).")
    for r in db.run("SELECT * FROM model_evaluations ORDER BY id DESC LIMIT 6"):
        with st.expander(f"{r['model']}: {r['question'][:50]} ({r['seconds']:.1f}s, {len(r['answer'])} characters)"):
            st.markdown(r["answer"])
            values = [st.slider("Hallucination risk (5 is high)" if s == "hallucination" else s.title(), 1, 5, r[s] or 3, key=f"{s}{r['id']}") for s in SCORES]
            if st.button("Save rating", key=f"rate{r['id']}"):
                db.run(f"UPDATE model_evaluations SET {','.join(s + '=?' for s in SCORES)} WHERE id=?", (*values, r["id"]))
                st.success("Rating saved.")
    history = db.run("SELECT model, COUNT(*) runs, ROUND(AVG(seconds),1) seconds, " +
                     ", ".join(f"ROUND(AVG({s}),1) {s}" for s in SCORES) + " FROM model_evaluations GROUP BY model")
    if history:
        st.subheader("History")
        st.dataframe(history, hide_index=True)
