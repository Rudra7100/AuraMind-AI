from core import agent_engine as ag


def test_steps_review_and_failure():
    state = {"steps": ag.parse_plan('["a"]'), "results": [], "status": "running"}
    ag.advance(state, "g", lambda s, t: "ok")
    ag.advance(state, "g", lambda s, t: "final")
    assert state["status"] == "done" and state["final"] == "final"

    def boom(s, t):
        raise TimeoutError

    assert ag.advance({"steps": ["a"], "results": []}, "g", boom)["status"] == "failed"
