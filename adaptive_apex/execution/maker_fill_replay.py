r"""Would a resting order have filled? A counterfactual over the public tape.

`Y07 CP-POSTONLY` asks whether maker pricing is reachable: *"no published fill
rate exists for a retail resting order over a 4-hour bar"*. Its Definition of
Done names a method — post at the touch and log the fills — but the QUESTION is
the fill rate, and a method is not the only route to an answer. This answers it
without placing an order, for no money.

WHAT IT IS AND IS NOT
---------------------
**A LOWER BOUND, and deliberately so.** The replay assumes our order joins the
BACK of the queue at its price, so everything already resting there must be
consumed first. A real order might do better (some of that queue cancels) and
cannot do worse. A live small order has the OPPOSITE bias — it cannot be
partially filled the way a large one can, so its observed rate is an upper
bound. The two together bracket the truth; this one is free.

**Grade D by the estate's scale: our own simulation**, not a measured fill. It
cannot model that our own order adds to the queue, it cannot see iceberg or
hidden liquidity, and it cannot know which of the queue ahead cancels rather
than trades. Each of those makes it conservative, which is the safe direction
for a cost question.

THE ONE MECHANICAL FACT IT TURNS ON, AND HOW IT WAS ESTABLISHED
---------------------------------------------------------------
Kraken's tape reports a side per trade, and whose side it is decides everything:
if it is the taker's, a SELL fills our resting BUY; if it is the maker's, a BUY
does. Kraken's REST documentation for Recent Trades does **not** say.

Measured first and it would not decide: BTC's spread is ONE TICK — 0.0119 bps,
about one cent on 83,871, measured 2026-10-01 — so classifying a trade as
"at the ask" versus "at the bid" is a one-tick distinction against many ticks of
observation error. Three successive attempts disagreed with each other, and each
printed NOT DECIDED rather than concluding.

Settled instead from the primary source. Kraken's **WebSocket v2 trade channel**
documents the field verbatim as *"The side of the taker order."*, and `ord_type`
as *"The order type of the taker order."* **So the flag is the TAKER's side, and
a resting BUY is filled by `s` trades.**

*Stated limit:* that wording is the WebSocket v2 documentation and this reads the
REST tape, whose docs are silent; parity between the two is assumed, and it is
corroborated by the one empirical arm that came out clean (of 83 `s` trades,
90.4% sat at or below the prevailing bid).

DETERMINISM: pure functions of the supplied book and tape. No clock is read and
no network is touched; the caller supplies both and the horizon.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Iterable, Optional, Sequence, Tuple

#: Kraken's tape flag is the TAKER's side (WebSocket v2 docs, verbatim above).
#: A resting BUY is therefore consumed by taker SELLS, and vice versa.
TAKER_FLAG_THAT_FILLS = {"BUY": "s", "SELL": "b"}


class MakerReplayMisuse(ValueError):
    """The replay was asked something its inputs cannot answer."""


@dataclass(frozen=True)
class Trade:
    """One tape row, already parsed. `side` is the TAKER's side: 'b' or 's'."""
    price: float
    volume: float
    ts: float
    side: str


@dataclass(frozen=True)
class ReplayResult:
    """What the counterfactual says, with its reason either way."""
    filled: bool
    reason: str
    queue_ahead: float
    consumed: float
    time_to_fill_s: Optional[float]
    traded_through: bool
    trades_considered: int
    horizon_s: float

    def as_record(self) -> dict:
        return {
            "filled": self.filled, "reason": self.reason,
            "queue_ahead": self.queue_ahead, "consumed": self.consumed,
            "time_to_fill_s": self.time_to_fill_s,
            "traded_through": self.traded_through,
            "trades_considered": self.trades_considered,
            "horizon_s": self.horizon_s,
            "basis": ("counterfactual over the public tape, joining the BACK of "
                      "the queue at our own price: a LOWER bound on fill "
                      "probability, grade D (own simulation, not a measured "
                      "fill)"),
        }


def _fills_us(side: str) -> str:
    try:
        return TAKER_FLAG_THAT_FILLS[side.upper()]
    except KeyError:
        raise MakerReplayMisuse(
            f"side must be BUY or SELL, got {side!r}") from None


def replay_resting_order(*, side: str, price: float, queue_ahead: float,
                         trades: Sequence[Trade], placed_at: float,
                         horizon_s: float) -> ReplayResult:
    """Would an order resting at `price` have filled within `horizon_s`?

    `queue_ahead` is the volume already resting at our price when we joined —
    we are behind all of it, which is what makes this a lower bound. A
    `queue_ahead` of zero is accepted and means we are first in line; it is NOT
    treated as missing, because a genuinely empty level is a real state.

    A trade that prints THROUGH our price (better for the taker than our level)
    means the book traded past us, so we filled regardless of the queue — that
    is `traded_through` and it short-circuits the volume accounting.
    """
    if price <= 0:
        raise MakerReplayMisuse(f"price must be positive, got {price}")
    if queue_ahead < 0:
        raise MakerReplayMisuse(
            f"queue_ahead cannot be negative, got {queue_ahead}")
    if horizon_s <= 0:
        raise MakerReplayMisuse(f"horizon_s must be positive, got {horizon_s}")
    flag = _fills_us(side)
    buying = side.upper() == "BUY"

    consumed = 0.0
    considered = 0
    deadline = placed_at + horizon_s
    for t in sorted(trades, key=lambda x: x.ts):
        if t.ts <= placed_at:
            continue                      # before we were resting
        if t.ts > deadline:
            break
        if t.side != flag:
            continue                      # the other side of the book
        # Does this trade reach our price at all?
        reaches = (t.price <= price) if buying else (t.price >= price)
        if not reaches:
            continue
        considered += 1
        strictly_through = (t.price < price) if buying else (t.price > price)
        if strictly_through:
            return ReplayResult(
                filled=True,
                reason=(f"a taker {('sell' if buying else 'buy')} printed at "
                        f"{t.price} which is through our {price}, so the book "
                        f"traded past our level and the queue is irrelevant"),
                queue_ahead=queue_ahead, consumed=consumed,
                time_to_fill_s=t.ts - placed_at, traded_through=True,
                trades_considered=considered, horizon_s=horizon_s)
        consumed += t.volume
        if consumed > queue_ahead:
            return ReplayResult(
                filled=True,
                reason=(f"{consumed:.8f} traded at our price against "
                        f"{queue_ahead:.8f} resting ahead of us"),
                queue_ahead=queue_ahead, consumed=consumed,
                time_to_fill_s=t.ts - placed_at, traded_through=False,
                trades_considered=considered, horizon_s=horizon_s)

    return ReplayResult(
        filled=False,
        reason=(f"{consumed:.8f} traded at our price in {horizon_s:.0f}s "
                f"against {queue_ahead:.8f} resting ahead of us — the queue "
                f"was not cleared"),
        queue_ahead=queue_ahead, consumed=consumed, time_to_fill_s=None,
        traded_through=False, trades_considered=considered,
        horizon_s=horizon_s)


@dataclass
class FillRate:
    """The fold over many attempts. Counts, never a bare rate."""
    attempts: int = 0
    fills: int = 0
    traded_through: int = 0
    times_to_fill: list = field(default_factory=list)

    def add(self, r: ReplayResult) -> None:
        self.attempts += 1
        if r.filled:
            self.fills += 1
            if r.time_to_fill_s is not None:
                self.times_to_fill.append(r.time_to_fill_s)
        if r.traded_through:
            self.traded_through += 1

    def as_record(self) -> dict:
        """`rate` is None below `MIN_ATTEMPTS`: a rate over three attempts is a
        number pretending to be a measurement."""
        MIN_ATTEMPTS = 30
        enough = self.attempts >= MIN_ATTEMPTS
        tt = sorted(self.times_to_fill)
        return {
            "attempts": self.attempts, "fills": self.fills,
            "traded_through": self.traded_through,
            "rate": (self.fills / self.attempts) if enough and self.attempts
                     else None,
            "rate_absent": None if enough else (
                f"{self.attempts} attempts is below the {MIN_ATTEMPTS} floor; "
                "no rate is claimed"),
            "median_time_to_fill_s": (tt[len(tt) // 2] if tt else None),
            "min_attempts_floor": MIN_ATTEMPTS,
        }


# ---------------------------------------------------------------------------
# MARKOUT — a fill rate alone cannot say whether maker pricing is WORTH it.
#
# `Y07`'s Definition of Done asks for "markout at our holding period", and it is
# the half that decides the question: filling is useless if you fill only when
# you are wrong. Measured here from the same recorded window, so it needs no
# extra collection and no order.
#
# **THE CONFOUND, AND THE TEST FOR IT.** A one-sided markout cannot tell adverse
# selection from market DRIFT: in a falling market every resting BUY looks
# adversely selected whether or not it was. Genuine adverse selection makes BOTH
# sides negative — you fill when you are wrong regardless of which way you lean.
# Drift makes them MIRROR each other. So `drift_neutral_adverse_selection_bps`
# averages the two sides, and the mirror check is what licenses reading the
# result as adverse selection at all.
#
# Measured 2026-10-01 over a 12-minute BTC-USD window that drifted -16.919 bps:
# BUY -1.905, SELL +1.236, so the drift-neutral figure is about -0.3 bps against
# a 40 bps saving from maker pricing. Grade D, one window, one day.
# ---------------------------------------------------------------------------

def markout_bps(*, side: str, fill_price: float, later_mid: float) -> float:
    """Signed gain, in bps, from a fill to a later mid. Positive is good for us.

    A BUYER gains when the mid rises; a SELLER gains when it falls. The sign
    flip is the whole reason the two sides can be compared at all.
    """
    if fill_price <= 0:
        raise MakerReplayMisuse(f"fill_price must be positive, got {fill_price}")
    if later_mid <= 0:
        raise MakerReplayMisuse(f"later_mid must be positive, got {later_mid}")
    sign = 1.0 if side.upper() == "BUY" else -1.0
    if side.upper() not in ("BUY", "SELL"):
        raise MakerReplayMisuse(f"side must be BUY or SELL, got {side!r}")
    return sign * (later_mid - fill_price) / fill_price * 1e4


def drift_neutral_adverse_selection_bps(*, buy_markouts: Sequence[float],
                                        sell_markouts: Sequence[float]) -> dict:
    """Separate adverse selection from drift by comparing the two sides.

    Returns the per-side medians, their average — the drift-neutral estimate —
    and a `mirrored` verdict. **When the sides mirror, the one-sided figures are
    mostly drift and must NOT be reported as adverse selection.** Refuses to
    pronounce on fewer than `MIN_PER_SIDE` of either side rather than averaging
    noise.
    """
    MIN_PER_SIDE = 30
    if len(buy_markouts) < MIN_PER_SIDE or len(sell_markouts) < MIN_PER_SIDE:
        return {"verdict": "NOT DECIDED",
                "reason": (f"need >={MIN_PER_SIDE} fills per side, have "
                           f"buy={len(buy_markouts)} sell={len(sell_markouts)}"),
                "buy_median_bps": None, "sell_median_bps": None,
                "drift_neutral_bps": None, "mirrored": None}
    b = sorted(buy_markouts)[len(buy_markouts) // 2]
    s = sorted(sell_markouts)[len(sell_markouts) // 2]
    neutral = (b + s) / 2.0
    opposite_signs = (b < 0 < s) or (s < 0 < b)
    mirrored = opposite_signs and abs(neutral) < min(abs(b), abs(s))
    return {
        "verdict": ("mostly DRIFT, not adverse selection" if mirrored
                    else "adverse selection on both sides" if b < 0 and s < 0
                    else "favourable on both sides"),
        "buy_median_bps": b, "sell_median_bps": s,
        "drift_neutral_bps": neutral, "mirrored": mirrored,
        "basis": ("the two sides averaged: drift moves them oppositely and "
                  "adverse selection moves them together, so only the average "
                  "may be read as adverse selection"),
    }
