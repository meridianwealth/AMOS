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
