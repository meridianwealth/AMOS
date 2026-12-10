# R-CL96-1 — a revisited cell's holdout boundary: fixed at the reservation, or rolling with the series (four steps)

F62 / CL-1269 (the measurement) and CL-96's open question R-CL96-1, session A7, worktree wt-A7, 2026-12-10.
amos-assistant, 2026-12-10: *"F62 is in the creation batch B-2026-12-10 he approved today ("yes"), so carry
on: R-CL96-1's four steps for CL-1269, then the PROVISIONAL build with its break-test to me."* The question
was first framed in `research/R-CL96-boundary-owner-callers.md` (f896bbe9), sections Classification and
Reconciliation, and corrected under addendum 1363: record-only is an addendum-718 PROVISIONAL, and the real
ask goes to Hussain only after these four steps.

**Four-step: step 1 of 4**

**Four-step: step 2 of 4**

**Four-step: step 3 of 4**

## 1. Step 1 — each option, broken alone on our stores

### The question

`scripts/loop_background.py` `run_cell_pipeline` cuts every visit of a cell at
`dev_n = boundary_for_dated(dated).index` (75% of TODAY's series), and `judge_survivor` cuts its own
`dated` the same way (`dev_n = boundary_for_dated(dated).index`, inside its grid loop). The cell's FIRST
visit wrote a reservation (`reserve_dated`, R-L02-1, ledger 1f14895b), once per (instrument, interval),
never re-written. On a revisit the series has grown, so the caller's boundary moves past the reserved one.
`holdout_reservation.check` says MISMATCH, and `run_pilot(..., reservation_mode="record")` runs anyway
(R-L02-1: *"RECORDING only"*). Which boundary should a revisit use?

### Measured (derived from data, 2026-12-10, live root `data/trials/`; `research/measure_cl1269_boundary.py`, output `research/measure_cl1269_boundary.out.jsonl`)

`kc4_pool.jsonl` (265,429 lines, read in full), the first RESOLVED row of every `pilot adjustment` dated
2026-12-08 or later. Each was replayed against `holdout_reservations.jsonl` (1,247 rows):

| Verdict | Pilots | What it is |
|---|---|---|
| VERIFIED | 20 | the caller's boundary equals the reservation's |
| MISMATCH | 51 | the caller's boundary is later than the reservation's in **51 of 51**: 5 to 769 bars over, median 34 (15m 16, 1d 11, 8h 10, 4h 9, 1h 5) |
| UNVERIFIED | 36 | *"no reservation on record"*, though **36 of 36** had a reservation written before the pilot ran |

**The 36 UNVERIFIED are the old release, not a live gap (routed, R4 step 5).** All 36 count trades
*"from return runs (approximation)"*, and none of the 71 others do. Only code before F198 (CL-38,
`in_sample_positions`) and CL-96 (b774e03f, the `reservation=` hand-over) counts that way.
`git merge-base --is-ancestor b774e03f 9af1181` says NOT IN: release r20261118-9af1181 lacks the wiring.
r20261207-0ba5bb7, adopted 2026-12-08 (`release_acts.jsonl` seq 14, ADD-1651), has it. The 36 are dated
2026-12-08 01:00 to 07:30, and there are none after. CL-1269's *"36 more ran with no reservation on
record"* is therefore the pre-adoption release's last runs. A15's R12 count (79 pilots: 16 / 27 / 36) is
the same window cut at 2026-12-09 07:00. This count runs to 2026-12-10, adds 28 later pilots, and is
consistent with it.

**The live gap is the MISMATCH: 51 of the 71 pilots on the wired release (72%) ran on a boundary past
the reserved one.**

**How many moved bars had already been READ as holdout.** A judge read is a RESOLVED `held-out batch`
row. Its basis names its strategy, and the strategy's own rows name the (instrument, interval). That gives
7,353 judge reads over 1,352 keys. For each MISMATCH pilot, the reads on its key after the reservation
and before the pilot:

- **8 of 51**: a judge had read that key's holdout, bars [reserved, caller) included, and this pilot then
  FITS on those bars (`read-then-trained`);
- **43 of 51**: no judge read in between. The moved bars were reserved but never looked at (`never-read`).

**Stated limit:** this is the key-level read, not a bar-level one. A judge that read the key read from
ITS OWN boundary, which on a revisit is itself past the reservation. "Read" therefore means the holdout
the judge took contained those bars, which holds whenever its boundary was at or before the caller's.

### The options, each broken alone on these stores

**O1 — rolling, recorded (today, the PROVISIONAL in force).** Each visit cuts at 75% of today's series,
and the MISMATCH is written on the verdict.
- Breaks: bars reserved as holdout enter development on 51 of 71 revisits. In 8 of them a judge had
  already read those bars. A later judge verdict on that key stands on a holdout whose first part was
  read by an earlier look (Dwork et al. 2015's reuse). The record says so, and nothing acts on it.
- Holds: refuses nothing, and needs no change.

**O2 — refuse the pilot on MISMATCH** (`reservation_mode="enforce"`, I46's original contract).
- Breaks: it refuses **51 of 71** wired pilots (72%), rising toward every revisit as the series grow.
  Every cell is effectively visited once. That is the 96% R-CL96 measured on daily caches, now confirmed
  on pilots.
- Holds: no reserved bar is ever trained on.

**O3 — fixed: every visit cuts at the RESERVED boundary**, the pilot and the judge both, so the holdout
is [reserved, today) and grows.
- Cost measured: development shrinks by at most **1.3%** (the largest `over / caller`), and the holdout
  share today is **25.05% to 25.98%** (median 25.61%) against §46.9's *"at least 25%"*. Nothing is refused.
- Breaks: the judge's holdout always INCLUDES the bars earlier looks read. That is reuse again, but now
  on a fixed candidate (development unchanged means the same grid winner). Whether a fixed candidate on
  a re-read holdout inflates the cumulative false pass less or more than O1's moving candidate is not
  answerable from the store. **It is the simulation's question (step 4).**
- Breaks (long run): the holdout share drifts up as the series grows. At today's growth it stays near
  25% for months. A series that doubles would hold a 62.5% holdout. No bound is set here; a cap would be
  a new number.

**O4 — fixed development, judged on FRESH bars only** (after the newest series end any judge on the key
read).
- Breaks: fresh bars since the reservation are **6 to 1,025**, median **45**: a median **3.1%** of
  O1's holdout. Under §46.9's 25% floor almost every revisit is thin, so in effect this is O2 with a
  record.
- Holds: no reused look and no trained-on read.

**O5 — roll the reservation** (re-reserve per series end, keyed `series_end`, which `lookup` already
supports).
- Breaks: it makes O1's moved boundary VERIFIED by writing a new record after the fact. That is the
  mechanism `reserve`'s own refusal names: *"resizing the split after the fact — the mechanism §46.9's
  split exists to prevent"*. It re-opens R-L02-1's "never re-written".
- Holds: nothing O1 does not.

**Not routed here (stated, not claimed):** 7,353 judge reads over 1,352 keys is about 5.4 holdout reads
per key, because many families read one (instrument, interval) holdout. That is key-level reuse
whichever boundary rule holds. Whether the trial counting (KC4 / SPA) prices it is a separate question.
It is not measured here, and it is not a defect claim.

## 2. Step 2 — every source in full text, graded

Read by a research-leg agent on 2026-12-10, fetched again in this run. The depth is stated on each row.
Grades follow addendum 411's scale. Earlier gradings of the same sources in this estate:
`research/R-CL285-presample-seam.md` §6 (Hansen & Timmermann, Inoue & Kilian), `research/R-CL774-gate/sources.md`
(Arnott et al., Bailey et al.) and `research/R-CL1065-2-readback-audit-four-steps.md` (Roelofs, ABSTRACT then;
full text now).

### Sources used

| Grade | Source | What it says (verbatim) | Scope | Bearing on fixed (O3) vs rolling (O1) |
|---|---|---|---|---|
| A | Hansen & Timmermann 2012, "Choice of Sample Split in Out-of-Sample Forecast Evaluation", CREATES RP 2012-43, https://repec.econ.au.dk/repec/creates/rp/12/rp12_43.pdf (full text) | "When the sample split is viewed as a choice variable, rather than being fixed ex ante, we show that very large size distortions can occur for conventional tests of predictive accuracy. Spurious rejections are most likely to occur with a short evaluation sample, while conversely the power of forecast evaluation tests is strongest with long out-of-sample periods." §2.1.1: tests "are only valid provided that ρ is predetermined and not selected after observing the data". Table 2: 5% tests "conducted at all split points between 10% and 90% of the sample, reject 15% of the time" | nested linear regressions, MSE, stationary; the model is held fixed and only the split is mined; no growing evaluation sample | for O3: the split is fixed ex ante, and a longer holdout has more power. Against reading too much into it: a mechanical 75% rule is predetermined too, and our O1 does not pick the split after looking |
| A | Arnott, Harvey & Markowitz 2019, "A Backtesting Protocol in the Era of Machine Learning", J. Financial Data Science 1(1):64-74, https://people.duke.edu/~charvey/Research/Published_Papers/P138_A_backtesting_protocol.pdf (full text; Arnott chairs Research Affiliates and Harvey is a partner there, and the firm sells investment management) | #3: "The training sample needs to be justified in advance. The sample should never change after the research begins." #5: "It may be tempting to tweak the model, especially as a means to improve its fit in recent, now in-sample, data. ... they will generally lead to further overfitting of the model". #4: "Researchers have lived through the hold-out sample ... no true out-of-sample data exist" | prescriptions, no measurement | against O1 on its letter: bars that were holdout become "now in-sample" and the candidate refits to them. Against O3 as well: a holdout already read has been "lived through" |
| A | Bailey, Borwein, López de Prado & Zhu, "The Probability of Backtest Overfitting", J. Computational Finance 20(4), 2017, https://www.davidhbailey.com/dhbpapers/backtest-prob.pdf (full text, the authors' Feb 2015 revision) | "If the OOS is taken from the end of a time series, we are losing the most recent observations, which often are the most representative going forward." "The hold-out method does not take into account the number of trials attempted before selecting a particular strategy configuration" | the remedy (CSCV) scores a selection process and is no revisit rule | against O3: a fixed end-holdout keeps the newest bars out of development. Against both: neither counts trials |
| A | Dwork, Feldman, Hardt, Pitassi, Reingold & Roth 2015, "Generalization in Adaptive Data Analysis and Holdout Reuse", arXiv 1506.02629, https://arxiv.org/abs/1506.02629 (the NIPS companion to Science 349; partial: the first 100,000 of 158,826 characters) | "Reusing a holdout set adaptively multiple times can easily lead to overfitting to the holdout set itself." "If the set of all tested hypotheses is known and independent of the holdout set, then it is easy to account for such multiple testing." "However such static approaches do not apply if the estimates or hypotheses tested on the holdout are chosen adaptively" | i.i.d. samples, a holdout of fixed size, nothing on bars that migrate into training | **separates the two failures.** O3 keeps development unchanged, so the candidate is the same and is chosen independently of the holdout: the "static" case, which multiple-testing accounting covers. Under O1 a later candidate is fitted on bars an earlier look read: "chosen adaptively" if the earlier verdict fed the refit. Our loop refits mechanically (the dev-Sharpe winner), but the estate's family and convention changes between visits are adaptive |
| A, ARGUES THE OTHER WAY | Roelofs, Fridovich-Keil, Miller, Shankar, Hardt, Recht & Schmidt 2019, "A Meta-Analysis of Overfitting in Machine Learning", NeurIPS 32, https://proceedings.neurips.cc/paper_files/paper/2019/file/ee39e503b6bedf0c98c388b7e8589aca-Paper.pdf (full text) | "Our study shows, somewhat surprisingly, little evidence of substantial overfitting." "our findings call into question whether common practices such as limiting test set re-use increase the reliability of machine learning." §1: outliers "usually have pathologies such as non-i.i.d. data splits or (effectively) small test sets." | Kaggle classification, i.i.d. splits, large test sets; excludes time series | against treating O3's re-reads as the larger danger. Its own exception is a non-i.i.d. split, which a time-ordered holdout is |
| A, ARGUES THE OTHER WAY | Recht, Roelofs, Schmidt & Shankar 2019, "Do ImageNet Classifiers Generalize to ImageNet?", ICML 2019, https://arxiv.org/abs/1902.10811 (partial: the first 100,000 of 206,098 characters) | "Our results suggest that the accuracy drops are not caused by adaptivity"; §5.1 caveat: the experiments "do not exclude all variants" | image classification, two benchmarks | the same direction as Roelofs |
| ~~A (abstract only)~~ | ~~Inoue & Kilian 2005, "In-Sample or Out-of-Sample Tests of Predictability: Which One Should We Use?", Econometric Reviews 23(4):371-402, https://ideas.repec.org/a/taf/emetrv/v23y2005i4p371-402.html~~ *(struck 2026-12-10: read at abstract depth only, so moved to NOT USED below; NOT USED, nothing above rests on it)* | ~~"results of in-sample tests of predictability will typically be more credible than results of out-of-sample tests"~~ | ~~predictive regressions; body not read in this run~~ | ~~argues that holding out costs power. It bears on the worth of a holdout, not on where its boundary sits~~ |

**Arithmetic (derived, not from a source):** under O1 the new holdout starts at 0.75·N₂, which is before the old
series end N₁ whenever N₂ < N₁ / 0.75, that is, for growth under about 33%. So O1's holdout ALSO contains
bars an earlier look read. Measured: a median 3.1% of it is fresh (step 1). **Both O1 and O3 re-read. Only
O1 also trains on read bars, and only O1 changes the candidate.**

**No source compares the two failures head-on.** A search for one ("holdout reuse time series growing data
fresh holdout re-split") returned only vendor and tutorial pages (grade C at best). None was used. The
comparison is therefore the simulation's (grade E).

### NOT USED (not read in full text, or known second-hand only)

- NOT USED: Inoue & Kilian 2005, Econometric Reviews 23(4):371-402, https://ideas.repec.org/a/taf/emetrv/v23y2005i4p371-402.html: abstract only in this run (dated 2026-12-10; moved here from the table). It bears on the worth of a holdout, not on its boundary.
- Tashman 2000, IJF 16(4):437-450: ScienceDirect 403; no abstract on IDEAS or Semantic Scholar. A snippet
  says it favours rolling-origin evaluation, but that was not verified, and "rolling origin" there may mean
  only advancing the forecast origin. Nothing rests on it.
- Dwork et al. 2015, Science 349 itself (the arXiv companion above was read instead); Bailey et al. 2014,
  Notices AMS (403); Rossi & Inoue 2011 and Weiss & Kulikowski 1990 (citations only); Harvey & Liu 2015,
  Cerqueira et al. 2019, Mania et al. 2019, Blum & Hardt 2015: not fetched.

## 3. Step 3 — the options refined from steps 1 and 2, and the recommendation

### Dropped, with the step that broke them

- **O2 (refuse on MISMATCH)**: refuses 51 of 71 wired pilots (step 1), rising toward every revisit.
  Kept only as the single-look baseline in the simulation.
- **O4 (fresh bars only)**: a median 3.1% of the holdout is fresh (step 1). Under §46.9's 25% floor it is
  O2 with a record.
- **O5 (roll the reservation)**: it re-opens R-L02-1's *"never re-written"* and is the act `reserve`'s
  refusal names. It is a settled ruling re-opened, item 6 of the pre-adoption checklist.

### Refined

**O3' — fixed at the reservation, LOCATED and CONFIRMED, one boundary for every stage of the visit.**
- The visit's development count is the reservation's `boundary_index`. It is used only when today's
  `dated` CONFIRMS it: the bar at that index carries the reservation's `boundary_date`, and the bar at
  `total_bars - 1` carries its `series_end`. Together these prove the series only grew at its end.
  The refinement comes from step 1: `boundary_date` is date-only, so for 15m to 8h series an index with
  no confirmation could fall on a different bar if the head was trimmed or the label set changed.
- Unconfirmed or absent: today's rolling boundary, with the state written on the verdict as UNLOCATED or
  UNVERIFIED (O1's record). Nothing is refused, so the record-only rule (R-L02-1) holds wherever the
  reservation cannot be trusted.
- **One boundary for every stage**: the screen (`development_bars`), the pilot (`holdout_start_index`),
  the judge's grid and station (`judge_survivor`, `station_doors.build`) and the screen calibration's
  thin flag all read the visit's ONE boundary. Today each recomputes its own, so a fixed pilot with a
  rolling judge would still train the judge's grid on read bars. Plant P1 below tests exactly that.
- The holdout share is recorded on the verdict (step 1 measured 25.05% to 25.98%). No cap is set, because
  a cap would be a new number in a decision path. A series that doubles would hold 62.5%; when the
  recorded share passes 50% that is a question for Hussain, not a rule.
- Trials: each revisit's judge read is already a registered `held-out batch` in the KC4 pool. Under O3' a
  repeat read of the same candidate is Dwork's "static" case, counted as a trial like any other.

**O1 — rolling, recorded (the PROVISIONAL in force).** Unchanged; the comparator.

### What separates them, and why the simulation decides

Step 2 gives no head-on comparison. Dwork's split predicts that O3' (a fixed candidate, static re-reads)
inflates cumulative false passes LESS than O1 (a moving candidate fitted on read bars). Roelofs and Recht
predict that neither inflates much. Bailey predicts that O3' costs power by keeping the newest bars out of
development. Step 1 bounds that cost at a development shrink of 1.3% or less, and O3' gives a LONGER
holdout. All three predictions can be checked in a simulation of null and edge cells revisited as their
series grow. That is step 4.

### Recommendation

**O3', PROVISIONAL, if step 4's pre-registered criteria hold.** Its basis:
- it honours the record R-L02-1 ruled ("written once, never re-written");
- it is the static case in Dwork's terms;
- Arnott, Harvey & Markowitz's "the sample should never change after the research begins" (A) says so on
  the letter;
- step 1's cost is a development shrink of 1.3% or less and no refusal.

If a criterion fails, O3' is not adopted, the PROVISIONAL stays O1, and the failure is the finding (R3).
This answers R-CL96-1 as **fixed, not refused**. It also answers CL-1269's second question:
R-L02-1's record-only stays for every reservation that cannot be confirmed. Its third question, whether
trials already run past the reservation are re-opened, is NOT recommended. The 8 read-then-trained pilots
are named in `research/measure_cl1269_boundary.out.jsonl`, and re-opening them is a governance act on
recorded trials, Hussain's.

## 4. Pre-registration (fixed before the gate is written; the gate is `scripts/mc_r_cl96_1_revisit_boundary.py`)

**Worlds.** One world is 400 cells, each visited V = 6 times as its series grows. Per seed: 20 worlds.

Input provenance (R1):
- 10% of cells are edge cells, 90% null: chosen a priori; an edge share large enough to read power at
  20 × 40 = 800 edge cells a seed.
- Start length N₀ ∈ {800, 1600, 3200} bars, uniform: chosen a priori, a 3 to 13 year daily span.
- Growth per revisit: uniform 0.5% to 3% of the current length. Derived from data: step 1's fresh bars
  were 6 to 1,025 against reserved totals of about 1,800 to 144,000 (0.1% to 2%), widened to 3% so the
  moved boundary is visible.
- Grid: M = 8 candidates. Bar returns are r = μ + √0.5·z + √0.5·e, with z common to the grid and e per
  candidate, σ = 1 (a priori: correlated variants, as a sweep grid is).
- Edge cells: one grid member has μ = 0.06 per bar (a priori: mid-range power at these holdout lengths,
  t ≈ 1.2 to 1.7).
- Grid replacement: at each revisit, with q = 0.3 the grid is redrawn (new e, same z). Chosen a priori;
  it models the estate's convention changes between visits, the adaptive element.
- Head trim: 10% of cells lose 1% to 5% of their head bars at a revisit (a priori). The reservation's
  index then no longer names the same bar.

**One visit.** The pilot and the judge take the boundary b by the policy. The candidate is the grid
member with the highest Sharpe on [0, b). The judge PASSES if that candidate's holdout t-statistic on
[b, N) is at least 1.645 (one-sided 5%, a stand-in for the judge).

**Policies.**
- O1, rolling: b = int(0.75·N).
- O3', fixed: b = the reservation's index when confirmed (the reserved boundary bar and the reserved end
  bar are unmoved), else O1's b (UNLOCATED).
- O2: visit 1 only, every revisit refused.

**Measured per policy:**
- FP: the share of null cells passing at least once over the 6 visits.
- POW: the same share for edge cells.
- TRAINREAD: visits whose development [0, b) contains a bar an earlier visit's judge read. For O3' it is
  counted on its confirmed (fixed) visits.
- UNLOCATED: O3' visits that fell back.

**Criteria** (every deciding one on every fixed and fresh seed):
- **C1 (deciding):** O3' FP ≤ O1 FP + 0.01. The fixed boundary does not inflate cumulative false passes
  beyond the rolling one; 0.01 is a priori, about 3 standard errors at 7,200 null cells.
- **C2 (deciding):** O3' POW ≥ O1 POW − 0.02. Power lost to the fixed development span is at most 2
  points (a priori).
- **C3 (deciding):** O3' TRAINREAD on its fixed visits is 0, and O1 TRAINREAD is above 0 (the hazard is
  reproduced, not assumed).
- **C4 (reported, not deciding):** O3' FP − O2 FP, the inflation from re-reading one holdout over
  revisits. This is key-level reuse, which no boundary rule removes (step 1, "Not routed here").

**Plants** (each must turn the gate RED):
- **P1:** the pilot fixed but the judge's own selection rolling (today's code, if only `run_pilot` were
  changed). It must break C3.
- **P2:** O3' with the confirmation removed (index only) under head trim. It must break C3.
- **P3:** "fixed" by re-reserving each visit (O5). It must break C3.

**Deciding inputs:** null_cells, edge_cells

Both are counted from the world grid before any visit is scored, and handed to
`prereg_feasibility.require_inputs` with the floor of 1.

**Seeds:** fixed 96 and 20261210; fresh, the ordinal of `--run-on`. GREEN = C1, C2 and C3 on every seed
(exit 0). Any deciding criterion failing is RED (exit 1).

## 5. Step 4 — results against the pre-registration (f636c918; gate c5048ada)

Run 2026-12-10, 20 worlds a seed (8,000 cells: 7,200 null and 800 edge). Seeds were 96, 20261210 and fresh
739960 (the ordinal of 2026-12-10). Records: `research/cl96_1/gate_seed96.json`, `gate_seed20261210.json`,
`gate_fresh.json`, and `plant_P1.json`, `plant_P2.json`, `plant_P3.json`. Feasibility (o4e) read
FEASIBLE before any visit was scored: null_cells 7,200, edge_cells 800. Disclosed in c5048ada's message:
one smoke run (seed 1, one world, not a seed of record) was seen before the gate was committed. Nothing
was changed after it.

| | 96 | 20261210 | 739960 (fresh) |
|---|---|---|---|
| FP, null cells passing at least once: O1 / O3' / O2 | 0.1446 / 0.1265 / 0.0500 | 0.1517 / 0.1335 / 0.0512 | 0.1435 / 0.1317 / 0.0499 |
| **C1** O3' ≤ O1 + 0.01 | pass | pass | pass |
| POW, edge cells passing at least once: O1 / O3' / O2 | 0.5887 / 0.5787 / 0.3025 | 0.6450 / 0.6288 / 0.3713 | 0.5863 / 0.5863 / 0.3187 |
| **C2** O3' ≥ O1 − 0.02 | pass (−1.0 pt) | pass (−1.6 pt) | pass (0.0) |
| **C3** visits trained on a read bar: O3' fixed / O1 | 0 / 40,000 | 0 / 40,000 | 0 / 40,000 |
| O3' visits fixed / UNLOCATED (head trimmed) | 43,870 / 4,130 | 44,075 / 3,925 | 44,030 / 3,970 |
| C4 (reported) O3' FP − O2 FP | 0.0765 | 0.0822 | 0.0818 |
| **Verdict** | GREEN | GREEN | GREEN |

**Plants, seed 96** (each must turn the gate RED): **P1** (pilot fixed, the judge's selection rolling)
RED, C3 40,000. **P2** (index with no confirmation) RED, C3 4,130, exactly the trimmed visits. **P3**
(re-reserve each visit) RED, C3 40,000. Each breaks C3 as pre-registered.

**What it shows.**
- **Dwork's split holds here.** The fixed boundary inflates cumulative null false passes LESS than the
  rolling one, by 1.2 to 1.8 points on every seed.
- **Bailey's power cost is within the pre-registered 2 points** (0 to 1.6).
- **O1 trains on read bars at every revisit.** O3' does so on no visit it calls fixed.
- **The confirmation is load-bearing.** Without it (P2), every head-trimmed visit trains on read bars.
  With it, those visits fall back to O1 and say so as UNLOCATED.

**C4, the finding that is not this row's to fix.** Under EITHER boundary, revisiting a cell lifts its
cumulative null false pass from the single-look 0.050 (O2) to 0.13 to 0.15: ~~about 2.6 to 3 times.~~ *(struck 2026-12-10, session A7, from the records: O3' / O2 is 2.53, 2.61 and 2.64, and O1 / O2 is 2.89, 2.96 and 2.88; corrected:)* about 2.5 to 3.0 times. Most of
that comes from the redrawn grids (q = 0.3, chosen a priori) judged on a largely re-read holdout. Step 1
measured about 5.4 judge reads per (instrument, interval) key on the store. **Whether the KC4 pool's trial
count already prices these re-reads is not measured here.** It is raised to amos-assistant as a question,
not logged as a defect (R4 clause (b): no routing has been run on it).

**Agreement:**
- All three legs agree that the reservation should fix the revisit's boundary for every stage:
  - the code's record (R-L02-1, written once);
  - the research (Arnott et al. "should never change", A; Dwork's static case, A);
  - the measurement (C1 to C3 on three seeds; step 1's cost of at most 1.3% of development).
- **They disagree on how much it buys.** Roelofs and Recht (A, i.i.d. only) predict little reuse harm.
  The simulation finds the fixed boundary's gain small (1 to 2 points), and finds the larger harm (C4) to
  be revisiting itself, which no boundary rule removes.

**Step 4 reads PASS: O3' is adopted PROVISIONAL**, as section 3 recommended.

*Dated line, 2026-12-10 (session A7):* the records above are also kept as gate records under `artifacts/`, where the readiness reader and the claim checker read them. They were re-run by the same gate at c5048ada with the same seeds, and are byte-identical to `research/cl96_1/` (line endings aside): `artifacts/mc_r_cl96_1_revisit_boundary_2026-12-10/gate_seed96.json`, `artifacts/mc_r_cl96_1_revisit_boundary_2026-12-10/gate_seed20261210.json`, `artifacts/mc_r_cl96_1_revisit_boundary_2026-12-10/gate_fresh.json`, `artifacts/mc_r_cl96_1_revisit_boundary_2026-12-10/plant_P1.json`, `artifacts/mc_r_cl96_1_revisit_boundary_2026-12-10/plant_P2.json`, `artifacts/mc_r_cl96_1_revisit_boundary_2026-12-10/plant_P3.json`. No figure changes.

## 6. Pre-registration 2 — a replication on new seeds, its records under `artifacts/` (fixed before it runs)

Why: section 5's records landed under `research/cl96_1/`, and the readiness reader (F2, R-CL951-1 o4e) reads
gate records under `artifacts/` at the results commit only. A later copy cannot cure that (2a5b7701 is the
results commit). The cure on record is a replication (A8's R-CL22-1, 6ee91395). Nothing else changes:
section 4's worlds, policies, criteria, plants and gate are kept, and so is the gate
`scripts/mc_r_cl96_1_revisit_boundary.py` at c5048ada.

**Deciding inputs:** null_cells, edge_cells

Both are counted from the world grid before any visit is scored, as in section 4.

**Seeds:** 9601, 9602 and 9603, fixed here before any of them is run. The plants run on 9601. GREEN = C1, C2
and C3 on all three seeds. The records go to `artifacts/mc_r_cl96_1_revisit_boundary_rep_2026-12-10/`.
If the replication reads RED where section 5 read GREEN, both stand and the disagreement is the finding.

## 7. Step 4 — results against pre-registration 2 (58f11b2f; gate c5048ada)

Run 2026-12-10, 20 worlds a seed. Records: `artifacts/mc_r_cl96_1_revisit_boundary_rep_2026-12-10/gate_seed9601.json`, `artifacts/mc_r_cl96_1_revisit_boundary_rep_2026-12-10/gate_seed9602.json`,
`artifacts/mc_r_cl96_1_revisit_boundary_rep_2026-12-10/gate_seed9603.json`, `artifacts/mc_r_cl96_1_revisit_boundary_rep_2026-12-10/plant_P1.json`, `artifacts/mc_r_cl96_1_revisit_boundary_rep_2026-12-10/plant_P2.json`, `artifacts/mc_r_cl96_1_revisit_boundary_rep_2026-12-10/plant_P3.json`. Each carries
the o4e feasibility block, read before scoring: null_cells 7,200 and edge_cells 800 a seed.

| | 9601 | 9602 | 9603 |
|---|---|---|---|
| FP: O1 / O3' / O2 | 0.1411 / 0.1283 / 0.0476 | 0.1424 / 0.1268 / 0.0503 | 0.1392 / 0.1239 / 0.0497 |
| **C1** O3' ≤ O1 + 0.01 | pass | pass | pass |
| POW: O1 / O3' / O2 | 0.5813 / 0.5938 / 0.3200 | 0.6038 / 0.6188 / 0.3350 | 0.5988 / 0.6000 / 0.3063 |
| **C2** O3' ≥ O1 − 0.02 | pass | pass | pass |
| **C3** trained on a read bar: O3' fixed / O1 | 0 / 40,000 | 0 / 40,000 | 0 / 40,000 |
| O3' UNLOCATED | 3,980 | 3,980 | 4,005 |
| C4 (reported) O3' FP − O2 FP | 0.0807 | 0.0765 | 0.0742 |
| **Verdict** | GREEN | GREEN | GREEN |

**Plants, seed 9601:** P1 RED (C3 40,000), P2 RED (C3 3,980, the trimmed visits), P3 RED (C3 40,000).

The replication agrees with section 5 on every criterion. O3' FP is below O1 by 1.3 to 1.6 points, and
power is equal or higher by up to 1.5 points. On these seeds O3''s longer holdout outweighs the smaller
development span, which section 5 read as a cost of up to 1.6 points. Taken together, the power difference
is inside ±2 points either way. ~~C4 is unchanged: revisiting lifts null FP about 2.6 to 2.9 times under either boundary.~~ *(struck 2026-12-10, session A7: the claim checker read it WRONG (verify run a9caf0b1). Recomputed from the three records: O3' FP / O2 FP is 2.70, 2.52 and 2.49, and O1 FP / O2 FP is 2.96, 2.83 and 2.80. Corrected:)* C4 is unchanged: revisiting lifts null FP 2.5 to 3.0 times under either boundary (2.5 to 2.7 under O3', 2.8 to 3.0 under O1).

**Agreement:** as section 5. **Step 4 reads PASS on six seeds: O3' is adopted PROVISIONAL.**

## 8. Pre-registration 3 — the replication again, the gate PINNED by blob (fixed before it runs)

Why: section 7's results stand on gate c5048ada, which was committed BEFORE pre-registration 2, and the
readiness reader (G1) accepts an earlier gate only when the pre-registration pins it by blob (F249 /
CL-1060). Sections 5 and 7 are not changed. This is a third run on new seeds.

The gate under test: `scripts/mc_r_cl96_1_revisit_boundary.py` at blob `3b16328502734aee7867e137eac4dbb445ab34d8`

Section 4's worlds, policies, criteria and plants are kept unchanged.

**Deciding inputs:** null_cells, edge_cells

Both are counted from the world grid before any visit is scored.

**Seeds:** 9611, 9612 and 9613, fixed here before any of them is run. The plants run on 9611. GREEN = C1, C2
and C3 on all three seeds. The records go to `artifacts/mc_r_cl96_1_revisit_boundary_rep2_2026-12-10/`.

## 9. Step 4 — results against pre-registration 3 (cb22f386; gate at blob 3b163285)

Run 2026-12-10, 20 worlds a seed. Records: `artifacts/mc_r_cl96_1_revisit_boundary_rep2_2026-12-10/gate_seed9611.json`, `artifacts/mc_r_cl96_1_revisit_boundary_rep2_2026-12-10/gate_seed9612.json`,
`artifacts/mc_r_cl96_1_revisit_boundary_rep2_2026-12-10/gate_seed9613.json`, `artifacts/mc_r_cl96_1_revisit_boundary_rep2_2026-12-10/plant_P1.json`, `artifacts/mc_r_cl96_1_revisit_boundary_rep2_2026-12-10/plant_P2.json`, `artifacts/mc_r_cl96_1_revisit_boundary_rep2_2026-12-10/plant_P3.json`. Each carries the o4e
block, read before scoring.

| | 9611 | 9612 | 9613 |
|---|---|---|---|
| FP: O1 / O3' / O2 | 0.1511 / 0.1344 / 0.0524 | 0.1485 / 0.1340 / 0.0524 | 0.1467 / 0.1250 / 0.0483 |
| **C1** O3' ≤ O1 + 0.01 | pass | pass | pass |
| POW: O1 / O3' / O2 | 0.5887 / 0.5837 / 0.3463 | 0.6025 / 0.5813 / 0.3225 | 0.5800 / 0.5775 / 0.3113 |
| **C2** O3' ≥ O1 − 0.02 | pass (−0.5 pt) | **FAIL (−2.12 pt; the bar is −2.00)** | pass (−0.25 pt) |
| **C3** trained on a read bar: O3' fixed / O1 | 0 / 40,000 | 0 / 40,000 | 0 / 40,000 |
| O3' UNLOCATED | 4,300 | 4,105 | 3,910 |
| **Verdict** | GREEN | **RED** | GREEN |

**Plants, seed 9611:** P1 RED (C3 40,000), P2 RED (C3 4,300, the trimmed visits), P3 RED (C3 40,000).

**Pre-registration 3 reads RED: C2 fails on seed 9612 by 0.12 points.** No criterion is changed after
seeing it.

**Across all nine scored seeds (sections 5, 7 and 9), reported, not a criterion:**
- C1 holds on 9 of 9: O3' FP is lower than O1's by 1.2 to 2.2 points.
- C3 holds on 9 of 9.
- C2 holds on 8 of 9. The power difference O3' − O1 is −1.0, −1.6, 0.0, +1.25, +1.5, +0.12, −0.5, −2.12
  and −0.25 points: a mean of about −0.3, a range of −2.1 to +1.5, and its sign varies with the seed.
- So the fixed boundary's power cost is near zero on average, but not bounded within 2 points on every
  seed. Bailey et al.'s concern (the newest bars kept out of development) is real at the margin.

**What this means for the recommendation (R3: where the verdict does not move, that is the finding).**
O3' passes the two criteria it exists for (C1 false passes and C3 no training on read bars) everywhere.
It fails the cost bound once, marginally. Under this note's own rule (section 3, *"If a criterion fails,
O3' is not adopted, the PROVISIONAL stays O1"*), and as with R-CL1099-1's O3' (results 07d0c65d), **O3' is
NOT adopted by these four steps and nothing is built.** The trade is put to Hussain as R-CL96-1:
- (a) O3', fixed and confirmed: about 1.5 points fewer cumulative false passes, and no training on read
  bars, against a power change of about −0.3 points on average and down to −2.1 on a bad seed;
- (b) O1, rolling and recorded (in force).

The recommendation is still (a), with the cost stated. Whether a −2.1-point power tail is acceptable is a
tolerance chosen a priori in section 4 that the data has now touched. Re-setting it is his, not this
note's.

## 10. Pre-registration 4 — section 9 reproduced through a wrapper, so the gate under test is held to G1 (fixed before the wrapper is written)

Why: G1 (F249 / CL-1060) accepts the pinned gate only when the test has a gate of its own, committed alone
after the pre-registration. No new seeds are drawn, so section 9's RED is not re-mined. The wrapper
`scripts/mc_r_cl96_1_rep_wrapper.py` runs the gate under test on EXACTLY section 9's seeds and plants and
writes the records again.

The gate under test: `scripts/mc_r_cl96_1_revisit_boundary.py` at blob `3b16328502734aee7867e137eac4dbb445ab34d8`

Section 4's criteria are kept, and the wrapper's verdict is the gate's verdict on each seed.

**Deciding inputs:** null_cells, edge_cells

Both are counted from the world grid before any visit is scored.

**Seeds:** 9611, 9612 and 9613; the plants on 9611. Expected: records identical to section 9's, and the
verdict RED on 9612 (C2). A different record is itself a finding (non-determinism). The records go to
`artifacts/mc_r_cl96_1_revisit_boundary_rep3_2026-12-10/`.

## 11. Step 4 — results against pre-registration 4 (a11f3155; wrapper 1018c100, gate under test at blob 3b163285)

Run 2026-12-10. The wrapper exited 1. Seeds 9611 GREEN, **9612 RED (C2)**, 9613 GREEN; plants P1, P2 and
P3 RED. Every record is byte-identical to section 9's (line endings aside): `artifacts/mc_r_cl96_1_revisit_boundary_rep3_2026-12-10/gate_seed9611.json`,
`artifacts/mc_r_cl96_1_revisit_boundary_rep3_2026-12-10/gate_seed9612.json`, `artifacts/mc_r_cl96_1_revisit_boundary_rep3_2026-12-10/gate_seed9613.json`, `artifacts/mc_r_cl96_1_revisit_boundary_rep3_2026-12-10/plant_P1.json`, `artifacts/mc_r_cl96_1_revisit_boundary_rep3_2026-12-10/plant_P2.json`,
`artifacts/mc_r_cl96_1_revisit_boundary_rep3_2026-12-10/plant_P3.json`. Each carries the o4e block, read before scoring. The figures are section 9's table.

**Pre-registration 4 reads RED, as expected:** section 9 is reproduced, and the gate is deterministic.
Section 9's conclusion stands. O3' is NOT adopted by these four steps and nothing is built. R-CL96-1
goes to Hussain as (a) O3', with its cost stated (C1 and C3 on 9 of 9 seeds; C2 on 8 of 9, failing by
0.12 points; power difference about −0.3 points on average, worst −2.1), or (b) O1 (in force).
Recommended: (a).

**Agreement:**
- The code's record (R-L02-1), the research (Arnott et al., A; Dwork's static case, A) and the
  measurement (C1 and C3, 9 of 9) agree that the reservation should fix every stage of a revisit.
- They DISAGREE on its cost. Bailey et al. (A) predicts lost power, and the simulation finds it near zero
  on average but past the a-priori 2-point bound on one seed of nine. That disagreement is the ruling.

*Dated note, 2026-12-10 (session A7), routed at amos-assistant's request; it narrows sections 5 to 11 and changes no criterion or verdict:* **the simulation judged every revisit, and the estate does not.** CL-140's holdout discipline (addenda 642 and 643; `adaptive_apex/research/holdout_discipline.py` `decide`, asked before the judge in `scripts/loop_background.py` `run_cell_pipeline`) makes a cell's first read its verdict of record, never re-judges a PASS, and retries a FAIL only on a MinTRL-sized block of new data, counted as a trial. Measured on the live `data/loop_state/bg_failures.jsonl` (7,082 rows): 1,474 rows carry a holdout-discipline decision, of which 1,469 are FIRST_READ, 1 is RETRY_ALLOWED and 4 are PRESAMPLE_RETRY; no row of `bg_passes.jsonl` (57 rows) carries a retry. So:
- C4's 2.5 to 3.0x inflation is a world WITHOUT that gate. In the estate a re-read cannot add a pass, and `pool_deflation.py` leaves re-reads out of the count by the same ruling (*"A cell counts once ... addendum 642 rules re-reads out of the count"*). The KC4 question routes at R4 steps 2 and 6 and does not survive as a defect claim.
- C1's and C2's magnitudes (false passes 1.2 to 2.2 points lower, power down to -2.1) apply only to JUDGED revisits, which the gate makes rare. What every revisit still does under O1 is fit its PILOT on bars reserved as holdout (51 of 71). In step 1's 8 read-then-trained cases, the read was by a judge of ANY family on the (instrument, interval) key, while the discipline is per (instrument, family, interval). That is a cross-family flow, weaker than a cell re-reading its own holdout.
- The recommendation, (a) O3', is unchanged: it is the reading that honours the reservation R-L02-1 ruled. Both its benefit and its cost are smaller than sections 5 to 11 read.

**Simulation leg:** scripts/mc_r_cl96_1_rep_wrapper.py (the wrapper gate of section 11; the simulation it runs is the gate under test pinned at blob 3b163285, first run in section 5)
