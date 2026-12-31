# Changelog

## 0.1.0 — 2026-12-30

Preserve and audit the original Knowledge Representation project. Add a separate bounded ASP planner, independent execution checker, strict inputs, CLI, offline viewer, tests, recorded limits and CI configuration. Correct the historical action count and distinguish the supplied example from newly generated results. Establish a three-step minimum on a new tiny example. Larger benchmark discovery remains open.

### Five-instance feasibility completion

Incorporate The MadLab results for instances 1–2, preserve the earlier timeouts, and consolidate independently checked schedules for all five instances. Extend frozen checks to 48 files and seven traces. Add seven regression tests (42 total) and document shortest-plan study rules. Shortest makespan for the course instances remains unproven.

### Minimum-makespan study

Audit all five ascending-horizon studies, establishing model-specific minima of 13, 11, 7, 10 and 6 steps. Preserve 52 desktop attempt records and independently replay the selected plans. Add strict minimum-evidence auditing, reproduction support and regression checks; retain earlier feasible schedules and timeouts. The objective is schedule length, not total robot actions. No standalone UNSAT certificates or real-robot claims are added.

### Offline replay rendering fix

Fix JavaScript string escaping in the Python HTML generator. Literal newlines inside quoted JavaScript prevented startup, leaving the warehouse and details blank while the native slider still moved. Regenerate all 12 saved viewers from their unchanged traces, record presentation provenance, and add JavaScript compilation plus real Chromium interaction tests. Planning results, minimum-study logs and original coursework are preserved.

### Replay header

Remove the company name from the replay header while retaining “Symbolic planning.” Regenerate all 12 saved viewers and their presentation provenance.
