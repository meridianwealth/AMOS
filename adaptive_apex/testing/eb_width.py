"""Condition (d)'s width on a declared range: the predictable plug-in empirical-Bernstein
confidence sequence (F277 / CL-1086, R-CL1086-2).

**THE GAP, NAMED (R3).** `promotion_judge.shortfall_ci_gate` stopped on the normal-mixture
boundary with the sample variance plugged in (`containment.uniform_half_width`), which Howard et
al. (Ann. Statist. 2021, p. 18) say *"does not guarantee coverage"* on asymmetric, heavy-tailed
data. On BTC fills at the real fee, range and limit it covered 0.678-0.692 among its stops
(`scripts/mc_r_cl1086_2_eb_width.py`, cell B). Hussain ruled the repair (ledger addendum 1654):
*"a declared per-venue upper range on a per-fill shortfall and an empirical-Bernstein width for
condition (d), built when (d) first reads a live sample whose regime is "width""*. The trigger
fired on 2026-12-21: pool (buy_and_hold, ibkr), n = 33, 25 of 33 members in regime "width"
(`research/R-CL1086-2-eb-width-build.md`, step 1.0).

**THE WIDTH.** Waudby-Smith & Ramdas, "Estimating means of bounded random variables by betting",
JRSS-B 2024 (https://arxiv.org/pdf/2010.09686), Theorem 2 with eq. (13)-(15): for X in [0, 1],
centre sum(l_i X_i) / sum(l_i), half-width (log(2/alpha) + sum v_i psi_E(l_i)) / sum(l_i),
v_i = 4 (X_i - mu_{i-1})^2, psi_E(l) = (-log(1 - l) - l) / 4,
l_t = min(sqrt(2 log(2/alpha) / (sigma2_{t-1} t log(1 + t))), c),
sigma2_t = (1/4 + sum (X_i - mu_i)^2) / (t + 1), mu_t = (1/2 + sum X_i) / (t + 1).
c = 1/2, the source's first stated default ("a reasonable default being 1/2 or 3/4"), chosen a
priori as the more cautious; R-CL1086-2's numbers are PROVISIONAL (self-resolved, routed to
amos-assistant). The values are scaled into [0, 1] by the declared range and the width scaled back.

**THE RANGE (R-CL1086-2, Ra; PROVISIONAL).** `declared_ranges`: for each venue, [0, the largest
(c) contain limit over the strategies the station prices on that venue], where a contain limit is
`(1 + containment.COST_MARGIN) x the per-fill all-in model` (R-F68-1). No new number: it is the
largest per-fill cost condition (c) already accepts as contained on that venue, read from the
registry's models each cycle and never from a fill.

WHAT THIS DOES THAT THE CHECK DOES NOT REQUIRE. The gate's C1 needs coverage; this also refuses,
by name, a pool holding a value outside the range (S4's premise is data in the range; a broken
premise is a named refusal, never a silent under-cover), and returns the centre beside the width.

LIMITS, stated. (1) The CS is order-dependent: the caller's pool order is the sequence (measured
on the live pool: 0.35 bps of 70.5 over 200 orders). (2) Its guarantee assumes a common
conditional mean; a pool of several instruments has none (T-R12's pooling, carried by (c), not
here). (3) At small n it is wide: on the live pool (d) needs about 3x the plug-in's fills at the
median limit (gate cell L). DETERMINISM: pure functions, no clock, no randomness.
"""
from __future__ import annotations

import math
from typing import Dict, Mapping, Optional, Sequence, Tuple

ALPHA = 0.05
#: S4's first stated default for the cap on lambda (Theorem 2, "1/2 or 3/4"); chosen a priori.
C_CAP = 0.5
BASIS = ("PrPl-EB (Waudby-Smith & Ramdas 2024, Theorem 2, c = 1/2) on the declared range; "
         "R-CL1086-2, PROVISIONAL")


def prpl_eb(values: Sequence[float], lo: float, hi: float, *, alpha: float = ALPHA,
            c: float = C_CAP) -> Tuple[float, float]:
    """(centre, half-width) in the values' units after the last value. Every value must lie in
    [lo, hi]; the caller checks, and `out_of_range` names any that do not."""
    if not hi > lo:
        raise ValueError(f"declared range [{lo}, {hi}] is empty")
    if not values:
        raise ValueError("no values")
    r = hi - lo
    la = math.log(2.0 / alpha)
    s_l = s_lx = s_vpsi = sum_x = sum_sq = 0.0
    mu_prev, var_prev = 0.5, 0.25
    for t, raw in enumerate(values, start=1):
        x = (raw - lo) / r
        lam = min(math.sqrt(2.0 * la / (var_prev * t * math.log(1.0 + t))), c)
        v = 4.0 * (x - mu_prev) ** 2
        psi = (-math.log1p(-lam) - lam) / 4.0
        s_l += lam
        s_lx += lam * x
        s_vpsi += v * psi
        sum_x += x
        mu_t = (0.5 + sum_x) / (t + 1)
        sum_sq += (x - mu_t) ** 2
        var_prev = (0.25 + sum_sq) / (t + 1)
        mu_prev = mu_t
    return lo + r * (s_lx / s_l), r * ((la + s_vpsi) / s_l)


def out_of_range(values: Sequence[float], lo: float, hi: float) -> list:
    """The values outside [lo, hi], in order; empty when the premise holds."""
    return [v for v in values if v < lo or v > hi]


def declared_ranges(allin_round_trip_by_sid: Mapping[str, Optional[float]],
                    venue_by_sid: Mapping[str, Optional[str]]) -> Dict[str, Tuple[float, float]]:
    """Per venue, [0, max over its strategies of (1 + COST_MARGIN) x all-in round trip / 2]. A
    strategy with no all-in dial or no venue contributes nothing (it never reaches (d))."""
    from adaptive_apex.testing.containment import COST_MARGIN
    out: Dict[str, Tuple[float, float]] = {}
    for sid, allin in allin_round_trip_by_sid.items():
        venue = venue_by_sid.get(sid)
        if allin is None or venue is None or not allin > 0:
            continue
        hi = (1.0 + COST_MARGIN) * float(allin) / 2.0
        if venue not in out or hi > out[venue][1]:
            out[venue] = (0.0, hi)
    return out
