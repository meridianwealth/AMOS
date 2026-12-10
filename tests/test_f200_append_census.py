"""F200 / CL-100: every append to a store goes through the estate's append lock,
and the census keeps a new bare append out.

Plant and twin on the SAME path: a bare `open(p, "a")` row writer is a FINDING;
the same writer through `open_append` is LOCKED and is not. The estate pin
reads the real tree. The runtime tests prove the mechanism the census assumes:
open_append and append_line serialise on one store across processes, the
bytes are a bare text append's bytes, nesting does not self-deadlock, and a
held lock times out with nothing written."""
from __future__ import annotations

import json
import os
import pathlib
import subprocess
import sys
import textwrap

import pytest

from adaptive_apex.governance import append_census as ac
from adaptive_apex.governance import locked_append as la

REPO = pathlib.Path(__file__).resolve().parents[1]

_BARE = textwrap.dedent('''
    import json
    def record(p, row):
        with open(p, "a", encoding="utf-8") as fh:
            fh.write(json.dumps(row) + "\\n")
''')
_LOCKED = textwrap.dedent('''
    import json
    from adaptive_apex.governance.locked_append import open_append
    def record(p, row):
        with open_append(p, "a", encoding="utf-8") as fh:
            fh.write(json.dumps(row) + "\\n")
''')


def test_plant_a_bare_store_append_is_a_finding():
    got = ac.sites(_BARE, "adaptive_apex/planted.py")
    assert [s["kind"] for s in got] == [ac.FINDING]
    assert got[0]["fn"] == "record"


def test_twin_the_same_append_through_the_lock_is_not():
    got = ac.sites(_LOCKED, "adaptive_apex/planted.py")
    assert [s["kind"] for s in got] == ["LOCKED"]


def test_a_lock_handle_and_a_declared_site_are_not_findings():
    src = textwrap.dedent('''
        def hold(p):
            with open(p + ".lock", "a+b") as lk:
                pass
        def sink(log):
            fh = open(log, "a", encoding="utf-8")
    ''')
    rel = "scripts/planted_sink.py"
    decl = {(rel, "sink", 'fh = open(log, "a", encoding="utf-8")'): ("SINK", "planted")}
    saved = ac.DECLARED_SITES
    ac.DECLARED_SITES = decl
    try:
        kinds = {s["fn"]: s["kind"] for s in ac.sites(src, rel)}
    finally:
        ac.DECLARED_SITES = saved
    assert kinds == {"hold": ac.LOCK, "sink": ac.DECLARED}


def test_the_estate_has_no_bare_store_append(tmp_path):
    r = ac.census(REPO)
    assert r["findings"] == [], "\n".join(
        f"{s['file']}:{s['line']} {s['fn']} :: {s['text']}" for s in r["findings"])
    assert r["stale"] == [] and r["bad_class"] == []
    assert len(r["locked"]) >= 170          # 66 before F200, 107 moved by it


def test_a_stale_declaration_fails_and_an_owed_one_does_not():
    gone = ("adaptive_apex/nowhere.py", "f", 'with open(p, "a") as fh:')
    r = ac.census(REPO, declared={**ac.DECLARED_SITES, gone: ("SINK", "x")})
    assert list(gone) in r["stale"]
    r = ac.census(REPO, declared={**ac.DECLARED_SITES, gone: ("OWED", "x")})
    assert list(gone) not in r["stale"]


def test_no_module_rebinds_stdout_at_import():
    """Found landing F200: `sys.stdout = io.TextIOWrapper(sys.stdout.buffer)`
    at module level drops the old wrapper, whose collection closes the shared
    buffer, and `governance/landed_imports.py` imports many modules in ONE
    interpreter, so every later module touching stdout at import read as
    broken and the commit route refused a correct landing. Reconfigure, never
    rebind."""
    import ast
    bad = []
    for rel in ac.files(REPO):
        try:
            tree = ast.parse((REPO / rel).read_text(encoding="utf-8", errors="replace"))
        except SyntaxError:
            continue
        for n in tree.body:
            if isinstance(n, ast.Assign) and any(ast.unparse(t) == "sys.stdout" for t in n.targets):
                bad.append(f"{rel}:{n.lineno}")
    assert bad == []


# ------------------------------------------------------------- the mechanism

# F200 / CL-1396: each writer is its OWN interpreter (-I), handed the repo as
# argv and putting it first itself. A multiprocessing child was spawned with the
# parent's sys.path and re-imported this module to unpickle its target, so a
# foreign `adaptive_apex` another test left first on a worker's sys.path killed
# every writer before the lock was reached: the test measured the harness.
_WRITER = textwrap.dedent('''
    import json, sys
    repo, path, who, n, pad, how = sys.argv[1:7]
    sys.path.insert(0, repo)
    from adaptive_apex.governance.locked_append import append_line, open_append
    for i in range(int(n)):
        row = json.dumps({"who": int(who), "i": i, "pad": "x" * int(pad)})
        if how == "line":
            append_line(path, row)
        else:
            # a record written in TWO writes into the handle, flushed between
            with open_append(path, "a", encoding="utf-8") as fh:
                half = len(row) // 2
                fh.write(row[:half]); fh.flush()
                fh.write(row[half:] + "\\n")
''')


def _run_writers(path, hows, n, pad, timeout=120):
    """Start every writer before waiting on any, so they contend; returns each one's
    (returncode, stderr)."""
    ws = [subprocess.Popen([sys.executable, "-I", "-c", _WRITER, str(REPO), path, str(k), str(n), str(pad), how],
                           cwd=str(REPO), stdout=subprocess.DEVNULL, stderr=subprocess.PIPE)
          for k, how in enumerate(hows)]
    return [(w.wait(timeout), w.stderr.read().decode("utf-8", "replace")) for w in ws]


def test_open_append_and_append_line_serialise_across_processes(tmp_path):
    p = str(tmp_path / "shared.jsonl")
    n, pad = 150, 600
    hows = ["handle", "handle", "line", "line"]
    done = _run_writers(p, hows, n, pad)
    assert [rc for rc, _ in done] == [0] * len(hows), [err[-400:] for _, err in done]
    rows, bad = [], 0
    for line in pathlib.Path(p).read_bytes().splitlines():
        try:
            rows.append(json.loads(line))
        except ValueError:
            bad += 1
    assert bad == 0
    assert sorted((r["who"], r["i"]) for r in rows) == [(k, i) for k in range(4) for i in range(n)]


def test_open_append_writes_the_bytes_a_bare_text_append_wrote(tmp_path):
    a, b = tmp_path / "bare.jsonl", tmp_path / "locked.jsonl"
    for _ in range(2):
        with open(a, "a", encoding="utf-8") as fh:
            fh.write('{"k": "é"}\n')
        with la.open_append(b, "a", encoding="utf-8") as fh:
            fh.write('{"k": "é"}\n')
    assert a.read_bytes() == b.read_bytes()


def test_open_append_nests_on_one_store_without_waiting(tmp_path):
    p = tmp_path / "n.jsonl"
    with la.open_append(p, "a", encoding="utf-8", timeout=0.5) as fh:
        fh.write("outer\n")
        la.append_line(p, "inner", timeout=0.5)
    assert sorted(p.read_text(encoding="utf-8").split()) == ["inner", "outer"]


def test_open_append_refuses_a_non_append_mode(tmp_path):
    for mode in ("w", "a+", "r", "x"):
        with pytest.raises(ValueError):
            with la.open_append(tmp_path / "m.txt", mode):
                pass


def test_a_held_lock_times_out_and_open_append_writes_nothing(tmp_path):
    p = tmp_path / "held.jsonl"
    holder = subprocess.Popen(
        [sys.executable, "-c",
         "import sys,time; sys.path.insert(0, sys.argv[1]);"
         "from adaptive_apex.governance.locked_append import _lock;"
         "fh=open(sys.argv[2]+'.lock','a+b'); _lock(fh); print('held', flush=True); time.sleep(30)",
         str(REPO), str(p)], stdout=subprocess.PIPE, text=True)
    try:
        assert holder.stdout.readline().strip() == "held"
        with pytest.raises(la.AppendLockTimeout):
            with la.open_append(p, "a", encoding="utf-8", timeout=0.3) as fh:
                fh.write("never\n")
    finally:
        holder.kill(); holder.wait()
    assert not p.exists() or p.read_bytes() == b""
