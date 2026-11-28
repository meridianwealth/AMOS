# R-F42 — a simulation's calibration constant, derived and checked (CL-139)

*2026-10-08, the F42-SIM-CALIBRATION-UNCHECKED fold. Code:
`adaptive_apex/research/sim_calibration.py`, `scripts/mc_live_edge_monitor.py`,
`tests/test_f42_sim_calibration.py`; artifact
`artifacts/mc_live_edge_monitor_f42.json` (the pre-F42 artifact
`artifacts/mc_live_edge_monitor.json` is left frozen as the record of what the
retracted calibration produced).*

## 1. The row, and station 1

CL-139: *"The live-edge monitor's correlation is calibrated to a figure it does
NOT reproduce: rho 0.3 gives 6.81 effective bets of sixteen, not four"*; its
remedy is the rho that reproduces CL-18's PRs, **0.386–0.445**; its stated
direction is *"the simulated book is MORE diversified than the real one, so the
monitor's flag rates are an OPTIMISTIC bound on its power"*.

The five station-1 questions, answered:

1. **Does the row recommend a remedy? Break it first.** Yes, and it breaks —
   twice (§3). The remedy inherits the SCOPE and the STATISTIC of the line it
   corrects.
2. **Absence claim?** *"Nothing checks a simulation's calibration constant"* —
   searched `scripts/` for every docstring claiming a calibration reproduces a
   measurement (regex over *reproduces / calibrated to / must land near /
   matches the measured*; 17 hits). The two that cite a correlation or breadth
   figure: `mc_live_edge_monitor.py` (asserted, wrong) and
   `mc_breadth_rulings.py` (*"must land near 4.4 or the model is wrong"* —
   PRINTED, never asserted; measured here at PR **4.04**, inside CL-18's
   4.03–4.94, so its calibration HOLDS, unchecked). The others
   (`mc_roll_identification.py`'s moment table, `break_cost_screen_selection.py`'s
   cost lognormal, `mc_alert_value.py`'s plant) cite other quantities and were
   not audited — scope of this search stated, not widened. The absence claim
   holds for correlation calibrations. **Second search, for the constant
   itself:** rho 0.3 appears in six other gates (`mc_f18_statistical_policy`,
   `mc_bucket_concentration`, `mc_edge_screen`, `mc_edge_screen_shapes3`,
   `mc_prior_update`, `mc_discrimination`; a seventh regex hit,
   `mc_f33_cross_asset_panel`, is a soft-threshold scale of 0.30, not a
   correlation, read and excluded), each as a WORLD parameter — `mc_discrimination.py` says *"(a priori —"* — and none
   claims it reproduces a measurement of the book, so none is in this class.
   A planted world may choose any rho; only a claim of reproduction owes a check.
3. **Store and field?** CL-18's PRs and `family_collinearity.equicorrelation_for`
   — both exist and reproduce (0.414 at 4.48, pinned by
   `tests/test_family_collinearity.py`).
4. **Does it parse?** `tools/id_namespace.py --check CL-139` reads one
   issuance at `open-items.md:661`, no mis-shaped flag, no register row yet.
5. **Does the row's remedy survive its own measurement?** No — §3.

## 2. The measurements (grade D — derived from data, this machine)

The book the monitor pools is every strategy T2 reports `HOLDING_AT_T1`
(`data/tester/t2_status.json`: 10), replayed at its FROZEN params net of class
cost by `research/held_book.py`'s own `held_book_members`, joined on the dates
every member observes.

| Book | N | bars | mean pairwise rho | 95% band (block 21) | PR | ENB | PR-equivalent rho |
|---|---|---|---|---|---|---|---|
| T1-held book (calibration of record) | 9 | 5,721 | **0.0506** | 0.0377–0.0697 | 7.78 | 8.30 | 0.140 |
| + BH-ISUS via `t0_parity`'s declared SPY.US proxy (sensitivity) | 10 | — | 0.0716 | 0.0596–0.0871 | — | — | — |
| 14 passing cells, gross, grid candidates (scratch, cross-check) | 14 | 5,079 | 0.0512 | 0.0428–0.0605 | 12.1 | 13.0 | 0.110 |
| CL-18's scope: AMD's 16 families, gross (the plant) | 16 | — | 0.361 | — | — | — | — |

* Bands at block 5 / 21 / 63: [0.0392, 0.0691] / [0.0377, 0.0697] /
  [0.0379, 0.0700] — nothing rests on 21.
* **The opposing case, measured:** SPY below its own 200-day mean (exogenous,
  past prices only) — 1,108 bars at rho **0.037** against 4,613 at **0.066**
  outside. 2022 reads 0.050. The crisis windows (GFC, COVID) are too short and
  some members are flat in them; reported as unmeasurable, not used.
* **The identity, on our data:** Var(mean of standardised streams) −
  (1+(N−1)rho_bar)/N = 5.6e-17.
* **BH-ISUS-001 is excluded by `held_book`** — *"no cached series for 'ISUS'"* —
  while `t0_parity.SERIES_SPEC` declares SPY.US as its series. Reported to the
  session holding `held_book.py` this day, which reproduced it and logged it
  through the door as **CL-147** (cluster F47-HELD-BOOK-SERIES-KEY, a join-key
  orphan: g4's held book loses its market leg). Not changed here — it moves
  g4's input on every cell and needs its own before-and-after (R3).

## 3. Why the row's remedy breaks — the reconciliation

| Source | Says | Why it says it |
|---|---|---|
| Code (pre-F42) | rho 0.3 | asserted from CL-18 |
| Vault (CL-139) | rho 0.386–0.445; error is optimistic | PR-matched to CL-18, in CL-18's scope |
| Measurement | rho_bar 0.051 (0.038–0.070) on the live book | the book the monitor simulates, in the statistic it consumes |

All three are internally right and answer different questions. The vault row
is not stale — it is a correct answer to the wrong question, which it inherited
from the code line it corrects:

* **SCOPE.** CL-18 is 16 effect families on ONE instrument; the live book is 9
  strategies on 7 instruments in 2 asset classes (US-listed equity and fx;
  `asset_access.asset_class_of`). Sargent (§4) puts validity
  *"over the domain of the model's intended applicability"*; CL-18's domain is
  within-instrument family collinearity, and on that domain the same statistic
  reads 0.361 — seven times the book's.
* **STATISTIC.** The monitor's pooled series is the equal-weight mean, whose
  variance is EXACTLY sigma²(1+(N−1)rho_bar)/N on any correlation matrix — an
  algebraic identity (verified on our data to 5.6e-17), so rho_bar is the only
  property of the matrix the simulation can be sensitive to. A PR-matched
  equicorrelation reproduces breadth, and on a non-equicorrelated matrix a
  different pool variance: on `mc_breadth_rulings.py`'s clustered book, 0.445
  against rho_bar 0.4125; on the live book, 0.140 against 0.051.
* **DIRECTION.** The row's "optimistic bound" is the reverse of the truth for
  the live book: the real book is MORE diversified than 0.3 says.

**This does not re-open R-F24-1** (addendum 640: *"the breadth statistic is PR
with ENB reported beside it and never instead"*). Mean pairwise correlation is
not offered as a breadth statistic; it answers the pool-variance question,
which is a third question. PR and ENB are reported beside it as R-F24-1 asks.

## 4. Sources

| Grade | Source | What it supports here | How read |
|---|---|---|---|
| A | Sargent, R. G. (2005), *Verification and validation of simulation models*, Proc. Winter Simulation Conference (peer-reviewed; the field's standard reference, extended in J. Simulation 7(1) 2013) | *"Operational validation is defined as determining that the model's output behavior has sufficient accuracy for the model's intended purpose over the domain of the model's intended applicability."* and *"Data validity is defined as ensuring that the data necessary for model building, model evaluation and testing ... are adequate and correct."* — the SCOPE rule, and I2 (the generator's output compared with the system's) | full text, quoted |
| A | Longin, F. & Solnik, B. (2001), *Extreme correlation of international equity markets*, J. Finance 56(2) — **THE OPPOSING SOURCE** | *"We also find that correlation is not related to market volatility per se but to the market trend. Correlation increases in bear markets, but not in bull markets."* If it held for this book, an unconditional rho_bar would understate the correlation exactly when a decay monitor matters | abstract, quoted; tested on our data (§2): it does NOT appear in this book — bear-regime rho 0.037 vs 0.066 outside. Its domain is equity INDEXES, monthly; this book is flat-or-long single-name and fx rules |
| A | Forbes, K. & Rigobon, R. (2002), *No contagion, only interdependence*, J. Finance 57(5) (NBER w7267 read) | *"The unadjusted correlation coefficient is conditional on market movements over the time period under consideration, so that during a period of turmoil when stock market volatility increases, standard estimates of cross-market correlations will be biased upward."* — why the regime split conditions on an EXOGENOUS variable (SPY's trend), never on the book's own volatility | full text, quoted |
| A | Elton, E. J. & Gruber, M. J. (1977), *Risk reduction and portfolio size: an analytical solution*, J. Business 50(4) | the equal-weight variance as a function of average covariance — CITED AND NOT QUOTED; it shapes nothing, because the identity is algebra and is verified on our data (I3) | not read from source |
| A | Waudby-Smith & Ramdas (2024); Ramdas et al. (2023) | the e-process the gate scores — carried from the pre-F42 gate, not re-read here: CITED AND NOT QUOTED in this note | — |

## 5. The proposal, simulated, and what it would miss

**Adopted:** the correlation is DERIVED on every run from the live book
(`measure_book`), checked by `check_claim` (statistic, scope, band), and the
generator's own output is checked against the band (I2). Simulated by
`scripts/mc_live_edge_monitor.py`: 6 invariants hold, 4 of 4 plants RED; the
whole table at 400 reps per cell across 19 (rho, N) cells. Two runs on the
same seed byte-identical; a fresh seed (20261008) GREEN. I2's own false-RED
rate measured 0 of 300 seeds (realised sd 0.0033 against a band ~±0.016).

**The power table** (WEAK / MIXED flag rate, 500 bars):

| rho | N=9 (the book) | N=60 |
|---|---|---|
| measured 0.051 | 8.8% / 8.0% | 15.2% / 12.8% |
| stress 0.087 (sensitivity band top) | 8.8% / 9.5% | 11.0% / 10.8% |
| independent 0.0 | 8.5% / 11.2% | 39.2% / 30.2% |
| retracted 0.3 | 7.0% / 5.2% | 7.5% / 6.2% |
| CL-18 PR-matched 0.414 | 7.2% / 5.2% | 6.0% / 7.2% |

**Verdict: NOT MOVED.** At today's N no pooled monitor has power at any
credible rho; the binding constraint at N=9 is N itself (effective pool 6.4 of
9), and correlation binds only past N ≈ 1/rho_bar ≈ 20. Addendum 530's
*"4–9% vs 43% independent"* compared rho 0.3 against independence at N=60;
the real book at N=60 reads ~15%, so the old figure understated large-N power
by about 2× while its conclusion — breadth binds evidence — stands.

**Scenarios the research covers that the proposal must not miss:**
bear-market correlation (Longin & Solnik) — measured, absent here, and the
table sweeps the band top and the sensitivity regardless; the volatility
conditioning bias (Forbes & Rigobon) — avoided by construction; a book whose
members cluster on one instrument (CL-18's own case) — covered because the
calibration is re-measured on whatever the book holds, and the cl18-scope
plant shows the check refuses a within-instrument figure.

**Measured and left alone (verdict-neutral, not logged):** the DEAD-world
decay leg reads 1–3% at every rho. Starting the e-process at the true change
point lifts it only to 6–8% (400 reps): most of the blindness is the effect
size, some is the non-restarting design (an e-detector would restart). And the
pooled sigma is read from bars 1–60 before betting on them (a look-ahead
against the gate's own "bet fixed before the outcome"): NULL false alarm 4.8%
with it against 3.5% with the true sigma at N=60, 1,200 reps, ~1.6 se —
immaterial. Neither moves a verdict.

**Before adopting — the checklist:**
* *Reused holdout:* none — no holdout is read; the calibration is a
  description of history, not a selection.
* *Hindsight labels:* the regime is SPY's trend from PAST closes only; the
  crisis windows are hindsight-chosen and are reported, never used.
* *Small N per cell:* N=9 streams over 5,721 bars, with a band; crisis windows
  (6–243 bars, members flat) refused as unmeasurable.
* *Uncounted trials:* nothing is chosen by outcome — the rho grid is fixed
  before the run, and the calibration is a measurement, not a pick.
* *Cost differences:* the book is NET of each member's class cost
  (`held_book`); the 14-cell cross-check is gross and agrees (0.051 vs 0.051).
* *A settled ruling re-opened:* R-F24-1 — not re-opened (§3).
* *A duplicated module:* none — `family_collinearity` owns the matrix, PR, ENB
  and the PR restatement; `held_book` owns the replay; `sim_calibration` adds
  only alignment by date, the pool statistic, its band, the regime split and
  the claim check, which no module had (`tools/capability_inventory.py --check
  equicorrel / calibrat / live_edge`).

## 6. Rulings — SELF-RESOLVED under the delegation of 2026-10-01 (addendum 477), each reversible in one line

* **R-F42-1 — a pooled-P&L simulation's correlation is calibrated in MEAN
  PAIRWISE CORRELATION**, the exact statistic of an equal-weight pool's
  variance, never in a PR-matched equicorrelation; PR and ENB are reported
  beside it (R-F24-1). Revert: `sim_calibration.STATISTIC`.
* **R-F42-2 — the calibration's scope is the book the simulation models**,
  measured on every run; a figure from another scope may appear only as a
  labelled counterfactual, never as the calibration. Revert: the scope test in
  `check_claim`.
* **R-F42-3 — "agrees" means inside the 95% circular block-bootstrap band**
  (block 21, 400 draws, seeded), robust across blocks 5 and 63. Revert:
  `BLOCK` / `DRAWS`.

**Agreement:** the three legs agree on the mechanism and the verdict. The
measurement puts the live book at rho_bar 0.051, a quarter of the asserted 0.3
and on the opposite side of the row's remedy; the literature says why the
remedy's scope and statistic were wrong (Sargent's domain of applicability;
the pool-variance identity) and the opposing source (Longin & Solnik) was
tested on our data and does not apply to this book; the simulation shows the
correction changes the large-N figures by about 2× and moves no verdict at the
book's real N. They DISAGREE with the row's stated direction of error, and the
row is corrected by a dated note, not rewritten.

## 7. Limits, and what re-opens it

* Replay, not forward P&L: the paper window is weeks long; when forward pairs
  reach a usable overlap the calibration should be re-taken on them.
* Linear correlation only — tail co-movement is `research/tail_correlation.py`'s.
* Equal-variance premise — the monitor's world gives every stream one sigma; a
  risk-weighted live pool needs the full covariance.
* **Re-opens if:** the book's rho_bar band leaves [0, 0.1]; or a member set
  concentrates on one instrument (then CL-18's scope becomes this book's, and
  the check will say so); or the monitor is changed to a non-equal-weight pool.
