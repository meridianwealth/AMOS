# R-CL990-1 — the cure for the budgeted gates whose 984 budget no longer holds (four steps)

F118 / CL-990, session A7, worktree wt-A7. The reader is `adaptive_apex/health/gate_budgets.py` (ac1a667a, ledger
addendum 1474). It reads 10 of 26 budgeted gates BREACHED on the live verdict store at run_on 2026-11-30. This ask
is what to do about each. Coordinated with A6 (R-CL958-2): no gate is in both. A6 is not re-measuring mc_f91 or
mc_f12_station.

**Four-step: step 1 of 4**

## 1. Step 1 — the claim routed, then every option broken alone on our stores

### 1.1 The claim, with its file and its quote (R4)

`adaptive_apex/governance/release_gates.py`, the CL-423 (C) block: *"the first TIMEOUT under a three-times budget
re-opens CL-423. A budget is never widened to pass one run."* Addendum 984's rule: each budget is *"THREE times
its recorded measurement, rounded up"*. The trigger has fired for ten entries. The rule names the re-open and
not the cure. Any new budget is a ruled number (984), so it is an ask.

### 1.2 Measured (derived from data, live `data/governance/gate_verdicts.jsonl`, run_on 2026-11-30; `research/measure_rcl990_1_options.py`)

Finished runs (GREEN or RED) on or after each gate's first breach:

| Gate | Budget | Measured | First breach | Timeouts | Finished after | Fastest / median / slowest (s) | Slowest / budget |
|---|---|---|---|---|---|---|---|
| mc_f102_averaged_trading | 13,005 | 4,334.8 | 11-19 | 27 | 9 | 9,314 / 10,607 / 12,554 | 0.97 |
| mc_f100_vault_readers | 7,230 | 2,409.8 | 11-20 | 46 | 22 | 4,468 / 5,939 / 7,115 | 0.98 |
| mc_f12_station | 9,427 | 3,142.1 | 11-19 | 27 | 15 | 6,278 / 8,129 / 9,416 | 1.00 |
| mc_f91_session_accountability | 2,809 | 936.2 | 11-22 | 60 | 40 | 558 / 2,373 / 2,809 | 1.00 |
| mc_hunt_by_shape | 5,170 | 1,723.3 | 11-19 | 21 | 2 | 4,474 / 4,591 / 4,709 | 0.91 |
| mc_f21_commit_route | 2,601 | 867.0 | 11-09 | 27 | 84 | 302 / 742 / 2,586 | 0.99 |
| mc_f56, mc_f36, mc_f109, mc_f46 | — | — | 11-30 | 1 each | 0 | none since | — |

The fastest finished run per gate file (gate digest), in order of first appearance since the entry's date:
- **mc_f102:** cda91e94 997 s, then f63d9bed (11-10) 4,570 s, then e54080b7 (11-17) 4,960 s. Since 11-19 the
  fastest run on e54080b7 is 9,314 s.
- **mc_f12_station:** ec5a21c6 710 s, then 1af15c2b (11-10) 3,416 s. Since 11-19 the fastest run on 1af15c2b is
  6,278 s.
- **mc_hunt_by_shape:** one file, c48d0c56, all along: 2,002 s, and 4,474 s since 11-19.
- **mc_f100:** one file, 4da98bd8: 2,846 s on 11-17, then 4,468 s.
- **mc_f91:** one file, 94c77801: fastest 558 s, median 2,373 s. Its CL-832 limit says it grows with the
  assignments ledger.
- **mc_f21:** three files, fastest 302 to 575 s, median 742 s, slowest 2,586 s: a spread of 8.6x.
- **The four with one timeout each:** every earlier finish was well under budget (mc_f46 slowest 1,521 s against
  3,218 s), and the timeouts all fell on 2026-11-30.

**So the ten are three groups, not one:**
- **G-GROWN** (f102, f12, hunt, f100): the fastest run itself doubled. For f102 and f12 that came partly with
  edits to the gate's own file (4.6x and 4.8x), then a further doubling on an unchanged file. For hunt and f100
  it came on an unchanged file.
- **G-SPREAD** (f21, f91): the fastest run is far below the budget, but the spread reaches it.
- **G-ONCE** (f56, f36, f109, f46): one timeout on one loaded day.

**LIMITS.**
- A row carries no machine load.
- Finished runs are CENSORED by the budget: no gate can finish above it, so the slowest/budget figures of 0.91 to
  1.00 are a ceiling, not the distribution's tail.
- 3x the fastest finished run is a LOWER bound on a solo 984 re-measure, not one.

### 1.3 Every option, broken alone on those stores

**O1. Keep every budget as it stands.**
- Breaks on: the record. 212 timeouts and 363.2 gate-hours in 22 days, and each one re-runs in every close and
  promotion that selects it.
- The rule itself says a timeout re-opens the budget, so this option overrules 984's own trigger.
- **Holds only for G-ONCE**, where one loaded day is all there is.

**O2. 984 as written: re-measure each gate solo, budget 3x.**
- G-GROWN: the lower bounds are f102 ≥ 27,942 s (7.8 h a selection), f12 ≥ 18,833 s, hunt ≥ 13,422 s and
  f100 ≥ 13,405 s. With `BUDGETED_CONCURRENCY` 4, f102 alone would hold a slot for up to 7.8 h on both sides of
  every close that selects it. CL-946 measured the slots as already oversubscribed (1,041 gate-hours demanded
  against about 840).
- **Breaks on G-SPREAD:** 3x the fastest run would have cut off 33 of f21's 84 finished runs and 27 of f91's 40.
  A solo figure does not transfer to the lane. R-CL958-2 found the same for its four (*"The solo figure measured
  in a worktree does not transfer to the release lane for them"*).
- Breaks on the rule's own sentence: *"A budget is never widened to pass one run"*. A re-measure after growth
  widens the budget by design, and for G-GROWN that rewards the growth.

**O3. A budget from the record (for example the slowest finished run, times a margin).**
- Breaks on censoring: the record cannot show a run longer than the budget it had. Every slowest/budget figure is
  0.91 to 1.00, so a budget from the record only moves to where the old one already was.
- It also needs a new margin, which is a new number in a decision path.

**O4. Fix the growth: make each G-GROWN gate fast again.**
- The store names where to look. For f102 and f12 the jumps line up with edits to their own files on 11-10
  (f63d9bed, 1af15c2b). For hunt and f100 the files are unchanged since before the slowdown, so their inputs (the
  estate copy, the vault, `data/`) grew.
- R-CL958-2 §5 found the unbudgeted pool slowed too from 2026-11-20 (median 1.82x).
- Breaks on cost and ownership: each fix is a build in another cluster's gate. No owner is named for f102 (F102),
  f12 (F12), hunt or f100 (F100) in this hand.
- It is also unmeasured: no source in step 2 is read yet on how often a gate can be cut back.

**O5. Take a breached gate out of the release selection until it is cured (an accepted red, CL-474's form).**
- Breaks on S1 and §28.B: a gate taken out tests nothing. An accepted red needs Hussain's ruling for each gate.

**O6. Split by group (the composite):**
- G-ONCE: keep the budget, and re-measure once on a quiet slot. The breach clears if that run finishes inside
  the budget.
- G-SPREAD: keep the budget and route to the gate's owner. f91's growth is CL-832's stated limit. f21's spread is
  contention, which is CL-946's.
- G-GROWN: a cause per gate (O4), with a re-budget (O2) only where the work grew for a reason the owner keeps.
- To break in step 3: it needs owners that do not exist yet. And for G-GROWN, O2 and O4 are still a choice per
  gate.

### 1.4 What step 1 leaves for the later steps

- Step 2 reads the sources on raising a timeout against making the run faster (Eck 2019, Lam 2020, Berndt 2024),
  in full text.
- Step 3 refines O6 and breaks it again.
- One measurement is owed: a solo run of each G-GROWN gate. It tells growth in the gate from load in the lane,
  and turns O2's lower bounds into figures.

**Agreement:** the store and the 984 rule agree that ten budgets no longer hold. They disagree on the cure: the
rule's only instrument is a fresh measurement x3, and the store shows that it breaks on two of the three groups.
