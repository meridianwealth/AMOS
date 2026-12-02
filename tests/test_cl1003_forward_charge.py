"""F230 / CL-1003: the forward record charges a verdict of record the cost of ITS OWN DAY when its row carries none.

research/R-CL1003-forward-charge.md. Before this build `follow` read the charge from the row only
(`row["cost"]["round_trip_bps"]`, else 0), so every row judged before the F10 fold (2026-10-12) was walked at
charge 0, refused by the shipped engine, and excluded: 2,355 of 3,393 verdicts of record (measured 2026-11-30).

Plants (RED on HEAD 065d11ec, where `follow` takes no pricer and re-prices nothing):
  * `test_cl1003_plant_a_costless_verdict_is_walked_at_its_own_days_charge`
  * `test_cl1003_plant_the_reprice_reads_no_bar_after_the_verdict`
  * `test_cl1003_plant_an_unpriceable_verdict_is_excluded_with_its_own_reason`
  * `test_cl1003_plant_price_cell_answers_the_registry_for_a_registry_instrument`
Twin (green on both): `test_cl1003_twin_a_row_charge_is_used_unchanged_and_never_repriced`.
"""
from __future__ import annotations

import datetime as _dt
import math
import random

import pytest

from adaptive_apex.health import forward_separation as FS

RUN_ON = "2026-09-10"


def _series(n_after=60, seed=3):
    import scripts.run_specifications as rs
    rng = random.Random(seed)
    d0 = _dt.date.fromisoformat(RUN_ON) - _dt.timedelta(days=rs.WARMUP + 300)
    n = rs.WARMUP + 300 + n_after
    days = [(d0 + _dt.timedelta(days=i)).isoformat() for i in range(n)]
    assert days[rs.WARMUP + 300] == RUN_ON
    px, out = 100.0, []
    for d in days:
        px *= math.exp(rng.gauss(0.0003, 0.01))
        out.append((d, px))
    return out


def _row(**kw):
    r = {"strategy_id": "S-CL1003", "family": "buy_and_hold", "instrument": "X.US",
         "run_on": RUN_ON + " 04:00", "data": {"consumed": {"last": RUN_ON}},
         "g1_state": "FAILED", "final_pass": False}
    r.update(kw)
    return r


SPECS = {"X.US": ({"symbol": "X.US"}, "equities_singles")}


class _Price:
    def __init__(self, cost):
        self.cost, self.source, self.basis, self.band, self.measured_on = cost, "class_interim", "planted", None, ""


def _pricer(cost=0.003, seen=None):
    def p(sym, spec, *, cls, run_on, series):
        if seen is not None:
            seen.append({"sym": sym, "cls": cls, "run_on": run_on, "last_bar": series[-1][0] if series else None})
        return _Price(cost)
    return p


def test_cl1003_plant_a_costless_verdict_is_walked_at_its_own_days_charge():
    seen = []
    c = FS.follow(_row(), _series(), specs=SPECS, pricer=_pricer(0.003, seen))
    assert c["forward"], c.get("reason")
    assert c["charge_source"] == FS.CHARGE_REPRICED
    assert c["cost_side"] == pytest.approx(0.0015)
    assert seen and seen[0]["run_on"] == RUN_ON and seen[0]["cls"] == "equities_singles"


def test_cl1003_plant_the_reprice_reads_no_bar_after_the_verdict():
    seen = []
    FS.follow(_row(), _series(), specs=SPECS, pricer=_pricer(0.003, seen))
    assert seen[0]["last_bar"] is not None and seen[0]["last_bar"] <= RUN_ON


def test_cl1003_plant_an_unpriceable_verdict_is_excluded_with_its_own_reason():
    def raising(sym, spec, *, cls, run_on, series):
        raise RuntimeError("no schedule, no block, no peers")
    c = FS.follow(_row(), _series(), specs=SPECS, pricer=raising)
    assert c["forward"] == []
    assert c["reason"].startswith(FS.NO_CHARGE_REASON)
    assert "PaperMisuse" not in c["reason"]
    c2 = FS.follow(_row(instrument="Y.US"), _series(), specs=SPECS, pricer=_pricer())
    assert c2["forward"] == [] and c2["reason"].startswith(FS.NO_CHARGE_REASON)


def test_cl1003_twin_a_row_charge_is_used_unchanged_and_never_repriced(monkeypatch):
    # The same path, healthy: the row carries its charge. Called exactly as before this build (no pricer,
    # no specs), so it runs on HEAD too; after it, the loop's pricer is made to fail if reached.
    import scripts.loop_background as lb

    def must_not_run(*a, **k):
        raise AssertionError("a row that carries its charge is never re-priced")
    monkeypatch.setattr(lb, "price_cell", must_not_run, raising=False)
    c = FS.follow(_row(cost={"round_trip_bps": 14.0}), _series())
    assert c["forward"], c.get("reason")
    assert c["cost_side"] == pytest.approx(14.0 / 2e4)
    assert c.get("charge_source", "row") == "row"


def test_cl1003_plant_price_cell_answers_the_registry_for_a_registry_instrument():
    import scripts.loop_background as lb
    from adaptive_apex.research import cell_cost as CC
    on = "2026-11-02"
    reg = CC.registry_cost("BTC-USD", as_of=on)
    assert reg.priced, reg.reason
    p = lb.price_cell("BTC-USD", {"symbol": "BTC-USD"}, cls="crypto", run_on=on,
                      series=[(on, 70000.0)])
    assert p.source == CC.REGISTRY
    assert p.cost == reg.round_trip and p.band is None and p.measured_on == ""
