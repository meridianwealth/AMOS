# R-F33 — one cross-asset panel: which definition, who produces it, and what stops it drifting

*Cluster `F33-CROSS-ASSET-PANEL-OWNERS`, fault **CL-130**. Written 2026-10-08
by session `-f2`. The ledger addendum is the record; this note is the
reasoning.*

## 1. Station 1 — the row re-verified

| Row's claim | Measured 2026-10-08 | Verdict |
|---|---|---|
| CSV 4,989 rows from 2006-10-19; JSON 3,926 from 2011-01-04 | CSV 4,989 rows, 2006-10-19 .. 2026-08-20; JSON 3,926 complete rows, 2011-01-04 .. 2026-08-21 | HOLDS |
| Each column a different definition, each matching its own script's docstring | CSV columns match `scripts/cross_asset_loop.py`'s docstring: `vix` reconstructs as SPY 21-bar realised vol (population std x sqrt 252) to 4e-6 on 2006-10-19 and exactly on 2026-08-20; `term_ratio` as 21/63-bar realised vol; `participation` from 2010-01-05 equals `artifacts/breadth_series_raw.csv` `pct_advancing` exactly, and before that is a multiple of 1/15 | HOLDS |
| No producer ever existed | `git log --all -S cross_asset_panel.csv` returns `b0bfc7f` (the CSV committed as DATA with eight other `*_raw.csv` files) and `2ab072c`; no script in either tree writes it; transcripts from August no longer exist on this machine (oldest 2026-09-08) | HOLDS (absence searched in git history, both trees, and the session transcripts) |
| The JSON is read by nothing | grep of `*.py` across both trees: only the builder names it | HOLDS |
| The loop's parameters are fitted on the CSV's definitions (F32's reason not to repoint) | TRUE of the quantiles, and **the finding the row does not state**: the ESTIMATOR the loop feeds was built for the JSON's definitions. `runtime/cross_asset_regime.py` docstring names VIXCLS/VXVCLS, the below-200-MA share and the variance ratio, and its logistic scales are absolute in those units | **REFINED** — see §2 |

## 2. What the CSV did to the estimator — measured, not argued

Fitted the loop's own way (first 60% of each panel), held-out span, real
data. Script: `scripts/mc_f33_cross_asset_panel.py`, section 3.

| | retired CSV | `PANEL-I1` (the JSON definition) |
|---|---|---|
| `together` term p5..p95 | 0.487 .. 0.501 — a dead input | 0.226 .. 0.668 |
| DISLOCATION top-state share | 33.1% | 1.0% |
| `term_ratio > 1` share, all rows | 43.6% | 7.6% |
| Volmageddon 2018-02-05 dislocation mass | 0.50 | 1.00 |
| Dec-2018 / COVID / yen carry | 0.49 / 0.81 / 0.51 | 0.82 / 0.82 / 0.92 |
| correlation with the other definition | `rho_proxy` -0.35, `participation` -0.10, `term_ratio` +0.41, `vix` +0.81 | |

The vault's regime note (2026-08-26) recorded the CSV model's *"32.7% of
2018-2026 in dislocation ... either a genuine feature of that period or the
model over-firing, and nothing yet distinguishes those. Treat its output as
unvalidated."* This measurement distinguishes them: it is the definition.

## 3. The literature — graded

Read from source by a research sub-session (PDF text via pypdf, or the
publisher abstract); scratch copies under the session scratchpad.

| Grade | Source | What it says (quoted where read) | Bears on |
|---|---|---|---|
| A | Christensen & Prabhala 1998, JFE 50 | "implied volatility outperforms past volatility in forecasting future volatility and even subsumes the information content of past volatility" | `vix`: implied, not realised |
| A | Blair, Poon & Taylor 2001, J. Econometrics 105 | "nearly all relevant information is provided by the VIX index" | `vix` |
| A | Bekaert & Hoerova 2014, J. Econometrics 183 | VIX = conditional variance + variance premium; "the conditional variance is more strongly correlated with some recent financial stress indicators" | `vix` carries a risk-aversion component realised vol cannot |
| A | Johnson 2017, JFQA 52 | "When LEVEL spikes upward, however, SLOPE spikes downward" — inversion is a high-vol-episode phenomenon | `term_ratio` = VIX/VIX3M |
| B | thetrading.tools term-structure page (a data/tools vendor) | "Since 2010, backwardation has occurred on 7.6% of trading days" | independently matches `PANEL-I1`'s 7.6% |
| A | Pollet & Wilson 2010, JFE 96 | "higher aggregate risk can be revealed by higher correlation between stocks" | variance ratio as average-correlation proxy |
| A | Preis et al. 2012, Sci. Rep. 2 | average correlation "scales linearly with market stress" (30 DJIA names) | `together` should RISE in stress |
| A | Christie & Huang 1995, FAJ 51 | in extreme down markets the dispersion of returns increases | **negated dispersion FALLS in stress: an anti-signal** |
| A | Duffee 2001 (FRBSF WP 00-18) | dispersion asymmetry "is conceptually distinct from — and appears unrelated to — asymmetric return correlations" | dispersion is not correlation |
| A | Hansen & Timmermann 2012 (CREATES RP 2012-43) | "When the sample split is viewed as a choice variable ... very large size distortions can occur" | a 60%-of-growing-panel split |
| A | Rossi & Inoue 2012, JBES 30 | out-of-sample tests "might be subject to data snooping across different window sizes if used repeatedly" | pin the split |
| A | Dwork et al. 2015, Science | validity assumes "a fixed procedure ... selected before the data are examined" | reused holdout |
| C | StockCharts ChartSchool | % of stocks above the 200-day MA for medium-to-long timeframes | `participation`; shapes nothing |

**Read the other way (each one, and what it actually claims):**

| Grade | Source | Claim | Why it does not overturn the decision |
|---|---|---|---|
| A | Becker, Clements & White 2007, JBF 31 | "the VIX index does not contain any such additional information relevant for forecasting volatility" | About FORECASTING realised vol, not a contemporaneous stress STATE; and Bekaert & Hoerova place the stress-correlated part in VIX's conditional-variance component |
| A | Canina & Figlewski 1993, RFS 6 | implied vol "has virtually no correlation with future volatility" | Christensen & Prabhala attribute it to overlapping data and the 1987 regime shift |
| A | Solnik & Roulet 2000, FAJ 56 | cross-sectional dispersion can estimate the correlation level; "Both methods yield similar estimates for a 'long' period" | Needs dispersion SCALED by volatility and holds over long periods; their own 2006 follow-up finds a bias "when the absolute average return is large" — stress days. The CSV negates RAW daily dispersion |
| A | Inoue & Kilian 2005, Econometric Reviews | in-sample tests can be more credible than out-of-sample | Argues against OOS in general; does not defend re-scoring days after they enter the fit |

**Breadth (level vs flow) is thin both ways** — no peer-reviewed source
favours the 200-day-MA level over the daily advancing share as a STRESS
input. Graded **E**: the estimator's own definition is kept (it is the owner
of the meaning), and the level-vs-flow choice is recorded as worth
pre-registering, not decided by argument.

**Simulation leg — does the dispersion claim hold in our own world?**
`scripts/mc_f33_cross_asset_panel.py` section 2: a one-factor market (200
names, 250 days) with a planted stress regime in which factor variance rises
more than idiosyncratic variance (chosen a priori to make stress a
correlation event — an assumption, stated). Per world, the AUC with which each
`rho_proxy` separates stress days. Figures in §6.

## 4. Reconciling the three sources

* **The code** runs the estimator on the CSV. **The vault** (regime-components
  note; R-VOC-4, ratified 2026-08-14) intends a model that sees "participation
  collapsing across a universe, or correlations converging" and records the
  CSV model's output as unvalidated. **The research** grounds three of the
  JSON's four inputs at grade A and puts the CSV's dispersion input on the
  wrong side of Christie & Huang.
* **Why they disagree:** unbuilt intent plus a lost producer. The estimator
  and the JSON builder were committed together (`79444a6`, 2026-08-25) with
  matching definitions; the loop arrived two days later (`b0bfc7f`) reading a
  proxy panel built in a session whose transcript is gone — its docstring
  calls `vix` "A PROXY, and the weakest of the four" — probably for its longer
  history (2006, so the GFC is in the fit). The estimator's absolute scales
  were never re-derived for the proxy units. F32 (addendum 626) correctly
  declined to repoint without this measurement; the measurement now exists.
* **Decision on the reconciled picture:** `PANEL-I1` — the estimator's own
  definition, which the builder already computes and the literature supports
  — becomes the one panel. The CSV is retired and frozen (the F11 measurement
  reads it and must stay reproducible).

## 5. Beyond repointing — what the mechanism does that the check does not require (R3)

The fault's narrow check is "the panel the loop reads has a producer". A
producer alone would have shipped two new defects, each found here by
break-testing rather than by reading:

1. **A moving holdout.** The loop refit on `int(len(panel) * 0.6)` at every
   start; harmless only because the panel never grew. With a producer, each
   restart would fold already-scored days into the fit (Hansen & Timmermann;
   Dwork et al.). **Pinned:** `FIT_SPAN_END` 2020-05-13 / `EFFECTIVE_FROM`
   2020-05-14, derived from data — the 60% rule applied once to the frozen
   history. The fragility monitor's 40% is pinned the same way
   (`fit_through=HISTORY_THROUGH`).
2. **A restart guard that would have blocked the change silently.** Keyed on
   the bar alone, it would skip every 2021-2026 bar the CSV had called, so the
   produced panel's sweep would write nothing. **Keyed on the definition**, and
   the scorer scores per definition rather than pooling two models' calls.
3. **Identity and units travel with the data.** `validate` refuses a panel
   with no `definition`, another one, or a value outside its units — so the
   next proxy panel cannot be read under this name. **Limit, stated:** a
   column redefined inside its own range under the SAME identity passes.
4. **History is frozen; only the extension is computed live**, through the
   estate's one data layer (`market_data.get_daily`, addendum 132), and only
   after the live series reproduce the frozen history's last 60 days within
   tolerances chosen before measuring. A seam that fails REFUSES — it is never
   spliced, which would be CL-130 again.
5. **A thin cross-section stops the panel with a reason.** Found by a test:
   `compute_rows` omits a day with < 50 names priced, so the first extension
   walked only what it returned and ended silently.

## 6. Break test — the adoption checklist

| Risk | Finding |
|---|---|
| Reused holdout | FOUND in the existing loop (moving 60% split) and fixed by pinning; plant P5 |
| Hindsight labels | None: the estimator's thresholds are fitted only through `FIT_SPAN_END`; the event table is inspection, not a label used in any fit |
| Small N per cell | The fit uses 2,355 rows, above R-EST-5's 250 floor; the fragility fit share is pinned over the sweep through 2026-08-21 |
| Uncounted trials | One definition adopted, one retired; no search over definitions was run, so there is no hidden trial count. The level-vs-flow breadth question is recorded E, not tuned |
| Cost differences | None: the panel prices nothing and the regime calls gate nothing (`fragility` is "recorded, not acted on") |
| A settled ruling it re-opens | R-VOC-4 is implemented more faithfully, not re-opened; CL-131 (addendum 633) is respected — the live panel is under `data/`, `.json`, and nothing new is written under `artifacts/`; R-EST-9 (Aligned forecaster, pending Hussain) was measured on the CSV record, which stays frozen and reproducible |
| An existing module it duplicates | None: `capability_inventory --check cross_asset / panel / VIXCLS / breadth` lists no other producer; the arithmetic MOVED out of the builder into one function, which reproduces the frozen history **3,926 of 3,926 rows identically** |

## 7. Measured results

* **Reproduction:** `compute_rows` over the point-in-time cache and today's
  FRED reproduces the frozen history **3,926 of 3,926 rows identically**.
* **Seam (real, 2026-10-08):** 508 of 508 names priced; over the last 60
  frozen days participation median gap 0.0011 (max 0.0027), rho_proxy 0.0005
  (max 0.0047), vix and term_ratio exact — inside the tolerances fixed before
  measuring (0.01 / 0.05). 31 days added; current to 2026-10-06. All 31 read
  RISK_ON_TREND (VIX ~15, term ratio ~0.85, contango).
* **Gate:** 30 of 30 plant runs RED, 30 of 30 twins GREEN, 3 seeds,
  byte-identical artifact on re-run (`artifacts/mc_f33_cross_asset_panel.json`).
* **Simulation, 40 worlds per seed per variant:** with idiosyncratic vol x1.5
  in stress, negated dispersion AUC is 0.000 in every world — **distrusted**,
  because that figure is driven by my own a-priori multiplier. With
  idiosyncratic vol held constant it is still below 0.5 in every world
  (median 0.26–0.27, max 0.44), and the variance ratio separates (median
  0.77–0.80, min 0.63). The claim is accepted only because it holds in both.
* **Sibling found:** the estimator's VIX logistic sits in its soft band on
  only 10.3% of held-out days — logged as CL-137 (F40), not fixed here.

**Agreement:** the three legs agree that the definition the estimator was
built for is the one the literature supports and the one that behaves on
real data; the CSV disagrees with all three. They disagree on breadth only in
strength — the code's level definition is kept because the estimator owns
the meaning, while the literature leaves level-vs-flow open (grade E).
