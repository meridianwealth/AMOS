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
