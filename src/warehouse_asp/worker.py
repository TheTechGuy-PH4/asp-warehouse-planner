"""One isolated, parent-time-limited grounding/solving attempt."""

import json, sys, time
from pathlib import Path
from importlib.resources import files
import clingo
from .domain import Instance, Action


def attempt(text, horizon, forced=None):
    instance = Instance.parse(text)
    messages = []
    ctl = clingo.Control(
        ["--models=1", "--seed=0", f"--const=horizon={horizon}"],
        logger=lambda c, m: messages.append(m),
    )
    ctl.add("base", [], instance.canonical)
    ctl.add(
        "base",
        [],
        files("warehouse_asp").joinpath("encodings/warehouse.lp").read_text(),
    )
    if forced is not None:
        actions = Action.parse(forced)
        # Force precisely this plan; forbid any unlisted actions in the given horizon.
        for a in actions:
            atom = a.asp()[:-1]
            ctl.add("base", [], atom + ".\nlisted" + atom[len("occurs") :] + ".")
        ctl.add("base", [], ":- occurs(R,A,T), not listed(R,A,T).")
    started = time.perf_counter()
    ctl.ground([("base", [])])
    grounded = time.perf_counter()
    saved = []
    result = ctl.solve(
        on_model=lambda m: saved.extend(str(s) + "." for s in m.symbols(shown=True))
    )
    return {
        "status": (
            "SAT"
            if result.satisfiable
            else "UNSAT" if result.unsatisfiable else "UNKNOWN"
        ),
        "horizon": horizon,
        "ground_seconds": grounded - started,
        "solve_seconds": time.perf_counter() - grounded,
        "actions": sorted(saved),
        "clingo": clingo.__version__,
        "messages": messages,
    }


if __name__ == "__main__":
    data = json.loads(Path(sys.argv[1]).read_text())
    try:
        result = attempt(data["instance"], data["horizon"], data.get("forced"))
    except Exception as exc:
        result = {
            "status": "ERROR",
            "error": type(exc).__name__ + ": " + str(exc),
            "horizon": data.get("horizon"),
        }
    Path(sys.argv[2]).write_text(json.dumps(result, indent=2) + "\n")
