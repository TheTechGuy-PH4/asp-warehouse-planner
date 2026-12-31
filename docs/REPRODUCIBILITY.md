# Reproduce the checks

Install the package in a fresh Python 3.11+ virtual environment with `python -m pip install -e .`. The application pins clingo 5.8.0. No GPU, MATLAB, Jupyter, database, or downloaded dataset is needed. Linux and Windows CI passed for the initial release and the desktop-results commit. The expanded checker covers the desktop feasibility traces and all five minimum-study traces, with regression tests for false or incomplete minimum claims.

Run `python -m unittest discover -s tests -v`, then `python scripts/check_frozen_results.py`. The latter verifies evidence hashes, independently reconstructs the two example traces, five fixed-horizon feasibility traces and five selected minimum-study traces, and proves the three smaller horizons of the tiny example UNSAT again.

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

The initial HTML structure and SVG tests missed a JavaScript parse error; desktop review exposed a blank viewer. The corrected generator preserves JavaScript newline escapes. `scripts/check_viewer_javascript.py` compiles scripts from all 12 saved pages and a newly generated viewer using Node.js. The normal Linux/Windows CI jobs require this syntax check.

A separate Chromium CI job executes the pages from local `file://` URLs. It verifies every saved slider frame against the trace, newly generated HTML, Play/Pause/resume/end/restart, final order counts, desktop/mobile layout and absence of external HTTP requests. It captures desktop/mobile screenshots as CI artifacts. The browser dependency is optional for ordinary planner use:

```bash
python -m pip install -e ".[browser-test]"
python -m playwright install --with-deps --only-shell chromium
python -m unittest discover -s tests/browser -v
```

These browser tests are separate from the 59 core tests; missing browser dependencies fail the dedicated job rather than silently skipping it. Node.js is required only for the developer syntax checker, not for offline replay in a normal browser.

`results/viewer-regeneration.json` records previous/corrected HTML hashes, trace/plan/run hashes and the corrected generator hash. `scripts/check_viewer_outputs.py` verifies that each saved presentation is reproducible from its unchanged trace. Old experimental source hashes remain in run metadata, including the earlier renderer hash; they are not rewritten to imply a rerun. Fresh future experiments will record the corrected renderer's source hash as part of their new revision.

Original copies use Git attributes that preserve their exact bytes and exempt them from whitespace rewriting/checking. Maintained source still receives normal LF normalization and staged-whitespace checks. This avoids altering CRLF coursework merely to satisfy a cosmetic check.

## Consolidated feasibility evidence

Run `python scripts/summarize_benchmarks.py` to verify the selected five-run index without repeating schedule search. The script reads instances 1–2 from `results/desktop-inst*-h13/` and instances 3–5 from `results/generated-inst*/`. `results/five-instance-probe.json` remains the original cloud probe, including its timeouts; it is not overwritten by the desktop successes.

Both desktop runs identify initial source commit `9b57c6b`. Instance 2's Git status includes the earlier untracked result directory. Package-source hashes match across all five selected runs; mixed source versions are rejected. Comparison of wall times across these cloud and WSL runs is unsupported. For the completed studies and repeat experiments, follow `docs/MINIMUM_STUDY_PROTOCOL.md`.

## Minimum-study audit

`python scripts/summarize_minimum_study.py` audits the five selected schedules and all 52 desktop attempt records without repeating expensive searches. It requires an uninterrupted sequence of UNSAT horizons starting at zero, followed by the selected SAT horizon, matching source/input hashes, consistent action/metric records and complete independently replayed traces. It compares the reconstructed index with `results/minimum-index.json`.

CI freezes all minimum-study outputs and checks their metadata and traces. It does not repeat all course-instance lower-horizon searches on every build. Optional `scripts/recheck_minimum_study.py` performs those fresh searches and checks each saved winning plan in ASP; its results are kept separate from the desktop discovery runs. Earlier time-limited reruns remain recorded. Neither a saved UNSAT status nor an independently repeated solver run is a standalone UNSAT proof certificate.
