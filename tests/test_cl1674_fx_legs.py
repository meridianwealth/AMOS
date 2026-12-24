"""F14 / CL-1674 (session A5, 2026-12-24): the USD legs every GBP conversion reads.

Plants (RED on 24806de25, before the fix) and their GREEN twins on the same path:

* P1/P2/P3 - `seam_repair.cache_usd_leg` read the direct `{CCY}USD` file whenever it
  existed, so a fresh `USD{CCY}` sat behind a stale direct one; `cached_gbp_rate`
  then dated every CAD conversion by the stale leg.
* P4/P5 - nothing refreshed the legs: `aux_feeds.FEEDS` carried no fx feed, so
  `GBPUSD` and `USDGBP` both stood at 2026-12-08 on 2026-12-24
  (`research/data/R-CL1674/legs_2026-12-24.txt`).

Every world is a tmp directory; no test reads or writes a live store.
"""
import json
import os
from datetime import datetime, timezone

import pytest

from adaptive_apex.series.seam_repair import cache_usd_leg
from adaptive_apex.testing.budget_estimator import cached_gbp_rate


def _series(cache, pair, rows):
    os.makedirs(cache, exist_ok=True)
    with open(os.path.join(cache, f"{pair}_FOREX_daily.csv"), "w", encoding="utf-8") as fh:
        fh.write("date,value\n")
        for d, v in rows:
            fh.write(f"{d},{v}\n")
    with open(os.path.join(cache, f"{pair}_FOREX_daily.provenance.json"), "w", encoding="utf-8") as fh:
        json.dump({"symbol": f"{pair}.FOREX", "last": rows[-1][0]}, fh)


def _days(start_day, n, value):
    return [(f"2026-12-{d:02d}", value) for d in range(start_day, start_day + n)]


# ---------------------------------------------------------------- the reader

def test_p1_a_fresher_inverse_leg_is_read_over_a_stale_direct_one(tmp_path):
    c = str(tmp_path)
    _series(c, "CADUSD", _days(1, 8, 0.73))            # newest 2026-12-08
    _series(c, "USDCAD", _days(1, 23, 1.37))           # newest 2026-12-23
    got = cache_usd_leg(c)("CAD")
    assert max(got[0]) == "2026-12-23"
    assert got[0]["2026-12-23"] == pytest.approx(1 / 1.37)


def test_p2_leg_symbol_names_the_file_read(tmp_path):
    c = str(tmp_path)
    _series(c, "CADUSD", _days(1, 8, 0.73))
    _series(c, "USDCAD", _days(1, 23, 1.37))
    leg = cache_usd_leg(c)
    assert leg.leg_symbol("CAD") == "USDCAD.FOREX"


def test_p3_a_cad_conversion_is_dated_by_the_fresher_leg(tmp_path):
    c = str(tmp_path)
    _series(c, "CADUSD", _days(1, 8, 0.73))
    _series(c, "USDCAD", _days(1, 23, 1.37))
    _series(c, "GBPUSD", _days(1, 23, 1.27))
    fx, why = cached_gbp_rate("CAD", on="2026-12-23", cache_dir=c)
    assert fx is not None, why
    assert fx.as_of == "2026-12-23"
    assert fx.rate == pytest.approx((1 / 1.37) / 1.27)


def test_t1_a_tie_reads_the_direct_leg_as_before(tmp_path):
    c = str(tmp_path)
    _series(c, "CADUSD", _days(1, 23, 0.73))
    _series(c, "USDCAD", _days(1, 23, 1.37))
    leg = cache_usd_leg(c)
    assert leg("CAD")[0]["2026-12-23"] == pytest.approx(0.73)
    assert leg.leg_symbol("CAD") == "CADUSD.FOREX"


def test_t2_a_fresher_direct_leg_is_read_and_a_lone_inverse_still_serves(tmp_path):
    c = str(tmp_path)
    _series(c, "CHFUSD", _days(1, 23, 1.25))
    _series(c, "USDCHF", _days(1, 8, 0.80))
    _series(c, "USDSGD", _days(1, 23, 1.30))
    leg = cache_usd_leg(c)
    assert max(leg("CHF")[0]) == "2026-12-23" and leg.leg_symbol("CHF") == "CHFUSD.FOREX"
    assert leg("SGD")[0]["2026-12-23"] == pytest.approx(1 / 1.30)
    assert leg.leg_symbol("SGD") == "USDSGD.FOREX"
    assert leg("NOK") is None and leg.leg_symbol("NOK") is None


# ---------------------------------------------------------------- the feed

def test_p4_the_sweep_carries_a_feed_for_the_fx_legs():
    from adaptive_apex.data_vendors import aux_feeds as af
    assert "fx_legs" in {f.name for f in af.FEEDS}


def _feed_world(tmp_path, monkeypatch):
    from adaptive_apex.data_vendors import aux_feeds as af
    from adaptive_apex.data_vendors import market_data as md
    cache = os.path.join(str(tmp_path), "data", "cache")
    _series(cache, "GBPUSD", _days(1, 8, 1.29))        # stale
    _series(cache, "USDGBP", _days(1, 8, 0.775))       # stale
    _series(cache, "USDCAD", _days(1, 23, 1.37))       # fresh
    asked = []

    def fake_get_daily(spec, *, fetched_on, refresh=False, **_kw):
        asked.append((spec["symbol"], fetched_on, refresh))
        if spec["symbol"] == "USDJPY.FOREX":
            raise RuntimeError("vendor down")
        return []

    monkeypatch.setattr(md, "get_daily", fake_get_daily)
    monkeypatch.setattr(af, "_read_verification", lambda pairs: {"asked": sorted(s for s, _ in pairs)})
    return af, asked


def test_p5_stale_gbp_legs_are_fetched_again_through_the_daily_door(tmp_path, monkeypatch):
    af, asked = _feed_world(tmp_path, monkeypatch)
    now = datetime(2026, 12, 24, 6, 0, tzinfo=timezone.utc)
    out = af.produce_fx_legs(str(tmp_path), now)
    syms = {s for s, _, _ in asked}
    assert {"GBPUSD.FOREX", "USDGBP.FOREX"} <= syms
    assert all(r is True and d == "2026-12-24" for _, d, r in asked)
    assert out["refreshed"] >= 2


def test_t3_a_fresh_leg_is_not_asked_and_a_failed_fetch_is_a_row_not_a_raise(tmp_path, monkeypatch):
    af, asked = _feed_world(tmp_path, monkeypatch)
    now = datetime(2026, 12, 24, 6, 0, tzinfo=timezone.utc)
    out = af.produce_fx_legs(str(tmp_path), now)
    syms = [s for s, _, _ in asked]
    assert "USDCAD.FOREX" not in syms                       # fresh: not asked
    assert "USDJPY.FOREX" in syms                           # none cached: the declared cross
    assert out["failed"] == 1 and "USDJPY" in out["failed_sample"]
    assert out["already_fresh"] >= 1


def test_t4_the_currencies_are_the_declared_crosses_plus_gbp():
    from adaptive_apex.data_vendors import aux_feeds as af
    from adaptive_apex.research.cell_cost import _FX_PER_USD_SERIES
    assert set(af._fx_legs()) == set(_FX_PER_USD_SERIES) | {"GBP"}
