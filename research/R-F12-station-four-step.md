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

## 1. Departures from section 0, each stated (written after the run)

- **Ruin.** Section 0 did not foresee a book that per-order minimums ruin.
  - The first run crashed: a USD 1,000 book's equity went negative.
  - A book at 0.1% of its start is now ruined. It books the loss to that floor and stops trading.
  - Counted: **37 of 108 IBKR cells at USD 1,000, 24 at 2,500, 4 at 5,000, 0 at 12,500.** These counts include the banded runs at 5,000.
- **I2 on the clean twin.** The first clean run was RED on 11 cells, for two reasons in the harness, not in the options:
  - 7 cells: an end effect. The book trades a change at the final close, and the judge's held-weight path stopped one entry short, so it could not see it. Fixed by carrying the path one entry past the end.
  - 4 cells: ruined books, which stop trading. I2 now skips a ruined book.
  - The first run's records were deleted, and every figure below is from the rerun.
- **`--plant-skip-small` was vacuous at 0.05.** It stayed GREEN, because p-bar moves in coarser steps: M3 below shows that bands of 0.05 and 0.10 save a median of 0 orders. The plant now drops steps below 0.30.
- **M5 is vacuous at h = 0.10.** The band changes almost nothing (M3), so both halves read a gain of zero on almost every cell, and "agreement" is 108 of 108 trivially. It is recorded as uninformative and not counted for (b).

## 2. Results — `scripts/mc_f12_station_four_step.py --run-on 2026-11-17`

Record: `artifacts/mc_f12_station_four_step_2026-11-17.json`.
- Clean run: **GREEN, I1-I4**; `--twice` reads identically.
- Plants: cm-form RED on I1, band-lag RED on I3, skip-small (at 0.30) RED on I2 on 68 cells. Records are `.planted-*.json`.
- The cm-form and band-lag records were written by the script before the skip-small threshold changed. Only that plant's threshold and its R24 text differ.

**M1 / M2, CL-361, return form `ln(1+p r)`.** The judge is always at USD 5,000. Each cell gives passes of 108, then lenient / strict flips.

| Book size | (c) today | (a) per change |
|---|---|---|
| 1,000 | 39, 24 / 0 | 41, 16 / 0 |
| 2,500 | 51, 19 / 0 | 54, 11 / 0 |
| **5,000 (primary)** | **65, 9 / 0** | **74, 1 / 0** |
| 12,500 | 96, 3 / 0 | 66, 0 / 5 |

Median shortfall at 5,000:
- (c): +14.3 bp a year. The judge flatters the book.
- (a): 0.0. It is exact when the judge's notional and the book's notional are the same, as built.

Post-hoc diagnostic, not a decision input: with the cost formula isolated on the book's own gross path, (c) overstates net returns by a median of 130 / 37 / 12.6 / 0.05 bp a year at 1,000 / 2,500 / 5,000 / 12,500. (a)'s figures are 115 / 23 / 0.0 / -15.8.

**M3 / M4, CL-361 (b), the band at 5,000:**

| h | cells improved | median gain | median orders saved | turned positive |
|---|---|---|---|---|
| 0.05 | 0 | 0 bp | 0 | 0 |
| 0.10 | 2 | 0 bp | 0 | 0 |
| 0.20 | 32 | 0 bp | 0 | 1 |

- M4: no majority at any h.
- (b)'s judge passes M1 on 74 / 74 / 79 cells (lenient 1 / 1 / 2). Those are (a)'s figures, because (b) charges by (a)'s formula.

**M6, CL-362, 135 cells, against the units-held gross path:**
- today's `p ln(1+r)`: biased on **62**, median **-7.75 bp a year** (it understates);
- the constant mix: biased on **19**, median **0.0**;
- the constant mix is closer on **114 of 135**.

**The pre-registered rules, applied:**
- **R361-a = (a):** 74 is at least 65 + 5, and 1 lenient flip is no more than 9.
- **R361-b = not recommended:** M4 fails, and the median gain is 0.
- **R362 = (a):** 114 is more than 67, and 19 is fewer than 62.

## 3. Break-test of every option (step 1), against the seven items and at the breaks

**CL-361 (c), leave linear.**
- Breaks on cost differences. It is the lenient one at every size of 5,000 or less: 9, 19 and 24 lenient flips.
- Its good figure at 12,500 (96 passes) is, **on this reading (an explanation, not measured)**, an accident of step size. A per-order minimum spread linearly at the 5,000 rate over |dp| of about 0.4 equals one minimum spread over 12,500. Nothing in (c) knows the book's size.
- AMKS 2015 (read in full, A) gives the general form of the break: *"a $1 fixed cost corresponds to a proportional cost of 2.3% if the investor's wealth is $5000 but to only 0.24% if wealth is $100000"*. No single linear rate is right across sizes or positions.

**CL-361 (a), per change at the creation notional.**
- It survives cost differences at 5,000: 0 bp, and 1 lenient flip.
- It breaks at 12,500, where it **overcharges**: 5 strict flips, median -17.6 bp. The judge charges each order the minimum spread over 5,000, while a larger book pays it spread over 12,500.
- The break is **conservative**. It can reject a strategy a large book could carry, and it never passes one the book cannot.
- Below 5,000, (a) is still lenient (11 and 16 flips), but less so than (c). Ruin is invisible to both. **No judge at one notional can be exact at every size. That is CL-361's G2, the scale, and it is real and separate.**
- Refinement (step 3): (a) is exact **at the size it is told**. The remaining error is the creation notional's, which `cell_cost` fixes by its own gate (USD 5,000, derived from data). The sizer prices each strategy's cost at its own notional (`framework_deployment` `resolve_cost_dial(notional_usd=...)`). So the deployed size has its own owner. The ask says so, and asks for no second number.
- Other checks:
  - holdout: no reuse.
  - hindsight: none.
  - small N: 108 cells over 4 instruments. That is stated as the limit: four series, one venue.
  - trials: none new.
  - duplicates: none; it reuses R-F102-2.
  - **the settled ruling it re-opens: 814's "c/2 x the change ... and never more"**, which is why it goes to Hussain.

**CL-361 (b), (a) plus a no-trade band.**
- It breaks on the **object**. p-bar moves in coarse steps (about 1/members), so any band narrower than a step is inert: 0 orders saved at 0.05 and at 0.10. A band wide enough to bind (0.20) skips whole member votes, which is a different averaged rule. It improves 32 of 108 cells and turns 1 positive.
- It breaks on **trials**: the width is a new number. The literature gives no width for a signal-driven p: AMKS, Korn and Christensen et al. derive bands for a constant Merton target and a stated risk aversion. On the other side, the welfare effect of the exact width is second order (Mayerhofer 2024, citing Rogers 2004), so tuning it buys little.
- What the sources support: every fixed-cost source (Morton & Pliska, Korn, Christensen et al., AMKS, Dybvig) puts trading in a band with trades to an **inner** target. That is real (A), but it is about a portfolio around a constant optimum, not an average of 0/1 votes.
- Gârleanu & Pedersen (read, A) is **not** evidence for a band. Their costs are quadratic, and they say their policy *"is qualitatively different from the optimal strategy with proportional or fixed transaction costs, which exhibits periods of no trading"*.
- Refinement: (b) is not an alternative to (a). A band still has to be charged per order, or it keeps CL-361's defect. So the honest form of (b) is a later, separately pre-registered experiment (E) on the coarsened object, if ever. It is not this row.

**CL-362 (c), record the bias.**
- It breaks on cost differences: biased on 62 of 135 cells, always in the conservative direction. By concavity, `ln(1+pr) >= p ln(1+r)`.
- The bias does not flip any 0/1 verdict, but it penalises exactly the high-volatility fractional cells.

**CL-362 (a), the constant mix.**
- It survives: closer to the units-held book on 114 of 135 cells, biased on 19.
- It is exact at p in {0,1} (I1), so **no 0/1 verdict and no book-point figure moves**.
- Its break is Hallerbach (A, abstract and summary only, paywalled): a units-held book is not a constant mix. Over long holds, dispersion against volatility return can go either way, which explains the 19 residual cells.
- The remaining gap is stated as the known limit, and is not chased in the judge.
- No new number, no trial, no holdout reuse. 814's object is unchanged.

**CL-362 (b), score the units-held path.**
- It is exact by construction.
- It breaks on a **settled ruling**: it ties the creation judge to R-F102-1, which is still awaiting presentation, and it would make the judge's return depend on an execution scheme that CL-361's ruling can change.
- It also duplicates the forward book's own arithmetic inside creation, a second copy.
- Refinement: keep (a). If R-F102-1 is later replaced, (a) needs no change.

**CL-559, three options**, break-tested in the earlier note (section 9) and re-run against this one's results:
1. **Leave 814 standing and re-read at 8 or more priced instruments a family** (0 of 18 today, measured 2026-11-16). This survives. This run adds that **the re-read must use (a)'s charge and the constant-mix form**: M1 shows (c) misjudges the station by +14 bp at 5,000, and that is exactly the size of edge M2c/M11's sign rests on.
2. **Measure now at creation's declared charges.** This breaks on R4 (c): 94.6% `class_interim` figures, declared UNMEASURED.
3. **Choose the object per family.** This breaks on hindsight: a choice made after seeing the split.

## 4. Research at the breaks, sources re-read (step 2)

The sources were re-read 2026-11-17. Full text: AMKS 2015 (arXiv 1306.2802), Christensen, Irle & Ludwig 2017 (pp. 1-4), Gârleanu & Pedersen (NBER w15205), Novy-Marx & Velikov (NBER w20721), Dybvig 2005 draft, Mayerhofer 2024 and Alcala & Fahim 2013 (introductions), and Carver's pysystemtrade `docs/backtesting.md`. **Abstract only (paywalled):** Morton & Pliska 1995, Korn 1998, Booth & Fama 1992, Hallerbach 2014. The earlier note's table stands, with these corrections and additions:

| Grade | Source | At which break |
|---|---|---|
| A | Altarovici, Muhle-Karbe & Soner, *F&S* 19 (2015), read in full | (c) at 5,000: a fixed fee equals a wealth- and position-dependent proportional cost (2.3% at $5,000 for $1). The band width scales as (fixed cost / wealth)^(1/4) x (pi(1-pi))^(1/2), so it **narrows near 0 and 1**, where p-bar often sits |
| A | Morton & Pliska 1995 (abstract) | correction to the earlier note: their "fixed" cost is a **fraction of wealth**, not a flat fee (Christensen p.2, AMKS section 1 *"quasi-fixed"*). Shape support for (b) only |
| A | Gârleanu & Pedersen 2013 (read) | **removed as support for (b)**: quadratic costs, partial trading, *"qualitatively different"* from fixed-cost no-trade periods |
| A- | Mayerhofer 2024 / Rogers 2004 (cited) | against tuning (b): the welfare effect of the band width is second order |
| A | Novy-Marx & Velikov 2016 (read) | bands help empirically, but with hand-tuned widths and **proportional** costs. (b)'s number has no ruled value |
| B | Carver, pysystemtrade docs (he sells four books; the code is free) | the evaluation charge should follow the traded book: *"Per trade costs ... won't be applied correctly unless roundpositions=True"*; his rule-level P&L uses a linear drag that he says misprices the buffered book. **Supports (a)'s principle** |
| A | Booth & Fama 1992 (abstract) | CL-362 (a): the constant-mix compound return exceeds the weighted average of compounds by the variance term |
| A | Hallerbach 2014 (abstract, summary) | CL-362's limit: the units-held book and the constant mix differ by dispersion against volatility return, with no fixed sign |

**No source says outright that an evaluation charge must follow the policy as executed.** The closest is Carver (B). The A sources judge net returns on the executed policy in practice, but do not state it as a principle. So (a) rests on the estate's own ratified rule (R-F102-2) and on this run, not on a published principle.

## 5. Refined proposals (step 3) — one ask per row

- **R-CL361-1: recommend (a), with R-F102-1 confirmed as is.**
  - What it does: the station charges each change of p-bar as one order at the registry's cost for that order's value, at the creation notional.
  - Evidence: at 5,000 it is exact (0 bp) and has 1 lenient flip against (c)'s 9. Below that size it is less lenient than (c). Above it, it errs strict, never lenient.
  - (b) is not recommended: it is inert at widths under a step, and it changes the object where it binds. It needs a new number, and its welfare effect is second order. It is recorded as a possible E.
  - (c) is not recommended: lenient at every size of 5,000 or less, and right at 12,500 only by accident.
  - R-F102-1 (units held, trade to p-bar at a change) is the book this was measured against. Confirming it is part of this ask.
  - Owed at the build: the pre-registered re-judge from the earlier note (the 3 G1 passes and the 25 one-door rows).
  - **Stated finding for the sitting, not a ruling ask:** books at USD 1,000 to 2,500 are ruined by minimums on 22-34% of these cells. No judge at one notional sees that; the sizer's per-notional cost does.
- **R-CL362-1: recommend (a)**, `ln(1 + p-bar x r)`.
  - Evidence: closer to the units-held book on 114 of 135 cells, biased on 19 against today's 62, and identical at 0/1.
  - (b) ties creation to R-F102-1 and copies the book's arithmetic. (c) keeps a conservative bias of -7.75 bp a year in the median.
  - Built together with CL-361, on one stream.
- **R-CL559-1: recommend leaving 814 standing**, with the re-read at 8 or more priced instruments a family **run on the ruled object with (a) and (a)**, after 361 and 362 are ruled. ~~This run shows that today's charge moves the station by about the size of the effect M2c/M11 measured.~~ *(struck 2026-11-17, before section 7's run: addendum 814's effect is a COST LINE, pooling overtaking the ensemble at 24 bps, not a return shift in bp a year, so the two were never comparable. Section 7 measures the shift itself, descriptively.)*

## 6. Pre-mortem, Agreement, Simulation

- **Pre-mortem.**
  - (a) is built on `cell_cost`'s scalar and charges the minimum twice. The build must decompose the cost, which this sim did through the registry at the order's value, and pin it.
  - Someone later reads (a)'s strict flips at large sizes as a defect. This note names them as the creation notional's (G2).
- **Agreement:**
  - CL-361: code, vault (R-F102-2) and research (AMKS, A; Carver, B) agree that a linear charge is wrong for a fixed fee. The sim confirms (a) is exact at its notional. The legs **disagree on (b)**: the literature's band is real for a constant target, and the sim finds it inert or object-changing for p-bar. That disagreement is reported, not resolved by a number.
  - CL-362: the sim and Booth & Fama agree. Hallerbach bounds the claim, and 19 residual cells are its trace.
  - CL-559: unchanged. A measurement of another object at another charge cannot overturn 814.
- **Simulation leg:** done, as pre-registered (section 0), with the departures in section 1.

## 7. Second pre-registration: the REFINED set of section 5, simulated after break-test, research and refine

*Dated 2026-11-17, written and committed BEFORE `scripts/mc_f12_station_refined.py` first runs. Hussain's
order for the four-step method is break-test, research at the breaks, refine, THEN simulate the refined set
(amos-assistant relaying it, 2026-11-17). Sections 0-2 simulated the options BEFORE sections 3-5 broke and
refined them, so section 5's proposals were never simulated as refined. This section does that. It is not
edited after its commit except by dated strike.*

### 7.1 The refined set, as simulated

- **R-CL361-1 refined = (a), the per-change charge, in the form a build would run:** each change of p-bar
  is one order. It is charged a DECOMPOSED per-side cost `C(v) = F + k x v`. F and k are derived per
  instrument and side from the registry at two sizes, USD 1,000 and USD 12,500 (the estate's cited
  extremes, section 0.1). The minimum is charged once, inside F, never again inside k. This is section
  6's pre-mortem ("the build must decompose the cost ... and pin it") made into the thing tested.
  The registry resolved at each order's own value, `(a)reg`, is run beside it as the reference.
- **R-CL362-1 refined = (a), the constant mix `ln(1 + p-bar x r)`**, now on ONE stream with CL-361's
  charge, as section 5 says the build would be ("built together with CL-361, on one stream").
  The joint refined judge is **J = (a)reg + constant mix**: the proposal's substance, charged at the
  registry at each order's value. **Jd = (a)-decomposed + constant mix** is the build's form. The rules
  below decide on J; Jd's figures are reported beside it, and R8 decides which form the build may use. Today's joint judge is **T = (c) linear at the
  5,000 all-in rate + `p ln(1+r)`**.
- **(b), the band, is NOT simulated.** Section 3 dropped it from the ask and recorded it as a possible E.
  Stated before the run.
- **The refinement "(a) is exact at the size it is told"** (section 3) is tested directly: J judged at
  notional N against the book at N, for every N.
- **CL-559** is not an option to simulate: it is "leave 814 standing, re-read later". Its one measurable
  sentence is reported descriptively as M10, with no decision on it.

### 7.2 Data, harness, and what is inherited from section 1 (declared before the run, so not departures)

- **Cells and sizes:** section 0.1's cells, sizes and run day (2026-11-17), the live cache read-only.
- **The book:** R-F102-1's units-held book, each order charged at the registry at its own value.
- **Inherited from section 1 and fixed here before the run:**
  - the ruin floor (0.1% of start; the book books the loss to the floor and stops);
  - the held-weight path carried one entry past the end;
  - I2 skips a ruined book;
  - the `--plant-skip-small` threshold of 0.30.

  Each is part of the harness from the start of this run. None is a departure.
- **No departure is allowed after the run.** If the clean run crashes or reads RED for a harness reason,
  that run is VOID: it is recorded as void in section 8, and a new dated pre-registration is committed
  before any rerun. No threshold, plant or rule below is changed after any figure has been seen.

### 7.3 Metrics and decision rules, fixed now

- **M1-J (CL-361 and CL-362 together, primary).** At N = 5,000 on the 108 IBKR cells, J and T against
  the book, scored by section 0.3's M1 pass rule and its M2 flips.
  **Rule RJ:** recommend the joint refined set (J) if J passes on at least T's count plus 5, and has no
  more lenient flips than T. Otherwise the ask says the refined set does not clear today's, with the
  figures.
- **M7 told-size exactness (the refinement's claim).** For each N in {1,000; 2,500; 5,000; 12,500}: J
  judged at notional N against the book at N, on the cells whose book at N is NOT ruined.
  **Rule R7:** the claim "(a) is exact at the size it is told" stands at N if J passes M1 on at least 95%
  of those cells AND the median |shortfall| is at most 1 bp a year. If it fails at any N, the claim is
  withdrawn from the ask at that N, and the ask says so.
- **M8 decomposition (the build's form).** For every order Jd places, on every cell and size, the gap
  |C(v) - registry(v)| in USD.
  **Rule R8:** the decomposed form is sound for the build if the maximum gap is at most USD 0.01 an order
  (a cent, chosen a priori as the registry's own display precision) on every instrument. Otherwise the ask
  says the build must resolve the registry at each order's value, not decompose, and names the
  instrument and the largest gap.
- **Jd beside J:** M1-J and M7 are also computed and reported for Jd. No rule reads them.
- **M6 (CL-362), re-run unchanged** from section 0.3 on all 135 cells, with **R362** unchanged.
- **M9 ruin.** Books ruined per size, unbanded only. A stated finding, no decision.
- **M10 (CL-559, descriptive only).** At N = 5,000, per IBKR cell, J's annualised net mean minus T's, in
  bp a year: the median and the inter-quartile range. Nothing is decided on it, and it is compared with
  no figure from addendum 814 (struck above).

### 7.4 Invariants and plants (each plant must turn its check RED)

- **I1 the 0/1 twin:** on each cell's cited 0/1 path at N = 5,000, J equals T to 1e-12 a bar. A whole
  order costs registry(5,000) either way, and the two forms agree at 0/1. Jd is NOT held to I1: its gap is
  R8's question.
  Plant `--plant-cm-form`, as before.
- **I2 order count:** J counts exactly the book's orders at 5,000 on every non-ruined cell.
  Plant `--plant-skip-small` (0.30).
- **I4 determinism:** `--twice` reads identically.
- **I5 decomposition gate:** R8 is computed by the script. Plant `--plant-double-min`: C(v) charges F
  twice. R8 must read FAIL under the plant, and the clean run's R8 is whatever the data says.
- There is no randomness and there are no seeds, as in section 0.4.

Script: `scripts/mc_f12_station_refined.py --run-on 2026-11-17 --cache-dir <live cache>`.
Record: `artifacts/mc_f12_station_refined_2026-11-17.json`.


## 8. Results of section 7's run (written after it; no departure from section 7)

`scripts/mc_f12_station_refined.py --run-on 2026-11-17 --cache-dir <live cache> --twice`. Record:
`artifacts/mc_f12_station_refined_2026-11-17.json`.
- **Clean run: GREEN on I1, I2 and I4** (I1 0 cells, I2 0 cells, `--twice` identical). It did not crash.
  No threshold, plant or rule was changed after a figure was seen.
- **Plants:**
  - `--plant-cm-form`: I1 RED on 108 cells.
  - `--plant-skip-small`: I2 RED on 68 cells.
  - `--plant-double-min`: R8 FAIL. **That verdict is not discriminating on its own**, because the clean R8
    also fails (below). Per instrument the plant is caught: the maximum gap moves from USD 0.000031 to
    2.000031 on EURUSD, from 0.000023 to 2.000004 on XAUUSD, and from 0.068 to 0.411 on AMD and SPY.
  - Records `.planted-*.json`.

**M1-J at USD 5,000, 108 IBKR cells (RJ):**

| judge | passes | lenient flips | strict flips | median signed shortfall |
|---|---|---|---|---|
| **J** = (a) registry at the order's value + constant mix | **74** | **1** | 0 | 0.0 bp |
| Jd = (a) decomposed + constant mix | 74 | 1 | 0 | 0.0 bp |
| T = today: (c) linear + `p ln(1+r)` | 56 | 8 | 1 | 0.0 bp |

**RJ = J.** 74 is at least 56 + 5, and 1 lenient flip is no more than 8. The refined pair, on one stream,
clears today's.

**M7, J judged at the size it is told, against the book at that size, non-ruined cells (R7):**

| N | passes | median \|shortfall\| | R7 |
|---|---|---|---|
| 1,000 | 44 / 71 (0.62) | 27.4 bp | fails |
| 2,500 | 66 / 84 (0.79) | 12.6 bp | fails |
| 5,000 | 74 / 104 (0.71) | 10.4 bp | fails |
| 12,500 | 98 / 108 (0.91) | 3.8 bp | fails |

**R7 fails at every size, so the claim "(a) is exact at the size it is told" is WITHDRAWN from the ask.**
Sections 2, 3 and 5's "exact (0 bp)" were a median of SIGNED shortfalls, which cancel across cells; the
absolute figure is 10.4 bp at 5,000. Jd's figures are within 0.5 bp of J's.

**M8, the decomposed form (R8): FAIL.**
- Maximum gap per order: AMD USD 0.068, SPY 0.068 (both at a USD 10,000 order), EURUSD 0.000031,
  XAUUSD 0.000023.
- The fx and metal schedules are affine (a USD 2.00 minimum plus a rate), so F + k v reproduces them.
- The US names are not affine above USD 5,000.
- **So the build must resolve the registry at each order's value, not a two-point decomposition.**
  Section 6's pre-mortem holds, with the method changed: a decomposition that is not the registry's own
  shape is the second copy of a rate that R-002 forbids.

**M6 (R362): unchanged.** Today's form is biased on 62 of 135 cells (median -7.75 bp a year), the constant
mix on 19 (median 0.0), and the constant mix is closer on 114. **R362 = (a).**

**M9, ruin (unbanded):** 37 / 24 / 4 / 0 of 108 books at USD 1,000 / 2,500 / 5,000 / 12,500.

**M10, CL-559 (descriptive, no decision):** J minus T at 5,000 has a median of -2.9 bp a year, IQR -60.1
to +3.0, n = 108. The refined pair is lower than today's on most cells, and much lower on a quarter of
them: today's charge flatters the station there.

### 8.1 Post-hoc diagnostic (after the run, decides nothing): why R7 fails

At N = 5,000 on the 104 non-ruined cells, by the M1 clause each fails:
- 74 pass both clauses;
- 28 fail the shortfall clause only;
- 2 fail both.

Tracking error is not the cause (median TE / σ 0.012). The COST component alone, the judge's charge minus
the book's, has a median absolute gap of 8.3 bp a year (max 874 bp).

The reading, which is an explanation and is not tested: the judge charges every order at the fixed notional
N, while the book trades `target x equity`, whose equity drifts with the path. A book that has grown pays its
minimum over a larger order, and one that has shrunk over a smaller one, toward ruin. **So (a) is right in
kind but charged at the wrong size.** It is not exact at a fixed notional, because the book is not at one.

**A refinement this finds, not adopted here:** (a+), charge each order at the registry for
`|dp| x E_t`, where E_t is the judge's own running equity (N compounded by its own net stream). It owes its
own pre-registration and run before it can enter an ask (Hussain's order: refine, then simulate).

### 8.2 What section 5's asks become

- **R-CL361-1:** (a) over (c) STANDS on RJ (74 against 56 passes, 1 against 8 lenient flips, on one stream
  with CL-362).
  - The rationale "exact at its notional" is withdrawn.
  - The build resolves the registry at each order's value (R8).
  - (a+) is the open refinement. Whether the ask waits for it is the coordinator's call, stated.
- **R-CL362-1:** (a) stands (R362).
- **R-CL559-1:** leave 814 standing, unchanged. M10 says today's charge flatters the station by a median of
  2.9 bp and by over 60 bp on a quarter of cells; this is descriptive, and it is the reason the re-read uses
  the ruled object.

## 9. Third pre-registration: (a+), the per-change charge at the judge's running equity

*Dated 2026-11-17, written and committed BEFORE any code for (a+) exists and before it runs. It refines
section 8.1's finding, as amos-assistant directed ("option 2": run the known refinement before the asks
go to Hussain). Not edited after its commit except by dated strike.*

### 9.1 The option

- **J+ = (a+) + the constant mix.** Each change d of p-bar after bar k is one order of value
  ~~`v = |d| x E_k`, charged `registry(v) / E_k`~~ `v = |d| x E_{k-1}`, charged `registry(v) / E_{k-1}`, where E_{k-1} is the equity at the start of bar k *(struck and corrected 2026-11-17, BEFORE any code for (a+) existed or ran: E_k includes net_k, which includes this very charge, so it is circular; I7 below already defined the charge on E_{k-1})* (per side, at the order's own value, as J).
- E_k is the judge's OWN running equity: `E_0 = N`, then `E_k = E_{k-1} x exp(net_k)`, where net_k is the
  judge's own net log return of bar k. It reads only the judge's own stream, never the book's, and only
  bars up to k.
- The ruin floor applies to E as it does to the book (0.1% of N): at or below it, the judge books the loss
  to the floor and stops.
- J (section 7) and T run beside it unchanged, on the same harness and cells, run day 2026-11-17, with the
  live cache read-only.

### 9.2 Metrics and decision rules, fixed now

- **M1+ at 5,000 (108 IBKR cells):** J+, J and T against the book, by section 0.3's pass rule and flips.
- **M7+:** J+ judged at N against the book at N for each N in {1,000; 2,500; 5,000; 12,500}, non-ruined
  books, by R7's criterion: a pass share of at least 95% and a median |shortfall| of at most 1 bp a year.
- **R9 (which is recommended to Hussain): (a+) over (a)** if ALL of these hold:
  - at N = 5,000, J+'s M7 passes are at least J's + 5;
  - J+'s median |shortfall| at 5,000 is lower than J's;
  - J+'s M1+ lenient flips are no more than J's.

  Otherwise **(a)** is recommended, with J+'s figures reported.
- **RJ+:** J+ against T by section 7's RJ (at least T + 5 passes, no more lenient flips).
- **R7+:** the claim "exact at the book's running size" is made for J+ at an N only if M7+ meets R7's
  criterion there. Otherwise it is not made.

### 9.3 Invariants and plants

- **I1** (section 7's: J equals T on the 0/1 path) and **I2** (J's orders equal the book's) carried, with
  their plants (`--plant-cm-form`, `--plant-skip-small` at 0.30).
- **I6 frozen twin:** J+ with E held at N on every bar equals J to 1e-12 a bar.
- **I7 causal charge:** each of J+'s per-bar charges equals `registry(|d| x E_{k-1}) / E_{k-1}`
  recomputed independently from J+'s own emitted stream, to 1e-12. Plant `--plant-peek`: the charge uses
  E_k, the equity after the bar it is charged in. I7 must read RED.
- **I4** `--twice` identical. No randomness, no seeds.
- **Void rule (section 7.2), unchanged:** a crash or a harness RED on the clean run voids it. It is
  recorded, and a new dated pre-registration is committed before any rerun. Nothing is changed after a
  figure is seen.

Script: `scripts/mc_f12_station_refined.py --aplus --run-on 2026-11-17 --cache-dir <live cache>`.
Record: `artifacts/mc_f12_station_aplus_2026-11-17.json`.

## 10. Results of section 9's run, (a+) (written after it; no departure from section 9 as corrected at c36fb1a4)

`scripts/mc_f12_station_refined.py --aplus --run-on 2026-11-17 --cache-dir <live cache> --twice`. Record:
`artifacts/mc_f12_station_aplus_2026-11-17.json`.
- **Clean run: GREEN on I1, I2, I6 and I7, `--twice` identical.**
- **Plants:** cm-form RED on I1 (108 cells), skip-small RED on I2 (68), peek RED on I7 (364 cell-size
  pairs). Records `.planted-*.json`.
- Section 9.1 was corrected (E_k to E_{k-1}) before any (a+) code existed, by dated strike at c36fb1a4.
  That is the only change to section 9.

**M1+ at USD 5,000, 108 IBKR cells:**

| judge | passes | lenient | strict |
|---|---|---|---|
| **J+ = (a+) + constant mix** | **105** | **0** | 0 |
| J = (a) + constant mix | 74 | 1 | 0 |
| T = today | 56 | 8 | 1 |

**M7+, judged at N against the book at N (non-ruined books):**

| N | J+ passes | J+ median \|shortfall\| | J passes | J median \|shortfall\| | R7+ for J+ |
|---|---|---|---|---|---|
| 1,000 | 70 / 71 (0.986) | 1.06 bp | 44 / 71 | 27.4 bp | fails (1.06 > 1.0) |
| 2,500 | 83 / 84 (0.988) | 0.86 bp | 66 / 84 | 12.6 bp | holds |
| 5,000 | 104 / 104 (1.000) | 0.79 bp | 74 / 104 | 10.4 bp | holds |
| 12,500 | 107 / 108 (0.991) | 0.51 bp | 98 / 108 | 3.8 bp | holds |

**The pre-registered rules, applied:**
- **R9 = (a+).** 104 is at least 74 + 5; 0.79 is below 10.4; 0 lenient flips is no more than 1.
- **RJ+ holds.** 105 is at least 56 + 5, and 0 lenient flips is no more than 8.
- **R7+:** the claim "exact at the book's running size" may be made at 2,500, 5,000 and 12,500. It is NOT
  made at 1,000, where it misses the 1 bp criterion narrowly, as found. Books there are ruined on 37 of 108
  cells (M9) and are excluded from M7+.

**Reading.** Section 8.1's diagnosis is confirmed by a pre-registered run, not only post hoc: the residual
of (a) was the charge's fixed notional. Charging each order at the judge's own running equity removes it.
The build of (a+):
- resolves the registry at each order's value (section 8, R8), at `|dp| x` the station's running equity;
- reads only the judge's own past stream, so it is causal (I7);
- with equity frozen, reduces exactly to (a) (I6).

### 10.1 The three asks, final

- **R-CL361-1: recommend (a+)**, with R-F102-1 confirmed as is: each change of p-bar is one order, charged
  at the registry for `|dp| x E` (the judge's running equity, starting at the creation notional), on one
  stream with CL-362's form.
  - (a) is the fallback. It clears today's but carries a 10 bp median error.
  - (c), today's, is lenient on 8 cells.
  - (b), the band, is dropped (section 3).
  - It re-opens 814's "c/2 x the change ... and never more", which is why it is Hussain's.
  - Owed at the build: the pre-registered re-judge of the earlier note.
- **R-CL362-1: recommend (a)**, the constant mix (section 8: 114 of 135 closer; biased on 19 against 62).
- **R-CL559-1: leave 814 standing**, re-read on the ruled object at 8 or more priced instruments a family,
  with (a+) and (a).
- **Stated finding, not an ask:** minimums ruin 37 / 24 / 4 / 0 of 108 books at USD 1,000 / 2,500 / 5,000
  / 12,500.

## 11. Fourth pre-registration: the re-judge owed at the build (2a3f3a9c)

*Dated 2026-11-17, session A8. Written and committed BEFORE any re-judge harness code exists and before any
row is re-judged. amos-assistant: "Pre-register before running, and make the results cite the hash." Not
edited after its commit except by dated strike.*

### 11.1 What the build left open, found while selecting the rows (before any re-judge)

- The target list, frozen by `research/f12_station_open/rejudge_targets.py` (live `bg_failures.jsonl`,
  read-only), is in `research/f12_station_open/rejudge_targets_2026-11-17.jsonl`. It holds **32 rows**:
  - 3 G1 passes: AZN.US stoch_rsi, TSM.US stoch_rsi and 000660.KO breakout;
  - 29 rows that failed exactly one door: sample_sufficiency 27, kc3_fragility 1, cost_speed_limit 1.
  - R-F12-station-open-rows §6 counted 25 one-door rows on 2026-11-16. The 4 extra are rows appended
    since then whose `run_on` (the cell's data date in continuous mode) falls on or before the cutoff.
- **All 32 are `class_interim` cells.** None is registry-priced. Under the build's provisional reading
  (S10, addendum 1291), a cell the registry cannot price is charged its scalar as a rate. So **CL-361 does
  not touch any of the 32**, and only CL-362's form moves them.
- **The interim is size-aware.** `cell_cost.kind_interim(notional_usd=)` re-derives published commission
  minimums at any notional; 000660.KO's own basis reads *"minimum KRW 4000 = 6.15 bps at the notional,
  BINDS"*. The provisional therefore drops a minimum the estate has, on exactly the venues CL-361 concerns.
  Hence two readings, measured side by side.

### 11.2 The arms (every arm re-judged today, on identical inputs)

Each target is re-judged by `loop_background.judge_survivor` itself, in the sandbox and write fence of
`scripts/counterfactual_cost_rejudge.py`, never a copy of the judge:
- `judged_object="station"`;
- the cell's series truncated to the row's own data date;
- the loop's own labeller;
- the row's recorded round trip as `cost`;
- the family's candidate;
- scratch trial pools only.

Three arms differ ONLY in the station's arithmetic:
- **O (old):** `p ln(1+r)` and the linear `c/2 x |d|`. This is HEAD before 2a3f3a9c, reproduced in the harness
  by substituting the old form.
- **P (as built):** the constant mix, with the interim's scalar charged as a rate.
- **I (interim per order):** the constant mix, with each change charged at `kind_interim` re-derived at the
  order's value `|d| x E` (E the station's running equity from USD 5,000), half the round trip per side.
  It is (a+) applied to the interim's own size function. The registry is not involved.

### 11.3 Validity check, metrics and rules, fixed now

- **V0 (reproduction):** arm O must reproduce the row's recorded `g1_state` and its recorded failing door.
  - A row that does not reproduce is reported by name and excluded from the flip counts.
  - If fewer than 24 of the 32 reproduce (75%, chosen a priori), the run is VOID for flips. It is reported
    as VOID, and a new pre-registration precedes any rerun.
- **M1 flips:** for each pair (O→P, O→I, P→I), G1 PASSED↔FAILED and the targeted door PASSED↔FAILED,
  counted both ways, by row.
- **M2:** each one-door row's failing-door value under each arm (sample sufficiency's required versus
  available bars; the kc3 and cost-speed figures as the door records them).
- **Rule (adopted regardless of count, as R-F12-station-open-rows §9 pre-registered):** no flip count
  decides whether CL-361 or CL-362 stands; both are ratified. **The P-versus-I result decides only what
  goes to Hussain with the S10 provisional:**
  - if any G1 verdict differs between P and I, the ask is "charge the interim per order (I)" and P's
    leniency is named by row;
  - if none differs, the ask states that the two readings agree on every re-judged verdict, and
    recommends I on the grounds that it charges a minimum the estate already derives, with the M2
    magnitudes.
- **Determinism:** `--twice` must read identically. There is no randomness and there are no seeds.
- **Plants:**
  - `--plant-old-as-new`: arm P runs the old form, so O→P shows zero flips while M2 differs. A check must
    read RED.
  - `--plant-skip-min`: arm I is charged without its minimum, so the P→I magnitudes collapse to zero on
    000660.KO. A check must read RED.

Script (to be written after this commit): `scripts/mc_f12_station_rejudge.py --run-on 2026-11-17`.
Record: `artifacts/mc_f12_station_rejudge_2026-11-17.json`, citing build 2a3f3a9c and this section's
commit.

## 12. Results of section 11's run (written after it)

`scripts/mc_f12_station_rejudge.py --run-on 2026-11-17 --twice --workers 8`. Record:
`artifacts/mc_f12_station_rejudge_2026-11-17.json`. Build 2a3f3a9c, pre-registration 7c623f77.
- The judge ran from the live tree, after `code_equals_head` proved all 9 judge-path files blob-equal to
  HEAD; the proof is on the record.
- Plants: `.planted-old_as_new.json` and `.planted-skip_min.json`.

**Departures, each stated.**
- (1) A harness trial on 2 targets first wrote its record into `artifacts/`. That file was uncommitted
  and was moved out before any full run. `--limit` runs now write to `C:/t` only.
- (2) The check `interim_moves_some_door_value` was ADDED after the clean run and before either plant
  ran. Section 11.3 says skip-min must collapse "the P-versus-I magnitudes", but the check written first
  (`interim_minimum_seen`) reads the size function, which the plant does not touch.
  - The clean record predates the added check.
  - Computed from that record's own rows, it is GREEN: P and I differ on 2 rows (below).
  - No threshold, rule or row changed.

**Clean run.** It does not VOID, and `--twice` reads identically.
- Checks: `mix_moves_some_door_value` OK; `interim_minimum_seen` OK.
- **V0 reproduced 26 of 32** (the bar is 24). Excluded by name:
  - AZN.US stoch_rsi and TSM.US stoch_rsi: recorded as G1 passes, they re-judge FAILED under arm O on
    today's inputs. The cause is not identified, because the harness keeps no door for a passed row.
    This is a finding, not explained (R4 clause (b)).
  - BKNG.US breakout and DECK.US divergence: NOT HERMETIC (the fence refused a write).
  - HLTOY.US volume_spike and JD.US opex_week: StopIteration in the judge, on families that read
    auxiliary series.

**Flips (M1), on the 26 reproduced rows.**
- **O→P: one row, K.TO seasonality (S-BG-24740).** cost_speed_limit goes FAILED→PASSED, and with it G1
  FAILED→PASSED. The door's recorded threshold moves from 0.0616 to 0.0744: the constant mix raises
  the station's gross development Sharpe, which sets the ceiling (CL-362). Adopted regardless, as
  pre-registered. Later gates (KC4, gate 4) decide that cell in the loop.
- **O→I: the same one row.**
- **P→I: none.**
- Sample sufficiency flips nowhere. Its MinTRL falls from O to P on every row with a finite figure (for
  example SIVR.US divergence 4h from 224,825 to 99,870 bars, and RL.US rsi2_trend from 28,430 to
  18,455), and no row crosses its available bars.

**P versus I (M2).** No G1 or door verdict differs. Door values differ on exactly the two KRW-listed
cells, where the interim's KRW 4,000 minimum binds at the orders the station places:
- 068270.KO stretch_reversion: MinTRL 24,664 (P) against 44,193 (I);
- 207940.KO stretch_reversion: MinTRL 5,139 (P) against 6,646 (I).

Every other cell's interim is proportional at the orders placed, so P equals I there to the last digit.

**Plants.**
- `--plant-old-as-new`: `mix_moves_some_door_value` FAILS (O→P 0 moves). RED, exit 1.
- `--plant-skip-min`: `interim_moves_some_door_value` FAILS (P→I 0 moves). RED, exit 1.

**The rule, applied (section 11.3).**
- No G1 verdict differs between P and I. So the ask states that the two readings agree on every
  re-judged verdict, and recommends **I**: it charges a minimum the estate already derives
  (`kind_interim`) instead of dropping it. The magnitudes are the two KRW cells above.
- CL-361 and CL-362 stand, as ratified. The one flip, K.TO, is CL-362's, toward PASSED, and is reported
  rather than undone.

**Agreement:**
- Code, ruling and measurement agree that the constant mix raises MinTRL-relevant Sharpe and moves no
  sufficiency verdict on these rows.
- They DISAGREE on one row (K.TO): CL-362 moves a door from FAILED to PASSED. This is exactly the
  direction R-F12-station-open-rows §9 named as a possibility ("could move them either way").
