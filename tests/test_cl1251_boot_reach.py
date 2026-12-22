"""F139 / CL-1251: what the root package runs at import reaches every test, like the root package itself.

`adaptive_apex/__init__.py` is a whole-suite file, but `import_graph._parents` leaves the root `__init__` out of
every closure, so a module that `__init__` imports and RUNS at import (`adaptive_apex/token_owner.py`, run by every
Python process that imports the package, conftest included) selected only the tests that name it: 13 of 1,264 at
3dbc4287, 14 of 1,430 at 62616e1b. The mechanism: `test_select.boot` is the import-time closure of the package
markers in `WHOLE_SUITE_FILES` (function bodies dropped, as `import_time_edges` reads them), and a changed file in it
selects the whole suite and is part of every test's `reach`. Research: research/R-F139-close-scope-and-reach.md.
"""
from __future__ import annotations

from pathlib import Path

from adaptive_apex.governance import test_select as TS

REPO = Path(__file__).resolve().parents[1]


def _tree(root: Path) -> Path:
    files = {
        "adaptive_apex/__init__.py": "from adaptive_apex import boot_mod as _b\nX = _b.run()\n",
        "adaptive_apex/boot_mod.py": ("from adaptive_apex import deep_mod\n\n\ndef run():\n"
                                      "    from adaptive_apex import lazy_mod\n    return lazy_mod.f()\n"),
        "adaptive_apex/deep_mod.py": "Y = 1\n",
        "adaptive_apex/lazy_mod.py": "def f():\n    return 1\n",
        "adaptive_apex/other.py": "Z = 2\n",
        "tests/test_a.py": "from adaptive_apex import other\n\n\ndef test_a():\n    assert other.Z\n",
        "tests/test_b.py": "def test_b():\n    assert True\n",
    }
    for rel, src in files.items():
        p = root / rel
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(src, encoding="utf-8")
    return root


def test_plant_a_module_the_root_package_runs_at_import_selects_the_whole_suite(tmp_path):
    """RED on HEAD: boot_mod selected only the tests that name it (none here)."""
    idx = TS.Index(_tree(tmp_path))
    for f in ("adaptive_apex/boot_mod.py", "adaptive_apex/deep_mod.py"):
        s = TS.select([f], index=idx)
        assert s["whole_suite"] == [f], (f, s)
        assert sorted(s["tests"]) == ["tests/test_a.py", "tests/test_b.py"]
        assert s["unreached"] == []


def test_twin_a_module_imported_only_inside_a_function_body_is_not_boot(tmp_path):
    """GREEN twin: lazy_mod runs when run() is CALLED, not at import, and another module is untouched."""
    idx = TS.Index(_tree(tmp_path))
    assert "adaptive_apex/lazy_mod.py" not in idx.boot
    assert TS.select(["adaptive_apex/lazy_mod.py"], index=idx)["whole_suite"] == []
    s = TS.select(["adaptive_apex/other.py"], index=idx)
    assert s["whole_suite"] == [] and s["tests"] == ["tests/test_a.py"]


def test_plant_every_test_reaches_the_boot_set(tmp_path):
    """`reach` is what §28.D attribution reads (tools/promote.py): a red is attributable to boot code."""
    idx = TS.Index(_tree(tmp_path))
    assert "adaptive_apex/boot_mod.py" in idx.reach("tests/test_b.py")


def test_plant_token_owner_is_boot_on_this_tree():
    """The row's own case, on the real tree: token_owner.py is in the boot set and selects the whole suite."""
    idx = TS.index_for(REPO)
    assert "adaptive_apex/token_owner.py" in idx.boot
    s = TS.select(["adaptive_apex/token_owner.py"], index=idx)
    assert s["whole_suite"] == ["adaptive_apex/token_owner.py"]
    assert len(s["tests"]) == len(idx.tests)
