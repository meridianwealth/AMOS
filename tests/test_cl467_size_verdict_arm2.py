"""F123 / CL-467 — R-CL467-1 (RULED by Hussain, "yes", ledger addendum 1011): the ARCH-06 §46.3
repair of `scripts/mc_size_verdict.py`'s arm 2.

The farthest-from-breakeven bin's disagreement rate no longer has to be EXACTLY 0.0, which no
finite Monte Carlo run delivers; its one-sided 95% Clopper-Pearson UPPER limit, at the run's own
n, must be below 0.005 (one in 200, the gate's own 200-world resolution, chosen a priori in 1011).
The shape's other two clauses (a nearest bin with a rate; disagreement falling with distance) are
unchanged, and so are arms 1, 3 and 6. Arm 3's 0.881 stays RED on its own clause.

PLANT: a farthest bin whose upper limit is above 0.005 FAILS, including one whose POINT rate is
under 0.005 (the bound is the limit, never the point). TWIN: the committed record's 28 of 19,986
(upper limit 0.00192) and an exact zero pass.
"""
from __future__ import annotations

import json
import pathlib
import subprocess
import sys

import pytest

REPO = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO))

import scripts.mc_size_verdict as G  # noqa: E402


def _arm2(far_x: int, far_n: int, near=0.45, mid=0.36) -> dict:
    """One arm-2 series per n, in the gate's own shape: five bins, the farthest last."""
    bins = [{"se_from_breakeven": "[0,0.5)", "n": 9000, "disagree": None if near is None else int(near * 9000),
             "disagree_rate": near},
            {"se_from_breakeven": "[0.5,1)", "n": 8000, "disagree": 3000, "disagree_rate": 0.375},
            {"se_from_breakeven": "[1,2)", "n": 7000, "disagree": int(mid * 7000), "disagree_rate": mid},
            {"se_from_breakeven": "[2,4)", "n": 6000, "disagree": 300, "disagree_rate": 0.05},
            {"se_from_breakeven": "[4,1000000000.0)", "n": far_n, "disagree": far_x,
             "disagree_rate": far_x / far_n}]
    return {"200": bins}


def test_the_bound_is_the_ruled_one_in_200_and_the_limit_is_clopper_pearson():
    assert G.ARM2_FAR_UPPER_BOUND == 0.005
    assert G.ARM2_CONFIDENCE == 0.95
    assert G.ucl95(28, 19986) == pytest.approx(0.0019203, abs=2e-7)   # addendum 1011's break test
    assert G.ucl95(0, 7080) == pytest.approx(1 - 0.05 ** (1 / 7080), rel=1e-6)   # zero events: exact form
    assert G.ucl95(5, 5) == 1.0


def test_plant_a_farthest_bin_whose_upper_limit_exceeds_the_bound_fails():
    ok, why = G.arm2_shape(_arm2(150, 19986))          # point 0.0075, limit above 0.005
    assert ok is False and any("upper 95% limit" in w for w in why)


def test_plant_a_point_rate_under_the_bound_still_fails_when_its_limit_is_over_it():
    ok, why = G.arm2_shape(_arm2(2, 600))              # point 0.0033, limit 0.0105
    assert 2 / 600 < 0.005 and G.ucl95(2, 600) > 0.005
    assert ok is False and len(why) == 1


def test_twin_the_committed_records_farthest_bin_and_an_exact_zero_pass():
    assert G.arm2_shape(_arm2(28, 19986)) == (True, [])
    assert G.arm2_shape(_arm2(0, 7080)) == (True, [])


def test_the_shapes_other_two_clauses_are_unchanged():
    ok, why = G.arm2_shape(_arm2(0, 7080, near=None))
    assert ok is False and "no disagreement rate" in why[0]
    ok, why = G.arm2_shape(_arm2(0, 7080, near=0.30, mid=0.36))
    assert ok is False and "does not fall" in why[0]


def test_the_gate_reads_red_on_arm3_alone_and_never_on_arm2():
    """The whole gate, as shipped: arm 2 holds under the repaired bound on both n, arm 3's
    within-one-step clause stays RED as 1011 ruled (0.881), every other arm holds."""
    p = subprocess.run([sys.executable, str(REPO / "scripts" / "mc_size_verdict.py")], cwd=REPO,
                       capture_output=True, text=True, encoding="utf-8", timeout=600)
    assert p.returncode == 1, p.stdout[-2000:] + p.stderr[-2000:]
    lines = [l.strip()[2:] for l in p.stdout.splitlines() if l.startswith("  - ")]
    assert len(lines) == 1 and lines[0].startswith("arm3 n=200 window_within_one_step 0.881"), lines
    rec = json.loads((REPO / "artifacts" / G.RECORD).read_text(encoding="utf-8"))
    assert rec["verdict"] == "RED" and rec["why"] == [lines[0]]
    far = {k: v[-1] for k, v in rec["arm2_disagreement_shape"].items()}
    assert far["200"]["disagree"] == 28 and far["200"]["ucl95"] < 0.005
    assert far["30"]["disagree"] == 0
