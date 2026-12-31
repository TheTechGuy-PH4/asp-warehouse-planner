# Next study: can any warehouse finish in fewer than 13 steps?

All five supplied instances now have independently checked plans ending at step 13. That gives a known feasible upper bound, not a shortest-plan result. No code changes are required to test shorter schedules.

Use the same instances and maintained model. Run ascending horizons from 0 through 13, with a declared per-horizon budget. The current solver stops at the first SAT, TIMEOUT, UNKNOWN or ERROR. It declares a minimum only if all earlier horizons were UNSAT and the first SAT plan passes independent replay.

Start with instance 1 in a new output directory:

```bash
warehouse-plan solve instances/inst1.asp --max-horizon 13 --timeout 60 --out results/minimum-study-inst1-60s
```

Repeat for instances 2–5 with separate output paths. At most 14 attempts can run per instance, so the configured wall-clock allowance can approach 14 minutes per instance. Actual runs stop sooner at the first unresolved bound or accepted solution. Keep the terminal open; this release prints its summary at completion rather than streaming each horizon.

## Interpret the result

- **SAT, minimum true:** a checked shortest schedule under this exact finite model. Report the selected step count, action count, and all lower-horizon UNSAT outcomes.
- **TIMEOUT/UNKNOWN/ERROR:** a minimum is not established. Keep the previously checked 13-step feasible plan as an upper bound. Preserve every attempted bound and any error.
- **NO_PLAN_WITHIN_BOUND:** all attempted horizons were UNSAT. A result extending through horizon 13 would conflict with the existing feasible witness and must be investigated before making claims.
- **A shorter schedule:** revalidate the saved plan and trace. Fewer individual actions alone do not establish a shorter makespan.

Do not change the model, instances, solver version, or heuristics during this first comparison. Record the commit, source hashes, instance hashes, runtime platform, budget and statuses. Retain initial timeout records. Any later performance tuning belongs to a separate controlled revision.

A fixed-horizon UNSAT result alone is not automatically promoted by this application's flag to an optimality certificate. This study uses the existing explicit ascending-horizon proof rule and preserves all of its attempts. An accepted plan proves correctness only within the modeled discrete scenario, not physical warehouse safety.
