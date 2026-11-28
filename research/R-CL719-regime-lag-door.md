# R-CL719 — the regime-lag door, re-opened (CL-03, with CL-715 folded in)

Session A2, worktree wt-A2, 2026-11-14. Re-opened by Hussain ("yes"; ledger
2e00409a, a note under addendum 1221) and routed to A2 under his four-step
method (ledger a1a58fce). The steps are:

1. break-test the statistic and the bound, each on its own;
2. research at each break, from any field whose method transfers;
3. refine the options;
4. only then run a pre-registered simulation comparing the refined set.

Logged through the door as **CL-719** (vault 4db673d, repo c7e8d626), cluster
F01-JUDGE-VALIDATION-SET. CL-03 itself stays FOLDED as CR-GATES-CAN-FAIL; this
row carries the re-open. CL-715's research is `research/R-CL715-class-dial-holdout.md`.

**Status: step 1 done; steps 2 to 4 open.** This note is appended as each step
completes.

## The record (R4 step 5: the store of what happened)

Derived from data, read-only, by `scripts/measure_cl719_stale_share.py`:

- **Failures store:** `data/loop_state/bg_failures.jsonl` holds 798 rows
  carrying `regime_lag_shadow`, run_on 2026-10-07 to 2026-11-13; **0
  would_reject**.

  | interval | n | min | median | p90 | max |
  |---|---|---|---|---|---|
  | 1d | 702 | 0.007 | 0.084 | 0.126 | 0.170 |
  | 4h | 39 | 0.018 | 0.038 | 0.093 | 0.125 |
  | 8h | 39 | 0.008 | 0.054 | 0.101 | 0.118 |
  | 1h | 12 | 0.035 | 0.069 | 0.082 | 0.084 |
  | 15m | 6 | 0.058 | 0.095 | 0.101 | 0.101 |

- **Passes store:** `data/loop_state/bg_passes.jsonl` holds 34 passes since
  2026-10-08, all run_on 2026-10-29 and all route `hold-premium`. None carries
  the shadow. The cause is not a dropped field: `adaptive_apex/research/hold_route.py`
  assembles its gate 1 with `median_lag_bars=0.0` and *"vacuous: no regime
  label is consumed"*, and the hold route never calls `stale_share_shadow_for`.
  So no strategy judged by `judge_survivor` has passed since the shadow went
  in, and the shadow's record is failures only. That answers amos-assistant's
  "where do passed rows carry it": they do not, and on that route they need not.
- **Dial store:** `data/loop_state/bg_regime_dials.json` holds 15 dials, all
  0.0 (2026-10-03). The median door passes every cell.

## Step 1 — break test

### The bound, 0.25, on its own

**It breaks: 0.25 is above every value the statistic reaches.**
- Live: max 0.170 over 798 rows.
- Synthetic, through the shipped labellers (20 seeds, 2,000 bars each): no
  regimes (iid returns) gives median 0.014 and max 0.033. With regimes (a
  two-state Markov volatility switch, persistence 0.995, volatility ratio 3)
  it gives median 0.049 and max 0.154.

A strongly regime-switching series does not reach the bound, so the bound
cannot reject what it exists to reject. It was chosen a priori in addendum 623,
and the shadow was the planned check on it. The shadow has now answered: "nothing".

### The statistic, the stale share, on its own

**It holds in one respect: it sees regimes.** The probability that a regime
series reads higher than a regime-free one is 0.86 (0.5 would mean blind). The
median lag does not have this property (CL-03).

**It breaks in another: it is blind to the hold.** The stale share divides the
stale bars by ALL regime bars, so a long regime dilutes a late entry. The harm
the door exists for is a strategy acting on a stale label for a large part of
its own trade. Measured per regime entry against the cell's own median hold
(the door's threshold), over 785 live rows:
- stale bars per entry divided by hold: median 0.256, p90 0.691, max 3.86;
- 21.7% of cells are at or above half the hold;
- 4.2% are at or above the whole hold.

Every one of those cells passes at 0.25. (The per-entry figure counts an
unresolved regime as stale for its whole length, so it is an upper reading;
the share that are unresolved is carried on each row.)

**It may break in a third way: exposure.** The rule families `judge_survivor`
judges (`scripts/run_specifications.py` `SINGLE`: breakout, ma_cross,
ts_momentum, ...) do not read regime labels in their signals. Labels enter
through alignment (`d in labels`), the regime cells the data gate builds and
deploys by, and the forward regime weights. So the harm reaches a strategy
only through WHICH regime it is deployed in. The hold route declares exactly
this: *"no regime label is consumed"*. Step 2 must establish the exposure
path before any door is sized to it. A door on a harm a strategy is not
exposed to is a different defect from a door that cannot fail.

### What step 1 hands to step 2

- **B1:** a bound above the reachable range. What transfers from fields that
  set alarm thresholds against a measured null?
- **B2:** a share statistic diluted by long regimes, blind to the consumer's
  horizon. What transfers from detection-delay measurement (quickest
  detection, alarm latency against a decision horizon)?
- **B3:** the exposure path. Which consumer of the label does a late label
  harm, and should the door be per consumer rather than per strategy?
- Side by side: CL-04, the regime-exit monitor (AUC 0.846 / 0.753, no
  consumer), as a candidate consumer or detector.
- And CL-715: whatever statistic survives is measured on the dev window only.

## Step 2 — research at the breaks

### B3 first, because it decides what a door should measure: the exposure path (answered from the code, R4 steps 2 and 4)

The regime-lag door has one designed consumer, the **nested regime test**:
- `adaptive_apex/research/regime_weight_test.py` gives position = signal x
  w(regime), and `LagMeasurement.door_passes` is its precondition. It reports
  *"The station had zero callers"*, and its wire is registered as a row blocked
  on F19.
- Phase 4 authorises the default (volatility-scaled) case only. The
  regime-conditioned challenger is refused.
- The edge-map regime weights ride on judged rows and birth records, and are
  *"Still not acted on"* (`adaptive_apex/research/spawn.py`).
- T1 paper trading records `regime_at_decision="unlabelled-T1"`.
- The hold route says *"vacuous: no regime label is consumed"*.

So **today no deployed decision acts on a filtered regime label**, and a late
label reaches no position. The door gates every judged strategy for a harm
with no path to it. That is a third break, separate from B1 and B2.

CL-04 is the other side of the same picture. The regime-exit monitor
(`runtime/regime_exit.py`, AUC 0.846 on RISK_ON_TREND n=1,830 and 0.753 on
RISK_OFF_TREND n=733) is a measured detector with no decision consumer either.
Its consumer is the unruled half of the 2026-08-19 sizing ruling (Hussain's),
and its loop does not run (CL-123).

### Sources, graded and re-read on 2026-11-14 (abstracts and citing reviews where the full text was not retrieved; marked)

| # | Source | Grade | Finding | Break | Use |
|---|---|---|---|---|---|
| 1 | Lorden, "Procedures for reacting to a change in distribution", Ann. Math. Stat. 42(6) 1897-1908, 1971; Moustakides, Ann. Stat. 14, 1986 (min-max optimality of CUSUM) | A (read through citing papers) | the quality of a detector is its DELAY PER CHANGE (worst-case expected delay), traded against a stated false-alarm rate (ARL to false alarm). Neither is a share of time | B2, B1 | measure lag per regime entry, not as a share of all regime bars; set any bound against a stated false-alarm rate on a NULL |
| 2 | Shewhart / SPC control limits (Montgomery, *Introduction to Statistical Quality Control*, standard text) | A | an alarm limit is set from the IN-CONTROL distribution at a chosen false-alarm rate, never above the reachable range | B1 | a bound is a quantile of a stated null, so it is reachable by construction |
| 3 | Murphy, "What is a good forecast?", Weather and Forecasting 8(2) 281-293, 1993 | A (abstract and verification literature; full text not retrieved) | goodness has three types: consistency, quality and VALUE, and value is specific to a user's decision | B2, B3 | a label's lateness has value or harm only relative to its consumer's horizon (the hold) and only where a consumer exists |
| 4 | Nystrup, Madsen & Lindström, "Dynamic portfolio optimization across hidden market regimes", Quantitative Finance 18(1) 83-95, 2018 | A | the regime-based allocation is tested with an explicit one-day implementation delay and transaction costs | B2 | the field states delay in the consumer's own decision units |
| 5 | Romero-Brufau et al., early-warning-score metrics, Critical Care 2015 (PMC4535737); Chromik et al., ICU alarm review, Front. Digit. Health 2022 | A | AUROC alone is not useful before deployment. Report the alert burden (alerts per day per 100 patients) and titrate the threshold against it. Alarm systems without positive predictive value produce fatigue | B1 | a bound is judged by what it would flag on the real population, before deployment, which is exactly the shadow's purpose |
| 6 | Kaplan & Meier, JASA 53, 1958 | A | a time-to-event distribution with censored observations is estimated by counting the censored as at risk, never by dropping them | B2 | "never caught" regimes are CENSORED delays (at least the regime's length). The median door drops them (CL-03: 16-29% never caught), and that is part of why it reads 0.0 |
| 7 | Kerr, "HARKing", PSPR 2, 1998; Nosek et al., PNAS 115(11), 2018 | A | ARGUES THE OTHER WAY: a criterion set after seeing the results is accommodation passed off as prediction | B1 | re-setting 0.25 to a quantile of the 798 observed rows would make the door reject a chosen share BY CONSTRUCTION. A new bound must come from a null or a consequence, fixed before its own shadow record |
| 8 | Ang & Timmermann, "Regime changes and financial markets", Annual Review of Financial Economics 4, 2012 | A | ARGUES THE OTHER WAY: regimes are inferred with an unavoidable lag, and filtered probabilities move only after the change | B2 | any real-time labeller is late. A door that rejected lateness as such would reject every regime consumer, so the question is lateness RELATIVE to the hold, never lateness itself |

No B or C source is used.

### The pattern across fields, at each break

- **B1, the bound:** every field that sets alarm thresholds sets them against
  a stated null at a stated false-alarm rate (1, 2) and checks the burden on
  the real population before arming (5). The 0.25 was a priori with neither.
  Source 7 forbids the shortcut of fitting it to the record.
- **B2, the statistic:** detection is scored per change, in the consumer's
  units (1, 3, 4), with misses counted as censored rather than dropped (6). The
  stale share is a share of all regime bars, which dilutes per-entry delay, so
  it fails the first two of those. The median door fails the third.
- **B3, exposure:** value is the consumer's (3). Where no consumer acts, the
  honest record is the hold route's: declared vacuous, with the reason.

## Step 3 — the refined options (to be simulated in step 4; nothing built)

- **O0, status quo.** Median door gating (always passes); stale share in
  shadow at 0.25 (never rejects).
- **O1, a stale share against a null.** Keep the statistic and set the bound
  per series from regime-free surrogates of that series (shuffled returns
  through the same labellers), rejecting above their p95. Fixes B1 only.
- **O2, delay per entry against the hold.** For each regime entry, the bars
  until the filter catches it, with a miss censored at the regime's length
  (Kaplan-Meier). Reject when the censored p75 delay is at least a stated
  fraction of the cell's median hold. This repairs the door's ORIGINAL form
  (lag < hold, `door_passes`) with a statistic that can fail. Fixes B2. The
  fraction is an a-priori number, so it is Hussain's ruling (R1 basis written
  with it), and it goes to shadow first, as 623 did.
- **O3, consumer-scoped.** O2 (or O1) is evaluated only where a regime
  consumer acts: the nested test's challenger, or any later regime-conditioned
  sizing (CL-04's consumer). Everywhere else the door is recorded vacuous with
  its reason, as the hold route already does. Fixes B3.
- **CL-715, inside every option.** The measurement is the CELL's own, on its
  dev window (as `stale_share_shadow_for` already is: *"a new measurement, not
  a new config, so no trial is registered"*). The class dial and its holdout
  read retire with the median door. If the median door is kept (O0), CL-715's
  dev-window fix (R-CL715) applies instead.

**Step 4, pre-registered before it runs:** synthetic worlds with a known
regime path. Strategies are deployed by the filtered label, with a known
harm: the return lost on bars the label was stale, as a share of the hold.
Compare O0 to O3 on false rejection of unharmed strategies and rejection of
harmed ones, at a fixed and a fresh seed, plants RED, and check that no
scenario from sources 1-8 is missed.

## Dated correction, 2026-11-14 (session A2): B2 restated, O2 withdrawn, and the sharper break found

**What was checked.** Before writing step 4, I read the estate's own earlier
study, which R4 step 6 should have reached first (the step skipped, for the
record).

**What it says.** `research/R-I50-door-rulings.md` section 4, with
`scripts/mc_regime_lag_statistic.py` (seed 20261005, 1,620 worlds), found
that *"No lag quantile compared to the hold discriminates: the hold is the
wrong comparator. A missed 250-bar regime against a 5-bar hold is a huge lag
and a small damage"*. The stale share was chosen because it tracked the damage.

**What it corrects.**
- Step 1's B2 ("blind to the hold") rests on stale bars per entry divided by
  the hold, which is a lag-against-hold reading of exactly that kind. ~~It
  breaks in another: it is blind to the hold.~~ That claim is WITHDRAWN as a
  break of the statistic. The 21.7% and 4.2% figures stand as measurements,
  not as harm.
- ~~O2, delay per entry against the hold~~ is WITHDRAWN: R-I50 already
  simulated its family and it does not discriminate.

**The sharper break, measured.** R-I50's damage oracle is, by construction,
close to the stale share itself (the share of held bars on a stale label), so
that study could not test the statistic's TRUTH. In production the truth is
`smoothed_labels`, which uses the same `features_at` as the filter and differs
only in the volatility threshold (whole series against trailing). On worlds
with a KNOWN regime path (`measure_cl719_stale_share.py` TRUTH leg, 40 seeds,
2,000 bars, persistence 0.995, volatility ratio 3):

| truth | median stale share | max | worlds at or above 0.25 |
|---|---|---|---|
| smoothed labels (what the door uses) | 0.055 | 0.179 | 0 of 40 |
| the true regime path | 0.142 | 0.327 | 6 of 40 |

The true stale share exceeds the proxy in 37 of 40 worlds. **The door's truth
shares the filter's features, so it agrees with the filter far more often
than the regimes do. The statistic understates real staleness by a factor of
about 2.6, and that is why 0.25 is never reached on the record.** B1 (the
bound above the reachable range) is therefore largely a CONSEQUENCE of this
break, not a separate one.

**Sources for the new break (graded):** Kim, "Dynamic linear models with
Markov-switching", Journal of Econometrics 60, 1994 (the two-sided smoother
for a regime model, an independent hindsight estimate) is grade A. Hamilton,
Econometrica 57, 1989 is grade A. A truth built from a model of the regimes,
not from the filter's own features, is the field's standard. Arguing the
other way: Ang & Timmermann 2012 (source 8). Any hindsight truth is itself
estimated, so a model-based smoother has its own error, and that has to be
measured on synthetic paths before it is trusted.

**The options, revised:**
- **O0, status quo.** Unchanged.
- **O1, a stale share against a null.** Unchanged, but it inherits the
  proxy's understatement.
- **O2', a stale share against an independent truth.** The filtered labels
  are measured against a hindsight labeller that does NOT share the filter's
  features: a two-state Markov-switching smoother (Kim 1994) fitted on the dev
  window. Fixes the new break. Its own error is measured on known paths before
  use.
- **O2'', a calibrated proxy.** Keep the smoothed truth and correct the stale
  share by its measured understatement on known paths. Cheaper, but it
  depends on the synthetic worlds resembling ours. Weaker, and listed so the
  simulation can say so.
- **O3, consumer-scoped.** Unchanged: whichever statistic survives is
  evaluated only where a regime consumer acts (B3).
- **CL-715** stays inside every option (the cell's own dev window).

**Step 4 (not yet run) now compares** O0, O1, O2', O2'' and each under O3. The
oracle is the stale share against the TRUE path on known-regime worlds, a
truth no candidate sees. Measured are: hit rate on worlds harmed beyond a
stated level, quiet rate on regime-free and unharmed worlds, and false
rejection of strategies that consume no label.

## Step 4 — the pre-registered simulation, and what it found

`scripts/mc_cl719_regime_lag_door.py` was committed before its gate run
(8cfc6c35), with clauses M1-M4 and R24 in its docstring. Run size: 400 worlds
per seed. Calibration: c = 4.036 (seed 9999, 100 regime worlds, used by O2cal
only). The table gives hit rate on harmed worlds and false-fail rate on
not-harmed worlds.

| option | seed 7191 (21 harmed) | seed 7192 (16) | fresh 20261114 (30) |
|---|---|---|---|
| O0 status quo | 0.000 / 0.000 | 0.000 / 0.000 | 0.000 / 0.000 |
| O1 | 0.381 / 0.256 | 0.438 / 0.224 | 0.400 / 0.316 |
| O1 +O3 | 0.381 / 0.098 | 0.438 / 0.091 | 0.400 / 0.162 |
| O2c | 0.048 / 0.084 | 0.125 / 0.062 | 0.100 / 0.089 |
| O2c +O3 | 0.048 / 0.034 | 0.125 / 0.031 | 0.100 / 0.049 |
| O2cal | 0.095 / 0.116 | 0.125 / 0.112 | 0.200 / 0.165 |
| O2cal +O3 | 0.095 / 0.042 | 0.125 / 0.047 | 0.200 / 0.095 |

- **M1 holds:** the status quo hits none of the harmed worlds. The defect is
  reproduced, and it is the RED plant.
- **M2: NO option is admissible on any seed.** R-I50's bar is hit >= 0.80 with
  false-fail <= 0.20, and the best, O1 +O3, reaches about 0.40 at 0.09-0.16.
- **M3 holds:** every unscoped option rejects 6-30% of strategies that consume
  no label; every scoped one rejects none.
- **M4: the seeds agree** (none admissible).

**Scenario coverage against the research.**
- Per-change delay against a null (1, 2) is O1 and O2c.
- The consumer's horizon and exposure (3) is O3.
- Censored misses (6) are inside `measure_lag`'s stale bars.
- Fitting the bound to the record (7) is excluded by construction: O2cal's
  ratio comes from a separate seed.
- Unavoidable lag (8) is why the oracle is a share at a harm level, not lag
  itself.
- Not covered: a model-based truth (Kim 1994), because statsmodels is a
  test-side oracle only (R-EST-9) and is not installed here. A LIMIT.

**What step 4 says (R3: a build that does not move the verdict is the
finding).**
1. **None of the series-only statistics this note found can gate
   regime-label lateness to R-I50's standard.** In production the door sees
   only the series and labellers built on the filter's own features. On
   worlds where the truth is known, the closest the door gets is O1 at about
   0.40 of the harm. The gap is larger than any choice of statistic or bound
   among these.
2. **Scoping (O3) is the one change that helps every option and costs
   nothing:** it removes all rejections of strategies that cannot be harmed.
   Today that is every strategy (B3).
3. **O2c's rank correlation (0.664) did not become power.** Its regime-free
   null also inflates, so the null's max is too high a bar. A
   different null quantile is an untried refinement. It is recorded and NOT
   run, so that it does not become an uncounted trial.

## Break test (of what is recommended)

- **Reused holdout:** none. The calibration is a separate seed, and the gate
  seeds were fixed before the run.
- **Hindsight labels:** the oracle is the known path, which no candidate sees.
- **Small N per cell:** 16-30 harmed worlds per seed. The hit rates carry se
  0.09-0.12, so 0.40 against 0.80 is about four standard errors short.
- **Uncounted trials:** a 20-world smoke run, then the registered run. Two.
- **Cost differences:** none.
- **A settled ruling it re-opens:** addendum 623 (the stale share at 0.25),
  which is the point of the re-open, and the §43 gate-1 door list if the door
  is retired or scoped. That is Hussain's.
- **An existing module it duplicates:** none. It uses `regime_lag`,
  `regime_estimator`, `door_passes` and `regime_fit`'s ratified
  specification (not run).

**Agreement:** the code (no consumer acts on a label), the vault (623 ruled
the stale share pending its shadow, and the shadow says nothing) and the
research all agree that a lateness door matters only where a consumer acts,
and must be scored per change against a null. They DISAGREE on whether a
series-only door can be good enough. R-I50 found the stale share
discriminates against its own oracle. This note finds that oracle nearly
circular, and against a known truth no series-only option reaches the bar.

## The ask (one, to Hussain via amos-assistant)

- **(A), recommended.** Scope the regime-lag door to strategies that consume a
  regime label (O3). It is recorded vacuous, with its reason, everywhere else,
  which is today every judged strategy, exactly as the hold route already
  records it.
  - Retire the class dial with the median (CL-715 resolved by retirement).
  - Keep the stale share as a shadow on the cell's own dev window.
  - Make a regime-consuming decision (the nested test's challenger, CL-04's
    sizing consumer) carry its own lateness check against its own forward
    paper P&L before it is wired, because the series alone cannot detect the
    harm (measured).
- **(B)** Arm O1 +O3 as the gate (hit about 0.40, false-fail 0.09-0.16): a
  weak detector, admitted below R-I50's bar.
- **(C)** Keep the status quo (an inert door) with CL-715's dev-window fix
  (R-CL715).

## Dated correction to the B3 audit, 2026-11-16 (session A2; found by amos-assistant)

**What was wrong.** Step 2's B3 says *"today no deployed decision acts on a
filtered regime label"*. That missed one consumer:
- `adaptive_apex/research/pilot_test.py` KILLS a candidate whose pilot window
  *"spanned fewer than two distinct regime labels"*. The check is
  `if len(states) < 2`, and it counts FILTERED labels.
- It is called from `scripts/loop_background.py` with `regime_labels=plabels`.

It is a creation decision on the label, not a position. The B3 claim holds
for positions only. The fabric and tester loops read no regime label
(amos-assistant's grep, 2026-11-16).

**Can a late label change the pilot's count? Yes, measured.** In the PILOT
leg of `scripts/measure_cl719_stale_share.py`: 200 known-regime windows of 120
bars, before a split at 70% of the series.
- Of the 96 windows that truly span both volatility states, 10 read fewer
  than two filtered labels. That is a kill that lateness (or a miss) can cause.
- Of the 104 windows that truly span one state, 62 read two or more labels.
  The filtered count also splits a volatile state by direction and flips on
  noise.

So the count is a noisy proxy for regime diversity in both directions. On the
live pool (`data/trials/kc4_pool.jsonl`, read-only), 648 pilots were killed on
the label rule, and 625 of them were also killed on the trade count. **23 turned
on the label rule alone.**

**What follows.** Option (A)'s vacuous reason must state the pilot's use, and
it does (`loop_background.REGIME_LAG_SCOPE_REASON`). Whether the pilot's
label rule should change is a separate question, not this door. It is
recorded here as a finding and not acted on.

## Built (option (A), ruled by Hussain "recommendation taken", ledger 37c72257)

- `robustness_gate.assemble` gains `regime_consumer`:
  - `None` records the door PASSED, with no value and no threshold, on
    branch `no_regime_consumer`, with a required reason;
  - a name keeps the comparison and names the consumer;
  - left unstated (`CONSUMER_UNSTATED`), the door reads exactly as before, so
    the calibration and measurement scripts are unchanged.
- `judge_survivor` states `regime_consumer=None` with
  `REGIME_LAG_SCOPE_REASON` and no longer calls `class_dial`. CL-715 is
  resolved by retirement: the holdout-reading dial is neither measured nor
  read by the judge.
- The stale-share shadow stays on `series[:dev_end_i]`.
- The hold route states `regime_consumer=None`, where it used to fake the
  vacuity with a 0.0 lag.
- Plants: `tests/test_cl719_regime_lag_scope.py`.

**A consequence, stated.** `bg_regime_dials.json` and
`bg_regime_lag_live.json` stop being rewritten by the judge.
`HC.store_liveness` learns each store's cadence and has no way to be told a
store was retired on purpose, so it will name them as stopped once their
deadlines pass. That is the checker telling the truth, and the missing
retirement is logged as its own row.

*Dated addition, 2026-11-18 (session A6, F74 / CL-322; a restatement, not new research):* this note grades
its sources in a table whose grade sits in a later column, and `tools/r24_conformance.py` reads a grade only in a
table's FIRST column. The rows below copy this note's OWN grades, unchanged, each citing the line it restates.
No source is added and none is regraded.

| Grade | Source, as graded in this note |
|---|---|
| A | Lorden, "Procedures for reacting to a change in distribution", Ann. Math. Stat. 42(6) 1897-1908, 1971; Moustakides, Ann. Stat. 14, 1986 (min-max optimality of CUSUM) (line 133) |
| A | Shewhart / SPC control limits (Montgomery, *Introduction to Statistical Quality Control*, standard text) (line 134) |
| A | Murphy, "What is a good forecast?", Weather and Forecasting 8(2) 281-293, 1993 (line 135) |
| A | Nystrup, Madsen & Lindström, "Dynamic portfolio optimization across hidden market regimes", Quantitative Finance 18(1) 83-95, 2018 (line 136) |
| A | Romero-Brufau et al., early-warning-score metrics, Critical Care 2015 (PMC4535737); Chromik et al., ICU alarm review, Front. Digit. Health 2022 (line 137) |
| A | Kaplan & Meier, JASA 53, 1958 (line 138) |
| A | Kerr, "HARKing", PSPR 2, 1998; Nosek et al., PNAS 115(11), 2018 (line 139) |
| A | Ang & Timmermann, "Regime changes and financial markets", Annual Review of Financial Economics 4, 2012 (line 140) |
