"""Per-strategy stop-out distance (charter A3b, CR-034 proposed), pinned:
the arithmetic, the ruled floor, the ruled calculator as the only limit
source, refusal in words, determinism (memo and seed), the emitter's
projection on a planted world, and the live smoke (every live leg is
below the floor today, honestly). A seeded property loop stands in for
an MC gate: the calculator is the estate's own and carries its own
gates; the projection is arithmetic over it.
"""
from __future__ import annotations

import json
import os
import random

from adaptive_apex.testing import stopout_distance as sd

T0 = 1_790_000_000.0


def _planted_equity(n_inf=150, seed=7):
    """A leg with n_inf non-zero steps of positive drift, ending below its peak."""
    rng = random.Random(seed)
    eq = [1.0]
    for i in range(n_inf):
        eq.append(eq[-1] * (1 + rng.gauss(0.002, 0.01)))
    eq.append(eq[-1] * 0.98)
    return eq


def test_returns_and_current_drawdown_arithmetic():
    eq = [1.0, 1.1, 1.21, 1.0, 1.05]
    r = sd.returns_from_equity(eq)
    assert [round(x, 6) for x in r] == [0.1, 0.1, round(1.0 / 1.21 - 1, 6), 0.05]
    assert round(sd.current_drawdown(eq), 6) == round((1.21 - 1.05) / 1.21, 6)
    assert sd.current_drawdown([1.0, 1.2]) == 0.0
    assert sd.current_drawdown([]) == 0.0 and sd.returns_from_equity([1.0]) == []
    assert sd.current_drawdown([1.0, None, 0.9]) > 0


def test_below_the_ruled_floor_is_unmeasured_with_counts_and_dd():
    eq = [1.0] * 100 + [1.01, 1.0]
    out = sd.stopout_for_leg(eq)
    assert out["status"] == "unmeasured" and out["limit"] is None and out["room"] is None
    assert out["n_informative"] == 2 and out["n_steps"] == 101
    assert "30-observation floor" in out["basis"]
    assert out["dd_now"] > 0                     # measured even when the limit is not


def test_measured_leg_uses_the_ruled_calculator_worse_of():
    from adaptive_apex.research.drawdown_limit import calculate
    from adaptive_apex.research.monte_carlo import path_risk
    eq = _planted_equity()
    out = sd.stopout_for_leg(eq)
    assert out["status"] == "measured" and out["limit"] > 0
    # *Dated 2026-10-13 (F64 / CL-202):* the oracle took
    # `returns_from_equity` (SIMPLE) — the module's own defect restated, since
    # both halves read LOG returns. The claim is unchanged: the limit is the
    # ruled calculator's worse-of on the series the module hands it.
    rets = sd.log_returns_from_equity(eq)
    assert out["returns_unit"] == "log"
    risk = path_risk(rets, seed=sd.SEED)
    lim = calculate(rets, bootstrap_p95=risk.maxdd_p95)
    assert abs(out["limit"] - lim.binding_loss) < 1e-6        # the module rounds to 6 dp
    assert out["binding_source"] == lim.binding_source
    assert abs(out["room"] - (lim.binding_loss - sd.current_drawdown(eq))) < 2e-6
    assert out["bars_to_loss"] == lim.bars_to_loss
    assert "R-CL-19" in out["basis"] and "seed" in out["basis"]


def test_the_calculators_refusal_is_a_stated_status(monkeypatch):
    import adaptive_apex.research.drawdown_limit as dl

    def boom(*a, **k):
        raise dl.DrawdownLimitMisuse("planted refusal")
    monkeypatch.setattr(dl, "calculate", boom)
    out = sd.stopout_for_leg(_planted_equity())
    assert out["status"] == "refused" and "planted refusal" in out["basis"]
    assert out["limit"] is None and out["dd_now"] >= 0


def test_the_resamplers_period_floor_is_stated_as_unmeasured():
    """40 informative steps clear the ruled floor but not the resampler's
    100-period floor — stated up front, never a refusal after the fact."""
    out = sd.stopout_for_leg(_planted_equity(n_inf=40))
    assert out["status"] == "unmeasured" and "100-period floor" in out["basis"]
    assert out["n_informative"] >= sd.MIN_FORWARD_OBS


def test_same_history_projects_the_same_figure_and_the_memo_hits():
    eq = _planted_equity()
    a = sd.stopout_for_leg(eq)
    b = sd.stopout_for_leg(list(eq))
    assert a == b
    sd._MEMO.clear()
    m1 = sd.stopout_memo("S-X", eq)
    assert len(sd._MEMO) == 1
    m2 = sd.stopout_memo("S-X", eq)
    assert m1 == m2 == a
    m2["limit"] = -1                              # a copy, never the memo
    assert sd.stopout_memo("S-X", eq)["limit"] == a["limit"]


def test_property_room_is_limit_minus_drawdown_over_seeded_legs():
    rng = random.Random(20260919)
    seen = {"measured": 0, "unmeasured": 0}
    for _ in range(40):
        n = rng.choice([5, 40, 150, 300])
        eq = [1.0]
        for i in range(n):
            eq.append(eq[-1] * (1 + rng.gauss(0.001, 0.02)))
        out = sd.stopout_for_leg(eq)
        assert 0.0 <= out["dd_now"] <= 1.0
        assert out["status"] in ("measured", "unmeasured", "refused")
        if out["status"] == "measured":
            assert abs(out["room"] - (out["limit"] - out["dd_now"])) < 3e-6   # three 6-dp roundings
            assert out["n_informative"] >= sd.MIN_FORWARD_OBS
        elif out["status"] == "unmeasured":
            assert (out["n_informative"] < sd.MIN_FORWARD_OBS
                    or out["n_steps"] < sd.RESAMPLER_MIN_PERIODS)
        seen[out["status"]] = seen.get(out["status"], 0) + 1
    assert seen["measured"] > 0 and seen["unmeasured"] > 0


# ------------------------------------------------------------ the emit
def _plant_world(tmp_path):
    d = tmp_path / "data" / "tester"
    d.mkdir(parents=True)
    rows = []
    for e in _planted_equity():
        rows.append({"strategy_id": "S-MEAS", "equity": e})
    for e in [1.0] * 40 + [0.99]:
        rows.append({"strategy_id": "S-FLAT", "equity": e})
    (d / "t1_state.jsonl").write_text(
        "\n".join(json.dumps(r) for r in rows) + "\n", encoding="utf-8")
    (d / "registry.jsonl").write_text(
        json.dumps({"strategy_id": "S-MEAS", "instrument": "BTC-USD.CC"}) + "\n"
        + json.dumps({"strategy_id": "S-FLAT", "instrument": "ISUS.US"}) + "\n",
        encoding="utf-8")
    return str(tmp_path)


def test_emitter_projects_one_row_per_leg_with_class_and_status(tmp_path):
    from adaptive_apex.reporting import l_emitter as e
    root = _plant_world(tmp_path)
    rows = e._stopouts(root)
    assert [r["sid"] for r in rows] == ["S-FLAT", "S-MEAS"]
    flat, meas = rows
    assert flat["status"] == "unmeasured" and flat["room_pct"] is None
    assert flat["dd_now_pct"] == 1.0 and flat["paper"] is True
    assert meas["status"] == "measured" and meas["limit_pct"] > 0
    assert abs(meas["room_pct"] - (meas["limit_pct"] - meas["dd_now_pct"])) < 1e-6
    assert meas["cls"] and flat["cls"] and meas["cls"] != flat["cls"]
    assert e._stopouts(str(tmp_path / "void")) is None


def test_stopouts_in_the_slice_with_sources_and_on_the_live_emit():
    from adaptive_apex.reporting import l_emitter as e
    assert "stopouts" in e.SLICE
    assert e.SECTION_SOURCES["stopouts"] == ["data/tester/t1_state.jsonl",
                                             "data/tester/registry.jsonl"]
    obj = e.build_l(now=T0)
    assert obj is not None and "stopouts" in obj
    for r in obj["stopouts"]:
        assert r["status"] in ("measured", "unmeasured", "refused")
        assert set(r) >= {"sid", "cls", "status", "n_steps", "n_informative",
                          "dd_now_pct", "limit_pct", "room_pct", "basis", "paper"}


# ------------------------------------------------- F64 / CL-202, the unit
def test_f64_the_resampler_reads_the_legs_own_drawdown_exactly():
    """ln(b/a) compounded by exp IS the equity path, so the resampler's
    realised drawdown equals the leg's; the simple returns HEAD fed it
    understate it (exp(r) > 1 + r)."""
    from adaptive_apex.research.monte_carlo import _max_drawdown
    eq = _planted_equity(n_inf=150, seed=11)
    eq = eq[:60] + [e * 0.8 for e in eq[60:]]           # one deep fall
    peak, dd = eq[0], 0.0
    for e in eq:
        peak = max(peak, e)
        dd = max(dd, (peak - e) / peak)
    assert abs(_max_drawdown(sd.log_returns_from_equity(eq)) - dd) < 1e-12
    assert _max_drawdown(sd.returns_from_equity(eq)) < dd - 1e-4


def test_f64_a_thousandfold_step_is_measured_not_an_overflow_refusal():
    """The voided MXNZAR re-scale (S-BG-7900's paper path, 0.958 -> 959.1):
    as a simple return of 1000 it overflowed exp() into a 'refused'."""
    eq = _planted_equity(n_inf=150, seed=3)
    eq = eq[:80] + [e * 1000.0 for e in eq[80:]]
    out = sd.stopout_for_leg(eq)
    assert out["status"] == "measured", out["basis"]
    assert "Overflow" not in out["basis"]


def test_f64_a_volatility_drag_leg_is_refused_in_the_compounded_unit():
    """Simple mean > 0, log mean < 0, equity decaying: in compounded wealth
    the quantile path never recovers, so the calculator refuses (and the
    judge routes the refusal to the edge check); HEAD measured a limit."""
    import random as _r
    from adaptive_apex.testing.forward_judge import _NONPOSITIVE_MEAN
    rng = _r.Random(5)
    eq = [1.0]
    for t in range(400):
        a = 0.09 + rng.uniform(-0.005, 0.005)
        eq.append(eq[-1] * (1.0 + (a if t % 2 == 0 else -a) + 0.002))
    rets = sd.returns_from_equity(eq)
    assert sum(rets) > 0 > sum(sd.log_returns_from_equity(eq)) and eq[-1] < eq[0]
    out = sd.stopout_for_leg(eq)
    assert out["status"] == "refused" and _NONPOSITIVE_MEAN in out["basis"]
