"""F02 — the addendum-665 rulings for CL-65 and CL-172, wired (2026-10-12).

Each test pins one claim a module makes about itself. The gate is
`scripts/mc_f02_wiring.py`; these are the unit-level halves.
"""
from __future__ import annotations

import json
import math
from pathlib import Path

import pytest

from adaptive_apex.testing import capital_framework as cf
from adaptive_apex.testing.capital_framework import (
    CapitalFrameworkBlank, CapitalFrameworkMisuse, Cell, book_tier,
    framework_in_force, kelly_fraction_for, limits_for, size_book)
from adaptive_apex.testing.venue_book import read_book
from adaptive_apex.testing.framework_deployment import restate
from adaptive_apex.research import sesoi as so

REPO = Path(__file__).resolve().parents[1]
ON = "2026-10-12"


def _yaml(tmp_path, body):
    p = tmp_path / "cf.yaml"
    p.write_text(body, encoding="utf-8")
    return p


def test_the_ratified_figures_for_l_thirty_percent_are_what_the_module_derives():
    lim = limits_for("ibkr", ON)
    rec = lim.as_record()
    assert (rec["hard_stop_gbp"], rec["half_at_gbp"], rec["quarter_at_gbp"]) == (
        3000.0, 1500.0, 2250.0)
    assert abs(lim.vol_budget_annual - 0.1386) < 5e-4          # "13.86% a year"
    assert abs(lim.kelly_cap - 0.213) < 5e-4                   # "min(0.25, 0.213)"
    assert abs(rec["circuit_breaker_day_gbp"] - 437) < 1.0     # "about £437"
    assert limits_for("kraken", ON).capital_gbp == 10000.0


def test_kelly_from_l_is_thorps_bound_and_never_exceeds_a_quarter_once_capped():
    c = kelly_fraction_for(0.30, 0.05)
    assert abs((1 - 0.30) ** (2 / c - 1) - 0.05) < 1e-12
    assert limits_for("ibkr", ON).kelly_cap <= 0.25


def test_the_daily_max_drawdown_quantile_rederives_from_its_own_simulation():
    assert abs(cf.bm_mdd_quantile(1.0) - cf.BM_MDD_Q95_DAILY[1.0]) < 0.002


def test_a_blank_l_halts_and_is_never_defaulted(tmp_path):
    p = _yaml(tmp_path, "versions:\n  - version: 1\n    effective_from: '2026-10-09'\n"
                        "    venues:\n      ibkr: {capital_gbp: 10000.0, loss_limit_fraction: null}\n")
    with pytest.raises(CapitalFrameworkBlank):
        limits_for("ibkr", ON, path=p)
    with pytest.raises(CapitalFrameworkBlank):
        limits_for("kraken", ON, path=p)          # a venue the version omits


def test_a_duplicated_version_is_refused_because_the_file_is_append_only(tmp_path):
    item = ("  - version: 1\n    effective_from: '2026-10-09'\n"
            "    venues: {ibkr: {capital_gbp: 1.0, loss_limit_fraction: 0.3}}\n")
    body = "versions:\n" + item * 2
    with pytest.raises(CapitalFrameworkMisuse):
        limits_for("ibkr", ON, path=_yaml(tmp_path, body))


def test_before_the_first_version_the_pre_framework_basis_is_in_force():
    assert framework_in_force("2026-10-09") and not framework_in_force("2026-10-08")
    with pytest.raises(CapitalFrameworkBlank):
        limits_for("ibkr", "2026-10-08")


def test_the_book_ladder_holds_the_ruled_rungs_and_the_band_never_lifts_above_one():
    lim = limits_for("ibkr", ON)
    assert book_tier(lim, None)["state"] == "UNMEASURED"
    assert book_tier(lim, None)["multiplier"] is None
    for dd, rung in ((0.15, 0.5), (0.225, 0.25), (0.30, 0.0), (0.40, 0.0)):
        assert book_tier(lim, dd)["multiplier"] <= rung + 1e-12
    assert book_tier(lim, 0.15)["multiplier"] == 0.5
    # within the band of the multiplier in force: held, but never above the rung
    held = book_tier(lim, 0.16, previous_multiplier=0.5)
    assert held["multiplier"] == 0.5 and "held" in held["why"]
    assert book_tier(lim, 0.30, previous_multiplier=0.05)["multiplier"] == 0.0
    # outside the band it moves to the melt
    assert abs(book_tier(lim, 0.06, previous_multiplier=1.0)["multiplier"] - 0.8) < 1e-9


def test_the_circuit_breaker_reads_the_frameworks_daily_budget():
    lim = limits_for("ibkr", ON)
    trip = cf.book_circuit_breaker(lim, -lim.circuit_breaker_day - 1e-6,
                                   review_recorded=False)
    calm = cf.book_circuit_breaker(lim, -lim.circuit_breaker_day / 2,
                                   review_recorded=False)
    assert trip["halt_new"] is True and calm["halt_new"] is False
    assert cf.book_circuit_breaker(lim, None, review_recorded=False)["state"] == "UNMEASURED"


def test_size_book_obeys_the_gap_budget_no_leverage_and_drops_the_uneconomic():
    lim = limits_for("ibkr", ON)
    cheap = lambda n: 2.0
    wild = [Cell("a", "A", 1e9, 0.01, 0.9, cheap), Cell("b", "B", 1e9, 0.01, 0.9, cheap)]
    out = size_book(wild, {("A", "B"): 0.0}, lim)
    w = out["weights"]
    assert sum(w[k] * 0.9 for k in w) <= lim.loss_limit + 1e-9
    assert sum(w.values()) <= 1.0 + 1e-9
    poor = [Cell("p", "P", 1.0, 0.2, 0.05, lambda n: 100.0)]
    dropped = size_book(poor, {}, lim)
    assert dropped["weights"]["p"] == 0.0 and dropped["dropped"]


def test_the_seam_guard_refuses_a_unit_change_and_not_an_ordinary_series(tmp_path):
    p = tmp_path / "X_daily.csv"
    rows = ["date,close"] + [f"2026-0{1 + i // 28}-{1 + i % 28:02d},{(1 + 0.001 * i) * (1000 if i > 60 else 1)}"
                             for i in range(120)]
    p.write_text("\n".join(rows), encoding="utf-8")
    ser = cf.series_from_path(p, ON)
    ks = sorted(ser)
    assert any(not (1 / cf.SEAM_RATIO < ser[ks[i]] / ser[ks[i - 1]] < cf.SEAM_RATIO)
               for i in range(1, len(ks)))
    assert "MXNZAR.FOREX" in cf.instrument_risk(["MXNZAR.FOREX"], ON)["seam_refused"]
    assert "AMD.US" in cf.instrument_risk(["AMD.US"], ON)["vol_annual"]


def _fill(fid, epoch, side, q, px, sym="XXLMZGBP", captured="2026-10-12"):
    return {"venue": "kraken", "fill_id": fid, "symbol": sym, "side": side,
            "executed_at": str(epoch), "quantity": q, "price": px, "fee": 0.0,
            "captured_on": captured}


def test_the_venue_book_reads_a_known_path_and_refuses_three_ways():
    d10, d11 = 1791590400, 1791676800
    f = [_fill("a", d10, "buy", 1000, 1.0), _fill("b", d11, "sell", 1000, 0.7)]
    r = read_book("kraken", ON, fills=f)
    assert r.state == "MEASURED" and abs(r.drawdown - 0.03) < 1e-9
    assert read_book("kraken", ON, fills=[dict(x, captured_on="2026-08-28") for x in f]).state == "UNMEASURED"
    assert read_book("kraken", ON, fills=f[:1]).state == "UNMEASURED"
    usd = [_fill("u", d10, "buy", 1, 100.0, sym="XXBTZUSD")]
    assert read_book("kraken", ON, fills=usd, marks={"XXBTZUSD": 100.0}).state == "UNMEASURED"
    ok = read_book("kraken", ON, fills=usd, marks={"XXBTZUSD": 100.0},
                   fx_to_gbp={"USD": 0.75})
    assert ok.state == "MEASURED"


def test_the_live_venue_book_reads_consistently_with_its_own_capture_coverage():
    """Edited by function identity 2026-10-15 (F72 / CL-227). This test used
    to assert the live book UNMEASURED *while the capture is stale* — a test
    of the defect state itself, which the standing `fill_capture` loop ends.
    What it pins now is the reader's consistency with the live stores: a
    reading is MEASURED only when the venue's own run record covers ON, and
    UNMEASURED readings carry no drawdown."""
    from adaptive_apex.connectors.fill_capture import coverage_for
    from adaptive_apex.testing import venue_book as vb
    r = read_book("kraken", ON)
    cov = coverage_for("kraken", vb._rows(vb.RUNS), vb.venue_fills("kraken"))
    if r.state == "MEASURED":
        assert cov.covers(ON) and r.coverage_source == cov.source
    else:
        assert r.drawdown is None and r.why


def test_the_sesoi_reproduces_every_ratified_row_exactly():
    r = json.loads((REPO / "artifacts" / "cl65_sesoi_2026-10-09" / "result.json")
                   .read_text(encoding="utf-8"))
    rule = cf.econ_rule()
    for row in r["sesoi_table"]:
        s = so.sesoi_annual(row["c_all_in"], row["N"], row["h"],
                            r["sigma_bar"][row["sym"]], rule)
        assert abs(s - row["sesoi"]) < 1e-9, row


def test_the_label_needs_both_preregistration_and_power_and_gates_nothing():
    assert so.label(True, 0.81) == so.CONFIRMATORY
    assert so.label(False, 0.99) == so.EXPLORATORY
    assert so.label(True, 0.5) == so.EXPLORATORY
    assert so.label(True, None) == so.UNMEASURED
    rec = so.sesoi_record(family="buy_and_hold", instrument="X", c_all_in_bps=10.0,
                          deployed_gbp=1000.0, sigma_bar=0.01, bars_per_year=252,
                          planned_years=1.0, pre_registered=True, hypotheses=None,
                          rule=cf.econ_rule())
    assert rec["label"] == so.UNMEASURED and rec["gates"] is False
    assert "UNDER-STATES" in rec["hypotheses_basis"]


def test_power_falls_with_more_hypotheses_and_the_planned_span_inverts_it():
    assert so.power_at(0.5, 4.0, 1) > so.power_at(0.5, 4.0, 10)
    yrs = so.years_for_power(0.5, 3)
    assert abs(so.power_at(0.5, yrs, 3) - 0.80) < 1e-9


def test_restate_adds_the_per_side_share_and_refuses_without_a_dial():
    dep = {"dial_at_deployed": {"per_fill_restatement_bps": 2.5}}
    assert restate([5.0, 6.0], dep) == [7.5, 8.5]
    assert restate([5.0], {"why": "no dial"}) is None


def test_the_budget_kelly_cap_and_framework_bound_only_ever_reduce_size():
    from adaptive_apex.testing.budget_estimator import estimate_budget
    rets = [0.002 if i % 3 else -0.001 for i in range(400)]
    kw = dict(strategy_id="X", venue="kraken", declared_side_cost_bps=10.0,
              median_dollar_volume=1e9, capital_gbp=10000.0,
              forward_returns=rets, current_drawdown=0.0, ruled_dd_limit=0.30)
    base = estimate_budget(**kw)
    capped = estimate_budget(**kw, kelly_cap=0.213)
    bound = estimate_budget(**kw, kelly_cap=0.213, framework_notional_gbp=100.0,
                            book_multiplier=0.5)
    assert base.sizing_fraction is not None
    assert capped.sizing_fraction <= base.sizing_fraction
    assert bound.sizing_fraction <= capped.sizing_fraction
    assert abs(bound.sizing_fraction * 10000.0 - 50.0) < 1e-6


def test_the_t7_intake_restates_after_the_framework_and_leaves_earlier_rows():
    from adaptive_apex.testing.forward_intake import derive_intake_rows
    periods = [{"shape": "period", "strategy_id": "S", "period_end": d,
                "running_score": v, "running_score_declared": True}
               for d, v in [(f"2026-09-{d:02d}", 1.0 - 0.01 * d) for d in range(10, 30)]
               + [("2026-10-10", 0.5), ("2026-10-11", 0.4)]]
    trades = [{"strategy_id": "S", "shape": "trade", "decided_on": "2026-10-02",
               "fills": [1], "shortfall": {"explicit": 5.0, "implicit": 1.0}}]
    rows, _ = derive_intake_rows(period_rows=periods, trade_rows=trades,
                                 state_rows=[], existing_ids=set(),
                                 restatement_bps={"S": 2.0},
                                 framework_from="2026-10-09")
    assert rows, "the fixture must yield an intake row, or this test is vacuous"
    assert rows[0]["observed_cost_bps"] == 8.0
    rows2, _ = derive_intake_rows(period_rows=periods, trade_rows=trades,
                                  state_rows=[], existing_ids=set(),
                                  restatement_bps={}, framework_from="2026-10-09")
    assert rows2[0]["observed_cost_bps"] is None
    rows3, _ = derive_intake_rows(period_rows=periods, trade_rows=trades,
                                  state_rows=[], existing_ids=set(),
                                  restatement_bps={}, framework_from="2026-12-01")
    assert rows3[0]["observed_cost_bps"] == 6.0
