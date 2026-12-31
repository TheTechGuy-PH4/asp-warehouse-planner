# Minimum-makespan study: protocol and completed desktop results

The question is how soon every order can be fulfilled, with robots allowed to act in parallel. The largest action time is the makespan. A selected plan's total number of moves, pickups, deliveries and putdowns is a different quantity and is not minimized by this study.

## Protocol used

Keep the supplied instances, maintained model and clingo version unchanged. Search horizons 0 through 13 in ascending order, with a declared 60-second limit per attempt. The solver stops at the first SAT, TIMEOUT, UNKNOWN or ERROR. It reports a minimum only if every shorter horizon is UNSAT and the selected SAT plan passes independent Python replay.

The five desktop runs completed at 13, 11, 7, 10 and 6 steps. They contain 52 attempt records: 47 shorter-horizon UNSAT outcomes and five final SAT outcomes. All five saved plans have been independently replayed, including stock use, order completion and collisions. Full audit details are in `results/minimum-index.json`.

## Inspect the existing evidence

```bash
python scripts/summarize_minimum_study.py
python scripts/check_frozen_results.py
```

These commands audit the records and traces without repeating expensive course-instance search. Frozen CI also repeats the tiny example's three lower-horizon checks. Recorded UNSAT statuses are clingo conclusions, not standalone independently verified UNSAT certificates.

## Repeat a desktop search

Choose a new output directory. For example:

```bash
warehouse-plan solve instances/inst1.asp --max-horizon 13 --timeout 60 --out results/my-inst1-minimum-repeat
```

The allowance can approach 14 minutes per instance because up to 14 horizons can each use the per-attempt limit. Actual runs stop earlier at a solution or an unresolved bound. This release prints its command summary at completion rather than streaming each horizon.

## Repeat the independent cross-check

```bash
python scripts/recheck_minimum_study.py --timeout 180 --out results/my-minimum-crosscheck.json
```

This solves every shorter horizon again without a forced plan. At the selected minimum it checks the saved winning actions in the ASP model, instead of repeating plan discovery. Every accepted fixed-plan result is also independently replayed by Python. The new output file must not already exist. This optional command can take several minutes and is not run on every CI build.

## Interpret any future difference

- SAT with the minimum flag true requires an uninterrupted prefix of shorter-horizon UNSAT results.
- A timeout, unknown result or error leaves the minimum unresolved in that rerun; it does not invalidate a previously checked feasible plan.
- UNSAT through a known feasible horizon conflicts with the saved witness and needs investigation before changing claims.
- Fewer individual actions alone do not establish a shorter schedule.
- Changing model rules, instances, solver configuration or versions belongs to a separately recorded revision. Keep the initial feasible schedules, timeout outcomes and minimum studies.

These results concern the exact discrete model. They do not establish continuous-time safety, model correctness relative to every possible warehouse interpretation, real-robot performance, or solver-independent theorem certificates.
