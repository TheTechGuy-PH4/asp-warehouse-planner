# Engineering and research record

Author: Phillip Hogan. Revision date: 2026-12-30, America/Phoenix.

## Historical baseline

Preserved 45 files byte-for-byte against the user's SHA-256 manifest. The 2025 submission embeds 44 instance facts and a 24-action, 13-step worked-example schedule. Original reports and screenshots remain unchanged. The author confirms independent authorship of the encoding; the challenge scenario, five instances, and example schedule are provided material.

## Audit correction

Initial static inspection suggested a syntax failure near `kd`. Runtime verification corrected that interpretation: the program parses and returns SAT. The AST shows that `kd` becomes a rule head, weakening the intended collision constraint. Position state remains only at time zero, and no carried-shelf state is derived. The full audit is saved as machine-readable evidence.

Independent replay accepts the example against both the embedded data and supplied inst1. It counts 24 actions, correcting the report's 27, and 13 time steps. The action facts match Figure 2 of the supplied description. This validation does not prove shortest makespan or original plan generation.

## Maintained pipeline

Added strict instance/action parsing, immutable data, bounded ASP action generation and transition rules, independent simultaneous-action replay, process-level timeouts, ascending-horizon search, CLI run records, self-contained replay HTML, static SVGs, tests, and a Linux/Windows CI definition. See the revision ledger for methodological changes.

A development run exposed excessive quantity grounding. Finite stock and remaining-order quantity domains were added, with explicit overdraw checks and exactly one quantity state per time. Tests check legal/illegal deliveries and independent agreement. The larger search remains limited by recorded time budgets; no performance improvement is claimed from that change alone.

## First evidence

The new tiny demo is solved in three steps; lower horizons 0, 1, 2 are proved UNSAT. The provided 13-step schedule passes Python replay and exact fixed-plan checking by the maintained ASP model. Fixed-plan checking is separate from searching for a new plan. The final fixed-horizon probe (13 steps, 15 seconds per attempt) discovers independently checked plans for instances 3, 4, and 5. Instances 1 and 2 time out. All outcomes are saved verbatim, without a shortest-plan claim for any of those fixed-horizon runs.

## Record every later experiment

Use a new output path. Record instance and plan hashes, source hashes, commit/dirty state, framework/interpreter versions, bounds, per-horizon limits, solver statuses, wall times, action counts, trace, and independent validation. Keep discovery separate from replay. Claim a minimum only after all smaller horizons are resolved UNSAT. Do not present a timeout as infeasibility or compare the original fixed facts with fresh search as equivalent tasks.

## Pending work at the initial audit

Repeat installation and tests in The MadLab WSL environment; inspect the viewer in a browser; create the new repository privately; inspect its first CI run. Efficient generation and minimum certification across the five course instances remain open. Public release and any new research paper require an explicit evidence and attribution review. The original paper is not silently relabeled as a completed new experiment.

## Desktop completion of five-instance feasibility study

- Instance 1: SAT at horizon 13, with 24 individual robot actions.
- Instance 2: SAT at horizon 13, with 24 individual robot actions.
- Both runs allowed 60 seconds for grounding and solving.
- Both generated schedules passed independent replay.
- These results resolve the earlier time-limited feasibility attempts.
- Together with the saved instance 3–5 results, all five course
  instances now have independently checked 13-step schedules.
- Minimum makespan remains unproven for these fixed-horizon runs.
- The original coursework and earlier timeout records remain preserved.

## Pushed desktop evidence and consolidated verification — 2026-12-30

- Desktop evidence committed at `c84c8dfe56f724e54a4eb1de34ada430fec6ca82`.
- Independent review reproduced both desktop traces exactly and checked all recorded action lists, metrics, instance hashes, and eight package-source hashes.
- Instance 1: 13 steps, 24 actions, 18.513 seconds wall time.
- Instance 2: 13 steps, 24 actions, 9.299 seconds wall time.
- Both used a 60-second budget; timings are observations from The MadLab WSL.
- Both generated action sequences differ from the supplied worked example.
- Instance 1 recorded a clean tree; instance 2 recorded the untracked first result directory. Core package hashes match, and no clean-tree claim is made for the second run.
- Preserved all earlier cloud outcomes. Cloud/desktop timings are not a controlled speed comparison.
- Initial and desktop-results CI passed on Linux and Windows (runs 52906704147 and 52908573883).
- Added a five-instance result index, consolidated verifier, seven regression tests and frozen coverage of both desktop runs.
- Local expanded suite: 42 tests passed; 48 frozen files and seven replay traces verified.
- All five instances have feasible 13-step schedules; minimum makespan remains unproven.
- Added an ascending-horizon minimum-study protocol. Interactive viewer review and publication-scope review remain pending.

## Minimum-makespan desktop studies — 2026-12-30

- Pushed study evidence at `40e2f15813ee77715b70af1fac77bbb28cfb8532`.
- Audited minima: instances 1–5 finish in 13, 11, 7, 10 and 6 time steps.
- Selected plan action counts: 24, 22, 12, 18 and 11. Individual action counts were not minimized.
- All 52 desktop attempt records are complete: 47 shorter horizons UNSAT, followed by five SAT results. No timeout or unknown bound was skipped.
- Independently reconstructed every winning plan and matched its saved trace, both action lists, metrics, instance hashes and all eight package-source hashes.
- Instance 1 used core source commit `217b5c7`; instances 2–5 used `a37510e`. Core source hashes are identical.
- Instances 1–2 recorded clean trees. Instances 3–5 recorded untracked prior result directories; their source hashes match, and their Git statuses remain unaltered.
- Added a minimum-study index/CSV, strict audit checks, regression tests and frozen coverage of all five studies.
- Original reports, example, fixed-horizon plans and initial timeout results remain unchanged.
- These are model-specific minimum results based on clingo's completed search conclusions, not standalone UNSAT certificates or physical robot safety claims.

## Independent cloud rerun and evidence integration — 2026-12-30

- Repeated every shorter horizon without fixed actions and checked all five saved winning plans in ASP.
- Initial 60-second cloud attempt: instance 1 at horizon 12 timed out; the other four instances completed. Preserved the incomplete record.
- New 180-second cloud rerun: all 47 shorter horizons UNSAT and all five fixed-plan checks SAT. Replays match the saved metrics.
- These are repeated clingo conclusions, not independently checkable UNSAT certificates.
- Frozen CI coverage now includes 82 files and 12 traces, plus strict checks of the 52 desktop attempt records and the completed cloud recheck.
- Added 17 minimum-evidence regression tests to the prior 42-test suite.
- Core planning/replay package and original coursework remain unchanged.
- Interactive browser review and third-party redistribution review remain open; the repository remains private.

## Offline viewer defect and correction — 2026-12-30

- Desktop review reported a blank warehouse and no response to the slider. The uploaded HTML exactly matches the prior instance-5 minimum viewer.
- Node's JavaScript syntax check reproduces the failure: a Python multiline string converted escaped newlines into literal newlines inside JavaScript quoted strings. The whole script failed to parse before initial draw/event registration.
- Corrected the template with a raw string. All 12 saved HTML viewers were regenerated from their existing trace files.
- Preserved hashes of each previous HTML file and all unchanged run/plan/trace records in `results/viewer-regeneration.json`; prior HTML versions remain in Git history.
- Run metadata retains the original experiment-source hashes. No scientific run or minimum search was repeated or relabeled as using the corrected renderer.
- Added Node syntax checks for every saved viewer and a fresh generated page. Earlier tests checked document structure/escaping but did not execute the JavaScript.
- Added four required Chromium browser checks covering all saved slider frames, a fresh generated viewer, Play/Pause/resume/restart/completion, mobile/desktop layout and offline operation. Screenshots are captured by CI.
- Browser downloads are blocked in the local audit environment; actual Chromium interaction checks run in the dedicated CI job.
- Frozen evidence now covers 83 files, including viewer-regeneration provenance.

## Replay desktop confirmation and header preference — 2026-12-30

- The user confirmed that rendering and controls work after the JavaScript fix.
- Removed “MotherLand Technologies” from the screen header, retaining “Symbolic planning,” as requested.
- Regenerated all 12 presentations and refreshed their hashes; scientific records remain preserved.
