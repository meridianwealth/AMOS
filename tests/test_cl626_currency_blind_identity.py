"""F118 / CL-626: mc_f57's CURRENCY-BLIND arm alarms on an identity break, not a size.

A section 46.3 repair RULED by Hussain, "recommended" (ledger e2a0024c). The
arm's twin "must agree to the digit", but it alarmed on a score gap above the
0.05 materiality line, so on seed 20261110 the plant's gap (0.04972) fell
under the line and the gate read RED on unchanged code. The arm now alarms on
a gap above TOL_IDENTITY = 1e-9 (chosen a priori; research note
`research/R-F118-station3-2026-11-16.md` section 3).

RED plant: the converter that ignores FX, on the row's own seed, through the
gate's real `run`. GREEN twin: the shipped converter on the same world.
"""
from __future__ import annotations

import os
import sys

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, "scripts"))

import mc_f57_proxy_fidelity as gate  # noqa: E402

ROW_SEED = 20261110     # the seed CL-626 was logged on: plant gap 0.04972 under the old 0.05 line


def _cb(seed):
    return {r["world"]: r for r in gate.run(seed) if r["arm"] == "CURRENCY-BLIND"}


def test_the_fx_blind_converter_alarms_on_the_seed_whose_gap_fell_under_the_old_line():
    """RED plant on the real path: the gap is under 0.05 and still alarms."""
    plant = _cb(ROW_SEED)["plant"]
    assert plant["detail"]["gap"] < gate.TOL_SCORE
    assert plant["alarmed"] is True


def test_the_shipped_converter_stays_quiet_on_the_same_world():
    """GREEN twin: the shipped converter agrees to the digit."""
    twin = _cb(ROW_SEED)["twin"]
    assert twin["detail"]["gap"] <= gate.TOL_IDENTITY
    assert twin["alarmed"] is False


def test_the_identity_line_sits_between_float_noise_and_the_smallest_plant_gap():
    """The a-priori line, pinned to its stated basis (638 seeds measured)."""
    assert 2.86e-14 * 1e4 < gate.TOL_IDENTITY < 9.77e-4 * 1e-5
