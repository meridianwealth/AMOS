# R-CL973-1 — how far back CROSS-2's back-label reaches, given the ruled "from 1993" (F32, CL-973): the four steps

Session A3, worktree wt-A3, 2026-12-03. Ask id R-CL973-1. Hand F32-REGIME-LOOPS-NOT-RUNNING (batch B-2026-12-03,
Hussain: *"approving the batch"*). CL-973 is BUILT by A4 at f782c9ab (addendum 1447,
`research/R-CL973-cross2-back-label.md`), labelling 2012-03-19 .. 2021-07-21. The claim to fold it was refused as
ruling-blocked by R-CL973-1. amos-assistant chose route (2): A3 writes the four steps (2026-12-03). The ruling being
read is ledger note 905f4bc5, run-5 decision 5: *"Back-label regime history from 1993 with CROSS-2. Recommend yes;
carried."* No code is written before the pre-registration.

**Four-step: step 1 of 4**

## 1. Step 1 — the finding, and each option broken alone on our own records (2026-12-03)

### 1.1 The two owners, quoted

- **The ruling (905f4bc5)** asks for CROSS-2 labels *"from 1993"*. Its origin, b88fad4 run-5 decision 5, read *"use the
  existing causal labeller over existing caches"*. The 2026-11-18 correction
  (`governance/question_register/answers/r20261111-b88fad4-run5.jsonl` line 23) re-worded it to *"label with CROSS-2
  from 1993"* (A4's note, Route step 6).
- **The model's inputs.** `adaptive_apex/runtime/cross_asset_panel.py` `COLUMNS`: `term_ratio` is *"FRED VIXCLS /
  VXVCLS"*; `participation` and `rho_proxy` are *"point-in-time S&P 500 members"*.
  `adaptive_apex/runtime/cross_asset_regime.py`: `dislocation = inverted * together`, which is `term_ratio` times
  `rho_proxy`. So an HVD label needs both VXVCLS and point-in-time membership.
- **The inputs' depth.** `adaptive_apex/data_vendors/index_membership.py:297`: *"the change log starts {horizon};
  membership on ... cannot be reconstructed"* (horizon 2011-01-01). FRED: *"VXVCLS: asked from 1990-01-01, earliest
  returned is 2007-12-04"* (A4's fetch, 2026-11-30).
- **The single-asset labeller's vocabulary**, `adaptive_apex/runtime/regime_estimator.py` lines 39-43: *"a model
  reading one instrument's returns, realised volatility and drawdown may place mass on `LOW_VOLATILITY_RANGE`,
  `VOLATILE_DRAWDOWN` and `VOLATILE_ADVANCE` only. The cross-asset names 'become emittable when a model that reads
  cross-asset inputs exists', and this is not one."* (R-VOC-4, ruled 2026-08-14.)

The ruling's wording and the model's inputs contradict each other before 2011 (R4 clause a). That contradiction is
the finding.

### 1.2 What the records show

All figures come from `research/cl973_1/measure_r_cl973_1.py` on the live stores, 2026-12-03, with its output
`measure_r_cl973_1.out.json` beside it. They are derived from data.

- **Panel depth.** PANEL-I1 (`data/loop_state/cross_asset_panel.json`): 3,996 rows, 2011-01-04 .. 2026-12-01.
  PANEL-I2: 3,992 rows, 2011-01-10 .. 2026-12-01. The frozen `artifacts/cross_asset_panel.json`: 3,926 rows,
  2011-01-04 .. 2026-08-21. **No stored panel row exists before 2011-01-04.** Both documents carry
  `fit_span_end` 2020-05-13 and `effective_from` 2020-05-14.
- **CROSS-2 on the record, last row per bar.** 696 RISK_ON, 621 RISK_OFF, 25 HVD distinct bars. The first CROSS-2
  bar is 2021-07-22, and the first CROSS-2 HVD bar is 2021-12-01. There are 2,609 historical-sweep rows and 36 live
  rows.
  - **No back-label row is in the live store.** A4's build f782c9ab is on HEAD but not in the running release
    (r20261118-9af1181), so the 2,351 back-labels A4 measured exist only on paper until a release carries them.
  - The older, unversioned rows (4,016; 150 HVD bars, from 2019-11-18) are the retired CROSS-1 sweep, not CROSS-2.
- **SPY's depth.** `data/cache/SPY_US_daily.csv`: 8,519 rows, 1993-01-29 .. 2026-12-02. This is the only input in
  our caches that reaches 1993.
- **What the single-asset labeller emits.** `data/loop_state/regime_loop_calls.jsonl`: 169,767 LOW_VOLATILITY_RANGE,
  4,217 VOLATILE_ADVANCE, 128 VOLATILE_DRAWDOWN, over 21 instruments. It emits no RISK_ON, RISK_OFF or HVD label.
  SPY is not among its instruments (0 rows).

### 1.3 The options, each broken alone

| Option | Earliest labelled bar | HVD can be labelled | New spend | New number in a decision path |
|---|---|---|---|---|
| (a) Floor at 2012-03-19 | 2012-03-19 | yes, from 2012-03 | none | none |
| (b) Buy PIT membership and delisted prices for 2007-12 .. 2010 | about 2008-10 (2007-12-04 plus a 200-bar MA) | yes, from about 2008-10 | yes | the refit |
| (c) SPY single-asset back-label from 1993 | 1993 plus warm-up | no | none | none |
| (d) A reduced cross-asset model (VIX and term only) | 2007-12-04, or 1990 on VIX alone | no (needs `rho_proxy`) | none | yes: a new model |
| (e) Today's S&P 500 members carried back | as deep as the prices go | yes, but biased | prices | the refit |

- **(a) Record 2012-03-19, the panel's first full window, as CROSS-2's floor, and close decision 5 there.**
  - Broken: it does not do what the ruling's words ask. 1993-2012 stays unlabelled, and so do the episodes the
    ruling was written for: 2000-02 and 2008.
  - Broken: S10. Lowering the reach of a ruled extent is Hussain's to rule. Until he does, "from 1993" stays open.
    A floor marked done without his word would close a ruling by re-reading it.
  - Broken: even inside the floor, the 2,351 back-labels are not yet live (1.2). Closing on (a) closes on a build
    that has not yet run.
  - Not broken: build cost is nil, it reuses the fitted set unchanged, and it touches no settled fit.
- **(b) Buy point-in-time membership and single-name prices for 2007-12 .. 2010.**
  - Broken: it reaches about 2008-10 at best, because VXVCLS starts on 2007-12-04 and participation needs 200 bars.
    1993-2007 and 2000-02 stay out of reach.
  - Broken: it is a vendor spend, so it is money and Hussain's (a kept kind). It also needs delisted names' prices. Whether our
    vendors hold them is NOT measured here; step 1 again owes it.
  - Broken: new panel rows before the fit span would invite a refit of CROSS-2 on a different span, which re-opens
    the fitted set (CL-04/CL-725).
  - Not broken: it is the only route to a true CROSS-2 HVD label for 2008.
- **(c) Back-label SPY from 1993 with the existing single-asset FILTERED labeller.** This is b88fad4's original
  wording.
  - Broken: **A4's note says it "adds RISK_ON/RISK_OFF history only". The record shows it emits neither.** Its
    vocabulary is LOW_VOLATILITY_RANGE, VOLATILE_ADVANCE and VOLATILE_DRAWDOWN (1.2, R-VOC-4). So it adds no
    cross-asset history at all; it adds single-asset history in a different vocabulary.
  - Broken: it is not CROSS-2, so it does not answer the ruling as re-worded.
  - Broken: SPY is not in the regime loop today, so this means a new instrument in that loop or a one-off writer.
  - Not broken: SPY's cache reaches 1993-01-29, it needs no new data, and it labels 2000-02 and 2008 in its own
    vocabulary (VOLATILE_DRAWDOWN).
- **(d) A reduced cross-asset model with no breadth inputs.**
  - Broken: it cannot label HVD, because HVD is `term_ratio` times `rho_proxy`, and `rho_proxy` needs membership.
  - Broken: it is a new model, CROSS-3, with new thresholds fitted on a new span. That is a new number in a decision
    path, which drill step 6 parks for the sitting, and it adds trials.
  - Broken: VXVCLS starts on 2007-12-04. Only a VIX-alone model reaches 1990, and it is little more than a
    volatility threshold.
- **(e) Carry today's members back.**
  - Broken: survivorship bias. The PIT rule (`MIN_NAMES`, `COVERAGE_FLOOR`, `rebuild_breadth_pit`) exists to rule out
    exactly this. Breadth computed on survivors understates participation weakness in 2000-02 and 2008, so the bias
    falls on the very episodes the ruling wants.
  - Broken: it still needs VXVCLS, so its HVD floor is 2007-12 anyway.

**Where step 1 leaves it.** No option reaches 1993 with CROSS-2. Only (a) and (c) need nothing new, and (c) does not
produce cross-asset labels. The real choice is between: (a) alone, the floor and nothing earlier; (a)+(c), the floor
plus a separately tagged single-asset history to 1993; and (b), a spend for 2008. Step 2 researches what a regime
history before a model's inputs exist can honestly be, and whether a different-vocabulary series may stand in for
it. Step 3 recommends.

**Four-step: step 2 of 4**

## 2. Step 2 — research at each break, graded, quoted from full text (2026-12-03)

The leg was run on 2026-12-03 by a research-leg agent. Every source marked "full text" was fetched and read in full
in that run, and the quotes are verbatim from it. A source read only at its abstract is marked **ABSTRACT ONLY —
NOT USED**: it shapes nothing below.

| # | Grade | Source | Depth | Quoted (verbatim) | Bears on |
|---|---|---|---|---|---|
| 1 | A | Elton, Gruber & Blake, NYU Stern WP FD-94-27 (1995); *RFS* 9(4), 1996 | full text (WP) | p.1: *"to study only funds that survive overstates the measured performance."* p.20: *"the estimate of bias is 0.396% per year in a ten-year study and 0.966% per year in a twenty-year study."* p.19: *"The figures suggest survivorship is not a function of market conditions."* | (e): survivor samples are biased, and the bias grows with how far back they are carried |
| 2 | A | Brown, Goetzmann, Ibbotson & Ross (1992), *RFS* 5(4) | **ABSTRACT ONLY — NOT USED** | — | — |
| 3 | C | Ranse, arXiv 2603.19380 (unrefereed; internally inconsistent tables) | full text | §5.4.3: *"The choice of equal-weight vs. value-weight can reverse the sign of survivorship bias."* | (e): the sign of the bias is not even known in advance; never leaned on |
| 4 | B | Cboe, "VIX: CBOE Volatility Index" white paper (2003). **Seller:** Cboe, announcing its VIX futures and options listing | full text | p.2: *"CBOE has created an identical historical record for the new VIX dating back to 1986 so that investors can gain a better understanding of how the new VIX would have behaved in different markets"*; p.13: *"the New VIX value will be different than the original VIX, although this difference should be small."* Annual highs differ by up to about 5.8 points (2000: 39.33 vs 33.49) | (d) and any splice: even the input's owner backfills, and the gap is largest at stress highs |
| 5 | A | Chauvet & Piger, St. Louis Fed WP 2005-021A; *JBES* 26 (2008) | full text (WP) | p.2: *"This caution comes at a low cost if the primary objective is to provide a historical record of business cycle phases."* p.4: real-time data *"does not assume knowledge of data revisions that were not available at the time"* | (a), (c): full-sample labels are a historical record; real-time labels are what can be scored |
| 6 | A | Croushore & Stark, Philadelphia Fed WP 99-4; *J. Econometrics* 105 (2001) | full text (WP) | p.34: *"Using a recent vintage of data to analyze what policymakers should have done in the past is problematic because it suggests that policymakers should have foreseen how data would be revised in the future."* Against, p.33: *"for many of the studies we examine, the results are generally robust, at least qualitatively, for different vintages of the data."* | (e): today's roster is a later "vintage" of the membership (our analogy, not theirs) |
| 7 | A (argues the other way) | Barro (2006), *QJE* 121(3) | full text | p.831: *"There are 60 events for the 35 countries over 100 years. Thus, the probability of entering into a 15 percent or greater event was 1.7 percent per year."* p.840-841: *"normality does not accord with samples such as 1890–2004 that include occurrences of disasters."* p.840: *"the higher volatility before World War I may reflect poorer data"* | for a longer history: a short calm sample misstates how often rare states occur, and noisier long data is accepted for that purpose |
| 8 | — | Search for a measured survivorship bias in a BREADTH measure (share below 200-day MA, advance/decline) | not found | Only vendor pages (C), not read in full | (e): the size and direction for breadth is UNSOURCED |

**What the sources settle, and what they do not.**

- **Decided on A (1, 6):** a measure computed on today's survivors and carried back is biased, and the bias grows
  with the distance carried. Option (e) carries the roster up to 33 years, beyond any horizon measured (1 stops at
  20). No source measures the bias for breadth (8). So (e)'s error is unbounded on the evidence. That is the
  R4 clause (c) shape: an unmeasured figure places no bound on the error.
- **Decided on A (5):** full-sample, hindsight labels are legitimate as a *historical record*. Only real-time labels
  may score a rule. This supports keeping A4's SMOOTHED/FILTERED tag (A4's note, research table) and supports (c)
  only as a record, never as a score.
- **Shaped by B (4):** a backfill of an input under a changed method is accepted practice when the input's owner does
  it, and the error concentrates at the stress highs, which are the bars an HVD label is about. That warns against
  (d) and against any home-made splice of VXVCLS before 2007-12.
- **The other way (7):** a long, imperfect history is the right tool for *how often* a rare state occurs, and a
  short sample that misses the disasters misstates it. This is the argument for reaching 2000-02 and 2008 at all,
  and the honest home for it is a frequency description, tagged as such, not a CROSS-2 label.
- **Worth pre-registering (E, from 3 and 8):** the survivor-versus-PIT comparison can be run on our own panel,
  2011 onward, where both exist: compute `participation` and `rho_proxy` on the 2026 roster carried back, and
  compare them with the PIT values. That measures (e)'s error directly instead of leaving it unsourced.

**Four-step: step 1 again**

## 3. Step 1 again — the refined options, broken on our records (2026-12-03)

Two measurements step 1 owed and step 2 asked for, both derived from data on the live tree's held stores:

- `research/cl973_1/measure_membership_depth.py`: the held change log, read through `index_membership`'s own
  parser and horizon rule.
- `research/cl973_1/measure_survivor_breadth.py`: option (e)'s error. The panel's own `compute_rows` is run twice over
  the held price cache (`artifacts/breadth_pit_cache`, 802 series): once on the PIT roster, once on today's roster
  (502 names) carried back. The thresholds are refitted the CROSS-2 way (`participation` 0.70 quantile, `rho_proxy`
  0.80 quantile, PIT rows to `FIT_SPAN_END` 2020-05-13).

### 3.1 What the records add

- **The membership limit is the log, not the prices.** The held change log has 407 changes, the oldest dated
  1976-07-01. Per year: 2007 11, 2008 8, 2009 13, 2010 11, against the horizon rule's floor of 15
  (`MIN_CHANGES_PER_COVERED_YEAR`). Before 2007 it holds 0 to 7 a year. Delisted names' prices are already fetched
  under the vendor's delisted codes (`breadth_pit_feed`, the R-CL917 rule, ledger 6d451fde). So option (b)'s spend is
  a point-in-time membership list for 2007-2010, not prices. Step 1's open question about delisted prices is
  answered.
- **Option (e)'s error, where it can be measured (3,926 bars, 2011-01-04 .. 2026-08-21):**

| | participation: survivor minus PIT, mean | bars on the other side of its threshold | rho_proxy: bars on the other side |
|---|---|---|---|
| all | -0.035 (max 0.099) | 318 (8.1%) | 154 (3.9%) |
| 2011-2014 | -0.029 | 55 | 63 |
| 2015-2018 | -0.056 | 94 | 35 |
| 2019-2022 | -0.029 | 103 | 38 |
| 2023-2026 | -0.025 | 66 | 18 |
| 2011-08 (70 bars) | -0.024 | 0 | 5 |
| 2015-08 (32) | -0.037 | 3 | 0 |
| 2018-02 (19) | -0.050 | 1 | 2 |
| 2018-12 (22) | -0.027 | 0 | 0 |
| 2020-03 (50) | -0.029 | 0 | 4 |
| 2022 (209) | -0.011 | 1 | 3 |

  The survivor roster reads breadth as healthier than it was, in every period. That is the sign the mechanism
  predicts (names that later left are missing), and it is what step 2 could not source for breadth. The threshold
  flips cluster in calm bars near the line. In the six stress windows, where participation is far past its
  threshold, they are 0 to 5.

### 3.2 The options, refined and broken again

- **(a) Floor at 2012-03-19.** Unchanged from step 1. Its break stands: the ruling's 1993 is not met, and that is
  Hussain's to accept (S10). A new point: A4's back-labels are not yet live (1.2), so a close on (a) must cite the
  build, not the store.
- **(a)+(c) The floor, plus SPY's single-asset record from 1993, tagged apart.**
  - Broken: it answers b88fad4's original wording, not 905f4bc5's re-wording, so it does not by itself satisfy the
    ruling as written.
  - Broken: its vocabulary (LOW_VOLATILITY_RANGE, VOLATILE_ADVANCE, VOLATILE_DRAWDOWN) is not CROSS-2's. A reader
    who counts "regime history" across both would mix two models. It needs its own tag, and no reader may join the
    two.
  - Not broken: Chauvet & Piger (step 2, #5) make a full-sample label a legitimate *historical record*, and Barro (#7)
    is the case for reaching the disaster years for frequency. SPY's cache covers 1993-01-29 onward at no cost.
- **(b) A bought PIT list for 2007-2010.** Refined: it is a list, not prices. It still reaches only about 2008-10 for
  HVD (VXVCLS from 2007-12-04, then 200 bars for the moving average). It is still a spend, Hussain's kept kind. It
  stays out of a provisional build.
- **(e′) Today's roster for 2007-12 .. 2010 only, tagged "survivor breadth".** This is new: a free reach to 2008.
  - Not broken on 2011-2026: in stress windows the measured error flips 0 to 5 bars.
  - **Broken, and decisively: R4 clause (c).** The 2011-2026 measurement holds no mass failure of index members.
    In 2008 the names that left the index (Lehman, Bear Stearns, Washington Mutual, among others) left *because of*
    the episode. A survivor roster drops exactly those names, in exactly that episode. The measured 0 to 5 flips
    bound nothing about 2008, and Elton, Gruber & Blake (#1) find that the bias grows with the distance carried.
  - Broken: prices for today's members before 2010 are not held (the cache starts 2010-01-04), so it also needs a
    fetch.
- **(d) and (e) as first stated:** step 1's breaks stand. (d) cannot label HVD and is a new model. (e) is (e′)'s
  break, carried further.

**Where step 1 again leaves it.** No option gives honest CROSS-2 labels before 2012-03 without a spend, and the
spend reaches only 2008. The honest reach is: CROSS-2 from its floor, plus a separately tagged single-asset record
for the years before it.

**Four-step: step 3 of 4**

## 4. Step 3 — the recommendation, stated before any pre-registration (2026-12-03)

**Recommendation: (a)+(c).**

1. **Record CROSS-2's back-label floor at 2012-03-19**, the panel's first full window, as A4 built (f782c9ab). The
   ruling's "from 1993" is read as *not reachable by CROSS-2*: its HVD state is `term_ratio` times `rho_proxy`, and
   neither input exists on our record before 2007-12-04 and 2011-01-01 (sections 1.1 and 3.1). The floor is
   PROVISIONAL until Hussain confirms it. S10 is honoured: his "1993" is not marked met, it is marked unreachable
   by this model, with the reason.
2. **Back-label SPY from 1993 with the existing single-asset FILTERED labeller**
   (`regime_estimator.filtered_labels`, FILTERED-2, over `data/cache/SPY_US_daily.csv`). It is written as a separate,
   tagged record: instrument SPY, `labeller_version`, `information_set` FILTERED, in its own vocabulary. No reader
   joins it with CROSS-2's labels. This is the honest home for the ruling's intent, a regime history that reaches
   2000-02 and 2008 (Barro, step 2 #7, on rare-state frequency; Chauvet & Piger #5, on a historical record). It is
   b88fad4's original wording, *"use the existing causal labeller over existing caches"*, and it costs no data.
3. **Not (b).** A PIT list for 2007-2010 is a spend that buys only about 2008-10 onward. It is put to Hussain as an
   option, not built.
4. **Not (d), not (e) or (e′).** (d) cannot label HVD and is a new model. (e′)'s measured 2011-2026 error bounds
   nothing about 2008 (R4 clause (c), section 3.2).

**Why (a)+(c), and not (a) alone.** (a) alone leaves the ruling's purpose unserved: a history that contains the
disaster years. (c) serves that purpose with what we hold, and its FILTERED labels are causal, so they may even be
conditioned on in a backtest (`filtered_labels` docstring: *"the only kind a backtest may condition on"*).

**What would make (c) worthless, and therefore what the gate must test.** A single-asset labeller that does not
mark 2000-02 and 2008 as different from calm years adds nothing. The pre-registration states that test with its
materiality bar, and a planted series with no episodes must fail it.

**Break-test of the recommendation (the seven items):**

- Reused holdout: none. The labeller's threshold is causal (fitted on bars strictly before each bar).
- Hindsight labels: none in (c), which is FILTERED. (a)'s SMOOTHED back-labels keep A4's tag.
- Small N per cell: two episodes. That is stated, not hidden, and it is a record, not a score.
- Uncounted trials: one labelling, with no parameter search. The defaults (`vol_quantile` 0.70, `min_history`
  252, depth 1008) are the labeller's own.
- Cost differences: none; no trading.
- A settled ruling it re-opens: none. R-VOC-4's single-asset vocabulary is kept; (c) emits nothing cross-asset.
- An existing module it duplicates: none. It reuses `filtered_labels` and SPY's cache; it writes a record, not a
  new labeller.

**Four-step: step 4 of 4, pre-registration**

## 5. Step 4 — pre-registration (2026-12-03; committed before any gate code is written or run)

**The gate.** `scripts/mc_cl973_1_extent.py`. It is committed ALONE after this section and before any scored run.
Its blob is named in the results. It reads the live tree's held stores and writes only its own run records under
`research/cl973_1/`.

**J1. CROSS-2's floor is structural, not chosen.** All three must hold:
- `SP500Membership.members_on("2010-12-31")`, built from the held pages, raises `MembershipUnavailable`;
- the live PANEL-I2 holds no complete row (all four of `REQUIRED`) dated before 2011-01-01;
- the bar at index `WINDOW - 1` (`scripts/cross_asset_loop.py` `WINDOW` = 300) of PANEL-I2's complete rows, the
  first bar a full window can label, is **2012-03-19**, as A4's note states.

**J2. The single-asset record marks the episodes (the test of (c)'s worth).**
- The series: `data/cache/SPY_US_daily.csv`, all rows, through `regime_estimator.filtered_labels` with its own
  defaults (FILTERED-2).
- The episode windows, chosen a priori as the S&P 500's peak-to-trough dates: E1 2000-03-24 .. 2002-10-09 and
  E2 2007-10-09 .. 2009-03-09.
- The statistic: the share of labelled bars that are VOLATILE (VOLATILE_DRAWDOWN or VOLATILE_ADVANCE) inside each
  episode, divided by that share on all labelled bars outside both episodes.
- **J2 holds when the ratio is at least 2.0 for E1 and for E2, each alone.** The 2.0 is chosen a priori: a record
  that marks a disaster at less than twice its calm rate does not tell the disaster years apart. VOLATILE_DRAWDOWN's
  own ratio is recorded beside it, not judged.

**J3. The record is causal.** For every bar dated on or before 2009-12-31, the label computed on the series
truncated at 2009-12-31 equals the label computed on the full series.

**The plants.** Each must turn its named invariant RED.

| Plant | What it is | Must fail |
|---|---|---|
| PLANT_SHUFFLED | SPY's daily log returns permuted (seeded), the price path rebuilt from the first close, the same labeller | J2 (no episode survives a shuffle) |
| PLANT_HINDSIGHT | `smoothed_labels` in place of `filtered_labels` | J3 |
| PLANT_SURVIVOR_FLOOR | J1 asked of a roster that answers any date (today's roster) | J1's first leg |

**The green twin** is the real series through the real `filtered_labels`: it must pass J2 and J3.

**The seeds.** Fixed: 973 and 20261203. One fresh seed is drawn at run time, recorded, and must be one no earlier
run used. Only PLANT_SHUFFLED draws on a seed. It must fail J2 on every seed.

**PASS** needs all of:
- J1, J2 and J3 hold on the real stores;
- every plant fails its own invariant on every seed.

Anything else is RED, and the RED is kept in the results.

**Materiality.** If J2 is RED on the real series, (c) adds nothing, and the recommendation is restated as (a)
alone. If J1 is RED, the floor is not what A4's note says it is, and (a) is restated with the measured floor. J3
RED means the record would carry hindsight, and (c) is not built.

## 6. Step 4 results (2026-12-03; these answer the pre-registration committed at 43ee9478, gate alone at eb3f6f8b)

**Simulation leg:** scripts/mc_cl973_1_extent.py (committed alone at eb3f6f8b, unchanged since). It was run once, on
the live tree's held stores. The run record is `research/cl973_1/gate_run_2902255142.json`, written by the gate and
committed as it stood. Seeds: 973, 20261203, and the fresh seed 2902255142.

**Verdict: RED.** The RED is J2, and it is kept.

| Invariant | Result | Figures |
|---|---|---|
| J1 floor structural | **holds** | membership refuses 2010-12-31; 0 complete I2 rows before 2011 (first 2011-01-10); first full-window bar **2012-03-19** |
| J2 the record marks the episodes | **RED** | calm VOLATILE share 0.299 (labels from 1994-02-25). **E1 2000-03-24..2002-10-09: 638 bars, share 0.428, ratio 1.43** (below 2.0). E2 2007-10-09..2009-03-09: 356 bars, share 0.972, ratio 3.25. Drawdown ratios, recorded not judged: E1 1.91, E2 4.49 |
| J3 causal | **holds** | 3,992 bars to 2009-12-31 compared, 0 differ |

| Plant | Fails as required | Figures |
|---|---|---|
| PLANT_SURVIVOR_FLOOR | yes | today's roster answers 2010-12-31 |
| PLANT_HINDSIGHT | yes | `smoothed_labels` differs under truncation |
| PLANT_SHUFFLED | yes, every seed | (E1, E2) ratios: seed 973 (1.12, 0.76); 20261203 (1.08, 0.39); 2902255142 (1.20, 1.17) |

**What the RED means, by the pre-registered materiality.** *"If J2 is RED on the real series, (c) adds nothing,
and the recommendation is restated as (a) alone."* So the recommendation, as this section applies the
pre-registration and not as a new step, reads:

- **(a) alone.** Record CROSS-2's back-label floor at 2012-03-19, as A4 built (f782c9ab), PROVISIONAL until Hussain
  confirms it. His "from 1993" is marked *unreachable by CROSS-2*, with the reason (sections 1.1 and 3.1), never
  marked met.
- **(c) is not built.** The single-asset record marks 2008 strongly (3.25x), but 2000-02 at only 1.43x. A record
  that cannot tell the 2000-02 bear market from calm years at the bar set before the run does not serve the
  purpose (c) was for.
- **(b) stays an option for Hussain**, unbuilt: a PIT membership list for 2007-2010, a spend, reaching about 2008-10.

**What the RED does not show.** A plausible reason for E1's weak mark is the labeller's bounded depth: a 1,008-bar
rolling threshold adapts during a 2.5-year episode, while the 17-month E2 is too short to be absorbed. That is a
reading, not a measurement. It is not tested here, and no second run was made with another depth: that would be an
uncounted trial against a pre-registered bar.

**Agreement:** code, records and research agree that CROSS-2 cannot honestly reach before 2012-03-19 (J1; the
inputs' depth; Elton, Gruber & Blake and Croushore & Stark against carrying today's roster back). They disagree on
whether a different model can stand in for the earlier years: Barro argues for a long, imperfect history, and the
gate found the one free candidate marks 2008 but not 2000-02. The ruling's wording asks for 1993; the reachable
answer is 2012-03-19, and the gap is Hussain's to accept.

## 7. The fold's break test (2026-12-03, after the fold dabde579)

### Break test F32-REGIME-LOOPS-NOT-RUNNING#1
- attack the check's own claim :: `research/cl973_1/gate_run_2902255142.json` (PLANT_SURVIVOR_FLOOR: a roster that answers any date makes J1's floor claim false, and the gate read it RED; PLANT_SHUFFLED shows J2's 2.0 bar is not met by a series with no episodes)
- include files I did not write :: `tests/test_cl973_back_label.py` (A4's, 6 collected, 6 passed at f9cf91c2) and `adaptive_apex/data_vendors/index_membership.py:297` (the horizon refusal J1 reads)
- vary the world size :: `research/cl973_1/measure_survivor_breadth.out.json` (four 4-year spans and six stress windows, 19 to 1,008 bars), and the gate on three seeds (973, 20261203, 2902255142)
- try the obvious fix and show it is wrong :: `research/cl973_1/measure_survivor_breadth.py` (the obvious fix, today's roster carried back, puts 8.1% of participation bars on the wrong side of the threshold over 2011-2026 and bounds nothing about 2008) and `research/cl973_1/gate_run_2902255142.json` (the free SPY record: J2 RED, E1 at 1.43x)
- find the dated entry; never a draft, never chat :: `905f4bc5` (the ruling, a ledger note) and `governance/question_register/answers/r20261111-b88fad4-run5.jsonl` line 23 (the 2026-11-18 re-wording to "label with CROSS-2 from 1993")

## 8. Step 4 — pre-registration, label accuracy from the floor (2026-12-03; committed before any gate code is written or run)

**Why this section exists.** Hussain, relayed by amos-assistant on 2026-12-03: *"measure the accuracy aswell"*.
Sections 5 and 6 proved the floor (J1) and that the free stand-in for earlier years fails (J2). They did not show
that CROSS-2's labels from 2012-03-19 on are right. The ask R-CL973-1 stays open until this section's results are in.

**Existing validation, searched first.** `tools/capability_inventory.py --check "regime validation"` finds no module.
`--check "stress episode"` finds `runtime/cross_asset_panel.py`, `scripts/cross_asset_loop.py` and
`compliance/shortlist.py`. The panel's docstring says the dislocation state *"fires on every named stress episode in
its span (2011-08, 2015-08, 2018-02, 2018-12, 2020-03, 2024-08)"* (the F33 measurement, `research/R-F33-cross-asset-panel.md`
section 2). `research/R-F49-windowed-rho.md` P3 and `scripts/mc_f49_windowed_rho.py` `EVENTS` hold seven dates
(2011-08-08, 2015-08-24, 2018-02-05, 2018-12-24, 2020-03-09, 2024-08-05, 2025-04-04) and test only that DISLOCATION
reaches 0.5 near each one. **What is missing from all of them:**
- no false-alarm rate on calm bars;
- no bar set before the run;
- no rule for what an episode is; the dates were picked by hand;
- the seven dates were used to CHOOSE `RHO_WINDOW` (P3 refused any window that lost one), so a check on those dates
  alone is not independent of the model's selection;
- none scores the RISK_OFF_TREND state.
So nothing on the record measures accuracy, and this gate is not a duplicate. The seven F49 dates are reused here
only as a disclosed split (below), not as the reference.

**The gate.** `scripts/mc_cl973_1_accuracy.py`. It is committed ALONE after this section and before any scored run.
Its blob is named in the results. It reads the live tree's held stores and writes only its own run record under
`research/cl973_1/`.

**L. The labels scored.** These are CROSS-2's top-state labels for every bar of the live I2 panel
(`data/loop_state/cross_asset_panel_i2.json`) from 2012-03-19 to its last bar. They are computed with the fitted set
exactly as `scripts/cross_asset_loop.py` `main` fits it:
- bars before the sweep's first bar: `back_label_rows`, A4's build f782c9ab;
- bars from the sweep's first bar on: `est.estimate` over the trailing `WINDOW`, as the sweep computes them.
The gate also reads the live call log (`data/loop_state/cross_asset_regime_calls.jsonl`), takes the last CROSS-2
row per bar, and records how often it agrees with the recompute. **If they disagree on more than 1% of the bars both
cover, the run is RED**, because the recompute would not be the record. Basis for the 1%: chosen a priori; F49
reproduced the log on 1,303 of 1,303 bars. DATA_GAP bars are left out and counted.

Each label carries one information set:
- **SMOOTHED:** on or before 2020-05-13, inside the fit span; hindsight.
- **HELD-OUT:** on or after 2020-05-14. These are the FILTERED back-labels and the sweep.

**R. The reference: stress episodes defined by a rule fixed here, on a series CROSS-2 does not read.**
- **The series.** SPY daily values, `data/cache/SPY_US_daily.csv`. Its values are dividend-adjusted: 1993-01-29
  reads 24.06, against an unadjusted close near 44.
- **Drawdown.** `d_t = 1 - P_t / max(P_s, s <= t)`, with the running maximum taken from the file's first row.
- **Episode.** A stretch from a running-maximum bar (the peak) to the lowest close (the trough) before the next new
  high, in which `d` reaches at least **0.10**. The window is `[peak, trough]` in trading days.
- **Which episodes are scored.** Any episode window holding at least one labelled bar. Only its labelled bars are
  scored.
- **Calm bar.** A labelled bar outside every episode window with `d <= 0.02`: the market within 2% of its high.
- **Other bars.** Every other labelled bar (dips under 10%, recoveries) is neither stress nor calm. It is not scored,
  and it is counted.

R1 bases:
- The 10% is chosen a priori: it is the market's conventional "correction" threshold, a convention and not a fitted
  figure.
- Peak-to-trough is the standard way to date a drawdown.
- The 2% is chosen a priori: it means "at or near the high", and it keeps recoveries out of the calm set.

**The statistics.**
- **S1, an episode's stress share:** the share of its labelled bars labelled RISK_OFF_TREND or
  HIGH_VOLATILITY_DISLOCATION. An episode is **hit** when S1 is at least 0.50.
- **S2, an episode's dislocation hit:** at least one HIGH_VOLATILITY_DISLOCATION bar in its window.
- **S3, the calm dislocation false-alarm rate:** the share of calm bars labelled HIGH_VOLATILITY_DISLOCATION.
- **S4, the calm stress false-alarm rate:** the share of calm bars labelled RISK_OFF_TREND or
  HIGH_VOLATILITY_DISLOCATION.
- **S5, the lift:** the stress share pooled over all episode bars, divided by S4.

**The bars, each set a priori.**
- **K1: at least 0.80 of episodes are hit (S1).** An alarm that misses more than one correction in five does not
  tell stress from calm. With about six episodes, it allows one miss.
- **K2: at least 0.80 of episodes have a dislocation hit (S2).** This tests the panel docstring's *"fires on every
  named stress episode"*. It allows one miss in five, because a slow bear market (the 2022 shape) need not dislocate.
- **K3: S3 is at most 0.02.** F33 measured DISLOCATION as the top state on 1.0% of held-out days. On calm bars it
  should be lower, and twice that rate is the most it can be and still be called rare.
- **K4: S5 is at least 2.0.** This is J2's bar (section 5), carried over unchanged: a label must mark stress at
  twice its calm rate.

**The bars are applied twice: to ALL labelled bars, and to HELD-OUT bars alone.** Each verdict is recorded. On
HELD-OUT, K1 and K2 count the episodes with at least one held-out bar, and that N is stated. It is small, and that
is not hidden. **PASS on accuracy needs all four bars to hold on ALL and on HELD-OUT.**

**Recorded, not judged:**
- a table for each episode: peak, trough, depth, bars, S1, S2, the lag from the peak to the first dislocation bar,
  and the lag to the first non-RISK_ON bar;
- the SMOOTHED-only figures;
- the confusion counts by state;
- the 0.10 rule run at 0.05 and at 0.15, to show how sensitive the reference is. These do not enter the verdict;
- K1 and K2 on the episodes that contain no F49 `EVENTS` date, because those episodes never chose `RHO_WINDOW`;
- each F49 date (2024-08-05 included, which the 0.10 rule may not count as an episode): the label on that date and
  within 5 bars after it.

**The plants.** Each must turn at least one named bar RED on ALL.

| Plant | What it is | Must fail |
|---|---|---|
| PLANT_SHUFFLED_LABELS | the real labels permuted across the labelled bars (seeded) | K4, on every seed |
| PLANT_ALL_RISK_OFF | every label RISK_OFF_TREND | K4 (the lift is 1.0) |
| PLANT_ALWAYS_HVD | every label HIGH_VOLATILITY_DISLOCATION | K3 |
| PLANT_NEVER_HVD | HIGH_VOLATILITY_DISLOCATION relabelled RISK_OFF_TREND | K2 |
| PLANT_REFERENCE_SHUFFLED | SPY's daily log returns permuted (seeded), the path rebuilt from its first value, episodes and calm re-derived, real labels | K1 or K4, on every seed |

**The green twin** is the real labels against the real reference. That is the scored run itself.

**The seeds.** Fixed: 973 and 20261203. One fresh seed is drawn at run time and recorded, and no earlier run may
have used it. Only the two shuffle plants draw on a seed.

**PASS** needs all of:
- the recompute agrees with the record (L);
- K1 to K4 hold on ALL and on HELD-OUT;
- every plant fails as stated, on every seed.
Anything else is RED, and the RED is kept in the results.

**Materiality.** The extent is structural (J1) and accuracy does not move it. Accuracy decides what the labels from
the floor may be called in the ask:
- **PASS:** the ask says CROSS-2's labels from 2012-03-19 match the market's dated stress at the measured hit and
  false-alarm rates, and recommendation (a) stands.
- **RED on K1, K2 or K4:** the labels do not mark stress reliably. The ask states the measured rates and adds
  option **(a′)**: keep the floor, but withhold the back-labels from S1-7's readers until a model passes. Hussain
  chooses between (a) and (a′).
- **RED on K3:** the labels over-alarm. The same (a′) applies.
- **RED on L:** the recompute is not the record. The accuracy is unmeasured, and the ask says so.

**What this cannot show.**
- SPY's drawdown is the market's own price record, not a regime truth.
- `participation` (the share of S&P 500 members below their 200-day MA) moves mechanically with an index drawdown,
  so the agreement is partly built in.
- The gate measures whether the labels track dated stress. It does not show that the HVD-versus-RISK_OFF split is
  right, beyond S2.
- SMOOTHED labels are hindsight. Only the HELD-OUT verdict scores the model as it would have called (Chauvet & Piger,
  step 2 #5).

## 9. Step 4 results, label accuracy (2026-12-03; these answer the pre-registration committed at f0282f1c, gate alone at 445c409d)

**Simulation leg:** scripts/mc_cl973_1_accuracy.py. It was committed alone at 445c409d and has not changed since. It
was run once, on the live tree's held stores. The run record is `research/cl973_1/gate_run_acc_1258004171.json`,
written by the gate and committed as it stood. Seeds: 973, 20261203, and the fresh seed 1258004171.

**Verdict: PASS.** All four bars hold on ALL and on HELD-OUT, the recompute is the record, and every plant fails as
required.

**L, the labels.**
- 3,692 bars labelled, 2012-03-19 .. 2026-11-30, with 0 DATA_GAP bars.
- SMOOTHED: 2,052 bars. HELD-OUT: 1,640 bars (FILTERED back-labels, then the sweep from 2021-07-22).
- The recompute agrees with the call log's last CROSS-2 row on **1,341 of 1,341** bars that both cover.

**R, the episodes.** The rule found seven SPY drawdowns of 10% or more, measured peak to trough:

| Episode | Depth | Bars | Stress share (S1) | Hit | HVD bars | First HVD, bars after the peak | First non-RISK_ON, bars after the peak | Holds an F49 date |
|---|---|---|---|---|---|---|---|---|
| 2015-07-20 .. 2016-02-11 | 13.0% | 144 | 0.71 | yes | 11 | 23 | 5 | yes |
| 2018-01-26 .. 2018-02-08 | 10.1% | 10 | **0.40** | **no** | 4 | 6 | 6 | yes |
| 2018-09-20 .. 2018-12-24 | 19.4% | 66 | 0.77 | yes | 9 | 15 | 14 | yes |
| 2020-02-19 .. 2020-03-23 | 33.7% | 24 | 0.88 | yes | 20 | 4 | 3 | yes |
| 2022-01-03 .. 2022-10-12 | 24.5% | 196 | 0.95 | yes | 5 | 38 | 8 | no |
| 2025-02-19 .. 2025-04-08 | 18.8% | 35 | 0.94 | yes | 4 | 31 | 2 | yes |
| 2026-10-06 .. 2026-11-20 | 11.5% | 34 | 0.62 | yes | 1 | 33 | 1 | no |

**The bars.**

| | Episodes | K1 hit rate (at least 0.80) | K2 HVD hit rate (at least 0.80) | K3 calm HVD (at most 0.02) | S4 calm stress | K4 lift (at least 2.0) | Verdict |
|---|---|---|---|---|---|---|---|
| ALL | 7 | **0.86** | **1.00** | **0.000** (0 of 1,991) | 0.098 | **8.36** | holds |
| HELD-OUT | 3 | **1.00** | **1.00** | **0.000** (0 of 781) | 0.246 | **3.70** | holds |
| SMOOTHED (recorded, not judged) | 4 | 0.75 | 1.00 | 0.000 (0 of 1,210) | 0.003 | 220.7 | — |

**The plants. Every one fails as required.**
- PLANT_SHUFFLED_LABELS: lift 0.98, 0.93 and 1.13 on the three seeds, and K1 0.00 on each.
- PLANT_ALL_RISK_OFF: lift 1.00.
- PLANT_ALWAYS_HVD: calm HVD 1.00.
- PLANT_NEVER_HVD: K2 0.00.
- PLANT_REFERENCE_SHUFFLED: (K1, lift) of (0.20, 0.94), (0.20, 0.55) and (0.22, 1.47). The real labels agree with
  the real stress, not with stress in general.

**Recorded, not judged.**
- **Two episodes chose nothing.** K1 and K2 on the episodes that hold no F49 date (2022 and 2026-10, so N = 2) are
  1.00 and 1.00. These are the two scored episodes that never chose `RHO_WINDOW`, and the labels mark both.
- **The F49 dates.**
  - HVD on the date itself: 2015-08-24, 2018-02-05, 2018-12-24, 2020-03-09 and 2025-04-04, staying HVD for the next
    5 bars.
  - 2024-08-05: RISK_OFF on the day, then HVD for 3 bars. That was an 8.5% dip, not an episode under the rule.
  - 2011-08-08 lies before the floor and is not labelled.
- **Sensitivity of the reference.**
  - At a 0.15 depth: 4 episodes, and K1 to K4 all hold on ALL and on HELD-OUT.
  - **At a 0.05 depth: 20 episodes, K1 0.45 and K2 0.55 on ALL. Both fail the bars.** CROSS-2 does not mark most
    5-10% dips as stress. K3 stays 0.000 and the lift is 6.8.
- **Where the HVD bars fall.** 54 lie inside the 10% episodes, 86 on "other" bars (sub-10% shocks and recoveries),
  and 0 on calm bars. HVD is a shock alarm, not a correction alarm. It never fired near a market high.

**What the PASS means, by the pre-registered materiality.** *"PASS: the ask says CROSS-2's labels from 2012-03-19
match the market's dated stress at the measured hit and false-alarm rates, and recommendation (a) stands."*
- **(a) stands.** Record CROSS-2's back-label floor at 2012-03-19, as A4 built it (f782c9ab), PROVISIONAL until
  Hussain confirms. The ruling's "1993" is marked unreachable by CROSS-2.
- The labels from the floor mark 6 of 7 dated corrections of 10% or more as stress. They place a dislocation in all
  7 and never on a calm bar.
- Held out, they mark 3 of 3. The SMOOTHED years mark 3 of 4, missing the 10-bar 2018-02 window at 0.40.

**What the PASS does not show. Each point is read off this run, not argued.**
1. **The held-out labels lean RISK_OFF on calm bars: 24.6%, against 0.3% in the fit span.** K4 still passes (3.70),
   but the FILTERED model calls RISK_OFF near market highs about one bar in four. This is a held-out drift worth
   naming. It does not affect the extent, and no bar was set on S4 alone.
2. **HVD arrives late in slow episodes**: 31 to 38 bars after the peak in 2022, 2025-02 and 2026-10, near the
   trough, and 4 bars in 2020's crash. RISK_OFF comes first (1 to 14 bars). Read as a record, this is right: HVD
   marks the dislocation, not the start of a decline.
3. **Shallow dips are mostly not marked** (the 0.05 sensitivity). A reader must not treat RISK_ON as "no drawdown
   under way".
4. **N is small.** There are 7 episodes, 3 held out, and 5 of the 7 hold an F49 date that took part in choosing
   `RHO_WINDOW`.
5. SPY's drawdown is not a regime truth, and `participation` moves with it by construction (section 8).

**Agreement:**
- Code, records and research agree that CROSS-2 cannot honestly reach before 2012-03-19 (J1, section 6).
- From the floor on, the labels match the market's own dated stress at the pre-registered bars: 6 of 7 episodes
  hit, all 7 with a dislocation, 0 calm dislocations, a lift of 8.4 (3.7 held out), and 1,341 of 1,341 bars
  reproducing the record.
- **They disagree in two places:**
  - the held-out model calls RISK_OFF on a quarter of calm bars, where the fit span did on almost none;
  - a 5% reference would fail K1 and K2.
  Both are stated, and neither moves the extent. The ruling's wording asks for 1993; the reachable answer is
  2012-03-19, the labels from there have now been measured, and the gap is Hussain's to accept.
