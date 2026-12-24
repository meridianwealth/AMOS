"""F345 / CL-1591 (the remaining work under settled CL-835): `scripts/mc_f168_falling_rule.py` declares its R-24
plant and twin as the dict the census reads, and the declaration agrees with the gate's own code.

CL-835 (F74, build 34284754) made `tools/r24_conformance.read_r24` name a non-dict R24 as malformed instead of
crashing the census on it; the gate itself still declared `R24 = "pre-registered at 57fb886e; ..."`, a string, so the
census read it "R24 is not a literal" and no ratchet could see that its RED plant (F3 on flat noise) or its GREEN
twin (R1d on the same flat noise, clause 1) existed.

PLANTS (fail on the code as it stood at 00174aed): the gate's R24 reads as a dict that conforms; its declared fixed
seeds are the gate's own `SEEDS`, and the rule it names as the plant and the twin are rules the gate runs.
TWIN (passes before and after): a gate that already conforms (scripts/mc_metric_gate.py) still reads conforming,
so the reader is unchanged and only the gate's declaration moved.
Read by AST: no gate is executed. Research: research/R-CL1591-mc-f168-r24-dict.md.
"""
from __future__ import annotations

import ast
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO / "tools"))

import r24_conformance as r24  # noqa: E402

GATE = REPO / "scripts" / "mc_f168_falling_rule.py"


def _module_literal(path, name):
    for node in ast.parse(path.read_text(encoding="utf-8")).body:
        if isinstance(node, ast.Assign) and any(isinstance(t, ast.Name) and t.id == name for t in node.targets):
            return ast.literal_eval(node.value)
    return None


def _rules(path):
    for node in ast.parse(path.read_text(encoding="utf-8")).body:
        if isinstance(node, ast.Assign) and any(isinstance(t, ast.Name) and t.id == "RULES" for t in node.targets):
            return {k.value for k in node.value.keys}
    return set()


def test_plant_mc_f168_r24_is_a_conforming_dict():
    decl = r24.read_r24(str(GATE))
    assert isinstance(decl, dict) and not decl.get("malformed"), decl
    assert r24.conforms(decl) == []


def test_plant_the_declaration_agrees_with_the_gate_code():
    decl = r24.read_r24(str(GATE))
    assert isinstance(decl, dict) and not decl.get("malformed"), decl
    assert list(decl["seeds"]["fixed"]) == list(_module_literal(GATE, "SEEDS"))
    rules = _rules(GATE)
    assert any("F3" in s for s in decl["red"]) and "F3" in rules
    assert any("R1d" in s for s in decl["green"]) and "R1d" in rules
    assert "57fb886e" in str(decl.get("preregistered", ""))


def test_twin_a_conforming_gate_still_reads_conforming():
    assert r24.conforms(r24.read_r24(str(REPO / "scripts" / "mc_metric_gate.py"))) == []
