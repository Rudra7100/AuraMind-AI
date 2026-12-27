from datetime import date, timedelta

import pandas as pd
import streamlit as st

from core import ai_engine, planner
from database import db


def tasks_tab():
    goals = {g["id"]: g["title"] for g in db.run("SELECT * FROM goals")}
    gid = st.selectbox("Show tasks for", [None, *goals], format_func=lambda i: goals.get(i, "All tasks"))
    rows = db.run("SELECT id,done,title,priority,due FROM tasks WHERE ? IS NULL OR goal_id=? ORDER BY done,due", (gid, gid))
    df = pd.DataFrame(rows, columns=["id", "done", "title", "priority", "due"])
    df["done"] = df["done"].astype(bool)
    df["due"] = pd.to_datetime(df["due"]).dt.date
    if rows:
        st.progress(float(df["done"].mean()), f"{df['done'].sum()} of {len(df)} done")
    edited = st.data_editor(df, num_rows="dynamic", hide_index=True, key=f"tasks{gid}", column_config={
        "id": None, "done": st.column_config.CheckboxColumn("Done", default=False),
        "title": st.column_config.TextColumn("Task", required=True),
        "priority": st.column_config.SelectboxColumn("Priority", options=["High", "Medium", "Low"], default="Medium"),
        "due": st.column_config.DateColumn("Deadline")})
    if st.button("Save tasks"):
        kept = set()
        for r in edited.to_dict("records"):
            if pd.isna(r["title"]) or not str(r["title"]).strip():
                continue
            vals = (str(r["title"]).strip(), r["priority"] or "Medium",
                    None if pd.isna(r["due"]) else str(r["due"])[:10], int(r["done"] is True or r["done"] == 1))
            if pd.isna(r["id"]):
                db.run("INSERT INTO tasks(title,priority,due,done,goal_id) VALUES(?,?,?,?,?)", (*vals, gid))
            else:
                kept.add(int(r["id"]))
                db.run("UPDATE tasks SET title=?,priority=?,due=?,done=? WHERE id=?", (*vals, int(r["id"])))
        for r in rows:
            if r["id"] not in kept:
                db.run("DELETE FROM tasks WHERE id=?", (r["id"],))
        st.session_state.pop(f"tasks{gid}", None)
        st.rerun()
    st.subheader("Next 7 days")
    upcoming = db.run("SELECT due,title,priority FROM tasks WHERE done=0 AND due<=? ORDER BY due",
                      ((date.today() + timedelta(days=6)).isoformat(),))
    for t in upcoming:
        late = " (overdue)" if t["due"] < date.today().isoformat() else ""
        st.text(f"{t['due']}{late}: {t['title']} [{t['priority']}]")
    if not upcoming:
        st.caption("Nothing due.")


def goals_tab():
    with st.form("goal", clear_on_submit=True):
        title = st.text_input("New goal")
        horizon = st.selectbox("Type", ["Daily", "Weekly", "Monthly", "Long-term"])
        if st.form_submit_button("Add goal") and title.strip():
            db.run("INSERT INTO goals(title,horizon,notes) VALUES(?,?,'')", (title.strip(), horizon))
    for g in db.run("SELECT g.*, COUNT(t.id) n, COALESCE(SUM(t.done),0) d FROM goals g LEFT JOIN tasks t ON t.goal_id=g.id GROUP BY g.id ORDER BY g.id DESC"):
        i = g["id"]
        with st.expander(f"{g['horizon']}: {g['title']} ({g['d']}/{g['n']} tasks)"):
            st.progress(g["d"] / g["n"] if g["n"] else 0.0)
            name = st.text_input("Title", g["title"], key=f"gt{i}")
            notes = st.text_area("Plan and notes", g["notes"] or "", key=f"gn{i}", height=200)
            if st.button("Save goal", key=f"gs{i}") and name.strip():
                db.run("UPDATE goals SET title=?,notes=? WHERE id=?", (name.strip(), notes, i))
                st.rerun()
            if st.button("Delete goal and its tasks", key=f"gd{i}"):
                db.run("DELETE FROM goals WHERE id=?", (i,))
                st.rerun()


def planner_tab(key):
    goal = st.text_input("Describe your goal", placeholder="Become an AI engineer within 12 months")
    feedback = st.text_input("Feedback on the draft (optional)")
    if st.button("Generate plan") and goal.strip():
        if not key:
            st.warning("Add your Groq API key in the sidebar.")
        else:
            try:
                old = st.session_state.get("plan", (None, {}))[1]
                text = f"Goal: {goal}\nFeedback: {feedback}\nPrevious draft: {old if feedback else ''}"
                with st.spinner("Planning"):
                    st.session_state.plan = (goal, planner.parse(ai_engine.complete(key, ai_engine.SMART, planner.PROMPT, text)))
            except Exception as e:
                st.error(f"Could not make a plan ({type(e).__name__}). Try again.")
    if "plan" in st.session_state:
        name, plan = st.session_state.plan
        st.markdown(plan["overview"])
        st.dataframe(plan["tasks"], hide_index=True)
        if st.button("Save plan"):
            planner.save(name, plan)
            del st.session_state.plan
            st.session_state.toast = "Plan saved. Edit it under Tasks and Goals."
            st.rerun()


def habits_tab():
    with st.form("habit", clear_on_submit=True):
        name = st.text_input("New habit")
        if st.form_submit_button("Add habit") and name.strip():
            db.run("INSERT OR IGNORE INTO habits(name) VALUES(?)", (name.strip(),))
    today = date.today().isoformat()
    week = (date.today() - timedelta(days=6)).isoformat()
    for h in db.run("SELECT * FROM habits"):
        i = h["id"]
        done = bool(db.run("SELECT 1 FROM habit_log WHERE habit_id=? AND day=?", (i, today)))
        now = st.checkbox(f"{h['name']} (today)", done, key=f"h{i}{today}")
        if now != done:
            db.run("INSERT OR IGNORE INTO habit_log VALUES(?,?)" if now else "DELETE FROM habit_log WHERE habit_id=? AND day=?", (i, today))
        count = db.run("SELECT COUNT(*) n FROM habit_log WHERE habit_id=? AND day>=?", (i, week))[0]["n"]
        st.progress(count / 7, f"{count} of the last 7 days")
        if st.button("Delete habit", key=f"hd{i}"):
            db.run("DELETE FROM habits WHERE id=?", (i,))
            st.rerun()


def render(key):
    st.header("Productivity Hub")
    a, b, c, d = st.tabs(["Tasks", "Goals", "AI planner", "Habits"])
    with a:
        tasks_tab()
    with b:
        goals_tab()
    with c:
        planner_tab(key)
    with d:
        habits_tab()
