"""An instrumented probe trade — open item #56, Option A.

**Authorised by Hussain, 2026-08-07**, twice and in two parts:

  1. *"authorise 3 probes"* — Option A of
     `03-decisions/DRAFT-Disposition-56-E2-4-execution-evidence.md`, bounded to
     three round trips.
  2. *"go with (b), £100 bound per probe"* — a probe is an **experiment, not a
     trading decision**. It runs OUTSIDE `runtime/exposure_ladder.py`, under its
     own stated bound of **£100 notional per probe**.

Both are recorded in `MILESTONE_LEDGER.md`. That ledger entry is the ratifying
record; this docstring is a pointer to it and not the authority itself.

WHY THIS IS NOT A TRADING DECISION, AND WHY THAT MATTERS
----------------------------------------------------------
Apex declares Stage 0 / LOCAL / A1 / Research, and ARCH-06 §21 places Research
at **zero capital exposure**. The exposure ladder correctly refuses any order at
that level — 1.54% of the account against a 0.00% ceiling — and it is not routed
around here. **This module does not call it, and does not pretend to satisfy
it.**

That is only defensible because a probe is not a decision Apex reached. Nothing
here consults the kernel, the alpha model or the economics gate; no signal is
computed and no edge is claimed. It buys a fixed minimum quantity to observe
what execution costs, then sells it back. §32's probe was the same act, before
a ladder existed to be excepted from.

**The bound replaces the ceiling and is enforced in code**, not by whoever runs
it: `PROBE_NOTIONAL_LIMIT_GBP` is checked in preflight and again immediately
before submission, and a quantity that would exceed it is refused rather than
rounded down to something that fits.

THE HAZARD THIS SEQUENCE EXISTS TO AVOID
-----------------------------------------
§32 states it exactly: *"a session lapsing between a filled buy and its
liquidating sell would strand a real open position with no working connection to
close it — strictly worse than the stalls already seen."*

So liveness is checked **before** the buy, never only at the start; and if the
sell fails after a filled buy the result is reported as **STRANDED**, loudly and
by name. A stranded position is the one outcome that must never be summarised
as a failed probe.

WHAT IT DOES NOT DO
-------------------
It does not decide when to run, does not retry, and does not place a second
probe. Each invocation is one round trip, and `confirm=False` — the default —
submits nothing.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime
from typing import Optional

from adaptive_apex.runtime.execution_quality import Execution, Quote

#: Ruled by Hussain, 2026-08-07: *"go with (b), £100 bound per probe"*. This is
#: the bound that stands in place of §21's exposure ceiling for an experiment,
#: and it is the whole of the authority — a probe exceeding it is unauthorised,
#: not merely large.
PROBE_NOTIONAL_LIMIT_GBP = 100.0

#: Ruled in the same instruction. Three round trips, and
#: `execution_quality.MIN_EXECUTIONS_FOR_PATTERN` requires three same-direction
#: executions before the word "consistent" may be used of the result.
PROBE_COUNT_AUTHORISED = 3

#: Every probe authority on record, by the date it was ruled. A probe names
#: the ruling it runs under; the ruling's bound, count and (where the ruling
#: named one) instrument are the whole of its authority. The 2026-08-07
#: constants above remain the default so nothing built against them moves.
#: 2026-09-17 - Hussain, in session: "let's just do one fill and measure the
#: costs" ... "ruling sgln.L": ONE round trip on SGLN (iShares Physical
#: Gold, LSE, GBX, physical_metal class - signed 2026-09-01) at a GBP1,200
#: bound. The figure is the size at which IBKR's flat GBP3/side commission
#: is ~25 bps and the spread can be read underneath it (the GBP77 fill of
#: section 32 measured the fee floor, not the instrument). Cost measured
#: here is the FLAT FEE (generalises to every LSE order) and SGLN's own
#: spread (does not generalise); ISUS keeps its interim schedule until
#: traded itself.
PROBE_RULINGS = {
    "2026-08-07": {"limit_gbp": 100.0, "count": 3, "symbols": None,
                   "session_venue": "ibkr"},
    "2026-09-17": {"limit_gbp": 1200.0, "count": 1, "symbols": ("SGLN",),
                   "session_venue": "lse"},
}

PROBE_OK = "PROBE_OK"
PROBE_REFUSED = "PROBE_REFUSED"
PROBE_NOT_SUBMITTED = "PROBE_NOT_SUBMITTED"
PROBE_STRANDED = "PROBE_STRANDED"


@dataclass(frozen=True)
class ProbePreflight:
    """Everything checked before a penny is committed.

    Each field is a separate refusal reason. A single boolean would tell an
    operator the probe was refused and not which of five conditions failed —
    and §32 lost three attempts to a condition nobody could see.
    """
    symbol: str
    session_live: bool
    venue_open: bool
    quote: Optional[Quote] = None
    quantity: int = 0
    notional_gbp: float = 0.0
    limit_gbp: float = PROBE_NOTIONAL_LIMIT_GBP
    #: F204 / CL-887: why a kill switch stops this probe, or None. Set only
    #: when the probe was given a `kill_reading`; the runner always gives one.
    kill_switch_stop: Optional[str] = None

    @property
    def two_sided(self) -> bool:
        """§32 lost two attempts to this: *'both sides were empty strings'*."""
        return self.quote is not None

    @property
    def within_bound(self) -> bool:
        return 0 < self.notional_gbp <= self.limit_gbp

    @property
    def ok(self) -> bool:
        return (self.session_live and self.venue_open and self.two_sided
                and self.quantity >= 1 and self.within_bound
                and self.kill_switch_stop is None)

    def refusals(self) -> list:
        out = []
        if self.kill_switch_stop is not None:
            out.append(f"KILL_SWITCH: {self.kill_switch_stop}")
        if not self.session_live:
            out.append("SESSION_NOT_LIVE: a lapsed session between a filled "
                       "buy and its sell would strand a real position")
        if not self.venue_open:
            out.append("VENUE_NOT_OPEN")
        if not self.two_sided:
            out.append("NO_TWO_SIDED_QUOTE: nothing to measure against, and "
                       "the probe exists to measure")
        if self.quote is not None and self.quantity < 1:
            out.append(
                f"BELOW_MINIMUM_SIZE: one share costs "
                f"£{self.quote.ask / 100:.2f} against a £{self.limit_gbp:.0f} "
                "bound — no whole quantity fits")
        if self.quote is not None and self.quantity >= 1 and not self.within_bound:
            out.append(
                f"EXCEEDS_PROBE_BOUND: £{self.notional_gbp:.2f} against a "
                f"£{self.limit_gbp:.0f} bound")
        return out

    def summary(self) -> str:
        if self.ok:
            return (f"{self.symbol}: {self.quantity} share(s) at "
                    f"£{self.notional_gbp:.2f}, within the "
                    f"£{self.limit_gbp:.0f} bound — preflight PASSED")
        return f"{self.symbol}: preflight REFUSED — " + "; ".join(self.refusals())


@dataclass
class ProbeResult:
    """What the probe did, and what it cost."""
    symbol: str
    status: str
    preflight: ProbePreflight
    executions: list = field(default_factory=list)
    notes: list = field(default_factory=list)

    @property
    def stranded(self) -> bool:
        return self.status == PROBE_STRANDED

    def summary(self) -> str:
        if self.status == PROBE_STRANDED:
            return (f"*** {PROBE_STRANDED} *** {self.symbol}: a BUY filled and "
                    "the SELL did not. A real position is open with no "
                    "liquidating order. HUMAN ACTION REQUIRED. "
                    + "; ".join(self.notes))
        if self.status == PROBE_REFUSED:
            return self.preflight.summary()
        if self.status == PROBE_NOT_SUBMITTED:
            return (f"{self.symbol}: DRY RUN — preflight passed and nothing was "
                    f"submitted. {self.preflight.summary()}")
        legs = " | ".join(e.summary() for e in self.executions)
        return f"{self.symbol}: {PROBE_OK} — {legs}"


class ExecutionProbe:
    """One instrumented round trip: buy, confirm, sell back immediately.

    Deliberately not a `LiveBot`. It has no pipeline, no kernel and no
    economics gate, because it is not deciding anything — and a probe wearing
    the shape of a decision would eventually be read as one.
    """

    def __init__(self, adapter, symbol: str, *, session_calendar=None,
                 venue: str = "ibkr", monitor=None,
                 notional_limit_gbp: Optional[float] = None,
                 ruling: str = "2026-08-07", kill_reading=None):
        self.adapter = adapter
        # F204 / CL-887 (session A9, 2026-11-19): a no-argument callable
        # returning `kill_switch.order_reading` for this probe's venue and
        # instrument, read in every preflight, so before the BUY. The SELL
        # that unwinds a filled BUY is NOT held by it: a stop between the two
        # legs would strand a real position (the section 32 hazard) —
        # PROVISIONAL, research/R-CL796-kill-scope-consumers.md.
        self.kill_reading = kill_reading
        self.symbol = symbol
        self.venue = venue
        self.session_calendar = session_calendar
        self.monitor = monitor
        try:
            authority = PROBE_RULINGS[ruling]
        except KeyError:
            raise ValueError(
                f"no probe ruling dated {ruling!r} is on record; the bound "
                "is the authority and there is none to run under.") from None
        self.ruling = ruling
        self.session_venue = authority["session_venue"]
        allowed = authority["symbols"]
        if allowed is not None and symbol not in allowed:
            raise ValueError(
                f"the {ruling} ruling authorises {allowed}, not {symbol!r}; "
                "a probe on another instrument would be taking a ruling "
                "nobody gave.")
        limit = (float(notional_limit_gbp) if notional_limit_gbp is not None
                 else float(authority["limit_gbp"]))
        self.notional_limit_gbp = limit
        if self.notional_limit_gbp > float(authority["limit_gbp"]):
            raise ValueError(
                f"a bound of £{self.notional_limit_gbp:.0f} exceeds the "
                f"£{authority['limit_gbp']:.0f} that the {ruling} ruling "
                "authorised. The bound is the authority; raising it here "
                "would be taking a ruling nobody gave.")

    # ------------------------------------------------------------- preflight

    def preflight(self, now: datetime) -> ProbePreflight:
        """Check everything before committing. `now` is threaded, never read —
        the repo's determinism rule applies to an operational runner too."""
        quote = self._quote()
        session_open = True
        if self.session_calendar is not None:
            state = self.session_calendar.state_for(self.session_venue, now)
            session_open = state.value == "OPEN"

        quantity, notional = 0, 0.0
        if quote is not None:
            # Prices are in GBX (pence) on this venue, as §32's 7681 shows.
            price_gbp = quote.ask / 100.0
            if price_gbp > 0:
                quantity = int(self.notional_limit_gbp // price_gbp)
                notional = quantity * price_gbp

        return ProbePreflight(
            symbol=self.symbol, session_live=self._session_live(),
            venue_open=session_open, quote=quote, quantity=quantity,
            notional_gbp=notional, limit_gbp=self.notional_limit_gbp,
            kill_switch_stop=self._kill_switch_stop())

    def _kill_switch_stop(self) -> Optional[str]:
        """Why the kill switch stops this probe, or None (F204 / CL-887). An
        unreadable switch stops it."""
        if self.kill_reading is None:
            return None
        try:
            r = self.kill_reading()
        except Exception as exc:                              # noqa: BLE001
            return f"UNREAD: {type(exc).__name__}: {exc}"[:200]
        if r.get("enabled") is True and not r.get("fail_closed"):
            return None
        return f"{r.get('scope', 'GLOBAL')} {r.get('status')}: {r.get('reason', '')}"[:200]

    def _session_live(self) -> bool:
        probe = getattr(self.adapter, "is_session_live", None)
        if callable(probe):
            try:
                return bool(probe())
            except Exception:
                return False
        # No liveness probe is NOT a live session. §32's whole finding was that
        # a session reports authenticated and is not; assuming health from
        # silence is the error that cost three attempts.
        return False

    def _quote(self) -> Optional[Quote]:
        try:
            event = self.adapter.get_latest_market_event(self.symbol)
        except Exception:
            return None
        bid, ask = event.get("bid"), event.get("ask")
        try:
            bid, ask = float(bid), float(ask)
        except (TypeError, ValueError):
            return None
        if bid <= 0 or ask <= 0 or ask < bid:
            return None
        return Quote(bid=bid, ask=ask, ts=str(event.get("ts", "")))

    # ------------------------------------------------------------------- run

    def run(self, now: datetime, *, confirm: bool = False) -> ProbeResult:
        """Execute the round trip.

        **`confirm=False` is the default and submits nothing.** Placing a real
        order requires the caller to say so explicitly, in the call, every time.
        """
        pre = self.preflight(now)
        if not pre.ok:
            return ProbeResult(self.symbol, PROBE_REFUSED, pre)
        if not confirm:
            return ProbeResult(self.symbol, PROBE_NOT_SUBMITTED, pre)

        # Re-checked immediately before submission, not only in preflight: the
        # bound is the authority, and a quote that moved between the two must
        # not carry the probe past it.
        if pre.notional_gbp > self.notional_limit_gbp:
            return ProbeResult(self.symbol, PROBE_REFUSED, pre)

        result = ProbeResult(self.symbol, PROBE_OK, pre)
        buy = self._leg("BUY", pre, result)
        if buy is None:
            result.status = PROBE_REFUSED
            result.notes.append("the BUY did not fill; nothing to unwind")
            return result

        # From here a real position is open. The sell is not optional.
        sell = self._leg("SELL", pre, result)
        if sell is None:
            result.status = PROBE_STRANDED
            result.notes.append(
                f"BUY {pre.quantity} filled; SELL failed. Position OPEN.")
        return result

    def _leg(self, side: str, pre: ProbePreflight,
             result: ProbeResult) -> Optional[Execution]:
        """One leg. Returns the execution, or None if it did not fill."""
        try:
            response = self.adapter.submit_order({
                "symbol": self.symbol, "side": side,
                "quantity": pre.quantity, "order_type": "MKT",
                # the probe MEASURES the fill, so it waits for it (bounded)
                "await_fill": True, "fill_wait_s": 20.0})
        except Exception as exc:
            result.notes.append(f"{side} submit raised: {type(exc).__name__}")
            return None

        price = response.get("avg_fill_price")
        if not response.get("filled") or not price:
            result.notes.append(f"{side} did not fill: {response.get('status')}")
            return None

        # The quote is re-read at the leg, so each execution carries its OWN
        # contemporaneous midpoint. §32's sell had to borrow the pre-trade
        # quote, and its measurement is unusable for exactly that reason.
        quote = self._quote() or pre.quote
        execution = Execution(
            order_id=str(response.get("order_id", f"PROBE-{side}")),
            symbol=self.symbol, venue=self.venue, side=side,
            price=float(price), quantity=pre.quantity,
            ts=str(response.get("fill_ts", "")), quote=quote,
            contemporaneous=quote is not pre.quote)
        result.executions.append(execution)
        if self.monitor is not None:
            self.monitor.observe(execution)
        return execution
