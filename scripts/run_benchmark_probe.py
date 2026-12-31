"""Record fixed-horizon feasibility attempts, including unresolved time limits."""

import argparse
import json
from pathlib import Path
from warehouse_asp.solver import solve
from warehouse_asp.cli import provenance

ROOT = Path(__file__).resolve().parents[1]
if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("--horizon", type=int, default=13)
    p.add_argument("--timeout", type=float, default=10)
    p.add_argument("--out", type=Path, required=True)
    a = p.parse_args()
    if a.out.exists():
        p.error("Output exists; choose a new path.")
    result = {
        "purpose": "Bounded feasibility probe; fixed horizons do not prove minima. Time limits do not establish infeasibility.",
        "environment": provenance(),
        "instances": {},
    }
    for i in range(1, 6):
        name = f"inst{i}.asp"
        r = solve(
            (ROOT / "instances" / name).read_text(),
            fixed_horizon=a.horizon,
            timeout=a.timeout,
        )
        result["instances"][name] = r
        print(name, r["status"], flush=True)
    a.out.parent.mkdir(parents=True, exist_ok=True)
    a.out.write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
