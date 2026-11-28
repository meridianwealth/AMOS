"""CL-415 (F03): one symbol's daily and 1h files — the same instrument, quarter by quarter.

`adaptive_apex/series/sibling_identity.py` and its station-1 check
`sibling_identity` (SHADOW). Small synthetic worlds; the full simulation is
`scripts/mc_cl415_sibling_identity.py`.
"""
from __future__ import annotations

import datetime as dt
import math

import numpy as np
import pytest

from adaptive_apex.research import data_gate as dg
from adaptive_apex.research import gate_authority as ga
from adaptive_apex.research.data_defects import Reading
from adaptive_apex.series import sibling_identity as si

START = dt.datetime(2021, 1, 4, tzinfo=dt.timezone.utc)       # a Monday
DAYS = 400


@pytest.fixture(autouse=True)
def _no_plant():
    si.PLANT = None
    si._MEMO.clear()
    yield
    si.PLANT = None
    si._MEMO.clear()


def _path(seed, sigma_day, p0):
    rng = np.random.default_rng(seed)
    z = rng.standard_normal(DAYS * 24) * sigma_day / math.sqrt(24)
    return p0 * np.exp(np.cumsum(z))


def _h1(prices):
    return [((START + dt.timedelta(hours=h)).strftime("%Y-%m-%d %H:%M"), float(v))
            for h, v in enumerate(prices)]


def _daily_from(prices, sym, *, scale=1.0, other=None, from_day=0):
    """Daily closes at the series' ruled close, taken from `prices` (or from
    `other` on and after `from_day`), times `scale`."""
    rows = []
    for d in range(DAYS - 1):
        day = (START + dt.timedelta(days=d)).date()
        if sym.endswith(".FOREX") and day.weekday() >= 5:
            continue
        c = si._sc.anchor_close_utc(sym, day)
        h = int((c - START).total_seconds() // 3600) - 1
        if not 0 <= h < DAYS * 24:
            continue
        src = other if (other is not None and d >= from_day) else prices
        rows.append((day.isoformat(), float(src[h]) * scale))
    return rows


def test_one_instrument_reads_consistent_in_every_measured_quarter():
    p = _path(1, 0.04, 10.0)
    rd = si.read_identity("X.CC", _daily_from(p, "X.CC"), _h1(p))
    t = rd.tally()
    assert t[si.CONTRADICTED] == 0 and t[si.CONSISTENT] >= 4


def test_a_ticker_collision_reads_contradicted_and_the_venue_names_the_file():
    p, q = _path(2, 0.04, 10.0), _path(3, 0.04, 0.01)
    d = _daily_from(p, "X.CC", other=q)
    h = _h1(p)
    rd = si.read_identity("X.CC", d, h)
    assert rd.tally()[si.CONSISTENT] == 0 and rd.tally()[si.CONTRADICTED] >= 4
    assert rd.witness is None and "UNDETERMINED" in rd.witness_detail
    ref_day = (START + dt.timedelta(days=300)).date().isoformat()
    ref = (ref_day, float(p[300 * 24 + 12]))
    rd2 = si.read_identity("X.CC", d, h, reference=ref)
    assert rd2.witness == si.INTRADAY
    assert si.station_reading(rd2, "1d", None, None).value >= 4
    assert si.station_reading(rd2, "1h", None, None).value == 0.0


def test_a_partial_collision_is_located_in_its_own_quarters():
    p, q = _path(4, 0.04, 10.0), _path(5, 0.04, 0.01)
    brk = 200
    rd = si.read_identity("X.CC", _daily_from(p, "X.CC", other=q, from_day=brk), _h1(p))
    cut = (START + dt.timedelta(days=brk)).date().isoformat()
    before = [x for x in rd.quarters if x.end < cut and x.verdict != si.UNMEASURED]
    after = [x for x in rd.quarters if x.start >= cut and x.verdict != si.UNMEASURED]
    assert before and all(x.verdict == si.CONSISTENT for x in before)
    assert after and all(x.verdict == si.CONTRADICTED for x in after)


def test_a_unit_step_on_a_no_action_class_is_caught_by_level_and_missed_without_it():
    p = _path(6, 0.005, 0.5)
    d, h = _daily_from(p, "X.FOREX", scale=1000.0), _h1(p)
    assert si.read_identity("X.FOREX", d, h).tally()[si.CONSISTENT] == 0
    si.PLANT = "nolevel"
    assert si.read_identity("X.FOREX", d, h).tally()[si.CONTRADICTED] == 0


def test_an_adjusted_equity_level_gap_is_not_evidence():
    p = _path(7, 0.015, 100.0)
    d, h = _daily_from(p, "X.US", scale=1 / 4), _h1(p)      # adjusted daily, unadjusted 1h
    assert si.read_identity("X.US", d, h).tally()[si.CONTRADICTED] == 0
    si.PLANT = "levelforequity"
    assert si.read_identity("X.US", d, h).tally()[si.CONTRADICTED] > 0


def test_every_quarter_of_the_daily_file_carries_exactly_one_verdict():
    p = _path(8, 0.04, 10.0)
    d = _daily_from(p, "X.CC")
    rd = si.read_identity("X.CC", d, _h1(p[: 24 * 100]))      # the 1h covers 100 days only
    assert len(rd.quarters) == len({si._sc.quarter_of(k) for k, _ in d})
    assert all(x.verdict in si.VERDICTS for x in rd.quarters)
    assert rd.tally()[si.UNMEASURED] > 0


def test_station_reading_names_what_it_cannot_answer():
    assert si.station_reading(None, "15m", None, None).value is None
    assert "daily vs 1h" in si.station_reading(None, "15m", None, None).why
    assert si.station_reading(None, "1d", None, None).value is None
    p = _path(9, 0.04, 10.0)
    rd = si.read_identity("X.CC", _daily_from(p, "X.CC"), _h1(p))
    far = si.station_reading(rd, "1d", "2030-01-01", "2030-06-30")
    assert far.value is None and "inside the judged span" in far.why
    assert si.station_reading(rd, "1d", None, None).value == 0.0


def test_the_gate_records_the_finding_in_shadow_and_refuses_nothing_on_it():
    reg = ga.load(".")
    spec = reg.spec("sibling_identity")
    assert spec.state_at("1d")[0] == ga.SHADOW
    closes = [(f"2024-{1 + i // 28:02d}-{1 + i % 28:02d}", 100.0 + i) for i in range(300)]
    bad = Reading("sibling_identity", 4.0, "4 of 4 quarters read different instruments")
    d = dg.decide(instrument="X@1d", symbol="X.CC", interval="1d", dated_closes=closes,
                  window_bars=60, interval_seconds=86400, registry=reg, sibling=bad)
    f = next(x for x in d.findings if x.check == "sibling_identity")
    assert f.breach is True and f.state == ga.SHADOW
    assert f in d.would_refuse and (d.refused_by is None or d.refused_by.check != "sibling_identity")
    d0 = dg.decide(instrument="X@1d", symbol="X.CC", interval="1d", dated_closes=closes,
                   window_bars=60, interval_seconds=86400, registry=reg)
    assert not any(x.check == "sibling_identity" for x in d0.findings)


def test_the_creation_gate_reads_the_pair_from_the_cache_and_never_raises(tmp_path):
    from adaptive_apex.research import creation_gate as cg
    cache = tmp_path / "data" / "cache"
    cache.mkdir(parents=True)
    p, q = _path(10, 0.04, 10.0), _path(11, 0.04, 0.01)
    d = _daily_from(p, "X-USD.CC", other=q)
    (cache / "X-USD_CC_daily.csv").write_text(
        "date,value\n" + "".join(f"{k},{v}\n" for k, v in d), encoding="utf-8")
    (cache / "X-USD_CC_1h.csv").write_text(
        "datetime,close\n" + "".join(f"{k},{v}\n" for k, v in _h1(p)), encoding="utf-8")
    got = cg._sibling(str(tmp_path), "X-USD.CC", "1d", d)
    assert got.value and got.value >= 4
    none = cg._sibling(str(tmp_path / "nowhere"), "X-USD.CC", "1d", d)
    assert none.value is None and none.why


def test_a_refetched_file_is_a_new_reading(tmp_path):
    cache = tmp_path
    p, q = _path(12, 0.04, 10.0), _path(13, 0.04, 0.01)
    h = cache / "Y-USD_CC_1h.csv"
    h.write_text("datetime,close\n" + "".join(f"{k},{v}\n" for k, v in _h1(p)), encoding="utf-8")
    dp = cache / "Y-USD_CC_daily.csv"
    dp.write_text("date,value\n" + "".join(f"{k},{v}\n" for k, v in _daily_from(p, "Y-USD.CC", other=q)),
                  encoding="utf-8")
    first = si.reading_for("Y-USD.CC", cache_dir=cache, daily_path=dp)
    assert first.tally()[si.CONTRADICTED] > 0
    dp.write_text("date,value\n" + "".join(f"{k},{v}\n" for k, v in _daily_from(p, "Y-USD.CC"))
                  + "", encoding="utf-8")
    import os
    os.utime(dp, ns=(1, 2_000_000_000_000_000_000))
    again = si.reading_for("Y-USD.CC", cache_dir=cache, daily_path=dp)
    assert again.tally()[si.CONTRADICTED] == 0


def test_a_collision_within_ln3_is_caught_by_the_variance_ratio_alone():
    """A different instrument at 2x the level (ln 2 < ln 3): only the track
    route sees it — L is a random walk, not stationary noise."""
    p, q = _path(14, 0.04, 10.0), _path(15, 0.04, 20.0)
    d, h = _daily_from(p, "X.CC", other=q), _h1(p)
    t = si.read_identity("X.CC", d, h).tally()
    assert t[si.CONTRADICTED] >= 3 and t[si.CONTRADICTED] > t[si.CONSISTENT]
    si.PLANT = "notrack"
    assert si.read_identity("X.CC", d, h).tally()[si.CONTRADICTED] == 0


def test_the_station_reads_the_series_it_judges_not_the_raw_file(tmp_path):
    """A seam the loop repaired must not read as a collision: the judged side
    is the series handed in, the other side the cached sibling."""
    from adaptive_apex.research import creation_gate as cg
    cache = tmp_path / "data" / "cache"
    cache.mkdir(parents=True)
    p = _path(16, 0.005, 0.5)
    good = _daily_from(p, "Z.FOREX")
    raw = [(k, v * (1000.0 if i >= len(good) // 2 else 1.0)) for i, (k, v) in enumerate(good)]
    (cache / "Z_FOREX_daily.csv").write_text(
        "date,value\n" + "".join(f"{k},{v}\n" for k, v in raw), encoding="utf-8")
    (cache / "Z_FOREX_1h.csv").write_text(
        "datetime,close\n" + "".join(f"{k},{v}\n" for k, v in _h1(p)), encoding="utf-8")
    assert cg._sibling(str(tmp_path), "Z.FOREX", "1d", raw).value > 0
    assert cg._sibling(str(tmp_path), "Z.FOREX", "1d", good).value == 0.0
