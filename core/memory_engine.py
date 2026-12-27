import json
import re
from difflib import SequenceMatcher

from core import ai_engine
from database import db

SECRET = re.compile(r"password|passwd|api[ _-]?key|secret|token|\bpin\b|\bcvv\b|\botp\b|aadhaar|\bpan\b|diagnos|\d{9,}|gsk_|sk-", re.I)
PROMPT = ('Extract lasting facts about the user (goals, preferences, projects, deadlines, interests). '
          'Skip temporary remarks, secrets, health, financial and other sensitive data. Reply ONLY with a JSON list: '
          '[{"content":"...","category":"goal|preference|fact|deadline|project|interest","confidence":0.0}]')


def parse(raw):
    match = re.search(r"\[.*\]", raw, re.S)
    try:
        items = json.loads(match.group()) if match else []
    except json.JSONDecodeError:
        return []
    return [i for i in items if isinstance(i, dict) and isinstance(i.get("content"), str)]


def save(items, source=None, path=None):
    old = [m["content"].lower() for m in db.run("SELECT content FROM memories", path=path)]
    added = 0
    for item in items:
        text = item["content"].strip()[:500]
        try:
            conf = float(item.get("confidence", 0))
        except (TypeError, ValueError):
            continue
        if not text or conf < 0.6 or SECRET.search(text):
            continue
        if any(SequenceMatcher(None, text.lower(), o).ratio() > 0.9 for o in old):
            continue
        db.run("INSERT INTO memories(content,category,confidence,source) VALUES(?,?,?,?)",
               (text, str(item.get("category", "fact")), min(conf, 1.0), source), path)
        old.append(text.lower())
        added += 1
    return added


def learn(key, text, source):
    if SECRET.search(text):
        return 0
    return save(parse(ai_engine.complete(key, ai_engine.FAST, PROMPT, text)), source)


def relevant(query, limit=8, path=None):
    words = set(re.findall(r"\w{4,}", query.lower()))
    rows = db.run("SELECT * FROM memories WHERE expires IS NULL OR expires>=date('now')", path=path)
    scored = [(r["pinned"] * 100 + len(words & set(re.findall(r"\w{4,}", r["content"].lower()))), r) for r in rows]
    return [r["content"] for s, r in sorted(scored, key=lambda x: -x[0]) if s][:limit]
