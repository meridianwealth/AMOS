# R-F12-station-four-step — CL-361, CL-362, CL-559: the four-step method Hussain sent them back for

Session A8, worktree wt-A8, 2026-11-17. The three asks of `research/R-F12-station-open-rows.md`
(b43e86d1) were **SENT BACK** by Hussain on 2026-11-16 (live ledger, dated note of session
amos-assistant, R-CL361-1 / R-CL362-1 / R-CL559-1): *"break-test each option of each row, research
at the breaks with sources re-read, refine, then a pre-registered simulation (CL-361's (a) against
(b) on per-order-minimum venues at the estate's sizes; CL-362's forms against the forward book's
units-held path), returning as one ask per row."* This note does those four steps. It builds on the
earlier note and does not repeat its route, differential or gap sections. Nothing is built and
nothing is claimed; it is research to the ruling.

Status checked 2026-11-17 before writing: no disposition for CL-361, CL-362 or CL-559 after the
sent-back note. **R-F102-1** (the forward book holds units between changes of p-bar) is *"IN
FORCE, AWAITING PRESENTATION with CL-361"* (ledger addendum 858). So CL-361's ask carries R-F102-1
with it, and a no-trade band, if adopted, changes R-F102-1's execution scheme as well.

## 0. Pre-registration — written and committed BEFORE the simulation runs

*Section 0 is not edited after its commit except by dated strike. Sections 1 onward are written
after the run.*

### 0.1 What is simulated, on what

- **Cells:** the real cells of `scripts/mc_f12_station.py` `real_cells` (the F102 set, now 27
  families x CL-18's five cached series = 135 cells), read from the live cache read-only, run day
  2026-11-17. CL-361 runs on the **108 IBKR cells** (AMD, SPY, EURUSD, XAUUSD), the
  per-order-minimum venue. CL-362 runs on all 135, Kraken included.
- **The real charge:** every order is charged at its OWN size from the registry:
  `cost_registry.build_default_registry().resolve(..., size_usd=v)` `total_bps x v`, per side, as of
  the run day. This is R-F102-2 (RATIFIED, addendum 858) applied at the order's value, not an
  amortised rate. Measured before writing this (registry, 2026-11-17, BUY side): EURUSD 23.70 /
  7.70 / 5.30 bps at USD 1,000 / 5,000 / 12,500, XAUUSD 26.24 / 10.24 / 7.84, AMD 11.39 / 8.59 /
  8.24, SPY 10.375 / 7.575 / 7.225. So the minimum is USD 2.00 on the fx and metal rows and about
  USD 0.35 on the US names (derived from data: the two-size difference).
- **Sizes (the estate's), N in {1,000; 2,500; 5,000; 12,500} USD:**
  - 1,000 is the cost blocks' publication size, `cell_cost.BLOCK_NOTIONAL_USD` (cited).
  - 5,000 is `cell_cost.CREATION_NOTIONAL_USD`, derived from data by its own gate (cited).
  - 12,500 is about one whole venue's ruled capital, GBP 10,000 (`config/capital_framework.yaml`,
    *"per venue £10,000"*), on one strategy: the upper bound (cited, rounded).
  - 2,500 is chosen a priori as the geometric middle of the lower pair: a book of two at the
    creation notional.
- **The book (the truth for CL-361):** R-F102-1's scheme (b). Units are held between changes of the
  target; the target decided at close i is traded at close i+1. At a change the book trades to
  target x equity and pays the order's registry cost at its own value. Equity starts at N. The
  self-consistent cost solve of `averaged_position.rebalance` is replaced by charging the cost from
  cash after the trade: a second-order difference, stated, and the same for every option.

### 0.2 The options, as simulated

**CL-361 (the station's cost charge).** Every judge stream uses the return form
`ln(1 + p r)` on the delayed position, so CL-362 does not contaminate the cost comparison. The same
runs are also reported on today's `p ln(1+r)`.

- **(c) today:** `|dp| x s(5,000)`, where s(5,000) is the registry's all-in side rate at the
  creation notional. This is what `cell_cost` hands the station: a linear charge with the minimum
  amortised over 5,000.
- **(a) per change:** each change of p is one order, charged `C(|dp| x 5,000) / 5,000`. That is the
  registry at the order's own value, at the creation notional.
- **(b) a no-trade band of width h:**
  - Rule: the traded target p~ is updated to p-bar when `|p-bar - p~| >= h`, or when p-bar reaches
    0 or 1 (exits and full entries are never buffered).
  - Otherwise p~ is held.
  - The judge charges p~'s orders per order, by (a)'s formula. **A band cannot be judged with the
    linear charge without keeping CL-361's defect, so (b) is (a) plus a band, not an alternative to
    it.** This is stated here, before the run.
  - The forward book trades p~.
  - h in {0.05, 0.10, 0.20}. The primary is 0.10: Carver's 10% buffer, grade B (he sells the book),
    chosen a priori. The other two bracket it.
  - The literature's band is an optimum for a utility with a stated risk aversion (Korn 1998; Morton
    & Pliska 1995). The estate has no ruled risk aversion, so no width is derived from it. **Any h is
    a new number in a decision path.**

**CL-362 (the station's return form).** The truth is the units-held book's GROSS path (no cost) on
the delayed p-bar, which is what R-F102-1's forward book earns before cost. Two forms are compared
with it:
- today's `p ln(1+r)`;
- (a)'s constant mix `ln(1 + p r)`.

Option (b) scores the units-held path itself, which is exact by construction: its cost is tying the
judge to R-F102-1.

### 0.3 Metrics and decision rules, fixed now

**M1 fidelity (CL-361).** Per cell, size and option: shortfall = the annualised mean of
(judge net log return - book net log return), and TE = its annualised standard deviation.
- The option PASSES the cell if `|shortfall| <= max(10% x |book annualised net mean|, 25 bp a year)`
  and `TE <= 0.25 x` the book's annualised sigma.
- This is F102 E1's rule, re-used, not re-chosen (`R-F102-forward-averaged-trading.md` section
  0.3).
- The primary reading is judge and book at N = 5,000. The secondary is the judge at 5,000 (as
  creation always is) against the book at 1,000, 2,500 and 12,500.

**M2 verdict proxy (CL-361).** The sign of the annualised net mean:
- *lenient flip*: the judge is above 0 and the book is at or below 0;
- *strict flip*: the reverse.

Counted per option at each size.

**M3 what a band buys (CL-361 (b)).** Per IBKR cell and h, at N = 5,000:
- the banded book's annualised net mean minus the unbanded book's;
- cells improved, the median gain, and the cells whose book net turns from at or below 0 to above 0.

**M4 the band number's trials.** Does the M3 majority (improved on more than half of the cells) hold
at every h in the grid?

**M5 holdout for (b).** Each cell is split at its midpoint bar. M3's gain at h = 0.10 is computed on
each half separately, and the share of cells where the sign of the gain agrees between the halves is
recorded. The band was not chosen on either half, so this tests whether its effect is stable or is
sampling.

**M6 the return form (CL-362).** Per cell, each form's annualised mean bias against the units-held
gross truth, in bp a year.
- A form is called biased on the cell if `|bias| > 5%` of `|truth gross annualised mean|`. That is
  F102 E2's rule, re-used.
- Count the biased cells per form, and the cells where the constant mix is closer than today's.

**Decision rules:**
- **R361-a:** recommend (a) over (c) if, at N = 5,000, (a) passes M1 on at least as many cells as
  (c) plus 5, and has no more lenient flips than (c). If (a) does not clear (c) by 5 cells, the
  recommendation goes to whichever has fewer lenient flips, and that is stated as a tie.
- **R361-b:** recommend adding the band only if **all** of these hold:
  - at N = 5,000 the banded book beats the unbanded book on more than half of the IBKR cells at
    every h in the grid (M4);
  - the median gain at h = 0.10 exceeds 25 bp a year;
  - M5's half-agreement is at least 2/3;
  - (b)'s judge passes M1 on at least as many cells as (a)'s.

  Otherwise (b) is recorded as an experiment (E) for a later pre-registration, not recommended now.
- **R362:** recommend (a) if the constant mix is closer than today's on more than half of the 135
  cells AND has fewer E2-biased cells. If it is not, recommend (b), the units-held path, with its tie
  to R-F102-1 stated, or (c), recording the bias, by whichever the numbers support. That is stated
  as found.

### 0.4 Invariants, and the plants that must turn them RED

- **I1 the 0/1 twin.** On each cell's cited point (a 0/1 path) at N = 5,000:
  - (a)'s judge net equals (c)'s to 1e-12 a bar, because a whole order costs the same either way;
  - the two return forms are equal to 1e-12.

  Plant `--plant-cm-form`: the constant mix is computed as `p ln(1+r) + p(1-p)` x the bar's squared
  return. Twin: no flag.
- **I2 order count.** (a)'s judge counts exactly the book's orders on every unbanded cell. Plant
  `--plant-skip-small`: (a) drops orders below 0.05.
- **I3 band at zero.** p~ with h = 0 is p-bar, bar for bar. Plant `--plant-band-lag`: the band
  updates one bar late.
- **I4 determinism.** Two runs read identically (`--twice`).

The simulation has no randomness. M5's split is deterministic. Seeds: none needed, stated.

Script: `scripts/mc_f12_station_four_step.py --run-on 2026-11-17 --cache-dir <live cache>`. Record:
`artifacts/mc_f12_station_four_step_2026-11-17.json`.
