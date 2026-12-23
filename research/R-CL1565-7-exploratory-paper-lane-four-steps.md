# R-CL1565-7 — an exploratory paper lane: which candidates enter, what bar replaces the luck correction, what capital, what label, and how anything ever crosses to the live gates (F04 / CL-1565, ledger addendum 1958 part 2; session A11, 2026-12-23)

**Four-step: step 1 of 4**

The question. Hussain, 2026-12-23 (ledger addendum 1958), verbatim: *"we are at a
stage where we have now built a powerful machine and need to find the right
balance between being too strict and lenient. we have been strict throughout im
happy to over look the luck problem because worst coms worst a strategy wouldt
perform well on paper its not costing me real money still but atleast we're
trying different things"*. The addendum carries it as a direction whose exact
terms are NOT read from those words alone: *"which candidates enter, what bar
replaces the luck correction there, the lane's paper capital (none, or notional),
how its results are labelled so that no lane result is ever read as edge, and how
a lane strategy would ever cross to the ruled live gates, which stay unchanged.
Until he rules that formulation, candidates reach paper by the existing gates."*
This note formulates it and puts it to him. Nothing is built before his ruling.

## 1. Step 1 — each option broken ALONE on our stores

Measured on the live stores, 2026-12-23, read-only. Derived from data:
`data/loop_state/bg_failures.jsonl` (7,163 rows; 6,993 carry a KC4 p),
`bg_passes.jsonl` (57), `bg_pending.jsonl` (2), `data/tester/registry.jsonl` (49),
`data/tester/t1_state.jsonl` (49 distinct strategies). Script
`research/data/R-CL1565-lane/measure_step1.py`, output
`research/data/R-CL1565-lane/step1_counts_2026-12-23.json`. The route to paper
was read in code (2026-12-23 at 176cdb49a): creation gate, cell gate, screen,
spawn, holdout discipline, `judge_survivor` (G1 doors, then `judge()`, then KC4's
SPA over the cell's grid, `final = state == "PASSED" and kc4`, cross-rule KC4 may
only lower it), then the week's BHY (`research/batch_control.py`), then T1 intake
(`testing/intake.py` `verify` + `admit`, `scripts/loop_tester.py` `intake_sweep`).

**What the store says the "luck problem" is, before any option.**
- Of 6,993 judged rows, **22 pass every G1 door**; **18 of those fail KC4**. So
  removing the multiple-testing corrections alone (KC4's SPA, cross-rule KC4,
  BHY) adds about **18 candidates over the four months** the store covers
  (judged rows by month: Aug 380, Sep 4,521, Oct 672, Nov 1,216, Dec 146).
- **The binding bar is a G1 door, not the luck correction.** 2,088 rows have
  KC4 p ≤ 0.10; the doors they fail: sample_sufficiency 1,878, kc3_fragility
  1,705, kc1_risk_gate 1,403, kc2_return_floor 1,282, cost_speed_limit 524,
  parameter_plateau 123. **170 fail exactly one door, and it is
  sample_sufficiency** (23 only kc3, 9 only cost).
- sample_sufficiency is MinTRL at 95%, which the code says *"is identically
  p <= 0.05 at the door's 95%"* (`research/batch_control.py:106`): a
  SINGLE-test significance bar, not a multiple-testing correction. Among rows
  with p ≤ 0.10 that carry its values, observations / threshold has median
  **0.25** (quartiles 0.06, 0.25, 0.58; n 902): most would need about four times
  their data.
- **No paper result today carries an "edge" field** (`research/forward_judge.py`:
  T-R11 *"does NOT re-verify edge"*). T1 paper capital is normalised, not money
  (`testing/t1_paper.py:454` equity starts at 1.0; `scripts/t1_paper_run.py:609`
  `capacity_signal="paper size: none"`).
- **The T2 promotion gate's checks are execution checks, not edge checks**
  (`testing/promotion_judge.py` `t2_promotion_gate`: parity streak, shortfall
  containment, pooled shortfall CI, live route, measured delay, horizon, measured
  spread, first-tradable re-check). The pilot (`data/tester/t2_envelope_v1.json`,
  GBP 25) needs Sharia authority (`t2_live_gate.require_authority`) but no edge
  bound; G6-2's bound applies only above the pilot (`require_g62_for_scale`).
- **Two precedents exist.** CL-520's T1 re-entry (`testing/reentry.py`): a FAILED
  row enters paper through its OWN admission record, its registry status is
  `"reentered (verdict of record FAILED, CL-520)"`, *"never 'passed'"*, so
  *"every reader that asks 'did this pass creation?' still hears no"* — scoped by
  ruling to delay-bound failures only. And `research/sesoi.py`'s EXPLORATORY /
  CONFIRMATORY label, which *"gates nothing … nothing here reads the label"*,
  with a recorded, unresolved owner contradiction: §18 says an exploratory result
  *"cannot promote an edge through section 19"*, and every single-instrument
  strategy is exploratory at the SESOI.

**Q1, which candidates enter.**

- **E0, no lane (today).** BREAKS: nothing new is tried on paper; the direction
  is not met. Measured cost of strictness: 2,088 rows with p ≤ 0.10 never reach
  paper, though 1,878 of them stop at a single-test door, not at the luck
  correction.
- **E1, drop the multiple-testing corrections only** (KC4 SPA, cross-rule KC4,
  BHY); every G1 door, including MinTRL, still applies. BREAKS: (a) it admits
  about 18 rows in four months — the direction's "trying different things" is
  barely moved, because the correction was not the binding bar; (b) it reads the
  words literally and misses their purpose.
- **E2, E1 plus a liberal single-test bar** in place of MinTRL's 95% (for
  example KC4 p ≤ 0.10 with every other G1 door kept). BREAKS: (a) **a new number
  in a decision path** (step 6): the level is Hussain's; (b) on the store it
  admits up to about 170 rows (the p ≤ 0.10 rows whose only failed door is
  sample_sufficiency) — eight times E1 and about 3.5 times today's 49-strategy
  paper book; (c) kc3_fragility and kc1 stay, so it is not "everything".
- **E3, every judged row with completed round trips.** BREAKS: (a) thousands of
  strategies (6,993 judged rows), against a 49-strategy paper book whose state is
  already 6.6 MB — compute on an overloaded machine, the cost he was told of;
  (b) a lane that admits everything carries no information about which ideas are
  worth paper time; (c) the trial count of whatever crosses later becomes the
  whole book.
- **E4, E2 restricted to NEW technique families** (the mined rules and RL agents
  of addendum 1958 part 1, and any family the creation loop does not yet run).
  BREAKS: (a) "different things" may also mean existing families on new
  instruments, which E4 excludes; (b) it needs a per-family entry flag the
  creation loop does not carry today (`family_scope.py` holds per-theme family
  sets, not lane membership).

**Q2, what bar replaces the luck correction in the lane.**

- **B0, no bar at all.** BREAKS: identical to E3's breaks.
- **B1, uncorrected one-sided t ≥ 1.645 on the candidate's own development
  record** (the reading simulations 6 and 7 report as `EXPLORATORY — NOT EDGE`).
  BREAKS: a new number (step 6); and on a search of 2,170 rules about 5% of noise
  rules clear it by construction.
- **B2, KC4 p ≤ a liberal level** (0.10 or 0.20) — the judge's own statistic,
  loosened. BREAKS: a new number; but it keeps the SEARCH in the statistic (the
  grid stays in the pool), so it is looser without forgetting what was tried.
- **B3, a capacity cap**: at most N lane strategies at once, ranked by the
  judge's own g2 score (which *"gated nothing"*, `research/judge.py:669`).
  BREAKS: a new number (N); ranking by g2 makes g2 gate something for the first
  time — a change to a ruled role (addendum 621), so it needs his word.

**Q3, the lane's paper capital.**

- **C1, none: normalised equity, exactly as T1 today** (`paper size: none`).
  BREAKS: nothing new found; lane and T1 results are both unitless, so the
  label (Q4) is the only thing that separates them.
- **C2, a notional GBP figure.** BREAKS: a new number with no consumer (nothing
  sizes at T1; `evidence_sizing` feeds only T2's budget and G6-2), so it would be
  a figure read as meaning something it does not.

**Q4, how lane results are labelled so no lane result is read as edge.**

- **L1, reuse CL-520's pattern**: an own admission record, a registry status
  that is never "passed" (for example `"exploratory lane (verdict of record
  FAILED)"`), the verdict of record untouched. BREAKS: every reader that counts
  T1 strategies, telemetry or forward stage events must be checked to honour the
  status; CL-520 did this for the readers of its time, and readers added since
  must be re-read (the census is step 4's to run).
- **L2, write lane rows into the passes ledger with a flag.** BREAKS: every
  reader that asks "did this pass creation?" hears yes unless it is changed;
  BHY's m, the creation score, the cross-rule pool and the forward judge all
  read that ledger. This is the defect L1 exists to avoid.
- **L3, wire `sesoi.py`'s EXPLORATORY label.** BREAKS: the label is per-strategy
  power, a different quantity, and wiring §18's "cannot promote" clause is the
  recorded architecture question (§51's route); using it here would resolve that
  contradiction by the back door.

**Q5, how a lane strategy would ever cross to the live gates.**

- **X1, never: the lane is information only.** BREAKS: a lane strategy that
  truly has edge can never be traded; the lane then only re-ranks ideas.
- **X2, cross only by passing the UNCHANGED creation gates again on data dated
  after its lane entry** (its forward paper record as a fresh sample), with the
  luck correction counting every lane strategy forwarded. BREAKS: (a) slow —
  MinTRL already needs about four times the data at the median (above), so a
  crossing takes years at plausible Sharpe; (b) a re-judgement route is new code
  in a decision path (the judge's inputs change from a development span to a
  forward record), so it is his to rule and §43's to check.
- **X3, cross through T2's existing gates on the forward record alone.**
  BREAKS, load-bearing: T2's gates check execution, not edge; the GBP 25 pilot
  needs Sharia authority but no edge bound. A lane strategy would reach live money
  without ever passing a luck control — exactly what the addendum says must not
  change. **X3 is ruled out by the addendum's own terms.**

Steps 2 to 4 follow in their own commits. **Step 3 comes in its own commit,
before the step-4 pre-registration.**
