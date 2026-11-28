"""Crowding v2 — Lou-Polk comomentum on RESIDUAL returns, benchmark-netted,
gated by planted worlds. Ratified by Hussain 2026-09-02 (fabric ledger
addendum 178); supersedes the raw-return v1 whose live tick read sector
membership as crowding.

WHY v1 WAS BLIND, IN ONE LINE (the ratified instruction's own finding):
comomentum is DEFINED on abnormal returns — on raw returns it reads
0.47-0.71 in EVERY planted world, crowded or not.

THE RATIFIED DESIGN, STEP BY STEP (each step proven necessary by a
planted world in the instruction's table):
1. **Rolling-beta residualisation** — weekly returns regressed on the
   market factor and the segment/industry factor over rolling 12-month
   (52-week) windows, Lewellen-Nagel style as Lou-Polk. Fixed betas fail
   world E (a loading jump reads as crowding, 0.24 vs 0.00).
2. **Unit = edge family WITHIN a patch**, measured on the instruments the
   family currently SELECTS (from the trial registry), not the patch.
3. **Comomentum = mean pairwise residual correlation among the selected
   set (trailing 52 weeks) MINUS the same over the family's NON-selected
   instruments in the same patch** — the neutral benchmark. Without it an
   unmodelled common factor reads as crowding (world F: 0.34 vs -0.01).
4. **Signal = quintile of the current value against the family-patch's
   OWN history** (Lou-Polk's quintiles). A SLOW tilt: applied to
   attention and spawn priors at boundaries, never tick to tick —
   Lou-Polk's effect appears in years one and two.
5. **Hygiene**: thin/penny/unvetted-volume instruments excluded before
   measuring.
6. **Index entry = (1 - clipped quintile score), exponent 1** as the
   declared prior (P-R13 clarification); the router learns the exponent
   from stage 4. Grade E, ledgered.

SWITCH-ON IS GATED: the planted harness (crowding_harness.py, zero KC4)
must pass — every no-crowding world inside its noise band — and the gate
record must exist before any index consumes this term. Reference bands
(60 seeds): A 0.00+-0.02 · B 0.26+-0.05 · C 0.00+-0.02 · D 0.26+-0.05 ·
E 0.00+-0.02 · F -0.01+-0.04. The named reference sim
(/home/claude/crowdsim.py) is absent from this machine, so REPRODUCING
those bands from the written spec IS the equivalence check.

DETERMINISM: pure numpy functions of supplied arrays; no clock, no
unseeded randomness anywhere (the harness threads seeds).
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Mapping, Optional, Sequence, Tuple

import numpy as np

#: Rolling regression window, weeks — 12 months, Lewellen-Nagel as
#: Lou-Polk (ratified step 1).
BETA_WINDOW = 52
#: Trailing measurement window for the pairwise correlation, weeks
#: (ratified step 3).
COMOMENTUM_WINDOW = 52
#: Minimum instruments on each side of the benchmark subtraction —
#: a pair is not a crowd (carried over from v1, a priori).
MIN_MEMBERS = 3
#: Hygiene floors (ratified step 5) — a priori, grade E: below either,
#: an instrument is excluded before measurement.
MIN_PRICE = 1.0
MIN_MEDIAN_DOLLAR_VOLUME = 1e5


class CrowdingMisuse(Exception):
    pass


def rolling_residuals(returns: np.ndarray, factors: np.ndarray, *,
                      window: int = BETA_WINDOW) -> np.ndarray:
    """Residuals from per-window OLS of each instrument on the factor set.

    `returns`: T x N weekly; `factors`: T x K (market first, then
    segment/industry/class). Returns (T - window) x N residuals: at each
    t >= window, betas are fit on [t-window, t) and applied to week t —
    strictly trailing, so a loading jump is absorbed within one window
    (world E's requirement) and no future data enters any residual."""
    T, N = returns.shape
    if factors.shape[0] != T:
        raise CrowdingMisuse("returns and factors disagree on T")
    if T <= window + 2:
        raise CrowdingMisuse(
            f"{T} weeks <= window {window} + 2 — nothing to residualise")
    X_full = np.column_stack([np.ones(T), factors])
    out = np.empty((T - window, N))
    for t in range(window, T):
        X = X_full[t - window:t]
        Y = returns[t - window:t]
        beta, *_ = np.linalg.lstsq(X, Y, rcond=None)
        out[t - window] = returns[t] - X_full[t] @ beta
    return out


def mean_pairwise_correlation(residuals: np.ndarray) -> float:
    """Mean off-diagonal correlation across columns (instruments)."""
    n = residuals.shape[1]
    if n < 2:
        raise CrowdingMisuse("one column has no pairs")
    corr = np.corrcoef(residuals, rowvar=False)
    off = corr[np.triu_indices(n, k=1)]
    return float(np.nanmean(off))


def comomentum(selected: np.ndarray, benchmark: np.ndarray, *,
               window: int = COMOMENTUM_WINDOW
               ) -> Tuple[Optional[float], str]:
    """Ratified step 3: selected-set mean pairwise residual correlation
    minus the non-selected benchmark's, both over the trailing window.
    (value, basis); None when unmeasurable, with the reason."""
    if selected.shape[1] < MIN_MEMBERS or benchmark.shape[1] < MIN_MEMBERS:
        return None, (f"unmeasured: {selected.shape[1]} selected / "
                      f"{benchmark.shape[1]} benchmark instruments — both "
                      f"sides need >= {MIN_MEMBERS}")
    if selected.shape[0] < window or benchmark.shape[0] < window:
        return None, (f"unmeasured: {min(selected.shape[0], benchmark.shape[0])} "
                      f"residual weeks < {window} window")
    sel = mean_pairwise_correlation(selected[-window:])
    ben = mean_pairwise_correlation(benchmark[-window:])
    value = sel - ben
    return value, (f"comomentum v2: selected {sel:+.3f} minus benchmark "
                   f"{ben:+.3f} = {value:+.3f} over {window} trailing "
                   "weeks of rolling-beta residuals (Lou-Polk on abnormal "
                   "returns; benchmark nets unmodelled common factors)")


def quintile_score(current: float, history: Sequence[float]
                   ) -> Tuple[Optional[float], str]:
    """Ratified step 4: the current value against the family-patch's OWN
    history, as quintile rank scaled to [0, 1]. Needs 10 historical
    values (a priori — two per quintile) else unmeasured."""
    hist = [h for h in history if h is not None]
    if len(hist) < 10:
        return None, (f"unmeasured: {len(hist)} historical values < 10 — "
                      "quintiles against a thinner history are noise; the "
                      "tilt waits (slow by design: Lou-Polk's effect is "
                      "years one and two)")
    rank = sum(1 for h in hist if h < current) / len(hist)
    quintile = min(4, int(rank * 5))
    return quintile / 4.0, (f"quintile {quintile + 1}/5 against "
                            f"{len(hist)} own-history values")


def crowding_index_term(score: Optional[float]) -> Tuple[float, str]:
    """Ratified step 6: (1 - clipped quintile score), exponent 1 (the
    P-R13 clarification's declared prior; router learns it from stage 4).
    Unmeasured -> neutral 1.0 with the gap named."""
    if score is None:
        return 1.0, "crowding unmeasured — neutral 1.0, gap declared"
    clipped = min(0.999, max(0.0, score))
    return 1.0 - clipped, (f"(1 - {clipped:.2f})^1 — quintile crowding "
                           "tilt, exponent 1 declared prior, grade E")


@dataclass(frozen=True)
class HygieneVerdict:
    eligible: Tuple[str, ...]
    excluded: Mapping[str, str]


def hygiene_filter(instruments: Sequence[str], *,
                   last_price: Mapping[str, float],
                   median_dollar_volume: Mapping[str, Optional[float]]
                   ) -> HygieneVerdict:
    """Ratified step 5: thin/penny/unvetted-volume instruments are
    excluded BEFORE measurement, each with its reason."""
    eligible, excluded = [], {}
    for inst in instruments:
        price = last_price.get(inst)
        adv = median_dollar_volume.get(inst)
        if price is None or price < MIN_PRICE:
            excluded[inst] = f"penny/unpriced: last price {price}"
        elif adv is None:
            excluded[inst] = "unvetted volume: no measured dollar volume"
        elif adv < MIN_MEDIAN_DOLLAR_VOLUME:
            excluded[inst] = f"thin: median dollar volume {adv:.0f}"
        else:
            eligible.append(inst)
    return HygieneVerdict(eligible=tuple(eligible), excluded=excluded)
