# R-F303: rebalance timing luck and a named crisis replay on every judged row (F303-STRESS-SCENARIOS: CL-1310, CL-1311)

Session A7, 2026-12-24, built at base f43cee9f9 in wt-A7. Dispatched from batch B-2026-12-24a. The two
rows are logged and not yet folded (`tools/id_namespace.py --check CL-1310`: "REGISTER ROW: none yet"),
so `fix_loop.py take` refuses them; this note carries the drill's sections in its order, after the
sibling F302 note (`research/R-F302-performance-resampling.md`).

## 1. Route (R4)

The two defect claims, each with its FILE and QUOTE (vault `05-build/open-items.md` lines 1905-1906):

* **CL-1310**, `scripts/run_specifications.py`, `adaptive_apex/research/robustness_gate.py`: *"No
  timing-luck (rebalance-offset) test exists: a monthly or periodic rule is judged on one rebalance
  calendar, never on the same rule shifted by days"*; *"The only 'timing luck' in the code is
  `spec_ensemble.py:17`, which means the spread between parameter variants, not a rebalance offset."*
* **CL-1311**, `scripts/run_specifications.py`, `adaptive_apex/research/robustness_gate.py`: *"No
  historical crisis replay exists: nothing re-runs a candidate on named stress windows (e.g. 2008, 2020)
  to report its behaviour there before it is promoted"*; *"the KC3 fragility door removes the largest
  episode; it is not a replay"*.

Steps, in order. **1 (our cached data):** the judged rows (`data/loop_state/bg_failures.jsonl`,
`bg_passes.jsonl`, `bg_pending.jsonl`, 7,222 rows) carry no field naming an offset or a window; the
`performance` and `resampling` blocks are whole-window figures. **2 (docstrings):** `r_seasonality`
and `r_opex_week` are pure functions of the bar's DATE ("A calendar and a date only: no price");
`r_low_vol_rank` re-ranks "at each month's first bar"; `basket_hold.rebalanced` takes a `phase` that
the judge always passes as 0 (R-CL401-1, "phase 0"). `spec_ensemble.py`'s "timing luck" is the spread
between grid variants. **3 (provenance and scope):** both rows say *"measured 2026-12-10 at 1d05c2ff"*;
re-checked at f43cee9f9 (section 2). **4 (who consumes):** `judge_survivor`'s row is the one judged-row
writer for stepped rules; the forward stage reads it. **5 (store):** measured in section 4. **6
(ledger):** no disposition exists for CL-1310 or CL-1311 (`grep -n "CL-1310\|CL-1311"
MILESTONE_LEDGER.md` finds only the dispatch). The health checker's `adversarial_worlds` names a class
*"crisis replays (2008, 2020, 2022, flash-crash days)"* (`amos_health_checker_v10.yaml` lines 240-252)
with no dates and no builder: an unbuilt intent, section 8. **The step that answered: 1 and 5.** The
claims SURVIVE (R4 (b)).

## 2. Check what exists (S3)

`tools/capability_inventory.py --check`: "timing luck" -> `research/spec_ensemble.py` only (variant
spread, another meaning); "rebalance offset", "phase offset", "calendar shift", "stress window",
"historical scenario", "scenario replay", "drawdown episode", "named window", "covid" -> no module;
"crisis" -> forward-edge monitor, `mc_throttle_reliability`, `sim_envelope_campaign2` (none a replay);
"placebo" -> regime-weight tests and mc_ scripts (regime placebos, not calendars). Read before building:
`stepping_view.StepView` (the causal view every rule is stepped through; the lag below never weakens
it), `run_specifications.single_returns` (reused as the step, unchanged), `basket_hold.rebalanced`
(already has a `phase` seam, not used here: no basket is judged by `judge_survivor`), the ad hoc
crisis spans inside `mc_portfolio_risk_thresholds.py:746` and `mc_optimal_loss_tolerance.py:337`
("2020-02-15..05-15, 2022-01..10", a bootstrap pool, not a module and not sourced), and
`robustness_gate`'s KC3 (removes the largest avoidance episode). **Nothing built here duplicates
them.** Newest-mtime Glob of `adaptive_apex/research/*timing*`, `*stress*`, `*crisis*`, `*replay*`:
only `replay_proof` and `paper_replay` (code-causality and paper replays, other questions).

## 3. Differential

* **G1 (chosen): both readings are absent mechanisms.** Evidence: section 2; no row field.
* **G2: they exist under another name.** `spec_ensemble` (variant spread, not a calendar shift);
  KC3 (an episode the strategy avoided, removed, not a market window reported); the mc_ crisis pools
  (a bootstrap input, unsourced, in no judged row). None reports the same rule on a shifted calendar
  or a named window's path.
* **G3: the gap is in the station, not the rule** (the averaged station is what is judged under
  `JUDGED_OBJECT = "station"`, so a calendar shift of the cited rule is the wrong object). Separated
  by the consumer: the station's members are the same rule at other parameters, all on the same
  calendar, so the station inherits the calendar exactly; the record says it shifts the cited rule
  and names the station in `object_note`. The crisis replay reads the judged object's own returns.

## 4. Gap (R3), and the measurement on our stores

**Measured on this tree** (derived from data, `scripts/measure_f303_stress_scenarios.py`, output
`research/data/R-F303/measured_live.json`, read-only over the live judged rows and `data/cache/`):
of 7,222 judged rows, 463 distinct daily cells of a calendar family (seasonality 335, opex_week 128),
all swept at the family's registered candidate and each row's own round-trip cost, split at 70% of the
span (a priori: the rows store no boundary date). **Seasonality: the base alignment's median share
among its own 21 shifts is 0.62; it is the best or near-best (share >= 0.95) on 12.5% of cells and in
the bottom half on 38.8%; median holdout Sharpe-per-bar spread across offsets 0.073.** **opex_week:
median share 0.19, top on 2.3%, bottom half on 74.2%; median spread 0.061.** For scale, a per-bar
Sharpe of 0.073 is 1.16 annualised (x sqrt 252, iid). Crisis coverage: section 10 (the rerun with the
windows filled).

**The gaps.** CL-1310: a calendar rule's result is read on one alignment; on our own cells the
seasonality base is indistinguishable from its placebos in the median and the spread across
alignments is of the size of a whole edge. CL-1311: no named window is reported for any row.

**What the mechanism does that the check does not require (R3):** (i) the shift is a LAG of the date
label only, so no offset can read a later date (the check asks only for "shifted runs"); (ii) the
record classifies every rule itself (CALENDAR_FREE when a one-bar lag changes nothing, UNDECLARED when
it changes but no cycle is declared, never swept, so a date-keyed aux read cannot pass as timing luck);
(iii) it reports the base's rank among its placebos, which is the placebo reading for a calendar effect;
(iv) the replay lists a window the series does not reach as NONE, reads the market's own path beside
the strategy's, and says whether the fit saw the window (development) or not.

## 5. Classification

Not money, a venue order, the universe or compliance; no §51/§46.3 amendment; no append-only rewrite;
no external send. **No new number in a decision path:** both readings are RECORDS (`gates: False`),
formed after `final` in `judge_survivor`; a test pins that order. The figures introduced (21 offsets,
12 annual steps, 30-bar floor, the window dates) decide nothing. The rows' own words: *"a ruling only if
it is made to decide a verdict, since its threshold is a governance figure."* Not parked. **What WOULD
be a ruling, surfaced not taken:** refusing a calendar rule whose base sits among its placebos, or a
crisis-drawdown bar.

## 6. Pre-mortem

Assume this failed in a month. (1) The lag stales a date-keyed input and a reader takes that for timing
luck -- the record refuses to sweep any family without a declared cycle, and the declared ones are pure
calendar rules (their docstrings). (2) A reader treats a low base share as a refusal and edits a
verdict -- the block says `gates: False`; a test pins `final` before it. (3) The windows are cherry-picked
or go stale (the regulators' own objection, section 7) -- each carries its source and definition, and the
record never bounds anything. (4) Cost: 23 extra steps for a calendar row, 2 for any other (0.8 s and
0.1 s on SPY's 8,534 bars, measured), inside the judge's budget. (5) The crisis replay of a development
window is read as out-of-sample -- `judgement_window` says which.

## 7. Research, graded

| Grade | Source (read in full unless stated) | What it settles here | Scope |
|---|---|---|---|
| B | Hoffstein, Faber & Braun (2020) "Rebalance Timing Luck: The Dumb (Timing) Luck of Smart Beta", SSRN 3673910 (Newfound Research: sells its own strategies and funds) | RTL "as the annualized volatility of these differences" against a tranched composite (p.6); best-minus-worst dispersion (p.9); one offset per distinct schedule (fn 10); "no combinations were found to be statistically significant" (p.8) | S&P 500 factor portfolios 2001-2019, annual to quarterly, gross |
| B | Hoffstein (2018) "Quantifying Timing Luck", Newfound blog (same seller) | "we will assume 21 variations to represent 21 trading days" -- our 21; sd across offsets; 1-year estimate 314 bp | one stock/cash tactical rule, monthly |
| B | Zarattini & Pagani (2025) "The Tranching Dilemma", SSRN 5747964 (Concretum: sells research, software, trading services) | RTL as best-minus-worst CAGR over 20 monthly variations (s3, s4); **argues the other way on tranching:** costs outweigh benefits for small investors | 20-stock US momentum 1991-2024 |
| A | Sullivan, Timmermann & White (2001) J. Econometrics 105:249-286, read as LSE FMG DP 304 (1998) | turn-of-month rules are all placements within +/-4 days, a snooping universe of 9,452 calendar rules; "no calendar rule appears to be capable of outperforming"; "the optimal calendar rule changes between every single short sub-sample" | DJIA 1897-1996; no shifted-window placebo |
| -- | Hansen & Lunde (2003) Brown WP 2003-03 (working paper, ungraded) | **Argues against STW:** calendar effects significant in most of 27 indices | ends 2002 |
| A | Jegadeesh & Titman (1993) J. Finance 48:65-91 | overlapping (tranched) portfolios, motivated by test power | US cross-section |
| C | Kitces (2011) blog | timing luck "averages out" -- no data; **argues the other way** | anecdote |
| A-official | FRED USREC (NBER dates); FRED SP500; Fed History (Rich 2013); BIS QR Sep 2015, Mar 2018; Fed FSR May 2020; SEC 2023-32; CFTC 8638-22 | the window dates (each row of `stress_replay.WINDOWS` quotes its source) | dates only; sources define windows three incompatible ways |
| A-official | SR 12-7 (77 FR 29458, 2012); FR 2019-03504 (Fed scenario design, 2019); BCBS RMA30 | historical scenarios must be paired with hypothetical ones; "market shocks based only on historical events could become stale"; document assumptions and limitations | banks |
| A | Goldberg & Mahmoud, arXiv 1404.7493 | max drawdown definition; one realised MDD is one draw | indices |
| C | Taleb, Antifragile, via a blog (secondary) | the worst past case was exceeded when it happened -- **argues the other way** | anecdote |

**NOT USED (no full text):** Hoffstein, Sibears & Faber (2019) J. Index Investing 10(1) (paywalled);
Lakonishok & Smidt (1988) and McConnell & Xu (2008) (403 / image-only); Blitz et al. (2010) (secondary
mention only); BCBS 2009 and d450 (landing pages only); Breuer et al. (2009), Berkowitz (1999), Kupiec
(1998), Rebonato (2010), Haldane (2009) (unreadable or paywalled). No claim here rests on them.

**What the sources settle.** B shapes the timing-luck measurement (one run per trading day of a monthly
cycle; dispersion across offsets); no source measures Sharpe or drawdown dispersion, or uses shifted
windows as a placebo (the A source, STW, treats nearby placements as a snooping universe instead) --
**so the placebo reading is ours, chosen a priori, and stated as such.** The A-official sources settle
the window dates to the precision they give (month for 2008 and Terra; days elsewhere, several derived
from data) and settle that a historical replay alone is not a stress test: it is reported as a record
of one path, never as a bound.

## 8. Reconciliation

* **Code vs vault.** The vault rows ask for both "to run and record"; the health checker names a crisis
  class with no dates and no builder (an unbuilt intent). This build supplies the dated windows the
  checker can later read; it does not touch the checker (its stress margins against F28 dials are its
  own question).
* **Code vs research.** The research measures timing luck on returns, against a tranched composite; the
  code records per-bar Sharpe across offsets and the base's rank. Why they differ: our object is a single
  rule judged on Sharpe, and a tranched composite of a calendar rule is a different strategy. The record
  carries total log return spread beside the Sharpe spread so the sources' measure is readable.
* **Research vs research.** STW (no calendar rule survives snooping) against Hansen & Lunde (most do):
  the record does not take a side; it reports the base among its shifts, which is evidence either way.
* **Research vs vault.** The regulators say historical scenarios go stale and can be gamed; the vault
  row asks only to report. No disagreement: the record reports and gates nothing.

## 9. Pre-registration (committed alone, before the gate was run)

**Simulation leg:** scripts/mc_f303_stress_scenarios.py

**Simulation leg (planted run):** tests/test_f303_stress_scenarios.py

Seeds: 303 (fixed) and the run day (fresh). Criteria, each on both seeds, read from the gate's `R24`
literal (the literal governs if this text and it ever differ):

* **G1 (CL-1310)**, 200 replicates per world, 1,500 weekday bars, the SHIPPED seasonality rule (d 3) at
  cost 0.001, holdout from 60% of the judged span. (a) NULL world (iid normal, no calendar effect): the
  share of replicates whose holdout base is the best of its 21 offsets <= 1/21 + 2 se_R; (b) EFFECT world
  (0.003 added to the last trading day and the first three of each month): the share SWEPT with holdout
  base share >= 18/21 is >= 0.80; (c) no lagged series labels a bar with a later date, on every offset.
  **RED plant `--plant-same-calendar`** (the lag returns the series unshifted): MUST breach (b).
* **G2 (CL-1311)**, 200 replicates of random closes over 2005-2024 weekdays, random truncation, random
  on/off exposure and a random boundary: (a) every window's coverage, judgement window, strategy and
  buy-and-hold total log return and max drawdown equal an independent recomputation (abs 1e-9). **RED
  plant `--plant-whole-series`** (every judged date read as inside every window): MUST breach (a).

A RED criterion on the shipped code is a FINDING to record, not a reason to edit the criterion (R3).

**Agreement:** before the run, the legs AGREE that neither reading exists (code and stores, sections 2
and 4) and that a calendar rule's result moves with its alignment (B sources; our own cells: the
seasonality spread is the size of an edge). They DISAGREE on what the shifted runs mean: B treats
offsets as equally valid schedules (luck), STW treats nearby placements as snooped alternatives, and
this record reads them as placebos; G1 measures whether the placebo reading separates an effect from no
effect on the shipped path. The regulators and the vault agree that a replay is a report, not a bound.

## 10. Results (session A7, 2026-12-24): the gate is GREEN on every pre-registered criterion on both seeds; each RED plant breaches its target

Run on the shipped code at 2d76a667f, seeds 303 (fixed) and 20261224 (fresh): `research/data/R-F303/gate_run.txt`
(record `artifacts/R-F303/gate.json`). Plants: `research/data/R-F303/plant_same-calendar.txt`,
`plant_whole-series.txt`. The criteria were not edited.

**Plants.** `--plant-same-calendar`: G1(b) 0.00 on both seeds (no replicate is SWEPT: one calendar reads
CALENDAR_FREE), G1(a), (c) and G2 unmoved. `--plant-whole-series`: G2(a) 2,000 mismatches of 2,000 on
both seeds, G1 unmoved. The gate sees each fault, and only it.

**G1 (CL-1310).** Seed 303 / fresh: (a) NULL top-alignment rate 0.045 / 0.060 against the line 0.0774
(1/21 + 2 se); (b) EFFECT high-share rate 0.920 / 0.965 against 0.80; (c) 0 lead violations. REPORTED:
NULL median holdout Sharpe spread 0.148 / 0.144 per bar (about 600 holdout bars), base share deciles
0.14 / 0.52 / 0.90 (uniform, as a placebo should be); EFFECT median spread 0.19, base share deciles 0.86-0.90
/ 1.0 / 1.0. **The placebo reading separates a planted calendar effect from none on the shipped path.**

**G2 (CL-1311).** 0 mismatches over 2,000 window readings per seed: coverage, the judgement window, and
both paths' total log return and max drawdown equal the independent recomputation.

**Crisis coverage on the live store** (`research/data/R-F303/measured_live.json`): of 1,533 judged rows with
a dated `data` block, the judged span FULLY covers GFC_RECESSION 961, GFC_EQUITY 959,
CNY_DEVALUATION_2015 1,092, VOLMAGEDDON_2018 1,124, CRYPTO_BEAR_2018 1,121, COVID_EQUITY and COVID_CRYPTO
1,165, RATE_SHOCK_2022 1,527, TERRA_LUNA_2022 and FTX_2022 1,533. Older rows (5,689) carry no dated block
and are not counted: an absence on the store, not a zero.

**Reading the live timing-luck figures against the gate.** The NULL world's base-share median is 0.52;
the live seasonality median is 0.62 over 335 cells, opex_week 0.19 over 128. Nothing here decides
whether those cells hold a calendar effect; the record now says, row by row, where the judged alignment
sits among its own shifts.

**Agreement:** the three legs AGREE that both readings were absent and are now on every judged row;
the simulation leg confirms the placebo reading separates effect from no effect (G1) and that the replay is
exact (G2). They still DISAGREE on what a shifted run IS (B: an equally valid schedule; STW: a snooped
alternative; here: a placebo); the record reports the base's rank and the spread, and takes no side.
**The basket's phase, built in the same act.** The row names a fixed cadence ("cs_momentum's 21-bar
rebalance"); the bucket stage judges a basket rebalanced every 21 bars at phase 0 (`basket_hold`,
R-CL401-1). `timing_luck.phase_sweep` re-judges the same basket at every phase 0..20 through
`basket_hold.judge_returns`'s own `phase`, and `premium_stage` carries it on the row's `judged_object`
as `timing_luck`; the verdict reads `basket` and never this (a test pins that `_phase_luck` is read only
there). The shipped `judge_returns` is unchanged. The gate's G1 world is the stepped rule; the basket leg
is proven by its plant test (phase 0 equals the judged path). cs_momentum and r_low_vol_rank have no
judged rows on the live store (0 of 7,222) and are not wired. Residual: none in these rows.

**Two reds of my own, found by the focused set and fixed before landing** (`research/data/R-F303/focused_after.txt`:
7 failed, 2,609 passed). (1) `tests/test_fill_convention.py::test_every_return_the_judge_and_its_pool_read_is_handed_the_plan`:
the timing-luck step called `single_returns` without the cell's fill plan, so its offset 0 would not have been
the judged figure. Fixed: the step passes `fills=_fills` (the lag moves labels only, so the plan's bar indices
stay aligned) and offset 0 IS the judged pricing. The live measurement in section 4 was taken at the close
convention and says so. (2) `tests/test_cl1065_readback_census.py` (6 nodes): the census reads a quoted
"holdout" as a held-out read; here it is each record's own window key. Declared RECORD in
`readback_census.DECLARED` with that reason. **LEARN (drill step 23):** both were step 3 (check what exists)
skipped for the judge's own contracts, the fill plan and the read-back census: A9's sibling wiring reads
returns the judge had already priced, while this one re-steps the rule, which is the path the fill contract
covers. I copied its shape without checking which contracts a re-step owes.
