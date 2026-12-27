import json
import re
from datetime import date, timedelta

from database import db

PROMPT = ('Plan the goal. Reply ONLY with JSON: {"overview":"markdown with milestones, weekly targets and '
          'resources to look for (no URLs)","tasks":[{"title":"...","day":1,"priority":"High|Medium|Low"}]}. '
          'Give at most 30 daily actions covering the first 4 weeks. day counts from 1.')


def parse(raw):
    match = re.search(r"\{.*\}", raw, re.S)
    data = json.loads(match.group()) if match else {}
    tasks = []
    for t in data.get("tasks", [])[:30]:
        try:
            title, day = str(t["title"]).strip(), max(1, min(int(t["day"]), 366))
        except (KeyError, TypeError, ValueError):
            continue
        priority = t.get("priority") if t.get("priority") in ("High", "Medium", "Low") else "Medium"
        if title:
            tasks.append({"title": title, "day": day, "priority": priority})
    if not tasks:
        raise ValueError("The plan had no usable tasks. Try again.")
    return {"overview": str(data.get("overview", "")), "tasks": tasks}


def save(goal, plan, path=None):
    gid = db.run("INSERT INTO goals(title,horizon,notes) VALUES(?,?,?)", (goal, "Long-term", plan["overview"]), path)
    for t in plan["tasks"]:
        due = date.today() + timedelta(days=t["day"] - 1)
        db.run("INSERT INTO tasks(goal_id,title,priority,due) VALUES(?,?,?,?)", (gid, t["title"], t["priority"], due.isoformat()), path)
    return gid
