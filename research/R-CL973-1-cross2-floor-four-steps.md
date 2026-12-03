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
