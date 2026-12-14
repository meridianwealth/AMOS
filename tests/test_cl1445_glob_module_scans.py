"""CL-1445 (F74): the focused-set scanner finder reads a scan written as the
`glob` MODULE's function (`glob.glob(os.path.join(root, pat))`), not only the
`.glob()` / `.rglob()` METHOD with a literal pattern.

Plants are RED on 77635aaa (the rule did not read the module form); twins are
GREEN on both. Research: `research/R-CL1445-glob-module-scans.md`.
"""

from __future__ import annotations

from pathlib import Path

from adaptive_apex.governance import test_scanners as T

ROOT = Path(__file__).resolve().parents[1]
TOPS = {"adaptive_apex", "scripts", "tools", "data", "tests"}

CENSUS_SHAPE = '''
import glob, os
SCOPE = ("adaptive_apex/research/*.py", "adaptive_apex/prospecting/*.py", "scripts/loop_background.py")
def load(root):
    out = []
    for pat in SCOPE:
        for p in sorted(glob.glob(os.path.join(root, pat))):
            out.append(p)
    return out
'''


def test_plant_a_module_glob_over_a_constant_pattern_is_a_scan():
    got = T.function_scans(CENSUS_SHAPE, TOPS)
    specs = got.get("load", set())
    assert (("adaptive_apex/research",), "*.py", False) in specs
    assert (("adaptive_apex/prospecting",), "*.py", False) in specs
    assert (("scripts",), "loop_background.py", False) in specs


def test_plant_a_module_glob_with_join_parts_and_an_alias_is_a_scan():
    src = ('import glob as _g, os\n'
           'def f(root):\n'
           '    return _g.glob(os.path.join(root, "data", "cache", "*_US_15m.csv"))\n'
           'def g(root):\n'
           '    return _g.glob(os.path.join(root, "adaptive_apex", "**", "*.py"), recursive=True)\n')
    got = T.function_scans(src, TOPS)
    assert (("data/cache",), "*_US_15m.csv", False) in got["f"]
    assert (("adaptive_apex",), "*.py", True) in got["g"]


def test_plant_the_readback_census_is_selected_for_a_folder_it_reads():
    for f in ("adaptive_apex/prospecting/maturation_legs.py",
              "adaptive_apex/research/judge.py",
              "scripts/loop_background.py"):
        sel = T.scanners([f], ROOT)
        assert "tests/test_cl1065_readback_census.py" in sel, f


def test_twin_the_method_form_reads_as_before():
    src = ('from pathlib import Path\n'
           'def h(root):\n'
           '    return list((Path(root) / "scripts").glob("mc_*.py"))\n')
    assert T.function_scans(src, TOPS) == {"h": {(("scripts",), "mc_*.py", False)}}


def test_twin_a_module_glob_with_no_readable_folder_is_no_scan():
    src = ('import glob\n'
           'def k(target):\n'
           '    return glob.glob(target)\n')
    assert T.function_scans(src, TOPS) == {}


def test_twin_a_file_outside_the_census_scope_does_not_select_it():
    sel = T.scanners(["adaptive_apex/alerts/rules.py"], ROOT)
    assert "tests/test_cl1065_readback_census.py" not in sel
