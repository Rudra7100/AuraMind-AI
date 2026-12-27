from datetime import date

import streamlit as st

from core import ai_engine, learning_engine as le
from database import db


def ask(key, system, text):
    if not key:
        st.warning("Add your Groq API key in the sidebar.")
        return None
    try:
        with st.spinner("Generating"):
            return ai_engine.complete(key, ai_engine.SMART, system, text)
    except Exception as e:
        st.error(f"Request failed ({type(e).__name__}). Try again.")


def study(key):
    topic = st.text_input("Topic", max_chars=100).strip()
    level = st.select_slider("Difficulty", ["Easy", "Medium", "Hard"], "Medium")
    a, b, c = st.columns(3)
    explain, cards, quiz = a.button("Explain"), b.button("Make flashcards"), c.button("Start quiz")
    if not topic:
        if explain or cards or quiz:
            st.warning("Enter a topic first.")
    else:
        text = f"Topic: {topic}. Difficulty: {level}."
        try:
            if explain and (out := ask(key, "Explain the topic clearly with one example.", text)):
                st.session_state.lesson = out
            if cards and (out := ask(key, le.CARDS, text)):
                for x in le.parse(out, ("front", "back")):
                    db.run("INSERT OR IGNORE INTO flashcards(topic,difficulty,front,back) VALUES(?,?,?,?)", (topic, level, str(x["front"]), str(x["back"])))
                st.success("Flashcards saved. Open the Review tab.")
            if quiz and (out := ask(key, le.QUIZ, text)):
                st.session_state.quiz = (topic, le.parse(out, ("question", "answer")))
                st.session_state.qid = st.session_state.get("qid", 0) + 1
                st.session_state.graded = set()
        except ValueError:
            st.error("The model returned an unusable reply. Try again.")
    if "lesson" in st.session_state:
        st.markdown(st.session_state.lesson)
    if "quiz" not in st.session_state:
        return
    name, questions = st.session_state.quiz
    st.subheader(f"Quiz: {name}")
    for n, q in enumerate(questions):
        k = f"{st.session_state.qid}-{n}"
        done = n in st.session_state.graded
        st.write(f"{n + 1}. {q['question']}")
        if q["options"]:
            pick = st.radio("Your answer", q["options"], index=None, key="r" + k, disabled=done)
            if not done and st.button("Check", key="c" + k) and pick:
                le.record(name, pick == q["answer"])
                st.session_state.graded.add(n)
                st.rerun()
            if done:
                (st.success if pick == q["answer"] else st.error)(f"Answer: {q['answer']}. {q.get('explanation', '')}")
        else:
            st.text_area("Your answer", key="t" + k)
            if st.checkbox("Show model answer", key="s" + k):
                st.info(str(q["answer"]))
                if not done:
                    right, wrong = st.button("I got it", key="y" + k), st.button("I missed it", key="n" + k)
                    if right or wrong:
                        le.record(name, right)
                        st.session_state.graded.add(n)
                        st.rerun()


def review():
    due = db.run("SELECT * FROM flashcards WHERE due<=? ORDER BY due,id", (date.today().isoformat(),))
    if not due:
        st.info("No cards due. Make some under Study, or come back later.")
        return
    card = due[0]
    st.caption(f"{len(due)} due. {card['topic']}, {card['difficulty']}")
    st.subheader(card["front"])
    if st.toggle("Reveal answer", key=f"f{card['id']}-{card['box']}"):
        st.write(card["back"])
        right, wrong = st.button("Correct"), st.button("Incorrect")
        if right or wrong:
            le.record(card["topic"], right, card["id"])
            st.session_state.pop(f"f{card['id']}-{card['box']}", None)
            st.rerun()


def progress():
    rows = db.run("SELECT topic, COUNT(*) n, SUM(correct) c FROM flashcard_reviews GROUP BY topic ORDER BY 1.0*SUM(correct)/COUNT(*)")
    if not rows:
        st.info("Answer some questions to see progress.")
        return
    total, right = sum(r["n"] for r in rows), sum(r["c"] for r in rows)
    days = {r["day"] for r in db.run("SELECT DISTINCT day FROM flashcard_reviews")}
    a, b, c, d = st.columns(4)
    a.metric("Attempted", total)
    b.metric("Correct / incorrect", f"{right} / {total - right}")
    c.metric("Accuracy", f"{right / total:.0%}")
    d.metric("Day streak", le.streak(days))
    for r in rows:
        score = r["c"] / r["n"]
        status = "Mastered" if r["n"] >= 5 and score >= 0.8 else "Revise this" if score < 0.6 else "Keep practising"
        st.progress(score, f"{r['topic']}: {score:.0%} of {r['n']}. {status}")
    for h in db.run("SELECT * FROM flashcard_reviews ORDER BY id DESC LIMIT 10"):
        st.caption(f"{h['day']}: {h['topic']}, {'correct' if h['correct'] else 'incorrect'}")


def render(key):
    st.header("Learning Lab")
    a, b, c = st.tabs(["Study", "Review", "Progress"])
    with a:
        study(key)
    with b:
        review()
    with c:
        progress()
