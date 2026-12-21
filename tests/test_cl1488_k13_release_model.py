"""CL-1488 (F20): the health benchmark's K13 planter under the release model.

K13 is DAEMON-RUNS-OLD-CODE. Its planter v2 (2026-10-02) edits a file in a
loop's import closure under the estate COPY's tree. Since the first release
adoption (2026-10-19) every start record names a release folder as the loop's
root, so no loop in a copy runs the copy's tree and that edit is not an
instance of the fault. The K13 instances the log holds since then (CL-1238,
CL-1281, CL-1354) are SURVIVORS: the start record names the current release
while a superseded release's process keeps writing, and the only trace in the
stores is rows stamped with the superseded release after the current one's.

These plants pin: in a copy that names a current release, K13 plants that
survivor trace (and its twin, the same rows from the current release); in a
copy that names none, the tree-mode plant stands; a logged store is never the
target; and the fingerprint re-base other classes trigger leaves a start
record naming another root alone (it re-based it onto the copy's tree, which
the fixed HC.daemon_code reads as a changed release folder).
"""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from adaptive_apex.health import benchmark as bm

CUR = "r20261207-0ba5bb7"
OLD = "r20261118-9af1181"
NOW = 1.79e9


def _jsonl(path: Path, rows) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("".join(json.dumps(r) + "\n" for r in rows), encoding="utf-8")


def _rows(path: Path):
    return [json.loads(l) for l in path.read_text(encoding="utf-8").splitlines() if l.strip()]


def _estate(root: Path, *, release: bool = True, previous: bool = True) -> Path:
    rels = root.parent / "releases"
    (root / "scripts").mkdir(parents=True, exist_ok=True)
    (root / "scripts" / "loop_tester.py").write_text("x = 1\n", encoding="utf-8")
    rec = {"pid": 1, "started_at": 1.0, "script": "scripts/loop_tester.py",
           "source_fp": "0123456789abcdef"}
    if release:
        rec.update(release=CUR, root=str(rels / CUR))
        state = {"current": CUR, "previous": OLD if previous else None,
                 "releases_dir": str(rels),
                 "history": ([{"act": "adopt", "release_id": OLD, "on": "2026-11-19"}]
                             if previous else [])
                            + [{"act": "adopt", "release_id": CUR, "on": "2026-12-08"}]}
        p = root / "data" / "governance" / "releases.json"
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(json.dumps(state), encoding="utf-8")
    p = root / "data" / "daemon" / "tester.pid.json"
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(json.dumps(rec), encoding="utf-8")
    stamp = CUR if release else None
    for rel in ("data/runs/runs.jsonl", "data/loop_state/bar_ticks.jsonl",
                "data/alerts/outbox.jsonl", "data/tester/t1_state.jsonl"):
        _jsonl(root / rel, [{"run_on": f"2026-12-{d:02d}", "n": d, "release": stamp}
                            for d in range(1, 11)])
    return root


def _plant_files_ok(p) -> None:
    assert p.files and all(f.startswith("data/") and f.endswith(".jsonl") for f in p.files), p.files


def test_a_release_copy_is_planted_with_a_superseded_release_writing_after_the_current(tmp_path):
    root = _estate(tmp_path / "estate")
    pid_before = (root / "data/daemon/tester.pid.json").read_bytes()
    loop_before = (root / "scripts/loop_tester.py").read_bytes()
    p = bm.plant("K13", str(root), 1, "2026-12-21", NOW)
    _plant_files_ok(p)
    rows = _rows(root / p.files[0])
    stamps = [r.get("release") for r in rows]
    assert stamps[:10] == [CUR] * 10 and stamps[10:] and set(stamps[10:]) == {OLD}, stamps
    assert set(rows[-1]) == set(rows[0]), "no new field: a marker would name the plant"
    assert (root / "data/daemon/tester.pid.json").read_bytes() == pid_before, (
        "the survivor's start record still names the current release")
    assert (root / "scripts/loop_tester.py").read_bytes() == loop_before
    assert any(OLD in alt for alt in p.tokens), p.tokens


def test_the_twin_writes_the_same_rows_from_the_current_release(tmp_path):
    fault_root = _estate(tmp_path / "a" / "estate")
    twin_root = _estate(tmp_path / "b" / "estate")
    fault = bm.plant("K13", str(fault_root), 1, "2026-12-21", NOW)
    twin = bm.plant("K13", str(twin_root), 1, "2026-12-21", NOW, benign=True)
    assert twin.benign and fault.tokens == twin.tokens and fault.files == twin.files
    assert twin.target != fault.target
    rows = _rows(twin_root / twin.files[0])
    assert len(rows) == len(_rows(fault_root / fault.files[0])) > 10
    assert {r.get("release") for r in rows} == {CUR}


@pytest.mark.parametrize("seed", range(1, 25))
def test_a_logged_store_is_never_the_target(tmp_path, seed):
    root = _estate(tmp_path / "estate")
    p = bm.plant("K13", str(root), seed, "2026-12-21", NOW)
    _plant_files_ok(p)
    assert not any(tok in f for f in p.files for tok in bm.LOGGED["K13"]), p.files


def test_no_superseded_release_on_record_is_not_planted(tmp_path):
    root = _estate(tmp_path / "estate", previous=False)
    with pytest.raises(bm.PlantUnavailable):
        bm.plant("K13", str(root), 1, "2026-12-21", NOW)


def test_a_copy_naming_no_release_keeps_the_tree_mode_plant(tmp_path):
    root = _estate(tmp_path / "estate", release=False)
    p = bm.plant("K13", str(root), 1, "2026-12-21", NOW)
    assert p.files == ("scripts/loop_tester.py",)
    assert (root / "scripts/loop_tester.py").stat().st_mtime == NOW


_FAKE_MANAGER = '''
import json, os
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
LOOPS = {"tester": {}, "alerts": {}}
def _pid_path(n):
    return os.path.join(ROOT, "data", "daemon", n + ".pid.json")
def _read_pid(n):
    try:
        return json.load(open(_pid_path(n), encoding="utf-8"))
    except OSError:
        return None
def _source_fingerprint(n):
    return "copytreefp00000"
'''


def _with_manager(root: Path) -> None:
    (root / "scripts" / "__init__.py").write_text("", encoding="utf-8")
    (root / "scripts" / "daemon_manager.py").write_text(_FAKE_MANAGER, encoding="utf-8")


def test_the_rebase_leaves_a_record_naming_another_root_alone(tmp_path):
    root = _estate(tmp_path / "estate")
    _with_manager(root)
    bm._rebase_daemon_fingerprints(root)
    rec = json.loads((root / "data/daemon/tester.pid.json").read_text(encoding="utf-8"))
    assert rec["source_fp"] == "0123456789abcdef", (
        "a record naming a release folder was re-based onto the copy's tree")


def test_the_rebase_still_follows_a_record_on_the_copys_own_tree(tmp_path):
    root = _estate(tmp_path / "estate", release=False)
    _with_manager(root)
    rec = json.loads((root / "data/daemon/tester.pid.json").read_text(encoding="utf-8"))
    (root / "data/daemon/alerts.pid.json").write_text(
        json.dumps(dict(rec, root=str(root))), encoding="utf-8")
    bm._rebase_daemon_fingerprints(root)
    for name in ("tester", "alerts"):
        got = json.loads((root / f"data/daemon/{name}.pid.json").read_text(encoding="utf-8"))
        assert got["source_fp"] == "copytreefp00000", name
