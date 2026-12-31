"""Compile JavaScript from every saved viewer and a fresh generated page using Node."""

from pathlib import Path
import json
import re
import shutil
import subprocess
import tempfile
from warehouse_asp.domain import Instance
from warehouse_asp.visualize import viewer

ROOT = Path(__file__).resolve().parents[1]


def check():
    node = shutil.which("node")
    if not node:
        raise SystemExit(
            "Node.js is required for this optional developer syntax check."
        )
    pages = {
        p.relative_to(ROOT).as_posix(): p.read_text(encoding="utf-8")
        for p in sorted((ROOT / "results").glob("*/replay.html"))
    }
    trace = json.loads(
        (ROOT / "results/minimum-study-inst5-60s/trace.json").read_text(
            encoding="utf-8"
        )
    )
    pages["fresh generated viewer"] = viewer(
        Instance.load(ROOT / "instances/inst5.asp"), trace
    )
    count = 0
    with tempfile.TemporaryDirectory() as folder:
        for name, page in pages.items():
            scripts = re.findall(r"<script([^>]*)>(.*?)</script>", page, re.S)
            executable = [
                source
                for attrs, source in scripts
                if not re.search(r"type\s*=\s*[\"\']application/json", attrs)
            ]
            if not executable:
                raise ValueError(f"No executable script found: {name}")
            for script in executable:
                path = Path(folder) / "viewer.js"
                path.write_text(script, encoding="utf-8")
                result = subprocess.run(
                    [node, "--check", str(path)], capture_output=True, text=True
                )
                if result.returncode:
                    raise ValueError(
                        f"Invalid generated JavaScript in {name}:\n{result.stderr}"
                    )
                count += 1
    print(
        f"JavaScript syntax passed for {count} scripts in 12 saved replays and one fresh viewer."
    )


if __name__ == "__main__":
    check()
