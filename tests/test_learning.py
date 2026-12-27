from datetime import date

from core import learning_engine as le
from database import db


def test_review_schedule_and_streak(tmp_path):
    p = tmp_path / "t.db"
    db.init(p)
    cid = db.run("INSERT INTO flashcards(topic,front,back) VALUES('a','q','r')", path=p)
    le.record("a", True, cid, p)
    assert db.run("SELECT box FROM flashcards", path=p)[0]["box"] == 1
    le.record("a", False, cid, p)
    assert db.run("SELECT box FROM flashcards", path=p)[0]["box"] == 0
    assert le.streak({"2026-12-27", "2026-12-26"}, date(2026, 12, 28)) == 2
