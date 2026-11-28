"""F11 / CL-04 after R-CL04-1 (RULED A): the regime-sizing candidates are recorded in shadow
beside each strategy's forward paper P&L, and the re-ask trigger is counted.

The PLANT: a strategy with a T1 record across a DISLOCATION call has a shadow row whose
c1 multiplier is the frozen 0.547 and whose shadow return is that multiple of the paper's.
It is RED on HEAD, because no shadow record exists. The TWIN: the same strategy in RISK_ON
is recorded at 1.0, equal to the paper."""
from __future__ import annotations

import json
import os

from adaptive_apex.testing import regime_sizing_shadow as R


def _w(root, rel, rows):
    p = os.path.join(root, rel)
    os.makedirs(os.path.dirname(p), exist_ok=True)
    with open(p, "w", encoding="utf-8") as fh:
        for r in rows:
            fh.write(json.dumps(r) + "\n")


def _world(tmp_path, state):
    root = str(tmp_path)
    _w(root, R.REG_REL, [{"strategy_id": "S-1", "family": "breakout", "instrument": "AAA.US"}])
    eq = [("2026-11-02", 1.0), ("2026-11-03", 1.02), ("2026-11-04", 0.99), ("2026-11-05", 1.0)]
    _w(root, R.T1_REL, [{"strategy_id": "S-1", "held": True, "bar_equity": [list(e)]} for e in eq])
    _w(root, R.CALLS_REL, [{"as_of_bar": d, "declared_regime": state, "phase": "live"}
                           for d, _ in eq])
    return root


def _measure(root, on="2026-11-05"):
    series = [(f"2026-10-{d:02d}", 100 + d) for d in range(1, 31)]
    return R.measure(root, on, series_for=lambda r, i: series, cost_for=lambda i: 0.001)


def test_plant_a_dislocation_bar_is_recorded_at_the_frozen_tier(tmp_path):
    root = _world(tmp_path, R.DIS)
    s = _measure(root)
    rows = R._rows(os.path.join(root, R.STORE_REL))
    assert s["written"] == len(rows) == 2           # paper bars 11-04 and 11-05; the first paper bar, 11-03, has no previous bar
    r = rows[-1]
    assert r["label"] == R.DIS and r["m_c1"] == 0.547 and r["ruling"] == "R-CL04-1"
    assert abs(r["shadow_ret_c1"] - 0.547 * r["paper_ret"]) < 1e-12


def test_twin_risk_on_is_recorded_at_one_and_equals_the_paper(tmp_path):
    root = _world(tmp_path, R.ON)
    _measure(root)
    for r in R._rows(os.path.join(root, R.STORE_REL)):
        assert r["m_c1"] == 1.0 and r["shadow_ret_c1"] == r["paper_ret"]


def test_each_bar_is_written_once(tmp_path):
    root = _world(tmp_path, R.DIS)
    _measure(root)
    assert _measure(root)["written"] == 0


def test_a_tier_change_while_held_pays_the_side_cost(tmp_path):
    root = _world(tmp_path, R.ON)
    _w(root, R.CALLS_REL, [{"as_of_bar": "2026-11-02", "declared_regime": R.ON, "phase": "live"},
                           {"as_of_bar": "2026-11-03", "declared_regime": R.ON, "phase": "live"},
                           {"as_of_bar": "2026-11-04", "declared_regime": R.DIS, "phase": "live"}])
    _measure(root)
    r = [x for x in R._rows(os.path.join(root, R.STORE_REL)) if x["bar"] == "2026-11-05"][0]
    assert abs(r["shadow_ret_c1"] - (0.547 * r["paper_ret"] - (1 - 0.547) * 0.001)) < 1e-12


def test_the_label_is_as_of_the_previous_bar_and_names_its_own_bar(tmp_path):
    root = _world(tmp_path, R.ON)
    _w(root, R.CALLS_REL, [{"as_of_bar": "2026-11-02", "declared_regime": R.DIS, "phase": "historical-sweep"}])
    _measure(root)
    for r in R._rows(os.path.join(root, R.STORE_REL)):
        assert r["label_bar"] == "2026-11-02" and r["label_phase"] == "historical-sweep"


def test_invvol_never_exceeds_one_and_sigma_star_never_looks_forward():
    vols = {"2026-11-01": 0.01, "2026-11-02": 0.01, "2026-11-03": 0.005, "2026-11-04": 0.04}
    assert R.inv_vol_multiplier(vols, "2026-11-02", "2026-11-03") == 1.0
    assert R.inv_vol_multiplier(vols, "2026-11-02", "2026-11-04") == 0.25


def test_episodes_count_only_live_runs_of_dislocation():
    calls = [{"as_of_bar": "2026-11-0%d" % i, "declared_regime": s, "phase": p} for i, s, p in
             [(1, R.DIS, "historical-sweep"), (2, R.DIS, "live"), (3, R.DIS, "live"),
              (4, R.ON, "live"), (5, R.DIS, "live")]]
    assert R.dislocation_episodes(calls) == [("2026-11-02", "2026-11-03"), ("2026-11-05", "2026-11-05")]
    assert len(R.dislocation_episodes(calls)) >= 2          # the re-ask trigger


def test_lateness_summary_reads_the_rebound_after_an_episode():
    rows = [{"strategy_id": "S-1", "bar": f"2026-11-{d:02d}", "paper_ret": 0.01,
             "shadow_ret_c1": 0.00547, "shadow_ret_invvol": 0.01} for d in range(1, 8)]
    s = R.lateness_summary(rows, [("2026-11-01", "2026-11-02")])
    assert s["rebound"][0]["bars"] == 5 and s["rebound"][0]["c1_minus_paper"] < 0
    assert s["book"]["paper"][0] > s["book"]["c1"][0]
