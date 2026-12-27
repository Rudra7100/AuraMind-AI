from core import planner
from database import db


def test_parse_and_save(tmp_path):
    p = tmp_path / "t.db"
    db.init(p)
    plan = planner.parse('x {"overview":"o","tasks":[{"title":"Learn","day":2,"priority":"?"},{"day":1}]} y')
    planner.save("Goal", plan, p)
    assert db.run("SELECT title,priority FROM tasks", path=p) == [{"title": "Learn", "priority": "Medium"}]
