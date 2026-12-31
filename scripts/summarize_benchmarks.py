"""Validate and consolidate the five fixed-horizon feasibility runs."""

import argparse
import hashlib
import json
from pathlib import Path
from warehouse_asp.domain import Instance, Action
from warehouse_asp.replay import validate

ROOT = Path(__file__).resolve().parents[1]
RUNS = (
    (1, "desktop-inst1-h13"),
    (2, "desktop-inst2-h13"),
    (3, "generated-inst3"),
    (4, "generated-inst4"),
    (5, "generated-inst5"),
)


def summarize(root=ROOT):
    root = Path(root)
    rows = []
    shared_sources = None
    example = Action.parse(
        (root / "artifacts/original/fixed-example-plan.asp").read_text(encoding="utf-8")
    )
    for number, directory in RUNS:
        instance_path = root / "instances" / f"inst{number}.asp"
        folder = root / "results" / directory
        run = json.loads((folder / "run.json").read_text(encoding="utf-8"))
        if (
            run["status"] != "SAT"
            or run["fixed_horizon"] != 13
            or run["minimum_makespan_proven"] is not False
        ):
            raise ValueError(f"Unexpected fixed-horizon result: {directory}")
        if (
            hashlib.sha256(instance_path.read_bytes()).hexdigest()
            != run["input_sha256"]
        ):
            raise ValueError(f"Instance hash mismatch: {directory}")
        instance = Instance.load(instance_path)
        if (
            hashlib.sha256(instance.canonical.encode()).hexdigest()
            != run["canonical_input_sha256"]
        ):
            raise ValueError(f"Canonical instance hash mismatch: {directory}")
        plan = Action.parse((folder / "plan.asp").read_text(encoding="utf-8"))
        attempt = run["attempts"]
        if (
            len(attempt) != 1
            or attempt[0]["status"] != "SAT"
            or attempt[0]["horizon"] != 13
        ):
            raise ValueError(f"Unexpected attempt record: {directory}")
        if plan != Action.parse("\n".join(run["actions"])) or plan != Action.parse(
            "\n".join(attempt[0]["actions"])
        ):
            raise ValueError(f"Plan/run action mismatch: {directory}")
        observed = validate(instance, plan)
        if observed != run["replay"] or observed != json.loads(
            (folder / "trace.json").read_text(encoding="utf-8")
        ):
            raise ValueError(f"Trace mismatch: {directory}")
        metrics = {key: value for key, value in observed.items() if key != "frames"}
        if metrics != attempt[0]["validation"]:
            raise ValueError(f"Saved metric mismatch: {directory}")
        sources = run["environment"]["source_sha256"]
        if shared_sources is None:
            shared_sources = sources
        elif sources != shared_sources:
            raise ValueError("Feasibility runs used different package source hashes.")
        rows.append(
            {
                "instance": instance_path.name,
                "instance_sha256": run["input_sha256"],
                "run_directory": f"results/{directory}",
                "plan_sha256": hashlib.sha256(
                    (folder / "plan.asp").read_bytes()
                ).hexdigest(),
                "status": "SAT",
                "independent_replay_verified": True,
                **metrics,
                "minimum_makespan_proven": False,
                "same_action_sequence_as_supplied_example": plan == example,
                "timeout_per_attempt_seconds": run["timeout_per_attempt_seconds"],
                "wall_seconds": attempt[0]["wall_seconds"],
                "python": run["environment"]["python"],
                "platform": run["environment"]["platform"],
                "git_commit_at_execution": run["environment"]["git_commit"],
                "git_status_at_execution": run["environment"]["git_status"],
            }
        )
    return {
        "schema_version": 1,
        "study": "Five supplied course instances: fixed-horizon feasibility",
        "all_five_instances_have_checked_plans": True,
        "shortest_course_plans_proven": False,
        "timing_comparison_valid": False,
        "timing_note": "Instances 1–2 ran in The MadLab WSL; instances 3–5 ran in the cloud. Budgets and platforms differ.",
        "shared_package_source_sha256": shared_sources,
        "instances": rows,
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--write",
        action="store_true",
        help="Create a new consolidated index; never overwrite it.",
    )
    args = parser.parse_args()
    result = summarize()
    target = ROOT / "results/benchmark-index.json"
    if args.write:
        with target.open("x", encoding="utf-8") as output:
            output.write(json.dumps(result, indent=2) + "\n")
    elif result != json.loads(target.read_text(encoding="utf-8")):
        raise SystemExit("Consolidated benchmark index differs from the checked runs.")
    for row in result["instances"]:
        print(
            f'{row["instance"]}: all orders fulfilled, {row["makespan_steps"]} steps, {row["individual_actions"]} actions; minimum unproven.'
        )
    print(
        "Verified five runs, matching input/source hashes, action records, metrics and complete replay traces."
    )
