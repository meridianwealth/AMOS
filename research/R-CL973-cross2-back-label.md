# R-CL973 — CROSS-2 back-label of the cross-asset regime history (F32 / CL-973)

Session A4, worktree wt-A4, 2026-11-30. RULED build: Hussain, ledger note
905f4bc5, run-5 decision 5 (*"Back-label regime history from 1993 with
CROSS-2. Recommend yes; carried."*, `governance/question_register/proposals/r20261118-9af1181-run5.md:43`).
Register row: vault `05-build/open-items.md` CL-973.

## Route (R4)

**Claim, with file and quote.** `scripts/cross_asset_loop.py` `main`: the sweep
is `for j in range(cut + WINDOW, len(panel))`. The first bar it labels is
therefore `panel[cut + WINDOW - 1]` = 2021-07-22. The register row says: *"The
CROSS-2 historical sweep still starts 2021-07-22, so HIGH_VOLATILITY_DISLOCATION
has 22 labelled days (about one episode) and 2000-02 and 2008 carry no CROSS-2
label."*

**Steps 1-6.**

1. Our own data. The live I2 panel runs 2011-01-10 .. 2026-11-25 (3,989 rows).
   `CP.EFFECTIVE_FROM` 2020-05-14 is row 2,351 and `WINDOW` is 300.
2. The docstring. *"THE MODEL WAS FITTED ON 60% AND EMITS ON THE REST"*, and
   *"`ParameterStore` refuses to answer for any date before the model
   existed"*. So the sweep's start is by design: it emits only on held-out
   bars.
3. Provenance and its scope. The panel's two cross-sectional inputs need
   point-in-time membership. `adaptive_apex/data_vendors/index_membership.py:296`
   raises *"the change log starts 2011-01-01; membership on 1993-06-01 cannot
   be reconstructed"*. `term_ratio` is VIXCLS/VXVCLS, and FRED raises
   `FredSeriesTruncated`: *"VXVCLS: asked from 1990-01-01, earliest returned
   is 2007-12-04"* (fetched 2026-11-30).
4. Consumers. `score_recorded_calls` (forward score, last row per bar wins),
   `recorded_bars` (the sweep's restart guard),
   `adaptive_apex/testing/regime_sizing_shadow.py` `labels`/`label_asof`,
   `scripts/mc_cl725_e1_dislocation_fit.py` (phase `historical-sweep` only),
   and the question register's NEW-run5-1 count (S1-7).
5. The store. `data/loop_state/cross_asset_regime_calls.jsonl` holds no
   back-label row. CROSS-2 has 22 HVD days, all from 2021-07-22.
6. The ledger. The ruling is 905f4bc5. Its origin, b88fad4 run-5 decision 5,
   read *"use the existing causal labeller over existing caches"*. The
   2026-11-18 correction (`answers/r20261111-b88fad4-run5.jsonl` line 23)
   re-worded it to *"label with CROSS-2 from 1993"*.

**Which step answered it.** Step 3. The defect claim SURVIVES for 2012-03 ..
2021-07, where the panel exists and nothing labels it. The ruled extent before
that is **not reachable with CROSS-2**. Clause (a) applies: the ruling's
wording and the data's provenance contradict each other, and that
contradiction is itself a finding (R-CL973-1 below).

## Check what exists

- `tools/capability_inventory.py --check "back-label"` found no module.
- `--check "historical sweep"` found only `scripts/cross_asset_loop.py`.
- `C.dislocation_days` already runs the fitted arithmetic over any panel row,
  *"For inspection"*. It is a label path over the whole panel, but it writes
  nothing and tags nothing.
- ARCH-06 §35's `information_set` ∈ {FILTERED, SMOOTHED} exists. It is
  enforced in `runtime/regime_assess.py:103` and named in
  `runtime/regime_estimator.py:52-55`: *"a SMOOTHED label must never reach a
  decision path"*.

## Differential

- **G1: the sweep's range is a bug.** Its window was meant to start at the
  cut. Evidence against: `estimate` reads only `window[-1]`, plus a length
  check, so starting the window at the cut changes no label. Moving the sweep
  earlier, however, would move the fragility fit (40% of the sweep through
  `HISTORY_THROUGH`) and the scorer's population. That re-opens CL-04/CL-725's
  settled fit, so it is rejected as the mechanism.
- **G2: the labels are missing, not the calls (chosen).** The model could not
  have CALLED a bar before 2020-05-14, because no set was in force. It can
  LABEL that bar in hindsight with the set it was fitted on. The held-out bars
  2020-05-14 .. 2021-07-21 could have been called, and simply were not. The
  separating evidence is the store's refusal before `effective_from` and its
  acceptance after.
- **G3: the panel is too short.** For 1993-2011 this is TRUE, and it is not
  buildable without new data (R-CL973-1).

## Gap (R3)

**Missing:** CROSS-2 regime labels for the panel bars before the sweep, tagged
by what the model could have known.

**What happens today:** the bars are unlabelled, and S1-7 reads one HVD
episode.

**What the mechanism does that the check does not require:**

- every label carries its §35 information set and its `fit_span_end`, so no
  reader can mistake a hindsight label for a call;
- the forward score skips back-labels, so a back-label can never shadow a
  call for the same bar;
- the back-label has its own restart guard per (definition, version), so a
  future CROSS-3 back-labels afresh instead of being read as already done.

## Classification

The change touches no money, venue order, universe, compliance, §51 or §46.3
amendment, append-only rewrite or external send. It puts no new number in a
decision path: the labels use the fitted set unchanged, and the only reader
that scores is made to skip them. It is an engineering build of a ruled row.

## Pre-mortem

"A month on, the back-label did harm." There are two ways that could happen:

- **(i)** A regime-conditioned verdict cites the 109 SMOOTHED HVD days as
  evidence of edge in that regime. That is hindsight thresholds dressed as
  history. **Guard:** the tag, and this note's figure split. A verdict reader
  must filter on `information_set == "FILTERED"`. No such reader exists today.
  `regime_sizing_shadow.label_asof` takes the newest label at or before a
  paper day, and every paper day is 2026, so it never reaches a back-label.
  This is named as a LEFTOVER.
- **(ii)** Restarts duplicate rows. **Guard:** `back_labelled_bars`, which is
  tested.

## Research (graded)

The leg was run 2026-11-30 by a research-leg agent. Every source was read at
ABSTRACT depth (journal PDFs were unreadable to the fetcher); the statsmodels
page is the tool's own documentation.

| Grade | # | Source | Seller / note | Quoted claim | Bears on |
|---|---|---|---|---|---|
| A | 1 | Hamilton (1989), *Econometrica* 57(2):357-384 |  | "Algorithms for inferring these unobserved shifts are presented" | one fitted model both infers and dates regimes |
| primary spec | 2 | statsmodels Markov-AR docs (replicates Hamilton 1989; sells nothing) | primary spec | "Filtered refers to an estimate of the probability at time t based on data up to and including time t" … "Smoothed … using all the data in the sample" | the FILTERED/SMOOTHED line §35 draws |
| A | 3 | Chauvet & Piger (2008), *JBES* 26:42-49 |  | rules tested on whether they "would have identified the NBER business cycle chronology had they been used in real time" | real-time vs hindsight is the accepted test |
| A | 4 | Hamilton (2011), NBER w16162 / *IJF* |  | "Doing this on a real time, out-of-sample basis is a bigger challenge than many academics might presume" | hindsight inference flatters the model |
| A | 5 | Bailey, Borwein, López de Prado & Zhu, *J. Comp. Finance* 20(4) | López de Prado sells quant research and advisory work | "We propose a general framework to assess the probability of backtest overfitting" | choices fitted on the span that evaluates them overstate |
| A | 6 | Bulla et al. (2011), *J. Asset Mgmt* 12(5):310-321 |  | "In an out-of-sample context, the strategy proves profitable after taking transaction costs into account" | regime rules are judged out of sample |
| A | 7 (other way) | Barro (2006), *QJE* 121(3):823-866 |  | "I calibrate disaster probabilities from the twentieth century global history" | hindsight-dated, pooled episodes are accepted evidence of how OFTEN a rare regime occurs |

**Decided on A.** Hindsight labels are legitimate as a description of when and
how often (7). They are not legitimate as a score of a rule (3, 4, 5, 6).

**The size of the bias is unsourced.** No abstract gives a figure.

## Reconciliation

- **Code:** what runs labels from 2021-07-22.
- **Vault and ledger:** the ruling asks for labels from 1993 with CROSS-2.
- **Research:** says to label in hindsight for description, and to keep the
  labels apart from any score.

The disagreement between code and vault has two causes:

- **an unbuilt intent:** this build closes it for 2012-03 .. 2021-07;
- **a stale premise in the ruled wording:** the 2026-11-18 correction swapped
  the single-asset labeller, which really does reach 1993 on SPY, for CROSS-2,
  which cannot exist before VXVCLS (2007-12-04) or before PIT membership
  (2011-01-01). The correction measured the label counts, not the inputs'
  depth.

The research and §35 agree: tag, never score.

## Own measurement (measured on this tree, live panel, no write)

- **Store read:** `data/loop_state/cross_asset_panel_i2.json` (the live I2 panel,
  `L.PANEL`).
- **Build:** the build's `back_label_rows`, with the set fitted exactly as
  `main` fits it.
- **Script:** session scratchpad `measure_bl.py`.

| | SMOOTHED (≤ 2020-05-13) | FILTERED (2020-05-14 .. 2021-07-21) | all |
|---|---|---|---|
| bars | 2,052 | 299 | 2,351 (2012-03-19 .. 2021-07-21) |
| RISK_ON_TREND | 1,638 | 78 | 1,716 |
| RISK_OFF_TREND | 305 | 215 | 520 |
| HIGH_VOLATILITY_DISLOCATION | 109 | 6 | 115 |

- **CROSS-2 HVD on the record after the build:** 22 + 115 = 137 days. A
  5-bar gap rule gives about 25 episodes. Among them are 2015-08-20..09-01,
  2018-02-05..14, 2018-12-19..2019-01-02 and 2020-02-25..04-23, the named
  stress events of `cross_asset_panel.py`'s docstring. **Verdict-grade
  (FILTERED) HVD: 22 + 6 = 28 days.** NEW-run5-1's prediction ("CROSS-2
  dislocation days stay below 30") therefore still holds for FILTERED days,
  and fails for all days. Both figures are stated so neither is read alone.
- **Not reachable:** 2000-02 (no VXVCLS, no membership) and 2008 (VXVCLS
  exists from 2007-12-04, but membership does not).

## Simulation leg

**Simulation leg (planted run):** tests/test_cl973_back_label.py

No Monte Carlo, by design. No figure, threshold or policy moves: the labels apply the
pinned set unchanged, and no decision reads them. FIX_DRILL step 13 applies
"where a figure, threshold or policy moves". The research's scenarios are
covered by the plants: hindsight versus real time, kept out of the score.

## Break-test (seven items)

1. **Reused holdout:** none. The FILTERED back-labels are held-out bars the
   fit never saw, and they are never scored.
2. **Hindsight labels:** YES, by construction, for 2,052 bars. Tagged
   SMOOTHED, skipped by the scorer, and barred from decisions by §35. This is
   the item the design answers rather than avoids.
3. **Small N per cell:** FILTERED HVD is 28 days. This is stated and not
   hidden.
4. **Uncounted trials:** none. One labelling, with no parameter search.
5. **Cost differences:** none; no trading.
6. **A settled ruling it re-opens:** none. CL-04/CL-725's fragility fit and
   CL-123's sweep guard do not move (the back-label is written after them and
   keyed apart). F33's pinned fit does not move.
7. **An existing module it duplicates:** `C.dislocation_days` runs the same
   arithmetic. It is reused (`C._distribute`), not copied.

## Plants

`tests/test_cl973_back_label.py`, 6 tests: 6 RED at HEAD 6a48c008 with the
loop at HEAD, and 6 GREEN on the build.

- The twin is `test_a_filtered_back_label_is_exactly_the_estimators_call`: the
  same path as the sweep. It is red at HEAD only because the function is
  absent.
- The scorer plant's HEAD red is the missing `BACK_LABEL` attribute. The
  shadowing it guards against is the CL-123 pattern
  (`test_a_stall_row_does_not_cost_the_forward_score_a_bar`).

**Focused set** (`tools/suite_time.py focused`, 11 files, loop census added):

| | focused: collected | focused: passed | live lane |
|---|---|---|---|
| before, loop at HEAD 6a48c008 | 191 | 185 (the 6 plants red) | 4 collected, 4 passed |
| after, the build | 191 | 191 | 4 collected, 4 passed |

## R-CL973-1 — for Hussain: "from 1993 with CROSS-2" cannot be built as worded

The ruled extent cannot be met:

- CROSS-2's term input has no source before 2007-12-04;
- its two breadth inputs have no point-in-time roster before 2011-01-01;
- HVD is the conjunction of the term input and co-movement, so no CROSS-2 HVD
  label can exist before 2007-12.

The options:

- **(a) Recommended.** Record 2012-03-19 (the panel's first full window) as
  CROSS-2's floor and close decision 5 there. Build cost: nil.
- **(b)** Acquire point-in-time S&P 500 membership and single-name prices for
  2007-12 .. 2010. That reaches 2008 only, and is a vendor spend, so it is
  yours.
- **(c)** Also back-label SPY from 1993 with the single-asset FILTERED
  labeller. This was b88fad4's original wording. Its limit: R-VOC-4 forbids
  it from emitting HVD, so it adds RISK_ON/RISK_OFF history only.

**Break-test of (a):** it leaves 2000-02 and 2008 unlabelled for good; that is
the cost, and it is stated. **Default implemented:** (a)'s extent; nothing for
(b) or (c) is built. The 1993 clause is held open (S10), not marked done.

**Agreement:** code, ruling and research agree on 2012-03 .. 2021-07. They
disagree on 1993-2011: the ruling asks for it, and the code's inputs cannot
supply it under CROSS-2. The research says any such labels would be
description only.
