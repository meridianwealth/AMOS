"""CL-754: a close submit re-parsed the whole tree and asked git twice per file (F140; research/R-CL754-submit-cost.md).

Plants (RED before the build): a second scan of an unchanged tree parses nothing; a second scanner read parses
nothing; `files_at_head` asks git a fixed number of times, not two per path. Twins (GREEN before and after): a
cached reading equals an uncached one through an edit, an added file and an unchanged tree; `files_at_head` gives
the per-path answer for every state a file can be in.
"""
from __future__ import annotations

import subprocess
from pathlib import Path

import pytest

from adaptive_apex.governance import git_env
from adaptive_apex.governance import handoff_check as HC
from adaptive_apex.governance import test_scanners as TSC
from adaptive_apex.governance import test_select as TS

ENV = "AMOS_TEST_INDEX_CACHE"


def _git(root: Path, *args: str) -> str:
    r = subprocess.run(["git", *args], cwd=str(root), capture_output=True, text=True,
                       env=git_env.scratch_env(root))
    assert r.returncode == 0, r.stderr
    return r.stdout


def _tree(tmp_path: Path) -> Path:
    root = tmp_path / "repo"
    files = {
        "conftest.py": "import adaptive_apex.core.base\n",
        "adaptive_apex/__init__.py": "",
        "adaptive_apex/core/__init__.py": "",
        "adaptive_apex/core/base.py": "X = 1\n",
        "adaptive_apex/core/walker.py": ("from pathlib import Path\nfrom adaptive_apex.core import base\n"
                                         "def census(root):\n    return list(Path(root, 'scripts').glob('mc_*.py'))\n"),
        "scripts/__init__.py": "",
        "scripts/mc_one.py": "from adaptive_apex.core import base\n",
        "tools/helper_tool.py": "import adaptive_apex.core.base\n",
        "tests/__init__.py": "",
        "tests/test_base.py": "from adaptive_apex.core import base\n\ndef test_x():\n    assert base.X\n",
        "tests/test_walker.py": ("from adaptive_apex.core import walker\n\ndef test_c():\n"
                                 "    assert walker.census('.') is not None\n"),
        "tests/test_tool.py": "RUN = 'tools/helper_tool.py'\n",
    }
    for rel, text in files.items():
        p = root / rel
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(text, encoding="utf-8")
    return root


def _plain(sc: dict) -> dict:
    return {k: {f: sorted(v) if isinstance(v, set) else v for f, v in d.items()} for k, d in sc.items()}


def _counting(monkeypatch, module, name):
    calls = []
    real = getattr(module, name)

    def wrapped(*a, **k):
        calls.append(a[1] if len(a) > 1 else None)
        return real(*a, **k)
    monkeypatch.setattr(module, name, wrapped)
    return calls


# ------------------------------------------------------------------ plants
def test_plant_second_scan_of_an_unchanged_tree_parses_nothing(tmp_path, monkeypatch):
    root = _tree(tmp_path)
    monkeypatch.setenv(ENV, str(tmp_path / "cache"))
    first = _plain(TS.scan(root))
    calls = _counting(monkeypatch, TS, "direct_edges")
    second = _plain(TS.scan(root))
    assert second == first
    assert calls == [], f"the second scan re-parsed {len(calls)} file(s) of an unchanged tree"


def test_plant_second_scanner_read_parses_nothing(tmp_path, monkeypatch):
    root = _tree(tmp_path)
    monkeypatch.setenv(ENV, str(tmp_path / "cache"))
    changed = ["scripts/mc_two.py"]
    first = TSC.scanners(changed, root)
    assert first == {"tests/test_walker.py": ["scripts/mc_two.py"]}
    edges = _counting(monkeypatch, TS, "direct_edges")
    scans = _counting(monkeypatch, TSC, "function_scans")
    assert TSC.scanners(changed, root) == first
    assert edges == [] and scans == [], f"re-parsed: {len(edges)} edge read(s), {len(scans)} scan read(s)"


def test_plant_files_at_head_asks_git_a_fixed_number_of_times(tmp_path, monkeypatch):
    root = _tree(tmp_path)
    _git(root, "init", "-q")
    _git(root, "add", "-A")
    _git(root, "-c", "user.email=t@t", "-c", "user.name=t", "commit", "-qm", "base")
    paths = [f"tests/test_extra_{i}.py" for i in range(40)] + ["tests/test_base.py"]
    calls = []
    real = HC.git

    def counted(*a, **k):
        calls.append(a)
        return real(*a, **k)
    monkeypatch.setattr(HC, "git", counted)
    HC.files_at_head(paths, repo=root)
    assert len(calls) <= 4, f"{len(calls)} git calls for {len(paths)} paths"


# ------------------------------------------------------------------- twins
def test_twin_cached_scan_equals_uncached_through_edits_and_new_files(tmp_path, monkeypatch):
    root = _tree(tmp_path)

    def both():
        monkeypatch.setenv(ENV, "0")
        cold = _plain(TS.scan(root))
        monkeypatch.setenv(ENV, str(tmp_path / "cache"))
        warm = _plain(TS.scan(root))
        assert warm == cold
        return cold

    base = both()
    both()                                                  # the warm read of an unchanged tree
    (root / "adaptive_apex/core/base.py").write_text("from adaptive_apex.core import walker\n", encoding="utf-8")
    edited = both()
    assert edited["imports"]["adaptive_apex/core/base.py"] != base["imports"]["adaptive_apex/core/base.py"]
    # a NEW file a test already names: the edge appears only once the file exists
    (root / "tools/late_tool.py").write_text("", encoding="utf-8")
    (root / "tests/test_late.py").write_text("import tools.late_tool\n", encoding="utf-8")
    added = both()
    assert "tools/late_tool.py" in added["imports"]["tests/test_late.py"]


def test_twin_cached_selection_equals_uncached(tmp_path, monkeypatch):
    root = _tree(tmp_path)
    monkeypatch.setenv(ENV, "0")
    cold = TS.select(["adaptive_apex/core/base.py"], index=TS.Index(root))
    cold_sc = TSC.scanners(["scripts/mc_new.py"], root)
    monkeypatch.setenv(ENV, str(tmp_path / "cache"))
    for _ in range(2):
        assert TS.select(["adaptive_apex/core/base.py"], index=TS.Index(root)) == cold
        assert TSC.scanners(["scripts/mc_new.py"], root) == cold_sc


def test_twin_files_at_head_reads_every_state(tmp_path):
    root = _tree(tmp_path)
    _git(root, "init", "-q")
    _git(root, "add", "-A")
    _git(root, "-c", "user.email=t@t", "-c", "user.name=t", "commit", "-qm", "base")
    (root / "tests/test_base.py").write_text("# edited\n", encoding="utf-8")          # modified, unstaged
    (root / "tests/test_walker.py").write_text("# staged\n", encoding="utf-8")
    _git(root, "add", "tests/test_walker.py")                                          # modified, staged
    (root / "tests/test_tool.py").unlink()                                             # deleted
    (root / "tests/test_new.py").write_text("", encoding="utf-8")                      # untracked
    paths = ["tests/test_base.py", "tests/test_walker.py", "tests/test_tool.py", "tests/test_new.py",
             "scripts/mc_one.py",                                                      # unchanged
             "tests/test_absent.py"]                                                   # absent from both
    same, differ = HC.files_at_head(paths, repo=root)
    assert not same
    assert differ == ["tests/test_base.py", "tests/test_walker.py", "tests/test_tool.py", "tests/test_new.py"]
    assert HC.files_at_head(["scripts/mc_one.py", "tests/test_absent.py"], repo=root) == (True, [])


# ------------------------------------------------------- the cache's own keys
def test_a_reader_change_misses_every_entry(tmp_path, monkeypatch):
    TIC = pytest.importorskip("adaptive_apex.governance.test_index_cache")
    root = _tree(tmp_path)
    monkeypatch.setenv(ENV, str(tmp_path / "cache"))
    n = len(TS.scan(root)["text"])
    monkeypatch.setattr(TIC, "code_salt", lambda: "a reader that changed")
    calls = _counting(monkeypatch, TS, "direct_edges")
    TS.scan(root)
    assert len(calls) == n, f"a changed reader served {n - len(calls)} old entr(ies)"


def test_a_torn_cache_file_is_a_miss_not_a_reading(tmp_path, monkeypatch):
    TIC = pytest.importorskip("adaptive_apex.governance.test_index_cache")
    root = _tree(tmp_path)
    monkeypatch.setenv(ENV, str(tmp_path / "cache"))
    cold = _plain(TS.scan(root))
    c = TIC.Cache(root)
    c.path.parent.mkdir(parents=True, exist_ok=True)
    c.path.write_text('{"version": "tic-1", "files": {', encoding="utf-8")
    assert _plain(TS.scan(root)) == cold


def test_off_under_pytest_unless_named(tmp_path, monkeypatch):
    TIC = pytest.importorskip("adaptive_apex.governance.test_index_cache")
    monkeypatch.delenv(ENV, raising=False)
    assert TIC.default_dir(tmp_path) is None                # PYTEST_CURRENT_TEST is set here
    monkeypatch.setenv(ENV, "0")
    assert TIC.default_dir(tmp_path) is None
    monkeypatch.setenv(ENV, str(tmp_path / "c"))
    assert TIC.default_dir(tmp_path) == tmp_path / "c"
