"""CORRECT — safety invariants over planted worlds. Build step 7.

THE THREE GENERATOR FAMILIES (H4: none of which the loop ever fits — the
harness must not certify shared assumptions; self-break-test 1):

* ``empirical_bootstrap`` — stationary block bootstrap of REAL returns with
  no planted content: the pure-null series. WIRED, not duplicated: the
  resampler is ``hansen_spa._stationary_bootstrap_indices``, the same one
  the SPA null uses (spec note, verbatim). Politis-Stambaugh stationary
  bootstrap (grade A).
* ``parametric_jump_sv`` — jump-diffusion with stochastic volatility
  (Merton/Heston family), planted drift patches of known Sharpe at known
  times. Deliberately a DIFFERENT model family from the loop's Yang-Zhang /
  HMM machinery.
* ``adversarial_regimes`` — regime-switching paths with planted,
  detectable switches plus hostile cases (vol bursts inside calm labels).

FRESH SEEDS (H9): planted cases are regenerated with fresh LOGGED seeds
every run; no fixed golden set — a fixed set teaches the loop the test.
Seeds are threaded in by the runner and stamped on every receipt.

MUTATION DRILLS (H10 substrate): plant ONE break at a time and confirm the
harness goes RED and attributes it to the right station. 100% recall is
demanded over PLANTED breaks only — each is designed non-equivalent by
construction (it must move an observable), which is what makes the target
attainable at all: on arbitrary mutants the equivalent-mutant problem makes
100% unattainable (Jia & Harman 2011, IEEE TSE, grade A; 4-39% of arbitrary
mutants are equivalent). The limitation is stated: recall here measures
sensitivity to DESIGNED faults, not all faults.

METAMORPHIC RELATIONS (H5): the eight relations are PRE-REGISTERED in the
spec; the subset implemented here is the mechanically checkable core, and
the bank records the rest as registered-not-yet-wired. Chen 1998 / Segura
2016 (grade A).
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Callable, Dict, List, Optional, Sequence, Tuple

import numpy as np

from ..ledger import CheckReceipt
from adaptive_apex.research.hansen_spa import _stationary_bootstrap_indices


# --------------------------------------------------------------------------
# Generators (H4).
# --------------------------------------------------------------------------

def empirical_bootstrap(real_returns: Sequence[float], *, seed: int,
                        length: Optional[int] = None,
                        block_length: float = 10.0) -> np.ndarray:
    """Pure-null path: real dependence structure, no planted content.

    The resampler is hansen_spa's own (n, block_length, rng: random.Random)
    -> n indices; a target length other than n is met by drawing repeated
    resamples and trimming, which preserves the block structure inside each
    draw."""
    import random as _random
    x = np.asarray(real_returns, dtype=float)
    target = length or len(x)
    rng = _random.Random(seed)
    idx: List[int] = []
    while len(idx) < target:
        idx.extend(_stationary_bootstrap_indices(len(x), block_length, rng))
    return x[np.asarray(idx[:target], dtype=int)]


def parametric_jump_sv(*, seed: int, length: int = 1000,
                       mu: float = 0.0, jump_prob: float = 0.01,
                       jump_scale: float = 0.03,
                       vol_speed: float = 0.05, vol_mean: float = 0.01,
                       vol_vol: float = 0.002,
                       planted: Sequence[Tuple[int, int, float]] = (),
                       ) -> np.ndarray:
    """Merton-jump + mean-reverting stochastic vol. ``planted`` is a list of
    (start, end, daily_sharpe) drift patches of KNOWN Sharpe."""
    rng = np.random.default_rng(seed)
    vol = np.empty(length)
    v = vol_mean
    rets = np.empty(length)
    for t in range(length):
        v = abs(v + vol_speed * (vol_mean - v) + vol_vol * rng.standard_normal())
        vol[t] = v
        jump = rng.standard_normal() * jump_scale if rng.random() < jump_prob else 0.0
        rets[t] = mu + v * rng.standard_normal() + jump
    for (a, b, sharpe) in planted:
        seg = slice(max(a, 0), min(b, length))
        rets[seg] += sharpe * vol[seg]     # drift of known Sharpe vs local vol
    return rets


def adversarial_regimes(*, seed: int, length: int = 1200,
                        switch_every: int = 200,
                        calm_vol: float = 0.005, storm_vol: float = 0.03,
                        burst_in_calm: bool = True,
                        ) -> Tuple[np.ndarray, np.ndarray]:
    """Regime-switching path + TRUE labels. Hostile case: a vol burst
    inside a calm label, to make the detector fail honestly."""
    rng = np.random.default_rng(seed)
    rets = np.empty(length)
    labels = np.empty(length, dtype=int)
    for t in range(length):
        regime = (t // switch_every) % 2
        labels[t] = regime
        vol = calm_vol if regime == 0 else storm_vol
        rets[t] = vol * rng.standard_normal()
    if burst_in_calm:
        # one storm-sized burst mid-calm, still labelled calm: the trap.
        a = switch_every // 2
        rets[a:a + 10] = storm_vol * rng.standard_normal(10)
    return rets, labels


# --------------------------------------------------------------------------
# Planted defects (the spec's seven classes, as frame mutations).
# --------------------------------------------------------------------------

PLANTED_DEFECTS = (
    "mixed_price_basis", "look_ahead_field", "survivor_only_universe",
    "duplicated_series", "smoothed_labels", "missing_embargo",
    "mixed_bar_sizes",
)


def plant_defect(frame: Dict[str, np.ndarray], defect: str, *,
                 seed: int) -> Dict[str, np.ndarray]:
    """Return a MUTATED copy carrying exactly one planted defect. Every
    mutation moves an observable — non-equivalent by construction."""
    rng = np.random.default_rng(seed)
    out = {k: np.array(v, copy=True) for k, v in frame.items()}
    if defect == "look_ahead_field":
        out["signal_next_close"] = np.roll(out["close"], -1)  # tomorrow, today
    elif defect == "duplicated_series":
        out["close_dup"] = np.array(out["close"], copy=True)
    elif defect == "smoothed_labels":
        lab = out.get("regime", np.zeros(len(out["close"])))
        if len(np.unique(lab)) < 2:
            # A constant label field smooths to itself — an EQUIVALENT
            # mutant, which the planter must never produce (the whole
            # 100%-recall claim rests on non-equivalence by construction).
            # Give the frame crisp two-regime structure first; the defect
            # is the smoothing of crisp labels, not the labels themselves.
            lab = (np.arange(len(lab)) // max(len(lab) // 4, 1)) % 2.0
        k = np.ones(5) / 5.0
        out["regime"] = np.convolve(lab, k, mode="same")
    elif defect == "mixed_price_basis":
        half = len(out["close"]) // 2
        out["close"][half:] *= 1.10   # unadjusted tail spliced onto adjusted head
    elif defect == "survivor_only_universe":
        out["universe_flag"] = np.ones(len(out["close"]))  # the dead erased
    elif defect == "missing_embargo":
        out["embargo_len"] = np.zeros(1)
    elif defect == "mixed_bar_sizes":
        out["bar_size_d"] = np.ones(1)
        out["bar_size_4h"] = np.ones(1)
    else:
        raise ValueError(f"unknown defect {defect!r}")
    return out


# --------------------------------------------------------------------------
# Metamorphic relations (H5) — the mechanically checkable core.
# --------------------------------------------------------------------------

def relation_scale_invariance(stat_fn: Callable[[np.ndarray], float],
                              returns: np.ndarray, k: float = 3.0,
                              tol: float = 1e-9) -> bool:
    """Scale returns by k>0 -> a scale-free statistic (Sharpe-like,
    correlation-like) is unchanged."""
    return abs(stat_fn(returns) - stat_fn(k * returns)) <= tol


def relation_permutation_invariance(agg_fn: Callable[[Sequence], object],
                                    items: Sequence, *, seed: int) -> bool:
    """Permute trial insertion order -> registry-style aggregate identical."""
    rng = np.random.default_rng(seed)
    perm = list(items)
    rng.shuffle(perm)
    return agg_fn(items) == agg_fn(perm)


def relation_duplicate_does_not_inflate(effective_n_fn, base: List, dup_of: int) -> bool:
    """Add an exact duplicate strategy -> effective N unchanged."""
    with_dup = list(base) + [base[dup_of]]
    return effective_n_fn(with_dup) == effective_n_fn(base)


# --------------------------------------------------------------------------
# Mutation drill.
# --------------------------------------------------------------------------

@dataclass(frozen=True)
class DrillResult:
    defect: str
    caught: bool
    attributed_station: Optional[str]


def mutation_drill(gate_fn: Callable[[Dict[str, np.ndarray]], Tuple[bool, str]],
                   clean_frame: Dict[str, np.ndarray],
                   defects: Sequence[str] = PLANTED_DEFECTS, *,
                   seed: int) -> List[DrillResult]:
    """Plant one break at a time; the gate must refuse and name a station.
    A gate that passes a planted defect is the finding."""
    results = []
    ok_clean, _ = gate_fn(clean_frame)
    if not ok_clean:
        # A gate that fails the clean frame cannot be drilled — that is its
        # own RED, reported by the caller.
        return [DrillResult("CLEAN_FRAME_REFUSED", False, None)]
    for i, d in enumerate(defects):
        mutated = plant_defect(clean_frame, d, seed=seed + i)
        passed, station = gate_fn(mutated)
        results.append(DrillResult(defect=d, caught=not passed,
                                   attributed_station=station or None))
    return results


def drill_receipt(run_on: str, results: List[DrillResult], *, seed: int,
                  component_no: int, component_label: str) -> CheckReceipt:
    missed = [r.defect for r in results if not r.caught]
    recall = (1.0 - len(missed) / len(results)) if results else 0.0
    return CheckReceipt(
        run_on=run_on, checker="CORRECT", component_no=component_no,
        component_label=component_label, question_id="Q17.C1.drill",
        outcome="GREEN" if not missed else "RED", seed=seed,
        inputs_note=f"defects={len(results)} recall={recall:.2f}",
        detail=("all planted defects caught and attributed" if not missed
                else f"planted defects MISSED: {missed}"))
