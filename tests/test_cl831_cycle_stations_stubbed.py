"""F214 / CL-831: every station the tester cycle reaches is stubbed by the ONE stub set, and
every test that drives the cycle uses it (research/R-CL831-cycle-station-stubs.md).

THE PLANT. `test_every_test_that_drives_the_cycle_uses_the_one_stub_set` is RED on HEAD
db40cd4b: tests/test_f132_station_timing.py and tests/test_cl557_tester_bar_refresh.py each
stub by hand, and neither stubs `regime_sizing_shadow`. That is how seven tests wrote the
live store in close runs and stayed green in every worktree.

THE TWIN. `test_the_cycle_under_the_stub_set_writes_nothing_under_a_planted_root` drives the
real `one_cycle` over a root where the real shadow WOULD write, and asserts that no file
under it changed.

The census tests hold `tests/tester_cycle_stubs.py` to `one_cycle`'s own source, so the
next station added fails here, in its author's focused run, in any tree.
"""
from __future__ import annotations

import ast
import json
import os
import re
import shutil
import sys
import types
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO))

from tests import tester_cycle_stubs as stubs  # noqa: E402

_SRC = REPO / "scripts" / "loop_tester.py"


def _one_cycle_node():
    tree = ast.parse(_SRC.read_text(encoding="utf-8"))
    for node in tree.body:
        if isinstance(node, ast.FunctionDef) and node.name == "one_cycle":
            return node
    raise AssertionError("scripts/loop_tester.py has no one_cycle")


def timed_names(node) -> set:
    """Every `_timed(<anything>, "NAME")` in the function, whichever dict it times into."""
    out = set()
    for n in ast.walk(node):
        if (isinstance(n, ast.Call) and isinstance(n.func, ast.Name) and n.func.id == "_timed"
                and len(n.args) == 2 and isinstance(n.args[1], ast.Constant)):
            out.add(n.args[1].value)
    return out


def body_imports(node) -> set:
    """Every (module, name) the function imports inside its body; `import X` gives (X, None)."""
    out = set()
    for n in ast.walk(node):
        if isinstance(n, ast.ImportFrom):
            out |= {(n.module, a.name) for a in n.names}
        elif isinstance(n, ast.Import):
            out |= {(a.name, None) for a in n.names}
    return out


def test_every_timed_station_of_the_cycle_is_in_the_one_table_and_no_stale_one():
    names = timed_names(_one_cycle_node())
    assert names, "the census read no station: the reader is broken, not the cycle clean"
    assert names - set(stubs.STATIONS) == set(), "a cycle station with no stub"
    assert set(stubs.STATIONS) - names == set(), "a stub for a station the cycle no longer has"


def test_every_import_inside_the_cycle_is_a_stubbed_target():
    targets = set(stubs.STATIONS.values()) | set(stubs.INERT.values())
    whole = {m for m, a in targets if a == "run"}           # a module replaced whole
    # An UPPER_CASE name is a constant the cycle reads (lineage_probe's TESTER_READS), not
    # something it calls; every other imported name must be a stubbed target.
    missing = sorted(f"{m}:{a}" for m, a in body_imports(_one_cycle_node())
                     if (m, a) not in targets and not (a is None and m in whole)
                     and not (a and a.isupper()))
    assert missing == [], f"imported in one_cycle and not stubbed: {missing}"


_DRIVES = re.compile(r"\b(?:lt|loop_tester)\.one_cycle\(")


def test_every_test_that_drives_the_cycle_uses_the_one_stub_set():
    """THE PLANT: RED on HEAD db40cd4b, where both drivers stub by hand."""
    tdir = REPO / "tests"
    drivers = sorted(p.name for p in tdir.glob("test_*.py")
                     if _DRIVES.search(p.read_text(encoding="utf-8", errors="replace")))
    assert drivers, "no driver found: the census reads nothing"
    bare = [n for n in drivers
            if "stub_cycle(" not in (tdir / n).read_text(encoding="utf-8", errors="replace")]
    assert bare == [], f"drives one_cycle without tests/tester_cycle_stubs.stub_cycle: {bare}"


# ---- the behavioural leg ---------------------------------------------------------------

def _plant(root: Path) -> None:
    """A world where the REAL regime-sizing shadow writes: one live strategy, four T1 bars,
    calls on each bar (the CL-04 plant's own world, tests/test_cl04_regime_sizing_shadow.py)."""
    from adaptive_apex.testing import regime_sizing_shadow as R

    def w(rel, rows):
        p = root / rel
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text("".join(json.dumps(r) + "\n" for r in rows), encoding="utf-8")
    eq = [("2026-11-02", 1.0), ("2026-11-03", 1.02), ("2026-11-04", 0.99), ("2026-11-05", 1.0)]
    w(R.REG_REL, [{"strategy_id": "S-1", "family": "breakout", "instrument": "AAA.US"}])
    w(R.T1_REL, [{"strategy_id": "S-1", "held": True, "bar_equity": [list(e)]} for e in eq])
    w(R.CALLS_REL, [{"as_of_bar": d, "declared_regime": R.DIS, "phase": "live"} for d, _ in eq])


def _snapshot(root: Path) -> dict:
    return {str(p.relative_to(root)): p.read_bytes() for p in root.rglob("*") if p.is_file()}


def test_the_planted_world_is_live_for_the_real_shadow(tmp_path):
    """Without this the twin below could pass on a world where nothing would write."""
    from adaptive_apex.testing import regime_sizing_shadow as R
    _plant(tmp_path)
    assert R.measure(str(tmp_path), "2026-11-05")["written"] >= 1


def test_the_cycle_under_the_stub_set_writes_nothing_under_a_planted_root(tmp_path, monkeypatch):
    """THE TWIN: the real one_cycle, with REPO pointed at a planted root, under the stub set."""
    _plant(tmp_path)
    before = _snapshot(tmp_path)
    rows = []
    lt = stubs.stub_cycle(monkeypatch, progress=rows.append)
    monkeypatch.setattr(lt, "REPO", tmp_path)
    monkeypatch.setattr(lt, "_TIMING_CLOCK", None)
    monkeypatch.setattr(lt, "_CYCLE_NOW", None)
    lt.one_cycle("2026-11-05")
    assert len(rows) == 1
    assert _snapshot(tmp_path) == before, "a station reached a real writer under the stub set"


def test_make_replaces_one_station_by_name_and_leaves_the_rest_stubbed(tmp_path, monkeypatch):
    _plant(tmp_path)
    seen = []
    lt = stubs.stub_cycle(monkeypatch, progress=lambda r: None,
                          make=lambda n: (lambda *a, **k: seen.append(n) or {"x": 1})
                          if n == "holder_restatement" else None)
    monkeypatch.setattr(lt, "REPO", tmp_path)
    monkeypatch.setattr(lt, "_TIMING_CLOCK", None)
    monkeypatch.setattr(lt, "_CYCLE_NOW", None)
    row = lt.one_cycle("2026-11-05")
    assert seen == ["holder_restatement"] and row["holder_restatement"] == {"x": 1}
    assert row["regime_sizing_shadow"] == {}
