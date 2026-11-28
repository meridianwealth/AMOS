"""The 2026-09-17 probe ruling: ONE round trip on SGLN at a £1,200 bound,
judged against the LONDON session. Ruled by Hussain in session ("let's
just do one fill and measure the costs" / "ruling sgln.L").

Every test here guards real money: the ruling names its instrument, its
bound and its count, and the probe must refuse anything outside them —
while the 2026-08-07 ruling (£100, ISUS-era, New York session) stays
exactly as it was.
"""

from __future__ import annotations

from datetime import datetime, timezone

import pytest

from adaptive_apex.runtime.execution_probe import (
    PROBE_COUNT_AUTHORISED, PROBE_NOTIONAL_LIMIT_GBP, PROBE_RULINGS,
    ExecutionProbe)
from adaptive_apex.runtime.session_calendar import (
    KNOWN_GAPS_UK, SessionState, build_default_session_calendar,
    uk_market_holidays)

LONDON_MORNING = datetime(2026, 9, 17, 9, 0, tzinfo=timezone.utc)   # 10:00 BST
NY_CLOSED_LONDON_OPEN = LONDON_MORNING


class FakeSGLN:
    """SGLN quotes in GBX on LSE, around £43 a share."""

    def __init__(self, bid=4298.0, ask=4302.0, live=True):
        self._bid, self._ask, self._live = bid, ask, live
        self.submitted = []

    def is_session_live(self):
        return self._live

    def get_latest_market_event(self, symbol):
        return {"symbol": symbol, "venue": "ibkr", "ts": "t",
                "bid": self._bid, "ask": self._ask}

    def submit_order(self, request):
        self.submitted.append(request)
        px = 4302.0 if request["side"] == "BUY" else 4298.0
        return {"order_id": f"P-{request['side']}", "status": "FILLED",
                "filled": True, "avg_fill_price": px, "fill_ts": "t"}


def _probe(symbol="SGLN", **kw):
    return ExecutionProbe(FakeSGLN(), symbol,
                          session_calendar=build_default_session_calendar(),
                          ruling="2026-09-17", **kw)


def test_the_standing_ruling_is_untouched():
    assert PROBE_NOTIONAL_LIMIT_GBP == 100.0
    assert PROBE_COUNT_AUTHORISED == 3
    assert PROBE_RULINGS["2026-08-07"] == {
        "limit_gbp": 100.0, "count": 3, "symbols": None,
        "session_venue": "ibkr"}


def test_the_new_ruling_is_what_was_ruled():
    r = PROBE_RULINGS["2026-09-17"]
    assert r["limit_gbp"] == 1200.0 and r["count"] == 1
    assert r["symbols"] == ("SGLN",) and r["session_venue"] == "lse"


def test_the_ruling_authorises_sgln_only():
    with pytest.raises(ValueError, match="authorises"):
        _probe(symbol="ISUS")
    with pytest.raises(ValueError, match="authorises"):
        _probe(symbol="ISDW")


def test_an_unknown_ruling_date_is_refused():
    with pytest.raises(ValueError, match="no probe ruling"):
        ExecutionProbe(FakeSGLN(), "SGLN", ruling="2026-09-16")


def test_the_bound_is_the_rulings_and_cannot_be_raised():
    with pytest.raises(ValueError, match="exceeds"):
        _probe(notional_limit_gbp=1500.0)
    pre = _probe().preflight(LONDON_MORNING)
    # £43.02 a share: 27 shares = £1,161.54 fits; 28 would be £1,204.56.
    assert pre.quantity == 27
    assert pre.notional_gbp == pytest.approx(1161.54, abs=0.01)
    assert pre.notional_gbp <= 1200.0 and pre.ok


def test_a_london_morning_is_open_for_this_probe_and_shut_for_new_york():
    """The whole reason the ruling names its session: at 10:00 London the
    New York calendar says CLOSED, and the old venue key would have refused
    a London ETF for no reason of the venue's."""
    cal = build_default_session_calendar()
    assert cal.state_for("lse", NY_CLOSED_LONDON_OPEN) is SessionState.OPEN
    assert cal.state_for("ibkr", NY_CLOSED_LONDON_OPEN) is SessionState.CLOSED
    assert _probe().preflight(NY_CLOSED_LONDON_OPEN).venue_open


def test_the_london_calendar_closes_at_1630_and_on_its_holidays():
    cal = build_default_session_calendar()
    late = datetime(2026, 9, 17, 15, 45, tzinfo=timezone.utc)   # 16:45 BST
    assert cal.state_for("lse", late) is SessionState.CLOSED
    xmas = datetime(2026, 12, 25, 10, 0, tzinfo=timezone.utc)
    assert cal.state_for("lse", xmas) is SessionState.HOLIDAY
    # 2026: Christmas is a Friday, Boxing Day Saturday -> observed Monday 28.
    assert datetime(2026, 12, 28).date() in uk_market_holidays(2026)
    xmas_eve = datetime(2026, 12, 24, 12, 45, tzinfo=timezone.utc)
    assert cal.state_for("lse", xmas_eve) is SessionState.CLOSED   # 12:30 close
    assert any("Good Friday" in g for g in KNOWN_GAPS_UK)


def test_a_dry_run_submits_nothing_and_a_confirmed_run_does_the_round_trip():
    adapter = FakeSGLN()
    probe = ExecutionProbe(adapter, "SGLN",
                           session_calendar=build_default_session_calendar(),
                           ruling="2026-09-17")
    dry = probe.run(LONDON_MORNING, confirm=False)
    assert adapter.submitted == [] and dry.status == "PROBE_NOT_SUBMITTED"
    real = probe.run(LONDON_MORNING, confirm=True)
    assert [r["side"] for r in adapter.submitted] == ["BUY", "SELL"]
    assert real.status == "PROBE_OK" and len(real.executions) == 2
