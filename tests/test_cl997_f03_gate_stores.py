"""F03 / CL-997: `scripts/mc_f03_data_gate.py` on a root that does not hold its live stores.

THE GAP (research/R-CL997-f03-gate-stores.md, Gap). The gate reads live stores
under its own root (the daily cache, `bg_passes.jsonl`, MXNZAR's daily file,
the screening register) and had no precondition that they are there. Where they
are absent it either CRASHED (I2's open of `bg_passes.jsonl`, rc 1, read as a
code RED) or passed VACUOUSLY (I1 over a clean pool of zero series reads OK).
Neither is a verdict on the data gate. The gate now REFUSES (exit 2 with a
REFUSED line naming the route that carries the stores, CL-958's REFUSED class),
and an invariant whose sample pool comes up short refuses instead of passing.

Plants are RED on the gate as it stood (b961c81a); each twin is GREEN on it.
"""
from __future__ import annotations

import importlib.util
import json
import math
import os
import random
import shutil
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
GATE = ROOT / "scripts" / "mc_f03_data_gate.py"


@pytest.fixture
def gate(monkeypatch):
    """The gate module, imported from its file. Its import chdirs to the repository;
    the test's own cwd is restored after."""
    here = os.getcwd()
    spec = importlib.util.spec_from_file_location("mc_f03_data_gate_cl997", GATE)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    yield mod
    os.chdir(here)


def _walk(n: int, seed: int):
    """A clean daily series: a seeded geometric walk, sd 1% a day, no seam, no flat run."""
    rng = random.Random(seed)
    d0, v, out = 0, 100.0, []
    import datetime as dt
    day = dt.date(2015, 1, 5)
    while len(out) < n:
        if day.weekday() < 5:
            v *= math.exp(rng.gauss(0.0, 0.01))
            out.append((day.isoformat(), round(v, 6)))
        day += dt.timedelta(days=1)
    return out


def _write_series(path: Path, rows) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "w", encoding="utf-8", newline="\n") as fh:
        fh.write("date,value\n")
        for d, v in rows:
            fh.write(f"{d},{v}\n")


def _bare_root(tmp_path: Path) -> Path:
    """A root with the gate's CODE-side inputs (its check registry) and none of its live stores:
    what a session worktree or a store-less export holds."""
    root = tmp_path / "root"
    (root / "config").mkdir(parents=True)
    shutil.copy(ROOT / "config" / "data_gate_checks.yaml", root / "config" / "data_gate_checks.yaml")
    (root / "data" / "cache").mkdir(parents=True)
    return root


def _point(gate, monkeypatch, root: Path) -> None:
    monkeypatch.setattr(gate, "REPO", str(root))
    monkeypatch.setattr(gate, "CACHE", str(root / "data" / "cache"))
    monkeypatch.setattr(gate, "OUT", str(root / "artifacts" / "f03"))
    if hasattr(gate, "PASSES"):
        monkeypatch.setattr(gate, "PASSES", str(root / "data" / "loop_state" / "bg_passes.jsonl"))


def _stored_root(tmp_path: Path, n_series: int) -> Path:
    """A root holding every store the gate reads: the passes, MXNZAR's daily file, the screening
    register and `n_series` clean daily series."""
    root = _bare_root(tmp_path)
    ls = root / "data" / "loop_state"
    ls.mkdir(parents=True)
    (ls / "bg_passes.jsonl").write_text(json.dumps(
        {"instrument": "X.US", "interval": "1h", "family": "f", "strategy_id": "S", "run_on": "2026-11-30"}) + "\n",
        encoding="utf-8")
    _write_series(root / "data" / "cache" / "MXNZAR_FOREX_daily.csv", _walk(1600, 1))
    (root / "data" / "compliance").mkdir(parents=True)
    (root / "data" / "compliance" / "screening_register.jsonl").write_text("", encoding="utf-8")
    for i in range(n_series):
        _write_series(root / "data" / "cache" / f"S{i:02d}_US_daily.csv", _walk(1600, 100 + i))
    return root


# ---------------------------------------------------------------- plant 1 and its twin: main()
def test_plant_a_root_without_its_stores_is_REFUSED_not_crashed(gate, monkeypatch, tmp_path, capsys):
    """RED on b961c81a: I1 passes over an empty cache, then I2's open of bg_passes.jsonl raises
    FileNotFoundError (the CL-997 crash, rc 1 as a process). Now: exit 2, a REFUSED line, each
    absent store named, and the route that carries the stores."""
    root = _bare_root(tmp_path)
    _point(gate, monkeypatch, root)
    rc = gate.main([])
    out = capsys.readouterr().out
    assert rc == 2, out
    assert "REFUSED" in out
    assert "bg_passes.jsonl" in out and "MXNZAR_FOREX_daily.csv" in out
    assert "screening_register.jsonl" in out
    assert "tools/worktree.py gate" in out
    assert "VERDICT" not in out, "a refused run must print no verdict"
    # release_gates.read_run reads rc 2 with "usage:" as NEEDS_ARGS (never failing); a refusal must
    # stay a failing RED there, and read as REFUSED by red_routing
    assert "usage:" not in out
    from adaptive_apex.governance import red_routing as RR
    from adaptive_apex.governance import release_gates as RG
    assert RG.read_run({"rc": rc, "tail": out}) in RG.FAILING
    assert RR.kind_of({"rc": rc, "tail": out}) == RR.REFUSED


def test_twin_a_root_holding_its_stores_is_not_refused(gate, monkeypatch, tmp_path, capsys):
    """GREEN twin, same main(): every store present, so the gate runs and gives a verdict.
    `run` is replaced by a stub so the twin measures the precondition, not the invariants."""
    root = _stored_root(tmp_path, 24)
    _point(gate, monkeypatch, root)
    monkeypatch.setattr(gate, "run", lambda seed, plant: ({"I1": True}, {"I1": []}))
    rc = gate.main([])
    out = capsys.readouterr().out
    assert rc == 0, out
    assert "REFUSED" not in out
    assert "VERDICT GREEN" in out


# ---------------------------------------------------------------- plant 2 and its twin: I1's pool
def test_plant_I1_over_a_short_pool_refuses_instead_of_passing_vacuously(gate, monkeypatch, tmp_path):
    """RED on b961c81a: I1 over a cache with 3 clean series returns ok=True on 3 of the 12 it
    samples (and on 0 of 12 over an empty cache). Now: the short pool raises StoresAbsent."""
    root = _stored_root(tmp_path, 3)
    _point(gate, monkeypatch, root)
    registry = gate.ga.load(str(ROOT))
    with pytest.raises(getattr(gate, "StoresAbsent", LookupError)):
        gate.i1_detectors(random.Random(1), registry, None)


def test_twin_I1_over_a_full_pool_runs_and_catches_its_plants(gate, monkeypatch, tmp_path):
    """GREEN twin, same i1_detectors path: 12 clean series, so I1 samples all 12 and reads OK."""
    root = _stored_root(tmp_path, 12)
    _point(gate, monkeypatch, root)
    registry = gate.ga.load(str(ROOT))
    ok, res = gate.i1_detectors(random.Random(1), registry, None)
    assert res["per_plant_of_12"]["none"] == 12
    assert ok, [r for r in res["rows"] if not r["ok"]]
