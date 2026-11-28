# R-F85 — the cost drift reader compares a median with a p90 (CL-711)

Session A7, worktree wt-A7, 2026-11-13. Research only, stations 1 to 3. No build and no claim.
Cluster F85-US-REALTIME-ENTITLEMENT, row CL-711. The row was logged by A7 under F84 / CL-287
(ledger addendum 1192) and handed to A7 the same day.

## Route (R4)

**The claim, with its file and quote.** `adaptive_apex/execution/venue_fee_measure.py`
`drift_vs_registry` reads *"measured = float(r["median_spread_bps"])"* against
*"registered = sched_obj.spread_bps"*.

**The step that answered: 3, the provenance and its scope.** Each registered spread is a different
statistic, and the row does not record which:

- The US equity quote points (`cost_registry.US_EQUITY_QUOTE_SPREADS_V2`, AMD.US 9.14 and CHRW.US
  16.11) are the **p90** of the account's delayed regular-hours quotes. The registry says so in one
  module constant, `US_EQUITY_QUOTE_STATISTIC = "p90"` (`cost_registry.py:2376`), chosen by the
  pre-registered Monte Carlo `scripts/mc_f81_us_equity_spread_point.py`.
- ~~The fx points are **medians** (`cost_registry.py:2080`: *"USD.CHF median 0.2396 bps"*).~~ *(struck 2026-11-13 at station 4, see "Station 4 onward": only CHFSGD's synthetic legs are medians, summed; CHFZAR's 1.309 is a mean of window means.)*
- No `CostSchedule` field states which statistic its `spread_bps` is. The reader therefore always
  reads the sampler's median.

**Step 4, who consumes the verdict:**

- `adaptive_apex/alerts/rules.py:352`, an alert;
- `adaptive_apex/health/full_assurance.py:744`, the assurance run;
- the `scripts/mc_f10_*` gates.

A DRIFT verdict prescribes a new dated schedule version at the measured figure. That would register
a median where the schedule holds a p90.

**Clause (c).** The sampler's median is realtime-only, and this account has no US realtime
entitlement (F85), so today every US row reads UNMEASURED. That explains why no wrong verdict has
been seen. It does not bound the error once realtime quotes arrive.

## Differential

1. **The schedule does not declare its spread's statistic.** This is the general gap: the reader
   cannot know what it compares against. The fix would be a declared statistic per schedule, with
   the reader reading the same statistic from the row, or refusing as NOT COMPARABLE.
2. **The reader alone is wrong, for the US points only.** The fix would be a lookup that reads
   `p90_spread_bps` for the `US_EQUITY_QUOTE_SPREADS_V2` schedules. It is narrower, and it
   remembers one table rather than reading the schedule. The next point registered as a p90 would
   repeat the defect.

**What separates them:** the registry already holds two statistics (the fx medians and the US
p90s), so the defect is in what a schedule records, not only in one reader. Reading 1 is taken,
subject to the classification below.

**Measured on this tree.** `scripts/ibkr_quote_spread.py` writes both `median_spread_bps` and
`p90_spread_bps` for realtime samples (lines 211 to 212), plus delayed equivalents, so the row
already carries the statistic the US schedules need.

## Classification (drill step 6), open

Adding a descriptive field to `CostSchedule` moves no figure. The figures, and the statistic the
US points were registered at, were already ruled under F81 / CL-281. But it is a change to the cost
registry's schema, and any existing schedule whose statistic is not on its own record needs one
declared. Declaring "median" for a schedule whose basis says nothing would itself be a claim.

**Station 4 must decide:** either an UNDECLARED state that the reader refuses to compare (it says
NOT COMPARABLE rather than DRIFT), or a per-schedule declaration read from each schedule's own
basis text, each one cited. **Proposed:** UNDECLARED by default, US points declared p90, and the fx
points declared median from their cited basis. Nothing about a figure moves.

## Next

~~Plant first: a US-shaped row carrying a median of 7.31 and a p90 of 9.14 against AMD.US's 9.14
reads DRIFT today;~~ *(struck 2026-11-13: measured, it reads EQUAL on HEAD, see "Station 4 onward")* the twin is an fx row read against its median. Then build, after the F166 close.

## Station 4 onward (build, 2026-11-13, session A7, claim at cb75de43)

Two corrections to stations 1 to 3 first, both found by measuring and both struck above:

- **The fx points are not all medians.** CHFSGD's 0.5522 is the sum of two leg medians. CHFZAR's 1.309 is *"the
  pooled mean of the three window means"* (`cost_registry.py`, the G17 block). The Roll rows (SPY, XAU, MCK, PSO,
  ABBN, DPLM, 009150, and EURUSD's estimate) are one-sided bounds or estimates. The 2026-09-22 US v1 rows are one
  tick a priori. The Kraken rows fold the spread into the taker figure. Exactly one constant on record names a
  sample statistic: `US_EQUITY_QUOTE_STATISTIC = "p90"`.
- **The planned plant did not fail.** On the 2026-09-30 basis, median/p90 is 7.31/9.14 = 0.80, inside the reader's
  25% tolerance (`MEASUREMENT_SPREAD_TOLERANCE_REL`), so it read EQUAL on HEAD. The defect runs two ways. A FALSE
  DRIFT happens when a day's median falls below 0.75 of its p90. A MISSED DRIFT happens when the p90 moves and the
  median does not, and that is the larger exposure (see the simulation).

## Gap (R3)

**Missing:** a declaration, on the schedule, of which sample statistic its `spread_bps` is. **What the system does
without it:** `drift_vs_registry` reads the sampler's median against every registered spread, so a p90 point is
judged on the wrong statistic, and a DRIFT verdict's prescribed act would register a median over a p90.

**Built:**
- `CostSchedule.spread_statistic`. It is one of `SPREAD_STATISTICS = ("median", "p90")`, each the name of a field
  the samplers write (`<name>_spread_bps`), or `""` for UNDECLARED. Any other value is refused at construction.
- The US v2 builder declares `US_EQUITY_QUOTE_STATISTIC`. Every other schedule stays UNDECLARED, by the corrections
  above.
- The reader reads the declared statistic. A row without it is NOT_COMPARABLE, and no other statistic is read in
  its place. An undeclared schedule keeps the median read, and its verdict says so (`statistic: "UNDECLARED"`).
- `latest_measurements` carries `p90_spread_bps` through.
- `_drift_text` names the NOT_COMPARABLE rows.
- Both samplers' p90 is now NEAREST-RANK, the convention the registered US p90 was read at
  (`quote_rth_summary`, `quote_statistics`). It was `sorted(sp)[int(0.9*(n-1))]`. This is F84's third LEFTOVER,
  whose LIMIT rested on *"no reader consumes the sampler's realtime p90"*, a premise this build ends.

**What the mechanism does that the check does not require:** any future schedule can declare its statistic and is
then read like for like. A declared statistic the row cannot supply is refused, not substituted. An undeclared
verdict says it is undeclared, so the assumption is visible on the nightly line. The two sides of a p90 comparison
share one quantile convention.

## Classification

**Decided: not parked.**
- No money, venue order, universe, compliance, amendment or append-only rewrite.
- No NEW NUMBER in a decision path. The declared "p90" is the statistic F81 / CL-281 already selected and
  registered (`scripts/mc_f81_us_equity_spread_point.py`). The tolerance is unchanged. No registered figure moves.
- The schema field changes no lookup, since `price()` never reads it.
- The p90 convention change touches a recorded statistic that no registered figure was derived from.

**The one design choice, made here and surfaced as a provisional:** UNDECLARED keeps the median read, labelled. The
alternative, which station 3 proposed, was to refuse UNDECLARED as NOT_COMPARABLE. That would silence Kraken's and
CHFZAR's nightly spread verdicts. It would also change behaviour pinned by `test_venue_fee_measure` and
`test_venue_fee_drift_join`, which R3 forbids doing in the same act as a build.

## Pre-mortem

Assume this fix failed within a month. Why?
- **A new p90 point is registered through a builder that does not declare it.** The median read returns, labelled
  UNDECLARED on the line. No structural marker can force a declaration without a keyword gate over basis prose, and
  REG-35e refuted that kind of gate here. Stated as a limit.
- **A realtime p90 is noisier than a median at small n.** At n = 5 the shipped reader is wrong about 20% of the
  time (simulation). The sampler's runs are 17 to 60 samples. The criterion was set at n >= 17 before running.
- **Old stored rows are read with the new convention.** They are not: stored rows keep their written p90, and no
  reader re-derives it. On the live store, 4 of 6 realtime rows would differ by 0.005 to 0.31 bps (CHFZAR), and
  none is a US row.

## Research, graded

| Source | Grade | Finding | Use |
|---|---|---|---|
| Hyndman & Fan (1996), "Sample Quantiles in Statistical Packages", *The American Statistician* 50(4) | A | Nine sample-quantile definitions in common use, which give different values on the same sample | Decides the convention leg: a comparison of two p90s must fix one definition. The registry's is nearest-rank (inverse ECDF, H&F type 1); `int(0.9(n-1))` is a floor of type 7's position |
| Huber (1981), *Robust Statistics* (Wiley); Rousseeuw & Croux (1993), *JASA* 88 | A | The median is the robust location statistic, and an upper quantile has higher variance | **Argues the other way:** the median is the better DETECTOR of a change. Answered: the verdict prescribes registering the measured figure, so the statistic compared must be the statistic charged. Its variance is the cost, measured in the simulation (about 4% wrong at n >= 17) |
| `scripts/mc_f81_us_equity_spread_point.py` and `research/R-F81-us-equity-spread-point.md` | D, our own simulation | Selected p90 as the charged statistic by a pre-registered fallback | Shapes it: the statistic is ruled, and only its comparison was missing |

Decided on A, with D shaping. No C was relied on.

## Reconciliation

- **Code:** one reader of one statistic, and registry points of five kinds.
- **Vault:** F81 ruled p90 as the charged US statistic. The F84 addendum (1192) named this comparison as a LIMIT,
  inert until F85's entitlement.
- **Research:** a statistic and its quantile definition must match on both sides of a comparison.

They disagree for one reason: **an unbuilt intent.** F81 recorded the statistic in a module constant, not on the
schedule, so the reader could not see it. A second, smaller disagreement is between two owners of "p90" (the
sampler and `quote_rth_summary`). It is the same unbuilt intent, and both are closed here.

## Measurement on our stores

Measured on this tree 2026-11-13, on the live `data/health` stores, read only:
- `latest_measurements` gives 20 rows. Every verdict is identical between HEAD cb75de43 and this build, both run
  from clean copies (`git archive HEAD` against the built tree). The build is inert today, as clause (c) says:
  spread verdicts are kraken BTC-USD EQUAL, CHFZAR.FOREX EQUAL, CHFZAR EQUAL and EURUSD.FOREX DRIFT (pre-existing).
- No US realtime sample exists (F85 / CL-286), so no p90-declared schedule is read today.
- `ibkr_quote_spreads.jsonl` has 21 rows, 6 of them with a realtime p90. The two conventions differ on 4, all
  CHFZAR: 1.621 vs 1.626 (n=59), 1.484 vs 1.622 (n=3), 1.500 vs 1.515 (n=33), 1.425 vs 1.733 (n=12).
- On the 2026-09-30 US fixture the conventions coincide (a tie at 9.14), and 9.14 is the registered figure.

## Simulation

`scripts/mc_cl711_spread_statistic.py --run-on 2026-11-13` (R24 literal in the script, n = 3000, seeds 7, 11,
739933).
- **Setup.** Lognormal daily quotes, scaled so the healthy population p90 equals AMD.US v2's 9.14. Sigma is 0.17
  (the record's median/p90), 0.30 or 0.45. Scenarios: healthy, x1.6, x0.6, and a 30% tail at x2.2. Samples per day:
  5, 17 or 60. Truth is the population p90 against 9.14 at the reader's own 25% tolerance.
- **Arms.** Both go through the shipped `drift_vs_registry`. The plant's registry differs by AMD v2's
  `spread_statistic = ""`.
- **Criterion, fixed before running.** GREEN iff, on every seed, the shipped reader's wrong rate is below the
  plant's and is at most 0.10 at n >= 17. The plant is RED iff its wrong rate at n >= 17 exceeds 0.10.
- **Result: GREEN, plant RED on every seed.** At n >= 17 the shipped reader is wrong 0.038 to 0.040 of the time,
  against 0.502 to 0.508 for the plant. By scenario (seed 739933, n >= 17), shipped against plant: healthy 0.037
  vs 0.664, wider 0.024 vs 0.732, tail 0.060 vs 0.651, narrower 0.032 vs 0.000. The median read is right only when
  every quote narrows.
- **Record:** `artifacts/mc_cl711_spread_statistic/mc_cl711_2026-11-13.json`.
- **Scenario coverage.** Both directions the research names are in it: false DRIFT (healthy, sigma >= 0.30) and
  missed DRIFT (tail).

## Break-test before adopting (the seven)

- **Reused holdout:** none. Nothing is fitted, and the "p90" was selected by F81's own gate, not here.
- **Hindsight labels:** truth is the generating world's population p90, not the reader's output.
- **Small N per cell:** 36 cells at about 83 draws each per seed. n = 5 days are noisy, and the criterion was set
  at n >= 17, the sampler's real run length, before running.
- **Uncounted trials:** one gate design, run once at n = 3000.
- **Cost differences:** none charged. `price()` never reads the field.
- **A settled ruling it re-opens:** none. F81's p90 stands, and the tolerance stands.
- **An existing module it duplicates:** none. It reuses `spread_estimate._nearest_rank`, F81's constant and the
  reader's tolerance.

**Agreement:** code, vault and research agree that the US points are p90s and must be read as p90s, on one quantile
convention. They **disagree** on the undeclared rows: research would refuse a comparison it cannot ground, while
the code keeps the median read for Kraken, CHFZAR and the rest. That is kept, labelled, and surfaced as a
provisional, because refusing would silence two live verdicts.

## Leftovers named

- Every undeclared spread point is still read as a median, labelled UNDECLARED. A future p90 point registered
  outside the US v2 builder inherits that. It is not forced, because a keyword gate over basis prose was refuted
  here (REG-35e).
- CHFZAR's point is a mean of window means and is read against a one-run median. The two are close on the record
  (1.226 vs 1.309, EQUAL), but they are not the same statistic. Declaring a "mean of window means" statistic needs a
  multi-window reader that does not exist.

*Dated addition, 2026-11-18 (session A6, F74 / CL-322; a restatement, not new research):* this note grades
its sources in a table whose grade sits in a later column, and `tools/r24_conformance.py` reads a grade only in a
table's FIRST column. The rows below copy this note's OWN grades, unchanged, each citing the line it restates.
No source is added and none is regraded.

| Grade | Source, as graded in this note |
|---|---|
| A | Hyndman & Fan (1996), "Sample Quantiles in Statistical Packages", *The American Statistician* 50(4) (line 140) |
| A | Huber (1981), *Robust Statistics* (Wiley); Rousseeuw & Croux (1993), *JASA* 88 (line 141) |
