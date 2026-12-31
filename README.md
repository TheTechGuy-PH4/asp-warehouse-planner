# ASP Warehouse Planner

**Can a team of warehouse robots deliver every ordered product without colliding, and how few time steps can they use?**

This project grew out of Phillip Hogan's independently written ASP encoding for ASU's CSE 579 Knowledge Representation course. The maintained implementation separates warehouse data, planning rules, and a second implementation that checks every action. It uses Answer Set Programming (ASP): a solver searches for actions that satisfy explicit rules. There is no neural network or model training.

The course submission is preserved as historical evidence. Its embedded schedule matches the worked example in the supplied challenge description; this repository credits that example separately from the author's encoding. The [audit](docs/AUDIT_FINDINGS.md) explains why the original program's satisfiable result was insufficient to establish a valid, generated, shortest plan.

## What works, and what remains open

- Strict, immutable warehouse input loaded from separate `init/2` fact files.
- A bounded ASP model that generates moves, pickups, deliveries, and putdowns.
- Independent Python replay of simultaneous actions, stock use, and order completion.
- A command line interface that saves plans, checked traces, source hashes, and an offline replay page.
- A new two-cell example with a **proven minimum of three time steps**.
- Independent validation of the **provided 13-step, 24-action worked example**.
- Five unchanged course instances, recorded minimum-makespan studies, and preserved earlier feasible plans and time-limit outcomes.

**The ascending-horizon studies establish minimum schedules of 13, 11, 7, 10 and 6 time steps for the five supplied instances, respectively, under this encoded model.** All five selected plans pass independent replay. The recorded searches contain 47 shorter-horizon UNSAT results and five SAT results. Individual action counts are descriptive; they were not minimized. The original 13-step feasible schedules and earlier timeouts remain preserved. See [results and scope](docs/RESULTS.md) and the [minimum-study protocol](docs/MINIMUM_STUDY_PROTOCOL.md).

| Instance | Minimum time steps until every order is fulfilled | Actions in the selected plan | Fewer steps than its earlier 13-step feasible schedule |
|---|---:|---:|---:|
| 1 | 13 | 24 | 0 |
| 2 | 11 | 22 | 2 |
| 3 | 7 | 12 | 6 |
| 4 | 10 | 18 | 3 |
| 5 | 6 | 11 | 7 |

## See a checked warehouse state

![Checked initial state of the course worked example](results/reference-replay/initial.svg)

Blue circles are robots; amber squares are shelves; gray cells are highways, where shelves cannot be put down. A robot without a shelf can pass beneath a stationary shelf. A robot carrying a shelf must keep that shelf clear of other shelves.

Open `results/reference-replay/replay.html` locally to move through the checked schedule. Download the file before opening it: GitHub's file view does not execute this viewer. The page needs no server, account, or internet connection.

## Install

Python 3.11 or later is required. The tested environment uses Python 3.12 and clingo 5.8.0.

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -e .
```

On Windows PowerShell, activate with `.venv\Scripts\Activate.ps1` instead. Package installation supplies the pinned clingo dependency; a separate solver executable is unnecessary.

## Find a new plan

```bash
warehouse-plan solve instances/tiny-demo.asp --max-horizon 4 --timeout 10 --out results/my-tiny-run
```

The solver tries zero steps, then one, then two, and so on. It calls a solution shortest only after every smaller horizon has been proved impossible. Each horizon runs in a separate process with a wall-clock limit covering both grounding and solving. The output directory must be new.

For a bounded feasibility attempt on a course instance:

```bash
warehouse-plan solve instances/inst1.asp --fixed-horizon 13 --timeout 30 --out results/my-inst1-attempt
```

A fixed-horizon solution establishes feasibility; it does not establish a shortest plan. A timeout means the attempt is unresolved; it does not mean the warehouse cannot fulfill its orders. Larger horizons can be expensive. No scalability result is claimed.

## Check an existing plan

```bash
warehouse-plan validate instances/inst1.asp artifacts/original/fixed-example-plan.asp --out results/my-reference-check
```

The checker reconstructs the warehouse from the instance and executes the listed actions. It does not accept the ASP model's own state assertions as proof. Every accepted complete plan delivers all required units without using unavailable stock.

## Understand the measurements

| Measurement | What it means for this warehouse |
|---|---|
| Time steps / makespan | When the last robot action happens. Several robots can act during the same step. Fewer steps mean a shorter discrete schedule. |
| Individual actions | Total moves, pickups, deliveries, and putdowns across all robots. This differs from elapsed schedule length. |
| Remaining order units | Products still owed to customers at each station. All must reach zero for success. |
| Remaining shelf stock | Products still on shelves after deliveries. Stock cannot become negative. |
| SAT | The bounded ASP model found an action schedule. The program then checks it independently. |
| UNSAT at a horizon | No schedule fits within that horizon under the encoded model. It says nothing about larger horizons. |
| Minimum makespan proven | A checked schedule was found and every shorter horizon was proved impossible. |
| TIMEOUT | The configured grounding/solving time budget expired. The attempt remains unresolved. |

A time step is an abstract synchronized action slot, not a measured second. The model omits acceleration, localization error, sensing, continuous geometry, and hardware safety.

## Verify

```bash
python -m unittest discover -s tests -v
python scripts/check_frozen_results.py
python scripts/check_viewer_outputs.py
python scripts/summarize_benchmarks.py
python scripts/summarize_minimum_study.py
python scripts/audit_originals.py
python -m compileall -q src scripts tests
```

The original-file audit verifies all 45 hashes when the ignored local archive is present. In a clean clone, it verifies the tracked historical encoding and reports the archive as unavailable. Frozen-result checking covers 12 traces: the supplied example, tiny demo, five fixed-horizon course plans and five selected minimum schedules. It verifies the evidence manifest, original copies, consolidated records, shorter-horizon status sequences and saved independent cross-check records; it repeats the tiny demo's lower-horizon solves. Larger UNSAT conclusions are not standalone proof certificates. Initial desktop verification passed 35 tests; the maintained regression suite is expanded with each evidence revision. Linux and Windows CI passed for the earlier releases. The repository remains private.

The viewer regression checks also compile all generated JavaScript and execute the saved pages in Chromium CI, including slider, playback, completion and mobile layout. For local browser-test setup, see [reproducibility](docs/REPRODUCIBILITY.md). Corrected presentations are regenerated from the preserved traces; scientific run metadata retains its original source version.

## Files

| Path | Contents |
|---|---|
| `src/warehouse_asp/` | Strict parser, bounded planner, independent replay, CLI, viewer |
| `instances/` | Five supplied instances and one newly authored tiny example |
| `tests/` | Input, transition, solver-status, CLI, and rendering-structure tests |
| `artifacts/original/` | Unchanged course encoding, selected original reports/images, derived example actions |
| `docs/` | Audit, change ledger, provenance, results, setup and validation records |
| `results/` | Checked example traces and honest benchmark-probe outcomes |
| `archive/original-project/` | Ignored local preservation copy of all 45 original files |

## Attribution and reuse

Phillip Hogan confirms that he independently wrote the submitted ASP encoding. The warehouse scenario, five instances, and example schedule are course-provided material credited to **Martin Gebser and Philipp Obermeier**, authors of the supplied *ASP Challenge 2019: Automated Warehouse* description. The maintained implementation was developed after the course with AI-assisted engineering and audit support. Original reports remain unchanged; corrections appear alongside them.

See [provenance](docs/PROVENANCE.md) and [changes](docs/CLASS_TO_MAINTAINED_CHANGES.md). No blanket license is asserted for the course material or third-party templates. The full course archive stays local and excluded from Git. Keep the new repository private while provenance and publication scope are reviewed.
