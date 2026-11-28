"""The first fitted regime parameter set (R-EST-6), as deployed data.

Produced 2026-08-14 by `research/regime_fit.py` on the provenanced BTC daily
series, TRUSTED PREFIX ONLY (1237 of 1238 bars; the final bar had not closed
when the file was written — R-TB-4).

**THIS MODULE IS DATA, NOT A FIT.** It records what the fit produced so the
result is readable without statsmodels installed. Re-running the fit and
comparing against these figures is what
`tests/test_regime_fit.py::test_the_recorded_fit_reproduces` does when the
library IS present.
"""

from __future__ import annotations

from adaptive_apex.runtime.parameter_store import (
    BTC_ETH_EFFECTIVE_INSTRUMENTS_GAP,
    ParameterSet,
    ParameterStore,
    StateCountDiagnostic,
)

#: When the univariate fit was superseded by the multivariate one. Both
#: happened on 2026-08-14; this is the later moment, so the two intervals abut
#: without gap or overlap.
SUPERSEDED_AT = "2026-08-14T12:00:00+00:00"

#: When the univariate fit was superseded by the multivariate one. Both
#: happened on 2026-08-14; this is the later moment, so the two intervals abut
#: without gap or overlap.
SUPERSEDED_AT = "2026-08-14T12:00:00+00:00"

#: When the univariate fit was superseded by the multivariate one. Both
#: happened on 2026-08-14; this is the later moment, so the two intervals abut
#: without gap or overlap.
SUPERSEDED_AT = "2026-08-14T12:00:00+00:00"

#: When the univariate fit was superseded by the multivariate one. Both
#: happened on 2026-08-14; this is the later moment, so the two intervals abut
#: without gap or overlap.
SUPERSEDED_AT = "2026-08-14T12:00:00+00:00"

#: The fit's seed. Global-state seeded, because statsmodels' random start
#: search takes no generator argument (probed).
FIT_SEED = 20260814

#: The training window's last bar — the moment R-PS-1's DATA-lookahead
#: conjunct compares against. This is the last CLOSED daily bar consumed,
#: not the file's last line.
FIT_INPUT_SPAN_END = "2026-05-21T00:00:00+00:00"

#: 1236 log returns from 1237 closes. Above R-EST-5's floor of 250.
WINDOW_DEPTH_BARS = 1236

#: R-EST-3's outcome, per conjunct, with each value and verdict.
#:
#: **SELECTED: TWO.** Conjuncts 1 and 3 failed — BIC preferred two states, and
#: the three-state fit's weakest diagonal was 0.4885 (expected duration 2.0
#: bars). Failing any, take two.
BTC_DAILY_DIAGNOSTIC = StateCountDiagnostic(
    criteria=(
        ("information_criteria",
         {"aic": {"two": -5851.5347, "three": -5871.7142},
          "bic": {"two": -5820.8169, "three": -5810.2786},
          "hqic": {"two": -5839.9804, "three": -5848.6057},
          "three_state_converged": True,
          "note": "AIC and HQIC favoured three; BIC did not. R-EST-3 "
                  "requires ALL THREE, and BIC is the criterion that "
                  "penalises parameters most heavily — the disagreement is "
                  "the diagnostic working, not a tie to be broken."},
         False),
        ("state_occupancy",
         {"smoothed_mass": [0.09342, 0.31267, 0.59391],
          "min_mass": 0.09342, "threshold": 0.01,
          "measure": "mean smoothed marginal probability",
          "also_detects": "spurious convergence (mixing-proportion check)"},
         True),
        ("transition_persistence",
         {"diagonal": [0.7556, 0.4885, 0.6922],
          "min_diagonal": 0.4885, "threshold": 0.80,
          "expected_durations_bars": [4.1, 2.0, 3.2]},
         False),
        ("economic_separation",
         {"state_sds": [0.048404, 0.008028, 0.024627],
          "sd_ratio": 6.029, "threshold": 1.5,
          "state_means": [0.005968, 0.000135, 0.00109]},
         True),
    ),
    selected=2,
    detail={
        "two_state": {"llf": 2931.7674, "converged": True,
                      "smoothed_mass": [0.5904, 0.4096],
                      "diagonal": [0.7521, 0.6422],
                      "state_means": [0.000383, 0.002493],
                      "state_sds": [0.012625, 0.035168],
                      "annualised_vol_pct": [24.1, 67.2]},
        "seed_stability": {
            "seeds_tried": [20260814, 1, 42, 777, 2026],
            "log_likelihoods": [2931.7674] * 5,
            "finding": "identical llf at every seed, differing only by label "
                       "permutation — evidence the optimum is global for this "
                       "series rather than a spurious local maximum. Label "
                       "switching is present and is a known HMM "
                       "identification issue, not a defect."},
    },
)

#: **THE FIT'S OWN STATED GAPS.** These qualify every call these parameters
#: ever produce, and travel with them.
BTC_DAILY_STATED_GAPS = (
    BTC_ETH_EFFECTIVE_INSTRUMENTS_GAP,
    "THE SELECTED TWO-STATE MODEL WOULD ITSELF FAIL CONJUNCT 3. Its diagonals "
    "are 0.7521 and 0.6422 (expected durations 4.0 and 2.8 bars) against the "
    "0.80 floor proposed for the three-state test. R-EST-3 applies its "
    "conjuncts to the THREE-state candidate and specifies two as the fallback "
    "without a floor of its own, so this fit is admissible under the ruling "
    "as written — and the fallback is weakly persistent. Read the states as a "
    "VOLATILITY MIXTURE with mild stickiness rather than as a persistent "
    "regime process.",
    "SINGLE INSTRUMENT, SINGLE VENUE, SINGLE RESOLUTION. Fitted on BTC-USD "
    "daily bars from one exchange over 2023-01-01..2026-05-21. No "
    "out-of-sample period was held back — the whole trusted prefix was "
    "consumed — so nothing here is evidence of predictive skill, only of "
    "in-sample description.",
    "GAUSSIAN CONDITIONAL DENSITIES on daily crypto returns, which are "
    "fat-tailed. A two-component Gaussian mixture absorbs kurtosis as a "
    "'high-volatility state', and the low fitted persistence is consistent "
    "with that reading. Distinguishing the two would need a fat-tailed "
    "emission or a persistence-penalised specification, and neither is ruled.",
)

BTC_DAILY_REGIME_PARAMETERS = ParameterSet(
    family="regime_markov_switching",
    instance_id="btc-usd-1d-20260814",
    model_version="MS-AR0-SWITCHVAR-1",
    # ── R-PS-1's two times ──────────────────────────────────────────────
    recorded_at="2026-08-14T00:00:00+00:00",
    fit_input_span_end=FIT_INPUT_SPAN_END,
    # ── the deploy decision (a governance act, not an observation) ──────
    effective_from="2026-08-14T00:00:00+00:00",
    # SUPERSEDED the same day by the multivariate re-fit below. Closed, not
    # deleted: this set must stay resolvable at its own moment so a decision
    # taken under it can be read against the parameters that informed it —
    # `CostRegistry` retaining Kraken v1 with `effective_to` closed.
    effective_to=SUPERSEDED_AT,
    effective_from_decided_by="Hussain",
    effective_from_decision_basis=(
        "R-EST-6 ratified a fitted estimator; this is its first fit. "
        "Recorded as deployed from the date of the fit — the parameters "
        "cannot inform a decision earlier than they existed, and both of "
        "R-PS-1's conjuncts enforce that independently."),
    # ── the inference, recorded ─────────────────────────────────────────
    state_count_diagnostic=BTC_DAILY_DIAGNOSTIC,
    window_depth_bars=WINDOW_DEPTH_BARS,
    rng_seed=FIT_SEED,
    parameters={
        "k_regimes": 2,
        "trend": "c",
        "switching_variance": True,
        "observable": "log returns of daily close",
        "transition_diagonal": [0.7521, 0.6422],
        "state_means": [0.000383, 0.002493],
        "state_sds": [0.012625, 0.035168],
        "llf": 2931.7674,
        "search_reps": 50,
        "source_series": "BTCUSDT_BINANCE_1D",
        "bars_consumed": 1237,
        "bars_in_file": 1238,
    },
    stated_gaps=BTC_DAILY_STATED_GAPS,
)


# ══════════════════ THE MULTIVARIATE RE-FIT (R-EST-7/8/9, 2026-08-14) ═══════
#
# The univariate set above described a VOLATILITY MIXTURE, not regimes — its
# own stated gaps say so. R-EST-7 ruled the cause to be the OBSERVABLE, and
# this is the re-fit on the three-feature vector.
#
# **THE DIAGNOSTIC AND THE SANITY READ BOTH SUPPORT IT**, which is the
# condition for emitting at all.

#: R-EST-3's outcome on the new specification. **ALL FOUR CONJUNCTS PASS →
#: THREE STATES.** On the univariate fit, conjuncts 1 and 3 failed.
BTC_DAILY_MV_DIAGNOSTIC = StateCountDiagnostic(
    criteria=(
        ("information_criteria",
         {"aic": {"two": -8894.5496, "three": -9846.016},
          "bic": {"two": -8788.0644, "three": -9668.5406},
          "hqic": {"two": -8854.3992, "three": -9779.0986},
          "three_state_converged": True,
          "note": "ALL THREE favour three states decisively; the univariate "
                  "fit's BIC disagreement is gone. HQIC is COMPUTED as "
                  "2k*ln(ln n) - 2lnL — hmmlearn ships aic() and bic() as "
                  "methods and no HQIC."},
         True),
        ("state_occupancy",
         {"smoothed_mass": [0.30796, 0.32893, 0.36312],
          "min_mass": 0.30796, "threshold": 0.01,
          "measure": "mean smoothed marginal probability",
          "note": "near-balanced at 0.31/0.33/0.36 — 30x the threshold. No "
                  "near-empty state, so neither over-specification nor a "
                  "spurious maximum on THIS fit; see the restart finding."},
         True),
        ("transition_persistence",
         {"diagonal": [0.94378, 0.96653, 0.95674],
          "min_diagonal": 0.94378, "threshold": 0.80,
          "expected_durations_bars": [17.79, 29.87, 23.12],
          "note": "17.8-29.9 bars against the univariate fit's 2.0-4.1. This "
                  "is the largest single change and it is what makes these "
                  "states regimes rather than a mixture."},
         True),
        ("economic_separation",
         {"state_sds": [0.01722, 0.03138, 0.02347],
          "sd_ratio": 1.82262, "threshold": 1.5,
          "state_means": [-0.0006, -0.00197, 0.00508],
          "generalised_sd_ratio": 1.8069,
          "mahalanobis_separations": {"s0_s1": 2.766, "s0_s2": 1.772,
                                      "s1_s2": 3.808},
          "per_feature_sd_ratio": {"log_return": 1.823,
                                   "log_realized_vol": 1.105,
                                   "drawdown": 3.924},
          "note": "GATED on the return-feature sd ratio, where 1.5's basis "
                  "holds. The multivariate analogue — the generalised sd "
                  "ratio det(S)^(1/2d) — is REPORTED at 1.807 and agrees "
                  "closely, but is NOT gated: 1.5 was justified by position "
                  "size scaling as 1/volatility, a claim about the RETURN's "
                  "volatility rather than about a three-dimensional volume."},
         True),
    ),
    selected=3,
    detail={
        "restarts": {"n": 30, "base_seed": 20260814,
                     "winning_seed": 20260821,
                     "llf": 4958.008,
                     "llf_range_over_30": [4493.78, 4958.01],
                     "restarts_reaching_best": "4 of 30",
                     "finding": "THE THREE-STATE SURFACE IS GENUINELY "
                                "MULTI-MODAL. A single fit misses the best "
                                "optimum about 87% of the time. Best-of-30 is "
                                "a measured mitigation, not a precaution."},
        "two_state": {"llf": 4468.2748, "diagonal": [0.975, 0.9818],
                      "durations_bars": [40.1, 55.1],
                      "annualised_vol_pct": [53.0, 34.9],
                      "mean_daily_return_pct": [-0.0203, 0.1965],
                      "note": "the two-state fallback now clears MIN_DIAGONAL "
                              "0.80 easily (0.975/0.982) — evidence for the "
                              "HELD ruling on a fallback persistence floor, "
                              "which the univariate fit could not supply "
                              "because it failed at 0.75/0.64."},
    },
)

#: The states, named from their parameters alone. See the ledger's sanity read.
BTC_DAILY_MV_STATE_READING = (
    "s0 CHOP — 32.7% annualised vol, -0.06%/day, -8.1% mean drawdown, "
    "17.8-bar expected duration. Quiet consolidation.",
    "s1 STRESS — 52.6% annualised vol, -0.20%/day, -17.5% mean drawdown, "
    "29.9-bar duration. THE HIGHEST VOLATILITY, THE WORST RETURN AND THE "
    "DEEPEST DRAWDOWN TOGETHER — the univariate fit's pathology inverted.",
    "s2 BULL — 42.1% annualised vol, +0.51%/day, -1.6% mean drawdown, "
    "23.1-bar duration. Elevated volatility with strong positive returns near "
    "the highs, which is what a crypto bull market is.",
)

BTC_DAILY_MV_STATED_GAPS = (
    BTC_ETH_EFFECTIVE_INSTRUMENTS_GAP,
    "MULTI-MODAL LIKELIHOOD SURFACE. Across 30 restarts the three-state "
    "log-likelihood ranged 4493.78..4958.01 and only 4 of 30 reached the best "
    "optimum. The fit is reproducible from the recorded base seed and restart "
    "count, but it is NOT robust to an arbitrary single seed: any comparison "
    "against these parameters must use both recorded figures, and a refit "
    "that changes either will land somewhere else.",
    "SINGLE INSTRUMENT, SINGLE VENUE, SINGLE RESOLUTION, NO HOLDOUT. BTC-USD "
    "daily bars from one exchange, 2023-01-01..2026-05-21, the whole trusted "
    "prefix consumed. Nothing here is evidence of predictive skill — only of "
    "in-sample description, and a persistent in-sample description is still "
    "in-sample.",
    "GAUSSIAN EMISSIONS ON THREE FEATURES, one of which (drawdown) is bounded "
    "in (-1, 0] and therefore cannot be Gaussian. The fit is a working "
    "approximation, not a claim about the true density; a truncated or "
    "transformed emission is unruled.",
    "THE DIAGNOSTIC MEASURES A DIFFERENT QUANTITY FROM THE DEPLOYED DETECTOR. "
    "Conjunct 2 uses SMOOTHED mass, per the resolution of its cited-1% "
    "ambiguity, while the runtime filter emits FILTERED probabilities. A "
    "state can be well-occupied in smoothed terms and rarely dominant in "
    "filtered ones.",
)

BTC_DAILY_MV_PARAMETERS = ParameterSet(
    family="regime_markov_switching",
    instance_id="btc-usd-1d-mv-20260814",
    model_version="HMM-GAUSSIAN-FULL-3STATE-1",
    recorded_at=SUPERSEDED_AT,
    fit_input_span_end=FIT_INPUT_SPAN_END,
    effective_from=SUPERSEDED_AT,
    effective_from_decided_by="Hussain",
    effective_from_decision_basis=(
        "R-EST-7/8/9 ruled the re-specification; the diagnostic selected "
        "three states on all four conjuncts and the sanity read found "
        "persistent, economically readable states. Deployed from the moment "
        "of the re-fit, superseding the univariate set of the same day."),
    state_count_diagnostic=BTC_DAILY_MV_DIAGNOSTIC,
    window_depth_bars=1177,
    rng_seed=20260814,
    supersedes="regime_markov_switching@btc-usd-1d-20260814",
    parameters={
        "k_regimes": 3,
        "covariance_type": "full",
        "observable": "log_return, log_realized_vol(20), drawdown(60)",
        "feature_warmup_bars": 60,
        "n_restarts": 30,
        "winning_seed": 20260821,
        "llf": 4958.008,
        "startprob": [0.0, 1.0, 0.0],
        "transmat": [[0.94377717, 0.01989222, 0.03633061], [0.0196544, 0.96652637, 0.01381923], [0.03210813, 0.01114947, 0.9567424]],
        "means": [[-0.00060006, -4.06622804, -0.08082588], [-0.0019692, -3.59310724, -0.17535658], [0.00507591, -3.81574904, -0.01588884]],
        "covars": [[[0.0002965156, 0.0002269189, 0.0001416897], [0.0002269189, 0.0745783667, -0.0004771094], [0.0001416897, -0.0004771094, 0.0007658362]], [[0.0009850134, 0.000747258, 0.0004213232], [0.000747258, 0.0729552117, 0.0004224117], [0.0004213232, 0.0004224117, 0.0045519839]], [[0.000551039, 0.000496359, 0.0002422257], [0.000496359, 0.0891578959, -0.0005078161], [0.0002422257, -0.0005078161, 0.0002956186]]],
        "source_series": "BTCUSDT_BINANCE_1D",
        "bars_consumed": 1237,
        "state_reading": BTC_DAILY_MV_STATE_READING,
    },
    stated_gaps=BTC_DAILY_MV_STATED_GAPS,
)


def default_store() -> ParameterStore:
    """The fits that exist, in supersession order.

    BOTH are registered. The univariate set is SUPERSEDED, not deleted: it
    must stay resolvable at its own moment so a decision taken under it can be
    read against the parameters that informed it.
    """
    return ParameterStore([BTC_DAILY_REGIME_PARAMETERS,
                           BTC_DAILY_MV_PARAMETERS])
