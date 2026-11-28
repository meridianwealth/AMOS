"""F98 / CL-336 — no standing loop rewrites a store in place.

A restart tree-kills a loop (`scripts/daemon_manager.py` `_kill`), and an
in-place write killed after its `open` leaves an EMPTY store, before its
close a TORN one (measured: `scripts/mc_f98_store_writes.py`). The census
(`adaptive_apex/governance/store_write_census.py`) reads every write site in
every loop's code; these tests pin that none is left in place, that the
census itself sees what it claims to see (plants) and stays quiet where it
claims to (twins), and that the durable writer keeps the stores' bytes.
"""
from __future__ import annotations

import json
import os
import subprocess
import sys
import textwrap
import time
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO))

from adaptive_apex.governance import store_write_census as C  # noqa: E402
from adaptive_apex.runtime import durable_replace as D  # noqa: E402


@pytest.fixture(scope="module")
def census():
    return C.census(REPO)


# ------------------------------------------------------------ the live tree --
def test_every_standing_loop_is_in_the_census_with_its_own_script(census):
    loops = C.loop_scripts(REPO)
    assert set(census["loops"]) == set(loops) and len(loops) >= 12
    for name, script in loops.items():
        files, _ = C.loop_reach(script, REPO)
        assert script in files, name


def test_the_census_reaches_what_the_loops_launch(census):
    """THE REACH PLANTS, from the real code: the tester's three stations (the
    child the 2026-10-14 restart tore), the fabric's tick, the executor's
    command map. The walker's string rule found these too, but with every
    gate besides; the census's argv rule finds these and not the gate list."""
    assert {"scripts/t0_parity_run.py", "scripts/t1_paper_run.py",
            "scripts/t2_live_run.py"} <= set(census["loops"]["tester"]["launches"])
    assert "scripts/run_prospecting.py" in census["loops"]["fabric"]["launches"]
    ex = set(census["loops"]["executor"]["launches"])
    assert {"scripts/run_full_assurance.py", "scripts/run_component_check.py"} <= ex
    assert not any(p.startswith("scripts/mc_") for p in ex), sorted(ex)


def test_no_standing_loop_rewrites_a_store_in_place(census):
    bad = [f"{s['file']}:{s['line']} {s['fn']} [{s['kind']}] {s['text']} (loops: {', '.join(s['loops'])})"
           for s in census["findings"]]
    assert not bad, (
        "a standing loop rewrites a store in place, or appends one record in several "
        "writes. A restart tree-kills it mid-write and leaves the store EMPTY or TORN "
        "(F98 / CL-336; scripts/mc_f98_store_writes.py). Route it through "
        "adaptive_apex.runtime.durable_replace (write_text / write_bytes / write_json / "
        "write_texts), flush after each appended record, or — only if it is not a store "
        "a reader reads — declare it in store_write_census.DECLARED_SITES with its "
        "class and the reason checked:\n  " + "\n  ".join(bad))


def test_no_declaration_is_stale_and_each_carries_a_class_and_a_reason(census):
    assert census["stale"] == [], census["stale"]
    for key, (cls, why) in C.DECLARED_SITES.items():
        assert cls in C.DECL_CLASSES, (key, cls)
        assert len(why) > 20, key


# ------------------------------------------------- site detector: plants/twins
def _kinds(src):
    return [s.kind for s in C.write_sites(textwrap.dedent(src))]


@pytest.mark.parametrize("src", [
    'p.write_text("x")\n',
    'p.write_bytes(b"x")\n',
    'open(p, "w").write("x")\n',
    'open(p, mode="wb")\n',
    'p.open("w")\n',                         # F97's check read the mode second
    'import io\nio.open(p, "w")\n',
    'import gzip\ngzip.open(p, "wb")\n',
    'import shutil\nshutil.copyfile(a, b)\n',
    'df.to_csv(p)\n',
    'open(p, "r+b")\n',
    'import os\nos.open(p, os.O_WRONLY | os.O_TRUNC)\n',
])
def test_each_in_place_shape_is_a_finding(src):
    """THE PLANTS: every truncate-then-fill shape is IN_PLACE."""
    assert _kinds(src) == [C.IN_PLACE], src


@pytest.mark.parametrize("src", [
    "with open(p, 'a') as fh:\n    fh.write(line)\n",
    "with p.open('a') as fh:\n    fh.write(line)\n",
    "fh = open(lock, 'a+b')\n",
    "import os\nos.open(p, os.O_CREAT | os.O_EXCL | os.O_WRONLY)\n",
    "open(p)\nopen(p, 'rb')\n",
    "from adaptive_apex.runtime import durable_replace as _dr\n_dr.write_text(p, s)\n",
    "import adaptive_apex.runtime.durable_replace as dr\ndr.write_bytes(p, b)\n",
    "import os\ndef f(p):\n    tmp = p + '.tmp'\n    with open(tmp, 'w') as fh:\n        fh.write(s)\n    os.replace(tmp, p)\n",
    "with open(p, 'a') as fh:\n    for r in rows:\n        fh.write(r)\n        fh.flush()\n",
])
def test_each_safe_shape_is_not_a_finding(src):
    """THE TWINS: an append of one write, a lock, an exclusive create, a read,
    the durable route, a temp-then-rename, a flushed append loop."""
    assert not [k for k in _kinds(src) if k in (C.IN_PLACE, C.MULTI_APPEND)], src


@pytest.mark.parametrize("src", [
    "with open(p, 'a') as fh:\n    for r in rows:\n        fh.write(r)\n",
    "import json\nwith open(p, 'a') as fh:\n    json.dump(row, fh)\n    fh.write('\\n')\n",
    "with open(p, 'a') as fh:\n    fh.write(a)\n    fh.write(b)\n",
])
def test_an_append_of_one_record_in_several_writes_is_a_finding(src):
    """THE PLANTS for appends: a buffered handle flushes in fixed chunks, so
    several writes can be cut between two calls; a kill there leaves a
    fragment the NEXT append joins into one corrupt line."""
    assert C.MULTI_APPEND in _kinds(src), src


# --------------------------------------------------- launch rule: plants/twins
def _repo(tmp_path, files):
    for rel, text in files.items():
        p = tmp_path / rel
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(textwrap.dedent(text), encoding="utf-8")
    return tmp_path


def test_a_launch_is_read_from_a_spawning_function_or_an_argv_constant(tmp_path):
    r = _repo(tmp_path, {
        "scripts/child.py": "",
        "scripts/other.py": "",
        "scripts/loop_a.py": """
            import subprocess, sys
            def go():
                subprocess.run([sys.executable, "child.py"])
        """,
        "scripts/loop_b.py": """
            import subprocess
            MAP = {"x": ("scripts/other.py", "--on", "<today>")}
            def go(argv):
                subprocess.Popen(argv)
        """,
    })
    assert C.launched_scripts(r / "scripts/loop_a.py", r) == {"scripts/child.py"}
    assert C.launched_scripts(r / "scripts/loop_b.py", r) == {"scripts/other.py"}


def test_a_list_of_paths_or_a_name_without_a_spawn_is_not_a_launch(tmp_path):
    """THE TWINS: a census list of scripts (gate_report's shape) and a file
    that only names a script."""
    r = _repo(tmp_path, {
        "scripts/a.py": "", "scripts/b.py": "",
        "scripts/lists.py": """
            import subprocess
            GATES = ("scripts/a.py", "scripts/b.py")
            def ls():
                subprocess.run(["git", "ls-files"])
        """,
        "scripts/names.py": 'DOC = "see scripts/a.py"\n',
    })
    assert C.launched_scripts(r / "scripts/lists.py", r) == set()
    assert C.launched_scripts(r / "scripts/names.py", r) == set()


# ------------------------------------------------------------- the writer ----
def test_write_text_keeps_the_bytes_path_write_text_wrote(tmp_path):
    text = 'a\nb é\n{"k": 1}\n'
    (tmp_path / "old").write_text(text, encoding="utf-8")
    D.write_text(tmp_path / "new", text, encoding="utf-8")
    assert (tmp_path / "new").read_bytes() == (tmp_path / "old").read_bytes()
    (tmp_path / "oldb").write_bytes(b"\x00\x01\r\n")
    D.write_bytes(tmp_path / "newb", b"\x00\x01\r\n")
    assert (tmp_path / "newb").read_bytes() == b"\x00\x01\r\n"
    assert not list(tmp_path.glob("*.tmp"))


def test_write_texts_publishes_the_pair_and_a_failed_stage_publishes_nothing(tmp_path):
    a, b = tmp_path / "s.csv", tmp_path / "s.provenance.json"
    a.write_text("old\n", encoding="utf-8")
    b.write_text("{}", encoding="utf-8")
    D.write_texts(((a, "new\n"), (b, '{"n": 1}')))
    assert a.read_text(encoding="utf-8") == "new\n" and json.loads(b.read_text()) == {"n": 1}

    with pytest.raises(OSError):          # the second file's folder is a FILE
        D.write_texts(((a, "newer\n"), (a / "cannot.json", "x")), fsync=False)
    assert a.read_text(encoding="utf-8") == "new\n", "the first file must not publish alone"
    assert not list(tmp_path.glob("*.tmp"))


def test_the_data_is_flushed_before_the_rename(tmp_path, monkeypatch):
    """R-F98-1: the temp's data reaches the disk BEFORE the rename (Pillai et
    al., OSDI 2014: a rename is not ordered after the data it exposes)."""
    order = []
    real_fsync, real_replace = os.fsync, D.replace
    monkeypatch.setattr(D.os, "fsync", lambda fd: (order.append("fsync"), real_fsync(fd))[1])
    monkeypatch.setattr(D, "replace", lambda *a, **k: (order.append("rename"), real_replace(*a, **k))[1])
    D.write_text(tmp_path / "s.json", "{}")
    assert order == ["fsync", "rename"]
    order.clear()
    D.write_text(tmp_path / "s.json", "{}", fsync=False)
    assert order == ["rename"]


def test_a_refused_rename_raises_and_leaves_the_old_store(tmp_path, monkeypatch):
    p = tmp_path / "s.json"
    p.write_text("old", encoding="utf-8")

    def refuse(src, dst, **k):
        raise D.ReplaceRefused(src, dst, PermissionError(13, "denied"), 7)
    monkeypatch.setattr(D, "replace", refuse)
    with pytest.raises(D.ReplaceRefused):
        D.write_text(p, "new")
    assert p.read_text(encoding="utf-8") == "old" and not list(tmp_path.glob("*.tmp"))


def test_if_refused_in_place_writes_the_switch_anyway(tmp_path, monkeypatch):
    """R-F98-2: a kill switch that is not set is worse than one written in
    place — the fallback is exactly the pre-F98 write, and says so."""
    p = tmp_path / "kill.json"
    p.write_text('{"enabled": true}', encoding="utf-8")

    def refuse(src, dst, **k):
        raise D.ReplaceRefused(src, dst, PermissionError(13, "denied"), 7)
    monkeypatch.setattr(D, "replace", refuse)
    assert D.write_text(p, '{"enabled": false}', if_refused="in_place") == D.FELL_BACK_IN_PLACE
    assert json.loads(p.read_text())["enabled"] is False
    assert D.write_texts(((p, '{"enabled": false, "n": 2}'),), if_refused="in_place") == D.FELL_BACK_IN_PLACE
    assert json.loads(p.read_text())["n"] == 2
    assert not list(tmp_path.glob("*.tmp"))
    with pytest.raises(ValueError):
        D.write_text(p, "x", if_refused="ignore")


# ------------------------------------------------- the mechanism, really killed
_CHILD = r'''
import builtins, io, os, sys, time
sys.path.insert(0, sys.argv[4])
shape, store, ready = sys.argv[1], sys.argv[2], sys.argv[3]
_open = builtins.open
def hooked(path, mode="r", *a, **k):
    fh = _open(path, mode, *a, **k)
    if isinstance(path, (str, os.PathLike)) and os.fspath(path).startswith(os.path.dirname(store)) \
            and "w" in mode and not os.fspath(path).endswith(".ready"):
        with _open(ready, "w") as r:
            r.write("x")
        time.sleep(60)
    return fh
builtins.open = io.open = hooked
from adaptive_apex.runtime import durable_replace as D
if shape == "in_place":
    import pathlib
    pathlib.Path(store).write_text('{"v": "new"}', encoding="utf-8")
else:
    D.write_text(store, '{"v": "new"}')
'''


def _kill_after_open(tmp_path, shape):
    store, ready = tmp_path / "store.json", tmp_path / "x.ready"
    store.write_text('{"v": "old"}', encoding="utf-8")
    loop = subprocess.Popen([sys.executable, "-c", _CHILD, shape, str(store), str(ready), str(REPO)])
    t0 = time.monotonic()
    while not ready.exists() and time.monotonic() - t0 < 60 and loop.poll() is None:
        time.sleep(0.01)
    subprocess.run(["taskkill", "/PID", str(loop.pid), "/T", "/F"], capture_output=True)
    loop.wait()
    return store.read_bytes()


@pytest.mark.skipif(os.name != "nt", reason="the manager's kill is taskkill /T /F")
def test_a_killed_in_place_write_is_empty_and_a_killed_durable_write_is_old(tmp_path):
    """THE PLANT and THE TWIN of the mechanism, on real processes with the
    manager's own kill, at the instant after the writer's `open`: the
    in-place store is EMPTY — `open` truncates before a byte is written, so a
    string built in full beforehand does not save it — and the durable
    store is the OLD one, whole."""
    (tmp_path / "a").mkdir()
    (tmp_path / "b").mkdir()
    assert _kill_after_open(tmp_path / "a", "in_place") == b""
    assert json.loads(_kill_after_open(tmp_path / "b", "durable")) == {"v": "old"}
