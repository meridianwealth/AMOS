"""F304 / CL-1312: the capacity reading — at what notional a strategy's measured edge is eaten by its own impact.

RED plants (the fault: nothing sweeps notional against impact; written before the fix and run on HEAD c6b7306d4,
where `adaptive_apex.testing.capacity_sweep` and `t2_live_run._capacity_for` do not exist) and GREEN twins
(misuse refused, absent inputs said, the record gating nothing). Note: research/R-CL1312-capacity-sweep.md.
"""
import csv
import json
import math
import pathlib
import sys

import pytest

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

from adaptive_apex.testing import capacity_sweep as CS  # noqa: E402

ADV = 1_000_000.0
VOL = 0.02


def _leg(inst="AAA.US", adv=ADV, vol=VOL, **kw):
    return {"instrument": inst, "adv_gbp": adv, "daily_vol": vol, "adv_basis": "planted", "vol_basis": "planted",
            **kw}


def _read(m=0.001, lo=None, n=100, fills=10, legs=None, **kw):
    return CS.capacity_reading(mean_step=m, lower_95_step=lo, n_steps=n, fills=fills,
                               legs=legs if legs is not None else [_leg()], **kw)


# ------------------------------------------------------------------ RED plants

def test_plant_breakeven_recovers_the_planted_law():
    """A planted sqrt-law world: the reported sqrt breakeven is where the net mean step return is zero, it is
    positive at half that size and negative at twice it."""
    r = _read()
    assert r["status"] == CS.MEASURED
    n_star = r["breakeven_sqrt_gbp"]
    f = 10 / 100
    expect = ADV * (0.001 / (f * CS.SQRT_LAW_Y * VOL)) ** 2
    assert n_star == pytest.approx(expect, rel=1e-12)
    net = lambda n: 0.001 - f * CS.impact_fraction("sqrt", notional=n, adv=ADV, daily_vol=VOL)  # noqa: E731
    assert net(n_star) == pytest.approx(0.0, abs=1e-15)
    assert net(n_star / 2) > 0 > net(n_star * 2)
    swept = {round(row["notional_gbp"], 6): row["net_mean_step"]["sqrt"] for row in r["sweep"]}
    assert swept[round(n_star, 6)] == pytest.approx(0.0, abs=1e-15)


def test_plant_every_form_breaks_even_at_its_own_size():
    r = _read()
    for form in CS.FORMS:
        n = r["legs"][0]["breakeven"][form]["notional_gbp"]
        assert 0.001 - 0.1 * CS.impact_fraction(form, notional=n, adv=ADV, daily_vol=VOL) == pytest.approx(
            0.0, abs=1e-15), form
    lo, hi = r["breakeven_band_gbp"]
    assert lo == min(r["legs"][0]["breakeven"][f]["notional_gbp"] for f in CS.FORMS)
    assert hi == max(r["legs"][0]["breakeven"][f]["notional_gbp"] for f in CS.FORMS)


def test_plant_capacity_is_quadratic_in_the_edge_under_the_sqrt_law():
    """Why the lower bound is carried: twice the edge is four times the capacity."""
    a, b = _read(m=0.0005), _read(m=0.001)
    assert b["breakeven_sqrt_gbp"] / a["breakeven_sqrt_gbp"] == pytest.approx(4.0, rel=1e-12)


def test_plant_a_non_positive_lower_bound_is_not_demonstrated():
    r = _read(lo=-0.0001)
    assert r["status"] == CS.MEASURED
    assert r["demonstrated"] == CS.NOT_DEMONSTRATED
    ok = _read(lo=0.0005)
    assert isinstance(ok["demonstrated"], dict)
    assert ok["demonstrated"]["sqrt_gbp"] == pytest.approx(r["breakeven_sqrt_gbp"] / 4.0, rel=1e-12)


def test_plant_no_edge_is_not_a_size():
    for m in (0.0, -0.002):
        r = _read(m=m)
        assert r["status"] == CS.NO_EDGE
        assert "breakeven_sqrt_gbp" not in r


def test_plant_the_most_illiquid_leg_binds():
    r = _read(legs=[_leg("DEEP.US", adv=1e9), _leg("THIN.US", adv=1e5)])
    assert r["binding_leg"] == "THIN.US"
    assert r["breakeven_sqrt_gbp"] == pytest.approx(r["legs"][1]["breakeven"]["sqrt"]["notional_gbp"])


def test_plant_a_breakeven_past_the_domain_is_not_a_capacity():
    """A buy-and-hold row (1 fill in 40 steps, the live shape) solves past 1e-1 of ADV: the established
    capacity stops at 1e-1 of ADV and says UNKNOWN beyond it."""
    r = _read(m=0.002, n=40, fills=1)
    assert r["breakeven_band_gbp"][0] > CS.PHI_ESTABLISHED_TO * ADV
    assert r["established_capacity"]["gbp"] == pytest.approx(CS.PHI_ESTABLISHED_TO * ADV)
    assert "UNKNOWN" in r["established_capacity"]["words"]
    inside = _read(m=0.0001)
    assert inside["established_capacity"]["gbp"] == pytest.approx(inside["breakeven_band_gbp"][0])


def test_plant_an_owed_exit_is_charged():
    a, b = _read(fills=1, n=40), _read(fills=1, n=40, owed_exits=1)
    assert b["fill_rate"] == pytest.approx(2 * a["fill_rate"])
    assert a["breakeven_sqrt_gbp"] / b["breakeven_sqrt_gbp"] == pytest.approx(4.0, rel=1e-12)
    assert "owed exit" in b["basis"]


def test_plant_an_impact_the_registry_already_charges_is_refused():
    r = _read(legs=[_leg(registry_prices_impact=True)])
    assert r["status"] == CS.UNMEASURED and "twice" in r["why"]


def test_plant_the_domain_is_on_the_record():
    low = _read(m=0.00001)
    assert "LOWER bound" in low["domain"]
    assert "established" in _read(m=0.0004)["domain"]


def test_plant_the_ceiling_is_read_beside_the_breakeven():
    r = _read(m=0.00001, ceiling_gbp=10_000.0)
    assert r["vs_ceiling"]["edge_consumed_below_ceiling"] is True
    assert "BELOW" in r["vs_ceiling"]["words"]
    assert _read(ceiling_gbp=10_000.0)["vs_ceiling"]["edge_consumed_below_ceiling"] is False


def test_plant_the_budget_row_carries_a_capacity_reading(tmp_path, monkeypatch):
    """The T2 wiring: fills from the T1 telemetry inside the path, the ADV from `_adv_gbp`, the volatility from
    the held daily series; an odd fill count on a leg is an owed exit."""
    import t2_live_run as T
    tel = tmp_path / "telemetry.jsonl"
    rows = [{"shape": "trade", "stage": "T1", "strategy_id": "S-X", "decided_on": d, "fills": [{"qty": 1.0}]}
            for d in ("2026-12-01", "2026-12-05", "2026-12-09")]
    rows.append({"shape": "trade", "stage": "T1", "strategy_id": "S-X", "decided_on": "2026-11-01",
                 "fills": [{"qty": 1.0}]})                      # before the path: not counted
    tel.write_text("".join(json.dumps(r) + "\n" for r in rows), encoding="utf-8")
    cache = tmp_path / "cache"
    cache.mkdir()
    with open(cache / "AAA_US_daily.csv", "w", newline="", encoding="utf-8") as fh:
        w = csv.writer(fh)
        w.writerow(["date", "close"])
        for i in range(30):
            w.writerow([f"2026-11-{i + 1:02d}" if i < 30 else "", 100.0 * (1.01 if i % 2 else 0.99)])
    monkeypatch.setattr(T, "TELEMETRY", tel)
    monkeypatch.setattr(T, "CACHE_DIR", cache)
    monkeypatch.setattr(T, "_adv_gbp", lambda inst, day: (ADV, "planted ADV"))
    path = [("2026-11-30", 1.0), ("2026-12-10", 1.01)]
    rec = {"evidence": {"mean": 0.001, "edge_lower_95": -0.0002, "n": 12, "n_informative": 10},
           "ceiling_gbp": 10_000.0}
    cap = T._capacity_for("S-X", ["AAA.US"], path, rec, "2026-12-10", pilot_gbp=200.0)
    assert cap["status"] == CS.MEASURED, cap
    assert cap["fills"] == 3 and cap["owed_exits"] == 1 and cap["n_steps"] == 10
    assert cap["fill_rate"] == pytest.approx(0.4)
    assert cap["demonstrated"] == CS.NOT_DEMONSTRATED
    assert cap["gates"] is False


# ------------------------------------------------------------------ GREEN twins

def test_twin_forms_inverse_round_trips_and_the_crossover_is_continuous():
    for form in CS.FORMS:
        for phi in (1e-6, 1e-4, 9.99e-4, 1e-3, 2e-3, 0.05):
            assert CS._g_inverse(form, CS._g(form, phi)) == pytest.approx(phi, rel=1e-9), (form, phi)
    eps = 1e-12
    assert CS._g("linear_then_sqrt", CS.PHI_STAR - eps) == pytest.approx(CS._g("linear_then_sqrt", CS.PHI_STAR),
                                                                         rel=1e-6)


def test_twin_absent_inputs_are_said_never_zero():
    assert _read(m=None)["status"] == CS.UNMEASURED
    assert _read(fills=0)["status"] == CS.UNMEASURED
    r = _read(legs=[_leg(adv=None)])
    assert r["status"] == CS.UNMEASURED and "AAA.US: ADV UNMEASURED" in r["why"]
    r = _read(legs=[_leg(vol=0.0)])
    assert r["status"] == CS.UNMEASURED and "volatility UNMEASURED" in r["why"]
    assert _read(legs=[])["status"] == CS.UNMEASURED


def test_twin_misuse_is_refused():
    with pytest.raises(CS.CapacityMisuse):
        _read(owed_exits=-1)
    with pytest.raises(CS.CapacityMisuse):
        CS.impact_fraction("sqrt", notional=1.0, adv=0.0, daily_vol=VOL)
    with pytest.raises(CS.CapacityMisuse):
        CS._g("log", 0.1)


def test_twin_every_reading_gates_nothing():
    for r in (_read(), _read(m=-1.0), _read(fills=0), _read(legs=[_leg(adv=None)])):
        assert r["gates"] is False


def test_twin_daily_vol_reads_only_to_the_as_of_day_and_refuses_a_short_window():
    rows = [{"date": f"2026-10-{d:02d}", "close": 100.0 + (d % 2)} for d in range(1, 31)]
    rows.append({"date": "2026-11-15", "close": 1e6})          # after the as-of day: never read
    sig, basis = CS.daily_vol_from_closes(rows, on="2026-10-31")
    rets = [math.log(b / a) for a, b in zip([r["close"] for r in rows[9:30]], [r["close"] for r in rows[10:30]])]
    assert sig == pytest.approx(__import__("statistics").pstdev(rets))
    assert "20 daily log returns" in basis
    short, why = CS.daily_vol_from_closes(rows[:10], on="2026-10-31")
    assert short is None and "20 needed" in why
    v, _ = CS.daily_vol_from_closes([{"date": r["date"], "value": r["close"]} for r in rows], on="2026-10-31")
    assert v == pytest.approx(sig)


def test_twin_the_wiring_records_a_failure_and_never_raises(monkeypatch):
    import t2_live_run as T

    def boom(inst, day):
        raise RuntimeError("planted")
    monkeypatch.setattr(T, "_adv_gbp", boom)
    cap = T._capacity_for("S-X", ["AAA.US"], [("2026-12-01", 1.0)], {"evidence": {"mean": 0.001}}, "2026-12-10")
    assert cap["status"] == "UNMEASURED" and "planted" in cap["why"] and cap["gates"] is False


def test_twin_no_registered_schedule_prices_impact_today():
    """Measured 2026-12-25: 0 of the registry's schedules carry an impact profile or coefficient, so the paper
    path pays none and the reading subtracts the whole modelled impact. If a profile is registered, the wiring
    refuses that leg (`registry_prices_impact`), so this twin failing is a prompt to read the record, not a bug."""
    from adaptive_apex.execution.cost_registry import build_default_registry
    assert not [s.schedule_id for s in build_default_registry().schedules
                if s.impact_profile or s.impact_coefficient]
