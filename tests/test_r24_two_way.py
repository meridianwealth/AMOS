"""R-24 (addendum 549) — two-way ratchets, enforced mechanically.

Every planted-control gate on the health track must declare its RED plant and
its GREEN twin on the same path with fixed and fresh seeds (I39); the count
of gates that do not may only FALL; the benchmark's twinned classes may only
RISE; and no gate recorded on the ratchet may lose a plant, a twin or a seed.
A re-baseline is a dated commit of artifacts/r24_ratchet.json, never a
silent rewrite — this file reads the committed artifact.

Baselines, measured 2026-10-03 (the day the rule was recorded): 3 of 26
health gates conform; 3 of 16 benchmark classes are twinned.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO / "tools"))

import r24_conformance as r24  # noqa: E402

#: The ratchet's starting points. Each may move only one way.
HEALTH_NONCONFORMING_BASELINE = 23       # 26 - 3, 2026-10-03
CLASSES_UNTWINNED_BASELINE = 13           # 16 - 3, 2026-10-03


def test_the_health_gates_nonconforming_count_only_falls():
    cur = r24.survey(str(REPO))
    t = cur["tally"]
    non = t["health_gates"] - t["health_conforming"]
    assert non <= HEALTH_NONCONFORMING_BASELINE, (
        f"{non} health gates lack a two-way declaration (baseline {HEALTH_NONCONFORMING_BASELINE}); "
        f"a new gate must declare R24: "
        f"{[k for k, v in cur['gates'].items() if v['health_track'] and not v['conforms']]}")


def test_the_benchmarks_untwinned_classes_only_fall():
    cur = r24.survey(str(REPO))
    t = cur["tally"]
    assert t["classes"] - t["classes_twinned"] <= CLASSES_UNTWINNED_BASELINE


def test_a_declared_gate_declares_both_directions_and_the_shared_path():
    cur = r24.survey(str(REPO))
    for name, v in cur["gates"].items():
        if v["conforms"]:
            assert v["red"] >= 1 and v["green"] >= 1 and v["fixed_seeds"], name


def test_nothing_recorded_on_the_ratchet_regressed():
    rec = r24.load_ratchet(str(REPO))
    assert rec is not None, "artifacts/r24_ratchet.json is not committed; run tools/r24_conformance.py --write"
    regs = r24.regressions(rec, r24.survey(str(REPO)))
    assert regs == [], regs


def test_the_scanner_reads_a_declaration_and_refuses_a_vacuous_one(tmp_path):
    good = tmp_path / "mc_x.py"
    good.write_text('import os\nR24 = {"red": ["p"], "green": ["t"], "same_path": "s", '
                    '"seeds": {"fixed": [1], "fresh": "--seed"}}\n', encoding="utf-8")
    assert r24.conforms(r24.read_r24(str(good))) == []
    bad = tmp_path / "mc_y.py"
    bad.write_text('R24 = {"red": ["p"], "green": [], "same_path": "", "seeds": {"fixed": []}}\n', encoding="utf-8")
    why = r24.conforms(r24.read_r24(str(bad)))
    assert "no GREEN twin declared" in why and "no fixed seed (no ratchet)" in why
    assert "the shared path of plant and twin is not stated" in why and "no fresh seed" in why
    assert r24.conforms(None) == ["no R24 declaration"]
    # a regression is read, not argued: a recorded twin that disappears
    rec = {"gates": {"mc_x.py": {"conforms": True, "red": 1, "green": 1, "fixed_seeds": [1]}},
           "tally": {"health_conforming": 1, "classes_twinned": 3}, "benchmark_classes": {}}
    cur = {"gates": {"mc_x.py": {"conforms": False, "why_not": ["no GREEN twin declared"],
                                 "red": 1, "green": 0, "fixed_seeds": [1]}},
           "tally": {"health_conforming": 0, "classes_twinned": 3}, "benchmark_classes": {}}
    regs = r24.regressions(rec, cur)
    assert any("GREEN twins 1 -> 0" in r for r in regs) and any("was conforming" in r for r in regs)
