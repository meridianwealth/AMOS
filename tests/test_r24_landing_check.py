"""F74 / CL-835 (and CL-322's landing check, to follow): the R-24 census survives a
gate whose declaration has the wrong shape.

THE GAP (CL-835). `tools/r24_conformance.read_r24` returned any module-level
`R24` literal as it parsed, and `conforms` called `.get` on it. One gate that
declared `R24` as a string (`scripts/mc_f168_falling_rule.py`, 4cf4dd57) crashed
`survey` and every test reading it, instead of being named as malformed.
"""

from __future__ import annotations

import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO / "tools"))

import r24_conformance as r24  # noqa: E402


def _gate(tmp_path, literal: str) -> str:
    p = tmp_path / "mc_planted.py"
    p.write_text(f"R24 = {literal}\n", encoding="utf-8")
    return str(p)


def test_plant_a_string_r24_reads_malformed_and_names_its_shape(tmp_path):
    """RED on the old reader (it returned the str and `conforms` crashed)."""
    decl = r24.read_r24(_gate(tmp_path, "'pre-registered at abc; seeds 7, 11'"))
    assert decl == {"malformed": True, "not_a_dict": "str"}
    why = r24.conforms(decl)
    assert why and all(isinstance(w, str) for w in why)


def test_plant_a_list_r24_reads_malformed(tmp_path):
    decl = r24.read_r24(_gate(tmp_path, "['red', 'green']"))
    assert decl == {"malformed": True, "not_a_dict": "list"}


def test_twin_a_dict_r24_is_returned_unchanged(tmp_path):
    decl = r24.read_r24(_gate(tmp_path, "{'red': ['x'], 'green': ['y']}"))
    assert decl == {"red": ["x"], "green": ["y"]}


def test_the_real_tree_surveys_without_crashing():
    cur = r24.survey(str(REPO))
    assert cur["tally"]["notes"] > 0
