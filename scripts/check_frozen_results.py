"""Recompute replay evidence, hashes, and a small optimality proof without benchmark search."""

from pathlib import Path
import hashlib
import json
from warehouse_asp.domain import Instance, Action
from warehouse_asp.replay import validate
from warehouse_asp.solver import one_attempt
from summarize_benchmarks import summarize
from check_viewer_outputs import check as check_viewers
from summarize_minimum_study import summarize as summarize_minimum, audit_recheck

ROOT = Path(__file__).resolve().parents[1]


def check():
    index = json.loads((ROOT / "results/evidence-index.json").read_text())
    for row in index["files"]:
        path = ROOT / row["path"]
        if hashlib.sha256(path.read_bytes()).hexdigest() != row["sha256"]:
            raise ValueError(f'Evidence changed: {row["path"]}')
    organized = json.loads(
        (ROOT / "docs/organized-artifacts-manifest.json").read_text()
    )
    for row in organized["tracked_original_copies"]:
        if (
            hashlib.sha256((ROOT / row["destination"]).read_bytes()).hexdigest()
            != row["sha256"]
        ):
            raise ValueError(f'Historical copy changed: {row["destination"]}')
    folders = [("reference-replay", "inst1.asp"), ("tiny-demo", "tiny-demo.asp")]
    benchmark = summarize(ROOT)
    saved_index = json.loads(
        (ROOT / "results/benchmark-index.json").read_text(encoding="utf-8")
    )
    if benchmark != saved_index:
        raise ValueError(
            "Consolidated benchmark index differs from its validated runs."
        )
    folders.extend(
        (Path(row["run_directory"]).name, row["instance"])
        for row in benchmark["instances"]
    )
    minimum = summarize_minimum(ROOT)
    saved_minimum = json.loads(
        (ROOT / "results/minimum-index.json").read_text(encoding="utf-8")
    )
    if minimum != saved_minimum:
        raise ValueError("Minimum-study index differs from the checked records.")
    repeated = json.loads(
        (ROOT / "results/minimum-cloud-recheck.json").read_text(encoding="utf-8")
    )
    checked = audit_recheck(repeated, minimum, ROOT)
    folders.extend(
        (Path(row["run_directory"]).name, row["instance"])
        for row in minimum["instances"]
    )
    for name, instance_name in folders:
        folder = ROOT / "results" / name
        instance = Instance.load(ROOT / "instances" / instance_name)
        observed = validate(instance, Action.parse((folder / "plan.asp").read_text()))
        saved = json.loads((folder / "trace.json").read_text())
        if observed != saved:
            raise ValueError(f"Replay mismatch: {name}")
    if check_viewers(ROOT) != len(folders):
        raise ValueError(
            "Viewer regeneration manifest does not cover all frozen traces."
        )
    tiny = (ROOT / "instances/tiny-demo.asp").read_text()
    for h in range(3):
        if one_attempt(tiny, h, 10)["status"] != "UNSAT":
            raise ValueError(f"Lower horizon {h} not disproved.")
    print(
        f'Verified {len(index["files"])} frozen files, {len(folders)} independent replay traces, original copies, {minimum["total_recorded_attempts"]} minimum-study records, {checked["unsat_reruns"]} fresh UNSAT reruns, and the three-step demo minimum.'
    )


if __name__ == "__main__":
    check()
