"""F112 / CL-385 part B (R-CL385-1, RULED f86869d0): the release's own
environment, the lock's closure cloned offline into a venv keyed by the
lock, verified file by file, and the interpreter the manager launches the
loops on. Real clones of two small installed distributions; nothing is
downloaded and nothing outside tmp_path is written."""
from __future__ import annotations

import json
import subprocess
import sys
from importlib import metadata
from pathlib import Path

import pytest

from adaptive_apex.governance import environment as E
from adaptive_apex.governance import live_root as LR
from adaptive_apex.governance import release_env as RE

SMALL = ("six", "colorama")      # pure-python, in the estate's lock


def _lock(tmp_path, pins) -> Path:
    import platform
    p = tmp_path / "requirements.lock"
    p.write_text(f"# GENERATED\n# interpreter: cpython {platform.python_version()}\n" +
                 "".join(f"{n}=={v}\n" for n, v in pins.items()), encoding="utf-8")
    return p


@pytest.fixture(scope="module")
def built(tmp_path_factory):
    tmp = tmp_path_factory.mktemp("relenv")
    pins = {n: metadata.version(n) for n in SMALL}
    lock = _lock(tmp, pins)
    root = RE.env_root_for(tmp / "releases", RE.lock_digest(lock))
    man = RE.build(sys.executable, lock, root)
    return tmp, lock, root, man


def _ask(py, code):
    r = subprocess.run([str(py), "-c", code], capture_output=True, text=True, timeout=120)
    assert r.returncode == 0, r.stderr
    return json.loads(r.stdout)


def test_the_clone_is_its_own_environment_and_holds_the_lock(built):
    tmp, lock, root, man = built
    assert RE.verify(root).status == RE.OK
    assert man["hashed"] > 0 and man["file_count"] >= man["hashed"]
    seen = _ask(RE.env_python(root), "import json,site,sys,six,colorama;print(json.dumps("
                "[sys.prefix!=sys.base_prefix, bool(site.ENABLE_USER_SITE), six.__file__]))")
    assert seen[0] is True and seen[1] is False
    assert Path(seen[2]).resolve().is_relative_to(root.resolve()), "six imported from outside the clone"
    reading = E.lock_reading(E.read_lock(lock), E.snapshot(str(RE.env_python(root))))
    assert reading.status == E.HELD
    assert not (root.parent / (root.name + ".building")).exists()


def test_the_clone_cannot_see_the_shared_site(built):
    """numpy is installed in the shared interpreter and not in this lock."""
    tmp, lock, root, man = built
    r = subprocess.run([str(RE.env_python(root)), "-c", "import numpy"], capture_output=True, text=True)
    assert r.returncode != 0 and "No module named 'numpy'" in r.stderr


def test_plant_an_edit_inside_an_installed_file_reads_moved_and_names_it(built, tmp_path):
    """The blind spot F108 states: a file edited inside site-packages at an
    unchanged version. RED plant on a copy of the built environment."""
    tmp, lock, root, man = built
    import shutil
    copy = tmp_path / "copy"
    shutil.copytree(root, copy)
    victim = next(k for k, h in man["files"].items() if h and k.endswith("six.py"))
    with open(copy / victim, "ab") as fh:
        fh.write(b"\n# planted\n")
    v = RE.verify(copy)
    assert v.status == RE.MOVED and v.moved == [victim]
    (copy / victim).unlink()
    v = RE.verify(copy)
    assert v.status == RE.MOVED and victim in v.missing


def test_twin_an_untouched_copy_verifies(built, tmp_path):
    import shutil
    tmp, lock, root, man = built
    shutil.copytree(root, tmp_path / "copy")
    assert RE.verify(tmp_path / "copy").status == RE.OK


def test_an_absent_environment_reads_absent_never_ok(tmp_path):
    assert RE.verify(tmp_path / "nowhere").status == RE.ABSENT


@pytest.mark.parametrize("pins,why", [
    ({"six": "0.0.0"}, "pins 0.0.0"),
    ({"no-such-distribution-385": "1.0"}, "not installed"),
])
def test_a_pin_the_source_cannot_supply_is_refused_and_nothing_lands_at_the_name(tmp_path, pins, why):
    lock = _lock(tmp_path, pins)
    root = RE.env_root_for(tmp_path / "releases", RE.lock_digest(lock))
    with pytest.raises(RE.EnvironmentRefused, match=why):
        RE.build(sys.executable, lock, root)
    assert not root.exists()


def test_an_environment_that_verifies_is_reused_and_one_that_does_not_is_never_built_over(built, tmp_path):
    tmp, lock, root, man = built
    assert RE.build(sys.executable, lock, root) == man
    import shutil
    copy = tmp_path / root.name
    shutil.copytree(root, copy)
    (copy / RE.MANIFEST).write_text("{broken", encoding="utf-8")
    with pytest.raises(RE.EnvironmentRefused, match="never rebuilt over"):
        RE.build(sys.executable, lock, copy)


def test_the_lock_digest_is_the_pins_not_the_comments_or_line_endings(tmp_path):
    a = _lock(tmp_path, {"six": "1.17.0"})
    b = tmp_path / "b.lock"
    b.write_bytes(a.read_bytes().replace(b"# GENERATED", b"# another comment").replace(b"\n", b"\r\n"))
    assert RE.lock_digest(a) == RE.lock_digest(b)
    (tmp_path / "c").mkdir()
    c = _lock(tmp_path / "c", {"six": "1.16.0"})
    assert RE.lock_digest(c) != RE.lock_digest(a)


# ------------------------------------------------------------------ what the manager launches on
def _release(tmp_path, entry):
    rd = tmp_path / "releases"
    rel = rd / "r20261116-abcdef0"
    rel.mkdir(parents=True)
    st = {"release_id": rel.name, "commit": "abcdef0" * 5}
    if entry is not None:
        st[RE.STAMP_KEY] = entry
    (rel / LR.STAMP).write_text(json.dumps(st), encoding="utf-8")
    return rd, rel


def test_a_stamp_naming_no_environment_launches_on_the_shared_interpreter_and_says_so(tmp_path):
    rd, rel = _release(tmp_path, None)
    ln = RE.launch_python(rel, "SHARED")
    assert (ln.python, ln.source) == ("SHARED", "shared") and "names no" in ln.reason


def test_plant_a_stamp_naming_an_absent_environment_is_refused_never_the_shared_one(tmp_path):
    rd, rel = _release(tmp_path, {"python": "_env/0123456789abcdef/Scripts/python.exe",
                                  "root": "_env/0123456789abcdef"})
    ln = RE.launch_python(rel, "SHARED")
    assert ln.python is None and ln.source == "refused" and "never falls back" in ln.reason


def test_twin_a_stamp_naming_a_built_environment_launches_on_it(built):
    tmp, lock, root, man = built
    rd = tmp / "releases"
    rel = rd / "r20261116-0000000"
    rel.mkdir(parents=True, exist_ok=True)
    entry = RE.stamp_entry(rd, root, man)
    (rel / LR.STAMP).write_text(json.dumps({"release_id": rel.name, RE.STAMP_KEY: entry}), encoding="utf-8")
    ln = RE.launch_python(rel, "SHARED")
    assert ln.source == "release_env" and Path(ln.python).resolve() == RE.env_python(root).resolve()


def _dm(root):
    import importlib.util
    here = Path(__file__).resolve().parents[1]
    spec = importlib.util.spec_from_file_location("cl385_dm_under_test", here / "scripts" / "daemon_manager.py")
    dm = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(dm)
    dm.ROOT, dm.PID_DIR = str(root), str(root / "data" / "daemon")
    dm.LOOPS = {"tester": (["scripts/loop_tester.py"], "data/t.log")}
    return dm


def test_plant_the_manager_refuses_to_start_a_loop_whose_release_environment_is_absent(tmp_path, monkeypatch):
    """RED on 28037857, which launched on the shared interpreter whatever the
    stamp said: inside a release naming an absent environment, `start`
    refuses, writes no PID file, and launches nothing."""
    rd, rel = _release(tmp_path, {"python": "_env/0123456789abcdef/Scripts/python.exe",
                                  "root": "_env/0123456789abcdef"})
    dm = _dm(rel)
    monkeypatch.setattr(dm, "_stand_down", lambda action: None)
    monkeypatch.setattr(dm, "_store_guard", lambda name, action: None)
    launched = []
    monkeypatch.setattr(dm.subprocess, "Popen", lambda *a, **k: launched.append(a) or (_ for _ in ()).throw(
        AssertionError("launched")))
    out = dm.start("tester")
    assert "REFUSED" in out and "never falls back" in out, out
    assert launched == [] and dm._read_pid("tester") is None


def test_twin_the_working_tree_and_an_unstamped_root_launch_on_the_managers_interpreter(tmp_path):
    dm = _dm(tmp_path)
    assert dm._launch_python() == dm.PY


def _tool():
    here = Path(__file__).resolve().parents[1]
    sys.path.insert(0, str(here / "tools"))
    try:
        import release as T                       # tools/release.py
    finally:
        sys.path.pop(0)
    return T


def test_build_clones_the_exported_lock_names_it_on_the_stamp_and_gates_on_its_interpreter(tmp_path):
    """tools/release.py `_release_environment` on a planted live tree: the
    environment lands under <releases>/_env/<lock digest>, the stamp names
    it, the interpreter returned (the one the gate runs on) is ITS, and a
    second release on the same lock reuses it; adopt's reader verifies it."""
    import argparse
    T = _tool()
    live = tmp_path / "live"
    live.mkdir()
    rd, rel = _release(tmp_path, None)
    pins = {n: metadata.version(n) for n in SMALL}
    lock = _lock(rel, pins)
    py = T._release_environment(live, rel, argparse.Namespace(python=sys.executable, shared_interpreter=False))
    entry = LR.stamp(rel)[RE.STAMP_KEY]
    root = rd / entry["root"]
    assert root.parent.name == RE.ENV_DIRNAME and root.name == RE.lock_digest(lock)[:16]
    assert Path(py).resolve() == RE.env_python(root).resolve()
    e2, reading = T._release_env_reading(rel)
    assert e2 == entry and reading.status == RE.OK
    assert RE.launch_python(rel, "SHARED").source == "release_env"


def test_shared_interpreter_is_said_out_loud_and_recorded(tmp_path):
    import argparse
    T = _tool()
    live = tmp_path / "live"
    live.mkdir()
    rd, rel = _release(tmp_path, None)
    py = T._release_environment(live, rel, argparse.Namespace(python="SHARED", shared_interpreter=True))
    st = LR.stamp(rel)
    assert py == "SHARED" and st[RE.STAMP_KEY] is None and st["release_env_said"] == "--shared-interpreter"
    assert not (rd / RE.ENV_DIRNAME).exists()
