"""F139 / CL-1252: a bare import of a module below a root folder is an edge.

CL-623 resolved a DOTTED import or a PATH STRING below `tools/` at any depth. A test that puts `tools/hooks` on
sys.path and writes `import prompt_pointers` was still unseen, because `direct_edges.bare()` looked only at the
top-level `tools/`, `scripts/` and test-helper names: `select(['tools/hooks/prompt_pointers.py'])` returned 0 tests
at 3dbc4287 and at 62616e1b, though `tests/test_cl691_session_routing.py` loads it. The mechanism: `scan` reads
every `.py` file below a root folder by stem (`deep_names`), and `bare()` resolves a one-part name to each of them,
the same "every folder that holds the name" rule it already applies one level up.
Research: research/R-F139-close-scope-and-reach.md.
"""
from __future__ import annotations

from pathlib import Path

from adaptive_apex.governance import test_select as TS

REPO = Path(__file__).resolve().parents[1]


def _tree(root: Path) -> Path:
    files = {
        "tools/hooks/hook_a.py": "A = 1\n",
        "tools/hooks/hook_b.py": "B = 1\n",
        "tools/hooks/hook_c.py": "import hook_a\nC = hook_a.A\n",
        "tests/test_h.py": ("import sys\nfrom pathlib import Path\n"
                            "sys.path.insert(0, str(Path(__file__).parents[1] / 'tools' / 'hooks'))\n"
                            "import hook_a\n\n\ndef test_h():\n    assert hook_a.A\n"),
        "tests/test_f.py": ("import sys\nfrom pathlib import Path\n"
                            "sys.path.insert(0, str(Path(__file__).parents[1] / 'tools' / 'hooks'))\n"
                            "from hook_c import C\n\n\ndef test_f():\n    assert C\n"),
    }
    for rel, src in files.items():
        p = root / rel
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(src, encoding="utf-8")
    return root


def test_plant_a_bare_import_of_a_hook_selects_its_test(tmp_path):
    """RED on HEAD: hook_a selected nothing and was listed unreached."""
    idx = TS.Index(_tree(tmp_path))
    s = TS.select(["tools/hooks/hook_a.py"], index=idx)
    assert "tests/test_h.py" in s["tests"], s
    assert s["unreached"] == []


def test_plant_from_bare_and_through_a_sibling_hook(tmp_path):
    """`from hook_c import C`, and hook_c's own bare `import hook_a`: both are edges, so the closure holds."""
    idx = TS.Index(_tree(tmp_path))
    assert "tests/test_f.py" in TS.select(["tools/hooks/hook_c.py"], index=idx)["tests"]
    assert "tests/test_f.py" in TS.select(["tools/hooks/hook_a.py"], index=idx)["tests"]


def test_twin_a_hook_nothing_imports_stays_unreached(tmp_path):
    """GREEN twin: the rule adds edges only where a name is written; hook_b is named nowhere."""
    idx = TS.Index(_tree(tmp_path))
    s = TS.select(["tools/hooks/hook_b.py"], index=idx)
    assert s["tests"] == [] and s["unreached"] == ["tools/hooks/hook_b.py"]


def test_plant_prompt_pointers_selects_the_routing_test_on_this_tree():
    """The row's own case, on the real tree."""
    idx = TS.index_for(REPO)
    for hook in ("tools/hooks/prompt_pointers.py", "tools/hooks/session_start.py"):
        assert "tests/test_cl691_session_routing.py" in TS.select([hook], index=idx)["tests"], hook


def test_twin_below_root_stems_are_unambiguous_on_this_tree():
    """The rule resolves a stem to EVERY file holding it, which over-selects if two share it or one shadows a
    top-level name. Measured 0 of each at 62616e1b; this pin says so if that changes, so the cost is seen."""
    deep = TS.deep_names(REPO)
    clash = {s: p for s, p in deep.items() if len(p) > 1}
    top = TS._names(REPO, "tools") | TS._names(REPO, "scripts")
    assert clash == {} and not (set(deep) & top), (clash, sorted(set(deep) & top))
