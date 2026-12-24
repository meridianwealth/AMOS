# R-CL1685-1 — where does a judged row's DECAY ROOT come from? Four steps

**Four-step: step 1 of 4**

**Four-step: step 2 of 4**

**Four-step: step 3 of 4**

F01-JUDGE-VALIDATION-SET / CL-1685 (K16), session A12, worktree wt-A12, 2026-12-24. Residual of CL-1673
(addendum 2022). Routed by amos-assistant on 2026-12-24 (~07:00Z) as a RULING for Hussain: *"propose a decay
root per family from the literature read ... each with R1 provenance, break it, bring the ask READY"*.

## The question

* **What runs today:** `edge_decay.DecayTrend.contradicts_durability_claim(root)` has no caller with a root.
  `validation_shadow.durability_reading` records a stated absence on every judged row: *"needs the scorecard's
  decay root (dimension 4); no store of it exists"*.
* **What the module says the root is:** `edge_decay.DURABILITY_EXPECTS_DECAY` — four roots
  (`structural-durable` False, `behavioural-crowdable` True, `risk-premium-semi-durable` False,
  `macro-regime-dependent` None), *"Read, never re-derived — the panel owns this vocabulary"*.
* **A contradiction between two owners (R4 (a)), and it is a finding:**
  * `edge_decay` says *"The scorecard's dimension 4 already classifies each strategy's decay root"*.
  * The live scorecard (`Adaptive_Apex_Strategy_Scorecard_Final_3.xlsx`, six sheets) has no column naming a
    decay, durability or root on any sheet's first four rows (read 2026-12-24).
  * The only panel copy is under `legend/` (`ARCHIVE_Strategy_Scorecard_v1.7_LLM_panel.xlsx`). S7 forbids it:
    *"Never touch `legend/`. Archived, verified dead, not a reference."*
  * So the "panel's prediction" the module checks against does not exist in any readable store. That is an
    **unbuilt intent**, or a retired one whose consumer was never told.
* **Ruling R-CL1685-1:** which judged rows carry a decay root, who assigns it, and from what source, so that
  the durability check can run?
* **What does not change:** the validation block stays recorded only (`gates` False). No door reads it. The
  four-root vocabulary and its expectations are `edge_decay`'s and are not re-opened.

## 1. Step 1 — each option broken alone on the stores

### The measurement

Measured read-only with `py -3.14 research/cl1685/measure_reach.py C:/dev/AdaptiveApex/Adaptive_Apex_OneClick_Prod`;
output `research/cl1685/reach_2026-12-24.json`. Derived from data; the stores are
`data/loop_state/bg_failures.jsonl` and `bg_passes.jsonl`:

* **7,220 judged rows over 24 families.**
* `known_knowns.INVENTORY` carries a published effect, with a cited primary source and a grade, for **7 families
  that are not excluded**: ts_momentum (527 rows), stretch_reversion (566), seasonality (524), rsi_reversion
  (567), breakout (436), low_vol_rank (0) and vrp_timing (0).
* **Together they cover 2,620 of 7,220 rows (36.3%).** The other 17 families (ma_crossover 923, divergence,
  stoch_rsi, macd, hull_ma, vcp, ...) are lab-found technical rules. No published effect names them.

### The options

* **O1 — a root on each published effect.** Add a `decay_root` field to `known_knowns.PublishedEffect`. Assign it
  per effect from literature read in full, with R1 provenance per effect. A judged row of that effect's family
  reads it, and every other family keeps the stated absence (named: "lab-found, no published effect").
* **O2 — a root for every family, a priori.** All 24 families get a root, chosen by the mechanism each rule
  trades (trend, reversion, breakout, calendar).
* **O3 — a root derived from our own data.** Class each family by its measured decay on the judged stores.
* **O4 — a root at registration.** The creation loop writes a predicted root on each hypothesis record before
  the test (`registration_record`), so the prediction precedes the measurement, as the panel's would have.
* **O5 — leave it absent.** Keep today's stated absence until a panel is re-formed.

### Each option broken

* **O1:**
  * *Reach:* 36.3% of judged rows, and 0 rows for two of the seven effects.
  * *Break:* an effect's root is a property of the PAPER's market, and Jacobs & Müller (2020, read in full for
    CL-1673) found no post-publication decline in 38 non-US markets. So a root must carry its market, as
    CL-1673's plateaus already do (`sample_market`).
  * *Break:* the inventory's breakout citation is graded B (Turtle rules, practitioner-published). A B source
    may shape a root and may not decide one.
  * *Survives* as the option whose every root has a citation before any measurement.
* **O2:**
  * *Break:* 17 families have no published effect, so their roots would be grade C or E (chosen a priori with
    no source). A check of the measurement against a root nobody predicted on evidence is not a calibration of
    any judge.
  * *Break:* a root on ma_crossover would be one person's reading, written after 923 failures were already on
    the store. That is a hindsight label.
* **O3:**
  * **Dropped.** Deriving the root from the measured decay makes `contradicts_durability_claim` false by
    construction. This is the hindsight-label break of addendum 411, at its plainest.
* **O4:**
  * *Break:* `registration_record` today writes `mechanism` (the citation) and no root. The loop's hypotheses are
    generated by rule, not by a judge, so a "prediction" written there is the rule's author's, once per family:
    it collapses to O2.
  * *Survives* only for hypotheses that cite a published effect, where it collapses to O1.
* **O5:**
  * *Break:* it leaves the durability check unrun indefinitely. No re-formed panel is planned on the record.
  * *Survives* as the status quo and the fallback for every family O1 does not cover.

### Classification

* No money, venue order, universe, compliance, §51/§46.3 amendment or external send.
* **A NEW VALUE in a recorded reading, not in a decision path:** the block is recorded only. Even so, a root is a
  claim about the world, assigned per effect, so it is put to Hussain as a ruling and not self-resolved.

### Left open for the sources (step 2)

* For each of the five judged effects (trend, value, seasonality, short-term reversal, breakout): which root
  does a source **read in full** support? Where does a source argue the other way, for example trend's
  post-2009 weakness read as crowding (behavioural) against its long-run persistence (risk premium)?
* Do the inventory's own citations carry a post-publication result? McLean & Pontiff's 97 predictors include
  value and short-term reversal, so their per-category decay may settle two roots at once.
* **Literature needed in full text (ask via amos-assistant, addendum 1833; NOT USED until supplied):** to be
  listed at step 2 with Crossref-checked DOIs.

## 2. Step 2 — graded sources, full text, at each break

Two research legs, 2026-12-24. The tables, quotes and URLs read are in
`research/cl1685/leg_trend_breakout_2026-12-24.md` and `research/cl1685/leg_value_reversal_seasonality_2026-12-24.md`.
Each quote is primary text taken through an extractor, to be re-checked against the PDF before any figure is
relied on.

### At the break of O1: does an A source settle one root per effect?

| Effect (family) | A sources read in full | What they support | The other way |
|---|---|---|---|
| trend (ts_momentum) | Moskowitz, Ooi & Pedersen 2012 (behavioural, "consistent with"; *"do not appear to be compensation for crash risk"*); Huang, Li, Wang & Zhou 2020 (*"little evidence of TSM, both in- and out-of-sample"*) | **no single root.** The A sources disagree on whether the effect exists | Hutchinson & O'Brien 2014 (regime, ungraded WP); Kurth et al. 2026 (a horizon break since 2009, *"the opposite of what the capacity story predicts"*, preprint); Hurst et al. 2017 (B, AQR sells trend funds: durable) |
| breakout (breakout) | Sullivan, Timmermann & White 1999: in-sample robust, *"not repeated"* out of sample 1987-96, *"markets have become more efficient"* as one of three explanations | crowdable, on one equity index only | the inventory's own citation is B (Turtle rules); Brock, Lakonishok & LeBaron 1992 NOT USED |
| value (stretch_reversion) | McLean & Pontiff 2016: *"Valuation predictor returns have the smallest declines post-publication"* | **not crowdable**: semi-durable or regime | Arnott et al. 2021 (A venue, B conflict: valuation spreads, not crowding); Asness et al. 2015 (B: both causes); Fama & French 2021 NOT USED |
| short-term reversal (rsi_reversion) | Khandani & Lo 2011 (daily contrarian, decayed under *"increased competition"*) | crowdable, at a DAILY frequency | Drechsler et al. 2018 (unrefereed: five-day premium *"has not declined"*); Nagel 2012 NOT USED |
| seasonality (seasonality) | Keloharju, Linnainmaa & Nyberg 2016 (risk-leaning) and 2021 (*"likely due to temporary mispricing"*) | **no single root.** The same authors read it both ways | turn-of-month decline papers NOT USED (Han, Han & Tian 2025; McConnell & Xu 2008) |

*Dated addition, 2026-12-24 ~11:40Z (session A12):* the URLs each USED source was read from are listed here, so
that `tools/refetch_check.py` re-reads the sources the table relies on, and not only the NOT USED DOIs. The
quotes are in the two leg files.

| Source | Read from (through the r.jina.ai text reader, as the legs read it) | Quote |
|---|---|---|
| Moskowitz, Ooi & Pedersen 2012 | https://r.jina.ai/https://fairmodel.econ.yale.edu/ec439/jpde.pdf | *"do not appear to be compensation for crash risk or tail events"* |
| Huang, Li, Wang & Zhou 2020 | https://r.jina.ai/https://down.aefweb.net/WorkingPapers/w717.pdf | *"reveal little evidence of TSM, both in- and out-of-sample"* |
| Sullivan, Timmermann & White 1999 | https://r.jina.ai/https://bashtage.github.io/kevinsheppard.com/files/teaching/mfe/advanced-econometrics/Sullivan_Timmermann_White.pdf | *"the superior performance of the best technical trading rule is not repeated"* |
| McLean & Pontiff 2016 | https://r.jina.ai/https://www.gwern.net/doc/economics/2016-mclean.pdf | *"Valuation predictor returns have the smallest declines post-publication"* |
| Khandani & Lo (2007 draft of JFM 2011) | https://r.jina.ai/https://www.newyorkfed.org/medialibrary/media/research/conference/2007/liquidity/Khandani_Lo.pdf | *"increased competition"* |
| Keloharju, Linnainmaa & Nyberg 2016 (Dec 2014 WP) | https://r.jina.ai/https://www.aqr.com/-/media/AQR/Documents/AQR-Insight-Award/2015/AllSeasons20141219pdf.pdf | *"the factors generating seasonalities are largely the same as those generating differences in average returns"* |
| Keloharju, Linnainmaa & Nyberg 2021 (Oct 2018 draft) | https://r.jina.ai/https://www.nasdaq.com/docs/Seasonal%20Reversals%20in%20Expected%20Stock%20Returns.pdf | *"return seasonalities are likely due to temporary mispricing"* |

### At the break of O5: is "absent" honest where the sources disagree?

* **Yes, and the module already has the honest value for it.** `DURABILITY_EXPECTS_DECAY["macro-regime-dependent"]`
  is None, and `contradicts_durability_claim` returns None for it: *"an unanswerable comparison must not report
  as agreement"*.
* A contested root (trend, seasonality) is a different thing from a regime-dependent one. Writing
  `macro-regime-dependent` for "the sources disagree" would misname the disagreement. Step 3 must separate
  "contested" from "regime".

### The finding this step makes

* **Of five judged effects, the A sources read in full settle a root for at most two:** value
  (not crowdable, by McLean & Pontiff's category result) and breakout (crowdable, from one index). For trend and
  seasonality, the A sources disagree with each other. For reversal, the evidence depends on frequency.
* So O1 as stated (one root per effect) would write three roots no A source decides. That is the break.

### Literature to ask for (addendum 1833; NOT USED until supplied in full)

* Nagel 2012, RFS 25(7), doi 10.1093/rfs/hhs066: the reversal anchor
* Fama & French 2021, RAPS 11(1), doi 10.1093/rapstu/raaa021: value's decline in the authors' own text
* Heston & Sadka 2008, JFE 87(2), doi 10.1016/j.jfineco.2007.02.003: seasonality
* Brock, Lakonishok & LeBaron 1992, JF 47(5), doi 10.1111/j.1540-6261.1992.tb04681.x: breakout
* McConnell & Xu 2008, FAJ 64(2), doi 10.2469/faj.v64.n2.11, and Han, Han & Tian 2025, FRL 71,
  doi 10.1016/j.frl.2024.106461: turn-of-month persistence

Each DOI resolved on Crossref when the legs checked it.

## 3. Step 3 — refine, and the recommendation

### The measurement this step adds

Judged rows by market suffix, measured read-only from the same two stores on 2026-12-24:
* **stretch_reversion:** US 305, FOREX 160, CC 26, other equity markets 73.
* **breakout:** CC 210, US 135, FOREX 59, other equity markets 32.

### Dropped, with the step that dropped them

* **O3** (root from measured decay): dropped at step 1, as a hindsight label.
* **O2** (a root for all 24 families): dropped at step 2. No A source names 17 of the families, and for three
  of the five that do have sources, the A sources do not settle a root.
* **O4** (a root at registration): collapses to O1 or O2 (step 1).

### Refining O1: two further breaks

* **The object must match, not only the market.**
  * McLean & Pontiff's "valuation" predictors are fundamental ratios (book, earnings or cash flow to price)
    across firms.
  * `stretch_reversion` is a single-series price-stretch rule that the inventory files under "value". A root
    measured on the first is not a prediction about the second.
  * So value's root does not transfer to any judged row today.
* **Breakout's one A source** (Sullivan, Timmermann & White 1999) tested channel rules on ONE US equity INDEX
  (DJIA) and on S&P futures. Its decay reading transfers at most to US equity-index breakout cells. It does not
  transfer to 210 crypto rows, 59 FX rows, or US single stocks.

### O1′ — the refined option

* **A `decay_root` on each `known_knowns.PublishedEffect`, with three more fields:**
  * the root's **source** (an A source read in full);
  * its **scope** (market and object, as the source tested them);
  * a **state**: `SETTLED`, `CONTESTED` (naming the disagreeing A sources) or `UNREAD` (naming the NOT USED
    papers).
* **A judged row reads a root only when three things hold:** its family's effect is SETTLED, its market matches
  the scope, and its rule is the object the source tested.
* **Every other row records which of these failed, and names the input.** CONTESTED compares as None, as
  `contradicts_durability_claim` already does for `macro-regime-dependent`, so a disagreement is never read as
  agreement.
* The 17 lab-found families keep O5's stated absence, named as "lab-found, no published effect".

### The recommendation

* **O1′, with the roots on today's evidence:**

  | Effect | State | Root | Scope |
  |---|---|---|---|
  | breakout | SETTLED | `behavioural-crowdable` | US equity index, channel rule (Sullivan, Timmermann & White 1999) |
  | value | SETTLED | `risk-premium-semi-durable` | US equities, fundamental-ratio sort (McLean & Pontiff 2016's valuation category); **not** stretch_reversion |
  | trend | CONTESTED | — | Moskowitz, Ooi & Pedersen 2012 against Huang et al. 2020 |
  | seasonality | CONTESTED | — | Keloharju et al. 2016 against Keloharju et al. 2021 |
  | short-term reversal | CONTESTED | — | Khandani & Lo 2011 (daily) against Drechsler et al. 2018 (unrefereed); Nagel 2012 UNREAD |

* **R1 provenance:**
  * each root is **primary source cited** (the table);
  * the three-state vocabulary and the scope rule are **chosen a priori**: a root predicts only for the object
    and market its source measured, which is Jacobs & Müller's (2020) market result applied to objects as well
    as markets.
* **Reach, stated plainly:**
  * **today, zero or nearly zero judged rows receive a root.** The value root matches no judged family, and the
    breakout root matches only US equity-index breakout cells, which step 4 counts.
  * The rest of the build is honest absences, each one named.
  * The value of the recommendation is that the durability check becomes runnable, and that every absence says
    why.
* **What this does that the check does not require:**
  * it records, per effect, WHY no root applies (contested, unread, or out of scope), so the six papers asked for
    move named states when they arrive;
  * it never lets a root measured on one object predict another.

### Break-test before adopting (addendum 411's seven), on O1′

* **Reused holdout:** none. No judged row's outcome is read to set a root.
* **Hindsight labels:** none. Every root comes from a source published before any judged row, and O3 is dropped.
* **Small N per cell:** this is the real cost. A SETTLED root will meet few cells, and the durability reading on
  them is a slope through at most a handful of sub-periods. `edge_decay.MIN_SUBPERIODS` (3) refuses a slope
  below its floor, and the reading records rather than gates.
* **Uncounted trials:** none. No configuration is searched.
* **Cost differences:** none.
* **A settled ruling it re-opens:**
  * `edge_decay`'s four-root vocabulary is kept, and its None for a conditional root is reused for CONTESTED.
  * The inventory's family map (`shape-family-map-2`) is not changed. The object rule refuses the transfer and
    does not re-map.
* **An existing module it duplicates:** none. It extends `PublishedEffect`, the one inventory, and it scopes the
  same way as CL-1673's `Citation.sample_market`.

**Agreement:**
* The code wants a root to check against.
* The vault (the scorecard's intent) wanted a panel to supply one, and no panel's record survives outside
  `legend/`.
* The research settles a root for two effects and only in scope.
* **They disagree on reach:**
  * the code's docstring assumes every strategy has a root;
  * the research supports almost none on today's rows.
* The recommendation follows the research, and says so.

## 4. Step 4 — pre-registration

* **When:** written and committed BEFORE the gate exists.
* **The gate:** `scripts/mc_rcl1685_1_durability_power.py`, committed alone after this section. It prints to
  stdout and writes no file.
* **The question it settles:** O1′ makes `contradicts_durability_claim` runnable on a SETTLED cell. Is the
  reading INFORMATIVE at the development lengths a judged cell has? Its rule is `edge_decay.trend(returns)`
  (4 equal sub-periods), with decay called `material` when the second-half mean has lost ≥ 26%
  (`MATERIAL_DECAY`) of the first-half mean. Through noise, at a few hundred daily bars, the four sub-period
  means may disagree with the truth as often as they agree. If so, the check only names noise as a finding
  about the judges.

**THE PATH (same in both worlds, R-24):** `edge_decay.trend` and `DecayTrend.contradicts_durability_claim`,
imported, not copied, on the same drawn series.

**THE WORLD (grade E: drawn, not the estate's):**
* A cell's daily strategy returns are normal, σ = 0.01, with mean μ_t.
* **DURABLE truth:** μ_t = μ0 = 0.0004 throughout (annual Sharpe ≈ 0.63, a priori: a plausible surviving edge).
* **CROWDABLE truth:** μ_t falls linearly from μ0 to 0.42 μ0 across the window. That is McLean & Pontiff's 58%
  post-publication decline (*"58% lower post-publication"*, p.5, read in full), used as the size of a real
  decay.
* **Development lengths:** L ∈ {250, 750, 1,500} bars, a priori (one, three and six trading years). Old rows
  do not record theirs (measured: no `validation` length on the store).
* 2,000 cells per (world, L) per seed.

**SEEDS:** fixed 1685 and 20261224, plus one fresh seed per run from `--seed N`. The gate refuses a fixed seed
there, and prints the fresh one.

**CRITERIA, fixed now.** The band and the bars are a priori. At n = 2,000 a rate's standard error near 0.5 is
≈ 0.011, so 0.05 is about 4.5 standard errors.
* **M1 (separation):** at L, P(material | CROWDABLE) − P(material | DURABLE) ≥ 0.20, in every seed. Below 0.20
  the reading moves less than one cell in five between a real 58% decay and none.
* **M2 (false finding about the judges):** at L, P(contradicts is True | DURABLE truth, root
  `structural-durable`) ≤ 0.20, in every seed. A durable edge should not be called a wrong judgement more than
  one time in five.
* **M3 (the twin, a real contradiction):** at L, P(contradicts is True | CROWDABLE truth, root
  `structural-durable`) − M2's rate ≥ 0.20, in every seed.

**THE DECISION RULE (per L, then overall):**
* **M1 to M3 hold at L:** at that length the durability reading is informative. O1′ records it there.
* **Any of them fails at L:** at that length O1′ records the root and the trend, but the durability COMPARISON
  is a stated absence with its reason ("underpowered at n = L: separation x, false-finding rate y, gate
  R-CL1685-1"). A recorded reading is never allowed to read noise as a verdict on the judges.
* **Fails at every L:** the recommendation becomes O1′ for the record (roots, states, scopes) with the
  comparison absent everywhere until a longer development window exists. That is still more than O5 gives,
  because each absence is named.
* Whichever way it goes, it is recorded under section 5 as found.

## 5. Step 4 results — run 1, recorded as found

Pre-registered at e9e489c05 (section 4). `py -3.14 scripts/mc_rcl1685_1_durability_power.py --seed 7319` at gate 2be601cf2. The output is
`research/cl1685/gate_run1_2026-12-24.txt`, three seeds (1685, 20261224, fresh 7319), 2,000 cells per (world, L).

| L | P(material), DURABLE | P(material), CROWDABLE | M1 separation (≥ 0.20) | M2 false finding (≤ 0.20) | M3 (≥ 0.20) |
|---|---|---|---|---|---|
| 250 | 0.370-0.403 | 0.420-0.437 | +0.017 to +0.067 FAILS | 0.370-0.403 FAILS | FAILS |
| 750 | 0.405-0.421 | 0.459-0.480 | +0.037 to +0.075 FAILS | 0.405-0.421 FAILS | FAILS |
| 1,500 | 0.394-0.402 | 0.491-0.515 | +0.089 to +0.121 FAILS | 0.394-0.402 FAILS | FAILS |

**What it says:**
* At every development length tried, up to six years of daily bars, `edge_decay.trend`'s `material` flag fires on
  about 40% of cells whose edge never decayed.
* Against a real 58% decline, it fires at most 12 points more often.
* So the durability comparison would call a durable edge a wrong judgement about two times in five. That is
  noise reported as a finding about the judges.

**The decision rule, applied as registered: it fails at every L.**
* The recommendation becomes **O1′ for the record:** roots, states, sources and scopes on each published effect.
* **The durability COMPARISON is a stated absence everywhere**, with the reason *"underpowered at every
  development length tried: separation ≤ 0.12, false-finding rate ≈ 0.40 (gate R-CL1685-1, 2be601cf2)"*, until
  a longer window or a stronger test exists.

**A defect claim this result raises (R4: the file and the quote, routed, not acted on here):**
* `adaptive_apex/research/edge_decay.py` `DecayTrend.material`:
  `return frac is not None and frac >= MATERIAL_DECAY`.
* The judged rows' validation block already records `trend(...)`'s reading (`validation_shadow`, line 92:
  `t = ed.trend(list(dev_returns))`).
* If that block records `material`, it is recording a flag that is about 40% noise at these lengths.
* **Step 1 of the routing (our own data) answers it:** the gate above is our own measurement.
* **Step 4 (who consumes it):** the block is recorded only, with `gates` False. So the claim survives as a
  defect in a record, not in a decision.
* It is to be logged through the door as a residual, not fixed inside this ruling.

**What does not change:** the root vocabulary; `MATERIAL_DECAY` (no number moves, the gate only measured it);
the block's recorded-only status.

**Four-step: step 4 of 4**
