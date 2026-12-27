from core import rag_engine
from database import db


def fake(texts):
    return [[t.lower().count("python"), t.lower().count("cooking")] for t in texts]


def test_add_search_duplicate(tmp_path):
    p = tmp_path / "t.db"
    db.init(p)
    assert rag_engine.add("a.txt", b"Python is a language", fake, p) == 1
    assert rag_engine.add("b.txt", b"Cooking rice", fake, p) == 1
    assert rag_engine.add("a.txt", b"Python is a language", fake, p) == 0
    assert rag_engine.search("python", [1, 2], 1, fake, p)[0]["name"] == "a.txt"
