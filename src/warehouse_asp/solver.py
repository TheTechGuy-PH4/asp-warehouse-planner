"""Bounded horizon search with a process timeout covering grounding and solving."""

from pathlib import Path
import hashlib, json, math, os, platform, subprocess, sys, tempfile, time
from .domain import Instance, Action, InputError
from .replay import validate


def one_attempt(text, horizon, timeout=15, forced=None):
    if type(horizon) is not int or not 0 <= horizon <= 100:
        raise InputError("Horizon must be an integer from 0 to 100.")
    if (
        isinstance(timeout, bool)
        or not isinstance(timeout, (float, int))
        or not math.isfinite(timeout)
        or timeout <= 0
    ):
        raise InputError("Timeout must be positive and finite.")
    Instance.parse(text)
    started = time.perf_counter()
    with tempfile.TemporaryDirectory(prefix="warehouse-asp-") as folder:
        request = Path(folder) / "request.json"
        response = Path(folder) / "response.json"
        request.write_text(
            json.dumps({"instance": text, "horizon": horizon, "forced": forced})
        )
        try:
            completed = subprocess.run(
                [
                    sys.executable,
                    "-m",
                    "warehouse_asp.worker",
                    str(request),
                    str(response),
                ],
                capture_output=True,
                text=True,
                timeout=timeout,
                check=False,
            )
        except subprocess.TimeoutExpired:
            return {
                "status": "TIMEOUT",
                "horizon": horizon,
                "wall_seconds": time.perf_counter() - started,
                "timeout_seconds": timeout,
            }
        if completed.returncode or not response.is_file():
            return {
                "status": "ERROR",
                "horizon": horizon,
                "error": completed.stderr[-3000:],
                "returncode": completed.returncode,
            }
        result = json.loads(response.read_text())
    result["wall_seconds"] = time.perf_counter() - started
    if result["status"] == "SAT":
        plan = Action.parse("\n".join(result["actions"]))
        replay = validate(Instance.parse(text), plan)
        result["validation"] = {k: v for k, v in replay.items() if k != "frames"}
    return result


def solve(text, max_horizon=20, timeout=15, fixed_horizon=None):
    instance = Instance.parse(text)
    if type(max_horizon) is not int or not 0 <= max_horizon <= 100:
        raise InputError("Maximum horizon must be 0..100.")
    horizons = [fixed_horizon] if fixed_horizon is not None else range(max_horizon + 1)
    attempts = []
    for h in horizons:
        result = one_attempt(instance.canonical, h, timeout)
        attempts.append(result)
        if result["status"] != "UNSAT":
            break
    last = attempts[-1]
    proved = (
        last["status"] == "SAT"
        and fixed_horizon is None
        and all(a["status"] == "UNSAT" for a in attempts[:-1])
        and [a["horizon"] for a in attempts] == list(range(last["horizon"] + 1))
    )
    output = {
        "status": last["status"],
        "minimum_makespan_proven": proved,
        "claim_scope": "This exact finite, fully observed warehouse model and supplied instance only.",
        "input_sha256": hashlib.sha256(text.encode()).hexdigest(),
        "canonical_input_sha256": hashlib.sha256(
            instance.canonical.encode()
        ).hexdigest(),
        "max_horizon": max_horizon,
        "fixed_horizon": fixed_horizon,
        "timeout_per_attempt_seconds": timeout,
        "python": platform.python_version(),
        "attempts": attempts,
        "actions": last.get("actions", []),
    }
    if last["status"] == "UNSAT":
        output["status"] = "NO_PLAN_WITHIN_BOUND"
    if last["status"] == "SAT":
        output["replay"] = validate(instance, Action.parse("\n".join(last["actions"])))
    return output
