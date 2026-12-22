# R-CL77-2 — wiring the hunt by shape into the creation loop (the "wiring act"), by the four steps

Session A9, worktree wt-A9, 2026-12-22. F08-HUNT-BY-SHAPE, row CL-77 (with CL-190 / benchmark L22.a),
dispatched from batch B-2026-12-22 (Hussain, "batch approved"). Step 1 is in progress.

**Four-step: step 1 of 4**

**Why this is a ruling.** R-CL77-1 was ruled "yes" as built, with the continuation OPT-IN and *"its
default is decided at the hunt's wiring act"* (ledger addendum 1631, note of 2026-12-04; addendum 1642
item 3). `shape_hunt`'s docstring: wiring *"changes what spawns and is its own act with its own
before-and-after"*. A8 parked the wiring behind Hussain's hold on R-CL22-1 (addendum 1685). The hold's
condition, *"hold until the check is done"* (addendum 1609 item 11), is met: the larger leak check is done
(replication GREEN on two seeds, plant RED, results 7fc20e56, asked again 2026-12-07, unanswered). Under
the standing rule *"no build blocks on a ruling"* (Hussain, 2026-12-18), the wiring is built PROVISIONAL
on this note's recommendation; what changes what spawns waits for his word.

## 0. Reconciliation before the options (code, vault, research)

CL-77's eight components against what the creation sweep (`scripts/loop_background.py`
`run_cell_pipeline`) runs today, read 2026-12-22 at e3541cb5:

| # | Component (CL-77 resolution cell) | What runs today | State |
|---|---|---|---|
| 1 | look budget per phase | the sweep IS full coverage (every cost-admitted cell, every cycle); the ruled budget is full coverage (note under addendum 481) | served |
| 2 | prior per shape per asset class (486 as amended by 495) | `shape_prior` is imported by no loop | NOT WIRED |
| 3 | cost gate per shape before the look | the per-cell TOLL GATE (dev gross capture per trip against cost), marked before `open_screen`, so it spends no trial | served, different mechanism (measured capture, not the shape break-even table) |
| 4 | the look is CL-76's screen, registered before it reads | `fold_refit.screen(..., calibrate=...)` -> `screen_core.run_screen` (F08 / CL-22, 7b1b7ae4) | served |
| 5 | every look's p logged; BHY over the vector at phase end | p logged first in every resolution (`p=...`); NO phase-end BHY over the screen vector. A weekly BHY over the JUDGE's rows is wired (`research/batch_control.py`, ruled f5c169cc under addendum 1231) | half: logged, not controlled at the screen |
| 6 | a re-look is a counted trial that can un-pass | `cost_relook` (F10 / CL-802, CP-RELOOK pins) | served in part (cost relooks) |
| 7 | unknown-unknowns by universe search, output a lead | `uu_finder` / `mechanism_proposer` imported by no loop | NOT WIRED |
| 8 | the learner's reward is recall per shape against sealed plants | `hunt_allocation` (the bandit) is wired, rewarded on passes per cell | NOT as ruled (CL-48) |

**The disagreement that shapes the options.** The vault rules a phase-end BHY over the SCREEN's looks; the
code already controls false discoveries at the JUDGE, weekly. A second control at the screen must not
re-open f5c169cc, and the research below says what a second control buys.

## 2. Research leg (received 2026-12-22; graded; to be quote-checked against raw bytes before step 4)

Research-leg report for this note (sources read in full through arXiv HTML or the publisher's HTML; the
quotes came through the fetch tool and are to be re-checked against the raw bytes before step 4, per the
FIX_DRILL 2026-12-22 raw-byte rule):

| Grade | Source | DOI | Quote (as returned) | Bears on |
|---|---|---|---|---|
| A | Benjamini & Bogomolov, arXiv 1106.3670v1 (preprint of JRSS-B 2014) | 10.48550/arXiv.1106.3670 | §1: "Unfortunately, when the error measure is averaged over the selected families, the expectation is not controlled." | control after a selection needs the R·q/m adjustment |
| A | Bogomolov & Heller 2013, JASA 108(504) | 10.1080/01621459.2013.829002 | §3: "A natural choice for a selection rule is the set of rejected hypotheses by the BH procedure at level q1." | FOR a BH screen (replicability target); validity needs follow-up data independent of the screen |
| A | Zehetmayer, Bauer & Posch 2005, Bioinformatics 21(19) | 10.1093/bioinformatics/bti604 | §3.2: "All null hypotheses i for which p_i^(1) ≤ γ1 are selected for the second stage." | AGAINST double control: fixed screen threshold tuned for power, FDR controlled at the end |
| A | Gandy & Hahn 2014, Scand J Stat 41(4) (arXiv 1209.3963v8) | 10.1111/sjos.12085 | §4.3: "the decision reported is mainly determined by the Monte Carlo simulation" | fixed-draw p near a BH threshold is Monte Carlo noise |
| A | Gandy & Hahn 2016, Scand J Stat 43(4) (arXiv 1402.3019) | 10.1111/sjos.12228 | §1: "merely increasing the number of samples does not provide a guarantee on the decision of each hypothesis." | same |
| A | Phipson & Smyth 2010, SAGMB 9(1) (arXiv 1603.05766) | 10.2202/1544-6115.1585 | §7: "the only penalty for choosing m small is a loss of statistical power" | a coarse floor costs power, not validity |

NOT USED (full text not seen; to be requested through amos-assistant by DOI): Benjamini & Yekutieli 2005,
JASA, 10.1198/016214504000001907; Harvey & Liu 2015 "Backtesting", JPM (DOI unverified); Heller,
Bogomolov & Benjamini 2014, PNAS 111(46); Zehetmayer & Posch 2012, BMC Bioinformatics,
10.1186/1471-2105-13-81.

What the leg found, plainly: no source read controls FDR at BOTH a screening stage and a confirmatory stage
for a claim on the final set; the two-stage designs control at the end and tune the screen for power. And
controlling only the end is valid when the confirmatory data are independent of the screen, or the
selection is built into the final procedure. Whether the judge reads the screen's own data is a question
about OUR code, owed in step 1.

## 1. Step 1 — each option broken alone, on our stores (2026-12-22)

**Measurement:** `research/cl77_2/measure_step1.py`, output `measure_step1.out.txt`, derived from data:
`data/trials/kc4_pool.jsonl` streamed by line (22,201 SCREEN registrations, 22,200 resolutions), each look's
phase by its registration date in calendar quarters (`prospecting/phase_calendar.PHASE_BASIS`, *"chosen a
priori, UNRULED"*), its p by `look_ledger.p_from_summary`.

| phase | looks (m) | with a calibrated p | per-look p ≤ 0.05 | at the 999-draw floor | BHY discoveries | lone-discovery bar | draws needed |
|---|---|---|---|---|---|---|---|
| 2026Q3 | 8,724 | 0 | 0 | 0 | 0 | 5.94e-07 | 1,683,924 |
| 2026Q4 (to 2026-12-22) | 13,324 | 1,863 | 421 | 73 | 0 | 3.72e-07 | 2,684,672 |

(Earlier "phases" hold 1-25 looks each: continuous mode dates a look by its DATA date, so a 2026 look on an old
bar lands in an old quarter. Recorded, not corrected here; it moves m by about 0.7%.)

What it says. (1) The calibrated screen (F08 / CL-22, 2026-12-03) passes 421 of 1,863 = 22.6% at a ruled 5%
false-pass level, so the screen is reading something; it is not the coin's 52-74%. (2) **At 999 draws the
ruled phase-end BHY can discover nothing at this m, and does not:** 73 looks at the floor against the ~2,700
a lone floor-p would need beside it (R-CL77-1's arithmetic, reproduced by the research leg). (3) The
11,461 Q4 looks resolved before the calibrated screen carry no p and enter m at p = 1: the first full
calibrated quarter is 2027Q1.

**The judge's data is NOT independent of the screen.** `run_cell_pipeline` -> the door
(`scripts/loop_background.py` ~3166-3178): `door_p` is computed on `_wr`, the walk-forward refit's returns
(`fold_refit.refit_reading`, folds over the DEV window the screen selected on, each fold re-asking the screen)
plus the holdout, or on the holdout alone. So the end-only control the research leg calls valid (independent
confirmatory data, or selection built into the procedure) holds here only as far as the walk-forward does not
leak the screen's selection. That is exactly R-CL22-1's held question (peek-fold leak 0.017 -> 0.072 under a
0.094 band; replication GREEN, results 7fc20e56). **This is why the wiring sat behind R-CL22-1, now stated.**

### The options, each broken alone

* **W0 — record-only phase-end control at the sweep's 999 draws.** At each quarter boundary, BHY over the
  closed phase's screen vector, recorded beside what the per-look 5% spawned; spawns unchanged. **Breaks as a
  control:** at m ≈ 13-20k it cannot discover (table), so its record is a constant zero that tells nothing a
  `reversal_reading` does not already say. It still records the reversal condition every phase at no compute.
* **W1 — W0 plus R-CL77-1 O2c's continuation in the sweep's look** (each look's seeded stream continued past
  999 draws to `continuation_cap(1.5 × m̂)`, topped up at phase end; the 999-draw p and its 5% verdict
  unchanged). Spawns unchanged; the phase-end record can now discover, so it carries the before-and-after the
  docstring asks for (what BHY would keep against what the 5% spawned). **Breaks on compute and on storage:**
  R-CL77-1's upper bound is about 34 min a day (52 CPU-hours a quarter) inside the standing creation loop, an
  UPPER bound from its E1; and every continuing look's frame must be snapshot for the top-up (~17 MB a quarter,
  R-CL77-1 step 3). Breaks on the phase key: m is counted by DATA date in continuous mode (above), so the
  quarter key must be the RUN date for the vector to be one phase.
* **W2 — phase-end BHY gates spawns.** A screen pass waits for its quarter's end before it may spawn. **Breaks
  on three:** it delays every spawn by up to a quarter; it is a second FDR control over the same final set
  that the weekly judge BHY (f5c169cc) already controls, which the two-stage literature does not do (Zehetmayer
  et al. tune the screen for power and control at the end); and it changes what spawns, which the shape_hunt
  docstring names as its own ruled act.
* **W3 — replace the sweep with `shape_hunt.plan_phase` / `run_phase`.** **Breaks on duplication:** the
  sweep already carries the toll gate, CL-113's per-rule ids, the relooks, the regime join, R-CL22-1's one
  calibration copy and CL-975's queue A/B; a second runner would hold two copies of each, the estate's own
  most expensive failure mode (`tools/capability_inventory.py` exists for it).

**Seven pre-adoption checks, step 1's first pass (W1 the only survivor):** reused holdout — none read; hindsight
labels — none; small N per cell — the first calibrated quarter is 2027Q1, so one phase of evidence per
quarter; uncounted trials — none added (continuation is the same trial's stream, not a new look); cost
differences — compute only, bounded above; a settled ruling it re-opens — none (5% verdict, weekly judge BHY
and spawns untouched); an existing module it duplicates — none (it CALLS `look_ledger`, `screen_core`).
