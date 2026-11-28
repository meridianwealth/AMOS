"""F139 hand #2: what the selectors reach (CL-560's leftover, CL-574, CL-623).

Each RED plant is the fault on a small repository built here, and each GREEN twin is the same
path when it is healthy. No live store is read. Research: `research/R-F139-selector-reach.md`.
"""
from __future__ import annotations

import importlib.util
from pathlib import Path

from adaptive_apex.governance import release_gates as RG
from adaptive_apex.governance import test_select as TS

REPO = Path(__file__).resolve().parents[1]


def _tree(root: Path, files: dict) -> Path:
    for rel, text in files.items():
        p = root / rel
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(text, encoding="utf-8")
    return root


_BASE = {"adaptive_apex/__init__.py": "", "tests/__init__.py": "", "conftest.py": "",
         "tools/__init__.py": "", "scripts/__init__.py": ""}


# ------------------------------------------------------------------ CL-623
def _hooks_tree(root: Path) -> Path:
    return _tree(root, {**_BASE,
                        "tools/top.py": "X = 1\n",
                        "tools/hooks/__init__.py": "",
                        "tools/hooks/pre.py": "Y = 1\n",
                        "tools/hooks/deep/__init__.py": "",
                        "tools/hooks/deep/leaf.py": "Z = 1\n",
                        "tests/test_from.py": "from tools.hooks import pre\n",
                        "tests/test_dotted.py": "import tools.hooks.deep.leaf\n",
                        "tests/test_string.py": 'RUN = ["python", "tools/hooks/pre.py"]\n',
                        "tests/test_top.py": "from tools import top\n",
                        "tests/test_none.py": "Q = 1\n"})


def test_cl623_a_module_below_tools_selects_the_tests_that_import_it(tmp_path):
    root = _hooks_tree(tmp_path)
    pre = TS.select(["tools/hooks/pre.py"], root)
    assert pre["tests"] == ["tests/test_from.py", "tests/test_string.py"], pre
    assert pre["unreached"] == []
    leaf = TS.select(["tools/hooks/deep/leaf.py"], root)
    assert leaf["tests"] == ["tests/test_dotted.py"], leaf


def test_cl623_twin_a_module_directly_under_tools_is_selected_as_before(tmp_path):
    root = _hooks_tree(tmp_path)
    top = TS.select(["tools/top.py"], root)
    assert top["tests"] == ["tests/test_top.py"]
    assert "tests/test_none.py" not in TS.select(["tools/hooks/pre.py"], root)["tests"]


def test_cl623_the_live_hook_selects_its_two_tests():
    sel = TS.select(["tools/hooks/pre_tool_use.py"], index=TS.index_for(REPO))
    assert {"tests/test_shell_law.py", "tests/test_cl620_write_trap.py"} <= set(sel["tests"]), sel["unreached"]


# ------------------------------------------------------------------ CL-574
def _harness_tree(root: Path) -> Path:
    # conftest imports `ring` at module level and calls into it; `ring` imports `eager` at
    # import time and `near` inside a function conftest's session calls; `near` imports `far`
    # only inside a function nothing in the harness calls
    return _tree(root, {**_BASE,
                        "conftest.py": "from adaptive_apex import ring\n\n"
                                       "def pytest_sessionstart(session):\n"
                                       "    from adaptive_apex import hooked\n"
                                       "    ring.go()\n",
                        "adaptive_apex/ring.py": "from adaptive_apex import eager\n\n"
                                                 "def go():\n    from adaptive_apex import near\n    near.f()\n",
                        "adaptive_apex/eager.py": "A = 1\n",
                        "adaptive_apex/hooked.py": "B = 1\n",
                        "adaptive_apex/near.py": "def f():\n    return 1\n\n"
                                                 "def later():\n    from adaptive_apex import far\n    return far.C\n",
                        "adaptive_apex/far.py": "C = 1\n",
                        "tests/test_far.py": "from adaptive_apex import far\n",
                        "tests/test_other.py": "Q = 1\n"})


def test_cl574_a_module_only_a_called_function_reaches_two_hops_out_is_not_harness(tmp_path):
    root = _harness_tree(tmp_path)
    sel = TS.select(["adaptive_apex/far.py"], root)
    assert sel["whole_suite"] == [], sel
    assert sel["tests"] == ["tests/test_far.py"]


def test_cl574_twin_what_the_harness_loads_still_selects_the_whole_suite(tmp_path):
    root = _harness_tree(tmp_path)
    for mod in ("adaptive_apex/ring.py", "adaptive_apex/eager.py", "adaptive_apex/hooked.py",
                "adaptive_apex/near.py"):
        sel = TS.select([mod], root)
        assert sel["whole_suite"] == [mod], (mod, sel)
        assert sorted(sel["tests"]) == ["tests/test_far.py", "tests/test_other.py"]


# ------------------------------------------------------------------ CL-560's leftover
def _promote():
    spec = importlib.util.spec_from_file_location("amos_tools_promote_f139", REPO / "tools" / "promote.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def _relative_tree(root: Path) -> Path:
    return _tree(root, {**_BASE,
                        "adaptive_apex/pkg/__init__.py": "",
                        "adaptive_apex/pkg/front.py": "from .back import Y\n",
                        "adaptive_apex/pkg/back.py": "Y = 1\n",
                        "adaptive_apex/pkg/direct.py": "D = 1\n",
                        "scripts/mc_rel.py": "from adaptive_apex.pkg import front\n",
                        "scripts/mc_dir.py": "from adaptive_apex.pkg import direct\n",
                        "tests/test_rel.py": "from adaptive_apex.pkg import front\n"})


def _modules_of(P, root):
    try:
        return P._modules_of(root)
    except TypeError:                     # HEAD's call shape, so the plant fails on its assertion there
        return P._modules_of(root, RG.module_graph(root))


def test_cl560_a_failing_node_is_attributed_through_a_relative_import(tmp_path):
    P = _promote()
    root = _relative_tree(tmp_path)
    one = _modules_of(P, root)
    changed = ["adaptive_apex/pkg/back.py"]
    att = P.P.attribute([P.P.GATE_PREFIX + "scripts/mc_rel.py", "tests/test_rel.py::test_x"], changed, one)
    assert att == {P.P.GATE_PREFIX + "scripts/mc_rel.py": changed, "tests/test_rel.py::test_x": changed}, att


def test_cl560_twin_a_direct_import_is_attributed_and_an_unreached_one_is_not(tmp_path):
    P = _promote()
    root = _relative_tree(tmp_path)
    one = _modules_of(P, root)
    att = P.P.attribute([P.P.GATE_PREFIX + "scripts/mc_dir.py", P.P.GATE_PREFIX + "scripts/mc_rel.py"],
                        ["adaptive_apex/pkg/direct.py"], one)
    assert att == {P.P.GATE_PREFIX + "scripts/mc_dir.py": ["adaptive_apex/pkg/direct.py"],
                   P.P.GATE_PREFIX + "scripts/mc_rel.py": []}, att


# ------------------------------------------------------------------ CL-625
# `tests/test_cost_block_publication.py` names `scripts/loop_background.py` only in its docstring;
# `tests/test_cell_cost.py` imports it. Read on the live tree's own index (built once per process).
_LOOP = "scripts/loop_background.py"
_PROSE_ONLY = "tests/test_cost_block_publication.py"
_IMPORTER = "tests/test_cell_cost.py"


def test_cl625_the_close_no_longer_selects_a_test_that_only_names_the_file_in_prose():
    from adaptive_apex.governance import handoff_check as HC
    got = HC.select_tests([_LOOP])
    assert _PROSE_ONLY not in got
    assert _IMPORTER in got


def test_cl625_the_nightlys_look_selects_one_step_out_not_by_prose():
    from adaptive_apex.governance import handoff_check as HC
    got = HC.select_tests([_LOOP], closure=False)
    assert _PROSE_ONLY not in got
    assert _IMPORTER in got
    assert len(got) < len(HC.select_tests([_LOOP]))       # one step, not the closure


def test_cl625_twin_an_importer_and_the_extra_tests_are_selected_by_both_looks():
    from adaptive_apex.governance import handoff_check as HC
    for closure in (True, False):
        got = HC.select_tests([_LOOP], extra=["tests/test_extra_named.py"], closure=closure)
        assert _IMPORTER in got and "tests/test_extra_named.py" in got
