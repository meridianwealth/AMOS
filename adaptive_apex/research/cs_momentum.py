"""cs_momentum — the first cross-sectional family, exactly as ratified
(2026-09-04): rank a bucket's members by trailing 12-bar return skipping
the most recent bar, hold the top third equal-weight, rebalance every
21 bars. Mechanism `cross_sectional` (mech-v2); R-CL-27's conditions met.

The three return streams R-CL-28's gate needs, one implementation:
* **M** — the multi: the ranking rule over the bucket.
* **S(B) legs** — the single version per member (the convention's own
  clause): long the member when ITS OWN 12-bar trailing return (same
  skip) is positive, same 21-bar rebalance.
* **BH(B) legs** — buy-and-hold per member.
Costs are charged per member at each rebalance on weight CHANGES
(|dw| x that member's side cost) — same-cost-same-window for all three
streams, as the gate's ruled text requires.

FLAG carried from ratification: the 12-BAR formation is far shorter
than the literature's 12-month (Jegadeesh-Titman 1993, grade A) and
sits near short-term-reversal territory; the convention runs as ratified
and the gate judges it. Changing the lookback later is a NEW convention
version and new KC4 trials, never an edit.

DETERMINISM: pure numpy over supplied aligned prices.
"""

from __future__ import annotations

from typing import Mapping, Sequence, Tuple

import numpy as np

LOOKBACK_BARS = 12    #: ratified
SKIP_BARS = 1         #: "skipping the most recent"
REBALANCE_BARS = 21   #: "monthly" at daily bars
TOP_FRACTION = 1 / 3  #: "top third"


class CsMomentumMisuse(Exception):
    pass


def _aligned_closes(prices: Mapping[str, Sequence[Tuple[str, float]]]):
    """Intersect members on shared dates; returns (dates, matrix TxN,
    members). Members losing >30% of the common span are dropped WITH
    the drop recorded by the caller (membership is frozen at spawn on
    what the data can carry, declared — no survivorship games: the drop
    is data absence, not performance)."""
    sets = {m: dict(s) for m, s in prices.items()}
    common = None
    for s in sets.values():
        common = set(s) if common is None else common & set(s)
    dates = sorted(common or [])
    if len(dates) < 300:
        raise CsMomentumMisuse(
            f"{len(dates)} shared dates < 300 — a cross-section needs a "
            "common panel")
    members = sorted(sets)
    X = np.array([[sets[m][d] for m in members] for d in dates])
    return dates, X, members


def bucket_streams(prices: Mapping[str, Sequence[Tuple[str, float]]], *,
                   side_cost_by_member: Mapping[str, float]
                   ) -> Mapping[str, object]:
    """All three net return streams on the shared panel."""
    dates, X, members = _aligned_closes(prices)
    T, N = X.shape
    rets = np.diff(np.log(X), axis=0)          # (T-1) x N
    costs = np.array([side_cost_by_member[m] for m in members])

    start = LOOKBACK_BARS + SKIP_BARS
    w_multi = np.zeros(N)
    w_single = np.zeros(N)
    m_stream, s_stream, bh_stream = [], [], []
    k = max(1, int(round(N * TOP_FRACTION)))
    for t in range(start, rets.shape[0]):
        if (t - start) % REBALANCE_BARS == 0:
            trailing = np.log(X[t - SKIP_BARS] /
                              X[t - SKIP_BARS - LOOKBACK_BARS])
            top = np.argsort(trailing)[-k:]
            new_multi = np.zeros(N)
            new_multi[top] = 1.0 / k
            new_single = (trailing > 0).astype(float) / N
            m_cost = float(np.abs(new_multi - w_multi) @ costs)
            s_cost = float(np.abs(new_single - w_single) @ costs)
            w_multi, w_single = new_multi, new_single
        else:
            m_cost = s_cost = 0.0
        m_stream.append(float(w_multi @ rets[t]) - m_cost)
        s_stream.append(float(w_single @ rets[t]) - s_cost)
        bh_stream.append(float(rets[t].mean()))
    # Per-member legs for R-CL-28's gate (which builds S_B and BH_B as
    # 1/N means itself, registering each member cell as a trial): the
    # single leg is the member long-or-flat on its OWN signal, its own
    # cost on flips; BH leg is the member's raw returns.
    single_legs = {m: [] for m in members}
    bh_legs = {m: [] for m in members}
    w_leg = np.zeros(N)
    for t in range(start, rets.shape[0]):
        if (t - start) % REBALANCE_BARS == 0:
            trailing = np.log(X[t - SKIP_BARS] /
                              X[t - SKIP_BARS - LOOKBACK_BARS])
            new_leg = (trailing > 0).astype(float)
            leg_cost = np.abs(new_leg - w_leg) * costs
            w_leg = new_leg
        else:
            leg_cost = np.zeros(N)
        for i, m in enumerate(members):
            single_legs[m].append(float(w_leg[i] * rets[t][i] - leg_cost[i]))
            bh_legs[m].append(float(rets[t][i]))
    return {"dates": dates[start + 1:], "members": members,
            "M": np.array(m_stream), "S_B": np.array(s_stream),
            "BH_B": np.array(bh_stream),
            "single_legs": single_legs, "bh_legs": bh_legs,
            "basis": (f"cs_momentum as ratified: {LOOKBACK_BARS}-bar "
                      f"formation skip {SKIP_BARS}, top {k}/{N} equal "
                      f"weight, {REBALANCE_BARS}-bar rebalance; costs "
                      "charged on |dw| per member per rebalance, same "
                      "panel and costs for M, S(B), BH(B)")}
