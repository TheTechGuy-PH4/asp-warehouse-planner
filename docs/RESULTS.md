# Results — 2026-12-30

These results describe a discrete warehouse delivery task, not neural-network training or physical robot trials.

## Historical example validation

The original encoding contains the challenge description's worked example: **13 time steps, 24 individual actions, 11 steps with simultaneous actions**. Counts: 14 moves, 4 pickups, 4 deliveries, 2 putdowns. Independent Python replay confirms that it fulfills every order without violating the declared rules, against both the submitted embedded data and the supplied instance 1. Exact fixed-plan checking by the maintained ASP model also returns SAT. This does not establish that the original model generated the schedule or proved it shortest.

## New tiny example

A robot begins beneath a shelf containing two units of a product. Its order belongs at the adjacent cell's station. It must pick up the shelf, move one cell, and deliver the two units. The maintained planner finds those three steps and proves horizons 0, 1, and 2 impossible. The resulting **three-step minimum** is independently replayed. The robot may finish carrying the shelf; putdown is not required by this task.

## Fresh generation on the five course instances

The final probe uses a fixed horizon of **13**, with **15 seconds per attempt**, including subprocess startup, grounding, and solving. It does not use the supplied example as a hint or fixed plan. Found schedules are independently replayed. None of these fixed-horizon attempts establishes minimum makespan.

| Instance | Outcome | Individual actions in checked plan | Wall seconds |
|---|---|---:|---:|
| inst1.asp | TIMEOUT | — | 15.027 |
| inst2.asp | TIMEOUT | — | 15.026 |
| inst3.asp | SAT | 22 | 3.046 |
| inst4.asp | SAT | 22 | 12.428 |
| inst5.asp | SAT | 23 | 2.340 |

All three newly found schedules finish their last action at step 13 and fulfill every order. Two attempts remain unresolved at the time limit. Do not describe them as unsolvable, and do not claim all five are solved. A prior development probe at ten seconds produced the same pattern; the shipped record is the final source-version probe.

`results/five-instance-probe.json` contains the exact records, source hashes and platform. Each SAT plan has a `results/generated-inst*/` folder with actions, a complete trace, browser replay, and SVG states. Timing depends on this execution environment; these are observations, not speed guarantees for The MadLab.

## Limits on interpretation

The model maximizes neither total delivered units nor robot utilization: it requires **all** specified units to be delivered, and ascending-horizon mode seeks the earliest possible final action. A fixed-horizon success answers only whether a complete schedule can fit within that bound. Individual action counts are descriptive; this release does not minimize them.

No external warehouse checker was supplied. Independent replay and tests improve confidence but do not constitute a formal proof that two implementations are equivalent. No hardware, continuous motion, or sensor noise is modeled. The unchanged historical paper is available for context and must be read with the audit corrections.

Desktop installation, interactive viewer review, first remote CI, and completion of the two unresolved instance searches remain pending.
