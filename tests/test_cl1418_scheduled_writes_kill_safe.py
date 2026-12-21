"""F98 / CL-1418 — the scheduled processes' recorded in-place store writes are
fixed or declared, and a write interrupted mid-fill leaves the OLD store whole.

THE GAP (R3): `tests/test_cl1104_scheduled_store_writes.py` BACKLOG recorded 25
undeclared in-place writes the Health Watcher, the nightly checker and the
nightly backup reach. Eight are live stores a reader reads (the emitter halt
board, the harmony joint store, the backfill chart and marker, the crew page,
a verify or re-fetch record); a kill between truncate and fill left each EMPTY
or TORN. The other seventeen write a private scratch, a planted copy or a
write-once release folder the scheduled path makes in a mkdtemp, and were
simply never declared.

THE PLANTS interrupt a fill half-way (`json.dump` writes a fragment, then
raises, as a kill would stop it) and read the store back: RED on the in-place
code (the store is torn), GREEN through the durable writer (the old bytes are
whole). Each has a GREEN twin on the same path, uninterrupted.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO))

from adaptive_apex.governance import store_write_census as C  # noqa: E402


class _Killed(Exception):
    pass


_ITERENCODE = json.JSONEncoder.iterencode


def _tearing_iterencode(self, o, _one_shot=False):
    """Yield the first half of the JSON's chunks, then stop, as a kill mid-fill
    would. `json.dump` writes each chunk as it comes, so an in-place writer is
    left holding half a document; `json.dumps` joins them first, so a writer
    that builds its bytes before opening anything writes nothing."""
    chunks = list(_ITERENCODE(self, o, _one_shot=False))
    yield from chunks[: max(1, len(chunks) // 2)]
    raise _Killed("killed mid-write")


def _tear(monkeypatch):
    monkeypatch.setattr(json.JSONEncoder, "iterencode", _tearing_iterencode)


# ------------------------------------------------------------ the census --
def test_plant_the_scheduled_processes_reach_no_undeclared_in_place_write():
    got = C.census(REPO, loops=C.scheduled_scripts(REPO))
    assert [(f["file"], f["fn"]) for f in got["findings"]] == []
    assert got["stale"] == []


# ------------------------------------------------------- the halt board --
def _board(tmp_path):
    from adaptive_apex.health.checkers.grounded import HaltBoard
    b = HaltBoard(root=str(tmp_path))
    b.halt("emitter_a", "first reason")
    return b


def test_plant_a_halt_killed_mid_write_leaves_the_old_board(tmp_path, monkeypatch):
    b = _board(tmp_path)
    before = Path(b.path).read_bytes()
    _tear(monkeypatch)
    with pytest.raises(_Killed):
        b.halt("emitter_b", "second reason")
    monkeypatch.undo()
    assert Path(b.path).read_bytes() == before
    assert b.is_halted("emitter_a") and not b.is_halted("emitter_b")


def test_plant_a_lift_killed_mid_write_leaves_the_old_board(tmp_path, monkeypatch):
    b = _board(tmp_path)
    b.halt("emitter_b", "second reason")
    before = Path(b.path).read_bytes()
    _tear(monkeypatch)
    with pytest.raises(_Killed):
        b.lift("emitter_a", "WO-1")
    monkeypatch.undo()
    assert Path(b.path).read_bytes() == before


def test_twin_halt_and_lift_round_trip(tmp_path):
    b = _board(tmp_path)
    b.halt("emitter_b", "second reason")
    b.lift("emitter_a", "WO-1")
    assert json.loads(Path(b.path).read_text(encoding="utf-8")) == {"emitter_b": "second reason"}
    assert list(tmp_path.iterdir()) == [Path(b.path)]          # no temp left behind


# ------------------------------------------------------ the joint store --
def test_plant_save_joints_killed_mid_write_leaves_the_old_store(tmp_path, monkeypatch):
    from adaptive_apex.health import harmony_nightly as H
    H.save_joints({"j1": [1.0, 2.0]}, str(tmp_path))
    _tear(monkeypatch)
    with pytest.raises(_Killed):
        H.save_joints({"j1": [1.0, 2.0, 3.0], "j2": [4.0]}, str(tmp_path))
    monkeypatch.undo()
    assert H.load_joints(str(tmp_path)) == {"j1": [1.0, 2.0]}


def test_twin_save_joints_round_trip_same_bytes(tmp_path):
    from adaptive_apex.health import harmony_nightly as H
    store = {"j2": [4.0], "j1": [1.0, 2.0]}
    H.save_joints(store, str(tmp_path))
    raw = (tmp_path / H.JOINTS_BASENAME).read_text(encoding="utf-8")
    assert raw == json.dumps(store, indent=1, sort_keys=True)
    assert H.load_joints(str(tmp_path)) == store


# ------------------------------------------------------ the records --------
@pytest.mark.parametrize("mod, suffix", [("verify_record", ".verify.json"),
                                         ("refetch_record", ".refetch.json")])
def test_twin_a_record_writes_the_same_bytes_and_still_refuses_a_stray_path(tmp_path, mod, suffix):
    import importlib
    M = importlib.import_module(f"adaptive_apex.governance.{mod}")
    d = tmp_path / "research"
    d.mkdir()
    rec = {"version": 1, "note": "n", "runs": [], "é": "x"}
    p = d / f"R-X{suffix}"
    M.write_record(p, rec)
    assert p.read_text(encoding="utf-8") == json.dumps(rec, indent=1, ensure_ascii=False) + "\n"
    assert sorted(x.name for x in d.iterdir()) == [p.name]
    with pytest.raises(ValueError):
        M.write_record(tmp_path / f"R-X{suffix}", rec)


# ------------------------------------------------------ declared sites -----
NEW_DECLARED = {
    ("adaptive_apex/governance/backup.py", "_put"),
    ("adaptive_apex/governance/backup.py", "store_restore_drill"),
    ("adaptive_apex/governance/handoff_check.py", "_own_head_copy"),
    ("adaptive_apex/governance/pytest_launch.py", "selection_args"),
    ("adaptive_apex/governance/record_shield.py", "_scratch_copy"),
    ("adaptive_apex/governance/scratch.py", "make_root"),
    ("adaptive_apex/governance/sealed_suite.py", "run"),
    ("adaptive_apex/governance/suite_compare.py", "_write_guard_plugin"),
    ("adaptive_apex/governance/suite_compare.py", "_write_store_guard_plugin"),
    ("adaptive_apex/governance/suite_lanes.py", "write_report"),
    ("adaptive_apex/health/machine_probe.py", "run"),
    ("adaptive_apex/health/self_test.py", "world"),
    ("adaptive_apex/runtime/kill_trial.py", "_seed"),
    ("adaptive_apex/runtime/kill_trial.py", "arm_door"),
}


def test_every_newly_declared_site_carries_a_class_and_a_reason():
    have = {(k[0], k[1]): v for k, v in C.DECLARED_SITES.items()}
    missing = sorted(NEW_DECLARED - set(have))
    assert not missing, missing
    for k in NEW_DECLARED:
        cls, why = have[k]
        assert cls in C.DECL_CLASSES and len(why) > 30, (k, cls, why)


# ------------------------------------------- stale means the site is gone --
def _two_file_estate(tmp_path):
    (tmp_path / "scripts").mkdir()
    (tmp_path / "scripts" / "job.py").write_text("x = 1\n", encoding="utf-8")
    (tmp_path / "lib").mkdir()
    (tmp_path / "lib" / "other.py").write_text(
        'def persist(p, t):\n    with open(p, "w", encoding="utf-8") as fh:\n        fh.write(t)\n',
        encoding="utf-8")
    return tmp_path


def test_plant_a_declared_site_another_population_reaches_is_not_stale(tmp_path, monkeypatch):
    repo = _two_file_estate(tmp_path)
    key = ("lib/other.py", "persist", 'with open(p, "w", encoding="utf-8") as fh:')
    monkeypatch.setattr(C, "DECLARED_SITES", {key: ("PRIVATE", "reached only by another population")})
    got = C.census(repo, loops={"job": "scripts/job.py"})
    assert got["findings"] == [] and got["stale"] == []


def test_twin_a_declaration_whose_site_is_gone_is_still_stale(tmp_path, monkeypatch):
    repo = _two_file_estate(tmp_path)
    gone = ("lib/other.py", "persist", 'with open(p, "wb") as fh:')
    monkeypatch.setattr(C, "DECLARED_SITES", {gone: ("PRIVATE", "the line was rewritten since")})
    got = C.census(repo, loops={"job": "scripts/job.py"})
    assert got["stale"] == [list(gone)]


# ------------------------------------------- CL-1486: the release export --
def test_plant_release_export_writes_no_file_in_place():
    """CL-1486: a kill is not an exception, so export's cleanup never runs on one;
    its manifest and stamp must each land whole (durable_replace), never be
    truncated in place under <releases>/<id>."""
    src = (REPO / "adaptive_apex/governance/release.py").read_text(encoding="utf-8")
    bad = [(s.fn, s.text) for s in C.write_sites(src, "adaptive_apex/governance/release.py")
           if s.fn == "export" and s.kind in (C.IN_PLACE, C.MULTI_APPEND)]
    assert bad == []
