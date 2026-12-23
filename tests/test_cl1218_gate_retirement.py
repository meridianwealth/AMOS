"""F118 / CL-1218 — the gate census and the governed retirement route.

Plants (RED before the build) and twins (green either way). `research/R-CL1218-gate-retirement-route.md`.
"""
from __future__ import annotations

from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parents[1]

LEDGER = """## Addendum 10 — a sitting
text
RULINGS: R-CL9-1 (CL-9) — RULED by Hussain, 2026-12-22: *"retire it"* (D). R-CL8-1 (CL-8) — returned.

## Addendum 11 — another
RULINGS: none yet.
"""

RULED_GATE = '"""Pre-registered in research/R-CL9-1-x.md (R-CL9-1)."""\nprint(1)\n'
PLAIN_GATE = '"""A plain gate."""\nprint(1)\n'


def _tree(tmp_path: Path, files: dict) -> Path:
    for rel, text in files.items():
        p = tmp_path / rel
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(text, encoding="utf-8")
    return tmp_path


def _GR():
    from adaptive_apex.governance import gate_retirement as GR
    return GR


# ------------------------------------------------------------------ plants
def test_plant_gate_index_drops_a_retired_gate(tmp_path, monkeypatch):
    """PLANT: a retired gate leaves the ONE index every selector uses."""
    GR = _GR()
    from adaptive_apex.governance import release_gates as RG
    root = _tree(tmp_path, {"scripts/mc_old.py": PLAIN_GATE, "scripts/mc_new.py": PLAIN_GATE})
    monkeypatch.setattr(GR, "RETIRED", {"scripts/mc_old.py": GR.Retirement("CL-1", 1, "2026-12-23", "SUPERSEDED",
                                                                           "scripts/mc_new.py")})
    idx = RG.gate_index(root)
    assert "scripts/mc_old.py" not in idx
    assert "scripts/mc_new.py" in idx


def test_plant_the_ruled_trackers_are_not_selected_on_this_tree():
    """PLANT: R-CL1153-1 (addendum 1863) retired the two superseded R-CL616-7 trackers; the third stays."""
    GR = _GR()
    assert "scripts/mc_rcl616_7_tracker.py" in GR.RETIRED
    assert "scripts/mc_rcl616_7_tracker_v2.py" in GR.RETIRED
    assert "scripts/mc_rcl616_7_tracker_v3.py" not in GR.RETIRED
    idx = GR.retire({g: set() for g in ("scripts/mc_rcl616_7_tracker.py", "scripts/mc_rcl616_7_tracker_v2.py",
                                        "scripts/mc_rcl616_7_tracker_v3.py")})
    assert list(idx) == ["scripts/mc_rcl616_7_tracker_v3.py"]


def test_plant_the_committed_list_stands_against_the_committed_ledger():
    """PLANT: every entry of the real list has its authority on the real ledger, its file, its successor, and is
    not also accepted RED."""
    GR = _GR()
    ledger = (REPO / "MILESTONE_LEDGER.md").read_text(encoding="utf-8", errors="replace")
    assert GR.refusals(REPO, ledger) == []


def test_plant_a_ruling_not_ruled_in_its_addendum_is_refused(tmp_path):
    GR = _GR()
    root = _tree(tmp_path, {"scripts/mc_x.py": RULED_GATE})
    for e in (GR.Retirement("R-CL8-1", 10, "d", "ANSWERED", None),    # returned, not ruled
              GR.Retirement("R-CL9-1", 11, "d", "ANSWERED", None),    # wrong addendum
              GR.Retirement("R-CL9-1", 99, "d", "ANSWERED", None)):   # no such addendum
        out = GR.refusals(root, LEDGER, {"scripts/mc_x.py": e}, accepted=())
        assert len(out) == 1 and "not RULED" in out[0], (e, out)


def test_plant_a_row_authority_on_a_gate_that_cites_a_ruling_is_refused(tmp_path):
    """PLANT: the row's own line — a gate standing on a ruling or pre-registration is Hussain's per gate."""
    GR = _GR()
    root = _tree(tmp_path, {"scripts/mc_x.py": RULED_GATE})
    out = GR.refusals(root, LEDGER, {"scripts/mc_x.py": GR.Retirement("CL-1218", 1, "d", "NO_VERDICT", None)},
                      accepted=())
    assert len(out) == 1 and "Hussain's per gate" in out[0]


def test_plant_accepted_and_retired_at_once_is_refused(tmp_path):
    GR = _GR()
    root = _tree(tmp_path, {"scripts/mc_x.py": PLAIN_GATE})
    out = GR.refusals(root, LEDGER, {"scripts/mc_x.py": GR.Retirement("CL-1", 1, "d", "NO_VERDICT", None)},
                      accepted={"scripts/mc_x.py"})
    assert len(out) == 1 and "accepted_reds" in out[0]


def test_plant_missing_file_bad_reason_bad_successor_are_refused(tmp_path):
    GR = _GR()
    root = _tree(tmp_path, {"scripts/mc_a.py": PLAIN_GATE, "scripts/mc_b.py": PLAIN_GATE})
    entries = {
        "scripts/mc_gone.py": GR.Retirement("CL-1", 1, "d", "SUPERSEDED", None),
        "scripts/mc_a.py": GR.Retirement("CL-1", 1, "d", "INCONVENIENT", "scripts/mc_b.py"),
        "scripts/mc_b.py": GR.Retirement("CL-1", 1, "d", "SUPERSEDED", "scripts/mc_none.py"),
    }
    out = " | ".join(GR.refusals(root, LEDGER, entries, accepted=()))
    assert "mc_gone.py: no such file" in out
    assert "reason 'INCONVENIENT'" in out
    assert "successor scripts/mc_b.py is itself retired" in out
    assert "successor scripts/mc_none.py does not exist" in out


def test_plant_census_classes_hours_and_orphans():
    GR = _GR()
    rows = [
        {"side": "head", "gate": "scripts/mc_nv.py", "verdict": "NO_SIGNAL", "seconds": 3600, "on": "2026-12-01"},
        {"side": "head", "gate": "scripts/mc_nv.py", "verdict": "NEEDS_ARGS", "seconds": 0, "on": "2026-12-02"},
        {"side": "head", "gate": "scripts/mc_ng.py", "verdict": "RED", "seconds": 7200, "on": "2026-12-01"},
        {"side": "head", "gate": "scripts/mc_ng.py", "verdict": "TIMEOUT", "seconds": None, "on": "2026-12-03"},
        {"side": "head", "gate": "scripts/mc_ag.py", "verdict": "GREEN", "seconds": 1.0, "on": "2026-12-01"},
        {"side": "head", "gate": "scripts/mc_mx.py", "verdict": "GREEN", "seconds": 1.0, "on": "2026-12-01"},
        {"side": "head", "gate": "scripts/mc_mx.py", "verdict": "RED", "seconds": 1.0, "on": "2026-12-01"},
        {"side": "base", "gate": "scripts/mc_un.py", "verdict": "GREEN", "seconds": 1.0, "on": "2026-12-01"},
        {"side": "head", "gate": "scripts/mc_deleted.py", "verdict": "RED", "seconds": 1.0, "on": "2026-12-01"},
        {"side": "head", "gate": "scripts/mc_rt.py", "verdict": "RED", "seconds": 1.0, "on": "2026-12-01"},
    ]
    gates = ["scripts/mc_nv.py", "scripts/mc_ng.py", "scripts/mc_ag.py", "scripts/mc_mx.py", "scripts/mc_un.py",
             "scripts/mc_rt.py"]
    index = {"scripts/mc_rt.py": {"adaptive_apex/only_rt.py", "adaptive_apex/shared.py"},
             "scripts/mc_ag.py": {"adaptive_apex/shared.py"}}
    retired = {"scripts/mc_rt.py": GR.Retirement("CL-1", 1, "d", "SUPERSEDED", None)}
    c = GR.census(rows, gates, index, retired)
    cls = {g: p["class"] for g, p in c["gates"].items()}
    assert cls == {"scripts/mc_nv.py": "NEVER_VERDICT", "scripts/mc_ng.py": "NEVER_GREEN",
                   "scripts/mc_ag.py": "ALWAYS_GREEN", "scripts/mc_mx.py": "MIXED", "scripts/mc_un.py": "UNSEEN",
                   "scripts/mc_rt.py": "RETIRED"}
    assert c["totals"]["NEVER_GREEN"] == {"gates": 1, "hours": 2.0}
    assert c["totals"]["NEVER_VERDICT"] == {"gates": 1, "hours": 1.0}
    assert c["gates"]["scripts/mc_ng.py"]["last"] == "2026-12-03"
    assert c["gone"] == ["scripts/mc_deleted.py"]
    assert c["orphaned_by_retirement"] == ["adaptive_apex/only_rt.py"]


# ------------------------------------------------------------------ twins
def test_twin_a_ruled_authority_in_its_addendum_is_admitted(tmp_path):
    GR = _GR()
    root = _tree(tmp_path, {"scripts/mc_x.py": RULED_GATE, "scripts/mc_y.py": PLAIN_GATE})
    e = GR.Retirement("R-CL9-1", 10, "d", "SUPERSEDED", "scripts/mc_y.py")
    assert GR.refusals(root, LEDGER, {"scripts/mc_x.py": e}, accepted=()) == []


def test_twin_a_row_authority_on_an_unruled_gate_is_admitted(tmp_path):
    GR = _GR()
    root = _tree(tmp_path, {"scripts/mc_x.py": PLAIN_GATE})
    e = GR.Retirement("CL-1218", 1, "d", "NO_VERDICT", None)
    assert GR.refusals(root, LEDGER, {"scripts/mc_x.py": e}, accepted=()) == []


def test_twin_an_empty_list_leaves_the_index_whole(tmp_path, monkeypatch):
    GR = _GR()
    from adaptive_apex.governance import release_gates as RG
    root = _tree(tmp_path, {"scripts/mc_a.py": PLAIN_GATE, "scripts/mc_b.py": PLAIN_GATE})
    monkeypatch.setattr(GR, "RETIRED", {})
    assert sorted(RG.gate_index(root)) == ["scripts/mc_a.py", "scripts/mc_b.py"]


def test_twin_the_successor_stays_selectable():
    GR = _GR()
    for e in GR.RETIRED.values():
        if e.successor:
            assert e.successor not in GR.RETIRED
