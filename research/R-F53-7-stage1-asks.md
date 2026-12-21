# R-F53-7 — the seven ruling asks that hold F53-MILESTONE-UNSCORED (hand #7), four steps in one note

Session A1, worktree wt-A1, 2026-12-21. Hand F53-MILESTONE-UNSCORED #7 (batch B-2026-12-18, Hussain
"approved"; handed by the dispatcher at A1's F277 close submit). The claim at build start was REFUSED
because seven rows wait on rulings: CL-1123, CL-1125, CL-1159, CL-1182, CL-1219, CL-1227, CL-1253
(`tools/fold_claim.py claim`, 2026-12-21 ~21:15Z). This note carries the four steps for all seven asks
so the cluster can be built PROVISIONAL (ledger 0766b79b). The asks are named R-CL1123-1, R-CL1125-1,
R-CL1159-1, R-CL1182-1, R-CL1219-1, R-CL1227-1 and R-CL1253-1. None is a Sharia, live-order-or-money or
F203 row: each one changes how a Stage-1 HEALTH measure reads, and none moves an order or capital.

Prior research read first (R2, the record before the ask):
- `research/R-F53-S1-breadth.md` (A10, 2026-11-18) §§2, 7-10: the S1-1 READ RULE, four steps done, the
  recommendation moved from O3 (anytime-valid) to O5 (group-sequential, K = 12 windows). A ledger grep
  for that ask's disposition (Pocock, 2.3371, "S1-1 read") finds NO ruling. CL-1159 is the same
  question seen from the power side, so this note BUILDS ON that study and does not re-run it as new.
- `research/R-F53-cl740-745-746-747.md` §C (A10): S1-1/S1-5/S1-6's provisional choices P1-P5.
- `research/R-CL1262-external-intake-four-steps.md` names CL-1182 only in passing.

## Route (R4), per row

Each claim is the row's own text in vault `05-build/open-items.md`; each was routed through the seven
steps by its auditor, and re-read here at a3675087 (live head) and the live stores.

1. **Cached data first.** Measured below ("Measured on this tree").
2. **The failing thing's own docstring.** `s42_instruments.py` says S1-6 is "the lower bound of S1-1's
   improvement over the better comparator, at the deployed capital" (CL-1122/1182 rest on "deployed");
   `milestone_score.read_stage1_gate` says "M14's definition of done IS the §46 gate verdict, on a
   ground-truth set of >= 300 labelled positives" (CL-1123); `containment.py` says `FLOOR_N = 30` is
   "T-R3's own fill floor" and its result "provisional" until "the ruling that makes containment THE
   gate" (CL-1125).
3. **Provenance and its scope.** The 63-period window is RULED (334496a8) but nothing states the excess
   it was sized to detect (CL-1159, clause (c): a ruled figure explains its existence, not its power).
   T-R8's 0.5 is RULED for the T1 running score (`t1_paper.py` lines 107-112), silent on S1-6 (CL-1182).
   S1-6's £100 is Hussain's statement (513b23c6), scoped "we only pay for eodhd" (CL-1219).
4. **Who consumes.** All seven feed `milestone_score.score` → `HC.milestone.stage_exit` → the Stage-1
   exit verdict.
5. **The store of what happened.** `data/health/s42_asks.jsonl` does not exist (0 asks); the 2026-12-18
   gate run fails; t2 own fills top out at 9.
6. **The ledger.** No disposition for any of the seven, nor for A10's S1-1 read-rule ask.
7. **External research.** Step 2.

Clause (a) is the finding for CL-1182 (T-R8 vs par) and CL-1253 (§46.3 text vs code).

## Differential

- **G-a: the measures are wrong in code** (a bug engineering fixes alone) — true for the 17 mechanical
  rows of this hand, NOT for these seven: each of the seven is a choice between two ruled or rulable
  readings, and the code faithfully implements one of them.
- **G-b: the criteria are under-specified** (the ruling never said which count, which rate, which
  witness, what power) — this is what separates the seven: every one has two defensible readings with
  different verdicts. Evidence: CL-1253's 81.82 vs 66.82; CL-1182's LOW vs LOW/2; CL-1125's 9-of-30 own
  vs 12-of-30 pooled; CL-1159's 0.061 power at IR 1.
- **G-c: Stage 1 is unreachable by construction** — partly true: CL-1123 (§46.7 NOT SATISFIABLE at the
  registered point) is structural, not a reading.

## Gap

What is missing: a RULED reading for seven Stage-1 criteria that currently admit two. What the system
does today in its absence: it scores the reading the code happens to hold, so the Stage-1 exit verdict
silently depends on engineering's choice in seven places, four of them in the direction of NOT_MET
(1123, 1125, 1159, 1227 by absence) and two in the direction of MET (1182 par, 1219 omitted cost).

## Classification

Health-measure criteria. Not money, not a venue order, not the universe, not compliance. Two touch the
architecture (CL-1123 §46.7, CL-1253 §46.3): their recommendations name the §46.3 repair route or the
§51 route and this note does NOT amend the architecture. The figures this note proposes are new numbers
in a HEALTH path, not a decision path that moves capital; each is put to Hussain.

## Pre-mortem

Assume in a month these rulings proved wrong. Why? (1) The power study (CL-1159) used i.i.d. normal
excess and the real book is fat-tailed, so a group-sequential constant calibrated on normal data
leaks false MET. (2) The ask witness (CL-1227) admitted git dates that bound the ask only from below, so
"time to decide" read long and S1-5 read NOT_MET on a reliant owner. (3) T-R8's 0.5 (CL-1182) was
measured by the first pilot at, say, 0.9, and S1-6 had been halving a real improvement. (4) The meter
(CL-1219) counted notional USD the subscription does not charge. Each has a guard in step 3.

## Measured on this tree

Live stores read-only at `C:/dev/AdaptiveApex/Adaptive_Apex_OneClick_Prod`, code at a3675087, 2026-12-21.

- **CL-1123.** `py -3.14 scripts/size_ground_truth_operating_point.py` (exit 0): registered point
  0.40/0.615/10, ceiling at ANY universe size 130.4 / 68.2 / 24.8 effective positives at ICC 0.092 /
  0.176 / 0.484, all FAIL against 300; "across 45 grid points: CONTINGENT 32 REACHABLE 9 UNREACHABLE 4";
  "every REACHABLE point sits at lower = [0.5]". `data/gate/m14_gate_run_2026-12-18.json`: passed
  False, nominal_n 147, effective_n 66.82, reasons "PER-SCENARIO FLOOR: 2 scenario(s) below 60% —
  §46.5 — E2-3, E2-4" and "effective N 66.8 < 80 — §46.2 (planning ICC 0.4)".
- **CL-1125.** `data/tester/t2_status.json` as_of 2026-12-21, 49 strategies: highest OWN n_fills 9
  (S-BG-0239, pooled 11), then 7 (S-BG-10924, pooled 7), 5 (S-BG-7669, pooled 12). Own fill rates from
  `data/tester/t1_state.jsonl` (sum of trades_this_step over first..last dated row): S-BG-0239 9 fills
  in 108 days = 2.54 a month, S-BG-10924 2.42, S-BG-14325 1.79, S-BG-7669 1.57; n = 15 non-hold
  strategies. At 2.54 a month S-BG-0239 reaches 30 own fills in (30-9)/2.54 = 8.3 months (about
  2027-08-30); a projection, not a measurement.
- **CL-1159.** The audit's measurement (row text) stands: excess sd 0.00992 a period over 89 points,
  power 0.061 at IR 1 for one 63-period window. A10's gate (`research/R-F53-S1-gate/
  mc_s11_read_rule_run1_c7f25d02.log`): over 12 windows, O0 as ruled false-passes 0.470-0.480; O5
  group-sequential 0.044-0.053, power 0.389-0.410 at IR 1.
- **CL-1182.** Arithmetic on `s42_instruments.continuation`: LOW scales linearly in the rate, so at
  0.5 the capital clearing GBP 100 a month doubles. No pilot has measured the ratio (CL-1121).
- **CL-1219.** `config/s42_running_cost.yaml`: one row, GBP 100.0, basis "we only pay for eodhd". The
  audit's census (row text, 2026-12-02..09): 29,505 agent calls, 98.5% on claude-opus-5-5; the phone
  tier's notional USD 24.61. No store records the subscription's invoice figure.
- **CL-1227.** `milestone_score.s42_decisions` on the live root at run_on 2026-12-21: 214 decisions,
  84 inside window 1 (decided 2026-11-17 onward): rulings ACCEPT 32 / UNREAD 40 / CHANGE 1, capital
  ACCEPT 5 / UNREAD 2, adoption UNREAD 4. Timed asks: 0 (`s42_asks.jsonl` absent). A git-witnessed
  bound exists for 60 of the 84: the first commit that ADDED a `research/R-CL<n>-*.md` note for the
  decided row. Decided-minus-note-added lag, days: median 0; 3 negative (-10, -10, -1: the note was
  written after the decision), 7 of 60 above 2 (13, 13, 14, 14, 16, 41, 45, 58).
- **CL-1253.** 147 / 2.2 = 66.82; 180 / 2.2 = 81.82; 176 / 2.2 = 80.00 (python). The gate passes
  `base.nominal_n` (147, the scored count) at `apex_gate.py:159-160`.

**Four-step: step 1 of 4**

## 1. Step 1 — break every option alone, on our stores

### 1.1 R-CL1123-1 — measure 4's route through §46.7

- **O1 keep (UNMEASURED until a ground truth exists).** Breaks: the store shows no ground truth can
  exist at the registered point at ANY universe size (ceiling 130.4 < 300 at the best ICC), so
  UNMEASURED is permanent and Stage 1 can never exit. The reading's detail says "has no store", which
  hides that the store is unbuildable.
- **O2 register a REACHABLE operating point.** Breaks: all 9 REACHABLE points sit at lower 0.5, which
  addendum 37 called "stopped being a breadth thrust in any meaningful sense"; it changes the detector
  to reach the floor, the act §46.7 forbids in spirit (choose the point for its countability).
- **O3 a different ground-truth source** (labelled positives not from S023: pooled events of another
  detector, or planted positives). Breaks: planted positives measure recall against what we planted
  (circular, the gate already runs in SIMULATION mode); another detector's events are not this
  detector's ground truth. No store holds such a set today.
- **O4 contract: measure 4 is the §46 gate verdict alone**, with the ground-truth/recall clause moved
  to R-001's edge validation (Stage 2), by the §51 route. Breaks: drops a §46.7 requirement M14 names;
  re-opens addendum 41 (the effective-count ruling) only by scope, not by figure. On the store: measure
  4 would read NOT_MET today on the 2026-12-18 run (gate fails §46.5 and §46.2), so it does not turn
  green by the change.

### 1.2 R-CL1125-1 — which floor binds measure 3

- **O1 own-fill floor (containment `FLOOR_N = 30`, as the T2 gate runs).** Breaks: at the measured
  best rate (2.54 a month) the earliest strategy reaches 30 about 2027-08; buy-and-hold legs (one fill)
  never do (V-605). Pooling, which T-R12 ruled, buys nothing at the gate.
- **O2 pooled floor (T-R3 pooled per T-R12, as the scorer's text reads).** Breaks: the scorer still
  requires a PROMOTED state, which only the T2 gate (own floor) grants, so O2 changes the distance line
  and not the verdict unless containment itself pools; containment pooling is a gate change (§46.3/§51
  not engaged, but T-R3/T-R12's own owner is).
- **O3 report both, own binding** (no criterion change; the distance names the binding count).
  Breaks: none on the verdict; it only makes the wait honest. It leaves the owner question (is the
  provisional containment floor THE exit requirement) unanswered.

### 1.3 R-CL1159-1 — S1-1's power

- **O0 as ruled (one window, lower 95% > 0, read every window).** Breaks: power 0.061 at IR 1 per
  window; read repeatedly it false-passes 0.47 over 12 windows (A10's gate) — weak AND leaky.
- **O1 one look at a fixed end (window K).** Breaks: power 0.52-0.55 at IR 1 at year 3, but no MET
  before then.
- **O3 anytime-valid boundary.** Breaks: false pass 0.006-0.009, power 0.14-0.15 at IR 1 by window 12.
- **O5 group-sequential, K = 12, Pocock constant 2.3371.** Breaks: false pass 0.044-0.053, power
  0.39-0.41 at IR 1; K must be fixed; normal-model calibration.
- **O6 lengthen the window (126 or 252 periods), one look each.** Breaks: power at IR 1 rises with
  sqrt(n) (analytic, Phi(0.0523 x sqrt(n) - 1.96) at IR 1 over 365 periods a year: 0.061 at 63,
  0.085 at 126, 0.129 at 252), still low, and the
  first reading moves to mid-2027 or later; repeated reads still leak.

### 1.4 R-CL1182-1 — the paper-to-live rate in S1-6

- **O1 par (as built).** Breaks: contradicts T-R8, the one ruled rate for a paper pound; the more
  favourable owner wins by default (clause (a)).
- **O2 T-R8's 0.5 until a pilot measures it**, read through `exchange_rate_wire` (the rate's owner),
  so a measured ratio replaces it without touching S1-6. Breaks: halves LOW; doubles the capital that
  clears GBP 100; if the true ratio is near 1 it understates.
- **O3 S1-6 UNMEASURED until a pilot measures the ratio.** Breaks: S1-6 cannot read MET before a live
  pilot, which ties a Stage-1 exit measure to a Stage-2 act.

### 1.5 R-CL1219-1 — what S1-6's running cost includes

- **O1 keep GBP 100 (EODHD only), his statement.** Breaks: the store shows the estate is run by about
  15 concurrent agent sessions; a continuation test that omits the cost of running the estate can read
  MET while the estate costs more than it earns.
- **O2 add the agent subscription at its INVOICE figure** (a dated row in `config/s42_running_cost.yaml`,
  his figure). Breaks: the figure is his fact; no store holds it.
- **O3 add a METERED notional compute cost** (tokens x list price). Breaks: a subscription is not
  billed per token; the notional USD overstates by an unknown factor (the phone tier's cost_usd is "the
  CLI's notional price, not an invoice", row text).

### 1.6 R-CL1227-1 — asks before the first recording

- **O1 back-filled asks count as written.** Breaks: an ask written today with a past date is
  indistinguishable from a contemporaneous one; known-at discipline (§25) is broken.
- **O2 window 1 is UNMEASURED for S1-5.** Breaks: moves the earliest Stage-1 exit to the end of window
  2 (about 2027-03 on the row's projection) though 60 of 84 decisions carry git evidence of when the
  ask existed.
- **O3 git-witnessed bound only.** An ask's date is the first commit that carried it (its four-step
  note added); that bounds the ask from BELOW, so time-to-decide is over-stated, a bias toward NOT_MET.
  Breaks: 3 of 60 notes post-date their decision (lag negative: no bound, drop them); 24 of 84 have no
  note; median measured lag 0 days, so the bias is not large on this store.

### 1.7 R-CL1253-1 — which count §46.3's effective N reads

- **O1 the scored count (as the code, X07 and §46.5 read it).** Breaks: 147/2.2 = 66.82 fails today;
  §46.3's own sentence says the opposite.
- **O2 the registered size (as §46.3's sentence reads).** Breaks: coverage would count scenarios that
  were never scored (33 unscored, CL-1172); the floor would pass on scenarios with no result, which is
  what an effective-N floor exists to prevent. And 46.2 says 176, 46.3 says 180: the "registered size"
  is not even one number.
- **O3 report both, gate on scored.** Same verdict as O1; the second figure explains the gap.
