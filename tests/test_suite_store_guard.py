"""CL-378 (F106): the suite's live-store write boundary, `suite_store_guard`.

Each test arms the guard over a FRESH temporary root only (the process-wide
state accumulates roots, never removes them, so a root must be one nothing else
writes), plants the write the guard exists to refuse, and checks its twin is
untouched. `expects_live_store_refusal` marks the tests that provoke a refusal
on purpose, so the boundary fixture does not fail them for it.
"""
from __future__ import annotations

import importlib.util
import os
import subprocess
import sys
from pathlib import Path

import pytest

from adaptive_apex.governance import suite_store_guard as SG

pytestmark = pytest.mark.expects_live_store_refusal


def _arm(tmp_path, *names, exempt=()):
    base = tmp_path / "estate"
    roots = []
    for n in names or ("data", "artifacts"):
        (base / n).mkdir(parents=True, exist_ok=True)
        roots.append(str(base / n))
    SG.install(roots, exempt=exempt, carve_out=("data/health",), base=str(base))
    return base


def test_a_write_under_a_guarded_root_is_refused_and_recorded_and_its_twin_is_not(tmp_path):
    base = _arm(tmp_path)
    before = SG.refused_count()
    with pytest.raises(SG.LiveStoreWrite):
        (base / "data" / "store.jsonl").write_text("planted\n")
    assert not (base / "data" / "store.jsonl").exists()
    assert [p for _t, _e, p in SG.boundary_failures(before)] == [str(base / "data" / "store.jsonl")]
    (base / "elsewhere.txt").write_text("twin\n")                  # outside every root: allowed
    assert (base / "elsewhere.txt").read_text() == "twin\n"


def test_a_swallowed_refusal_is_still_on_the_record(tmp_path):
    base = _arm(tmp_path)
    before = SG.refused_count()
    try:                                            # the estate's own idiom
        with open(base / "artifacts" / "r.json", "w") as fh:
            fh.write("{}")
    except Exception:
        pass
    assert len(SG.boundary_failures(before)) == 1


@pytest.mark.parametrize("event", ["replace", "remove", "rmtree", "truncate", "append"])
def test_every_mutating_event_is_refused(tmp_path, event):
    base = _arm(tmp_path)
    d = base / "data"
    # the files exist BEFORE the guard sees a test write: create them outside a test
    saved = os.environ.pop("PYTEST_CURRENT_TEST")
    try:
        (d / "a.txt").write_text("a")
        (d / "sub").mkdir()
    finally:
        os.environ["PYTEST_CURRENT_TEST"] = saved
    with pytest.raises(SG.LiveStoreWrite):
        if event == "replace":
            os.replace(d / "a.txt", d / "b.txt")
        elif event == "remove":
            os.remove(d / "a.txt")
        elif event == "rmtree":
            import shutil
            shutil.rmtree(d / "sub")
        elif event == "truncate":
            os.truncate(d / "a.txt", 0)
        else:
            open(d / "a.txt", "a").close()
    assert (d / "a.txt").read_text() == "a"


def test_creating_a_folder_is_counted_and_a_file_inside_it_is_still_refused(tmp_path):
    """A folder carries no content; refusing its creation made outcomes depend on
    test ORDER in a fixtures-only root (measured, research note §7). Every write
    of content inside it is still refused."""
    base = _arm(tmp_path)
    before = SG.state()["coordinated"]
    os.makedirs(base / "data" / "new_store" / "sub")
    assert (base / "data" / "new_store" / "sub").is_dir()
    assert SG.state()["coordinated"] >= before + 2
    with pytest.raises(SG.LiveStoreWrite):
        (base / "data" / "new_store" / "sub" / "rows.jsonl").write_text("x")


def test_a_locked_append_sidecar_is_coordination_and_its_store_is_not(tmp_path):
    base = _arm(tmp_path)
    with open(base / "data" / "parked.jsonl.lock", "a+b"):
        pass
    with pytest.raises(SG.LiveStoreWrite):
        open(base / "data" / "parked.jsonl", "ab").close()


def test_reads_are_never_refused(tmp_path):
    base = _arm(tmp_path)
    saved = os.environ.pop("PYTEST_CURRENT_TEST")
    try:
        (base / "data" / "r.txt").write_text("live content")
    finally:
        os.environ["PYTEST_CURRENT_TEST"] = saved
    assert (base / "data" / "r.txt").read_text() == "live content"
    with open(base / "data" / "r.txt", "rb") as fh:
        assert fh.read() == b"live content"


def test_outside_a_test_nothing_is_refused(tmp_path):
    base = _arm(tmp_path)
    saved = os.environ.pop("PYTEST_CURRENT_TEST")
    try:
        (base / "data" / "session_row.jsonl").write_text("{}\n")  # a session hook's write
    finally:
        os.environ["PYTEST_CURRENT_TEST"] = saved
    assert (base / "data" / "session_row.jsonl").exists()


def test_the_carve_out_is_left_to_I02_and_a_pyc_is_the_interpreters(tmp_path):
    base = _arm(tmp_path)
    saved = os.environ.pop("PYTEST_CURRENT_TEST")
    try:
        (base / "data" / "health").mkdir(exist_ok=True)
        (base / "data" / "__pycache__").mkdir(exist_ok=True)
    finally:
        os.environ["PYTEST_CURRENT_TEST"] = saved
    (base / "data" / "health" / "h.json").write_text("{}")          # I02's, not this guard's
    (base / "data" / "__pycache__" / "m.cpython-314.pyc").write_bytes(b"\0")
    with pytest.raises(SG.LiveStoreWrite):                          # the twin: a .py there is not cache
        (base / "data" / "__pycache__" / "m.py").write_text("x")


def test_an_exemption_is_by_test_AND_store_name(tmp_path, request):
    node = request.node.nodeid
    base = _arm(tmp_path, exempt=((node, "allowed.jsonl"),))
    (base / "data" / "allowed.jsonl").write_text("ok\n")
    with pytest.raises(SG.LiveStoreWrite):
        (base / "data" / "other.jsonl").write_text("no\n")


@pytest.mark.skipif(os.name != "nt", reason="a directory junction is a Windows object")
def test_a_junction_is_guarded_under_both_spellings(tmp_path):
    target = tmp_path / "live_tree" / "data"
    target.mkdir(parents=True)
    link_base = tmp_path / "release"
    link_base.mkdir()
    r = subprocess.run(["cmd", "/c", "mklink", "/J", str(link_base / "data"), str(target)],
                       capture_output=True, text=True)
    assert r.returncode == 0, r.stderr
    try:
        SG.install([str(link_base / "data")], carve_out=(), base=str(link_base))
        with pytest.raises(SG.LiveStoreWrite):                      # the lexical spelling
            (link_base / "data" / "a.jsonl").write_text("x")
        resolved = (link_base / "data" / "b.jsonl").resolve()      # escapes to the target
        assert str(resolved).lower().startswith(str(target).lower())
        with pytest.raises(SG.LiveStoreWrite):                      # the real spelling
            resolved.write_text("x")
        assert list(target.iterdir()) == []
    finally:
        subprocess.run(["cmd", "/c", "rmdir", str(link_base / "data")], capture_output=True)


def test_a_second_copy_of_the_file_shares_one_hook_and_one_record(tmp_path):
    base = _arm(tmp_path)
    src = Path(SG.__file__).read_text(encoding="utf-8")
    plug = tmp_path / "amos_store_guard_copy.py"
    plug.write_text(src, encoding="utf-8")
    spec = importlib.util.spec_from_file_location("amos_store_guard_copy", plug)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    st = mod.install([str(base / "artifacts")], base=str(base))
    assert st is SG.state()                                        # the same armed state
    before = SG.refused_count()
    with pytest.raises(PermissionError):
        (base / "artifacts" / "once.json").write_text("x")
    assert SG.refused_count() == before + 1                         # recorded once, not twice


def test_a_child_python_is_armed_through_the_bootstrap(tmp_path):
    base = tmp_path / "estate"
    (base / "data").mkdir(parents=True)
    code = ("import os, sys\n"
            f"sys.path.insert(0, {str(Path(SG.__file__).parents[2])!r})\n"
            "from adaptive_apex.governance import suite_store_guard as G\n"
            "G.child_bootstrap()\n"
            "try:\n    open('data/c.jsonl','w').write('x'); print('WROTE')\n"
            "except PermissionError: print('REFUSED')\n")
    env = dict(os.environ, AMOS_SUITE_STORE_GUARD="1", PYTEST_CURRENT_TEST="child::t (call)")
    out = subprocess.run([sys.executable, "-c", code], cwd=str(base), env=env,
                         capture_output=True, text=True).stdout.strip()
    assert out == "REFUSED" and not (base / "data" / "c.jsonl").exists()
    env.pop("AMOS_SUITE_STORE_GUARD")                               # the twin: not asked to arm
    out = subprocess.run([sys.executable, "-c", code], cwd=str(base), env=env,
                         capture_output=True, text=True).stdout.strip()
    assert out == "WROTE"


def test_a_sealed_lanes_child_guards_the_lanes_stores_and_not_its_cwd(tmp_path):
    """CL-411's residue (F106, 2026-10-27). The sealed runner armed every
    child with `AMOS_SUITE_STORE_GUARD=1`, whose default root is the child's
    cwd, so a child running in a TEST's own temporary estate had that
    estate's `data/` refused (9 of 115 sealed failures). The lane now names
    its stores in `ENV_LANE_ROOTS`: the lane's store is refused, the child's
    own estate is not, and an explicit `ENV_CHILD` still adds the cwd."""
    lane, estate = tmp_path / "lane", tmp_path / "estate"
    (lane / "data").mkdir(parents=True)
    (estate / "data").mkdir(parents=True)
    code = ("import os, sys\n"
            f"sys.path.insert(0, {str(Path(SG.__file__).parents[2])!r})\n"
            "from adaptive_apex.governance import suite_store_guard as G\n"
            "G.child_bootstrap()\n"
            "def w(p):\n"
            "    try:\n        open(p,'w').write('x'); return 'WROTE'\n"
            "    except PermissionError: return 'REFUSED'\n"
            f"print(w('data/c.jsonl'), w({str(lane / 'data' / 'c.jsonl')!r}))\n")
    env = {k: v for k, v in os.environ.items()
           if k not in (SG.ENV_CHILD, SG.ENV_ROOTS, SG.ENV_LANE_ROOTS)}
    env.update({SG.ENV_LANE_ROOTS: str(lane / "data"), "PYTEST_CURRENT_TEST": "child::t (call)"})
    run = lambda e: subprocess.run([sys.executable, "-c", code], cwd=str(estate), env=e,
                                   capture_output=True, text=True).stdout.strip()
    assert run(env) == "WROTE REFUSED", "the lane's store is guarded; the test's estate is not"
    assert run(dict(env, **{SG.ENV_CHILD: "1"})) == "REFUSED REFUSED", "an explicit request adds the cwd"
    env.pop(SG.ENV_LANE_ROOTS)
    assert run(env) == "WROTE WROTE", "the twin: nothing asked to arm"


def test_the_module_imports_nothing_from_the_tree():
    """An older base commit loads it with -p: it must stand alone."""
    src = Path(SG.__file__).read_text(encoding="utf-8")
    assert "from adaptive_apex" not in src and "import adaptive_apex" not in src


def test_a_pair_lock_sidecar_is_coordination_and_counted_but_written_content_is_not(tmp_path):
    """Reading the live market cache takes `pair_lock`, which opens a `.rwlock`
    sidecar in `a+b` (measured: every store write the live-state tests made)."""
    base = _arm(tmp_path)
    before = SG.state()["coordinated"]
    with open(base / "data" / "BTC_1h.csv.rwlock", "a+b"):
        pass
    assert SG.state()["coordinated"] == before + 1
    with pytest.raises(SG.LiveStoreWrite):                          # the twin: the same name, WRITTEN
        open(base / "data" / "BTC_1h.csv.rwlock", "w").close()
    with pytest.raises(SG.LiveStoreWrite):                          # and a+b on a store, not a lock
        open(base / "data" / "BTC_1h.csv", "a+b").close()


def test_an_exemption_names_a_test_and_a_store_fragment_never_a_test_alone(tmp_path, request):
    """`data/loop_state/x.json` covers its pid-named temp file; `data/cache/vintages/`
    covers every symbol's ledger; neither covers a sibling store, and a parameter of
    an exempted function is covered by the function's id."""
    node = request.node.nodeid
    base = _arm(tmp_path, exempt=((node, "data/loop_state/gate.json"), (node, "artifacts/paper/")))
    saved = os.environ.pop("PYTEST_CURRENT_TEST")
    try:
        (base / "data" / "loop_state").mkdir()
        (base / "artifacts" / "paper").mkdir()
    finally:
        os.environ["PYTEST_CURRENT_TEST"] = saved
    (base / "data" / "loop_state" / "gate.json.4242.tmp").write_text("x")       # covered
    (base / "artifacts" / "paper" / "decisions.jsonl").write_text("x")         # covered
    with pytest.raises(SG.LiveStoreWrite):
        (base / "data" / "loop_state" / "other.json").write_text("x")          # a sibling: refused
    assert SG._exempt_match("t.py::f[p1]", "c:/x/data/a.json", "t.py::f", "a.json")
    assert SG._exempt_match("t.py::any", "c:/x/data/a.json", "t.py", "a.json")       # a file entry
    assert not SG._exempt_match("t2.py::any", "c:/x/data/a.json", "t.py", "a.json")
    assert not SG._exempt_match("t.py::g", "c:/x/data/a.json", "t.py::f", "a.json")


def test_the_shipped_exemption_list_only_shrinks_and_every_entry_cites_its_fault():
    import json
    doc = json.loads((Path(__file__).with_name("live_store_exemptions.json")).read_text(encoding="utf-8"))
    tests = doc["tests"]
    #: MEASURED 2026-10-23 (CL-378): 57 entries - 41 tests (CL-386), 14 tests
    #: (CL-333) and two FILES (CL-387, CL-389: order-dependent, see the file's
    #: own scope line). May only fall: a fix deletes its entries and lowers this.
    #: 2026-11-12 (F96 / CL-483, A3): 57 -> 43, the 14 CL-333 entries deleted;
    #: their tests no longer write the repo's cache once a vintage ledger
    #: lives beside its file (measured: 14 passed, nothing written).
    #: 2026-11-13 (F166 / CL-387, CL-389, A7): the last two entries, the FILES
    #: tests/test_sweep_stages.py and tests/test_cell_cost.py, deleted; each
    #: drives the loop's stages inside `loop_sandbox.station_one_stores` and its
    #: tmp_path (measured: 36 passed, nothing written under data/). The list is
    #: EMPTY: every test-time write under data/ or artifacts/ is now refused.
    assert len(tests) <= 0
    for k, v in tests.items():
        assert v["stores"] and v["faults"], k
        assert all(f.startswith("CL-") for f in v["faults"]), k


_WIN = pytest.mark.skipif(os.name != "nt", reason="8.3 names, admin shares and the long-path prefix are Win32's")


def _short(p) -> str:
    import ctypes
    buf = ctypes.create_unicode_buffer(4096)
    n = ctypes.windll.kernel32.GetShortPathNameW(str(p), buf, 4096)
    return buf.value if n else str(p)


def _junction(link, target) -> bool:
    r = subprocess.run(["cmd", "/c", "mklink", "/J", str(link), str(target)], capture_output=True)
    return r.returncode == 0


def _admin_share(p) -> str:
    s = str(p)
    return "\\\\?\\UNC\\localhost\\" + s[0] + "$" + s[2:]


def _outside_test(fn):
    saved = os.environ.pop("PYTEST_CURRENT_TEST")
    try:
        return fn()
    finally:
        os.environ["PYTEST_CURRENT_TEST"] = saved


@_WIN
def test_plant_a_store_reached_by_another_spelling_is_refused(tmp_path):
    """CL-392 (F22, 2026-10-26), plant: the guard compared SPELLINGS, so an 8.3
    short name, a junction outside the roots and an admin share in the
    long-path form each wrote a live store unrefused (measured on this C: for
    the first; `_norm` read the last as a relative `UNC\\...` path). Each is
    refused and reported under the root's own spelling, so an exemption keyed
    on that spelling still matches. RED before the fix on every spelling."""
    base = _arm(tmp_path, "data")
    store = base / "data"
    link = tmp_path / "elsewhere"
    spellings = {"junction": str(link) if _outside_test(lambda: _junction(link, store)) else None,
                 "short": _short(store) if _short(store).lower() != str(store).lower() else None,
                 "admin": _admin_share(store) if os.path.isdir(_admin_share(store)) else None}
    tried = {k: v for k, v in spellings.items() if v}
    assert tried, "no alias spelling is available on this machine"
    for kind, root in tried.items():
        before = SG.refused_count()
        with pytest.raises(SG.LiveStoreWrite):
            with open(os.path.join(root, f"{kind}.jsonl"), "w") as fh:
                fh.write("planted\n")
        assert not (store / f"{kind}.jsonl").exists(), kind
        assert len(SG.boundary_failures(before)) == 1, kind
    assert "junction" in tried
    assert SG._guarded(SG.state(), os.path.join(str(link), "x.json")) == \
        os.path.normcase(str(store / "x.json"))


@_WIN
def test_twin_the_same_spellings_of_a_folder_outside_every_root_are_allowed(tmp_path):
    """CL-392, twin: an alias of a folder that is NOT a store, a junction onto
    the carve-out, and the folder `data.` (a different folder only the
    long-path prefix can name; the old blind strip read it as `data`) all
    write freely. The identity reading refuses nothing a spelling did not."""
    base = _arm(tmp_path, "data")
    (base / "data" / "health").mkdir()
    free = tmp_path / "scratch_area"
    free.mkdir()
    link_free, link_carve = tmp_path / "lf", tmp_path / "lc"
    assert _outside_test(lambda: _junction(link_free, free) and _junction(link_carve, base / "data" / "health"))
    before = SG.refused_count()
    for root in (str(link_free), _short(free), str(link_carve)):
        with open(os.path.join(root, "ok.txt"), "w") as fh:
            fh.write("twin\n")
    dotted = "\\\\?\\" + str(base / "data") + "."
    os.mkdir(dotted)
    with open(dotted + "\\ok.txt", "w") as fh:
        fh.write("twin\n")
    assert SG.boundary_failures(before) == []
    assert (free / "ok.txt").exists() and (base / "data" / "health" / "ok.txt").exists()


def test_the_unprefixed_reading_strips_only_a_spelling_naming_the_same_file():
    """CL-392: `_unprefixed`, as data (the rule CL-391 carries in the fence)."""
    if os.name != "nt":
        assert SG._unprefixed("\\\\?\\C:\\a") == "\\\\?\\C:\\a"
        return
    L = "\\\\?\\"
    assert SG._unprefixed(L + "C:\\a\\b") == "C:\\a\\b"
    assert SG._unprefixed(L + "UNC\\srv\\sh\\x") == "\\\\srv\\sh\\x"           # never a relative UNC\...
    for kept in (L + "C:\\a.\\b", L + "C:\\a\\..\\b", L + "C:\\a\\b ", L + "Volume{0}\\a"):
        assert SG._unprefixed(kept) == kept, kept


# CL-660 (F106, found by CL-566's build): a refused `tempfile` call must FAIL,
# not retry. Under the guard a temporary FILE in a store (mkstemp,
# NamedTemporaryFile, TemporaryFile) met a LiveStoreWrite, a PermissionError,
# which `tempfile` on Windows reads as a name collision and retries up to
# TMP_MAX (2147483647): the test hung instead of failing. A temporary FOLDER
# stays allowed by the folder rule. Each plant runs in a child with a timeout.
_TEMPFILE_CHILD = r"""
import sys, tempfile
sys.path.insert(0, sys.argv[1])
from adaptive_apex.governance import suite_store_guard as G
root, target, call = sys.argv[2:5]
G.install(roots=[root])
try:
    made = {"mkdtemp": lambda: tempfile.mkdtemp(dir=target),
            "mkstemp": lambda: tempfile.mkstemp(dir=target),
            "named": lambda: tempfile.NamedTemporaryFile(dir=target, delete=False).name,
            "temporary": lambda: tempfile.TemporaryFile(dir=target),
           }[call]()
    print("MADE", len(G.state()["refused"]))
except PermissionError:
    st = G.state()
    print("REFUSED", len(st["refused"]), st["refused"][0][1])
"""


def _guard_child(tmp_path, call, inside=True):
    root = tmp_path / "estate" / "data"
    root.mkdir(parents=True)
    target = root if inside else tmp_path
    env = dict(os.environ, PYTEST_CURRENT_TEST="child::t (call)")
    env.pop("AMOS_SUITE_STORE_GUARD", None)
    env.pop(SG.ENV_LANE_ROOTS, None)
    r = subprocess.run([sys.executable, "-c", _TEMPFILE_CHILD,
                        str(Path(SG.__file__).parents[2]), str(root), str(target), call],
                       env=env, capture_output=True, text=True, timeout=60)
    return r.stdout.split(), root


@pytest.mark.parametrize("call", ["mkstemp", "named", "temporary"])
def test_plant_cl660_a_temporary_file_in_a_store_fails_at_once(tmp_path, call):
    out, root = _guard_child(tmp_path, call)           # mkstemp: timed out on the fault
    # NamedTemporaryFile and TemporaryFile were already refused at once: `io.open`
    # audits the FOLDER path in write mode before tempfile's name loop begins
    assert out == ["REFUSED", "1", {"mkstemp": "tempfile.mkstemp"}.get(call, "open")], out
    assert list(root.iterdir()) == []


def test_twin_cl660_a_temporary_folder_in_a_store_is_still_the_folder_rules(tmp_path):
    out, root = _guard_child(tmp_path, "mkdtemp")
    assert out == ["MADE", "0"], out
    assert len(list(root.iterdir())) == 1


@pytest.mark.parametrize("call", ["mkstemp", "named", "temporary"])
def test_twin_cl660_a_temporary_file_outside_every_store_is_allowed(tmp_path, call):
    out, _root = _guard_child(tmp_path, call, inside=False)
    assert out == ["MADE", "0"], out
