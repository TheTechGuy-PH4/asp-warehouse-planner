"""Recompute replay evidence, hashes, and a small optimality proof without benchmark search."""

from pathlib import Path
import hashlib
import json
from warehouse_asp.domain import Instance, Action
from warehouse_asp.replay import validate
from warehouse_asp.solver import one_attempt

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
    probe = json.loads((ROOT / "results/five-instance-probe.json").read_text())
    for name, result in probe["instances"].items():
        if result["status"] == "SAT":
            folders.append((f"generated-{Path(name).stem}", name))
        if result["minimum_makespan_proven"]:
            raise ValueError("A fixed-horizon probe cannot prove a minimum.")
    for name, instance_name in folders:
        folder = ROOT / "results" / name
        instance = Instance.load(ROOT / "instances" / instance_name)
        observed = validate(instance, Action.parse((folder / "plan.asp").read_text()))
        saved = json.loads((folder / "trace.json").read_text())
        if observed != saved:
            raise ValueError(f"Replay mismatch: {name}")
    tiny = (ROOT / "instances/tiny-demo.asp").read_text()
    for h in range(3):
        if one_attempt(tiny, h, 10)["status"] != "UNSAT":
            raise ValueError(f"Lower horizon {h} not disproved.")
    print(
        f'Verified {len(index["files"])} frozen files, {len(folders)} independent replay traces, original copies, and the three-step demo minimum.'
    )


if __name__ == "__main__":
    check()
