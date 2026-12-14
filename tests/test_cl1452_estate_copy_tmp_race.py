"""F118 / CL-1452 (session A4, 2026-12-14; research/R-CL1452-estate-copy-vanish.md).

`benchmark.make_estate_copy` copies the live code and stores while other processes write them. A file the
walk LISTED and a writer then renamed or deleted (an atomic writer's ``<name>.<pid>.tmp``, a cache pair's
``.pending``, another close's ``tests/_handoff_head__*.py``) made ``shutil.copytree`` raise ``shutil.Error``
[WinError 2], and every close whose gate builds a hermetic release died with no verdict (F190 -317 3x, F178
-219, F38 -226, F48 -320; measured in research/cl1452/measure_vanish_out.txt).

The race is replayed deterministically: copytree calls ``ignore`` AFTER it has listed a folder and BEFORE it
copies any entry, so a wrapped ``_ignore`` that deletes a listed file is exactly a writer renaming it away
between the listing and the copy.

PLANTS fail on 0d140b5d (the copy raises); TWINS hold on both."""
import json
import os
import shutil

import pytest

from adaptive_apex.governance import git_env
from adaptive_apex.health import benchmark as bm


def _write(p, text):
    os.makedirs(os.path.dirname(p), exist_ok=True)
    with open(p, "w", encoding="utf-8") as fh:
        fh.write(text)


def _plain(tmp_path):
    """A plain folder: its own store root (CL-993), so code and stores come from one place."""
    root = tmp_path / "plain"
    _write(str(root / "adaptive_apex" / "x.py"), "X = 1\n")
    _write(str(root / "tests" / "test_x.py"), "def test_x():\n    pass\n")
    _write(str(root / "data" / "loop_state" / "bg_data_gate.json"), "{}\n")
    _write(str(root / "data" / "governance" / "shared_watch" / "heartbeat.json"), "{}\n")
    return root


def _vanish_after_listing(monkeypatch, victims):
    """Delete each victim the moment copytree has listed the folder holding it (file or folder)."""
    real = bm._ignore

    def racing(dirpath, names):
        for v in list(victims):
            if os.path.dirname(v) == os.path.abspath(dirpath) and os.path.basename(v) in names:
                if os.path.isdir(v):
                    shutil.rmtree(v)
                else:
                    os.remove(v)
                victims.remove(v)
        return real(dirpath, names)

    monkeypatch.setattr(bm, "_ignore", racing)


def _scope(dest):
    return json.loads((dest / git_env.COPY_SCOPE).read_text(encoding="utf-8"))


# ------------------------------------------------------------------ plants: the race, each kind measured

@pytest.mark.parametrize("rel", [
    "data/loop_state/bg_data_gate.json.15780.tmp",                 # F190 -317 run 1
    "data/governance/shared_watch/heartbeat.json.11620.tmp",      # F190 -317 run 3
    "data/cache/IDXX_US_1h.provenance.json.pending",              # F178 -219 run 2
    "tests/_handoff_head__47452_0__test_cl1448_close_only_park.py",  # F48 -320 run 1, the CODE tree
])
def test_plant_a_file_renamed_away_after_listing_does_not_kill_the_copy(tmp_path, monkeypatch, rel):
    root = _plain(tmp_path)
    victim = os.path.abspath(str(root / rel))
    _write(victim, "transient\n")
    _vanish_after_listing(monkeypatch, [victim])
    dest = tmp_path / "copy"
    bm.make_estate_copy(str(root), str(dest))           # on 0d140b5d: shutil.Error [WinError 2]
    assert not (dest / rel).exists()
    assert (dest / "data" / "loop_state" / "bg_data_gate.json").is_file(), "the rest of the copy is whole"
    assert _scope(dest)["vanished"] == [rel], "the copy declares what it lost to a writer"


def test_plant_a_folder_removed_after_listing_does_not_kill_the_copy(tmp_path, monkeypatch):
    root = _plain(tmp_path)
    gone = os.path.abspath(str(root / "data" / "scratch_run"))
    _write(os.path.join(gone, "a.json"), "{}\n")
    _vanish_after_listing(monkeypatch, [gone])
    dest = tmp_path / "copy"
    bm.make_estate_copy(str(root), str(dest))
    assert "data/scratch_run" in _scope(dest)["vanished"]
    assert (dest / "tests" / "test_x.py").is_file()


# ------------------------------------------------------------------ twins and guards

def test_twin_no_writer_the_copy_is_whole_and_declares_nothing_vanished(tmp_path):
    root = _plain(tmp_path)
    dest = tmp_path / "copy"
    bm.make_estate_copy(str(root), str(dest))
    for rel in ("adaptive_apex/x.py", "tests/test_x.py", "data/loop_state/bg_data_gate.json",
                "data/governance/shared_watch/heartbeat.json"):
        assert (dest / rel).is_file(), rel
    assert _scope(dest).get("vanished", []) == []


def test_guard_residue_that_stays_is_still_copied(tmp_path):
    """Not a name skip: a ``.tmp`` or ``.pending`` that is still there when it is copied is crash residue the
    copy's checks read (the stores' own state), so it is copied as before."""
    root = _plain(tmp_path)
    for rel in ("data/loop_state/bg_data_gate.json.4242.tmp", "data/cache/AAA_US_1d.csv.pending"):
        _write(str(root / rel), "residue\n")
    dest = tmp_path / "copy"
    bm.make_estate_copy(str(root), str(dest))
    assert (dest / "data" / "loop_state" / "bg_data_gate.json.4242.tmp").is_file()
    assert (dest / "data" / "cache" / "AAA_US_1d.csv.pending").is_file()
    assert _scope(dest).get("vanished", []) == []


@pytest.mark.skipif(os.name != "nt", reason="a share-mode-0 handle is a Windows hold")
def test_guard_a_copy_failure_on_a_file_that_is_still_there_still_raises(tmp_path):
    """Only a VANISH is tolerated: a file the copier could not copy while it still exists (here held open
    with share mode 0, so every other open gets a sharing violation) is a failure, and the copy refuses as
    before (R4 clause (b): silence is not an explanation)."""
    import _winapi
    root = _plain(tmp_path)
    held = str(root / "adaptive_apex" / "x.py")
    h = _winapi.CreateFile(held, _winapi.GENERIC_READ, 0, 0, _winapi.OPEN_EXISTING, 0, 0)
    try:
        with pytest.raises(shutil.Error) as e:
            bm.make_estate_copy(str(root), str(tmp_path / "copy"))
    finally:
        _winapi.CloseHandle(h)
    assert "x.py" in str(e.value)


# ------------------------------------------------------------------ the release tool's artifacts copy, same race

def _release_tool():
    import importlib.util
    here = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    spec = importlib.util.spec_from_file_location("_cl1452_release", os.path.join(here, "tools", "release.py"))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def _artifacts_live(tmp_path):
    live = tmp_path / "live"
    _write(str(live / "artifacts" / "gate" / "rec.json"), "{}\n")
    _write(str(live / "artifacts" / "gate" / "rec.json.9001.tmp"), "half\n")
    return live


def test_plant_release_artifacts_copy_survives_a_file_renamed_away_after_listing(tmp_path, monkeypatch):
    """`tools/release.py` `_copy_artifacts`, the other live-tree walk on `_hermetic_release`'s path: on
    0d140b5d its ``stat`` of a listed-then-renamed file raises FileNotFoundError and the release dies."""
    from pathlib import Path
    TR = _release_tool()
    live = _artifacts_live(tmp_path)
    victim = str(live / "artifacts" / "gate" / "rec.json.9001.tmp")
    real_walk = os.walk

    def racing(top, *a, **k):
        for d, dirs, files in real_walk(top, *a, **k):
            if os.path.exists(victim) and os.path.dirname(victim) == os.path.abspath(d):
                os.remove(victim)
            yield d, dirs, files

    monkeypatch.setattr(os, "walk", racing)
    copy = tmp_path / "copy"
    TR._copy_artifacts(Path(live), Path(copy))
    assert (copy / "artifacts" / "gate" / "rec.json").is_file()
    assert not (copy / "artifacts" / "gate" / "rec.json.9001.tmp").exists()


def test_twin_release_artifacts_copy_takes_every_file_that_stays(tmp_path):
    from pathlib import Path
    TR = _release_tool()
    live = _artifacts_live(tmp_path)
    copy = tmp_path / "copy"
    assert TR._copy_artifacts(Path(live), Path(copy)) == []
    assert (copy / "artifacts" / "gate" / "rec.json").is_file()
    assert (copy / "artifacts" / "gate" / "rec.json.9001.tmp").is_file()


def test_plant_a_vanished_tmp_whose_name_a_new_write_reuses_does_not_kill_the_copy(tmp_path, monkeypatch):
    """A standing loop rewrites one file again and again under ONE pid, so its ``<name>.<pid>.tmp`` reappears
    with the same name. Listed, renamed away (the copy fails ENOENT), then written again before anything
    looks: the source exists once more, but the file the walk listed is gone. Found by the E2E
    (research/cl1452/e2e_race_out.txt, seed 9371: 1 of 10 copies died on the first build, which judged a
    vanish by looking at the path afterwards)."""
    root = _plain(tmp_path)
    rel = "data/governance/shared_watch/heartbeat.json.11620.tmp"
    victim = os.path.abspath(str(root / rel))
    _write(victim, "first\n")
    real = shutil.copy2

    def renamed_then_rewritten(src, dst, *a, **k):
        if os.path.abspath(str(src)) == victim and os.path.exists(victim):
            os.remove(victim)
            try:
                return real(src, dst, *a, **k)
            finally:
                _write(victim, "second\n")
        return real(src, dst, *a, **k)

    monkeypatch.setattr(shutil, "copy2", renamed_then_rewritten)
    dest = tmp_path / "copy"
    bm.make_estate_copy(str(root), str(dest))
    assert _scope(dest)["vanished"] == [rel]
