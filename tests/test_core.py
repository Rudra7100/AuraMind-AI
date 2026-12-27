from core import ai_engine, memory_engine
from database import db


def test_memory_filters_and_retrieval(tmp_path):
    p = tmp_path / "t.db"
    db.init(p)
    good = {"content": "User is learning Python", "confidence": 0.9}
    bad = {"content": "My password is hunter2", "confidence": 1}
    assert memory_engine.save([good, good, bad], path=p) == 1
    assert memory_engine.relevant("python tips", path=p) == ["User is learning Python"]


def test_bad_json_and_router():
    assert memory_engine.parse("nonsense [oops") == []
    assert ai_engine.route("hi") == ai_engine.FAST
    assert ai_engine.route("plan my week") == ai_engine.SMART
