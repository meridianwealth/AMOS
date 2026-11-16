"""The one import-closure walker (build-order item 6, addendum 305).

Pins: a first-party import is followed and a third-party one is not; a
subprocessed script named as a bare constant is followed with ITS imports;
a missing entry degrades to nothing rather than raising; the real tester
loop's closure contains the modules it demonstrably imports and none of
the four hand-listed shared files are lost by the derivation.
"""

from __future__ import annotations

import pathlib

from adaptive_apex.governance.import_closure import (
    closure,
    closure_relpaths,
    imports_of,
    subprocessed_scripts,
)

REPO = pathlib.Path(__file__).resolve().parents[1]


def _plant(tmp_path):
    (tmp_path / "adaptive_apex" / "pkg").mkdir(parents=True)
    (tmp_path / "adaptive_apex" / "__init__.py").write_text("")
    (tmp_path / "adaptive_apex" / "pkg" / "__init__.py").write_text("")
    (tmp_path / "adaptive_apex" / "pkg" / "leaf.py").write_text("X = 1\n")
    (tmp_path / "adaptive_apex" / "pkg" / "mid.py").write_text(
        "from adaptive_apex.pkg.leaf import X\nimport json\n")
    (tmp_path / "adaptive_apex" / "pkg" / "unrelated.py").write_text("Y = 2\n")
    (tmp_path / "scripts").mkdir()
    (tmp_path / "scripts" / "runner.py").write_text(
        "from adaptive_apex.pkg import mid\n")
    (tmp_path / "scripts" / "loop.py").write_text(
        'import subprocess\nsubprocess.run(["python", "runner.py"])\n')
    return tmp_path


def test_first_party_followed_third_party_not(tmp_path):
    repo = _plant(tmp_path)
    assert imports_of(repo / "scripts" / "runner.py") == {
        "adaptive_apex.pkg", "adaptive_apex.pkg.mid"}
    files, mods = closure([repo / "scripts" / "runner.py"], repo)
    rel = {f.relative_to(repo).as_posix() for f in files}
    assert "adaptive_apex/pkg/mid.py" in rel
    assert "adaptive_apex/pkg/leaf.py" in rel          # transitive
    assert "adaptive_apex/pkg/unrelated.py" not in rel


def test_a_subprocessed_script_is_followed_with_its_own_imports(tmp_path):
    repo = _plant(tmp_path)
    assert [p.name for p in subprocessed_scripts(
        repo / "scripts" / "loop.py", repo)] == ["runner.py"]
    rel = set(closure_relpaths(["scripts/loop.py"], repo))
    assert "scripts/runner.py" in rel
    assert "adaptive_apex/pkg/leaf.py" in rel
    rel_no = set(closure_relpaths.__wrapped__(["scripts/loop.py"], repo)) \
        if hasattr(closure_relpaths, "__wrapped__") else None
    assert rel_no is None  # no decorator magic; the API is the function


def test_a_missing_entry_degrades_to_nothing(tmp_path):
    files, mods = closure([tmp_path / "scripts" / "nope.py"], tmp_path)
    assert files == set() and mods == set()


def test_the_real_tester_closure_holds_what_it_imports_and_loses_no_shared_file():
    rel = set(closure_relpaths(["scripts/loop_tester.py"], REPO))
    # loop_tester imports intake directly; its runners import the store
    assert "adaptive_apex/testing/intake.py" in rel
    assert "scripts/t1_paper_run.py" in rel                 # subprocessed
    assert "adaptive_apex/testing/telemetry_store.py" in rel  # via the runner
    # l_emitter is demonstrably imported (loop_tester.py:203) and must be
    # found. NOTE (addendum 305): testing/scheduler.py is on the daemon's
    # hand-watched list and is NOT in this closure - the hand list watches a
    # file the tester does not import. The hand list stays as a floor in
    # `_watched`, so nothing is lost; the finding is recorded, not asserted.
    assert "adaptive_apex/reporting/l_emitter.py" in rel



def test_relative_imports_are_followed(tmp_path):
    """The walker's own first defect: 141 relative imports across 52 files
    were invisible. A `from .leaf import X` and a `from ..pkg import mid`
    must both resolve against the importing file's package."""
    repo = _plant(tmp_path)
    (tmp_path / "adaptive_apex" / "pkg" / "rel.py").write_text(
        "from .leaf import X\n")
    (tmp_path / "adaptive_apex" / "other").mkdir()
    (tmp_path / "adaptive_apex" / "other" / "__init__.py").write_text("")
    (tmp_path / "adaptive_apex" / "other" / "up.py").write_text(
        "from ..pkg import mid\n")
    assert imports_of(repo / "adaptive_apex" / "pkg" / "rel.py", repo) == {
        "adaptive_apex.pkg.leaf", "adaptive_apex.pkg.leaf.X"}
    rel = set(closure_relpaths(["adaptive_apex/other/up.py"], repo))
    assert "adaptive_apex/pkg/mid.py" in rel
    assert "adaptive_apex/pkg/leaf.py" in rel       # transitive through mid
    # without a repo, relative imports are skipped, never mis-resolved
    assert imports_of(repo / "adaptive_apex" / "pkg" / "rel.py") == set()


# ------------------------------------------- CL-86 (F22, 2026-10-09)

def test_a_package_init_and_what_it_imports_are_followed(tmp_path):
    """Importing `adaptive_apex.comp.gate` RUNS `adaptive_apex/__init__.py`
    and `adaptive_apex/comp/__init__.py` first, and whatever those import.
    The planted shape is the real one: `compliance/__init__.py` imports
    `sharia.py`, which no loop names."""
    (tmp_path / "adaptive_apex" / "comp").mkdir(parents=True)
    (tmp_path / "adaptive_apex" / "__init__.py").write_text("")
    (tmp_path / "adaptive_apex" / "comp" / "__init__.py").write_text(
        "from adaptive_apex.comp.screen import Gate\n")
    (tmp_path / "adaptive_apex" / "comp" / "screen.py").write_text("class Gate: pass\n")
    (tmp_path / "adaptive_apex" / "comp" / "gate.py").write_text("X = 1\n")
    (tmp_path / "scripts").mkdir()
    (tmp_path / "scripts" / "loop.py").write_text("from adaptive_apex.comp.gate import X\n")
    rel = set(closure_relpaths(["scripts/loop.py"], tmp_path))
    assert {"adaptive_apex/__init__.py", "adaptive_apex/comp/__init__.py",
            "adaptive_apex/comp/screen.py", "adaptive_apex/comp/gate.py"} <= rel


def test_a_file_loaded_by_path_under_tools_is_followed(tmp_path):
    """`l_emitter` loads `tools/sectiongraph.py` with `spec_from_file_location`
    — no import statement names it."""
    (tmp_path / "tools").mkdir()
    (tmp_path / "tools" / "graph.py").write_text("from adaptive_apex.deep import Y\n")
    (tmp_path / "adaptive_apex").mkdir()
    (tmp_path / "adaptive_apex" / "deep.py").write_text("Y = 1\n")
    (tmp_path / "scripts").mkdir()
    (tmp_path / "scripts" / "loop.py").write_text(
        "import os, importlib.util\n"
        "spec = importlib.util.spec_from_file_location('g', os.path.join('tools', 'graph.py'))\n")
    rel = set(closure_relpaths(["scripts/loop.py"], tmp_path))
    assert {"tools/graph.py", "adaptive_apex/deep.py"} <= rel


_LOADED = r"""
import importlib, json, os, pathlib, sys
repo = pathlib.Path(sys.argv[1]).resolve()
sys.path.insert(0, str(repo)); os.chdir(repo)
seen = set()
def hook(event, args):
    if event == "open" and isinstance(args[0], str) and args[0].endswith(".py"):
        seen.add(os.path.abspath(args[0]))
sys.addaudithook(hook)
if sys.argv[2]:                       # "" measures the bare child: what the environment injects
    importlib.import_module(sys.argv[2])
for m in list(sys.modules.values()):
    f = getattr(m, "__file__", None)
    if f:
        seen.add(os.path.abspath(f))
out = []
for f in seen:
    p = pathlib.Path(f).resolve()
    if p.suffix == ".py" and p.is_relative_to(repo):
        r = p.relative_to(repo).as_posix()
        if not r.startswith("tests/"):
            out.append(r)
print(json.dumps(sorted(out)))
"""


def test_every_registered_loop_watches_every_file_it_loads():
    """The INDEPENDENT oracle the nightly `HC.daemon_code` cannot be: that
    question recomputes the manager's own fingerprint over the manager's own
    watch set, so a file the walker misses is invisible to both. Here each
    loop the daemon manager registers is imported in a fresh process and
    every first-party file that actually LOADED (the module table plus every
    `.py` opened, which catches a load by path) must be in its closure.
    Before CL-86's fix, seven of nine loops failed this. A loop's import is
    a LOWER bound on what it runs — lazy imports inside functions load
    later — which is why the walker over-approximates and this only checks
    containment."""
    import json
    import subprocess
    import sys

    from scripts import daemon_manager as dm
    # F118 / CL-596 (session A7, 2026-11-16): what a bare child of THIS environment loads
    # before any loop is imported, measured, never a hand list. In a sealed lane its
    # sitecustomize loads the store guard, the write fence and the pool witness in every
    # child (sealed_suite.guard_source states that limit), and they read as the loops'
    # own unwatched loads; elsewhere the baseline is empty, so nothing is excused there.
    b = subprocess.run([sys.executable, "-c", _LOADED, str(REPO), ""],
                       capture_output=True, text=True, timeout=600)
    assert b.returncode == 0, f"the bare child failed: {b.stderr[-400:]}"
    injected = set(json.loads(b.stdout.strip().splitlines()[-1]))
    missed = {}
    for name, (argv, _log) in sorted(dm.LOOPS.items()):
        entry = argv[0]
        if not entry.endswith(".py") or not (REPO / entry).is_file():
            continue
        mod = entry[:-3].replace("/", ".")
        p = subprocess.run([sys.executable, "-c", _LOADED, str(REPO), mod],
                           capture_output=True, text=True, timeout=600)
        assert p.returncode == 0, f"{name}: import failed: {p.stderr[-400:]}"
        loaded = set(json.loads(p.stdout.strip().splitlines()[-1]))
        gap = sorted(loaded - injected - set(closure_relpaths([entry], REPO)))
        if gap:
            missed[name] = gap
    assert missed == {}, f"loaded but not watched: {missed}"
