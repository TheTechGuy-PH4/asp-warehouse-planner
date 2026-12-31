"""Verify the preserved coursework and measure what its saved program actually does."""

from pathlib import Path
import hashlib
import json
import re
import sys
import clingo
import clingo.ast
from warehouse_asp.domain import Action, Instance
from warehouse_asp.replay import validate

ROOT = Path(__file__).resolve().parents[1]


def audit():
    manifest = json.loads((ROOT / "docs/original-artifacts-manifest.json").read_text())
    archive = ROOT / "archive/original-project"
    verified = 0
    if archive.is_dir():
        expected = {row["path"] for row in manifest["files"]}
        actual = {
            p.relative_to(archive).as_posix() for p in archive.rglob("*") if p.is_file()
        }
        if actual != expected:
            raise ValueError("Original archive inventory changed.")
        for row in manifest["files"]:
            data = (archive / row["path"]).read_bytes()
            if (
                len(data) != row["bytes"]
                or hashlib.sha256(data).hexdigest() != row["sha256"]
            ):
                raise ValueError(f'Original changed: {row["path"]}')
            verified += 1
    original = ROOT / "artifacts/original/Final_Project_ASP_Code.asp"
    expected = next(
        row["sha256"]
        for row in manifest["files"]
        if row["path"] == "Final_Project_ASP_Code.asp"
    )
    if hashlib.sha256(original.read_bytes()).hexdigest() != expected:
        raise ValueError("Historical encoding changed.")
    text = original.read_text(encoding="utf-8-sig")
    initfacts = re.findall(r"^init\(.*?\)\.", text, re.M)
    actionfacts = re.findall(r"^occurs\(.*?\)\.", text, re.M)
    embedded = Instance.parse("\n".join(initfacts))
    plan = Action.parse("\n".join(actionfacts))
    exported = Action.parse(
        (ROOT / "artifacts/original/fixed-example-plan.asp").read_text()
    )
    if plan != exported:
        raise ValueError("Derived plan differs from original action facts.")
    supplied = Instance.load(ROOT / "instances/inst1.asp")
    kd = []

    def collect(node):
        if node.ast_type == clingo.ast.ASTType.Rule and str(node.head) == "kd":
            kd.append(str(node))

    clingo.ast.parse_string(text, collect)
    ctl = clingo.Control(["--models=1"], logger=lambda *_: None)
    ctl.add("base", [], text)
    ctl.ground([("base", [])])
    models = []
    result = ctl.solve(on_model=lambda m: models.append(tuple(m.symbols(atoms=True))))
    atoms = models[0] if models else ()
    position_times = []
    carry_count = 0
    for atom in atoms:
        if atom.match("holds", 3):
            fluent = atom.arguments[1]
            if fluent.type == clingo.SymbolType.Function and fluent.name == "at":
                position_times.append(atom.arguments[2].number)
            if fluent.type == clingo.SymbolType.Function and fluent.name == "carries":
                carry_count += 1
    replay = validate(supplied, plan)
    embedded_replay = validate(embedded, plan)
    return {
        "schema_version": 1,
        "clingo": clingo.__version__,
        "original_archive_files_verified": verified,
        "archive_available": archive.is_dir(),
        "original_source_sha256": expected,
        "original_program_status": str(result),
        "original_embedded_init_facts": len(initfacts),
        "provided_inst1_init_facts": len(supplied.canonical.splitlines()),
        "inst1_facts_missing_from_original": sorted(
            set(supplied.canonical.splitlines()) - set(embedded.canonical.splitlines())
        ),
        "original_extra_init_facts": sorted(
            set(embedded.canonical.splitlines()) - set(supplied.canonical.splitlines())
        ),
        "kd_parsed_rule": kd,
        "original_position_time_values": sorted(set(position_times)),
        "original_carried_shelf_atoms": carry_count,
        "fixed_plan": {k: v for k, v in replay.items() if k != "frames"},
        "embedded_instance_fixed_plan_valid": embedded_replay["valid"],
        "minimum_makespan_proven_by_this_audit": False,
        "attribution": "The action sequence matches the supplied challenge description Figure 2; independent encoding authorship is credited separately.",
    }


if __name__ == "__main__":
    result = audit()
    destination = Path(sys.argv[1]) if len(sys.argv) > 1 else None
    if destination:
        if destination.exists():
            raise SystemExit(f"Output exists: {destination}")
        destination.write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(result, indent=2))
