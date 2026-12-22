"""F139 / CL-1504: a gate that imports the package reaches what the root package runs at import.

`import_graph.gate_modules` drops `adaptive_apex/__init__.py`, so a gate's closure never held the root `__init__`
or what it imports and runs (`token_owner.py`): at e98dbba5 a change to either selected 0 of 795 gates, while 725
gates import the package and so run both in their own process. The mechanism: `release_gates.gate_index` adds
`test_select.boot` of the root `__init__` (its import-time closure) to every gate whose closure holds any
`adaptive_apex/` file. A gate that never imports the package is not selected. CL-1251 is the same miss in the TEST
selector. Research: research/R-F139-close-scope-and-reach.md section 13.
"""
from __future__ import annotations

from pathlib import Path

from adaptive_apex.governance import release_gates as RG

REPO = Path(__file__).resolve().parents[1]


def _tree(root: Path) -> Path:
    files = {
        "adaptive_apex/__init__.py": "from adaptive_apex import boot_mod as _b\n",
        "adaptive_apex/boot_mod.py": "def go():\n    from adaptive_apex import lazy_mod\n    return lazy_mod\n",
        "adaptive_apex/lazy_mod.py": "V = 1\n",
        "adaptive_apex/other.py": "Z = 2\n",
        "scripts/mc_pkg.py": "from adaptive_apex import other\n\n\ndef main():\n    return 0\n",
        "scripts/mc_bare.py": "import json\n\n\ndef main():\n    return 0\n",
    }
    for rel, src in files.items():
        p = root / rel
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(src, encoding="utf-8")
    return root


def test_plant_boot_code_selects_every_gate_that_imports_the_package(tmp_path):
    """RED on HEAD: boot_mod and the root __init__ selected no gate."""
    idx = RG.gate_index(_tree(tmp_path))
    for f in ("adaptive_apex/boot_mod.py", "adaptive_apex/__init__.py"):
        assert set(RG.select([f], idx)["gates"]) == {"scripts/mc_pkg.py"}, f


def test_twin_a_gate_without_the_package_and_a_lazy_module_stay_unselected(tmp_path):
    """GREEN twin: mc_bare never imports the package; lazy_mod runs only when go() is CALLED."""
    idx = RG.gate_index(_tree(tmp_path))
    assert "adaptive_apex/boot_mod.py" not in idx["scripts/mc_bare.py"]
    assert RG.select(["adaptive_apex/lazy_mod.py"], idx)["gates"] == {}


def test_plant_token_owner_selects_the_gates_that_import_the_package_on_this_tree():
    idx = RG.gate_index(REPO)
    pkg = {g for g, r in idx.items() if any(m.startswith("adaptive_apex/") and m != "adaptive_apex/token_owner.py"
                                              for m in r)}
    got = set(RG.select(["adaptive_apex/token_owner.py"], idx)["gates"])
    assert pkg and got == pkg, (len(pkg), len(got))
