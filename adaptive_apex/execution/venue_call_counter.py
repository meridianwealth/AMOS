"""One model of a venue's per-API-key call counter (CL-226, F28-LIVE-PATH-RESIDUE).

THE GAP, NAMED BEFORE THE BUILD (R3)
------------------------------------
Kraken charges every private REST call to ONE leaky-bucket counter per API
key — *"Each API key's counter is separate"* (docs.kraken.com, Spot REST
Rate Limits) — shared across REST, WebSocket and FIX (*"They share the same
rate limit counter"*, docs.kraken.com API comparison). Nothing in the estate
modelled it: `run_live_loop.py` spaced its reconcile to "every twelfth cycle"
by reasoning about one call kind, and a poll that follows orders in flight
(`runtime/inflight_poll.py`) would add a call every tick on top of the
dead-man's switch. A budget that PARTITIONS the counter by a fixed estimate of
the loop's other calls was built and break-tested on 2026-10-14: a lost
submit's by-client-id lookups (6, +4 inside the consistency window) are a
variable rate no fixed estimate covers, and the venue went over its ceiling
(research note `research/R-CL226-inflight-order-poll.md` §4).

WHAT THIS DOES
--------------
`VenueCallCounter` is charged by the adapter at its ONE private-call choke
point (`LiveKrakenAdapter._private_request`), so every call the bot makes —
reconcile, dead-man, lookups, repairs, the poll — is in one level. A consumer
that can WAIT (the in-flight poll) asks `affordable(cost, reserve)` and spends
only from the headroom the rest of the loop leaves. A rate-limit answer from
the venue means the model was optimistic: `saturate()` sets the level to the
ceiling.

WHAT IT DOES THAT THE CHECK DOES NOT REQUIRE: every private call is metered,
not only the poll's, so `level()` is a measurement any future consumer of the
key (an exit loop, a fee read on the trading key) can be held to; and an
endpoint the cost table does not name is charged the HIGHEST documented cost,
never zero.

DETERMINISM: the clock is threaded (`clock=`), never read here unasked; a
counter with no clock cannot decay and so refuses every discretionary spend
once anything has been charged.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Callable, Dict, Optional

# ---------------------------------------------------------------- Kraken
# PROVENANCE (R1) — research note `research/R-CL226-inflight-order-poll.md`
# §1, both pages read 2026-10-14. **Kraken's own two pages DISAGREE** (R4 a):
#   docs.kraken.com "Spot REST Rate Limits": Starter max 15, decay 0.33/s;
#     Intermediate 20 / 0.5; Pro 20 / 1; "Ledger/trade history calls increase
#     the counter by 2. All other API calls increase this counter by 1",
#     AddOrder / CancelOrder on a different limiter.
#   support.kraken.com 206548367 ("Last updated: October 1, 2026"): Standard
#     20 / 0.5, Higher Limits 20 / 1; "Account history endpoints (Ledgers,
#     TradesHistory, ClosedOrders)" +4; "Trading endpoints (AddOrder,
#     CancelOrder, etc.)" 0.
# The account's tier is not read by this code, so the model takes the
# TIGHTEST of each: ceiling 15, decay 0.33/s, ClosedOrders / Ledgers /
# TradesHistory 4. Endpoints neither page names take the general rule's +1.
KRAKEN_LIMIT = 15.0
KRAKEN_DECAY_PER_S = 0.33
KRAKEN_COSTS: Dict[str, float] = {
    # the general rule, +1 (both pages)
    "Balance": 1.0, "BalanceEx": 1.0, "TradeBalance": 1.0,
    "QueryOrders": 1.0, "OpenOrders": 1.0,
    "CancelAllOrdersAfter": 1.0,          # not named; general rule
    "GetWebSocketsToken": 1.0,            # not named; general rule
    # account history, +4 (support centre; the docs say +2 — tightest kept)
    "ClosedOrders": 4.0, "Ledgers": 4.0, "QueryLedgers": 4.0,
    "TradesHistory": 4.0, "QueryTrades": 4.0,
    # trading endpoints: their own limiter, 0 on this counter (support centre)
    "AddOrder": 0.0, "CancelOrder": 0.0, "AmendOrder": 0.0,
    "EditOrder": 0.0, "CancelAll": 0.0,
}
#: An endpoint the table does not name is charged the highest documented
#: cost: a model that under-charges is the one failure this module exists to
#: prevent. Chosen a priori.
UNKNOWN_ENDPOINT_COST = max(KRAKEN_COSTS.values())


@dataclass
class VenueCallCounter:
    """A leaky bucket: `charge` adds an endpoint's cost, the level decays at
    `decay_per_s` on the threaded clock, `affordable` says whether a
    discretionary call fits under the ceiling with `reserve` left over."""
    limit: float
    decay_per_s: float
    costs: Dict[str, float]
    clock: Optional[Callable[[], float]] = None
    unknown_cost: float = UNKNOWN_ENDPOINT_COST
    _level: float = 0.0
    _last: Optional[float] = None
    charged: Dict[str, int] = field(default_factory=dict)
    saturated: int = 0
    peak: float = 0.0

    def cost_of(self, endpoint: str) -> float:
        return float(self.costs.get(endpoint, self.unknown_cost))

    def _now(self) -> Optional[float]:
        return float(self.clock()) if self.clock is not None else None

    def _decay(self, now: Optional[float]) -> None:
        if now is None:
            return
        if self._last is not None and now > self._last:
            self._level = max(0.0, self._level - self.decay_per_s * (now - self._last))
        self._last = now if self._last is None else max(self._last, now)

    def level(self) -> float:
        self._decay(self._now())
        return self._level

    def charge(self, endpoint: str) -> float:
        """Record one call. Returns the level after it."""
        self._decay(self._now())
        self._level += self.cost_of(endpoint)
        self.peak = max(self.peak, self._level)
        self.charged[endpoint] = self.charged.get(endpoint, 0) + 1
        return self._level

    def affordable(self, cost: float, reserve: float = 0.0) -> bool:
        """True when a discretionary call of `cost` leaves `reserve` free.
        With no clock nothing decays: only an untouched counter affords."""
        if self.clock is None and self._last is None and self._level > 0:
            return False
        return self.level() + float(cost) + float(reserve) <= self.limit + 1e-9

    def saturate(self) -> None:
        """The venue refused for rate: our model was optimistic."""
        self._decay(self._now())
        self._level = max(self._level, self.limit)
        self.peak = max(self.peak, self._level)
        self.saturated += 1


def kraken_counter(clock: Optional[Callable[[], float]] = None) -> VenueCallCounter:
    """Kraken's counter at its tightest documented tier."""
    return VenueCallCounter(limit=KRAKEN_LIMIT, decay_per_s=KRAKEN_DECAY_PER_S,
                            costs=dict(KRAKEN_COSTS), clock=clock)


#: THIS counter's refusal (docs.kraken.com: "EAPI:Rate limit exceeded").
#: "EOrder:Rate limit exceeded" is the TRADING limiter's — a different bucket
#: (`execution/venue_errors.py` lists both) — and must not saturate this one.
RATE_LIMIT_CODE = "EAPI:Rate limit exceeded"
#: The transport's own refusal for rate (`venue_errors.TRANSPORT_HTTP_429`):
#: whichever bucket said it, the model was optimistic.
_RATE_CODES = (RATE_LIMIT_CODE, "TRANSPORT:HTTP 429")


def is_rate_limited(exc: BaseException) -> bool:
    """True when the venue refused a call for rate on THIS key, read from the
    typed error's `codes` (`execution/venue_errors.VenueError`)."""
    codes = tuple(str(c) for c in (getattr(exc, "codes", ()) or ()))
    return any(c.startswith(_RATE_CODES) for c in codes)
