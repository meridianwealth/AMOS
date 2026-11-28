"""The instrumented probe trade — open item #56, Option A.

Authorised by Hussain 2026-08-07: three probes, £100 bound each, running
outside `exposure_ladder` as an experiment rather than a trading decision.

**Every test here guards real money.** The bound is the whole of the authority,
so the tests that matter most are the ones asserting the probe refuses: over
the bound, without a live session, into a shut venue, on a one-sided quote.
"""

from __future__ import annotations

from datetime import datetime, timezone

import pytest

from adaptive_apex.runtime.execution_probe import (
    PROBE_COUNT_AUTHORISED,
    PROBE_NOT_SUBMITTED,
    PROBE_NOTIONAL_LIMIT_GBP,
    PROBE_OK,
    PROBE_REFUSED,
    PROBE_STRANDED,
    ExecutionProbe,
)
from adaptive_apex.runtime.execution_quality import ExecutionQualityMonitor
from adaptive_apex.runtime.session_calendar import build_default_session_calendar

OPEN_FRIDAY = datetime(2026, 8, 7, 15, 0, tzinfo=timezone.utc)   # 11:00 ET
CLOSED_NIGHT = datetime(2026, 8, 7, 3, 0, tzinfo=timezone.utc)


class FakeAdapter:
    """Quotes in GBX, as IBKR does for ISUS — §32's fills were 7681/7668."""

    def __init__(self, bid=7674.0, ask=7686.0, live=True, fills=None):
        self._bid, self._ask, self._live = bid, ask, live
        self.submitted = []
        self._fills = fills if fills is not None else {"BUY": 7681.0,
                                                       "SELL": 7668.0}

    def is_session_live(self):
        return self._live

    def get_latest_market_event(self, symbol):
        return {"symbol": symbol, "venue": "ibkr", "ts": "2026-08-07T15:00:00Z",
                "bid": self._bid, "ask": self._ask}

    def submit_order(self, request):
        self.submitted.append(request)
        side = request["side"]
        price = self._fills.get(side)
        return {"order_id": f"P-{side}", "status": "FILLED" if price else "REJECTED",
                "filled": bool(price), "avg_fill_price": price,
                "fill_ts": "2026-08-07T15:00:0%d Z" % len(self.submitted)}


def _probe(adapter=None, **kw):
    return ExecutionProbe(adapter or FakeAdapter(), "ISUS",
                          session_calendar=build_default_session_calendar(),
                          **kw)


# --------------------------------------------------------- the authority itself

def test_the_authorised_bound_and_count_are_what_was_ruled():
    assert PROBE_NOTIONAL_LIMIT_GBP == 100.0
    assert PROBE_COUNT_AUTHORISED == 3


def test_a_bound_above_the_authorised_one_is_refused_at_construction():
    """The bound IS the authority. Raising it in code would be taking a ruling
    nobody gave."""
    with pytest.raises(ValueError):
        _probe(notional_limit_gbp=250.0)


def test_the_quantity_fits_inside_the_bound_and_is_never_rounded_up():
    pre = _probe().preflight(OPEN_FRIDAY)
    assert pre.quantity == 1, "one share at £76.86; two would be £153.72"
    assert pre.notional_gbp == pytest.approx(76.86, abs=0.01)
    assert pre.notional_gbp <= PROBE_NOTIONAL_LIMIT_GBP
    assert pre.ok and "preflight PASSED" in pre.summary()


def test_an_instrument_too_expensive_for_the_bound_is_refused_not_shrunk():
    """No whole quantity fits, so there is no probe to run — rather than a
    fractional one nobody authorised."""
    pre = _probe(FakeAdapter(bid=19_000.0, ask=19_100.0)).preflight(OPEN_FRIDAY)
    assert pre.quantity == 0 and not pre.ok
    assert any("BELOW_MINIMUM_SIZE" in r for r in pre.refusals())


# ------------------------------------------------------------- the refusals

def test_a_dead_session_refuses_before_anything_is_committed():
    """§32: a session lapsing between a filled buy and its sell would strand a
    real position."""
    adapter = FakeAdapter(live=False)
    result = _probe(adapter).run(OPEN_FRIDAY, confirm=True)
    assert result.status == PROBE_REFUSED
    assert adapter.submitted == []
    assert any("SESSION_NOT_LIVE" in r for r in result.preflight.refusals())


def test_an_adapter_with_no_liveness_probe_is_treated_as_not_live():
    """§32's finding was that a session reports authenticated and is not.
    Assuming health from silence is the error that cost three attempts."""
    class NoProbe(FakeAdapter):
        is_session_live = None

    adapter = NoProbe()
    adapter.is_session_live = None
    assert _probe(adapter).preflight(OPEN_FRIDAY).session_live is False


def test_a_shut_venue_refuses():
    result = _probe().run(CLOSED_NIGHT, confirm=True)
    assert result.status == PROBE_REFUSED
    assert any("VENUE_NOT_OPEN" in r for r in result.preflight.refusals())


def test_a_one_sided_quote_refuses():
    """Two of §32's three failed attempts were exactly this — both sides
    returned as empty strings."""
    adapter = FakeAdapter(bid=0.0)
    result = _probe(adapter).run(OPEN_FRIDAY, confirm=True)
    assert result.status == PROBE_REFUSED
    assert adapter.submitted == []
    assert any("NO_TWO_SIDED_QUOTE" in r for r in result.preflight.refusals())


# ------------------------------------------------------------ confirm gating

def test_the_default_submits_nothing():
    """`confirm=False` is the default and no order leaves the building."""
    adapter = FakeAdapter()
    result = _probe(adapter).run(OPEN_FRIDAY)
    assert result.status == PROBE_NOT_SUBMITTED
    assert adapter.submitted == []
    assert "DRY RUN" in result.summary()


def test_confirming_runs_buy_then_sell_and_measures_both():
    adapter = FakeAdapter()
    monitor = ExecutionQualityMonitor()
    result = _probe(adapter, monitor=monitor).run(OPEN_FRIDAY, confirm=True)

    assert result.status == PROBE_OK
    assert [r["side"] for r in adapter.submitted] == ["BUY", "SELL"]
    assert len(result.executions) == 2
    # Each leg carries its own re-read quote, so neither borrows the other's.
    assert all(e.quote is not None for e in result.executions)
    assert monitor.check("ISUS").measurable == 2


def test_a_buy_that_does_not_fill_leaves_nothing_to_unwind():
    adapter = FakeAdapter(fills={"BUY": None, "SELL": 7668.0})
    result = _probe(adapter).run(OPEN_FRIDAY, confirm=True)
    assert result.status == PROBE_REFUSED
    assert [r["side"] for r in adapter.submitted] == ["BUY"], (
        "no sell may be sent for a position that was never opened")
    assert result.stranded is False


def test_a_failed_sell_after_a_filled_buy_is_reported_as_STRANDED():
    """**The one outcome that must never be summarised as a failed probe.**
    A real position is open with no liquidating order."""
    adapter = FakeAdapter(fills={"BUY": 7681.0, "SELL": None})
    result = _probe(adapter).run(OPEN_FRIDAY, confirm=True)

    assert result.status == PROBE_STRANDED
    assert result.stranded is True
    assert "HUMAN ACTION REQUIRED" in result.summary()
    assert "Position OPEN" in result.summary()


def test_the_probe_never_consults_the_exposure_ladder():
    """It is an experiment, not a trading decision, and it does not pretend to
    satisfy a ceiling it was excepted from. Ruled by Hussain 2026-08-07."""
    import inspect
    from adaptive_apex.runtime import execution_probe

    source = inspect.getsource(execution_probe)
    assert "exposure_ladder" not in source.replace(
        "runtime/exposure_ladder.py", "").replace(
        "`exposure_ladder`", ""), (
        "the probe must not call the ladder — being excepted from a control "
        "and quietly invoking it are different claims")
