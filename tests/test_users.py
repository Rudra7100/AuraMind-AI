import pytest

from database import db


def test_users_are_separate_and_limited(tmp_path, monkeypatch):
    monkeypatch.setattr(db, "PATH", tmp_path / "a.db")
    assert db.user_path("A@x.com") == db.user_path("a@x.com ") != db.user_path("b@x.com")
    p = tmp_path / "q.db"
    db.use_quota(1, p)
    with pytest.raises(db.DailyLimitReached):
        db.use_quota(1, p)
