"""Repeat every shorter-horizon solve and check each saved winning plan in ASP."""

import argparse
import hashlib
import json
from pathlib import Path
from warehouse_asp.cli import provenance
from warehouse_asp.solver import one_attempt
from summarize_minimum_study import summarize

ROOT = Path(__file__).resolve().parents[1]


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--timeout",
        type=float,
        default=60,
        help="Per-attempt process time limit in seconds.",
    )
    parser.add_argument(
        "--out",
        type=Path,
        required=True,
        help="New output file; existing evidence is never overwritten.",
    )
    args = parser.parse_args()
    study = summarize()
    result = {
        "purpose": "Fresh solves for every recorded shorter horizon, plus fixed-plan ASP checks of all five saved minimum schedules.",
        "environment": provenance(),
        "recheck_script_sha256": hashlib.sha256(
            Path(__file__).read_bytes()
        ).hexdigest(),
        "timeout_per_attempt_seconds": args.timeout,
        "status": "RUNNING",
        "instances": [],
        "standalone_unsat_certificates": False,
    }
    args.out.parent.mkdir(parents=True, exist_ok=True)
    with args.out.open("x", encoding="utf-8") as stream:
        stream.write(json.dumps(result, indent=2) + "\n")

    def save():
        args.out.write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")

    try:
        for row in study["instances"]:
            text = (ROOT / "instances" / row["instance"]).read_text(
                encoding="utf-8-sig"
            )
            plan = (ROOT / row["run_directory"] / "plan.asp").read_text(
                encoding="utf-8"
            )
            record = {"instance": row["instance"], "attempts": [], "complete": False}
            result["instances"].append(record)
            for horizon in row["lower_horizons_recorded_unsat"]:
                attempt = one_attempt(text, horizon, args.timeout)
                record["attempts"].append(attempt)
                save()
                print(row["instance"], horizon, attempt["status"], flush=True)
                if attempt["status"] != "UNSAT":
                    break
            else:
                attempt = one_attempt(
                    text, row["minimum_makespan_steps"], args.timeout, forced=plan
                )
                attempt["fixed_saved_plan"] = True
                record["attempts"].append(attempt)
                record["complete"] = attempt["status"] == "SAT"
                save()
                print(
                    row["instance"],
                    row["minimum_makespan_steps"],
                    "fixed plan",
                    attempt["status"],
                    flush=True,
                )
        result["status"] = (
            "COMPLETED"
            if all(r["complete"] for r in result["instances"])
            else "INCOMPLETE"
        )
    except BaseException as exc:
        result["status"] = "FAILED"
        result["error"] = type(exc).__name__ + ": " + str(exc)
        raise
    finally:
        save()
    print("Recheck status:", result["status"], flush=True)
