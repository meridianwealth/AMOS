# R-F11 — the regime modules: what they measure, against which bar, and who calls them

*F11 fold, 2026-10-07. Faults CL-04, CL-05, CL-52. Register rows L18 and L21.*

## The question

Three modules built 2026-08-25..28 reach no caller: the decay monitor
(`runtime/regime_exit.py`) "passed its own gate", the forecaster
(`runtime/regime_forecast.py`) "failed and the file does not say so", and the
nested regime-weight station (`research/regime_weight_test.py`) has zero
callers. Station 1 had to answer something the rows did not ask: **are the
figures they stand on true?** Every one of them came from a research script
that was never committed.

## Station 1 — what re-verification found

* **The record contradicts itself.** Addendum 88: the forecaster called 42.8%
  of turns and lost 3.41% to persistence. Addendum 82, the same day: *"every
  measurement of it had passed `None`"* — which forces turn accuracy 0% and a
  lift of exactly 0. Both cannot be true (R4 clause a: the contradiction is the
  finding). Neither script exists in the tree.
* **The cross-asset labels moved under the AUC.** Addendum 88 fitted with 55
  HIGH_VOLATILITY_DISLOCATION observations; the estimator's own emitted calls
  carry 554. The 0.846 / 0.753 cannot be re-run.
* **Both regime loops are dead.** `artifacts/cross_asset_regime_calls.jsonl`
  was last written 2026-08-26 and `artifacts/regime_loop_calls.jsonl`
  2026-09-01; neither loop is under the daemon manager. CLAUDE.md still points
  at them as *"per-asset, live"*. Logged as ~~**CL-125**~~ **CL-123**, not fixed here *(id corrected 2026-10-07: CL-125 was the pre-agreed block id, abolished before writing; the issued id is CL-123, per `tools/id_namespace.py --check CL-123`)*.
* **CL-52's refusal reason names the wrong N.** "Effective N 16 (addendum
  110) against §46.2's floor of 80" is the M14 scenario gate's N; addendum 608
  measured it at 50.7–147. The N that decides a challenger is the count in the
  conditioned cells, which `research/data_gate` already owns.
* **CL-52's precondition is CL-03's door.** `LagMeasurement.door_passes`
  reads the median lag, 0.0 on every class (CL-03), so the station's
  precondition is real code that refuses nothing today.
* The absence claims all HELD: an import search of `adaptive_apex/`,
  `scripts/`, `tools/` and `research/` finds no production caller of any of
  the three (tests and documentation only).

## Leg 1 — graded sources

Read from source text (PDFs extracted with pypdf, ligatures normalised) unless
marked. Grade is the first cell.

| Grade | Source | Quote (from source) | What it decides here |
|---|---|---|---|
| A | Gneiting & Raftery (2007), "Strictly Proper Scoring Rules, Prediction, and Estimation", *JASA* 102 | *"The reference forecast is typically a climatological forecast, that is, an estimate of the marginal distribution of the predictand."*; the Brier skill score is *"asymptotically proper, in the sense that the benefits of hedging become negligible as the number of independent forecasts grows"* | A probabilistic skill is read against CLIMATOLOGY. Addendum 82's point-mass reference is why a losing forecaster read as +17.6%. `HorizonClimatology` and `score_probabilistic`'s refusal follow. |
| A | Ranjan & Gneiting (2010), "Combining probability forecasts", *JRSS-B* 72 | *"any nontrivial weighted average of two or more distinct, calibrated probability forecasts is necessarily uncalibrated and lacks sharpness"* | The R-EST-9 haircut is a linear pool with a base rate. It is safe only where the raw forecast is over-confident; it is not a default to adopt for a different monitor. Shapes why `AlignedForecaster` carries no haircut and why adopting it is a ruling. |
| A | Niculescu-Mizil & Caruana (2005), "Predicting good probabilities with supervised learning", *ICML* | *"When the calibration set is small (less than about 200-1000 cases), Platt Scaling outperforms Isotonic Regression"*; for well-calibrated models *"calibration is not beneficial, and actually hurts performance when the the calibration sets are small"* | **The contrary leg for recalibration.** Validation chose three different haircuts in three worlds (0.5, 0.4, 1.0); a fitted shrink on 338 validation bars is the regime this paper warns about. |
| A | Bessec & Bouabdallah (2005), "What causes the forecasting failure of Markov-switching models? A Monte Carlo study", *SNDE* 9(2) | *"the gain in prediction remains small"*; *"the main source of error is due to the misclassification of future regimes"* | Replicates Dacco & Satchell's claim by simulation (their full text was not obtained: CITED AND NOT QUOTED). Agrees with our finding that the forecast, not the detection, is where value is lost. |
| PR | Ang & Bekaert (2002), "Regime switches in interest rates", *JBES* 20(2) — peer-reviewed, a single unreplicated study, so below A on this scale | abstract: *"Regime-switching models forecast better out-of-sample than single-regime models"*; body §5.2: *"One-regime models clearly outperform RS VAR's"* in some comparisons | **The contrary leg for Q3.** Positive evidence exists for rates, and the paper itself is mixed. We measure a gain only once the monitor answers the forecast's own question. Shapes, does not decide. |
| A | Cederburg, O'Doherty, Wang & Yan (2020), "On the performance of volatility-managed portfolios", *JFE* 138 | *"In the more comprehensive sample of 103 equity portfolios, the volatility-managed versions outperform in 53 cases, whereas the original versions outperform in 50 cases."* | The default `volatility-scaled` case is expected to tie, as the spec's `expected_by_evidence` says and addendum 477(d) measured under the cap. |
| A | Moreira & Muir (2017), "Volatility-managed portfolios", *J. Finance* 72 | *"the fact that we use the full sample to compute c does not impact our results"* | **The contrary leg for Q4.** True uncapped; under `min(1, ·)` a full-sample target changes which bars the cap binds on — look-ahead. Hence the causal target. Their monthly realised variance sets `VOL_LOOKBACK_BARS = 21`. |
| B | Harvey, Hoyle, Korgaonkar, Rattray, Sargaison & Van Hemert (2018), "The impact of volatility targeting", *JPM* 45 (Man Group/AHL sells volatility-targeted funds) | *"For other assets, such as bonds, currencies, and commodities, volatility scaling has a negligible effect on realized Sharpe ratios."* | Shapes the expectation (gains confined to risk assets; tail reduction everywhere). Their target is set ex post over the full sample — the same look-ahead. Not leaned on for any number. |
| B | Bailey & López de Prado (2014), "The Deflated Sharpe Ratio", *JPM* (both authors sell research and advisory services) | *"Failure to disclose the full extent of tests and their results in such a case would be highly misleading."* | Every haircut-grid point and the aligned design are counted looks (33 per world, stated in the artifact). The failed forecaster is recorded in place, not archived. |

Not read, carrying no weight: Murphy 1973/1988/1992, Brier 1950, Wilks,
Platt 1999 (PDF would not extract), Zadrozny & Elkan, Dacco & Satchell (primary
text), Kritzman et al. 2012, Maheu & McCurdy 2000 beyond its abstract (whose
*"both bear and bull markets have declining hazard functions"* agrees with
`regime_exit`'s age finding but is not leaned on). Liu, Tang & Zhou (2019,
*JPM*) is quoted from its abstract only — *"a typical application of
volatility-timing strategies to the stock market suffers from a look-ahead
bias"* — and shapes; it does not decide.

## Leg 2 — own measurement (our stores, 2026-10-07)

Derived from data: `artifacts/cross_asset_regime_calls.jsonl` +
`artifacts/cross_asset_panel.csv` (1,691 bars with outcomes), and the daily
series of 9 ETFs and 11 US stocks in `data/cache/`, labelled by
`regime_estimator.filtered_labels` (causal). 40/20/40 calendar split. Brier
skill against the state-conditional climatology (`HorizonClimatology`):

| world (held-out bars) | ruled default | 0.5 own base | raw monitor | ALIGNED (untuned) |
|---|---|---|---|---|
| cross-asset calls (677) | −8.7% | −36.5% | −35.0% | **+3.3%** |
| 9 ETFs (24,669) | −48.1% | −2.4% | −5.0% | **+1.4%** |
| 11 US stocks, untouched (39,522) | −53.4% | −1.1% | −1.2% (n.s.) | **+4.8%** |

Every cell except the one marked n.s. lies outside its paired block-bootstrap
95% interval. Against the POINT MASS the same climatology scores +35.5%,
+18.4% and +16.3% — that is where addendum 82's +17.6% came from; we reproduce
it in kind (+16.5%, own base, 9 ETFs). Monitor AUC on its fitted states is
0.57–0.81 in every world (the per-world table is in `regime_exit`'s first
block).

The forward recorder, exercised on the real call log: 1,018 of 1,696 calls
carry fields after the 40% fit; scored back, monitor AUC 0.79 over 798 calls
and the candidate +2.4% over 1,013 bars.

## Leg 3 — simulation

`scripts/mc_f11_regime_modules.py` (R-24 declaration conforming): the same
code path on two plants. RED — covariates shuffled among observations: AUC
0.51 / 0.42, no monitor-driven forecast beats the climatology (alarm raised).
GREEN — a three-state chain whose exit hazard is a logistic in one covariate:
AUC 0.83–0.91 and the aligned candidate +19.6% with its interval clear of zero.
Seed 7 and 11; byte-identical on re-run. The verdict string states
`plants_run: 2`.

## Break test — what the build had to survive, and what broke

1. **My own RED plant was mis-specified.** It first required every shuffled
   AUC inside 0.5 ± 0.06 and "failed to alarm" on 0.416 — an AUC BELOW chance,
   at n_neg = 59, where 0.06 is ~1.4 standard errors. The claim is one-sided;
   the bound is now 0.5 + 2 Hanley–McNeil SE per state. Recorded in the gate.
2. **A masked exit code.** A run piped through `sed` reported exit 0 after a
   crash (the CLAUDE.md 2026-09-22 trap). Every later run captured `$?` first.
3. **Reused holdout.** ALIGNED was designed AFTER the first two worlds' test
   slices were read. It was adopted as a candidate only after an untouched
   holdout — 11 US stocks chosen by a rule fixed in code before the run — met
   a criterion stated before the run (upper bound < 0). It did: +4.8%,
   [−0.0079, −0.0059].
4. **Look-ahead in the recorder.** The first recorder stamped its models known
   today; the parameter store refused every sweep bar (SELECTION LOOKAHEAD).
   It now follows the loop's own sweep convention (known at the fit's end).
5. **The refactor.** The gate was rewritten to measure the modules' own
   builder, climatology and candidate rather than private copies; 0
   differences across every variant in five worlds.
6. Checked and clean: hindsight labels (filtered/emitted labels only); small
   N per cell (RISK_OFF_TREND under 200 falls to its base rate, as designed);
   uncounted trials (33 looks per world, recorded); cost differences (a state
   forecast trades nothing); duplicated modules (`cell_prediction.brier` and
   `log_score` reused, not re-implemented).

## Reconciliation — code, vault, research

* **Code vs record.** The code was right that the monitor ranks; the record
  was wrong about the forecaster in BOTH directions — addendum 88 called it a
  failure on accuracy, addendum 82 a success on Brier, and each used a
  reference that could not see the other's point. Why: neither script was
  committed, so neither could be re-run against the other.
* **Vault vs code.** `06-reference/regime-components.md` says persistence is
  the baseline; for a distribution it is not, and the vault note carries no
  figure, so it is not wrong — it is incomplete. Left for the vault's owner;
  this note is the evidence.
* **Research vs record.** Gneiting & Raftery name climatology; addendum 82 used
  a point mass. The literature was not overturned — it was not consulted at
  the time.
* **Spec vs station.** The spec's low-N note is about the strategy's own
  conditioned cells; the code cited the M14 scenario N. A stale document AND a
  category error.

## Rulings — self-resolved under the 2026-10-01 delegation (addendum 477), each provisional until Hussain confirms

1. **w(regime) scaling, default `volatility-scaled` case:** w_t = min(1,
   target_t / sigma_t); sigma over the 21 bars strictly before t; target the
   median of every sigma strictly before t, none until 252 exist (full size
   until then).
2. **Base floor:** none (0). Chosen a priori.
3. **'Extreme' percentiles for the challenger:** 10th / 90th of the trailing,
   strictly-before-t distribution of the same sigma, pre-registered and
   counted once. The challenger remains refused by Phase 4's authorisation.

**Raised, NOT resolved — it re-opens a ratified ruling:** R-EST-9's basis does
not reproduce. Should `AlignedForecaster` (no haircut) replace the ruled
composition, and should the haircut be retired or re-fitted for it? That is
Hussain's.

## Stated limits

* The single-asset covariates are price-derived proxies; the monitor is shown
  to discriminate on those inputs only.
* Cross-asset test slice is 677 bars over one period (2024–2026).
* Addendum 82 used 23 instruments; the cache holds 10 of any plausible list,
  and BTC was excluded for lacking fit-slice history.
* **The panel this note's cross-asset leg joins on has NO PRODUCER in the tree** (found 2026-10-07 by the F32 session's Station 1): `artifacts/cross_asset_panel.csv` was committed as data, and `scripts/build_cross_asset_panel.py` writes a DIFFERENT panel (JSON, other column definitions). The measurement re-runs from the committed CSV; the CSV itself cannot be regenerated. Tracked under F32, not here.
* The recorder records; it is not RUNNING, because its loop is not (~~CL-125~~ CL-123).

**Agreement:** the three legs agree. The literature says skill is read against
climatology and that regime models lose their value in the forecast step; our
stores show the ruled forecaster losing to climatology in three worlds while
its monitor ranks well; the simulation shows the harness finds a planted
signal and refuses a shuffled one. They disagree only with the ledger's
addendum 82, and the reason is its reference forecast.
