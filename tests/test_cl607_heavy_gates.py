"""F140 / CL-607: the heavy-gate replay scores thinning options by the definitions it states."""
from __future__ import annotations

import importlib.util
from pathlib import Path


def _gate():
    spec = importlib.util.spec_from_file_location(
        "mc_cl607", Path(__file__).resolve().parents[1] / "scripts" / "mc_cl607_heavy_gates.py")
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


def test_a_direct_hit_is_the_gate_or_a_module_it_imports_directly():
    m = _gate()
    im = {"scripts/mc_h.py": {"adaptive_apex/a.py"}}
    assert m.direct_hit("scripts/mc_h.py", {"scripts/mc_h.py"}, im)
    assert m.direct_hit("scripts/mc_h.py", {"adaptive_apex/a.py"}, im)
    assert not m.direct_hit("scripts/mc_h.py", {"adaptive_apex/far.py"}, im)


def test_the_options_defer_a_heavy_red_only_where_they_skip_the_gate():
    m = _gate()
    wide = {"scripts/mc_h.py": {"adaptive_apex/a.py", "adaptive_apex/far.py"}}
    direct = {"scripts/mc_h.py": {"adaptive_apex/a.py"}}
    closes = [{"id": "near", "head": "h1", "changed": {"adaptive_apex/a.py"}},
              {"id": "far", "head": "h2", "changed": {"adaptive_apex/far.py"}}]
    verdict = {("scripts/mc_h.py", "h1"): "RED", ("scripts/mc_h.py", "h2"): "RED"}
    res, with_heavy = m.score(closes, {"scripts/mc_h.py": 3600.0}, verdict, direct, wide, 1800.0)
    assert with_heavy == 2
    assert (res["O0"]["deferred"], res["O1"]["deferred"], res["O2"]["deferred"]) == (0, 2, 1)
    assert (res["O0"]["hours"], res["O1"]["hours"], res["O2"]["hours"]) == (2.0, 0.0, 1.0)
