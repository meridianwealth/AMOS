# R-COST-CORRECTIONS — a measurement correction is not a fee change

**Date:** 2026-10-09. **Delegated by Hussain** under ledger addendum 665, the
last dated note: *"whichever is most optimal and best for the estate"*, to be
researched against bitemporal practice, break-tested against the registry's
rules and R-002, then built and recorded with its basis.
**Break-test:** `scripts/mc_cost_corrections.py` (seeded, byte-identical on
re-run; artifacts under `artifacts/cost_corrections_2026-10-09/`, the pre-build
run kept as `result_prebuild.json`). **Tests:**
`tests/test_cost_registry_corrections.py`.

## Gap (R3: named before building)

**What is missing.** `adaptive_apex/execution/cost_registry.py` has two dates
on every row and one way to use them. A new version always opens a new
non-overlapping VALID-time range, so a figure found to be mis-measured had to be
registered exactly like a fee that changed. `cost_schedule_config.py` had
already recorded the limitation (G06, addendum 432) as *"the registry cannot
express a retroactive correction ... Recorded, not fixed"*.

**What the system does today in its absence.** Any lookup dated inside a
corrected version's range resolves the refuted figure, whatever is known.
CHFZAR.FOREX v1 (Corwin-Schultz 20.37 bp, 2026-09-11 to 2026-09-29) is the case
that raised it: v2 (1.309 bp, IBKR IDEALPRO quotes) opened on 2026-09-29, so
every as-of before that still pays 20.37. Measured consequence below: the joint
replay Hussain was shown on 2026-10-09 priced CHFZAR and CHFSGD history on the
refuted v1 spreads.

**What the mechanism must do that no check requires.** It must keep the old
answer reachable, because "what did we believe when we decided" is an audit
question the estate already asks (`known_by`). It must also leave every genuine
change (Kraken 40 to 80 bp on 2026-07-31, verified on fills) exactly where it
is.

## Sources, graded

| Grade | Source | Quote (verbatim) | Bears on |
|---|---|---|---|
| A | Jensen, Dyreson et al., *Consensus Glossary of Temporal Database Concepts* (Feb 1998), LNCS 1399 | "The valid time of a fact is the time when the fact is true in the modeled reality." / "The transaction time of a database fact is the time when the fact is current in the database and may be retrieved." | The two axes. `effective_*` is valid time; `recorded_at` is transaction time. |
| A | Kulkarni & Michels, "Temporal features in SQL:2011", SIGMOD Record 41(3), 2012 | "transaction time support is provided by system-versioned tables ... and valid time support is provided by tables containing an application-time period" / "Successive updates to bitemporal tables can journal complex twists and turns in the state of knowledge captured by the database." / the system-versioned history "cannot be tampered with, which is critical to meet auditing and compliance regulations." | A correction is an application-time update (`FOR PORTION OF`) journalled in system time; the old belief stays queryable `AS OF SYSTEM_TIME`. Design (b). |
| A | Croushore & Stark, "A real-time data set for macroeconomists", J. Econometrics 105 (2001) | PARAPHRASE of the abstract, not checked verbatim against the paper: forecasts analysed on final revised data rather than the data available in real time may mislead, so the dataset gives a snapshot of the data available at any past date. | Two questions, two right answers: real-time vintages to judge a DECISION, revised data to judge the PHENOMENON. |
| A | Chen & Velikov, "Zeroing in on the Expected Returns of Anomalies", JFQA (2023; FEDS 2020-039) | "we compute four different LF proxies and use the simple average as our spread ... Hasbrouck's (2009) Gibbs ... Corwin and Schultz's (2012) ... Abdi and Ranaldo's (2017) ... Kyle and Obizhaeva (2016)"; "Trading costs plummet in the 2000's as electronic trading and decimalization have improved liquidity." | Practitioners price history with a TIME-VARYING spread estimate, and spreads do move by era. Design (d) exists for a reason. |
| A | Karnaukh, Ranaldo & Söderlind, "Understanding FX Liquidity", RFS 28(11), 2015 | PARAPHRASE of the abstract, not checked verbatim: FX liquidity can be measured from daily data, and it declines with funding constraints and global risk. | FX spreads vary with regime; low-frequency proxies can track that VARIATION. |
| B | Fowler, "Bitemporal History" (martinfowler.com) | "I'm using the terms *actual* and *record* history for the two dimensions." / the April correction: on the earlier record date the history reads $6500, on the later one $6400. / "If we can avoid using bitemporal history, then that's usually preferable as it does complicate a system quite significantly." | The resolution rule (latest record ≤ known-by wins) and the warning against complexity. |
| B | Snodgrass, *Developing Time-Oriented Database Applications in SQL* (1999) | Not quoted: the author's PDF is a scanned image and its text could not be extracted here. Cited for its structure only (valid-time, transaction-time and bitemporal tables as separate chapters). | Same model as the glossary. |
| — | Johnston & Weis, *Managing Time in Relational Databases* (2010) | Not read in this session; not relied on. | — |

## Reconciliation with the code and the record

- **The registry is already bitemporal in its signature.**
  `CostRegistry.resolve(..., as_of_timestamp, known_by=None)` and
  `CostSchedule.covers(as_of, known_by)` (`recorded_at <= known_by`) exist. What
  it lacked was a rule for TWO rows on one valid date: it raises (*"Overlapping
  schedules are a registry defect, not a tie to break"*). Design (b) adds
  exactly that rule, and only for a row that DECLARES the correction.
- **`runtime/corporate_actions.py` keys on `recorded_at`** (an action applies
  only once known). **`data_vendors/pit_reconstructor.py` keys on `ex_date`**
  (valid time, using every action known today). **CL-40 sub-ruling (i)**
  (addendum 665, ruled *"yes for both"*) resolved that contradiction for price
  data: *"a dated record fetched today may repair past data, counted from the
  event's EFFECTIVE date"*, and *"the bitemporal record still carries both
  dates"*. Design (b) is the same ruling applied to cost: a correction recorded
  today repairs the past from its effective range, and `recorded_at` keeps the
  old answer.
- **`runtime/parameter_store.py`** already calls the cost registry its
  precedent and states the asymmetry: a cost schedule is OBSERVED. A
  mis-observation is exactly what a correction is.
- **Callers (`known_by` today).** Measured by reading every production caller:
  only `scripts/mc_joint_signal_replay.py` passes `known_by` (2026-10-09,
  constant) and it clamps every trade to `min(effective_from)`, declaring
  *"there is one version per instrument"*, which is false for CHFZAR and CHFSGD.
  Every other caller passes no `known_by`, so `known_by == as_of`: the creation
  loop (one scalar at the sweep's `run_on`, a class interim where absent), T2 and
  the forward judge via `testing/cost_dial.py`, `research/backtest_costs.py`
  `price_window` (bar dates, declared interim where absent), `CostModel` in the
  pipeline, `research/screen_core.py` `cost_gate`, `runtime/config_resolution.py`.
  `testing/budget_estimator.py` never calls the registry. History before a
  schedule's first `effective_from` is handled four ways today: clamp to the
  earliest (the replay), a declared and counted interim (`price_window`, the
  breadth replay adapter's private schedule), refuse/park (cost dial, cost gate,
  pipeline) or never asked per bar (the creation loop).
- **Settled rulings.** Ratified fx schedules (addenda 266/267) and G16–G18
  (addenda 441, 452/454, 490) stay registered and unchanged; nothing about a v1
  or v2 row is edited. CL-65's three decisions (addendum 665) are about WHICH
  cost the forward stage judges ("all-in ... from the cost book as of the day")
  and are untouched: the forward stage resolves as of the day, point-in-time.
- **"Interim, UNMEASURED" under each design (R4 clause (c)).** The declaration
  explains the ABSENCE of a measurement, never the value. Under (b) a
  restatement carries the new version's `stated_gaps` and
  `unmeasured_uncertainty` verbatim, plus one gap saying it is a restated past,
  so the declaration travels with the figure and no reader can mistake the
  restatement for a measurement of the old period. Under (c) the old row's
  declarations are overwritten with the figure; under (d) the estimated rows
  would carry an estimator's figure under a venue schedule's name.

## Differential — four designs, break-tested

All figures **measured** by `scripts/mc_cost_corrections.py` (seed 20261009),
except the Monte Carlo, which is a **simulation** over 40,000 worlds per arm.

| | (a) today | (b) bitemporal correction | (c) flat back-apply | (d) (b) + per-year spread index |
|---|---|---|---|---|
| Rule 1: no schedule before the first (2018 lookup) | ABSENT | ABSENT | ABSENT | ABSENT (no 15m data before 2020-10) |
| Audit: CHFZAR 2026-09-20 known that day | 20.37 (half 10.185) | 20.37 | **1.309 — belief destroyed** | 20.37 |
| Edge: CHFZAR 2026-09-20 known 2026-10-09 | **20.37 — refuted figure** | 1.309 | 1.309 | 1.309 |
| Kraken BTC June, known 2026-10-09 | 40 (80 before the ladder gate, see Route) | 40 | 40 | 40 |
| Undeclared overlap still refused | yes | yes | yes | yes |
| Rows that are not a venue measurement or tariff | 0 | 0 | 0 | **18 estimated rows** |
| Point-in-time lookups changed (every instrument, 175 days) | — | **0** | yes (inside old ranges) | 0 |
| Deterministic (byte-identical re-run) | yes | yes | yes | yes |
| 14 pass cells (bg_passes.jsonl): verdicts changed | 0 | 0 | 0 | 0 |
| Joint replay CHFZAR holdout net Sharpe (RT cost at size) | 0.677 (27.91 bp) | **0.892 (8.85 bp)** | 0.892 | 0.883 (9.66 bp) |
| Joint replay CHFSGD holdout net Sharpe (RT cost at size) | -0.437 (42.48 bp) | **-0.807 (62.49 bp)** | -0.807 | -0.813 |
| Replay funding at L = 30% | CHFZAR £4,280, CHFSGD £0 | unchanged | unchanged | unchanged |
| MC, corrections (sigma_est 0.3): false kills / false passes of 5,568 true passes | **4,930 / 0** | 172 / 202 | 172 / 202 | 313 / 173 |
| MC at sigma_est 0.1 | 4,893 / 0 | 182 / 206 | same | 148 / 120 |
| MC at sigma_est 0.5 | 4,999 / 0 | 179 / 210 | same | 549 / 267 |

**Why the 14 passes do not move.** None was judged inside a corrected range:
the fx passes were judged on 2026-09-09, before any fx schedule existed (class
interim), or after v2 opened (CHFZAR 2026-10-02, MXNZAR 2026-10-01).
`bg_failures.jsonl` holds no fx cell judged between 2026-09-11 and 2026-10-01
either. So the creation loop's record is clean, and the exposure was in the
tools that price history on the earliest schedule, of which the joint replay is
the live one.

**CHFSGD moves the other way.** Its correction raised the cost: the synthetic
route doubles the commission and the USD 4.00 per-side minimum dominates at the
replay's sizes. A correction can admit or refuse; (b) applies both directions.

**The genuine change misread as a correction** (simulated, Kraken-shaped: 40
then 80 bp a side, the change two thirds through the holdout): back-applying it
falsely kills **10,146 of 17,487** true passes (58%). Reading a correction as a
change (design a) falsely kills **4,930 of 5,568** (88%). The kind of every step
must therefore be declared, with its record, and never inferred.

**Design (d) is measured and not adopted.** Per-year Roll-15m on the estate's
own 15-minute cache (derived from data, EODHD feed):

| year to 09-28 | 2021 | 2022 | 2023 | 2024 | 2025 | 2026 |
|---|---|---|---|---|---|---|
| CHFZAR | 6.97 | 7.82 | 6.74 | 4.85 | 4.82 | 3.57 |
| CHFSGD | 2.11 | 3.03 | 3.56 | 2.79 | 3.33 | 1.72 |
| MXNZAR | 6.39 | 5.96 | 4.78 | 5.37 | 6.22 | 5.99 |

The year-to-year dispersion derived from it is 0.177 in logs, and that figure
contains the estimator's own noise (USD.CHF on the same method reads 0.47 in
one year and 1.94 the next). (d) beats (b) only when the per-year estimator
noise is at or below about 0.1; at 0.3 it doubles the false kills. It also
cannot reach anything before October 2020 without the daily-bar estimators the
estate has refuted (addendum 405), and every row it adds is an estimate wearing
a venue schedule's name — a second source in the one place the estate trusts
(R-002), or a nearest match if extended (rule 1). On the replay, (d) moves
CHFZAR's net Sharpe by 0.009 against (b). The index says CHFZAR was about 1.6x
wider in 2021-2023 than in 2026 on this feed, which is recorded below as a gap
and not priced.

## Classification of every version step

| Step | Kind | Record |
|---|---|---|
| BTC-USD kraken 1 to 2 | CHANGE | fills 40.01/40.00 then 80.00/80.00 bp, STRATEGY_HISTORY.md §29/§30 |
| ISUS ibkr 1 to 2 | CHANGE | plan moved FIXED to TIERED, Hussain 2026-09-21; addendum 324 |
| ISUS ibkr 2 to 3 | CORRECTION | same tiered plan; IBKR's what-if measured max(GBP 1.00, 5.285 bp), v2 modelled 5.0 + 1.30 added; G37, addenda 573/574 |
| MXNZAR ibkr 1 to 2 | CORRECTION | "A KNOWLEDGE BOUNDARY PRESENTED AS AN EFFECTIVE ONE"; G16, addendum 441 (VOID as evidence, addendum 665) |
| CHFZAR ibkr 1 to 2 | CORRECTION | 20.37 "was never a spread", inside the estimator's noise floor; G17, addenda 452/454 |
| CHFSGD ibkr 1 to 2 | CORRECTION | same daily-bar artefact; CHF.SGD never existed at IBKR, so the route was always synthetic; G18, addendum 490 |

The ISUS 2-to-3 classification contradicts the v3 builder's own docstring,
*"v2 closes on the effective date and is RETAINED — it was true of its own
period"*. R4 clause (a): the contradiction is the finding. The measurement says
the venue charged the max-form throughout the tiered plan (a published minimum
is a floor by definition), so the docstring's "true of its own period" is the
claim that does not hold. It is the one correction that ADMITS: restated, ISUS
on 2026-09-25 at GBP 5,000 known by 2026-10-09 resolves a 5.285 bp commission
instead of 7.6 bp. Only a lookup with a late `known_by` reaches it, and no
production caller passes one today.

## Route (R4, for the two defect claims this note makes)

1. **"The joint replay priced CHFZAR and CHFSGD history on the refuted v1."**
   Step 2, the failing thing's own docstring: *"there is one version per
   instrument"*. Step 5, the store of what happened:
   `artifacts/joint_replay_2026-10-09/run.log` reads *"cost grid CHFZAR.FOREX:
   schedule as of 2026-09-11 versions [('2026-09-11', '2026-09-29'),
   ('2026-09-29', 'None')]"*. The claim survives the routing. The replay's
   sizing reads `mc_portfolio_risk_thresholds.rt_bps` at 2026-10-09 (v2), so one
   run held two answers for one instrument. Re-running it is that script's
   owner's act; the measured effect is in the table above.
2. **"The fee ladder applied a genuine change backwards."** File:
   `adaptive_apex/execution/fee_ladder.py` `resolve_rung`, its own docstring:
   *"Which rung applied to `instrument`, as known by `known_by`"* — it keys on
   `known_by` alone. Measured pre-build (`result_prebuild.json`): Kraken BTC on
   2026-06-15 known by 2026-10-09 resolved 80.0, v1's registered fee being 40.
   Step 4, who consumes it: no production caller, because every one passes
   `known_by == as_of`; the claim is real and was latent. Design (b) makes a late
   `known_by` an ordinary call, so it is fixed in the same build.

## Pre-mortem — how this decision could be wrong

- **A correction mis-classified.** The MC above prices it: 58% false kills for
  a change read as a correction. Mitigation: the kind is declared per step with
  its record, a test fails on any unclassified version step, and
  `restated()` refuses a CHANGE.
- **A caller that should be point-in-time passes a late `known_by`.** Then it
  reads the corrected past. That is correct for a backtest of edge and wrong
  for an audit of a decision; the parameter is the caller's statement of which
  question it asks, and nothing defaults it.
- **The corrected value is itself wrong for the old period.** It is a 2026
  measurement applied to 2026-09; for the replay's clamp it is applied to
  2004-2026. The per-year index suggests CHFZAR was wider earlier. Stated on
  every restated row and carried as a gap here; not priced.
- **Complexity.** Fowler's warning. Bounded: one field, one filter, one
  validity check; corrections are kept out of `schedules`, so every reader that
  counts, classifies or samples versions is unchanged.

## Decision

**Design (b).** It is the only design that answers both questions the estate
asks — what was true (edge) and what we believed (audit) — and it keeps rule 1,
rule 2, the overlap refusal and determinism, adds no estimated row, and leaves
every point-in-time lookup byte-identical (0 of 175 days x every instrument
differ). (c) destroys the audit answer and is what the registry's own comments
already rejected. (d) is better only under an estimator precision the estate's
own data does not show, cannot reach most of the history, and would put
estimates into the single source.

## What was built

- `CostSchedule.corrects`; `CostRegistry.correction_defects`, `corrections`,
  `row_for`; `resolve` sets aside a row a KNOWN correction names; `upcoming` and
  `overlaps` read both lists; `assert_no_overlaps` refuses a malformed one.
  A correction must restate a CLOSED past and be recorded on or after its end,
  which is what keeps every `known_by == as_of` lookup unchanged.
- `VERSION_STEPS` (every step classified with its record), `restated()`,
  `_register_corrections()`; the five restatements are recorded 2026-10-09, the
  day the registry carried them, so a lookup known earlier reads what the
  registry said then.
- The fee-ladder gate in `resolve`: a rung measured outside a schedule's own
  range is declared, not applied.
- `cost_schedule_config.schedule_from_row` refuses `corrects` from config:
  config extends and may never override.
- `execution/cost_surface.py` and `testing/cost_dial.py` find the resolved row
  through `row_for`, so a correction's declared unmeasured set is not read as
  empty.

**Agreement:** the three legs agree. The graded sources (A: the glossary,
SQL:2011, Croushore & Stark) separate the two times and say each question has
its own right answer; our own measurement shows the refuted v1 reaching a real
priced decision (the replay, 0.677 against 0.892) and none of the 14 passes;
the simulation shows (a) falsely killing 88% and (b) about 3%, with (d) helping
only below an estimator noise our data does not show. They disagree on one
point: the A-grade spread literature (Chen & Velikov) prices history with a
time-varying estimate, and our measurement declines to — because at FX on this
feed the estimate's noise is as large as the variation it would capture.

## Open, stated

- `research/backtest_costs.price_window` and `testing/cost_dial` have no
  caller that asks the edge question with a late `known_by`; adopting it is a
  caller's cost act and each would change recorded numbers.
- The joint replay's docstring claim and its two-answers-in-one-run are that
  script's to correct.
- Spread time-variation before a measurement is unmodelled; a venue-matched
  quote history would be needed to model it without the feed-composition doubt.
