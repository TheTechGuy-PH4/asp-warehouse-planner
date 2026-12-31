# Reproduce the checks

Install the package in a fresh Python 3.11+ virtual environment with `python -m pip install -e .`. The application pins clingo 5.8.0. No GPU, MATLAB, Jupyter, database, or downloaded dataset is needed. Linux and Windows CI passed for the initial release and the desktop-results commit. The expanded checker also covers the two desktop traces; the 42-test suite includes seven benchmark-evidence regression tests.

Run `python -m unittest discover -s tests -v`, then `python scripts/check_frozen_results.py`. The latter verifies evidence hashes, independently reconstructs the two example traces and all five freshly generated course-instance traces, and proves the three smaller horizons of the tiny example UNSAT again.

`python scripts/audit_originals.py` verifies all 45 archived original hashes when that local archive exists. Without it, a clean clone can still audit the tracked original encoding and replay the extracted example. Absence of the local archive is reported explicitly.

To repeat fixed-horizon probes, choose a **new** output file:

```bash
python scripts/run_benchmark_probe.py --horizon 13 --timeout 15 --out results/my-probe.json
```

Timeouts include subprocess startup, grounding, and solving, so they depend on machine speed and load. Do not interpret them as the warehouse being unsolvable. A repeated run can resolve differently. The recorded results identify source hashes, Python, clingo and platform, not a universal speed guarantee.

`warehouse-plan solve` creates a new output directory. Each accepted result includes `plan.asp`, `trace.json`, `replay.html`, initial/final SVGs and `run.json`. `run.json` includes source hashes and Git state when available. Git metadata in the initial prepared package is null because no new repository exists yet; the source hashes are the identifiers for these runs. Later desktop runs will capture their actual commit and dirty state. A dirty or absent Git state is never represented as a clean committed experiment.

## Model scope

The supported input is a nonempty rectangular grid beginning at (1,1), at least one robot, nonnegative residual inventory, and positive supplied stock/order lines. IDs may be ground terms, including symbolic names. Duplicate attributes, impossible initial supply totals, misplaced objects, and rules/directives embedded in data are rejected. An input rejected for inadequate total supply has not undergone a motion-planning infeasibility proof.

Only one cardinal move or one shelf/delivery action per robot per synchronized step is modeled. Collisions are checked between discrete cells, with head-on swaps forbidden. This is not a continuous-time collision/safety model. Plans need not put all shelves down after the orders are complete.

Search is deliberately bounded: maximum accepted horizon 100; default 20. The timeout is per horizon, so a whole ascending-horizon command can take approximately (maximum horizon + 1) times that budget. The search stops at the first timeout/unknown/error, rather than skipping an unresolved shorter horizon. There is no memory limit or scaling guarantee. Use modest bounds for the supplied examples.

## Viewer verification

SVG XML structure and safe JSON embedding are tested. A full browser screenshot and interaction check was not completed in this execution environment because its Chromium installation lacks the executable. Open the generated replay page on the desktop and verify slider, play/pause, text, and mobile layout before calling the interface visually verified.

Original copies use Git attributes that preserve their exact bytes and exempt them from whitespace rewriting/checking. Maintained source still receives normal LF normalization and staged-whitespace checks. This avoids altering CRLF coursework merely to satisfy a cosmetic check.

## Consolidated feasibility evidence

Run `python scripts/summarize_benchmarks.py` to verify the selected five-run index without repeating schedule search. The script reads instances 1–2 from `results/desktop-inst*-h13/` and instances 3–5 from `results/generated-inst*/`. `results/five-instance-probe.json` remains the original cloud probe, including its timeouts; it is not overwritten by the desktop successes.

Both desktop runs identify initial source commit `9b57c6b`. Instance 2's Git status includes the earlier untracked result directory. Package-source hashes match across all five selected runs; mixed source versions are rejected. Comparison of wall times across these cloud and WSL runs is unsupported. For new shortest-plan experiments, follow `docs/MINIMUM_STUDY_PROTOCOL.md`.
