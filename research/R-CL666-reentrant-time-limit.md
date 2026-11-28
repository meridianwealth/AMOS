# R-CL666 — a time limit on a CL-520 T1 re-entrant: stations 1 to 3, the premise, and the pre-registered run

F162-REENTRANT-TIME-LIMIT, row CL-666. Session A3, worktree wt-A3, 2026-11-13.
Dispatched "RESEARCH ONLY to station 3 (held by the build order, not by a
ruling)"; the claim at build start (`tools/fold_claim.py`, b7222fc34) granted
without a wait. Nothing is built. The figure this row asks for is a NEW NUMBER
in a decision path (FIX_DRILL step 6), so it is parked for Hussain whatever the
run says; this note is the research and the run his ruling (4) asked for.

Gate: `scripts/mc_cl666_reentrant_horizon.py`, pre-registered in its docstring
before the first run, importing `scripts/mc_cl520_t1_reentry.py`'s world
unchanged. Record: `artifacts/mc_cl666_reentrant_horizon/trial1_2026-11-13.json`.
One trial, no amendments. Seeds 666, 520, 20261113 (fresh).

## Route (R4)

The claim: *a re-entrant has no exit horizon*. File and quote:
`adaptive_apex/testing/reentry.py` `intake` admits a re-entrant with
`REENTRY_STATUS` and nothing else; `forward_judge.py` retires one only "under
the R-CL-16" stop-out and T-R14's ABSENT, like any holder. Answered at step 6,
the ledger: the note under addendum 1148, item (4), *"a time limit for a
re-entrant that never reaches T2 is owed its own pre-registered run before it
is built"*. The absence is ruled and declared; it is not a defect claim.

## Station 1 — re-verify (measured on the live stores 2026-11-13, read-only)

| Figure in the row | Then (A6, 2026-11-11) | Today | How measured |
|---|---|---|---|
| re-entrants in T1 | none | none: `data/loop_state/bg_t1_reentry.jsonl` does not exist | `ls` on the live tree |
| T1 book | 49 | 49 rows, 49 ids, all `scorecard_status` "passed" | `data/tester/registry.jsonl` |
| rows re-entry could admit | 16 to 17 | **59** (53 ibkr, 6 kraken; 8h 23, 4h 21, 1h 10, 15m 5), every one failed FIRST and priced on the A_PRIORI bound, none in the passes ledger | `rejudge_bound.targets`' own tests (`fc.priced_under_bound`, `basis_kind` A_PRIORI) over first rows of `bg_failures.jsonl` |
| accrual | not measured | **18, 22, 19** bound-priced failures on 2026-11-11, -12, -13 (`record.t_start`); none before the 11th | same store |

Outcome: **LIVE, and RESTATED in one respect.** The "16" was day one's count of
a population that grows by about 20 rows a day until a venue's delay figure
lands, after which new rows are priced on the derived figure and are never
re-entered (`rejudge_bound.targets`: "a derived-priced FAIL is never
re-entered"). The re-entry population is therefore 20 x (days until the
figure), not 16.

## Station 2 — cluster

One row, one owner pair (`reentry.py`, `forward_judge.py`), the gate file the
run extends. The intake's two declined proposals (F118, F50) stand. One
addition: the run below shows the mechanism the row names (a horizon) cannot
carry the capacity cost alone. A population bound would sit in
`rejudge_bound.py`/`reentry.py` (which rows are admitted), still this cluster's
files, so no re-clustering is proposed.

## Station 3 — rank

Not on the money path: T1 is paper, and T2 and live are gated elsewhere. Frees
no register row (`tools/register_order.py --freed` names none). **Undetectable
by the health estate:** the one health reader that knows a re-entrant,
`health/monitors.py` `c33`, checks only that its authority is its own admission
record. No question reads how long a holder sits in T1 or the size of the T1
book. By station 3's a-priori rule that is **tier 2, not the tier 3 it was
filed at.** The re-tier is engineering (as F110's and F117's were) and is
proposed for the fold, not applied here.

## 4. The premise: what stops the clock (Differential)

**Two candidate gaps, and the evidence that separates them.**

- **(G-a) The clock stops at T2, as the ruling's words say.** The shipped T1→T2
  gate is `promotion_judge.judge_promotion`: promote on `full_gate_met and
  precision.met`, whose conditions are parity, trade count, cost containment,
  the T-R3 cost-CI, a live route and a measured delay. Its docstring says
  *"No returns anywhere (T-R11)"*. A clock that stops at T2 times EXECUTION
  readiness. A lucky null reaches T2 as fast as a real edge on the same venue
  and family, so this limit does not separate them. It would retire slow
  traders, not dead edges.
- **(G-b) The clock stops on forward EDGE evidence.** The forward edge
  question in this estate is ARCH-06 §43 G6-2, at the live-slot allocator:
  `testing/scheduler.py` `eligibility_from_evidence`, *"edge is the lower 95%
  bound on realised NET Sharpe"*. The parent gate's "T2-eligible" proxy
  (*"forward t at or above STOP_Z at n >= 252"*) is an edge test, so the
  504-bar rationale in R-CL520 §4(c) was computed for G-b while worded as G-a.

**R4 clause (a):** the ruling's word "T2" and the run it rests on measure two
different events. That contradiction is the finding, and it is Hussain's to
resolve. This run measures G-b, the reading under which a time limit could
separate real edges from nulls at all.

## Gap (R3)

Missing: any rule that ends a re-entrant's forward paper when, after a stated
horizon, it has neither been retired nor shown forward edge. Today a
re-entrant stays in T1 until R-CL-16's stop-out or T-R14's ABSENT retires it,
which the parent run measured at about 2% of re-entered nulls in three years.

## Classification

A new number in a decision path (the horizon, and K1's 0.80 floor). **STOP:
parked for the sitting** (FIX_DRILL step 6). The premise (G-a or G-b) is also
his.

## Pre-mortem

Assume a horizon was adopted and failed within a month. Why?
- It was set on the parent's 756-bar window, and it cut real edges that needed
  ten years to confirm. **This run says that is what 504 does:** it keeps 38 to
  44% of eventual confirmations.
- It was counted to T2 (G-a) and retired nothing that mattered.
- It bounded duration while the population was the cost. A 90-day wait for a
  venue figure re-admits up to 136 rows at once.

## Research, graded

| Grade | Source | Finding used |
|---|---|---|
| A | Bailey & López de Prado 2012, "The Sharpe Ratio Efficient Frontier", *J. Risk* 15(2) — minimum track record length | the bars needed to confirm SR > 0 at z: n ≈ (z / SR)² for normal returns. At the re-entrants' edges (annual SR 0.56 to 0.90, the parent's t_new 2.5 to 4.0 over 5,000 bars) that is **2,085 to 5,337 daily bars, 8 to 21 years** (computed this session). |
| A | Wald 1947, *Sequential Analysis*; Armitage, McPherson & Rowe 1969, "Repeated significance tests on accumulating data", *JRSS A* 132 — **arguing the other way** | truncating a sequential test is standard, and costs little power when the truncation point is at the planned sample size. That holds here only for a horizon near the minimum track record length, about 15 years, which bounds nothing that matters for capacity. |
| A | Howard, Ramdas, McAuliffe & Sekhon 2021 | the ABSENT proxy, unchanged from the parent |
| B | `promotion_judge.py`, `scheduler.py`, `forward_judge.py` (our own code's ruled text) | what T2 and G6-2 each ask |

## Reconciliation

- **Code:** T2 asks no edge question (T-R11), and G6-2 asks it at the
  allocator.
- **Vault and ledger:** the ruling names T2. R-CL520 §4(c) offers 504 bars,
  because by then real re-entrants "have mostly done so".
- **Research:** edges of this size need 8 to 21 years to confirm.

Why they disagree:
- The ruling's wording rests on the parent's proxy, which was an edge test
  labelled T2 (an assumption).
- The 504-bar figure was read off a 756-bar window, which cannot show what
  happens after 756 bars.

## Measurement on our stores

Station 1's table: 59 eligible rows today, accruing about 20 a day, a T1 book
of 49, no re-entrant yet. Derived from data, `bg_failures.jsonl` and
`data/tester/registry.jsonl`, read 2026-11-13.

## Simulation (pre-registered; gate GREEN on K4, every seed)

**K1, real kept** (point estimate and Wilson lower bound, seed 666; the other
seeds agree):

| Horizon (bars) | Real confirmations kept | Meets K1 (lower ≥ 0.80)? |
|---|---|---|
| 252 | 0.08 to 0.13 | no |
| 378 | 0.19 to 0.30 | no |
| 504 | 0.34 to 0.44 | no |
| 756 | 0.54 to 0.64 | no |
| 1008 | 0.77 to 0.85 point; lower bound 0.66 to 0.80 | no |

Only 29 to 36% of real re-entrants confirm within five years at all.

**K2, capacity** (unconfirmed re-entrants at 12 months, D = 90 days of accrual
at 20 rows a day; no limit):

| Base rate | Slots at 12 months |
|---|---|
| 10% | 123 to 136 |
| 1% | 17 to 31 |
| 0.1% | 6.5 to 20 |

Every base rate exceeds the 4.9-slot bar. The bar is the parent's C3: 10% of
the 49-row book.
- A limit at or under 504 bars meets K2 at 24 months only by removing every
  unconfirmed row. Most of those are real edges that would confirm later.
- At D = 30 the slots are still 2.2 to 45.

**K3, null clean-up:** without a limit, 97 to 98% of re-entered nulls are
still in T1 at 24 months. A limit at or under 504 bars removes all of them.

**Zero-drag sensitivity:** the same verdict.

**Pre-registered rule applied:** no horizon meets K1 and K2 together. The
recommendation is therefore **NO TIME LIMIT as the capacity control.** It is
the POPULATION, not the horizon, that must be bounded.

**Limitation, stated:** the forward proxy is the parent's, in daily bars with
r ~ N(mu, 1). The eligible rows are intraday cells (15m to 8h), which
accumulate more forward observations per calendar day. The parent's edge is
per daily bar, so the calendar time to confirm may be shorter than the bar
counts say. The ratio K1 measures, kept over ever-confirmed, is unchanged by
the bar's length. The CAPACITY in calendar months is not.

## Break-test before adopting (the seven)

- **Reused holdout:** none; the run reads no stored judgement.
- **Hindsight labels:** none. The horizons, K1 and K2 were fixed in the
  docstring before the run.
- **Small N per cell:** at b = 0.1% the real re-entrants are 37 to 114 per 30
  reps. K1's CIs are reported, and they are wide there.
- **Uncounted trials:** one trial. This run is also the first test of the
  20-a-day accrual, and the parent's C3 now fails against it.
- **Cost differences:** the drag is the parent's, with a zero-drag
  sensitivity.
- **Settled ruling re-opened:** it does not re-open (3), re-entry itself.
  It does put to Hussain:
  - the meaning of "T2" in (4);
  - whether the parent's C3, "holds at 16 rows", still governs at 20 rows a
    day.
- **Existing module duplicated:** none. No T1 capacity limit is declared
  anywhere (the parent's note, re-checked: `capability_inventory --check`
  "time limit", "max_forward", "forward bars").

**Agreement:**
- The literature (minimum track record length) and the simulation agree. A
  re-entered real edge needs 8 to 21 years of daily bars to confirm, so any
  horizon short enough to relieve capacity removes most real edges. The 504-bar
  candidate keeps under half of them.
- They disagree with the ruled record in two places:
  - R-CL520 §4(c)'s "real re-entrants that will ever reach T2 have mostly done
    so" by 504 bars;
  - the parent's C3 "holds", which was scaled to 16 rows of a population
    growing by 20 a day.
- The reconciled picture: the horizon is the wrong lever. Capacity has to be
  bounded where rows are admitted. The options are:
  - a cap on concurrent re-entrants;
  - admitting the strongest re-checks first, up to a slot budget;
  - a shorter wait for the venue's delay figure.

  Whatever is chosen is a new number, owed its own pre-registered run.

## For Hussain, via amos-assistant (not resolved here)

1. **What does (4)'s "reaches T2" mean?** T2 as shipped (execution readiness,
   which cannot separate lucky from real), or forward edge evidence (G6-2)?
   Recommendation: G6-2, if a limit is wanted at all.
2. **Should the time limit be dropped as the capacity control?** No horizon
   from 252 to 1008 bars keeps 80% of real edges while holding 4.9 slots.
   Recommendation: drop it, and bound the admitted population instead, with a
   cap or rank, as a new pre-registered run.
3. **The parent's C3 no longer holds at the measured accrual** of about 20 rows
   a day. Re-entry is not live today: no venue has a delay figure, and no
   re-entrant exists. Recommendation: hold re-entry's admission until (2) is
   settled. Nothing needs stopping now.

## 6. Asks 2 and 3 sent back (2026-11-13): the constraint named, measured, and the control re-derived

*Dated addition, 2026-11-13, same day (session A3).* Hussain, via amos-assistant:
- **Ask 1 is RULED (1)** (ledger d11fdeb3): a re-entrant's clock stops on
  forward edge evidence, G6-2.
- **Asks 2 and 3 were sent back**, the premise unchecked. Paper trading
  declares no capacity limit, and the 4.9-slot bar in section 5's K2 was
  CL-520's own C3, enforced by nothing and with no stated source. **Section
  5's K2 is therefore withdrawn as a criterion.** Its slot counts stand only as
  counts of how many re-entrants could sit in T1.

**Which constraint a crowded T1 imposes, measured:**
- **Compute and data: not binding** (measured on the live stores 2026-11-13):
  - `data/tester/loop_progress.jsonl`: the T1 paper run takes a median 11.0 s
    and at most 14.8 s per hourly cycle for 49 strategies (23 cycles on
    2026-11-12), about 0.22 s per strategy.
  - `data/tester/telemetry.jsonl`: grows about 0.23 MB a day for 47 ids, about
    5 KB per strategy per day.
  - 136 extra re-entrants (section 5's worst count) would add about 30 s a cycle
    and 0.7 MB a day.
- **Readability:** not measurable; judgement only.
- **False confirmation at G6-2: binding, and it is THE constraint.**
  - `testing/evidence_sizing.py` `_evidence_sizing` computes `edge_lower_95 =
    m - Z_95 * se`, with `Z_95 = 1.959963984540054`: a FIXED-SAMPLE bound.
  - `testing/scheduler.py` `allocate` re-asks it through
    `eligibility_from_evidence` at every measured trigger, on all forward
    returns as n grows.
  - ARCH-06 §43 G6-2 says the bound is taken "over a **pre-registered**
    window". The code departs from §43 here; under G1 the code changes.
  - `allocate` has no production caller today (its docstring: "the future
    production caller"; only `health/stage_plants.py` calls it). The defect is
    not on the money path yet. It will be the day the allocator is wired.

**Gate:** `scripts/mc_cl666_g62_false_confirmation.py`, pre-registered in its
docstring. Two counted trials:
- **Trial 1** (`artifacts/mc_cl666_reentrant_horizon/g62_trial1_2026-11-13.json`,
  10 reps) is **RED**. Q2 failed on small N per cell: 269 to 329 nulls in the
  b = 10% cells, with A1's point estimates 0.1 to 0.9%.
- **Trial 2** (`g62_trial2_2026-11-13.json`, 40 reps, adding A2 = §43's single
  look at a pre-registered window) was pre-registered before its run and is
  **GREEN**.
- The single-look control held: 510 of 20,000 hits, Wilson 0.0234 to 0.0278
  against 0.025.

**Trial 2, per-null rates within 60 months, three seeds x nine cells:**

| Arm | Nulls falsely confirmed (drag 0.25) | Nulls falsely confirmed (zero drag) | Real re-entrants confirmed |
|---|---|---|---|
| A0 shipped, fixed bound re-asked daily | 12.3 to 15.9% | 20.1 to 24.0% | 61 to 70% |
| A1 anytime-valid, normal mixture, one-sided 0.025 | 0 to 0.28% (upper ≤ 0.0081) | 0.30 to 0.74% (upper ≤ 0.0144) | 11 to 17% |
| A2, one look at W = 504 | 0.7 to 1.6% | 1.8 to 3.2% | 14 to 24% |
| A2, one look at W = 1260 | 0.2 to 1.1% | 1.5 to 3.1% | 36 to 45% |

**What the trial decides:**
- **Q1 holds:** false confirmation is the constraint.
- **Q2 holds for A1 only.**
- **A2's failure is the criterion's strictness, not leakage.** A2 fails Q2 at
  zero drag alone. A single look at a fixed window sits AT 2.5% when the true
  mean is exactly zero, so its Wilson upper bound cannot be held under 0.025.
- **The rule, applied as registered:** A1 for re-entrants, with no cap and no
  horizon.

**Q4, counted on the book:** per 1,800 re-checked rows (90 days of accrual), at
60 months.

| Arm | False confirmations | Real confirmations |
|---|---|---|
| A0 | 0.65 to 4.4 | 0.75 to 81 |
| A1 | 0 to 0.11 | 0.14 to 17 |
| A2, W = 1260 | 0.01 to 0.56 | 0.45 to 49 |

**Agreement:**
- The literature (Armitage, McPherson & Rowe 1969; Howard et al. 2021, both A)
  and the simulation agree. A fixed bound re-asked as n grows over-confirms
  nulls about six to nine times the nominal 2.5%, and an anytime-valid bound
  or a single pre-registered look restores it.
- **Where they disagree with the code:** §43's "pre-registered window" against
  the shipped re-asked bound.
- **What the control costs:** fewer real confirmations within five years. A1
  keeps about a fifth of the shipped arm's; the §43 single look at five years
  keeps about three fifths, at nominal error.

**The constraint is not specific to re-entrants.** Every forward holder is
asked the same re-asked bound. That is logged as its own fault through the
door, not built here.

## 7. CL-704 break-tested on the real path, all holders (2026-11-13, session A3)

*Dated addition, 2026-11-13 (session A3, F178-G62-REPEATED-LOOK).* Section 6's
trial modelled the shipped arm; this leg drives the shipped functions.
Script: `scripts/bt_cl704_real_path.py`, run from the repo root, seeds 704 and
20261113. Each seed has 4,000 fresh nulls per distribution, zero drag,
H = 1,260 daily bars, and eligibility asked every bar from n = 2.

**Leg 1, the real code against the MC arithmetic.** `_evidence_sizing` then
`eligibility_from_evidence`, every bar to 300, six paths per seed: **0
disagreements** with the vectorised `mean - Z_95 * sd / sqrt(n) > 0`. The MC's
A0 is the code.

**Leg 1 also found a second gap the MC did not model.** The MC gated A0 on the
30-observation floor. The code does not:
- `scheduler.py` `eligibility_from_evidence` refuses only `status ==
  "NO_EVIDENCE"` and a non-positive `edge_lower_95`.
- `evidence_sizing.py` `_evidence_sizing` writes `edge_lower_95` on an
  `UNSIZED_BELOW_FLOOR` block ("below the ruled {floor}-observation floor ...
  unsized, keeps earning at T1").
- So a below-floor block with a positive bound is ELIGIBLE for a slot it is
  sized zero for. Seen on 27 and 1 bars of the six sample paths.
- Its one plant, `health/stage_plants.py:310`, carries `edge_lower_95: -0.2`,
  so it never tests the positive case.

**Leg 2, per-null false confirmation within 60 months, all holders (Wilson 95%):**

| Arm | normal, seed 704 / 20261113 | t(3), seed 704 / 20261113 |
|---|---|---|
| A0 shipped (no floor gate) | 40.1% / 40.1% | 38.3% / 37.2% |
| A0 with the floor (section 6's A0) | 22.0% / 21.6% | 20.9% / 20.3% |
| of which within the first 29 bars | 27.3% / 28.1% | 25.5% / 25.0% |
| A1 anytime-valid, PLUG-IN variance | 0.55% [≤0.83] / 0.47% [≤0.74] | 0.43% [≤0.68] / 0.40% [≤0.65] |
| A2 one look at 1,260 | 2.9% / 2.2% | 2.1% / 2.5% |

**What the break-test changes:**
- **The defect is about twice section 6's figure** on the shipped path: 37
  to 40% of fresh nulls, not 20 to 24%. Most of the excess is the
  below-floor looks.
- **A1 survives the two assumptions the MC made for it.** It holds with the
  variance estimated rather than known, and under t(3) tails. Upper bound at
  most 0.83%, against 0.025.
- **A2 holds at about nominal**, as in section 6.
- **The constraint is not specific to re-entrants.** The fresh-holder figures
  above are the general case.

**The seven, for the control:**
- **Reused holdout:** none; the forward returns are new data.
- **Hindsight labels:** none.
- **Small N per cell:** 4,000 per arm, Wilson stated.
- **Uncounted trials:** this is the third counted run on CL-704 (trials 1 and
  2, then this break-test). It changes no criterion.
- **Cost differences:** none; it operates on net returns already.
- **A settled ruling it re-opens:** §43 G6-2's "pre-registered window". A2 is
  §43's own control. A1 is a different control and departs from §43's letter,
  so it is a §51 amendment, not an engineering choice.
- **An existing module it duplicates:** A1's boundary is the parent's ABSENT
  normal-mixture boundary (`mc_cl520_t1_reentry.py`, rho = 100, a priori).
  It would be reused, not rebuilt.

**Not on the money path:** `allocate` still has no production caller; the
only caller is `health/stage_plants.py`.

## 8. CL-704 BUILT and re-run on the built code (2026-11-13, session A3)

*Dated addition, 2026-11-13 (session A3, F178).* The build is RULED by Hussain
in ledger addendum 1198 ("1 ratified"); the assistant's relay is ledger note
c5b971a5. Two parts:
- **`evidence_sizing.py`:** `G62_WINDOW_BARS = 1260`, ruled. Every record
  now carries `g62_lower_95`, the bound taken ONCE over the first 1,260
  forward bars, counted as bars with flat ones included and net of the fixed
  fee. It is None while the window is open. Later returns never move it. The
  rolling `edge_lower_95` is still reported and gates nothing.
- **`scheduler.py` `eligibility_from_evidence`:** refuses any status but
  SIZED, so a holder below the 30-observation floor is refused. It reads
  `g62_lower_95`. A block written before the field existed is refused, never
  read through the rolling figure.

**Re-run on the built code** (`scripts/bt_cl704_real_path.py SEED --built`,
leg 3). The built functions were asked monthly from the floor, at the window
close and 12 months past it. Results as false or true confirmations, Wilson
95%:

| Holders | seed 704 | seed 20261113 |
|---|---|---|
| null, normal, 2,000 | 1.95% [1.43, 2.65] | 1.90% [1.39, 2.60] |
| null, t(3), 2,000 | 2.45% [1.86, 3.22] | 2.20% [1.64, 2.94] |
| real edge 0.001/bar, sd 0.01, 500 | 95.4% | 95.4% |

- **Shipped:** 37 to 40% of nulls confirmed (section 7).
- **Built:** about G6-2's nominal 2.5%, as the ruling intended.
- **The looks before the close cannot confirm**, because `g62_lower_95` is
  None there. Monthly looks therefore lose nothing that daily looks would
  find.

**What the mechanism does that the check does not require (R3):**
- The window figure is frozen, so a later loss streak cannot un-confirm a
  holder and a later lucky streak cannot confirm one.
- The basis names why a holder is refused: window open, window measured
  nothing, or pre-ruling block.
- The single look is net of the same fixed fee as the sizing.
