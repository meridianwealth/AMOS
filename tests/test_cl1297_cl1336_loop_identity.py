"""F22 / CL-1297 and CL-1336 (session A5, 2026-12-21): a running loop's code
identity, read where the loop actually runs and never silently narrowed.

CL-1297: `HC.daemon_code` fingerprinted every loop over the WORKING TREE,
while each loop runs from its release folder and recorded its fingerprint
there, so all 15 read AMBER on the adopted code (measured 2026-12-10 and
still 2026-12-21). CL-1336: `_watched` caught any resolver exception and
fell back to five files with no mark, which made a bare hash that differed
from the full one (a false REFUSE_TAMPERED on 2026-11-11) and could not see
an edit outside the five.

Plants (RED on base 19088b8e) and twins (GREEN before and after). Nothing
here reads a live store or a live process; every root is under tmp_path.
Note: research/R-CL1297-CL1336-loop-identity.md.
"""
from __future__ import annotations

import importlib.util
import json
import os
import types
from pathlib import Path

import pytest

from adaptive_apex.health import daemon_code as DC

HERE = Path(__file__).resolve().parent.parent


# ----------------------------------------------------------------- helpers

def _load_dm(tmp_path, monkeypatch):
    spec = importlib.util.spec_from_file_location(
        "daemon_manager_cl1336", str(HERE / "scripts" / "daemon_manager.py"))
    dm = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(dm)
    monkeypatch.setattr(dm, "ROOT", str(tmp_path))
    monkeypatch.setattr(dm, "PID_DIR", str(tmp_path / "data" / "daemon"))
    monkeypatch.setattr(dm, "_SHARED_WATCH", ())
    (tmp_path / "adaptive_apex" / "hot").mkdir(parents=True)
    (tmp_path / "adaptive_apex" / "__init__.py").write_text("")
    (tmp_path / "adaptive_apex" / "hot" / "__init__.py").write_text("")
    (tmp_path / "adaptive_apex" / "hot" / "mod.py").write_text("V = 1\n")
    (tmp_path / "scripts").mkdir(parents=True, exist_ok=True)
    (tmp_path / "scripts" / "loop.py").write_text("from adaptive_apex.hot import mod\n")
    dm.LOOPS = {"dummy": (["scripts/loop.py"], "logs/dummy.log")}
    return dm


def _break_resolver(monkeypatch):
    import adaptive_apex.governance.import_closure as IC

    def boom(*a, **k):
        raise RecursionError("planted resolver failure")
    monkeypatch.setattr(IC, "closure_relpaths", boom)


_STUB = '''
import hashlib, os
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
LOOPS = {"alpha": (["scripts/loop_a.py"], "log")}
def _source_fingerprint(name):
    h = hashlib.sha256()
    for rel in ("scripts/loop_a.py", "scripts/engine.py"):
        h.update(rel.encode()); h.update(open(os.path.join(ROOT, rel), "rb").read())
    return h.hexdigest()[:16]
'''


def _release(root: Path, engine="RULE = 1\n") -> Path:
    """A release-shaped folder whose OWN manager fingerprints its own files."""
    (root / "scripts").mkdir(parents=True)
    (root / "scripts" / "daemon_manager.py").write_text(_STUB, encoding="utf-8")
    (root / "scripts" / "loop_a.py").write_text("import scripts.engine\n")
    (root / "scripts" / "engine.py").write_text(engine)
    return root


def _fp_of(root: Path) -> str:
    return DC.foreign_fingerprints(str(root), ["alpha"])["alpha"]


def _tree_manager(tree: Path, rec: dict, current=None):
    """The checker's own manager: the WORKING TREE, whose files differ from
    the release's (exactly the live estate's shape)."""
    (tree / "scripts").mkdir(parents=True, exist_ok=True)
    (tree / "scripts" / "engine.py").write_text("RULE = 99  # the tree moved on\n")
    dm = types.SimpleNamespace()
    dm.ROOT = str(tree)
    dm.LOOPS = {"alpha": (["scripts/loop_a.py"], "log")}
    dm._read_pid = lambda name: dict(rec)
    dm._source_fingerprint = lambda name: "treefp0000000000"
    dm._watched = lambda name: ["scripts/engine.py"]
    if current is not None:
        dm._current_release = lambda: str(current)
    return dm


# ------------------------------------------------------- CL-1297: the root

def test_plant_a_loop_on_its_unchanged_release_reads_green(tmp_path):
    """PLANT (CL-1297): HEAD compares with the tree and reads AMBER."""
    rel = _release(tmp_path / "releases" / "r1")
    rec = {"source_fp": _fp_of(rel), "started_at": 1, "root": str(rel), "release": "r1"}
    r = DC.daemon_code_receipt("2026-12-21", _tree_manager(tmp_path / "tree", rec, current=rel))
    assert r.outcome == "GREEN", r.detail


def test_twin_a_release_file_changed_after_start_is_amber_as_a_release_change(tmp_path):
    """TWIN: the release's own files changed under a running loop."""
    rel = _release(tmp_path / "releases" / "r1")
    rec = {"source_fp": _fp_of(rel), "started_at": 1, "root": str(rel), "release": "r1"}
    (rel / "scripts" / "engine.py").write_text("RULE = 2\n")
    r = DC.daemon_code_receipt("2026-12-21", _tree_manager(tmp_path / "tree", rec, current=rel))
    assert r.outcome == "AMBER" and "`alpha`" in r.detail


def test_plant_a_loop_on_a_release_that_is_not_current_is_named_as_such(tmp_path):
    """PLANT (CL-1297): the stale-against-its-release case HEAD could not see:
    the loop's own release is intact, but another release is current."""
    old = _release(tmp_path / "releases" / "r1")
    new = _release(tmp_path / "releases" / "r2", engine="RULE = 3\n")
    rec = {"source_fp": _fp_of(old), "started_at": 1, "root": str(old), "release": "r1"}
    r = DC.daemon_code_receipt("2026-12-21", _tree_manager(tmp_path / "tree", rec, current=new))
    assert r.outcome == "AMBER"
    assert "current release is r2" in r.detail and "`alpha` runs r1" in r.detail


def test_plant_a_root_whose_manager_cannot_be_asked_says_so(tmp_path):
    """PLANT (CL-1297): a failed read is named as unchecked, not as stale code."""
    rel = _release(tmp_path / "releases" / "r1")
    rec = {"source_fp": _fp_of(rel), "started_at": 1, "root": str(rel), "release": "r1"}
    (rel / "scripts" / "daemon_manager.py").write_text("raise SystemExit(3)\n")
    r = DC.daemon_code_receipt("2026-12-21", _tree_manager(tmp_path / "tree", rec, current=rel))
    assert r.outcome == "AMBER" and "could not be checked" in r.detail


def test_twin_a_tree_mode_record_is_still_read_in_the_tree(tmp_path):
    """TWIN: a record naming no root (or this root) keeps the manager's own
    in-process fingerprint; no subprocess is asked."""
    asked = []
    rec = {"source_fp": "treefp0000000000", "started_at": 1}
    r = DC.daemon_code_receipt("2026-12-21", _tree_manager(tmp_path / "tree", rec),
                               fingerprints_at=lambda root, names: asked.append(root) or {})
    assert r.outcome == "GREEN" and asked == []


def test_the_foreign_read_writes_no_bytecode_into_the_release(tmp_path):
    rel = _release(tmp_path / "releases" / "r1")
    _fp_of(rel)
    assert not list(rel.rglob("__pycache__"))


# ------------------------------------------- CL-1336: the resolver failure

def test_plant_a_resolver_failure_marks_the_fingerprint_partial_with_its_reason(
        tmp_path, monkeypatch):
    dm = _load_dm(tmp_path, monkeypatch)
    full = dm._source_fingerprint("dummy")
    _break_resolver(monkeypatch)
    part = dm._source_fingerprint("dummy")
    assert part.startswith("partial:") and part != full
    assert "RecursionError" in dm.watch_failure("dummy")


def test_twin_a_working_resolver_gives_the_bare_fingerprint_unchanged(tmp_path, monkeypatch):
    dm = _load_dm(tmp_path, monkeypatch)
    fp = dm._source_fingerprint("dummy")
    assert len(fp) == 16 and not dm.fingerprint_is_partial(fp)
    assert dm.watch_failure("dummy") is None
    assert "adaptive_apex/hot/mod.py" in dm._watched("dummy")


def test_plant_a_partial_fingerprint_is_never_read_as_tamper(tmp_path, monkeypatch):
    """PLANT: the 2026-11-11 shape, same release, full start, partial disk."""
    dm = _load_dm(tmp_path, monkeypatch)
    a = dm.release_action("r1", "r1", "db86c4756584b6f5", "partial:4c6f66337b99e6ea")
    assert a == dm.IDENTITY_INCOMPLETE
    assert dm.release_action("r1", "r1", "partial:aa", "db86c4756584b6f5") == dm.IDENTITY_INCOMPLETE


def test_twin_a_real_change_within_a_release_is_still_refused(tmp_path, monkeypatch):
    dm = _load_dm(tmp_path, monkeypatch)
    assert dm.release_action("r1", "r1", "aaaa", "bbbb") == dm.REFUSE_TAMPERED
    assert dm.release_action("r1", "r1", "aaaa", "aaaa") == dm.KEEP
    assert dm.release_action("r2", "r1", "partial:aa", "aaaa") == dm.RESTART_RELEASE


def test_plant_a_change_outside_the_floor_is_not_hidden_by_a_partial_read(
        tmp_path, monkeypatch):
    """PLANT: an edit to a derived file while the resolver fails. HEAD returns
    the SAME bare hash before and after the edit; now each read is partial,
    so no reader can take the unchanged hash as 'unchanged code'."""
    dm = _load_dm(tmp_path, monkeypatch)
    _break_resolver(monkeypatch)
    before = dm._source_fingerprint("dummy")
    (tmp_path / "adaptive_apex" / "hot" / "mod.py").write_text("V = 2\n")
    after = dm._source_fingerprint("dummy")
    assert dm.fingerprint_is_partial(before) and dm.fingerprint_is_partial(after)


def test_plant_ensure_keeps_and_records_a_loop_whose_disk_identity_is_partial(
        tmp_path, monkeypatch):
    """PLANT (tree mode): HEAD restarts the loop onto a five-file reading;
    now the process is kept and IDENTITY_INCOMPLETE is a row with its reason."""
    dm = _load_dm(tmp_path, monkeypatch)
    monkeypatch.setattr(dm, "_stand_down", lambda action: None)
    monkeypatch.setattr(dm, "clear_unmanaged", lambda: [])
    monkeypatch.setattr(dm, "_store_guard", lambda name, action: None)
    monkeypatch.setattr(dm, "_release_id", lambda: None)
    monkeypatch.setattr(dm, "_alive", lambda rec: True)
    restarted = []
    monkeypatch.setattr(dm, "restart", lambda n: restarted.append(n) or "restarted")
    rows = []
    monkeypatch.setattr(dm, "_record_decision",
                        lambda d, fr, fd, extra=None: rows.append((d.action, d.note, fr, fd)))
    os.makedirs(dm.PID_DIR, exist_ok=True)
    with open(dm._pid_path("dummy"), "w", encoding="utf-8") as fh:
        json.dump({"pid": 1, "source_fp": dm._source_fingerprint("dummy")}, fh)
    _break_resolver(monkeypatch)
    assert dm.ensure() == 0
    assert restarted == []
    assert rows and rows[0][0] == dm.IDENTITY_INCOMPLETE and "RecursionError" in rows[0][1]


def test_plant_the_checker_names_an_incomplete_identity(tmp_path):
    """PLANT: a start record on a partial fingerprint is said as such."""
    dm = types.SimpleNamespace(
        ROOT=str(tmp_path), LOOPS={"creation": None},
        _read_pid=lambda n: {"source_fp": "partial:4c6f66337b99e6ea", "started_at": 0,
                             "watch_failure": "RecursionError: x"},
        _source_fingerprint=lambda n: "db86c4756584b6f5", _watched=lambda n: [],
        fingerprint_is_partial=lambda fp: str(fp).startswith("partial:"))
    r = DC.daemon_code_receipt("2026-12-21", dm)
    assert r.outcome == "AMBER" and "INCOMPLETE identity" in r.detail
    assert "RecursionError" in r.detail
