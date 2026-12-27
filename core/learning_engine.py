import json
import re
from datetime import date, timedelta

from database import db

GAPS = [0, 1, 3, 7, 14, 30]
CARDS = 'Make 8 flashcards. Reply ONLY with a JSON list: [{"front":"question","back":"answer"}]'
QUIZ = ('Make 5 questions: 4 multiple choice and 1 short answer. Reply ONLY with a JSON list: '
        '[{"question":"...","options":["..."],"answer":"exact option text","explanation":"..."}]. '
        'For the short answer use an empty options list.')


def parse(raw, keys):
    match = re.search(r"\[.*\]", raw, re.S)
    items = json.loads(match.group()) if match else []
    good = [i for i in items if isinstance(i, dict) and all(str(i.get(k, "")).strip() for k in keys)]
    for i in good:
        options = i.get("options")
        i["options"] = [str(o) for o in options] if isinstance(options, list) else []
        if i["options"] and i.get("answer") not in i["options"]:
            i["options"] = []
    if not good:
        raise ValueError("No usable questions. Try again.")
    return good


def record(topic, correct, card=None, path=None):
    today = date.today()
    db.run("INSERT INTO flashcard_reviews(card_id,topic,correct,day) VALUES(?,?,?,?)", (card, topic, int(correct), today.isoformat()), path)
    if card:
        box = db.run("SELECT box FROM flashcards WHERE id=?", (card,), path)[0]["box"]
        box = min(box + 1, 5) if correct else 0
        db.run("UPDATE flashcards SET box=?,due=? WHERE id=?", (box, (today + timedelta(days=GAPS[box])).isoformat(), card), path)


def streak(days, today=None):
    day = today or date.today()
    if day.isoformat() not in days:
        day -= timedelta(days=1)
    n = 0
    while day.isoformat() in days:
        n, day = n + 1, day - timedelta(days=1)
    return n
