"""Audit the five recorded ascending-horizon warehouse studies without repeating search."""

import argparse
import hashlib
import json
import math
from pathlib import Path
from warehouse_asp.domain import Instance, Action
from warehouse_asp.replay import validate

ROOT = Path(__file__).resolve().parents[1]


def summarize(root=ROOT):
    root = Path(root)
    feasible = json.loads(
        (root / "results/benchmark-index.json").read_text(encoding="utf-8")
    )
    baseline = {row["instance"]: row for row in feasible["instances"]}
    rows = []
    for number in range(1, 6):
        name = f"inst{number}.asp"
        directory = f"results/minimum-study-inst{number}-60s"
        folder = root / directory
        run = json.loads((folder / "run.json").read_text(encoding="utf-8"))
        if (
            run["status"] != "SAT"
            or run["minimum_makespan_proven"] is not True
            or run["fixed_horizon"] is not None
        ):
            raise ValueError(
                f"Expected a completed ascending-horizon minimum study: {name}"
            )
        instance_path = root / "instances" / name
        if (
            run.get("instance") != name
            or hashlib.sha256(instance_path.read_bytes()).hexdigest()
            != run["input_sha256"]
        ):
            raise ValueError(f"Instance identity/hash mismatch: {name}")
        instance = Instance.load(instance_path)
        if (
            hashlib.sha256(instance.canonical.encode()).hexdigest()
            != run["canonical_input_sha256"]
        ):
            raise ValueError(f"Canonical instance hash mismatch: {name}")
        sources = run["environment"]["source_sha256"]
        if sources != feasible["shared_package_source_sha256"]:
            raise ValueError(
                f"Package source version differs from the feasibility study: {name}"
            )
        plan = Action.parse((folder / "plan.asp").read_text(encoding="utf-8"))
        observed = validate(instance, plan)
        if observed != run["replay"] or observed != json.loads(
            (folder / "trace.json").read_text(encoding="utf-8")
        ):
            raise ValueError(f"Independent replay mismatch: {name}")
        horizon = observed["makespan_steps"]
        attempts = run["attempts"]
        expected = [(h, "UNSAT") for h in range(horizon)] + [(horizon, "SAT")]
        if [(a["horizon"], a["status"]) for a in attempts] != expected:
            raise ValueError(
                f"Missing, unordered or unresolved shorter horizons: {name}"
            )
        if (
            type(run["max_horizon"]) is not int
            or not horizon <= run["max_horizon"] <= 100
        ):
            raise ValueError(f"Invalid search ceiling: {name}")
        if any(a.get("actions") for a in attempts[:-1]):
            raise ValueError(f"An UNSAT attempt contains model actions: {name}")
        if plan != Action.parse("\n".join(run["actions"])) or plan != Action.parse(
            "\n".join(attempts[-1]["actions"])
        ):
            raise ValueError(f"Action records disagree: {name}")
        metrics = {key: value for key, value in observed.items() if key != "frames"}
        if metrics != attempts[-1]["validation"]:
            raise ValueError(f"Saved metric mismatch: {name}")
        budget = run["timeout_per_attempt_seconds"]
        if (
            isinstance(budget, bool)
            or not isinstance(budget, (int, float))
            or not math.isfinite(budget)
            or budget <= 0
        ):
            raise ValueError(f"Invalid attempt budget: {name}")
        for attempt in attempts:
            for key in ("wall_seconds", "ground_seconds", "solve_seconds"):
                value = attempt[key]
                if (
                    isinstance(value, bool)
                    or not isinstance(value, (int, float))
                    or not math.isfinite(value)
                    or value < 0
                ):
                    raise ValueError(f"Invalid recorded timing: {name}/{key}")
            if attempt["clingo"] != run["environment"]["clingo"]:
                raise ValueError(f"Inconsistent solver version: {name}")
        rows.append(
            {
                "instance": name,
                "instance_sha256": run["input_sha256"],
                "run_directory": directory,
                "plan_sha256": hashlib.sha256(
                    (folder / "plan.asp").read_bytes()
                ).hexdigest(),
                "minimum_makespan_steps": horizon,
                "selected_plan_individual_actions": observed["individual_actions"],
                "all_orders_fulfilled": observed["orders_fulfilled"],
                "independent_replay_verified": True,
                "lower_horizons_recorded_unsat": list(range(horizon)),
                "minimum_supported_by_recorded_search": True,
                "baseline_feasible_steps": baseline[name]["makespan_steps"],
                "fewer_time_steps_than_fixed_horizon_plan": baseline[name][
                    "makespan_steps"
                ]
                - horizon,
                "sum_attempt_wall_seconds": sum(a["wall_seconds"] for a in attempts),
                "timeout_per_attempt_seconds": budget,
                "python": run["environment"]["python"],
                "clingo": run["environment"]["clingo"],
                "platform": run["environment"]["platform"],
                "git_commit_at_execution": run["environment"]["git_commit"],
                "git_status_at_execution": run["environment"]["git_status"],
            }
        )
    return {
        "schema_version": 1,
        "study": "Ascending-horizon minimum makespan for the five supplied warehouse instances",
        "all_five_minima_supported_by_recorded_search": True,
        "independently_verified_unsat_certificates": False,
        "evidence_scope": "Recorded clingo UNSAT results for every shorter horizon, a final SAT result, matching input/source hashes, and independently replayed winning plans. No standalone UNSAT certificates are included.",
        "individual_action_counts_minimized": False,
        "shared_package_source_sha256": feasible["shared_package_source_sha256"],
        "total_recorded_attempts": sum(
            len(r["lower_horizons_recorded_unsat"]) + 1 for r in rows
        ),
        "total_recorded_unsat_attempts": sum(
            len(r["lower_horizons_recorded_unsat"]) for r in rows
        ),
        "instances": rows,
    }


def audit_recheck(record, study, root=ROOT):
    """Check the separate rerun log without treating it as an UNSAT certificate."""
    if record["status"] != "COMPLETED":
        raise ValueError("Independent rerun did not complete.")
    if record["environment"]["source_sha256"] != study["shared_package_source_sha256"]:
        raise ValueError("Independent rerun used different package sources.")
    if len(record["instances"]) != len(study["instances"]):
        raise ValueError("Independent rerun has a missing or extra instance.")
    for repeated, selected in zip(record["instances"], study["instances"]):
        if (
            repeated["instance"] != selected["instance"]
            or repeated["complete"] is not True
        ):
            raise ValueError("Independent rerun instance identity/completion mismatch.")
        horizon = selected["minimum_makespan_steps"]
        attempts = repeated["attempts"]
        if [(a["horizon"], a["status"]) for a in attempts] != [
            (h, "UNSAT") for h in range(horizon)
        ] + [(horizon, "SAT")]:
            raise ValueError("Independent rerun has an unresolved or missing horizon.")
        if attempts[-1].get("fixed_saved_plan") is not True:
            raise ValueError("Independent rerun did not identify its fixed-plan check.")
        if any(a.get("fixed_saved_plan") or a.get("actions") for a in attempts[:-1]):
            raise ValueError(
                "A shorter-horizon check was forced or contains model actions."
            )
        folder = Path(root) / selected["run_directory"]
        plan = Action.parse((folder / "plan.asp").read_text(encoding="utf-8"))
        if plan != Action.parse("\n".join(attempts[-1]["actions"])):
            raise ValueError("Independent ASP check used a different winning plan.")
        replay = validate(
            Instance.load(Path(root) / "instances" / selected["instance"]), plan
        )
        if attempts[-1]["validation"] != {
            key: value for key, value in replay.items() if key != "frames"
        }:
            raise ValueError("Independent ASP check metrics do not match replay.")
    return {
        "unsat_reruns": study["total_recorded_unsat_attempts"],
        "fixed_plan_sat_checks": len(study["instances"]),
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--write",
        action="store_true",
        help="Create the minimum-study index; refuse to overwrite it.",
    )
    args = parser.parse_args()
    result = summarize()
    target = ROOT / "results/minimum-index.json"
    if args.write:
        with target.open("x", encoding="utf-8") as output:
            output.write(json.dumps(result, indent=2) + "\n")
    elif result != json.loads(target.read_text(encoding="utf-8")):
        raise SystemExit("Saved minimum-study index differs from the audited records.")
    for row in result["instances"]:
        print(
            f'{row["instance"]}: minimum {row["minimum_makespan_steps"]} time steps, {row["selected_plan_individual_actions"]} selected actions; all shorter recorded horizons UNSAT.'
        )
    print(
        f'Checked {result["total_recorded_attempts"]} attempt records and five independent plan replays; UNSAT logs are not standalone proof certificates.'
    )
