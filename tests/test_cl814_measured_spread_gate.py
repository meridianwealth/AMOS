"""F03 / CL-814 (h): the T2 gate waits on a MEASURED spread.

Addendum 665, "proposal 1 is ratified": *"Any instrument with a strategy that
passes or nearly passes needs a measured spread before promotion; until then it
waits."* RED plants fail on the code before (no condition, no lookup); GREEN
twins: a measured instrument, and every existing caller (which passes nothing),
are unchanged.
"""

from __future__ import annotations

import json

from adaptive_apex.execution import quote_coverage as q
from adaptive_apex.testing.promotion_judge import t2_promotion_gate

GOOD = dict(parity_streak_unbroken=True, paper_trade_count=10,
            expected_trade_range=(5, 20), paper_shortfall_mean_bps=1.0,
            cost_dial_bps=50.0, pooled_shortfalls_bps=[1.0] * 40)


def _stores(tmp_path, kraken=(), ibkr=()):
    d = tmp_path / "data" / "health"
    d.mkdir(parents=True)
    (d / "venue_fee_measurements.jsonl").write_text(
        "".join(json.dumps(r) + "\n" for r in kraken), encoding="utf-8")
    (d / "ibkr_quote_spreads.jsonl").write_text(
        "".join(json.dumps(r) + "\n" for r in ibkr), encoding="utf-8")
    return str(tmp_path)


# ---- RED plants ----------------------------------------------------------

def test_an_unmeasured_instrument_refuses_the_gate_by_name():
    r = t2_promotion_gate(**GOOD, measured_spread_absent_reason=(
        "WAITS ON A MEASURED SPREAD: no dated measured spread for ISUS"))
    assert not r.passed
    assert r.conditions["h_measured_spread"] is False
    assert "WAITS ON A MEASURED SPREAD" in r.reason


def test_a_delayed_ibkr_quote_is_no_measurement(tmp_path):
    root = _stores(tmp_path, ibkr=[{"symbol": "AMD.US", "run_on": "2026-10-20",
                                    "counted": 0, "median_spread_bps": None},
                                   {"symbol": "ISUS", "run_on": "2026-09-30",
                                    "counted": 0, "median_spread_bps": 4.0}])
    m = q.measured_spreads(root)
    assert m == {}
    assert "AMD.US" in q.spread_wait_reason(["AMD.US"], measured=m)


def test_one_unmeasured_basket_member_holds_the_basket(tmp_path):
    root = _stores(tmp_path, ibkr=[{"symbol": "EURUSD.FOREX", "run_on":
                                    "2026-10-20", "counted": 29,
                                    "median_spread_bps": 0.089}])
    why = q.spread_wait_reason(["EURUSD.FOREX", "CHFSGD.FOREX"],
                               measured=q.measured_spreads(root))
    assert why and "CHFSGD.FOREX" in why and "EURUSD" not in why


# ---- GREEN twins ---------------------------------------------------------

def test_a_measured_instrument_meets_h_across_spellings(tmp_path):
    root = _stores(tmp_path, kraken=[{"instrument": "BTC-USD", "run_on":
                                      "2026-11-19", "measured": True,
                                      "median_spread_bps": 0.016}])
    assert q.spread_wait_reason(["BTC-USD.CC"],
                                measured=q.measured_spreads(root)) is None


def test_an_existing_caller_that_passes_nothing_is_unchanged():
    r = t2_promotion_gate(**GOOD)
    assert r.conditions["h_measured_spread"] is True
    assert "MEASURED SPREAD" not in r.reason


# ---- beyond the check ----------------------------------------------------

def test_the_newest_measurement_is_the_one_read(tmp_path):
    root = _stores(tmp_path, ibkr=[
        {"symbol": "CHFZAR.FOREX", "run_on": "2026-09-29", "counted": 60,
         "median_spread_bps": 1.152},
        {"symbol": "CHFZAR", "run_on": "2026-10-01", "counted": 12,
         "median_spread_bps": 1.226}])
    assert q.measured_spreads(root)["CHFZAR"] == ("ibkr", "2026-10-01", 1.226)


# ---- the T2 runner wiring (part 2) ----------------------------------------

def _t2_source():
    import pathlib
    return (pathlib.Path(__file__).resolve().parents[1]
            / "scripts" / "t2_live_run.py").read_text(encoding="utf-8")


def test_the_t2_runner_gives_the_gate_its_measured_spread_reason():
    """RED at f9ea175a (the gate takes (h), the runner never passes it);
    GREEN once scripts/t2_live_run.py reads the measured spreads ONCE, before
    any strategy is gated, and passes every strategy's (h) reason."""
    import ast
    src = _t2_source()
    tree = ast.parse(src)
    gate_calls = [n for n in ast.walk(tree) if isinstance(n, ast.Call)
                  and getattr(n.func, "id", None) == "t2_promotion_gate"]
    assert gate_calls, "the T2 runner never calls the gate"
    for c in gate_calls:
        kws = {k.arg for k in c.keywords}
        assert "measured_spread_absent_reason" in kws, (
            "the T2 runner never passes (h) to the gate")
    reads = [n for n in ast.walk(tree) if isinstance(n, ast.Call)
             and getattr(n.func, "id", getattr(n.func, "attr", None))
             in ("measured_spreads", "_measured_spreads")]
    assert len(reads) == 1, "the measured spreads are read once per cycle"
    assert src.index("measured_spreads(") < src.index("for s in priceable:")
