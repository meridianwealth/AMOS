"""The BASKET HOLD — the ruled conventions of a basket the bucket verdict
nominates, one module for the judge and the paper twin (F115 / CL-401).

**THE GAP, NAMED BEFORE THE BUILD (R3).** A basket the bucket verdict
nominated (BUCKET_WIDE) was judged as the cross-member MEAN OF LOG RETURNS, a
geometric index no account can hold, then recorded in the bucket record and
never written to the pass ledger: no paper route existed. Nothing checked that
its members could be traded together on one platform, and nothing said what
happens to a member that leaves. What the system did in its absence: it judged
an object it could not trade and stopped.

**THE RULING.** R-CL401-1, RULED by Hussain, *"yes to both"*, ledger addendum
1588 (2026-12-03): option (b-M21) with condition (7) and (3'') strict, for
DAILY bars only. The note is `research/R-F115-basket-paper-route.md`.

  (1) equal weight 1/N of the members frozen at nomination;
  (2) rebalanced to 1/N every 21 bars, one book, phase 0 (`EVERY`, `PHASE`);
  (3') a member that leaves (the data gate refuses it, it is delisted, or its
       bars stop) exits at the next bar's close; its value is spread pro rata
       over the remaining members and it is never replaced; the basket retires
       below `MIN_MEMBERS`;
  (3'') strict: a crypto member section 8 does not cover (group A) is
       excluded at nomination;
  (4) the judge scores THIS object: simple returns, 1/N rebalanced every 21
       bars, turnover charged on each member's own registry fee;
  (7) at nomination the basket is the largest group of members sharing one
       requirement key that is tradeable on its platform; the rest are
       excluded and recorded with their key; a tie is broken by the class's
       primary session; fewer than `MIN_MEMBERS` is no basket.

`nominate` is (3'') and (7); `rebalanced` is (1)-(4) on a return matrix and
is the ONE core the judge (`judge_returns`) and the paper twin (`paper_path`)
both run, so the paper twin trades what was judged (the F102 principle).

WHAT IT DOES THAT THE CHECK DOES NOT REQUIRE: every excluded member is recorded
with the key that excluded it, every leaver and the retirement are returned as
dated events, and the requirement key names the store each part was read from.

LIMITS, STATED. Equity lot rules are not stored anywhere in the estate, so an
equity key assumes one share (the measurement's largest limit, note section of
24d5ade0). The quote currency is read from the symbol's suffix. Kraken's pairs
are read from the feed's cache (`kraken_listing_feed.CACHE_PATH`), as fetched;
a missing or unreadable file makes NO crypto member tradeable (no default).
In the paper twin a leaver is a leg whose bars STOP: a leg blocked for one run
and stepped again later is back-filled by the engine and is then no leaver in
the recomputed path (the path is a function of the state store).

DETERMINISM: no clock, no randomness.
"""
from __future__ import annotations

import json
import math
from dataclasses import dataclass, field
from pathlib import Path
from typing import Callable, Dict, List, Mapping, Optional, Sequence, Tuple

import numpy as np

VERSION = "basket-hold-1"            # 2026-12-03, F115 / CL-401, addendum 1588
#: R-CL401-1 (b-M21), ruled: one rebalance day every 21 bars, phase 0.
EVERY = 21
PHASE = 0
#: R-CL401-1 is ruled for DAILY bars only (addendum 1588, clause (1)).
BAR = "1d"
#: The stage's existing `MIN_BUCKET_MEMBERS` (R1, chosen a priori there), not a
#: new number: premium_stage imports it from here.
MIN_MEMBERS = 3
RULING = "R-CL401-1, RULED by Hussain 2026-12-03, ledger addendum 1588"
#: (7)'s tie rule, chosen a priori (the note's dated section of 24d5ade0): the
#: class's primary session, never a return. As `series_clock.close_rule` names it.
PRIMARY_SESSION = {"equity": "session_calendar ibkr bar_close_utc",
                   "crypto": "00:00 UTC of D+1 (the UTC day)"}
CCY = {"US": "USD", "LSE": "GBP", "CC": "USD", "FOREX": "pair"}
EQUITY_ORDER = "one share (no stored lot rule)"
KRAKEN_ORDER = "kraken USD pair, online"
NOT_ON_KRAKEN = "no online Kraken USD pair"
SECTION8_OUT = "not covered by section 8 group A (R-CL401-1 (3'') strict)"


class BasketHoldMisuse(ValueError):
    pass


# ---------------------------------------------------------------- (7), (3'')
def tradeable_usd_bases(pairs_payload: Mapping) -> Dict[str, dict]:
    """{coin: order rules} of Kraken's ONLINE USD pairs.

    Lifted from the measurement that answered Hussain's condition
    (`research/measure_cl401_requirements.py`): the pair's `altname` names the
    coin (its `base` carries Kraken's legacy prefix, "XLTC", which a first run
    read as another coin), and only `status == "online"` opens a position (a
    `reduce_only` pair, XDC's, can only close one). Not
    `kraken_listing_feed.parse_usd_spot_bases`: that reads no status."""
    from adaptive_apex.compliance.crypto_screening import KRAKEN_LEGACY_CODES
    out: Dict[str, dict] = {}
    for _, v in (pairs_payload.get("result") or {}).items():
        if v.get("quote") not in ("ZUSD", "USD") or v.get("status") != "online":
            continue
        alt = str(v.get("altname") or "")
        if not alt.endswith("USD"):
            continue
        base = KRAKEN_LEGACY_CODES.get(alt[:-3], alt[:-3])
        out[base] = {"ordermin": float(v.get("ordermin") or 0),
                     "costmin": float(v.get("costmin") or 0)}
    return out


@dataclass(frozen=True)
class Requirements:
    """What a nomination reads (7) and (3'') from. `kraken` is the online USD
    bases; `source` names the file it was read from (or why none was)."""
    kraken: Mapping[str, dict]
    source: str
    section8_group: Optional[Callable[[str], str]] = None

    @classmethod
    def from_cache(cls, path=None) -> "Requirements":
        from adaptive_apex.prospecting.kraken_listing_feed import CACHE_PATH
        p = Path(path or CACHE_PATH)
        try:
            payload = json.loads(p.read_text(encoding="utf-8"))
        except (OSError, ValueError) as exc:
            return cls(kraken={}, source=f"{p}: unreadable ({type(exc).__name__}); "
                                         "no crypto member is tradeable")
        return cls(kraken=tradeable_usd_bases(payload), source=str(p))


def requirement_key(sym: str, req: Requirements) -> Tuple[str, ...]:
    """(bar, venue, session, exchange, quote currency, order rule). The bar is
    `BAR` (the stage observes daily bars only); venue
    `fill_convention.venue_of_symbol`; session `series_clock.close_rule`."""
    from adaptive_apex.research.fill_convention import venue_of_symbol
    from adaptive_apex.series.series_clock import close_rule
    suf = sym.rsplit(".", 1)[-1] if "." in sym else "?"
    if suf == "CC":
        order = KRAKEN_ORDER if sym.split("-")[0] in req.kraken else NOT_ON_KRAKEN
    elif suf in ("US", "LSE"):
        order = EQUITY_ORDER
    else:
        order = "unread"
    return (BAR, venue_of_symbol(sym) or "none", close_rule(sym), suf,
            CCY.get(suf, "?"), order)


def _tradeable(key: Tuple[str, ...]) -> bool:
    return key[-1] in (KRAKEN_ORDER, EQUITY_ORDER)


def _section8_covered(sym: str, req: Requirements) -> bool:
    if req.section8_group is not None:
        group_of = req.section8_group
    else:
        from adaptive_apex.compliance.crypto_screening import group_of
    try:
        return group_of(sym.split("-")[0]) == "A"
    except Exception:                                   # noqa: BLE001
        return False                 # neither group: no interim treatment


@dataclass
class Nomination:
    kept: Tuple[str, ...]
    excluded: Dict[str, str]
    key: Optional[Tuple[str, ...]]
    reason: str
    source: str = ""

    def record(self) -> dict:
        return {"kept": list(self.kept), "n_kept": len(self.kept),
                "excluded": dict(self.excluded),
                "key": list(self.key) if self.key else None,
                "reason": self.reason, "requirements_source": self.source,
                "ruling": RULING, "version": VERSION}


def nominate(members: Sequence[str], asset_class: str, req: Requirements,
             *, min_members: int = MIN_MEMBERS) -> Nomination:
    """(3'') then (7): the members a basket may hold, frozen at nomination."""
    excluded: Dict[str, str] = {}
    pool = []
    for m in sorted(members):
        if asset_class == "crypto" and not _section8_covered(m, req):
            excluded[m] = SECTION8_OUT
        else:
            pool.append(m)
    by: Dict[Tuple[str, ...], List[str]] = {}
    for m in pool:
        by.setdefault(requirement_key(m, req), []).append(m)
    tradeable = {k: v for k, v in by.items() if _tradeable(k)}
    if not tradeable:
        for k, v in by.items():
            for m in v:
                excluded[m] = f"key {list(k)}: not tradeable on its platform"
        return Nomination((), excluded, None, "no tradeable requirement group",
                          req.source)
    primary = PRIMARY_SESSION.get(asset_class)
    # largest; then the primary session; then the key itself (a fixed order)
    best = sorted(tradeable, key=lambda k: (-len(tradeable[k]),
                                            0 if k[2] == primary else 1, k))[0]
    for k, v in by.items():
        if k == best:
            continue
        why = (f"key {list(k)}: not tradeable on its platform" if not _tradeable(k)
               else f"key {list(k)}: not the largest tradeable group")
        for m in v:
            excluded[m] = why
    kept = tuple(sorted(by[best]))
    if len(kept) < min_members:
        return Nomination((), excluded, best,
                          f"{len(kept)} member(s) in the largest tradeable group, "
                          f"below {min_members}: no basket", req.source)
    return Nomination(kept, excluded, best,
                      f"{len(kept)} of {len(members)} members share the largest "
                      "tradeable requirement key", req.source)


# ---------------------------------------------------------------- (1)-(4), (3')
@dataclass
class Path_:
    """The basket's net log return per bar, and what happened on the way."""
    returns: List[float]
    events: List[dict] = field(default_factory=list)
    retired_at: Optional[int] = None
    turnover_cost: float = 0.0


def rebalanced(R: np.ndarray, side_fee: np.ndarray, *, every: int = EVERY,
               phase: int = PHASE, min_members: int = MIN_MEMBERS) -> Path_:
    """1/N of the M rows, rebalanced to 1/N at the close of every `every`-th
    bar, on SIMPLE returns `R` [M, T]. `side_fee` [M, T] is each member's fee a
    side on each bar. A NaN in a member's row is that member leaving (3'): it
    exits at this bar's close at its last value, pays its side fee, and the
    proceeds are spread pro rata over the rest; it never re-enters, whatever
    its row holds later. Below `min_members` the basket retires: the rest are
    sold at their side fee on that bar and the path ends."""
    R = np.asarray(R, dtype=float)
    fee = np.broadcast_to(np.asarray(side_fee, dtype=float), R.shape)
    M, T = R.shape
    if M < min_members:
        raise BasketHoldMisuse(f"{M} member(s), below {min_members}")
    if every < 1 or not 0 <= phase < every:
        raise BasketHoldMisuse(f"every {every}, phase {phase}")
    v = np.full(M, 1.0 / M)
    active = np.ones(M, dtype=bool)
    out = Path_(returns=[])
    for t in range(T):
        v0 = float(v[active].sum())
        r = R[:, t]
        left = active & np.isnan(r)
        stay = active & ~np.isnan(r)
        v[stay] *= 1.0 + r[stay]
        if left.any():
            proceeds = float((v[left] * (1.0 - fee[left, t])).sum())
            for i in np.flatnonzero(left):
                out.events.append({"bar": t, "member": int(i), "event": "left"})
            v[left] = 0.0
            active &= ~left
            if active.sum() < min_members:
                rest = float((v[active] * (1.0 - fee[active, t])).sum())
                out.returns.append(math.log((rest + proceeds) / v0))
                out.retired_at = t
                out.events.append({"bar": t, "event": "retired",
                                   "remaining": int(active.sum())})
                return out
            v[active] += proceeds * v[active] / v[active].sum()
        if (t + 1 - phase) % every == 0 and t < T - 1:
            V = float(v[active].sum())
            n = int(active.sum())
            cost = float((np.abs(v[active] - V / n) * fee[active, t]).sum())
            v[active] = (V - cost) / n
            out.turnover_cost += cost
        out.returns.append(math.log(float(v[active].sum()) / v0))
    return out


def judge_returns(gross_log: np.ndarray, round_trip: Sequence[float], *,
                  every: int = EVERY, phase: int = PHASE) -> Path_:
    """(4): the object the judge scores. `gross_log` [M, T] is each member's
    GROSS log return on the common dates; `round_trip` its own registry round
    trip at the member notional (CL-765). Each member pays half its round trip
    on the first common bar and half on the last (CL-765's convention, kept),
    and each rebalance pays |drift| x half the round trip a member."""
    G = np.array(gross_log, dtype=float)
    f = np.asarray(round_trip, dtype=float)
    if G.ndim != 2 or len(f) != G.shape[0]:
        raise BasketHoldMisuse("one round trip per member row")
    G[:, 0] -= f / 2
    G[:, -1] -= f / 2
    side = np.repeat((f / 2)[:, None], G.shape[1], axis=1)
    return rebalanced(np.expm1(G), side, every=every, phase=phase)


def paper_path(legs: Mapping[str, Mapping[str, float]],
               side_fee: Callable[[str, str], float], *,
               every: int = EVERY, phase: int = PHASE
               ) -> Tuple[List[Tuple[str, float]], Path_]:
    """The paper twin's basket equity, one point per bar date, from each leg's
    own equity points {leg: {date: equity}} (the engine steps each member as
    its own hold, its own entry fill charged there). The path starts on the
    first date every leg has a point, at the legs' mean equity there (as
    `forward_exposure.combine_legs` starts). After it, a leg with no point on a
    date it later has one carried its value (r = 0, then the later point's
    return covers the gap); a leg with no point on that date or any later one
    has LEFT (3'). `side_fee(leg, date)` is the leg's fee a side on that date."""
    names = sorted(legs)
    if len(names) < MIN_MEMBERS:
        raise BasketHoldMisuse(f"{len(names)} leg(s), below {MIN_MEMBERS}")
    start = max(min(legs[k]) for k in names)
    dates = sorted({d for k in names for d in legs[k] if d > start})
    last = {k: max(legs[k]) for k in names}
    prev = {k: legs[k][max(d for d in legs[k] if d <= start)] for k in names}
    R = np.full((len(names), len(dates)), np.nan)
    F = np.zeros_like(R)
    for i, k in enumerate(names):
        for t, d in enumerate(dates):
            F[i, t] = side_fee(k, d)
            if d in legs[k]:
                R[i, t] = legs[k][d] / prev[k] - 1.0 if prev[k] > 0 else 0.0
                prev[k] = legs[k][d]
            elif d < last[k]:
                R[i, t] = 0.0
    e0 = sum(legs[k][max(d for d in legs[k] if d <= start)] for k in names) / len(names)
    path = [(start, e0)]
    if not dates:
        return path, Path_(returns=[])
    got = rebalanced(R, F, every=every, phase=phase)
    e = e0
    for d, lr in zip(dates, got.returns):
        e *= math.exp(lr)
        path.append((d, e))
    for ev in got.events:
        if "member" in ev:
            ev["leg"] = names[ev.pop("member")]
        ev["date"] = dates[ev.pop("bar")]
    return path, got
