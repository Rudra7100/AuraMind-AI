import json
import re

MAX_STEPS = 8
PLAN = f'Break the goal into at most {MAX_STEPS} steps that can be done by writing text. Reply ONLY with a JSON list of strings.'
EXECUTE = ('Do the current step. You can only write text: you cannot browse, send, buy, install or run anything, '
           'and must never claim you did.')
REVIEW = 'Review the draft for errors and gaps, then reply with the corrected, complete final result only.'


def parse_plan(raw):
    match = re.search(r"\[.*\]", raw, re.S)
    steps = [s.strip() for s in (json.loads(match.group()) if match else []) if isinstance(s, str) and s.strip()]
    if not steps:
        raise ValueError("No usable plan")
    return steps[:MAX_STEPS]


def advance(state, goal, ask):
    """Run one unit of work: the next step, or the final review."""
    try:
        i = len(state["results"])
        done = "\n\n".join(f"{s}\n{r}" for s, r in zip(state["steps"], state["results"]))
        if i < len(state["steps"]):
            state["results"].append(ask(EXECUTE, f"Goal: {goal}\nWork so far:\n{done}\nCurrent step: {state['steps'][i]}"))
        else:
            state["final"] = ask(REVIEW, f"Goal: {goal}\nDraft:\n{done}")
            state["status"] = "done"
    except Exception as e:
        state["status"], state["error"] = "failed", type(e).__name__
    return state
