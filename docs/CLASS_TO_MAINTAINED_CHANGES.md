# Class submission to maintained project

Original files are never silently replaced by revised source or outputs.

| ID | Class artifact | Maintained change | How to interpret the difference |
|---|---|---|---|
| R01 | Instance embedded in encoding | Separate strict input files | Tests can target different warehouses without editing the planner. |
| R02 | 44 embedded facts | Retain all 45 supplied inst1 facts | Record the additional product-4 stock; these inputs are not identical. |
| R03 | 24 fixed action facts | Separate supplied example from generated actions | Example replay is validation, not evidence of new plan discovery. |
| R04 | No complete transition system | Bounded robot, shelf, stock and order transitions | Corrects what the model represents; not a cosmetic refactor. |
| R05 | `kd`-headed collision rule | Explicit collision constraints | Invalid loaded collisions are rejected. |
| R06 | Order ID used as station ID | Explicit order-to-station mapping | Orders can have names/numbers different from their station. |
| R07 | No final fulfillment condition | Every demanded unit must be delivered | Solver success now depends on warehouse completion. |
| R08 | No makespan proof mechanism | Ascending horizons, stopping at unresolved outcomes | A shortest claim requires every smaller bound to be UNSAT. |
| R09 | Original report says 27 actions | Recount gives 24 actions over 13 steps | Reporting correction; no new performance result. |
| R10 | No independent execution trace | Python replay and browser viewer | Every accepted result includes inspectable delivery and stock changes. |
| R11 | No recorded runtime/source inventory | Pinned clingo, source hashes, tests and CI definition | Makes later experiments traceable. |

Changing many mechanisms together prevents attribution of a performance difference to one change. Do not compare the original fixed schedule's runtime with fresh search runtime as if they were equivalent experiments. Keep old reports as historical records and add later results with new run directories.

## Completed minimum-makespan study

The initial maintained run found five feasible schedules at horizon 13. Subsequent ascending-horizon search with the **same package-source hashes and unchanged instances** found minimum horizons 13, 11, 7, 10 and 6. The corresponding selected plans contain 24, 22, 12, 18 and 11 individual robot actions. All shorter recorded horizons are UNSAT, and all selected plans replay independently.

The shorter schedules are measured against the corresponding maintained fixed-horizon plans, not against a different model trained during the course. This is a change in search protocol, not neural training, a new warehouse problem or a claim that fewer individual actions were optimized. The historical reports remain unedited and retain their original audit corrections.
