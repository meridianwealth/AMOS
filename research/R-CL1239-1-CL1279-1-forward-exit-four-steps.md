# R-CL1239-1 and R-CL1279-1 — how a forward strategy leaves the book when no test can decide on it. Four steps

**Four-step: step 1 of 4**

F50-PASS-CANNOT-BE-REVOKED (rows CL-1239, CL-1240, CL-1241, CL-1242, CL-1279, CL-1313, CL-1362, CL-1363),
session A10, worktree wt-A10, 2026-12-25. Dispatched from batch B-2026-12-24a (Hussain, 2026-12-24: "so lets
tell the dispatcher group B is done and have a batch of 33 approved?"), RULING-HELD: research by the four steps,
build the recommendation PROVISIONAL. Prior research of this cluster: `research/R-F50-forward-judge.md`
(addendum 662), read first and not redone.

## The two questions

* **R-CL1239-1 (CL-1239).** T-R14's edge check (`adaptive_apex/research/forward_edge_check.py`, `MIN_BLOCKS = 10`,
  `BLOCK_MULT = 3`) reads UNDECIDED and the judge reads UNDECIDED as hold. May an UNDECIDED reading hold
  indefinitely, and if not, what maximum time-to-decision or fallback applies?
* **R-CL1279-1 (CL-1279).** A forward strategy with no F28 profile is NOT ASKABLE on T-R7 and T-R14
  (`forward_judge.py`: *"the spec forbids rebuilding a decision-time record after the fact"*). Which route
  governs it: re-creation through a fresh pass, a profile-free retirement route, or exclusion from the Stage 1
  evidence?
* **What does not change:** the ruled stop-out (R-F50-4), T-R7's dial-crossed demote, ABSENT meaning an
  anytime-valid bound below the registered-cost SESOI (R-F50-3), and the spec's refusal to rebuild a
  decision-time record. CL-162 (a falling score never retires on its own) is not re-opened.

## 1. Step 1 — each option broken alone on the stores

### The measurement

Read-only, `py -3.14 research/cl1239/measure_f50.py C:/dev/AdaptiveApex/Adaptive_Apex_OneClick_Prod
research/cl1239/measure_2026-12-25.json`. Derived from data; stores (sha256, first 16): `data/tester/telemetry.jsonl`
590018e49bd19e5f, `data/forward/lessons.jsonl` 80490b7ec5f12e6c, `data/forward/processed.jsonl` 1ac4a9cb8d36d466,
`data/forward/telemetry.jsonl` f22fbccc766f58bc, `data/loop_state/bg_passes.jsonl` a4759651543b1045.

* 2,903 forward verdict rows: 2,902 `hold`, 1 `demote`. `evidence.edge_check` recorded 217 times: UNDECIDED 217,
  ABSENT 0, PRESENT 0 (CL-1239 read 165 of 165 on 2026-12-09; the count grew, the state did not).
* T-R14 reads NOT ASKABLE on 2,370 of the 2,903 rows (CL-1279: 1,850 of 2,292 on 2026-12-09).
* 34 `hold-premium` pass rows; 0 of them carry `g1_door_values`, `g1_retired_door_values` or `f28` (CL-1362).
* `data/forward/processed.jsonl`: `held: no profile` 794 rows across 42 strategies; `none crossed, score fell`
  155; `bad luck only` 102.
* The decay monitor's REAL lessons: 156 rows, 156 distinct ids, 5 distinct (strategy, cause) conditions
  (CL-1240: 113 ids for 4 on 2026-12-09).
* Period rows 34,972; 10,796 carry `running_score_basis.se`; for 49 of 49 strategies with ten or more periods
  the earliest five periods carry no se, and for 49 of 49 the latest period does (CL-1363's fix must derive the
  early standard error, it cannot read it).
* Forward telemetry 1,053 rows: `regime_edge_faded` False 1,053 of 1,053 (CL-1242); `running_score_fell` True
  488 (46%).

### The options

R-CL1239-1:
* **O1** keep: UNDECIDED holds without limit.
* **O2** truncate with a forced decision (Wald 1947 §3.8): at a horizon, retire if the point estimate is on the
  ABSENT side.
* **O3** truncate with a futility outcome: at a horizon, an UNDECIDED reading becomes FUTILE, "no claim either
  way"; the strategy stops counting as Stage 1 evidence and is owed a re-validation; it is never retired on it.
* **O4** lower the floor (`MIN_BLOCKS` 3).

R-CL1279-1:
* **P1** re-create through a fresh pass that records a profile.
* **P2** a profile-free retirement route.
* **P3** exclusion from the Stage 1 evidence.

### Each option broken

* **O1** breaks on the stores: 217 of 217 UNDECIDED; at S-BG-0238's accrual the 10-block floor is about 410
  calendar days at the median and 6,480 bars at the worst (CL-1239's own measurement). The decay channel never
  fires; a decayed strategy is carried into the evidence for the first GBP 10,000 for as long as it runs.
* **O2** breaks on a settled ruling: R-F50-3 and Lakens' form (R-F50 §2) say ABSENT is a bound below the SESOI,
  never a failure to reject; a forced decision on the point estimate is the returns-only retirement T-R11 forbids.
  And on the simulation of record (R-F50 §3): an exactly-dead edge cannot be told from noise inside 2,000 bars
  (0.010-0.023), so a forced decision at months is a coin.
* **O3** breaks only if the horizon is a new number in a decision path. Hussain's two-month cap
  (addendum 1994, R-CL1137-1: *"i dont wanna wait more than 2 months"*) is his figure for the maturation wait,
  not for T-R14; applying it here is an analogy and is his to confirm. O3 retires nothing: its act is to stop
  counting a strategy as evidence, the fail-closed direction.
* **O4** breaks on the design measurement of record: floor 3 retired a genuine Sharpe-1 edge 4.3% of the time
  over 2,000 bars against 0.0% at 10 (`forward_edge_check.py` provenance, R-F50 §3). It also does not help the 35
  strategies whose frozen rule completed no dev trade: they have no block at all.
* **P1** breaks on a reused holdout unless the fresh pass's held-out window is strictly after the verdict of
  record (addendum 643 (1)). With that restriction it is honest: 34 of 40 are hold passes of 2026-10-29, and the
  hold route's own floor is 30 held bars (`hold_route.judge_hold`), which two months of daily bars clears.
  It needs a re-validation pass the loops do not have today.
* **P2** breaks for the 34 holds: the only profile-free channel, the stop-out, has no creation limit
  (CL-1362) and its re-fit refuses a non-positive mean; the edge check reads "the frozen rule completed no trade
  on its dev bars" for every hold. A profile-free test on the forward P&L itself (CL-1313's sequential test)
  is the one channel that reads a hold, and nothing is built.
* **P3** alone breaks R2's purpose: it hides the strategy from the evidence and never brings it back; a
  strategy whose edge is fine is lost for want of a record.

### Classification

R-CL1239-1 is a ruling (T-R14 rules UNDECIDED -> hold; a horizon is a number in a decision path). R-CL1279-1 is
a ruling (which exit governs). Neither is Sharia, a live order or money: every option above that survives acts
only by REMOVING a strategy from the evidence or from promotion; none places, sizes or retires live capital.
