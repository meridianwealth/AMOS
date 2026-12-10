"""F199 / CL-58 survivorship (b), part (b): the point-in-time companion
(`adaptive_apex/research/pit_companion.py`), on a PLANTED provider. The suite never reads the live
breadth cache.

PLANTS (RED before the build: no companion existed, so a trend replay on a US equity carried no
population figure and a departed member could not be counted):
  * a member that DEPARTED inside the window is in the average, haircut while held, and counted;
  * a roster member with no prices is NAMED as a gap and never silently dropped;
  * a cache that ends before the window's end reads DEFERRED, never a narrowed figure;
  * the judged replay block of a trend family on a US equity carries the companion.
GREEN TWINS: a crypto or non-trend replay reads not_applicable; a second look at a key reads the
ledger row (one look per key); the engine equals the shipped replay_window (step 3b's I0).
"""
from __future__ import annotations

import math
import random
import tempfile
from datetime import date, timedelta

import scripts.run_specifications as rs
from adaptive_apex.research import pit_companion as pc
from adaptive_apex.research import pit_replay as pr

FAMILY = "ts_momentum"


def _walk(n, seed, start=date(2016, 1, 1)):
    rng, px, out = random.Random(seed), 100.0, []
    for i in range(n):
        px *= math.exp(rng.gauss(0.0004, 0.012))
        out.append(((start + timedelta(days=i)).isoformat(), px))
    return out


class Planted:
    """Three members on the window start; GONE departs mid-window; NOPX has no prices."""

    def __init__(self, end_cut=None):
        self.series = {"AAA": _walk(1500, 1), "BBB": _walk(1500, 2)}
        gone = _walk(1500, 3)
        self.series["GONE"] = gone[:1350]                      # stops inside the window
        if end_cut:
            self.series = {k: [x for x in v if x[0] <= end_cut] for k, v in self.series.items()}

    def roster(self, as_of):
        return frozenset({"AAA", "BBB", "GONE", "NOPX"})

    def departures(self, start, end):
        return frozenset({"GONE"})

    def all_series(self):
        return self.series

    def last_date(self):
        return max(v[-1][0] for v in self.series.values())


WS, WE = "2019-01-01", "2020-01-31"
P = dict(rs.GRIDS[FAMILY][1])


def test_plant_departed_member_is_averaged_and_counted():
    r = pc.compute(FAMILY, P, WS, WE, Planted())
    assert r["state"] == pc.SERVED, r
    assert r["departed_in_window"] == 1 and r["served"] == 3
    assert r["averaged"] == 3 and r["population_mean_sharpe"] is not None


def test_plant_member_without_prices_is_named_not_dropped():
    r = pc.compute(FAMILY, P, WS, WE, Planted())
    assert r["vendor_gaps"] == 1 and r["vendor_gap_names"] == ["NOPX"] and r["narrowed"] is True


def test_plant_short_cache_is_deferred():
    r = pc.compute(FAMILY, P, WS, WE, Planted(end_cut="2019-12-31"))
    assert r["state"] == pc.DEFERRED and "before the window's end" in r["reason"]


def test_twin_not_applicable_off_scope_and_one_look_per_key(tmp_path):
    led = tmp_path / "pit_companions.jsonl"
    assert pc.companion(FAMILY, "BTC-USD.CC", P, WS, WE, ledger=led, provider=Planted())["state"] \
        == pc.NOT_APPLICABLE
    assert pc.companion("rsi_reversion", "AAA.US", P, WS, WE, ledger=led,
                        provider=Planted())["state"] == pc.NOT_APPLICABLE
    a = pc.companion(FAMILY, "AAA.US", P, WS, WE, ledger=led, provider=Planted(), on="2026-11-18")
    b = pc.companion(FAMILY, "BBB.US", P, WS, WE, ledger=led, provider=None)
    assert a["state"] == pc.SERVED and b.get("looked_up") is True
    assert b["population_mean_sharpe"] == a["population_mean_sharpe"]
    assert pc.companion(FAMILY, "AAA.US", P, WS, "2020-02-15", ledger=led, provider=None)["state"] \
        == pc.DEFERRED                                        # no provider: deferred, never live


def test_twin_engine_equals_the_shipped_replay_window():
    worst = 0.0
    for seed in range(5):
        s = _walk(1100, 100 + seed)
        pos, p = [], 0
        for i in range(rs.WARMUP, len(s)):
            p = rs.SINGLE[FAMILY](s, i, dict(P), p)
            pos.append(p)
        sb, eb = 800, len(s)
        mine, _, _ = pc.engine(s, pos, sb, eb, warm=rs.WARMUP, delta=0.0, departed=False)
        with tempfile.TemporaryDirectory(prefix="f199_cmp_") as td:
            r = pr.replay_window(strategy_id="I0", family=FAMILY, instrument="X", candidate=P,
                                 candidate_basis="dev-chosen", series=s, dev_n=sb - rs.WARMUP,
                                 cost_side=pc.COST_SIDE, positions=pos, regime_labels={},
                                 admissibility=pr.admissibility(None, first_look_on=None),
                                 replay_store_dir=td)
        if mine is not None and r.paper_sharpe is not None:
            worst = max(worst, abs(mine - r.paper_sharpe))
    assert worst < 1e-6


def test_plant_judged_trend_replay_on_us_equity_carries_the_companion(tmp_path):
    from tests.test_cl721_replay_wiring import _kw, _series
    b = pr.replay_judged(**_kw(tmp_path, _series(), family=FAMILY, params=P,
                               convention_candidate=P, companion_provider=Planted()))
    c = b["companion"]
    # the planted cache ends 2020-02-08 (1,500 days from 2016-01-01), before this 2020-2022 window ends: deferred, never narrowed
    assert c["state"] == pc.DEFERRED and c["key"].startswith(FAMILY + "|")
    assert "price cache ends 2020-02-08" in c["reason"]


# ---- F313 / CL-1366: the companion on the live judge's own objects ------------------------------
# PLANTS (RED on 7eb69135): a STATION's params raised KeyError 'N' (the point rule run on the station
# dict) and read FAILED; an intraday window end on a day the cache covers read DEFERRED (a timestamp
# compared as text with a date). GREEN TWINS: the averaged engine IS the point engine on a 0/1 path
# (I1); a station without members is refused by name, never a point standing in.

STATION = {"station": {"members": ["N=126", "N=189", "N=252", "N=63"],
                       "member_params": [{"N": 126}, {"N": 189}, {"N": 252}, {"N": 63}],
                       "bets": [["N=126"], ["N=189"], ["N=252"], ["N=63"]],
                       "weighting": "members"}}


def test_plant_station_params_compute_the_averaged_position_never_keyerror(tmp_path):
    r = pc.compute(FAMILY, STATION, WS, WE, Planted())
    assert r["state"] == pc.SERVED, r
    assert r["object"] == "station" and r["averaged"] == 3 and r["departed_in_window"] == 1
    assert r["population_mean_sharpe"] is not None
    # not a member's figure and not the cited point's: the averaged object's own
    pts = {n: pc.compute(FAMILY, {"N": n}, WS, WE, Planted())["population_mean_sharpe"]
           for n in (63, 126, 189, 252)}
    assert all(abs(r["population_mean_sharpe"] - v) > 1e-9 for v in pts.values())
    # fix (3): a served station figure is appended to the ledger and read back by the next look
    led = tmp_path / "pit_companions.jsonl"
    a = pc.companion(FAMILY, "CHD.US", STATION, WS, WE, ledger=led, provider=Planted(), on="2026-12-10")
    b = pc.companion(FAMILY, "XYZ.US", STATION, WS, WE, ledger=led, provider=None)
    assert a["state"] == pc.SERVED and led.exists() and b.get("looked_up") is True
    assert b["population_mean_sharpe"] == a["population_mean_sharpe"]


def test_plant_window_end_stamp_on_a_covered_day_is_read_by_date():
    prov = Planted(end_cut="2020-01-31")              # the cache reaches the window end's own day
    r = pc.compute(FAMILY, P, WS, "2020-01-31 21:00", prov)
    assert r["state"] == pc.SERVED, r
    assert r["population_mean_sharpe"] == pc.compute(FAMILY, P, WS, WE, prov)["population_mean_sharpe"]
    # the day after the cache still defers, by date
    assert pc.compute(FAMILY, P, WS, "2020-02-01 14:30", prov)["state"] == pc.DEFERRED


def test_twin_averaged_engine_is_the_point_engine_on_a_01_path():
    worst = 0.0
    for seed in range(5):
        s = _walk(1100, 200 + seed)
        pos, p = [], 0
        for i in range(rs.WARMUP, len(s)):
            p = rs.SINGLE[FAMILY](s, i, dict(P), p)
            pos.append(p)
        tg = {s[rs.WARMUP + k][0]: float(x) for k, x in enumerate(pos)}
        for dep in (False, True):
            a, na, _ = pc.engine(s, pos, 800, len(s), warm=rs.WARMUP, delta=pc.DELTA, departed=dep)
            b, nb, _ = pc.averaged_engine(s, tg, 800, len(s), delta=pc.DELTA, departed=dep)
            worst = max(worst, abs(a - b), abs(na - nb))
    assert worst < 1e-12


def test_twin_station_without_members_is_refused_by_name():
    r = pc.compute(FAMILY, {"station": {"members": [], "member_params": []}}, WS, WE, Planted())
    assert r["state"] == pc.FAILED and "names no members" in r["reason"]
    assert "KeyError" not in r["reason"]


def test_plant_intraday_cell_reads_unmeasured_never_another_rules_figure(tmp_path):
    """PROVISIONAL R-CL1366-1 (I-a'): an intraday cell is in the ruling's scope but the cache is daily,
    so it reads UNMEASURED with its reason, is never appended, and is never `not_applicable`."""
    led = tmp_path / "pit_companions.jsonl"
    r = pc.companion(FAMILY, "GLD.US", STATION, "2019-01-01 17:30", "2020-01-31 21:00", ledger=led,
                     provider=Planted(), bar_size="1h")
    assert r["state"] == pc.UNMEASURED and "never a reading of none" in r["reason"]
    assert not led.exists()
    for b in ("1h", "5h", "15m", "1m", "5min"):
        assert pc.is_intraday(b), b
    for b in (None, "1d", "1w"):
        assert not pc.is_intraday(b), b
    # a daily cell is served as before
    assert pc.companion(FAMILY, "GLD.US", P, WS, WE, ledger=led, provider=Planted(),
                        bar_size="1d")["state"] == pc.SERVED
