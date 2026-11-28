"""CL-246 (F76): the admission setting chosen by an expected loss that counts the later stages.

Hussain (relayed 2026-11-13): one balanced setting whose residual risk the later stages are measured to
mitigate. `scripts/mc_cl246_loss.py` is that calculation. It did not exist on 0f118fa1, so these plants
are RED there by import. Hermetic: planted inputs and planted SPA curves, with no live store read.
"""

from __future__ import annotations

from scripts import mc_cl246_loss as M

INP = {"looks_per_week": 12, "universe": 120, "edge_z": [2.0, 3.0], "cell_rho": 0.1,
       "arrival_per_week": 2.0, "instrument_share": 0.5}
CURVES = {f"rho0.0_{lab}": {str(k): p - 0.01 * k for k in (0, 1, 2, 4, 8, 16)}
          for lab, p in (("as_passed", 0.5), ("half", 0.2))}


def _rows():
    M.PLANT = None
    return M.losses(11, INP, CURVES, n_fam=80)


def test_plant_fakes_reaching_money_fall_as_the_reading_tightens_and_downstream_counts():
    rows = _rows()
    res = M.invariants([rows])
    assert res["I1"]["green"], "F must not rise as a reading tightens"
    assert res["I3"]["green"], "the ideal admission bounds the real loss"
    a = rows["A_as_built"]["literal@0.05|weekly"]["F"]
    b = rows["B_g62_wired"]["literal@0.05|weekly"]["F"]
    assert b < a / 20, "G6-2's false-confirm rate must enter arm B"


def test_plant_the_rule_picks_one_setting_and_names_its_flat_band():
    rows = _rows()
    for arm in M.STAGES:
        best, mean, flat, robust = M.choose([rows], arm)
        assert best in mean and best == flat[0]
        assert all(mean[k] <= mean[best] * (1 + M.FLAT) for k in flat)
        assert len(robust) == len(M.W_GRID) * len(M.PI_GRID)


def test_plant_the_preregistration_states_the_rule_and_adopts_nothing():
    for word in ("BEFORE any loss was computed", "HALF edge", "within 10%", "No setting is adopted",
                 "not on the money path today"):
        assert word in M.PREREG, word
