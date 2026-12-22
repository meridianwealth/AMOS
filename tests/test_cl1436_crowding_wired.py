"""F341 / CL-1436 (PROVISIONAL R-CL1436-1): crowding v2 gets its boundary caller.

The gap: the ratified v2 (addendum 178) had no caller, so every patch entered the attention
index uncrowded (C-O13 unmet; 4,724 of 4,731 index rows read 0.0). Plants are RED on the
commit before the build (no caller exists); twins are the healthy paths of the same code.
Research note: research/R-CL1436-1-crowding-measure.md.
"""
from __future__ import annotations

import ast
import datetime as dt
from pathlib import Path

import numpy as np

from adaptive_apex.prospecting import crowding as CR
from adaptive_apex.prospecting.attention_index import PatchEvidence, attention_index

REPO = Path(__file__).resolve().parents[1]
WEEKS = 320
START = dt.date(2019, 1, 4)


def _keys():
    out = []
    for k in range(WEEKS):
        y, w, _ = (START + dt.timedelta(weeks=k)).isocalendar()
        out.append((y, w))
    return out


def _world(seed=1436):
    """Two patches of 25 over one market: X carries a crowding onset on its
    selected set over the last 52 weeks (the gate's world C); Y is null."""
    rng = np.random.default_rng(seed)
    keys = _keys()
    market = rng.normal(0, 0.02, WEEKS)
    weekly, patch_of, class_of, selected = {}, {}, {}, {}
    for patch in ("X", "Y"):
        s = rng.normal(0, 0.015, WEEKS)
        R = (np.outer(market, rng.uniform(0.5, 1.5, 25))
             + np.outer(s, rng.uniform(0.5, 1.5, 25)) + rng.normal(0, 0.02, (WEEKS, 25)))
        if patch == "X":
            R[-52:, :10] += rng.normal(0, 0.6 * 0.02, 52)[:, None]
        names = [f"{patch}{j:02d}" for j in range(25)]
        for j, name in enumerate(names):
            weekly[name] = dict(zip(keys, R[:, j].tolist()))
            patch_of[name], class_of[name] = patch, "equity"
        selected[(patch, "trend")] = names[:10]
    end = START + dt.timedelta(weeks=WEEKS)
    return dict(weekly=weekly, patch_of=patch_of, class_of=class_of,
                selected=selected, on=end.isoformat())


# --- plants: RED before the build -------------------------------------------------

def test_plant_a_crowded_onset_patch_reads_crowded_at_its_boundary():
    """The gate's world C, on the shipped caller: the crowded patch's selected set
    reads in the top two quintiles of its own boundary history."""
    w = _world()
    rec = CR.boundary_record(phase="2025Q2", **w)
    assert rec["patches"]["X"] is not None and rec["patches"]["X"] >= 0.75
    cell = next(c for c in rec["cells"] if c["patch"] == "X")
    assert cell["n_selected"] == 10 and len(cell["prior"]) == CR.BOUNDARY_HISTORY


def test_plant_the_tick_hands_crowding_to_the_index():
    """scripts/run_prospecting.py passes `crowding=` to every PatchEvidence it builds
    and reads it from the phase's boundary record."""
    tree = ast.parse((REPO / "scripts" / "run_prospecting.py").read_text(encoding="utf-8"))
    calls = [n for n in ast.walk(tree) if isinstance(n, ast.Call)
             and getattr(n.func, "id", None) == "PatchEvidence"]
    assert calls and all(any(k.arg == "crowding" for k in c.keywords) for c in calls)
    names = {getattr(n.func, "attr", None) for n in ast.walk(tree) if isinstance(n, ast.Call)}
    assert {"phase_crowding", "record_boundary", "boundary_record"} <= names


# --- twins: the healthy paths -----------------------------------------------------

def test_twin_held_off_record_leaves_the_index_unchanged(tmp_path):
    """The pre-registered RED branch: measured and recorded, applied False, so the
    index sees None for every patch, with the reason named. (F348 / CL-1465, 2026-12-22:
    R-CL1436-1 is ruled yes and the flag is on, so the held-off branch is asked for by
    `apply=False`; test_cl1465_crowding_switched_on pins the flag.)"""
    w = _world()
    path = tmp_path / "crowding_boundaries.jsonl"
    rec = CR.boundary_record(phase="2025Q2", apply=False, **w)
    assert CR.record_boundary(path, rec) is True
    crowd, basis = CR.phase_crowding(path, "2025Q2")
    assert set(crowd) == {"X", "Y"} and all(v is None for v in crowd.values())
    assert "NOT applied" in basis and "R-CL1436-1" in basis


def test_twin_one_record_per_phase(tmp_path):
    """A tick reads the frozen phase: a second record for the same phase appends
    nothing, and an unrecorded phase reads unmeasured."""
    w = _world()
    path = tmp_path / "crowding_boundaries.jsonl"
    rec = CR.boundary_record(phase="2025Q2", **w)
    assert CR.record_boundary(path, rec) is True
    assert CR.record_boundary(path, rec) is False
    assert len(CR.boundary_rows(path)) == 1
    assert CR.phase_crowding(path, "2025Q3") == ({}, "crowding: no boundary record for "
                                                     "2025Q3 — unmeasured")


def test_twin_applied_record_is_clipped_and_the_index_accepts_it(tmp_path):
    """Once ruled on, a patch folded to 1.0 is clipped to 0.999 (the ratified clip)
    and the attention index takes it and names it."""
    w = _world()
    rec = CR.boundary_record(phase="2025Q2", apply=True, **w)
    rec["patches"]["X"] = 1.0
    path = tmp_path / "crowding_boundaries.jsonl"
    CR.record_boundary(path, rec)
    crowd, basis = CR.phase_crowding(path, "2025Q2")
    assert crowd["X"] == 0.999 and "clipped" in basis
    iv = attention_index(PatchEvidence(patch_id="X", looks=10, finds=1.0, spend=10.0,
                                       trials_in_cluster=0, crowding=crowd["X"]),
                         pool_yield_per_cost=0.1, window_looks=20)
    assert iv.value >= 0.0 and "crowding" in iv.basis


def test_twin_thin_cells_stay_unmeasured():
    """A cell with fewer than MIN_MEMBERS selected instruments scores None and its
    patch carries None, never a zero."""
    w = _world()
    w["selected"] = {("Y", "trend"): ["Y00", "Y01"]}
    rec = CR.boundary_record(phase="2025Q2", **w)
    assert rec["patches"] == {"Y": None}
    assert rec["cells"][0]["score"] is None
