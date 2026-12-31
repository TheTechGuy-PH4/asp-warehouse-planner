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

## Pending desktop and publication work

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
