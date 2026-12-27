import pytest

from core import backup
from database import db


def test_backup_roundtrip(tmp_path):
    a, b = tmp_path / "a.db", tmp_path / "b.db"
    db.init(a)
    db.run("INSERT INTO conversations(title) VALUES('x')", path=a)
    db.init(b)
    backup.restore(backup.dump(a), b)
    assert db.run("SELECT title FROM conversations", path=b) == [{"title": "x"}]
    with pytest.raises(ValueError):
        backup.restore(b"junk", b)
