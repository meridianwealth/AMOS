"""Build order line 14 (item 12): the T2 gate proves containment, not
proximity — `testing/containment.py`, condition (c) of
`promotion_judge.t2_promotion_gate`, and the runner's status row. Pins
written 2026-09-19.

The width is pinned numerically identical to the break-test harness's
own `uniform_hw` (scripts/mc_anytime_valid_gate.py, addendum 294), so
the gate is graded by exactly the arithmetic the harness measured. The
planted runner pass puts a strategy ON the dial with real dispersion
through the whole T2 path: the point test would pass it, containment
must not.
"""
from __future__ import annotations

import importlib.util
import json
import math
import pathlib
import random
import sys

import pytest

REPO = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO))

from adaptive_apex.testing import containment as ct                 # noqa: E402
from adaptive_apex.testing import cost_dial as _cd                  # noqa: E402
from adaptive_apex.testing.promotion_judge import t2_promotion_gate  # noqa: E402

ON = "2026-09-19"


def _script(name):
    spec = importlib.util.spec_from_file_location(name, REPO / "scripts" / f"{name}.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def test_the_uniform_width_is_the_harness_arithmetic_verbatim():
    mc = _script("mc_anytime_valid_gate")
    for var in (1.0, 25.0, 225.0):
        for n in (1, 5, 30, 113, 272, 4000):
            assert ct.uniform_half_width(var, n) == pytest.approx(mc.uniform_hw(var, n), rel=1e-12)
            assert ct.fixed_half_width(var, n) == pytest.approx(mc.fixed_hw(var, n), rel=1e-12)
    assert ct.uniform_half_width(1.0, 0) == float("inf")
    assert ct.uniform_half_width(-1.0, 10) == float("inf")
    assert ct.RHO_TUNE_N == mc.RHO_TUNE_N == 30 and ct.ALPHA == mc.ALPHA


def test_the_uniform_width_is_wider_than_fixed_n_near_the_floor_and_shrinks():
    assert ct.uniform_half_width(225.0, 30) > ct.fixed_half_width(225.0, 30)
    assert ct.uniform_half_width(225.0, 300) < ct.uniform_half_width(225.0, 30)


def _series(mean, sd, n, seed=1):
    rng = random.Random(seed)
    return [rng.gauss(mean, sd) for _ in range(n)]


def test_contain_names_no_fills_the_floor_and_zero_dispersion():
    z = ct.contain([], cost_dial_bps=11.02)
    assert z.n == 0 and z.contained is False and "nothing to contain" in z.reason
    f = ct.contain([4.0] * 10, cost_dial_bps=11.02)
    assert f.contained is False and "below the 30 floor" in f.reason and f.point_inside is True
    d = ct.contain([29.45] * 30, cost_dial_bps=58.9)
    assert d.contained is True and d.hw_uniform_bps == 0.0 and "dispersion zero" in d.reason
    assert d.as_record()["provisional"] == ct.PROVISIONAL
    with pytest.raises(ct.ContainmentMisuse):
        ct.contain([1.0], cost_dial_bps=0.0)


def test_on_the_dial_is_not_contained_though_the_point_is_inside_and_inside_is():
    dial = 11.02
    on = ct.contain(_series(dial, 15.0, 40), cost_dial_bps=dial)
    assert on.contained is False and on.hw_uniform_bps > 0
    # the fixed ruler and the point are reported beside, never the verdict
    assert on.point_inside in (True, False) and on.contained_fixed in (True, False)
    near = ct.contain(_series(0.92 * dial, 15.0, 60, seed=5), cost_dial_bps=dial)
    assert near.point_inside is True and near.contained is False
    inside = ct.contain(_series(0.3 * dial, 1.0, 300), cost_dial_bps=dial)
    assert inside.contained is True and inside.contained_fixed is True
    assert inside.as_record()["hw_uniform_bps"] > inside.as_record()["hw_fixed_bps"] * 0  # both present


# ------------------------------------------------------------------ the gate

def _gate(**kw):
    base = dict(parity_streak_unbroken=True, paper_trade_count=40,
                expected_trade_range=(1, 100), paper_shortfall_mean_bps=6.0,
                cost_dial_bps=40.0, pooled_shortfalls_bps=[6.0 + 0.1 * i for i in range(40)])
    base.update(kw)
    return t2_promotion_gate(**base)


def test_condition_c_is_containment_when_own_fills_are_supplied():
    fills = _series(40.0, 15.0, 40, seed=3)          # ON the dial, real dispersion
    g = _gate(own_shortfalls_bps=fills, paper_shortfall_mean_bps=sum(fills) / 40)
    assert "c_shortfall_contained_in_dial" in g.conditions
    assert "c_shortfall_mean_inside_dial" not in g.conditions
    assert g.conditions["c_shortfall_contained_in_dial"] is False
    assert g.containment is not None and g.containment["contained"] is False
    assert g.containment["provisional"] == ct.PROVISIONAL
    ok = _gate(own_shortfalls_bps=[8.0 + 0.05 * i for i in range(40)],
               paper_shortfall_mean_bps=9.0)
    assert ok.conditions["c_shortfall_contained_in_dial"] is True and ok.passed


def test_legacy_callers_without_own_fills_keep_the_point_test_and_are_told_so():
    g = _gate()
    assert g.conditions["c_shortfall_mean_inside_dial"] is True
    assert g.containment is None and "point test" in g.reason
    assert not _gate(paper_shortfall_mean_bps=50.0).passed


# --------------------------------------------------------------- planted pass

def _trade(sid, bps, day):
    return {"strategy_id": sid, "shape": "trade", "fills": [{"qty": 1}],
            "shortfall": {"explicit": bps, "implicit": 0.0}, "run_on": day}


def test_planted_runner_pass_a_strategy_on_the_dial_holds_and_one_inside_clears_c(
        tmp_path, monkeypatch, capsys):
    mod = _script("t2_live_run")
    reg = tmp_path / "registry.jsonl"
    reg.write_text("\n".join(json.dumps(r) for r in [
        {"strategy_id": "P-ON", "family": "stretch_reversion",
         "instrument": "MXNZAR.FOREX", "interval": "1d"},
        {"strategy_id": "P-IN", "family": "stretch_reversion",
         "instrument": "CHFZAR.FOREX", "interval": "1d"},
    ]) + "\n", encoding="utf-8")
    # P-ON sits at 0.92 x MXNZAR's rate dial with SD 15 (the harness's
    # scarce-fill regime); P-IN sits at 30% of CHFZAR's. 0.92 x the dial with
    # SD 15 at n = 60: the POINT sits inside the dial, the anytime-valid
    # interval does not — the leak the harness measured.
    #
    # ~~MXNZAR's rate dial is 58.90... CHFZAR's dial is 41.14~~
    # **RE-DERIVED 2026-10-01, `G22 CP-HALFSPREAD`.** Those two literals were
    # the dials under a FULL spread per side. Halving it took them to 29.65 and
    # 20.77, and because the multipliers were written against the literals,
    # P-ON's point (0.92 x 58.9 = 54.188) landed far OUTSIDE a 29.65 dial
    # rather than just inside it — so `point_inside_reported` went False and
    # this check fired. **The check was right; the plant was stale.** Addendum
    # 455 scored it MOVED AND WRONG for exactly this reason.
    #
    # **Nothing about the condition is changed** — both assertions below are
    # untouched. What changes is that the dial is no longer CARRIED as a
    # literal: it is resolved from the registry on this test's own ON date, so
    # the plant tracks the next cost act instead of needing a hand re-derivation
    # after it. A planted condition expressed as a fraction of a cost-derived
    # quantity has to read that quantity, or it is a fraction of a memory.
    _on_dial = _cd.resolve_cost_dial(instrument="MXNZAR.FOREX", on=ON,
                                     notional_usd=25.0).dial_bps
    _in_dial = _cd.resolve_cost_dial(instrument="CHFZAR.FOREX", on=ON,
                                     notional_usd=25.0).dial_bps
    # F68 / CL-208 (2026-10-13): the gate now contains PER FILL within
    # (1 + COST_MARGIN) x dial / 2 (`containment.contain_cost`), so "just
    # inside the dial" is 0.92 x THAT limit. Re-derived as G22 was: the plant
    # input reads the quantity the condition compares against; no assertion
    # below changes.
    _on_limit = (1.0 + ct.COST_MARGIN) * _on_dial / 2.0
    rows = [_trade("P-ON", x, ON) for x in _series(0.92 * _on_limit, 15.0, 60, seed=5)]
    rows += [_trade("P-IN", x, ON) for x in _series(0.3 * _in_dial, 0.5, 60, seed=6)]
    (tmp_path / "telemetry.jsonl").write_text(
        "\n".join(json.dumps(r) for r in rows) + "\n", encoding="utf-8")
    (tmp_path / "parity.jsonl").write_text("\n".join(json.dumps(
        {"strategy_id": s, "verdict": "PARITY_OK"}) for s in ("P-ON", "P-IN")) + "\n",
        encoding="utf-8")
    (tmp_path / "envelope.json").write_text(json.dumps({"pilot_notional_gbp": 25.0}),
                                            encoding="utf-8")
    out = tmp_path / "t2_status.json"
    monkeypatch.setattr(mod, "REG", reg)
    from tests.t2_screened_world import screened_world  # F03: CL-847, CL-814 (h)
    screened_world(monkeypatch, mod, tmp_path, reg)
    monkeypatch.setattr(mod, "TELEMETRY", tmp_path / "telemetry.jsonl")
    monkeypatch.setattr(mod, "PARITY", tmp_path / "parity.jsonl")
    monkeypatch.setattr(mod, "ENVELOPE", tmp_path / "envelope.json")
    monkeypatch.setattr(mod, "PASSES", tmp_path / "bg_passes.jsonl")
    monkeypatch.setattr(mod, "LIVE_ORDERS", tmp_path / "live_orders.jsonl")
    monkeypatch.setattr(mod, "OUT", out)
    monkeypatch.setattr(sys, "argv", ["t2_live_run.py", "--as-of", ON])
    assert mod.main() == 0
    st = json.loads(out.read_text(encoding="utf-8"))["status"]
    on = st["P-ON"]
    assert on["state"] == "HOLDING_AT_T1"
    assert "c_shortfall_contained_in_dial" in on["why"]
    own = on["pool"]["own"]
    assert own["contained"] is False and own["point_inside_reported"] is True
    assert own["n"] == 60 and own["hw_uniform_bps"] > 0 and own["provisional"]
    inside = st["P-IN"]
    assert inside["pool"]["own"]["contained"] is True
    assert "c_shortfall_contained_in_dial" not in inside.get("why", "")
    capsys.readouterr()
