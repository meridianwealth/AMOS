r"""A label-shuffle NEGATIVE CONTROL for a scoring harness — judged against the CLOSED-FORM null over many
shuffles, never against one shuffle and never against a null the harness under test drew itself (CL-136).

THE DEFECT IT REPAIRS. `scripts/mc_decay_predictors.py`'s `shuffle-truth` plant shuffled the truth labels
ONCE and called the harness broken when the largest of seven AUCs sat 0.12 or more from 0.5. Measured on its
own store (2026-10-08, 10,000 shuffles): a CORRECT harness clears that bar 30.4-30.7% of the time, so its
verdict was a property of the one shuffle drawn. Addendum 510 then read that single draw inferentially ("the
best predictor's 0.63 is 0.05 beyond what a shuffle produces"); under the right null it is not (below).

WHY NOT THE ROW'S FIRST REMEDY. A calibrated bar on ONE shuffle (the null's 99% quantile of the largest
deviation) was break-tested on the real store's values, 2026-10-08: it holds its false-alarm rate and is
BLIND to the fault the plant exists for. A harness that skips the shuffle returns the TRUE AUCs, whose
largest deviation (0.134) sits below the calibrated bar (0.204), so it reads 0% on that fault, 0% on a 10% or
30% label leak and 0% on a tie-counting bug. Calibrating the bar from the harness's OWN shuffles is worse in
kind: a harness with a broken AUC builds a broken null and passes itself (tie bug: 0%).

WHAT THIS DOES INSTEAD. The plant draws K permutations ITSELF, hands each to the harness, and tests the
harness's K AUCs against what the Mann-Whitney statistic must do under a random labelling whatever the data:
per distinct predictor, mean exactly 1/2 and the tie-corrected variance (standardised at each shuffle's own
positive count, mean 0 is the LEAK test and variance 1 the RANDOMNESS test: a skipped or stale shuffle has
variance 0, a subsampled AUC too much); per pair, a correlation equal to the Pearson correlation of their
MIDRANKS (the JOINT test: a harness scoring each predictor against a different labelling keeps every
marginal moment and breaks this). Bonferroni at a family-wise ALPHA_FW across all of them. The oracle is the
statistic's own algebra, so a broken AUC function cannot calibrate itself away.

    Lehmann, Nonparametrics (1975/2006) eq. 1.35, generalised to ties — quoted from Scholz, arXiv
        2308.05873 eq. (1) (A for the formula; CITED AND NOT QUOTED for Lehmann himself):
        Var U = n1 n0 / 12 * [(N + 1) - sum(t^3 - t) / (N (N - 1))], AUC = U / (n1 n0); confirmed by full
        enumeration on a tied example (research note).
    Phipson & Smyth 2010 (A): a permutation p-value is (b + 1)/(m + 1), never b/m.
    Hemerik & Goeman 2018 (A): random permutations give an exact test when the identity is counted and the
        permutations are drawn from a GROUP under which the data are invariant under the null.
    Westfall & Young 1993 via Dudoit, Shaffer & Boldrick 2003 (A): the single-step max-T adjusted p-value;
        item 5 there, and Ge, Dudoit & Speed 2003, require identically distributed statistics — hence the
        standardised max-T below.
    Gandy 2009 (A): a Monte Carlo decision at fixed K is itself random near its threshold; the readings
        carry each test's |t| beside the critical value so the margin is visible.
    research/R-CL136-shuffle-plant-bar.md carries the quotes, the grades and the sources arguing the other way.

MEASURED on `data/plants/decay_predictors_cl134_20261008.jsonl` (80 good cells, six distinct predictors),
`scripts/mc_cl136_shuffle_plant.py` the gate (I2, I3): false GREEN on a correct harness 7 of 5,000 seeds
over two independent streams (0.14%; P(>= 7) ~ 0.24 at the design 0.1%), the joint test never; the standardised AUCs'
kurtosis 2.93-2.97, so the normal-theory variance test errs safe. Detection: a skipped shuffle, a stale
permutation, a tie-counting AUC, a half-sample AUC and a misaligned labelling on every seed; a label leak of
10% of cells on every seed from K 1000, of 5% about half the time at K 2000, of 2% not at all.

WHAT IT CANNOT SEE, stated (Lipsitch et al. 2010: a negative control is "a sensitive, but blunt, tool"):
  * truth leaking into the PREDICTORS (Kapoor & Narayanan 2023, L2/L3.1). The shuffle reaches only the
    scoring path; a predictor built from the truth is scored against shuffled labels and reads null. The
    decay gate guards it structurally — every predictor is computed by `run_plants`, which never opens the
    truth — not through this control.
  * a leak is detected IN PROPORTION TO THE TRUE SIGNAL it leaks: where the true AUCs are 0.5 there is nothing
    to leak and the mean test is blind by construction; the variance and joint tests are not.
  * a fault that keeps the first two moments and the pairwise correlations and distorts only the SHAPE of
    the null (no instance found; none planted).
  * whether the cells of the INFERENTIAL question are exchangeable (Kapoor & Narayanan L3.2). A label
    shuffle makes them exchangeable by construction, so this control passes whatever the dependence; the
    permutation behind `max_t_pvalues` must carry that argument itself.
  * a harness that ignores the plant's permutation and draws its own valid one is correct in distribution;
    `count_mismatch` catches it by the positive count the plant expects, not by the moments.

NOT A DUPLICATE. `screen_core.calibrated_p` resamples a RETURN SERIES for one statistic; uu_finder's
Westfall-Young min-p is inline over its own battery. Neither permutes labels nor checks a harness against a
closed form. Nothing here reads the clock; every draw is the caller's seeded generator.
"""
from __future__ import annotations

import math
from typing import Dict, List, Optional, Sequence

import numpy as np
from scipy.stats import norm, rankdata

#: Family-wise false-alarm rate of the control on a CORRECT harness. CHOSEN A PRIORI: a harness check that
#: cries wolf once in a thousand runs is one nobody learns to ignore; MEASURED at 0.03% at K 2000 (module
#: docstring), so the Bonferroni split is conservative on these correlated predictors.
ALPHA_FW = 0.001

#: Shuffles per control. CHOSEN A PRIORI and MEASURED: the smallest of 100/250/500/1000/2000 at which a 10%
#: label leak is caught on every one of 100 seeds of the decay store (1000 did; 2000 adds the 5% leak at
#: about half). MEASURED cost through the decay gate's real score path: ~2.5 ms a call on an idle machine
#: (1,001 calls in 2.47 s), so ~5 s a pass; 12 ms a call was read once under a concurrent suite.
DEFAULT_SHUFFLES = 2000

#: Below this the moment tests have no power worth the name (a 10% leak: 0 of 100 at K 100) and a reader
#: would mistake a quiet control for a passed one. CHOSEN A PRIORI from the same measurement.
MIN_SHUFFLES = 500


class ControlRefused(ValueError):
    """The control was asked something it cannot answer honestly."""


def midrank_auc(scores: Sequence[float], positive: Sequence[bool]) -> Optional[float]:
    """P(score of a positive > score of a negative) + 1/2 P(tie), by midranks; None with an empty class."""
    s = np.asarray(scores, float); y = np.asarray(positive, bool)
    n1 = int(y.sum()); n0 = len(y) - n1
    if n1 == 0 or n0 == 0:
        return None
    r = rankdata(s)
    return float((r[y].sum() - n1 * (n1 + 1) / 2.0) / (n1 * n0))


def mw_null_sd(values: Sequence[float], n_pos: int) -> float:
    """The sd of the AUC under a uniformly random labelling with `n_pos` positives, ties corrected."""
    v = np.asarray(values, float); n = len(v); n1 = int(n_pos); n0 = n - n1
    if n1 <= 0 or n0 <= 0 or n < 2:
        raise ControlRefused(f"no null for {n1} positives among {n}")
    _, t = np.unique(v, return_counts=True)
    var_u = n1 * n0 / 12.0 * ((n + 1) - float((t ** 3 - t).sum()) / (n * (n - 1)))
    if var_u <= 0:
        raise ControlRefused("every value is tied: the AUC is 1/2 under any labelling")
    return math.sqrt(var_u) / (n1 * n0)


def distinct_groups(values: np.ndarray, names: Sequence[str]) -> List[List[str]]:
    """Predictors whose RANKS are identical give identical AUCs under every labelling: one test, not two.
    (The decay plants' dev Sharpe and its t-statistic are such a pair — n_dev is constant across plants.)"""
    m = np.asarray(values, float)
    ranks = [rankdata(m[:, j]) for j in range(m.shape[1])]
    groups: List[List[int]] = []
    for j in range(m.shape[1]):
        for g in groups:
            if np.array_equal(ranks[g[0]], ranks[j]):
                g.append(j); break
        else:
            groups.append([j])
    return [[names[j] for j in g] for g in groups]


def null_conformance(aucs: Dict[str, Sequence[Optional[float]]], n_pos: Sequence[int],
                     values: Dict[str, Sequence[float]], *, alpha_fw: float = ALPHA_FW,
                     expected_n_pos: Optional[Sequence[int]] = None) -> dict:
    """Judge a harness's shuffled-label AUCs against the closed-form permutation null.

    aucs[name]      — the HARNESS's AUC for that predictor on each of K shuffles (None refuses).
    n_pos           — the positive count of each shuffle as the PLANT drew it (not as the harness says).
    values[name]    — the cells' scores, the same population the harness ranked, in any order.
    expected_n_pos  — optional: the positive count the HARNESS reports per shuffle; any disagreement with
                      `n_pos` means it did not score the labelling it was handed.

    Three closed-form tests, Bonferroni at `alpha_fw` across all of them:
      per distinct predictor, standardised by the tie-corrected sd at each shuffle's own n1 —
        LEAK        mean 0 (the null mean of the AUC is exactly 1/2);
        RANDOMNESS  variance 1 (a skipped or stale shuffle has 0, a subsampled AUC too much);
      per pair of distinct predictors —
        JOINT       correlation equal to the Pearson correlation of their MIDRANKS. Both rank sums are
                    sums over ONE sample drawn without replacement, so Cov(S_a, S_b) =
                    n1 n0 / (N (N - 1)) * sum (r_a - mean)(r_b - mean) whatever n1; a harness scoring
                    each predictor against a different labelling keeps every marginal moment and breaks
                    this. Fisher's z, sqrt(K - 3).

    Returns the readings and `verdict`: RED (consistent with the null; the plant is caught) or GREEN (FIX
    THE HARNESS), with `shuffles` and `tests` saying how much actually ran.
    """
    names = list(values)
    k = len(n_pos)
    if k < MIN_SHUFFLES:
        raise ControlRefused(f"{k} shuffles: below MIN_SHUFFLES {MIN_SHUFFLES}, a quiet control would read as a pass")
    vm = np.column_stack([np.asarray(values[nm], float) for nm in names])
    groups = distinct_groups(vm, names)
    reps = [g[0] for g in groups]
    pairs = [(reps[i], reps[j]) for i in range(len(reps)) for j in range(i + 1, len(reps))]
    n_tests = 2 * len(groups) + len(pairs)
    zc = float(norm.isf(alpha_fw / (2 * n_tests)))
    npos = np.asarray(n_pos, int)
    mismatch = 0
    if expected_n_pos is not None:
        mismatch = int((np.asarray(expected_n_pos, int) != npos).sum())
    out = {"shuffles": k, "alpha_fw": alpha_fw, "critical_z": zc, "tests": n_tests,
           "count_mismatch": mismatch, "groups": {}, "pairs": {}}
    green = mismatch > 0
    sd_cache: Dict[tuple, float] = {}
    Z: Dict[str, np.ndarray] = {}
    for g in groups:
        rep = g[0]
        a = aucs[rep]
        if len(a) != k or any(x is None for x in a):
            raise ControlRefused(f"{rep}: {len(a)} AUCs for {k} shuffles, or an AUC the harness could not compute")
        sd = np.array([sd_cache.setdefault((rep, int(n)), mw_null_sd(values[rep], int(n))) for n in npos])
        z = (np.asarray(a, float) - 0.5) / sd
        Z[rep] = z
        mean_z = float(z.mean()); var_z = float(z.var(ddof=1))
        t_mean = abs(mean_z) * math.sqrt(k)
        t_var = abs(var_z - 1.0) / math.sqrt(2.0 / (k - 1))
        flag = bool(t_mean > zc or t_var > zc)
        green = green or flag
        out["groups"][" = ".join(g)] = {"mean_z": mean_z, "var_z": var_z, "t_mean": t_mean, "t_var": t_var,
                                        "mean_auc": float(np.mean(a)), "flag": flag}
    clip = 1 - 1e-12
    for a_, b_ in pairs:
        rho = float(np.corrcoef(rankdata(values[a_]), rankdata(values[b_]))[0, 1])
        za, zb = Z[a_], Z[b_]
        # a constant series has no correlation to show; its own variance test has already flagged it
        r = float(np.corrcoef(za, zb)[0, 1]) if za.std() > 0 and zb.std() > 0 else 0.0
        t = abs(math.atanh(max(-clip, min(clip, r))) - math.atanh(max(-clip, min(clip, rho)))) * math.sqrt(k - 3)
        flag = bool(t > zc)
        green = green or flag
        out["pairs"][f"{a_} ~ {b_}"] = {"expected_r": rho, "r": r, "t": t, "flag": flag}
    out["verdict"] = "GREEN" if green else "RED"
    return out


def max_t_pvalues(true_aucs: Dict[str, float], null_aucs: Dict[str, Sequence[float]], *,
                  true_sd: Optional[Dict[str, float]] = None,
                  null_sd: Optional[Dict[str, Sequence[float]]] = None) -> dict:
    """Per-predictor two-sided permutation p-values of the TRUE AUCs, raw and single-step max-T adjusted,
    both (b + 1)/(m + 1).

    The statistic is |AUC - 1/2| divided by the AUC's null sd (`true_sd` for the observed labelling,
    `null_sd` per draw) — Dudoit, Shaffer & Boldrick 2003 warn that max-T over statistics that are not
    identically distributed gives "unbalanced adjustments", and predictors with ties have a smaller sd.
    Omit both to use the raw deviation.

    `null_aucs` must come from permutations that FORM A GROUP and respect the test's exchangeability
    (Hemerik & Goeman 2018). Where labels attach to a CLUSTER (a symbol carrying several cells), permute
    the clusters' labels, never the cells' — a cell-level permutation treats correlated cells as
    independent and is anti-conservative (`scripts/mc_cl136_shuffle_plant.py`, I6)."""
    names = list(true_aucs)
    if (true_sd is None) != (null_sd is None):
        raise ControlRefused("standardise both the observed and the null statistics, or neither")
    cols = []
    for nm in names:
        d = np.abs(np.asarray(null_aucs[nm], float) - 0.5)
        cols.append(d / np.asarray(null_sd[nm], float) if null_sd is not None else d)
    D = np.column_stack(cols)
    m = D.shape[0]
    mx = D.max(1)
    out = {"draws": m, "standardised": null_sd is not None, "null_q95_of_max": float(np.quantile(mx, 0.95)),
           "predictors": {}}
    for j, nm in enumerate(names):
        t = abs(float(true_aucs[nm]) - 0.5)
        if true_sd is not None:
            t /= float(true_sd[nm])
        t -= 1e-12
        out["predictors"][nm] = {"auc": float(true_aucs[nm]), "statistic": t + 1e-12,
                                 "p_raw": float((1 + (D[:, j] >= t).sum()) / (m + 1)),
                                 "p_max_t": float((1 + (mx >= t).sum()) / (m + 1))}
    return out
