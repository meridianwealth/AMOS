"""CL-287 (F84-QUOTE-SAMPLER-SESSION): the quote sampler counts a sample by the
SESSION its quote belongs to, not by the venue's grade alone.

The defect the realtime-only rule guarded against was a closed-market
indicative quote (CHF/ZAR, Sunday 2026-09-27, 274.4 bps). That is a SESSION
defect. Keyed on GRADE, the rule dropped every two-sided delayed quote taken
inside regular hours (17 AMD and 5 CHRW on 2026-09-30, read instead by
`spread_estimate.quote_rth_summary`) and would have counted a REALTIME quote
taken before the open (CHRW's locked 146.67 / 152.72 read 404 bps at 09:16 ET).

The plants (RED on 40a568f0) and their twin (GREEN there) go through the
sampler's own `run`, the shipped path. research/R-CL287-quote-sampler-session.md
is the reasoning.
"""

from __future__ import annotations

import calendar as _cal
import importlib.util
import json
import pathlib
import sys
import time

import pytest

REPO = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO))

from adaptive_apex.execution import quote_windows as qw   # noqa: E402
from adaptive_apex.execution import spread_estimate as se  # noqa: E402

FIXTURE = REPO / "tests" / "fixtures" / "ibkr_quote_spreads_us_2026-09-30.jsonl"


def _script():
    name = "ibkr_quote_spread"
    spec = importlib.util.spec_from_file_location(f"scripts.{name}",
                                                  REPO / "scripts" / f"{name}.py")
    mod = importlib.util.module_from_spec(spec)
    sys.modules[f"scripts.{name}"] = mod
    spec.loader.exec_module(mod)
    return mod


def _epoch(utc: str) -> float:
    return float(_cal.timegm(time.strptime(utc, "%Y-%m-%d %H:%M:%S")))


class _Resp:
    def __init__(self, payload, status=200):
        self._p, self.status_code = payload, status

    def json(self):
        return self._p

    def raise_for_status(self):
        if self.status_code >= 400:
            raise RuntimeError(f"http {self.status_code}")


class _Gateway:
    """An authenticated Client Portal gateway returning one fixed quote with a
    fixed field-6509 grade on every snapshot."""

    def __init__(self, bid, ask, grade):
        self.bid, self.ask, self.grade = bid, ask, grade

    def post(self, url, json=None, timeout=None):
        return _Resp({"authenticated": True})

    def get(self, url, params=None, timeout=None):
        if url.endswith("/marketdata/snapshot"):
            row = {"84": self.bid, "86": self.ask, "31": self.bid}
            if self.grade is not None:
                row["6509"] = self.grade
            return _Resp([row])
        return _Resp({})


def _run(tmp_path, monkeypatch, *, symbol, bid, ask, grade, utc, samples=3):
    mod = _script()
    monkeypatch.setattr(mod, "resolve_conid", lambda *a, **k: ("1", "stub"))
    t0 = _epoch(utc)
    rows = mod.run(on=utc[:10], symbols=[symbol], samples=samples, interval_s=0.0,
                   session=_Gateway(bid, ask, grade), base="https://gw", timeout=5,
                   configured={}, out_path=str(tmp_path / "q.jsonl"),
                   sleep=lambda _x: None, clock=lambda: t0)
    return rows[0]


# ------------------------------------------------------------------ plants

def test_plant_realtime_pre_open_us_quote_is_not_counted(tmp_path, monkeypatch):
    """CHRW's locked pre-open quote of 2026-09-30, graded REALTIME: 09:16 ET is
    before the 09:30 open, so it is not a regular-session spread whatever its
    grade. On 40a568f0 it was counted and the run's median read 404 bps."""
    r = _run(tmp_path, monkeypatch, symbol="CHRW.US", bid=146.67, ask=152.72,
             grade="RB", utc="2026-09-30 13:16:00")
    assert r["counted"] == 0, "a pre-open quote entered the statistic"
    assert r["median_spread_bps"] is None
    s = r["series"][0]
    assert s["realtime"] is True and s["counted"] is False
    assert s["in_session"] is False and s["session_state"] == "CLOSED"
    assert "CLOSED" in s["count_reason"]


def test_plant_delayed_in_session_us_quote_is_counted_as_delayed(tmp_path, monkeypatch):
    """AMD at 14:41 UTC on 2026-09-30, graded DELAYED: the quote is the NBBO of
    10:26 ET, inside regular hours. On 40a568f0 it was dropped with the
    closed-market ones. It is counted, and kept OUT of the realtime statistic."""
    r = _run(tmp_path, monkeypatch, symbol="AMD.US", bid=159.95, ask=160.05,
             grade="D", utc="2026-09-30 14:41:00")
    assert r["counted"] == 3 and r["counted_delayed"] == 3 and r["counted_realtime"] == 0
    assert r["delayed_median_spread_bps"] == pytest.approx(6.25, abs=0.01)
    assert r["median_spread_bps"] is None, "a delayed quote entered the realtime median"
    s = r["series"][0]
    assert s["counted"] is True and s["session_delay_minutes"] == 15
    assert s["session_read_at"] == "2026-09-30 14:26:00"


def test_twin_realtime_in_session_fx_quote_is_counted(tmp_path, monkeypatch):
    """The healthy path, identical on 40a568f0 and after: CHF/ZAR graded
    realtime inside the FX session is counted into the realtime statistic."""
    r = _run(tmp_path, monkeypatch, symbol="CHFZAR.FOREX", bid=21.270, ask=21.273,
             grade="RB", utc="2026-09-30 14:42:00")
    assert r["counted"] == 3
    assert r["median_spread_bps"] == pytest.approx(1.41, abs=0.01)
    assert all(s["counted"] for s in r["series"])


# ------------------------------------------------------------------ the rule's edges

def test_the_delay_shift_decides_the_session_not_the_stamp(tmp_path, monkeypatch):
    """Stamped 09:44 ET, a delayed quote is the NBBO of 09:29 ET: pre-open."""
    r = _run(tmp_path, monkeypatch, symbol="AMD.US", bid=159.95, ask=160.05,
             grade="D", utc="2026-09-30 13:44:00")
    assert r["counted"] == 0 and r["excluded_outside_session"] == 3
    assert r["series"][0]["session_read_at"] == "2026-09-30 13:29:00"


def test_a_us_market_holiday_is_not_a_session(tmp_path, monkeypatch):
    """Thanksgiving 2026-11-26, 10:00 ET, graded realtime: the calendar, not a
    fixed 09:30-16:00 window, decides it."""
    r = _run(tmp_path, monkeypatch, symbol="AMD.US", bid=159.95, ask=160.05,
             grade="RB", utc="2026-11-26 15:00:00")
    assert r["counted"] == 0
    assert r["series"][0]["session_state"] == "HOLIDAY"


def test_a_delayed_quote_with_no_delay_constant_is_not_counted(tmp_path, monkeypatch):
    """`.LSE` delayed: no delay is on the record for that venue, so the quote's
    time is unknown and the reason says so."""
    r = _run(tmp_path, monkeypatch, symbol="SGLN.LSE", bid=60.00, ask=60.06,
             grade="D", utc="2026-10-20 10:34:00")
    assert r["counted"] == 0
    assert "no delay" in r["series"][0]["count_reason"]
    assert r["series"][0]["in_session"] is False


def test_a_symbol_with_no_venue_calendar_is_not_counted(tmp_path, monkeypatch):
    """Bare `CHFZAR` resolves to no venue: its session cannot be read, so it is
    not counted, and the reason names the symbol form to use."""
    r = _run(tmp_path, monkeypatch, symbol="CHFZAR", bid=21.270, ask=21.273,
             grade="RB", utc="2026-10-01 11:56:00")
    assert r["counted"] == 0
    assert "no venue calendar" in r["series"][0]["count_reason"]
    assert r["session_unknown"], "the summary names why the session was unknown"


@pytest.mark.parametrize("grade", ["ZB", "P", None])
def test_frozen_snapshot_and_absent_grades_are_still_not_counted(tmp_path, monkeypatch, grade):
    """The 2026-09-27 rule stands: only realtime and delayed quotes carry a time."""
    r = _run(tmp_path, monkeypatch, symbol="CHFZAR.FOREX", bid=19.38010, ask=19.91930,
             grade=grade, utc="2026-09-30 14:42:00")
    assert r["counted"] == 0 and r["median_spread_bps"] is None
    assert r["delayed_median_spread_bps"] is None


def test_the_summary_names_its_count_rule(tmp_path, monkeypatch):
    r = _run(tmp_path, monkeypatch, symbol="CHFZAR.FOREX", bid=21.270, ask=21.273,
             grade="RB", utc="2026-09-30 14:42:00")
    assert r["count_rule"] == se.QUOTE_COUNT_RULE
    assert "CL-287" in r["basis"]


def test_a_one_sided_quote_in_session_is_not_counted(tmp_path, monkeypatch):
    r = _run(tmp_path, monkeypatch, symbol="AMD.US", bid=None, ask=160.05,
             grade="D", utc="2026-09-30 14:41:00")
    assert r["counted"] == 0
    assert r["series"][0]["count_reason"] == "one-sided"


# ------------------------------------------------------------------ consumers

def test_window_of_keeps_its_realtime_only_contract():
    """`quote_windows.window_of` feeds the G17 realtime band. A delayed sample
    that is now `counted` must not enter it."""
    series = [{"stamp": f"2026-09-30 14:{20 + i}:00", "bid": 159.95, "ask": 160.05,
               "spread_bps": 6.25, "counted": True, "realtime": False, "md_grade": "D"}
              for i in range(qw.MIN_SAMPLES)]
    assert qw.window_of({"symbol": "AMD.US", "run_on": "2026-09-30",
                         "series": series, "complete": True}) is None


def test_window_of_reads_old_rows_unchanged():
    """Rows written before CL-287 carry `counted` = realtime and two-sided; the
    added clause leaves every one of them as it was."""
    series = [{"stamp": f"2026-09-30 14:{20 + i}:00", "bid": 21.27, "ask": 21.273,
               "spread_bps": 1.41, "counted": True, "realtime": True, "md_grade": "R"}
              for i in range(qw.MIN_SAMPLES)]
    w = qw.window_of({"symbol": "CHFZAR.FOREX", "run_on": "2026-09-30",
                      "series": series, "complete": True})
    assert w is not None and w.n == qw.MIN_SAMPLES


def test_the_sampler_and_the_session_reader_agree_on_the_recorded_day():
    """CL-287's harm: the sampler and `quote_rth_summary` disagreed on what one
    run measured. Re-counted under the sampler's rule, the committed record of
    2026-09-30 gives the reader's own population and statistic."""
    rows = [json.loads(l) for l in FIXTURE.read_text(encoding="utf-8").splitlines() if l.strip()]
    for sym, n in (("AMD.US", 17), ("CHRW.US", 5)):
        reader = se.quote_rth_summary(rows, symbol=sym, run_on="2026-09-30", grade="D")
        kept = [s["spread_bps"] for r in rows if r["symbol"] == sym
                for s in r["series"]
                if s.get("two_sided") and s.get("spread_bps") is not None
                and se.quote_session(sym, str(s.get("md_grade") or ""), s["stamp"]).in_session]
        stats = se.quote_statistics(kept)
        assert len(kept) == reader.n == n
        assert stats["p90_spread_bps"] == reader.p90_bps
        assert stats["median_spread_bps"] == reader.median_bps
        assert stats["min_spread_bps"] == reader.min_bps


def test_quote_session_reads_the_grade_letter_only():
    """6509 is graded by its FIRST letter; the source letter after it does not
    bear on the quote's time."""
    a = se.quote_session("AMD.US", "D", "2026-09-30 14:41:00")
    b = se.quote_session("AMD.US", "DB", "2026-09-30 14:41:00")
    assert a.in_session and b.in_session and a.delay_minutes == b.delay_minutes == 15
