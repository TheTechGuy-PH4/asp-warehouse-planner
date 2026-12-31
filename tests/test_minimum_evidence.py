"""Check failure modes that could turn incomplete search logs into false minima."""

import copy
import importlib.util
import json
from pathlib import Path
import shutil
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
SPEC = importlib.util.spec_from_file_location(
    "summarize_minimum_study", ROOT / "scripts/summarize_minimum_study.py"
)
MODULE = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(MODULE)


class MinimumEvidenceTests(unittest.TestCase):
    def setUp(self):
        self.temporary = tempfile.TemporaryDirectory()
        self.addCleanup(self.temporary.cleanup)
        self.root = Path(self.temporary.name)
        for name in ["instances", "results", "artifacts"]:
            shutil.copytree(ROOT / name, self.root / name)

    def change(self, fn):
        path = self.root / "results/minimum-study-inst1-60s/run.json"
        record = json.loads(path.read_text())
        fn(record)
        path.write_text(json.dumps(record))

    def reject(self, fn):
        self.change(fn)
        with self.assertRaises(ValueError):
            MODULE.summarize(self.root)

    def test_all_five_studies_have_complete_prefixes_and_checked_plans(self):
        result = MODULE.summarize(self.root)
        self.assertEqual(
            [r["minimum_makespan_steps"] for r in result["instances"]],
            [13, 11, 7, 10, 6],
        )
        self.assertEqual(result["total_recorded_attempts"], 52)
        self.assertEqual(result["total_recorded_unsat_attempts"], 47)
        self.assertFalse(result["individual_action_counts_minimized"])
        self.assertFalse(result["independently_verified_unsat_certificates"])

    def test_missing_lower_horizon_is_rejected(self):
        self.reject(lambda r: r["attempts"].pop(4))

    def test_timeout_before_selected_horizon_is_rejected(self):
        self.reject(lambda r: r["attempts"][4].update(status="TIMEOUT"))

    def test_reordered_lower_horizons_are_rejected(self):
        def mutate(r):
            r["attempts"][2], r["attempts"][3] = r["attempts"][3], r["attempts"][2]

        self.reject(mutate)

    def test_fixed_horizon_result_cannot_be_promoted_to_minimum(self):
        self.reject(lambda r: r.update(fixed_horizon=13))

    def test_false_minimum_flag_is_rejected(self):
        self.reject(lambda r: r.update(minimum_makespan_proven=False))

    def test_input_identity_hash_mismatch_is_rejected(self):
        self.reject(lambda r: r.update(input_sha256="0" * 64))

    def test_mixed_package_source_versions_are_rejected(self):
        self.reject(
            lambda r: r["environment"]["source_sha256"].update({"domain.py": "0" * 64})
        )

    def test_action_record_mismatch_is_rejected(self):
        self.reject(lambda r: r["actions"].pop())

    def test_inconsistent_selected_metrics_are_rejected(self):
        self.reject(
            lambda r: r["attempts"][-1]["validation"].update(individual_actions=999)
        )

    def test_incomplete_final_trace_is_rejected(self):
        path = self.root / "results/minimum-study-inst1-60s/trace.json"
        record = json.loads(path.read_text())
        record["frames"][-1]["remaining"][0]["units"] = 1
        path.write_text(json.dumps(record))
        with self.assertRaises(ValueError):
            MODULE.summarize(self.root)

    def test_nonfinite_recorded_timings_are_rejected(self):
        self.reject(lambda r: r["attempts"][0].update(wall_seconds=float("nan")))

    def test_unsat_attempt_with_actions_is_rejected(self):
        self.reject(
            lambda r: r["attempts"][0].update(
                actions=["occurs(object(robot,1),pickup,1)."]
            )
        )

    def test_frozen_index_covers_every_minimum_run(self):
        names = {
            r["path"]
            for r in json.loads((ROOT / "results/evidence-index.json").read_text())[
                "files"
            ]
        }
        for number in range(1, 6):
            for file in ["run.json", "plan.asp", "trace.json"]:
                self.assertIn(f"results/minimum-study-inst{number}-60s/{file}", names)
        self.assertIn("results/minimum-index.json", names)
        self.assertIn("results/minimum-cloud-recheck.json", names)

    def test_independent_rerun_records_are_accepted_without_certificate_claim(self):
        study = MODULE.summarize(self.root)
        repeated = json.loads(
            (self.root / "results/minimum-cloud-recheck.json").read_text()
        )
        self.assertEqual(
            MODULE.audit_recheck(repeated, study, self.root),
            {"unsat_reruns": 47, "fixed_plan_sat_checks": 5},
        )

    def test_unresolved_independent_rerun_is_rejected(self):
        study = MODULE.summarize(self.root)
        repeated = json.loads(
            (self.root / "results/minimum-cloud-recheck.json").read_text()
        )
        repeated["instances"][0]["attempts"][0]["status"] = "TIMEOUT"
        with self.assertRaises(ValueError):
            MODULE.audit_recheck(repeated, study, self.root)

    def test_forced_lower_horizon_cannot_count_as_unrestricted_unsat_rerun(self):
        study = MODULE.summarize(self.root)
        repeated = json.loads(
            (self.root / "results/minimum-cloud-recheck.json").read_text()
        )
        repeated["instances"][0]["attempts"][0]["fixed_saved_plan"] = True
        with self.assertRaises(ValueError):
            MODULE.audit_recheck(repeated, study, self.root)


if __name__ == "__main__":
    unittest.main()
