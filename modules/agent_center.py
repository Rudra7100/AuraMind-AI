import json

import streamlit as st

from core import agent_engine as ag, ai_engine
from database import db


def store(rid, state):
    db.run("UPDATE agent_runs SET state=? WHERE id=?", (json.dumps(state), rid))


def render(key):
    st.header("Agent Command Center")
    st.caption("The agent writes text only. It does not take actions outside this app.")
    ask = lambda system, text: ai_engine.complete(key, ai_engine.SMART, system, text)
    goal = st.text_area("What should the agent do?", max_chars=2000)
    if st.button("Make a plan") and goal.strip():
        if not key:
            st.warning("Add your Groq API key in the sidebar.")
        else:
            try:
                steps = ag.parse_plan(ask(ag.PLAN, goal))
                db.run("INSERT INTO agent_runs(goal,state) VALUES(?,?)",
                       (goal, json.dumps({"steps": steps, "results": [], "status": "planned"})))
                st.rerun()
            except Exception as e:
                st.error(f"Planning failed ({type(e).__name__}). Try again.")
    runs = {r["id"]: r for r in db.run("SELECT * FROM agent_runs ORDER BY id DESC")}
    if not runs:
        return
    rid = st.selectbox("Run", list(runs), format_func=lambda i: f"#{i} {runs[i]['goal'][:60]}")
    run = runs[rid]
    state = json.loads(run["state"])
    status, total = state["status"], len(state["steps"])
    st.progress(len(state["results"]) / total, f"{status}: {len(state['results'])} of {total} steps done")
    for i, step in enumerate(state["steps"]):
        if i < len(state["results"]):
            with st.expander(f"Done: {step}"):
                st.markdown(state["results"][i])
        else:
            st.write(f"Pending: {step}")

    def button(label, new):
        if st.button(label, key=f"{label}{rid}"):
            state["status"] = new
            store(rid, state)
            st.rerun()

    if status == "planned":
        button("Approve and run", "running")
    if status == "running":
        button("Pause", "paused")
    if status == "paused":
        button("Resume", "running")
    if status == "failed":
        st.error(f"Step failed: {state.get('error')}")
        button("Retry failed step", "running")
    if status not in ("done", "cancelled"):
        button("Cancel run", "cancelled")
    if state.get("final"):
        st.subheader("Final result")
        st.markdown(state["final"])
        st.download_button("Download result", state["final"], f"agent-{rid}.md")
    if status == "running":
        if not key:
            st.warning("Add your Groq API key to continue.")
            return
        with st.spinner("Working"):
            store(rid, ag.advance(state, run["goal"], ask))
        st.rerun()
