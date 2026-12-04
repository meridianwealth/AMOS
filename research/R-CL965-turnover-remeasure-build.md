# R-CL965 — the families' turnover table re-measured and labelled: the build (F260-TURNOVER-TABLE-STALE, CL-955, CL-965)

Session A5, worktree wt-A5, 2026-12-04 (`date -u`). Handed by amos-assistant in batch B-2026-12-04b on
Hussain's ruling R-CL955-1, ledger addendum 1609 (b08508b1), *"yes"*: re-measure the six run-start `TURNOVER`
entries in flips per bar on their own basket; each entry labelled with unit, basket, bar size, date and
script; the sealed trace test; no schedule. CL-965 closes by the re-measure.

The four steps that produced the ruling are `research/R-CL955-turnover-table-four-steps.md` (prereg e98f37b2,
results 01849034). This note is the build's own record and does not repeat them.

## Route

The claim, with its file and quote: `scripts/loop_background.py` `TURNOVER`'s comment says every figure is
*"position flips per bar of each family's GRID candidate over six cached series (AMD, AAPL, MSFT, XOM, BTC,
ETH)"*, while `breakout` 0.0271, `ma_cross` 0.0221, `rsi_reversion` 0.0125, `seasonality` 0.0483,
`stretch_reversion` 0.0207 and `ts_momentum` 0.0176 reproduce to four decimals as addendum 99's Phase-1 RUN
STARTS on the ETF basket (R-CL955 F2). And `scripts/loop_kk_queue.py` hands the gate
*"`completed_trips_prior(TURNOVER[family])`"*, and `scripts/loop_first_pass.py` *"`TRIPS_PER_BAR = 0.0176  #
ts_momentum's position FLIPS per bar (Phase 1)`"*, so a run-start figure is halved as if it were flips.

R4 stopped at **step 3, the provenance and its scope**: two owners (the table's comment, addendum 99's
method) state two units for the same six numbers. Under clause (a) the contradiction is the finding. Step 4
(who consumes) was answered in R-CL955 F5: no running decision reads the six per family; the data gate's
per-family can-test reading (F258, recorded, gates nothing) withheld them.

## Differential

1. **Stale figures** (the row CL-955 as logged: the market moved). Separated by R-CL955 F1: the rule effect is
   zero and the period effect under 0.8% over 2.5 months, so not this.
2. **A unit mismatch** (CL-965): the six are in another unit. Separated by F2: they reproduce exactly as run
   starts on the ETFs, and not as flips on either basket.
3. **A wrong basket** (the four re-measured on the six names read 1.6x to 1.8x). Separated by F2's columns:
   flips on the ETFs and flips on the six names differ by at most 1.3x, run starts against flips by up to 2x.

Evidence chose (2): the gap is an unlabelled table whose converter cannot read the unit, not a stale one.

## Gap

**What is missing:** a unit, basket, bar size, date and script that a converter READS, per entry; and any
check that the figure still describes the code that runs. **What the system does today in its absence:** six
entries in run starts are halved as if flips (CL-965); halving them is not conservative beyond the two
baskets measured (R-CL955 E1: 12-16% of 200 cached series per seed, up to 6.4x); `TURNOVER_UNIT_IN_DISPUTE`
withholds them from the per-family reading by a hand-kept list; and the dormant copies in `loop_kk_queue`,
`loop_first_pass` and `loop_open_universe` carry the run-start figures with a "flips" label.

## Classification

A NEW NUMBER in a decision path (six figures), which the delegation interval stops: **ruled**, R-CL955-1,
addendum 1609. Nothing else crosses the interval: no money, venue order, universe or compliance; no §51/§46.3
amendment; no append-only file rewritten (struck notes only). The standing loop reads only the table's
minimum (`log_corridor`), unmoved, so `GATE_TRIPS_PER_BAR` is unchanged (0.0012). It reaches the standing
loop only through a release adoption.

## Pre-mortem

Assume this failed in a month. Why?

1. A rule or helper was edited and the entry not re-measured: the trace test fails, by design (the point).
   Its cost is a false alarm on a behaviour-free rename (E2 T3: 120 of 120 renames alarmed). Counted, accepted
   (Mokhov §6.3: minimality's price).
2. `ast.dump` differs across Python versions, so an interpreter upgrade moves every trace. The release pins
   the interpreter (`governance/environment.py`); an upgrade re-pins with the script. Stated limit.
3. Someone re-measures a cache entry and the figure moves with the data: R-CL955 E3 D1 measured at most 2.64%
   in a year, and the ruling says no schedule. The six are on frozen prices and cannot drift.
4. A new family is added with a figure in another unit: `TURNOVER_BASIS` must carry it (the plant fails
   without a basis), and a non-flips unit is withheld and refused by `trips_prior`, never halved.
5. The six now read can-test in the per-family record where they read nothing: correct by the ruling, and
   addendum 1571 named this as the set's lift.

## Research (graded)

The sources were fetched and graded in R-CL955 step 2 (§2.1, §2.2) and §3.0; nothing is re-fetched. The ones
this build rests on:

| Grade | Source | What it says for this build |
|---|---|---|
| A | JCGM 200:2012 (VIM3) 1.19 | a quantity value is a number AND a reference to its unit or procedure: the label is data |
| A | Mokhov, Mitchell, Peyton Jones, ICFP 2018, §4.2.2, §6.3 | a verifying trace over the inputs; an untracked input is "volatile" |
| A− | Gama et al., ACM CSUR 2014, p.20 | a blind calendar re-estimate reacts slowly: no schedule |
| A | Sandve et al., PLoS Comput Biol 2013, rules 1-2 | keep how a result was produced, by a program: the script field |
| below A, **the other way** | Huang et al., arXiv:2403.00251 | a comment beside a value goes stale: the comment-only label is what failed |
| A, **the other way** | McKeever, MODELSWARD 2022 | annotation is costly (136 s each): 24 entries, once, does not bind |
| C, in force | SR 26-2 (2026-04-17), attachment p.9 | validation frequency tied to model change, not a calendar |

## Reconciliation

- **Code** (what runs): the table carried one comment and three bases; the converter read none of them.
- **Vault / ledger** (what was ruled): R-CL955-1 rules the six re-measured in flips on their own basket, the
  labels, the trace, no schedule. Addendum 1571 (F258) built the withheld set to lift on exactly this.
- **Research**: the unit as data (VIM), a trace on the code (Mokhov), no calendar (Gama, SR 26-2).
- **Where they disagreed, and why:** the table's comment (code) and addendum 99 (record) disagreed on the
  unit of six figures: a stale document, the comment written over figures it did not measure. Built to the
  ruling. A second disagreement surfaced in the build (below, CL-1067): R-CL955 F2 said the ten 2026-09-01
  entries reproduce as flips; two do not. Logged, not built: only the six were ruled.

## Own measurement (measured on this tree)

`scripts/measure_turnover_table.py --as-of 2026-12-04 --cache <live data/cache>`, record
`artifacts/cl965_turnover/remeasure_2026-12-04.json`. Positions only; no return, holdout or cost read.

**The six, flips per bar on addendum 99's frozen ETF prices** (`artifacts/gtaa5_basket_prices_raw.csv`,
aligned, 4,800 bars per name after warm-up, pooled), derived from data:

| family | was (run starts) | now (flips) | measured |
|---|---|---|---|
| `breakout` | 0.0271 | **0.0478** | 0.047833 |
| `ma_cross` | 0.0221 | **0.0339** | 0.033917 |
| `rsi_reversion` | 0.0125 | **0.0205** | 0.020458 |
| `seasonality` | 0.0483 | **0.0954** | 0.095417 |
| `stretch_reversion` | 0.0207 | **0.0383** | 0.038292 |
| `ts_momentum` | 0.0176 | **0.0250** | 0.024958 |

Each matches R-CL955 step 1's "flips, ETFs" column (`artifacts/cl955_turnover/step1_run1.json`) to six
decimals, and reproduces in the sealed suite from the tracked file alone.

**Every other entry the script can run, on its stated basis (live cache, 2026-12-04):** 21 entries run in
all; besides the six, 13 of the other 15 are within 2% of the recorded figure (largest `log_corridor` 1.019x on a four-decimal figure, `vcp` and `ma_crossover`
1.015x). **Two do not reproduce:** `dead_cat` 0.007335 against 0.0084 (0.873x) and `martingale_dca` 0.627243
against 0.6464 (0.970x). R-CL955 step 1 already read 0.0073 and 0.6278 on the series cut at 2026-09-01, so
neither the period nor the rule explains it. **Logged through the door as CL-1067** (F260, needs a ruling:
two new numbers). Three entries are not run by this script, each with its reason on its label:
`intraday_momentum` (15m), `abnormal_day_momentum` (8h), `nr7_close` (reads each bar's range: 0 flips on
closes alone).

## Simulation leg

**Simulation leg:** scripts/mc_cl955_turnover_basis.py

The figures did not need a new gate: the decision whether to re-measure was simulated in R-CL955 step 4
(`scripts/mc_cl955_turnover_basis.py`, record `artifacts/mc_cl955_turnover_basis.json`): E1 (halving run
starts NOT conservative: C1, C2 fail), E2 (the trace TF: 0 of 155 moving mutations missed, 0 alarms on 120
formatting edits; a rule-only trace missed 14 of 14 helper edits), E3 (data leg: D1 holds, at most 2.64% a
year). The build ships E2's TF unchanged (`turnover_basis.rule_trace`) and its tests re-plant E2's three
cases (a helper literal, a rule literal, formatting only) and the candidate on a planted module.

## The build

- `adaptive_apex/research/turnover_basis.py` (new): `TurnoverBasis` (unit, basket, source, bar size, window,
  aggregate, measured date, script, note), `flips_per_bar`, `rule_trace` (TF), `stale_traces`, `withheld`,
  `trips_prior` (refuses any unit but flips).
- `scripts/loop_background.py`: the six figures re-measured; `TURNOVER_BASIS` for all 24 entries;
  `TURNOVER_TRACE` pinned for all 24; `TURNOVER_MEASURED_ON` and `TURNOVER_UNIT_IN_DISPUTE` READ from the
  bases (same bar sizes; the withheld set now empty).
- `scripts/loop_kk_queue.py`, `scripts/loop_first_pass.py`, `scripts/loop_open_universe.py`: the dormant
  copies carry the re-measured flips, struck notes beside them.
- `adaptive_apex/research/data_gate.py`: the record's basis text and a docstring say what is withheld now.
- `scripts/measure_turnover_table.py` (new): the one script that reproduces each entry from its label.
- `tests/test_cl965_turnover_remeasure.py` (new); `tests/test_cl949_per_family_cell_reading.py`
  `test_red_plant_the_loop_tables_name_each_prior_basis` edited by function identity (it pinned the six as
  withheld, the state this ruling lifts; addendum 1571 named the lift).

**What it does that the check does not require.** The check is "the six are flips and the trace holds". The
mechanism also: (1) withholds and refuses ANY future entry not in flips, read from its label, so CL-965
cannot recur by a hand-kept list going stale; (2) derives the bar-size map from the same labels, so the two
cannot disagree; (3) reproduces every entry it can from its label in one script, which is how CL-1067 was
found; (4) holds the dormant copies equal to the table, so a copy cannot drift silently again.

## Limits, stated

- The trace sees code, not data. Cache entries move with the vendor's series (E3: under 3% a year); the
  ruling sets no schedule. The six are on frozen prices.
- The trace for the 18 entries not re-measured was pinned on 2026-12-04, on code R-CL955 F1 showed unchanged
  for the sixteen 2026-09-01 families; for the eight later ones it is pinned at this build, not at their
  measurement. A later re-measure re-pins it with the script. (Of the 18: ten are 2026-09-01 entries, which
  F1's sixteen families include, and eight are later.)
- `ast.dump` is interpreter-version dependent (pre-mortem 2).

**Agreement:** code, record and research agree that the six were run starts mislabelled as flips (F2;
addendum 99; VIM), that halving them is not conservative (E1), and that a trace on the code with no calendar
is the check (Mokhov; E2; Gama; SR 26-2). They DISAGREE in one place, found by this build's own measurement:
R-CL955 F2 said the ten 2026-09-01 entries reproduce, and `dead_cat` and `martingale_dca` do not (CL-1067).
