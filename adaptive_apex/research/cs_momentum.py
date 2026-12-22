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


# ---------------------------------------------------------------------------
# F04 / CL-1176, CL-1178 (session A1, 2026-12-22; research note
# research/R-F04-cross-sectional-and-scoped-families.md, PROVISIONAL on R-CL1176-1 and R-CL1178-1).
#
# THE GAP (R3): v1 above INTERSECTS its members' dates, so a bucket is held to its youngest member's
# history (58 Sharia-PASS peers: 633 shared bars from 2024-03-27; today's ebkt-001: 0), and nothing in
# the hunt sorts a cross-section any other way. Every grade-A source the note reads (BBW 2011, AHXZ 2006,
# F&P 2014, J&T 1993, AMP 2013, F&F 2012) sorts the members ALIVE at each rebalance.
#
# WHAT THIS DOES THAT THE ROWS' CHECKS DO NOT REQUIRE: one unbalanced-panel sort for any ranking signal
# (trailing return with a skip, trailing volatility), the three R-CL-28 streams on the same alive-set,
# a peer floor per rebalance (the estate's MIN_PEERS), and versioned convention records, so a later
# version is ADDED, never an edit. v1 above is untouched and stays the record of the 2026-09-04 verdict.
#
# NOT RUN HERE: a spawn spends KC4 trials and reads a held-out window once; it is the ruling's act.
# ---------------------------------------------------------------------------

from dataclasses import dataclass  # noqa: E402

from adaptive_apex.research.family_scope import MIN_PEERS  # noqa: E402,F401


@dataclass(frozen=True)
class Convention:
    """One frozen convention version. `signal` is "momentum" (ln P[i-skip]/P[i-skip-formation]) or
    "volatility" (std of the trailing `formation` log returns ending at i); `select` "top" or
    "bottom" takes max(1, round(n_ranked x fraction)) members equal weight."""
    key: str
    signal: str
    formation: int
    skip: int
    select: str
    fraction: float
    rebalance: int
    basis: str


CONVENTIONS = {
    "cs_momentum/v2": Convention(
        "cs_momentum/v2", "momentum", 252, 21, "top", 1 / 3, 21,
        "12-1: formation 252 bars skipping the most recent 21 (AMP 2013, F&F 2012, grade A: 'skip the "
        "most recent month'); top third and 21-bar rebalance as v1 (ratified 2026-09-04)"),
    "low_vol_bucket/v1": Convention(
        "low_vol_bucket/v1", "volatility", 252, 0, "bottom", 0.2, 21,
        "bottom quintile by 252-bar trailing volatility: n 252, q 0.2 are low_vol_rank's own ruled "
        "convention (CL-23); 21-bar rebalance as cs_momentum v1"),
}


def _signal(conv: Convention, own: np.ndarray) -> float:
    """The ranking signal from one member's own closes up to and including the rebalance bar."""
    if conv.signal == "momentum":
        return float(np.log(own[-1 - conv.skip] / own[-1 - conv.skip - conv.formation]))
    if conv.signal == "volatility":
        r = np.diff(np.log(own[-1 - conv.formation:]))
        return float(r.std())
    raise CsMomentumMisuse(f"unknown signal {conv.signal!r}")


def unbalanced_streams(prices: Mapping[str, Sequence[Tuple[str, float]]], *,
                       convention: Convention,
                       side_cost_by_member: Mapping[str, float],
                       min_peers: int = MIN_PEERS) -> Mapping[str, object]:
    """The three R-CL-28 streams on the UNION calendar of the members' dates.

    At union index i (i >= 1, i % rebalance == 0) a member is RANKED when it has a close at i and at
    least formation + skip + 1 closes of its own up to and including i; fewer than `min_peers` ranked
    holds the previous weights (recorded with no new weights). Weights set at i earn the return from
    i to i + 1; a member with no close on a bar earns 0 on it. Costs: |dw| x the member's side cost,
    charged on the bar the new weights start to earn, as v1. Single leg: momentum, long when its own
    signal > 0 (v1's clause); volatility, long when its own signal is at or below the median of its
    own earlier readings (none earlier: flat). BH leg: the member's own return where it has one."""
    members = sorted(prices)
    cal = sorted({d for s in prices.values() for d, _ in s})
    idx = {d: k for k, d in enumerate(cal)}
    T, N = len(cal), len(members)
    if T < 2 or N == 0:
        raise CsMomentumMisuse("an empty panel")
    X = np.full((T, N), np.nan)
    for j, m in enumerate(members):
        for d, v in prices[m]:
            X[idx[d], j] = v
    count = np.cumsum(~np.isnan(X), axis=0)
    need = convention.formation + convention.skip + 1
    costs = np.array([side_cost_by_member[m] for m in members])
    rets = np.zeros((T - 1, N))
    last = np.full(N, np.nan)
    for t in range(T):
        have = ~np.isnan(X[t])
        if t:
            ok = have & ~np.isnan(last)
            rets[t - 1, ok] = np.log(X[t, ok] / last[ok])
        last[have] = X[t, have]
    w_m, w_s = np.zeros(N), np.zeros(N)
    pend_m = pend_s = None
    past = {m: [] for m in members}
    weights, ranked_n = [], 0
    M, single_legs, bh_legs = [], {m: [] for m in members}, {m: [] for m in members}
    for t in range(T - 1):
        if t >= 1 and t % convention.rebalance == 0:
            sig = {}
            for j, m in enumerate(members):
                if not np.isnan(X[t, j]) and count[t, j] >= need:
                    own = X[: t + 1, j]
                    sig[j] = _signal(convention, own[~np.isnan(own)])
            if len(sig) >= min_peers:
                ranked_n += 1
                order = sorted(sig, key=lambda j: (sig[j], members[j]))
                k = max(1, int(round(len(order) * convention.fraction)))
                pick = order[-k:] if convention.select == "top" else order[:k]
                pend_m = np.zeros(N)
                pend_m[pick] = 1.0 / k
                pend_s = np.zeros(N)
                for j, v in sig.items():
                    if convention.signal == "momentum":
                        pend_s[j] = 1.0 if v > 0 else 0.0
                    else:
                        hist = past[members[j]]
                        pend_s[j] = 1.0 if hist and v <= float(np.median(hist)) else 0.0
                        hist.append(v)
                weights.append((t, {members[j]: float(pend_m[j]) for j in pick}))
            else:
                weights.append((t, {}))
        cm = cs = np.zeros(N)
        if pend_m is not None:
            cm = np.abs(pend_m - w_m) * costs
            cs = np.abs(pend_s - w_s) * costs
            w_m, w_s = pend_m, pend_s
            pend_m = pend_s = None
        M.append(float(w_m @ rets[t]) - float(cm.sum()))
        for j, m in enumerate(members):
            single_legs[m].append(float(w_s[j] * rets[t, j] - cs[j]))
            bh_legs[m].append(float(rets[t, j]))
    return {"calendar": cal, "dates": cal[1:], "members": members, "M": np.array(M),
            "single_legs": single_legs, "bh_legs": bh_legs, "weights": weights,
            "ranked_rebalances": ranked_n,
            "basis": (f"{convention.key} on an unbalanced panel: {convention.basis}; ranked among "
                      f"members alive at each rebalance, >= {min_peers} ranked or weights held; "
                      "costs on |dw| per member, same panel and costs for M, S(B), BH(B)")}
