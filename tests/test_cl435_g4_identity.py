"""F02 / CL-435: g4 holds a held-book member's quarter that the IDENTITY
reader (`series/sibling_identity.py`, CL-415) reads CONTRADICTED, even where
the CLOCK reader (`series/series_clock.py`) calls it pairable.

The plants are the three real shapes the row measured, on planted readers so
the tests read no live cache:
  * COHR.US: three scattered quarters (2021Q2, 2021Q4, 2022Q1), the member
    stays measured outside them;
  * UNI-USD.CC: one contiguous run (2024Q3..2025Q1) covering every date the
    clock pairs, so the member reads unmeasured, the cause named;
  * CYBER-USD.CC: four quarters (2024Q2, 2024Q3, 2025Q1, 2026Q2).
Each plant is read against its unplanted twin (identity None, or a reading
with no CONTRADICTED quarter), which pairs every date.
"""
from __future__ import annotations

import datetime as dt
import types

from adaptive_apex.research import g4_clock as GC
from adaptive_apex.series import sibling_identity as SI

UTC = dt.timezone.utc


def _clock_reader():
    """A planted CL-410 reader: every date ALIGNED, closes at 21:00 UTC."""
    def reading_for(symbol):
        return types.SimpleNamespace(symbol=symbol, source={"close_rule": "planted 21:00"},
                                     periods=[types.SimpleNamespace(close_rule="planted 21:00")])

    def align(pairs, reading, kind="return"):
        assert kind == "return"
        return types.SimpleNamespace(pairs=list(pairs), held=[], moved=0)

    def anchor_close_utc(symbol, day):
        day = dt.date.fromisoformat(str(day)[:10])
        return dt.datetime.combine(day, dt.time(21), tzinfo=UTC)
    return reading_for, align, anchor_close_utc


def _quarter(period):
    y, q = int(period[:4]), int(period[-1])
    start = dt.date(y, 3 * q - 2, 1)
    end = (dt.date(y + (q == 4), 1 if q == 4 else 3 * q + 1, 1) - dt.timedelta(days=1))
    return start.isoformat(), end.isoformat()


def _identity(contradicted, first="2020Q4", last="2026Q3"):
    """A planted identity reading: every quarter from `first` to `last`,
    CONTRADICTED where listed, else CONSISTENT."""
    def periods():
        y, q = int(first[:4]), int(first[-1])
        while f"{y}Q{q}" <= last:
            yield f"{y}Q{q}"
            y, q = (y + 1, 1) if q == 4 else (y, q + 1)
    qs = [SI.QuarterIdentity(p, *_quarter(p), SI.CONTRADICTED if p in contradicted
                             else SI.CONSISTENT, {}) for p in periods()]

    def read(symbol):
        return SI.IdentityReading(symbol, False, qs)
    return read


def _weekdays(start, end):
    d, out = dt.date.fromisoformat(start), {}
    stop = dt.date.fromisoformat(end)
    i = 0
    while d <= stop:
        if d.weekday() < 5:
            out[d.isoformat()] = 0.001 * ((i % 7) - 3)
            i += 1
        d += dt.timedelta(days=1)
    return out


SHAPES = {
    "COHR.US": (("2021Q2", "2021Q4", "2022Q1"), ("2021-01-01", "2022-12-31")),
    "UNI-USD.CC": (("2024Q3", "2024Q4", "2025Q1"), ("2024-07-01", "2025-03-31")),
    "CYBER-USD.CC": (("2024Q2", "2024Q3", "2025Q1", "2026Q2"), ("2024-01-01", "2026-06-30")),
}


def _in(d, periods):
    return any(_quarter(p)[0] <= d <= _quarter(p)[1] for p in periods)


def test_each_real_shape_holds_its_contradicted_quarters_against_the_twin():
    for sym, (bad, (lo, hi)) in SHAPES.items():
        rets = _weekdays(lo, hi)
        twin = GC.clock_one(rets, sym, reader=_clock_reader(), identity=_identity(()))
        none = GC.clock_one(rets, sym, reader=_clock_reader())
        planted = GC.clock_one(rets, sym, reader=_clock_reader(), identity=_identity(bad))
        assert len(twin.returns) == len(none.returns) == len(rets), sym
        assert twin.identity_held == 0 and none.identity_held == 0
        assert not any(_in(d, bad) for d in planted.returns), sym
        assert planted.identity_held > 0 and len(planted.returns) == len(rets) - planted.identity_held
        if planted.state != "unmeasured":
            for p in bad:
                assert p in planted.reason
        assert "CL-435" in planted.reason


def test_a_run_covering_every_date_makes_the_member_unmeasured_and_says_why():
    bad, (lo, hi) = SHAPES["UNI-USD.CC"]
    mc = GC.clock_one(_weekdays(lo, hi), "UNI-USD.CC", reader=_clock_reader(),
                      identity=_identity(bad))
    assert mc.state == "unmeasured" and mc.returns == {}
    assert "identity" in mc.reason and "ANOTHER INSTRUMENT" in mc.reason


def test_the_first_date_after_a_contradicted_run_is_held():
    bad, (lo, hi) = SHAPES["COHR.US"]
    rets = _weekdays(lo, hi)
    mc = GC.clock_one(rets, "COHR.US", reader=_clock_reader(), identity=_identity(bad))
    order = sorted(rets)
    for a, b in zip(order, order[1:]):
        if _in(a, bad) and not _in(b, bad):
            assert b not in mc.returns, b
    # and the first date of a later CONSISTENT quarter not after a held run stays
    assert "2021-01-04" in mc.returns


def test_the_held_dates_get_no_window():
    bad, (lo, hi) = SHAPES["CYBER-USD.CC"]
    mc = GC.clock_one(_weekdays(lo, hi), "CYBER-USD.CC", reader=_clock_reader(),
                      identity=_identity(bad))
    assert mc.windows is not None
    assert set(mc.windows) <= set(mc.returns)
    assert not any(_in(d, bad) for d in mc.windows)


def test_member_clocks_reads_identity_and_a_candidate_clock_does_not():
    bad, (lo, hi) = SHAPES["COHR.US"]
    rets = _weekdays(lo, hi)
    book = [("m", rets, 1.0)]
    clocks = GC.member_clocks(book, {"m": "COHR.US"}, reader=_clock_reader(),
                              identity=_identity(bad))
    assert clocks["m"].identity_held > 0
    cand = GC.clock_one(rets, "COHR.US", reader=_clock_reader())
    assert cand.identity_held == 0 and len(cand.returns) == len(rets)


def test_an_identity_reader_that_raises_is_named_and_the_member_unmeasured():
    def boom(symbol):
        raise RuntimeError("planted identity failure")
    mc = GC.clock_one(_weekdays("2021-01-01", "2021-03-31"), "COHR.US",
                      reader=_clock_reader(), identity=boom)
    assert mc.state == "unmeasured" and "planted identity failure" in mc.reason


def test_an_unloadable_identity_reader_makes_every_member_unmeasured(monkeypatch):
    monkeypatch.setattr(GC, "IDENTITY_MODULE", "adaptive_apex.series.no_such_module")
    book = [("m", _weekdays("2021-01-01", "2021-03-31"), 1.0)]
    clocks = GC.member_clocks(book, {"m": "COHR.US"}, reader=_clock_reader())
    assert clocks["m"].state == "unmeasured" and "identity reader" in clocks["m"].reason


def test_no_identity_reading_holds_nothing():
    rets = _weekdays("2021-01-01", "2021-03-31")
    mc = GC.clock_one(rets, "COHR.US", reader=_clock_reader(), identity=lambda s: None)
    assert mc.identity_held == 0 and len(mc.returns) == len(rets)
