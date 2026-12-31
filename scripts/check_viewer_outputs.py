"""Verify presentation-only regeneration without changing scientific run records."""

import hashlib
import json
from pathlib import Path
from warehouse_asp.domain import Instance
from warehouse_asp.visualize import viewer

ROOT = Path(__file__).resolve().parents[1]


def check(root=ROOT):
    root = Path(root)
    manifest = json.loads(
        (root / "results/viewer-regeneration.json").read_text(encoding="utf-8")
    )
    digest = lambda path: hashlib.sha256(path.read_bytes()).hexdigest()
    if digest(root / manifest["generator"]) != manifest["generator_sha256"]:
        raise ValueError(
            "Viewer generator changed without updating regeneration provenance."
        )
    if (
        manifest["scientific_runs_recomputed"]
        or manifest["historical_run_metadata_rewritten"]
    ):
        raise ValueError("This manifest must describe a presentation-only revision.")
    for row in manifest["views"]:
        path = root / row["viewer"]
        folder = path.parent
        for filename, key in [
            ("trace.json", "trace_sha256"),
            ("plan.asp", "plan_sha256"),
            ("run.json", "run_metadata_sha256"),
        ]:
            if digest(folder / filename) != row[key]:
                raise ValueError(
                    f"Historical experiment record changed: {folder/filename}"
                )
        if digest(path) != row["corrected_viewer_sha256"]:
            raise ValueError(f"Corrected viewer changed: {path}")
        expected = viewer(
            Instance.load(root / row["instance"]),
            json.loads((folder / "trace.json").read_text(encoding="utf-8")),
        )
        if path.read_text(encoding="utf-8") != expected:
            raise ValueError(f"Saved viewer differs from current generator: {path}")
    return len(manifest["views"])


if __name__ == "__main__":
    print(
        f"Verified {check()} corrected viewers and unchanged scientific record hashes."
    )
