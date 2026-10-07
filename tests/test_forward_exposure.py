"""`L12 CR-FORWARD-EXPOSURE` — faults CL-08 and CL-63 (cluster F16).

Pins, each a way the forward record could lie:

* a loop-cycle snapshot is not a bar: repeats collapse, so the floor is met
  by BARS and the score cannot be manufactured by running the loop more
  often (CL-08's mechanism, both directions);
* a multi-leg strategy weights its LEGS equally, not its rows;
* the bars inside one step are observations, not one jump;
* annualisation follows the series' own calendar and the standard error
  travels with the number;
* exposure is a closed vocabulary, the worst leg names the period, and an
  engine fault is never read as a quiet rule (CL-63);
* family fade counts PERIODS, not rows, and does not read a fade from an
  engine that is down.
"""

from __future__ import annotations

import math
from datetime import date, timedelta

import pytest

from adaptive_apex.research.family_fade import member_trends, whole_family_fade
from adaptive_apex.testing import forward_exposure as fx
from adaptive_apex.testing.t1_paper import running_score_record, step_paper
from adaptive_apex.testing.telemetry_store import (
    StoreRefused, read_shape, write_exposure, write_period)


def _d(i: int) -> str:
    return str(date(2026, 1, 1) + timedelta(days=i))


def _bars(n, sid="S", *, repeats=1, seed_ret=0.003):
    """n daily bars with alternating returns, each snapshot written
    `repeats` times — the T1 runner's per-cycle shape."""
    rows, eq = [], 1.0
    for i in range(n):
        eq *= 1.0 + (seed_ret if i % 3 else -seed_ret * 1.5)
        for _ in range(repeats):
            rows.append({"strategy_id": sid, "last_date": _d(i), "equity": eq})
    return rows


class TestBarsNotRows:
    def test_repeats_do_not_change_the_score_or_meet_the_floor(self):
        one = running_score_record(_bars(40), "S")
        many = running_score_record(_bars(40, repeats=46), "S")
        assert one["score"] is not None
        assert many["score"] == pytest.approx(one["score"], rel=1e-12)
        assert many["n_points"] == one["n_points"] == 40
        # 12 bars written 46 times is 552 rows and still 12 bars: refused
        short = running_score_record(_bars(12, repeats=46), "S")
        assert short["score"] is None and short["n_points"] == 12
        assert "floor" in short["reason"]

    def test_the_old_row_scorer_is_what_the_repeats_fooled(self):
        """The defect, measured: the row-based scorer scores 552 copies of
        12 bars and moves with the loop's cadence."""
        from adaptive_apex.testing.t1_paper import paper_running_score
        rows = _bars(12, repeats=46)
        assert paper_running_score([{"equity": r["equity"]} for r in rows]) \
            is not None

    def test_bar_equity_inside_one_step_is_several_observations(self):
        rows = [{"strategy_id": "S", "last_date": _d(29), "equity": 1.03,
                 "bar_equity": [[_d(i), 1.0 + 0.001 * i] for i in range(30)]}]
        assert len(fx.bar_path(rows, "S")) == 30

    def test_multi_leg_weights_legs_not_rows(self):
        a = [{"strategy_id": "M|A", "last_date": _d(i), "equity": 1.0 + 0.01 * i}
             for i in range(5) for _ in range(10)]       # leg A: 10 rows a bar
        b = [{"strategy_id": "M|B", "last_date": _d(i), "equity": 1.0}
             for i in range(5)]                          # leg B: 1 row a bar
        path = dict(fx.bar_path(a + b, "M"))
        assert path[_d(4)] == pytest.approx((1.04 + 1.0) / 2)

    def test_a_leg_without_a_bar_carries_forward(self):
        a = [{"strategy_id": "M|A", "last_date": _d(i), "equity": 1.0 + 0.01 * i}
             for i in range(4)]
        b = [{"strategy_id": "M|B", "last_date": _d(0), "equity": 2.0}]
        path = dict(fx.bar_path(a + b, "M"))
        assert path[_d(3)] == pytest.approx((1.03 + 2.0) / 2)


class TestScoreBasis:
    def test_annualised_on_the_series_own_calendar(self):
        # 7 bars a week (crypto) vs 5 a week (weekday dates only)
        crypto = [(_d(i), 1.0 + 0.001 * i + (0.002 if i % 2 else 0))
                  for i in range(60)]
        wk = [(_d(i), 1.0 + 0.001 * i + (0.002 if i % 2 else 0))
              for i in range(84) if (date(2026, 1, 1) + timedelta(days=i)).weekday() < 5]
        q_c = fx.score_from_path(crypto, weight=0.5)["returns_per_year"]
        q_w = fx.score_from_path(wk, weight=0.5)["returns_per_year"]
        assert 360 < q_c < 375 and 240 < q_w < 270

    def test_lo_standard_error_rides_with_the_score(self):
        path = [(_d(i), 1.0 + 0.001 * i + (0.002 if i % 2 else 0)) for i in range(25)]
        r = fx.score_from_path(path, weight=0.5)
        n, q = r["n_returns"], r["returns_per_year"]
        sr_p = r["score"] / (0.5 * math.sqrt(q))
        assert r["se"] == pytest.approx(
            0.5 * math.sqrt(q) * math.sqrt((1 + sr_p ** 2 / 2) / n))
        assert "rho1" in r

    def test_flat_path_is_refused_not_scored(self):
        r = fx.score_from_path([(_d(i), 1.0) for i in range(30)], weight=0.5)
        assert r["score"] is None and "variance" in r["reason"]


class TestExposure:
    def test_vocabulary_and_classification(self):
        cls = fx.classify_leg_step
        assert cls({"trades_this_step": 1, "bars_this_step": 1,
                    "last_date": _d(5)}, as_of=_d(5), asset_class="equity")[0] == fx.ACTIVE
        assert cls({"trades_this_step": 0, "bars_this_step": 1,
                    "last_date": _d(5)}, as_of=_d(5), asset_class="equity")[0] == fx.QUIET
        assert cls({"trades_this_step": 0, "bars_this_step": 0,
                    "last_date": _d(5)}, as_of=_d(7), asset_class="equity")[0] == fx.WAITING
        assert cls({"trades_this_step": 0, "bars_this_step": 0,
                    "last_date": _d(5)}, as_of=_d(11), asset_class="equity")[0] == fx.STALE
        assert cls({"trades_this_step": 0, "bars_this_step": 0,
                    "last_date": _d(5)}, as_of=_d(9), asset_class="crypto")[0] == fx.STALE
        assert cls(None, as_of=_d(1), asset_class="equity",
                   blocked_reason="no cost")[0] == fx.BLOCKED

    def test_a_dropped_order_is_stuck_even_beside_a_trade(self):
        s, why = fx.classify_leg_step(
            {"trades_this_step": 1, "bars_this_step": 3, "last_date": _d(5),
             "pending_expired": {"reason": "stale"}},
            as_of=_d(5), asset_class="equity")
        assert s == fx.STUCK and "DROPPED" in why

    def test_the_worst_leg_names_the_period_and_faults_are_not_exposure(self):
        e = fx.period_exposure([("a", fx.QUIET, ""), ("b", fx.BLOCKED, "x")],
                               as_of=_d(1))
        assert e["status"] == fx.BLOCKED and e["exposed"] is False and e["fault"]
        with pytest.raises(fx.ExposureMisuse):
            fx.worst(["QUIETISH"])

    def test_the_store_refuses_an_unknown_status(self, tmp_path):
        p = tmp_path / "t.jsonl"
        with pytest.raises(StoreRefused):
            write_exposure(p, strategy_id="S", as_of=_d(1),
                           exposure={"status": "FINE"})
        write_exposure(p, strategy_id="S", as_of=_d(1),
                       exposure=fx.period_exposure([("S", fx.BLOCKED, "x")],
                                                   as_of=_d(1)))
        assert len(read_shape(p, "exposure")) == 1
        assert read_shape(p, "period") == ()     # never counts as a period

    def test_accrual_says_whether_anything_is_accruing(self):
        a = fx.accrual([None, fx.QUIET, fx.ACTIVE, fx.STUCK])
        assert a["now"] == fx.STUCK and a["accruing"] is False
        assert a["exposed_periods"] == 2 and a["counts"]["UNRECORDED"] == 1


class TestStepRecordsItsBars:
    def test_snapshot_carries_the_bar_count_and_equities(self, tmp_path):
        series = [(_d(i), 100.0 + (i % 5)) for i in range(30)]
        args = dict(strategy_id="S", family="buy_and_hold", instrument="X",
                    params={}, cost_side=0.0005, start_after=_d(9))
        r1 = step_paper(tmp_path / "s.jsonl", tmp_path / "t.jsonl",
                        series=series, **args)
        assert r1["bars_this_step"] == 20 and len(r1["bar_equity"]) == 20
        r2 = step_paper(tmp_path / "s.jsonl", tmp_path / "t.jsonl",
                        series=series, **args)
        assert r2["bars_this_step"] == 0 and r2["bar_equity"] == []


class TestFamilyFadeCountsPeriods:
    @staticmethod
    def _rows(sid, scores, *, repeats=1, exposure=None):
        out = []
        for i, s in enumerate(scores):
            for _ in range(repeats):
                r = {"shape": "period", "strategy_id": sid,
                     "period_end": _d(i), "running_score": s}
                if exposure:
                    r["exposure"] = {"status": exposure(i)}
                out.append(r)
        return out

    def test_cycle_rows_inside_one_day_are_one_period(self):
        # two data days, 46 cycle rows each: 92 rows, 2 periods — no trend
        rows = self._rows("A", [1.0, 0.2], repeats=46)
        assert member_trends(rows)["A"].fell is None

    def test_an_engine_fault_now_is_not_a_fade(self):
        rows = self._rows("A", [1.0] * 5 + [0.2] * 5,
                          exposure=lambda i: fx.STALE if i == 9 else fx.QUIET)
        t = member_trends(rows)["A"]
        assert t.fell is None and "engine fault" in t.excluded_reason
        fam = whole_family_fade(rows + self._rows("B", [1.0] * 5 + [0.2] * 5),
                                {"A": "f", "B": "f"})["f"]
        assert fam.excluded_engine_fault == 1

    def test_an_earlier_fault_period_is_dropped_not_read(self):
        rows = self._rows("A", [1.0] * 5 + [0.2] * 6,
                          exposure=lambda i: fx.STUCK if i == 5 else fx.QUIET)
        t = member_trends(rows)["A"]
        assert t.fell is True and t.latest == pytest.approx(0.2)
