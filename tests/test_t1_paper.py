"""The pessimistic paper engine: fills only ever worse than the market,
one bar of delay always, and a forward-only score.

The traps these tests pin (T-R1, T-R8; build order P3's DoD):

* **An optimistic fill is unrepresentable** — no fill-price argument
  exists, buys land above the close and sells below it BY CONSTRUCTION,
  and a non-positive side cost is refused at the door.
* **A known day's trades reconcile to the pessimistic bound** — entry
  equity impact equals close/fill exactly.
* **One bar of delay, always** — the decision bar's close is recorded,
  the fill lands on the next bar.
* **The score is forward-only and floored** — none below 20 points; the
  0.5 paper weight is T-R8's, not a knob.
* **Idempotent stepping** — re-running over the same bars executes
  nothing twice.
"""

import pytest

from adaptive_apex.testing.t1_paper import (
    PAPER_WEIGHT, PaperMisuse, paper_running_score, step_paper)
from adaptive_apex.testing.telemetry_store import read_shape


def _series(prices):
    from datetime import date, timedelta
    d0 = date(2024, 1, 1)
    return [(str(d0 + timedelta(days=i)), p)
            for i, p in enumerate(prices)]


def _flat_then_up():
    # 250 warmup bars flat-ish, then a clean 20-bar breakout up, then a
    # crash through the 10-low exit
    px = [100 + (i % 5) * 0.1 for i in range(260)]
    px += [101 + i for i in range(15)]          # breakout: new 20-highs
    px += [80.0] * 10                            # crash under the 10-low
    return _series(px)


ARGS = dict(strategy_id="S-P-1", family="breakout", instrument="X.US",
            params={"N": 20, "M": 10}, cost_side=5.51 / 1e4,
            start_after="2000-01-01")


class TestPessimism:
    def test_a_non_positive_cost_is_refused(self, tmp_path):
        with pytest.raises(PaperMisuse, match="unrepresentable"):
            step_paper(tmp_path / "s.jsonl", tmp_path / "t.jsonl",
                       **{**ARGS, "cost_side": 0.0},
                       series=_flat_then_up())

    def test_buys_land_above_the_close_and_sells_below(self, tmp_path):
        r = step_paper(tmp_path / "s.jsonl", tmp_path / "t.jsonl",
                       series=_flat_then_up(), **ARGS)
        buys = [t for t in r["trades"] if t["side"] == "buy"]
        sells = [t for t in r["trades"] if t["side"] == "sell"]
        assert buys and sells
        series = dict(_flat_then_up())
        for t in buys:
            assert t["fill"] > series[t["date"]]
        for t in sells:
            assert t["fill"] < series[t["date"]]

    def test_the_entry_charge_reconciles_exactly(self, tmp_path):
        r = step_paper(tmp_path / "s.jsonl", tmp_path / "t.jsonl",
                       series=_flat_then_up(), **ARGS)
        buy = next(t for t in r["trades"] if t["side"] == "buy")
        series = dict(_flat_then_up())
        close = series[buy["date"]]
        assert buy["fill"] == pytest.approx(close * (1 + ARGS["cost_side"]))

    def test_one_bar_of_delay_always(self, tmp_path):
        step_paper(tmp_path / "s.jsonl", tmp_path / "t.jsonl",
                   series=_flat_then_up(), **ARGS)
        rows = read_shape(tmp_path / "t.jsonl", "trade")
        assert rows and all(r["execution_delay_bars"] == 1.0
                            for r in rows)
        # the decision price is the PRIOR bar's close, not the fill bar's
        series = dict(_flat_then_up())
        first = rows[0]
        assert first["decision_price"] != series[first["decided_on"]]


class TestStepping:
    def test_rerunning_the_same_bars_executes_nothing_twice(self, tmp_path):
        s, t = tmp_path / "s.jsonl", tmp_path / "t.jsonl"
        r1 = step_paper(s, t, series=_flat_then_up(), **ARGS)
        r2 = step_paper(s, t, series=_flat_then_up(), **ARGS)
        assert r1["trades"] and r2["trades"] == []
        assert r2["equity"] == pytest.approx(r1["equity"])

    def test_the_four_perold_parts_reach_the_store(self, tmp_path):
        step_paper(tmp_path / "s.jsonl", tmp_path / "t.jsonl",
                   series=_flat_then_up(), **ARGS)
        row = read_shape(tmp_path / "t.jsonl", "trade")[0]
        sf = row["shortfall"]
        assert isinstance(sf["delay"], float)
        assert sf["explicit"] == pytest.approx(5.51)
        assert "not_applicable" in sf["implicit"]
        assert "not_applicable" in sf["opportunity"]


class TestScore:
    def test_forward_only_floored_and_weighted(self):
        assert paper_running_score([{"equity": 1.0}] * 5) is None
        pts = [{"equity": 1.0 + 0.001 * i + (0.0005 if i % 2 else 0)}
               for i in range(60)]
        s = paper_running_score(pts)
        assert s is not None
        assert PAPER_WEIGHT == 0.5      # T-R8's number, not a knob


class TestStartBoundary:
    def test_history_before_admission_never_executes(self, tmp_path):
        """The backtest is not forward evidence: with admission set
        after the whole series, nothing trades and equity stays 1.0."""
        r = step_paper(tmp_path / "s.jsonl", tmp_path / "t.jsonl",
                       series=_flat_then_up(),
                       **{**ARGS, "start_after": "2030-01-01"})
        assert r["trades"] == [] and r["equity"] == 1.0

    def test_a_blank_admission_date_is_refused(self, tmp_path):
        with pytest.raises(PaperMisuse, match="replay history"):
            step_paper(tmp_path / "s.jsonl", tmp_path / "t.jsonl",
                       series=_flat_then_up(),
                       **{**ARGS, "start_after": " "})



# ---- item 13A (addendum 304): the scorer's refusal reaches the store as a refusal

def test_13a_running_score_field_declares_the_refusal_with_its_reason():
    from adaptive_apex.testing.t1_paper import (SCORE_REFUSAL_REASON,
                                                running_score_field)
    assert running_score_field(None) == {"not_applicable": SCORE_REFUSAL_REASON}
    assert "20" in SCORE_REFUSAL_REASON
    assert running_score_field(0.37) == 0.37
    assert running_score_field(0.0) == 0.0          # a measured zero stays a number
