"""T-R12 — pool paper shortfall observations per (family, venue) before the
CI gate, and say what the pool is made of.

**THE GAP, NAMED BEFORE THE BUILD (R3).** `shortfall_ci_gate`'s own
docstring says "Pool observations per family+venue BEFORE calling (T-R12)
— pooling is the caller's assembly". No caller assembled. `t2_live_run`
passed each strategy's own fills under the parameter name
`pooled_shortfalls_bps`, so the argument was named for a thing that never
happened. What the estate did in its absence: per-strategy n stuck at 1,
condition (d) never met, and — at the measured 1.5-5.3 trades/yr — the
30-fill floor 6-77 YEARS away per strategy (addendum 293; arm 1 of
`scripts/mc_pooled_floor.py`).

WHAT THIS DOES THAT THE CHECK DOES NOT REQUIRE
==============================================
The gate needs one list of numbers. This module also returns WHO is in the
pool and HOW MUCH each contributed, and a heterogeneity report on it —
because the break-test (`mc_pooled_floor.py`, arm 2) found that pooling as
ruled opens a leak: a member whose true cost exceeds the dial passes the
FULL gate 17-22% of the time at its own n = 1-2, riding its siblings'
precision through (d) while (c) reads its own single fill. Arm 4 measured
Cochran's Q at 40-60% power against that member, so the report is a
DIAGNOSTIC, never a gate — the repair of (c) is build-order item 12
(containment, not proximity), which R3 forbids folding into this act.

THE KEY IS RULED, NOT CHOSEN. (family, venue), verbatim T-R12. Arm 3 of
the break-test shows why venue is in it: a pool across ibkr and kraken
brackets a number that is true of neither venue (coverage 0.0001). Venue
is derived from the registry row's asset class through the caller's
`venue_by_class` map — the telemetry trade rows carry `venue: null`
(recorded as a T-R20 gap, not repaired here). No default: a row whose
family or venue cannot be resolved is REFUSED, not pooled under a guess.

R1 — BASES. Cochran (1954) Q; DerSimonian & Laird (1986) tau^2; Higgins &
Thompson (2002) I^2 — cited from knowledge, not fetched. Chi-square 95%
critical values for df 1..6 are an a-priori table; beyond df 6 the report
says "not tabulated" rather than guess.

DETERMINISM: no clock, no randomness; pure functions over the caller's
rows.
"""

from __future__ import annotations

import math
from dataclasses import dataclass, field
from typing import Dict, Mapping, Optional, Sequence, Tuple

PoolKey = Tuple[str, str]


class PoolMisuse(Exception):
    """A row that cannot be keyed is refused, never pooled under a guess."""


@dataclass(frozen=True)
class HeterogeneityReport:
    """Cochran's Q over the pool's members. `computable` is False where
    fewer than two members carry n >= 2, or any member has zero variance —
    the report then says so rather than reading as 'homogeneous'."""

    computable: bool
    members_used: int
    q: Optional[float] = None
    df: Optional[int] = None
    i2: Optional[float] = None
    tau2_bps2: Optional[float] = None
    exceeds_95: Optional[bool] = None
    note: str = ""


@dataclass(frozen=True)
class PooledShortfalls:
    key: PoolKey
    values: Tuple[float, ...]
    members: Mapping[str, int]          #: strategy_id -> own n
    heterogeneity: HeterogeneityReport

    @property
    def n(self) -> int:
        return len(self.values)


#: a-priori chi-square 0.95 quantiles, df 1..6
_CHI2_95 = {1: 3.841, 2: 5.991, 3: 7.815, 4: 9.488, 5: 11.070, 6: 12.592}


def pool_key(registry_row: Mapping, *, asset_class: Optional[str],
             venue_by_class: Mapping[str, str]) -> PoolKey:
    """(family, venue) for one registry row. Refuses rather than defaults."""
    family = registry_row.get("family")
    if not family:
        raise PoolMisuse(
            f"{registry_row.get('strategy_id')!r}: no family on the "
            "registry row — a strategy with no family has no pool")
    if not asset_class:
        raise PoolMisuse(
            f"{registry_row.get('strategy_id')!r}: asset class unresolved "
            "— venue is derived from class and a guessed venue is a guessed "
            "fee (T-R12 keys on venue, arm 3 of mc_pooled_floor says why)")
    venue = venue_by_class.get(asset_class)
    if not venue:
        raise PoolMisuse(
            f"{registry_row.get('strategy_id')!r}: no execution venue ruled "
            f"for class {asset_class!r}")
    return (str(family), str(venue))


def heterogeneity(member_fills: Mapping[str, Sequence[float]]
                  ) -> HeterogeneityReport:
    """Cochran's Q with inverse-variance weights on each member's own
    fills. Members with n < 2 cannot carry a variance and are left out —
    counted in `members_used`, never imputed."""
    usable = {k: [float(x) for x in v] for k, v in member_fills.items()
              if len(v) >= 2}
    if len(usable) < 2:
        return HeterogeneityReport(
            computable=False, members_used=len(usable),
            note=(f"{len(usable)} member(s) with n >= 2; Q needs two — "
                  "the pool's homogeneity is UNMEASURED, not confirmed"))
    means, se2 = {}, {}
    for k, xs in usable.items():
        n = len(xs)
        m = sum(xs) / n
        var = sum((x - m) ** 2 for x in xs) / (n - 1)
        if var <= 0:
            return HeterogeneityReport(
                computable=False, members_used=len(usable),
                note=(f"member {k!r} has zero variance — a member that "
                      "reports one number cannot be weighted; this is the "
                      "paper twin's declared-cost state, not homogeneity"))
        means[k], se2[k] = m, var / n
    w = {k: 1.0 / se2[k] for k in usable}
    sw = sum(w.values())
    mu = sum(w[k] * means[k] for k in usable) / sw
    q = sum(w[k] * (means[k] - mu) ** 2 for k in usable)
    df = len(usable) - 1
    c = sw - sum(v * v for v in w.values()) / sw
    tau2 = max(0.0, (q - df) / c) if c > 0 else 0.0
    i2 = max(0.0, (q - df) / q) if q > 0 else 0.0
    crit = _CHI2_95.get(df)
    return HeterogeneityReport(
        computable=True, members_used=len(usable), q=q, df=df, i2=i2,
        tau2_bps2=tau2,
        exceeds_95=(q > crit) if crit is not None else None,
        note=("Q vs chi-square(df) at 0.95; a diagnostic, never a gate "
              "(mc_pooled_floor arm 4: 40-60% power)"
              if crit is not None else
              f"df={df} beyond the a-priori table (1..6); not tabulated"))


def pool_shortfalls(registry_rows: Sequence[Mapping],
                    fills_by_strategy: Mapping[str, Sequence[float]], *,
                    class_of: Mapping[str, Optional[str]],
                    venue_by_class: Mapping[str, str]
                    ) -> Tuple[Dict[PoolKey, PooledShortfalls],
                               Dict[str, PoolKey], Dict[str, str]]:
    """Assemble every strategy's fills into its (family, venue) pool.

    Returns (pools, key_of_strategy, refused) — refused maps strategy_id to
    the reason it could not be keyed. A refused strategy is in NO pool and
    contributes to none; the caller decides what to do with it (t2_live_run
    already refuses such rows before the gate).
    """
    groups: Dict[PoolKey, Dict[str, list]] = {}
    key_of: Dict[str, PoolKey] = {}
    refused: Dict[str, str] = {}
    for row in registry_rows:
        sid = row["strategy_id"]
        try:
            key = pool_key(row, asset_class=class_of.get(sid),
                           venue_by_class=venue_by_class)
        except PoolMisuse as exc:
            refused[sid] = str(exc)
            continue
        key_of[sid] = key
        groups.setdefault(key, {})[sid] = [
            float(x) for x in fills_by_strategy.get(sid, ())]
    pools: Dict[PoolKey, PooledShortfalls] = {}
    for key, members in groups.items():
        values = tuple(x for sid in sorted(members) for x in members[sid])
        pools[key] = PooledShortfalls(
            key=key, values=values,
            members={sid: len(members[sid]) for sid in sorted(members)},
            heterogeneity=heterogeneity(members))
    return pools, key_of, refused


def own_containment_fixed_n(fills: Sequence[float], *,
                            cost_dial_bps: float) -> Mapping:
    """The strategy's OWN mean + fixed-n 95% half-width against the dial.

    REPORT ONLY. This is the pre-item-12 form of the containment question
    the break-test showed condition (c) needs; item 12 rules the width
    (anytime-valid) and makes it gate. Until then this line sits beside
    the verdict so a pass with own n = 1 is visibly a pass on one fill.
    """
    n = len(fills)
    if n == 0:
        return {"own_n": 0, "own_mean_bps": None, "own_hw_bps": None,
                "own_contained_fixed_n": None,
                "note": "no own fills — nothing to contain"}
    m = sum(fills) / n
    if n < 2:
        return {"own_n": n, "own_mean_bps": m, "own_hw_bps": None,
                "own_contained_fixed_n": None,
                "note": "own n = 1: no width exists; (c) is reading one fill"}
    var = sum((x - m) ** 2 for x in fills) / (n - 1)
    hw = 1.96 * math.sqrt(var / n)
    return {"own_n": n, "own_mean_bps": m, "own_hw_bps": hw,
            "own_contained_fixed_n": (abs(m) + hw) <= cost_dial_bps,
            "note": "fixed-n width; item 12 replaces with anytime-valid"}
