"""Regression checks for integrating desktop results into frozen evidence."""

import importlib.util
import json
from pathlib import Path
import shutil
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
SPEC = importlib.util.spec_from_file_location(
    "summarize_benchmarks", ROOT / "scripts/summarize_benchmarks.py"
)
MODULE = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(MODULE)


class BenchmarkEvidenceTests(unittest.TestCase):
    def setUp(self):
        self.temporary = tempfile.TemporaryDirectory()
        self.addCleanup(self.temporary.cleanup)
        self.root = Path(self.temporary.name)
        for name in ["instances", "results", "artifacts"]:
            shutil.copytree(ROOT / name, self.root / name)

    def change_run(self, change):
        path = self.root / "results/desktop-inst1-h13/run.json"
        record = json.loads(path.read_text())
        change(record)
        path.write_text(json.dumps(record))

    def test_all_five_runs_are_checked_without_claiming_shortest_plans(self):
        result = MODULE.summarize(self.root)
        self.assertEqual(len(result["instances"]), 5)
        self.assertTrue(result["all_five_instances_have_checked_plans"])
        self.assertFalse(result["shortest_course_plans_proven"])
        self.assertFalse(result["timing_comparison_valid"])
        self.assertTrue(all(row["orders_fulfilled"] for row in result["instances"]))
        self.assertEqual(
            result["instances"][1]["git_status_at_execution"],
            "?? results/desktop-inst1-h13/",
        )

    def test_unsupported_minimum_claim_is_rejected(self):
        self.change_run(lambda r: r.update(minimum_makespan_proven=True))
        with self.assertRaises(ValueError):
            MODULE.summarize(self.root)

    def test_input_hash_mismatch_is_rejected(self):
        self.change_run(lambda r: r.update(input_sha256="0" * 64))
        with self.assertRaises(ValueError):
            MODULE.summarize(self.root)

    def test_trace_tampering_is_rejected(self):
        path = self.root / "results/desktop-inst1-h13/trace.json"
        data = json.loads(path.read_text())
        data["frames"][-1]["remaining"][0]["units"] = 1
        path.write_text(json.dumps(data))
        with self.assertRaises(ValueError):
            MODULE.summarize(self.root)

    def test_saved_action_mismatch_is_rejected(self):
        self.change_run(lambda r: r["actions"].pop())
        with self.assertRaises(ValueError):
            MODULE.summarize(self.root)

    def test_mixed_source_versions_are_rejected(self):
        self.change_run(
            lambda r: r["environment"]["source_sha256"].update({"domain.py": "0" * 64})
        )
        with self.assertRaises(ValueError):
            MODULE.summarize(self.root)

    def test_frozen_index_covers_both_desktop_runs(self):
        index = json.loads((ROOT / "results/evidence-index.json").read_text())
        names = {row["path"] for row in index["files"]}
        for number in [1, 2]:
            for file in ["plan.asp", "trace.json", "run.json"]:
                self.assertIn(f"results/desktop-inst{number}-h13/{file}", names)


if __name__ == "__main__":
    unittest.main()
