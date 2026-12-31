"""Command line entry point. Output directories are never overwritten."""

import argparse
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import platform
import subprocess
import sys
import clingo
from .domain import Instance, Action, InputError
from .replay import validate, PlanViolation
from .solver import solve
from .visualize import viewer, snapshot


def provenance():
    source = Path(__file__).parent

    def git(*args):
        try:
            return subprocess.check_output(
                ["git", *args], text=True, stderr=subprocess.DEVNULL
            ).strip()
        except (OSError, subprocess.CalledProcessError):
            return None

    return {
        "python": platform.python_version(),
        "clingo": clingo.__version__,
        "platform": platform.platform(),
        "machine": platform.machine(),
        "recorded_utc": datetime.now(timezone.utc).isoformat(),
        "git_commit": git("rev-parse", "HEAD"),
        "git_status": git("status", "--porcelain"),
        "source_sha256": {
            p.relative_to(source).as_posix(): hashlib.sha256(p.read_bytes()).hexdigest()
            for p in sorted(source.rglob("*"))
            if p.suffix in (".py", ".lp")
        },
    }


def save(out, record, instance, replay=None, actions=()):
    out.mkdir(parents=True, exist_ok=False)
    (out / "run.json").write_text(json.dumps(record, indent=2) + "\n", encoding="utf-8")
    if replay is not None:
        (out / "plan.asp").write_text(
            "\n".join(a.asp() for a in actions) + "\n", encoding="utf-8"
        )
        (out / "trace.json").write_text(
            json.dumps(replay, indent=2) + "\n", encoding="utf-8"
        )
        (out / "replay.html").write_text(viewer(instance, replay), encoding="utf-8")
        (out / "initial.svg").write_text(
            snapshot(instance, replay["frames"][0]), encoding="utf-8"
        )
        (out / "final.svg").write_text(
            snapshot(instance, replay["frames"][-1]), encoding="utf-8"
        )


def main(argv=None):
    parser = argparse.ArgumentParser(
        description="Plan and independently replay discrete warehouse deliveries."
    )
    subs = parser.add_subparsers(dest="command", required=True)
    search = subs.add_parser("solve")
    search.add_argument("instance", type=Path)
    search.add_argument("--max-horizon", type=int, default=20)
    search.add_argument("--fixed-horizon", type=int)
    search.add_argument(
        "--timeout",
        type=float,
        default=15,
        help="Seconds per horizon, including grounding",
    )
    check = subs.add_parser("validate")
    check.add_argument("instance", type=Path)
    check.add_argument("plan", type=Path)
    for sub in (search, check):
        sub.add_argument("--out", type=Path, required=True)
    args = parser.parse_args(argv)
    try:
        if args.out.exists():
            raise InputError(f"Output already exists: {args.out}")
        text = args.instance.read_text(encoding="utf-8-sig")
        instance = Instance.parse(text)
        record = {
            "environment": provenance(),
            "instance": args.instance.name,
            "input_sha256": hashlib.sha256(args.instance.read_bytes()).hexdigest(),
        }
        if args.command == "solve":
            result = solve(text, args.max_horizon, args.timeout, args.fixed_horizon)
            record.update(result)
            record["input_sha256"] = hashlib.sha256(
                args.instance.read_bytes()
            ).hexdigest()
            replay = result.get("replay")
            actions = Action.parse("\n".join(result["actions"]))
        else:
            actions = Action.parse(args.plan.read_text(encoding="utf-8-sig"))
            replay = validate(instance, actions)
            record.update(
                {
                    "status": "VALID",
                    "minimum_makespan_proven": False,
                    "plan_sha256": hashlib.sha256(args.plan.read_bytes()).hexdigest(),
                    "validation": {k: v for k, v in replay.items() if k != "frames"},
                }
            )
        save(args.out, record, instance, replay, actions)
        print(f'Status: {record["status"]}; saved: {args.out}')
        if replay:
            print(
                f'All order units delivered in {replay["makespan_steps"]} time steps, using {replay["individual_actions"]} individual robot actions.'
            )
        print("Minimum makespan proven:", record["minimum_makespan_proven"])
        return 0 if record["status"] in ("VALID", "SAT") else 2
    except (InputError, PlanViolation, OSError, ValueError) as exc:
        parser.exit(1, f"{exc}\n")


if __name__ == "__main__":
    sys.exit(main())
