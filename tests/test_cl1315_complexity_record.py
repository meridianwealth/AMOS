"""F306 / CL-1315: the judged object's complexity, recorded on the row, and the family-level
reader that measures whether complexity costs anything out of sample
(`adaptive_apex/research/complexity_record.py`, `scripts/complexity_profile.py`, note
`research/R-CL1315-complexity-penalty.md`). Plants first: each `test_plant_*` is RED on
8bbf0398c (no module, no script, no wiring); each `test_twin_*` is the same path healthy."""

from __future__ import annotations

import json
import pathlib
import random
import re
import sys

import pytest

REPO = pathlib.Path(__file__).resolve().parents[1]
if str(REPO / "scripts") not in sys.path:
    sys.path.insert(0, str(REPO / "scripts"))

#: abnormal_drop's shape on the registered grids (measured, note section 10): three
#: parameters, two points, one varying.
FIXED_GRID = [{"drop": 0.05, "hold": 5, "look": 1}, {"drop": 0.08, "hold": 5, "look": 1}]
#: rsi_reversion's anti-collinear band, the plateau module's own example.
BAND_GRID = [{"n": n, "lower": lo, "upper": hi}
             for n in (2, 5, 14) for lo, hi in ((20, 80), (30, 70), (35, 65))]


def _cx():
    from adaptive_apex.research import complexity_record as cx
    return cx


def _judge_body() -> str:
    src = (REPO / "scripts" / "loop_background.py").read_text(encoding="utf-8")
    i = src.index("def judge_survivor(")
    return src[i:src.index("\ndef ", i + 10)]


def _world(slope: float, families: int = 12, cells: int = 30, seed: int = 7):
    """Families with parameter counts 1..4; median holdout Sharpe = slope * k + noise."""
    rng = random.Random(seed)
    out = []
    for f in range(families):
        k = 1 + f % 4
        centre = slope * k + rng.gauss(0, 0.002)
        out += [{"family": f"fam{f}", "parameter_count": k, "axis_count": min(k, 2),
                 "holdout_sharpe": centre + rng.gauss(0, 0.01)} for _ in range(cells)]
    return out


# ---------------------------------------------------------------- the record

def test_plant_the_record_names_parameters_fixed_before_registration():
    """RED on HEAD: no module. Three parameters, one varied: the two fixed ones are named,
    because no trial in the pool counts a value chosen before the grid was registered."""
    rec = _cx().record(FIXED_GRID, judged_object="candidate", members=1)
    assert rec["parameter_count"] == 3
    assert rec["varying_parameters"] == ["drop"]
    assert rec["fixed_parameters"] == ["hold", "look"]
    assert rec["grid_points"] == 2 and rec["axis_count"] == 1
    assert rec["gates"] is False


def test_twin_the_count_is_the_plateau_doors_own():
    """One definition: the record's count and axes equal parameter_plateau.evaluate's on the
    same grid, and the collinear band is one axis, not two."""
    from adaptive_apex.research.parameter_plateau import evaluate
    rec = _cx().record(BAND_GRID, judged_object="station", members=3)
    pv = evaluate(BAND_GRID, BAND_GRID[0], [(p, 0.1) for p in BAND_GRID])
    assert rec["parameter_count"] == pv.parameter_count == 3
    assert rec["axis_count"] == pv.axis_count == 2
    assert rec["collapsed_axes"] == [["lower", "upper"]]
    assert rec["fixed_parameters"] == []


def test_plant_a_record_without_a_grid_is_refused_never_invented():
    with pytest.raises(_cx().ComplexityMisuse):
        _cx().record([], judged_object="candidate")


# ---------------------------------------------------------------- the reader

def test_plant_a_planted_complexity_cost_reads_cost_indicated():
    """RED on HEAD: no reader. Holdout Sharpe falling with k across families is found."""
    out = _cx().profile(_world(slope=-0.01), seed=1315)
    assert out["reading"] == "COST_INDICATED", out
    assert out["rho"] < 0 and out["p_one_sided"] < _cx().ALPHA
    assert out["gates"] is False


def test_twin_a_flat_world_reads_no_cost_at_a_fixed_and_a_fresh_seed():
    for seed in (1315, 2026):
        out = _cx().profile(_world(slope=0.0), seed=seed)
        assert out["reading"] == "NO_COST_MEASURED", (seed, out)


def test_twin_the_reading_is_deterministic_for_a_seed():
    a = _cx().profile(_world(slope=-0.004), seed=9)
    b = _cx().profile(_world(slope=-0.004), seed=9)
    assert a == b


def test_plant_cells_of_one_family_are_not_independent_evidence():
    """Pseudo-replication refused: two families with hundreds of cells each give a steep
    cell-level slope, and the family-level reader says it cannot read two points."""
    rows = ([{"family": "simple", "parameter_count": 1, "holdout_sharpe": 0.02}] * 400
            + [{"family": "complex", "parameter_count": 4, "holdout_sharpe": -0.02}] * 400)
    out = _cx().profile(rows, seed=1)
    assert out["reading"] == "INSUFFICIENT" and out["families"] == 2


def test_plant_one_family_under_two_counts_is_refused():
    rows = [{"family": "f", "parameter_count": 2, "holdout_sharpe": 0.0},
            {"family": "f", "parameter_count": 3, "holdout_sharpe": 0.0}]
    with pytest.raises(_cx().ComplexityMisuse):
        _cx().profile(rows, seed=1)


def test_plant_the_script_never_mixes_recorded_and_recomputed_rows(tmp_path):
    """RED on HEAD: no script. A row carrying its own block is read from it; an older row's
    count is recomputed from today's grid; the two are profiled apart."""
    import complexity_profile as cp
    store = tmp_path / "data" / "loop_state"
    store.mkdir(parents=True)
    rows = [
        {"family": "ma_cross", "instrument": "A", "interval": "1d",
         "g2_inputs": {"sharpe": 0.01}},
        {"family": "ma_cross", "instrument": "A", "interval": "1d",      # a re-read: skipped
         "g2_inputs": {"sharpe": 0.5}},
        {"family": "breakout", "instrument": "B", "interval": "1d",
         "g2_inputs": {"sharpe": -0.01},
         "complexity": {"parameter_count": 2, "axis_count": 2}},
    ]
    (store / "bg_failures.jsonl").write_text(
        "\n".join(json.dumps(r) for r in rows) + "\nnot json\n", encoding="utf-8")
    got = cp.cells(tmp_path)
    assert got["unreadable_lines"] == 1
    assert [c["family"] for c in got["sources"]["recorded"]] == ["breakout"]
    rec = got["sources"]["recomputed"]
    assert [c["family"] for c in rec] == ["ma_cross"] and rec[0]["holdout_sharpe"] == 0.01


# ---------------------------------------------------------------- the wiring

def test_plant_the_judged_row_carries_the_block():
    """RED on HEAD: judge_survivor recorded no complexity, on either judged object."""
    body = _judge_body()
    assert body.count('"complexity": _complexity,') == 1
    assert body.index('"complexity": _complexity,') > body.index('"simplicity_gate": simplicity,')
    assert "_cx.record(" in body and 'judged_object=("station" if _sb is not None' in body
    i = body.index("_cx.record(")
    assert "except Exception" in body[i:i + 600], "a raising record must never reach the judge"


def test_twin_no_door_reads_the_block():
    """The stop line: nothing but the module and its script reads a row's complexity block,
    so a recorded figure cannot become a penalty by the back door."""
    readers = re.compile(r"""\[\s*["']complexity["']\s*\]|\.get\(\s*["']complexity["']""")
    allowed = {"complexity_record.py", "complexity_profile.py"}
    hits = []
    for base in ("adaptive_apex", "scripts", "tools"):
        for p in (REPO / base).rglob("*.py"):
            if p.name in allowed:
                continue
            try:
                txt = p.read_text(encoding="utf-8", errors="replace")
            except OSError:
                continue
            if readers.search(txt):
                hits.append(str(p.relative_to(REPO)))
    assert hits == [], hits
