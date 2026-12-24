# R-CL1685-1 — where does a judged row's DECAY ROOT come from? Four steps

**Four-step: step 1 of 4**

**Four-step: step 2 of 4**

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
