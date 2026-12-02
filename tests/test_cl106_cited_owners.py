"""F25 / CL-106 and CL-918 (session A1, 2026-12-02): each figure's comment cites the record that carries it.

CL-106 (R-CL106-1, PROVISIONAL; research/R-CL106-1-cited-owners-ask.md, gate scripts/mc_cl106_cited_owners_r2.py
GREEN): seven constants cited owners that do not carry their figures, and one ruling id (R-EST-9) named two
rulings. CL-918 (R-CL918-1 option (a), RULED, ledger note 6d451fde): R-COV-12's text is the ledger's
formulation, and EVT-013's 0.10 stays PROPOSED.

The plants fail on the code before the build (the detector read 7 UNBACKED and 1 misnamed there); the twin
shows the same path still alarms on the class.
"""
from __future__ import annotations

import os

import pytest
import yaml

from adaptive_apex.governance import ruling_register as rr
from adaptive_apex.health import cited_values as cv

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

SITES = [
    ("adaptive_apex/health/checkers/double_loop.py", "AMBIGUITY_FLOOR"),
    ("adaptive_apex/health/closure_chain.py", "CHART_WINDOW_DAYS"),
    ("adaptive_apex/health/gap_escalation.py", "WINDOW_DAYS"),
    ("adaptive_apex/research/design_sims/tablesim.py", "MOVER_RATE"),
    ("adaptive_apex/research/deflated_sharpe.py", "MINTRL_CONFIDENCE"),
    ("adaptive_apex/research/drawdown_limit.py", "DRAWDOWN_CONFIDENCE"),
    ("scripts/mc_cl199_forward_stopout.py", "SIZE_MAX"),
]


@pytest.fixture(scope="module")
def owners():
    master = yaml.safe_load(open(os.path.join(REPO, cv.MASTER), encoding="utf-8"))
    ledger = open(os.path.join(REPO, "MILESTONE_LEDGER.md"), encoding="utf-8", errors="replace").read()
    return cv.Owners({r.ruling_id: r.text for r in rr.RULINGS}, master, cv.DEFAULT_VAULT, ledger,
                     conditional=[r.ruling_id for r in rr.RULINGS if r.trigger_condition])


def _src(rel):
    return open(os.path.join(REPO, rel), encoding="utf-8", errors="replace").read()


@pytest.mark.parametrize("rel,name", SITES)
def test_plant_no_constant_cites_an_owner_that_does_not_carry_it(rel, name, owners):
    bad = [p for p in cv.pairs_in(rel, _src(rel), owners) if p.name == name and p.state == "UNBACKED"]
    assert bad == [], f"{rel} {name} still claims an owner that does not state it: {bad}"


def test_plant_the_haircut_has_its_own_id_and_no_title_collides():
    reg = {r.ruling_id: r for r in rr.RULINGS}
    h = reg["R-EST-16"]
    assert h.ratified_on == "2026-08-25" and h.text_provenance == "LEDGER_FORMULATION"
    assert "0.5" in h.text and "haircut" in h.basis.lower() and "R-EST-9" in h.basis
    assert "statsmodels" in reg["R-EST-9"].text           # the first holder keeps its id
    register = {r.ruling_id: (r.text + " " + r.basis).lower() for r in rr.RULINGS}
    rel = "adaptive_apex/runtime/regime_forecast.py"
    assert cv.misnamed_in(rel, _src(rel), register) == []


def test_plant_r_cov_12_is_a_ledger_formulation_that_mentions_not_sets_the_criterion():
    r = {x.ruling_id: x for x in rr.RULINGS}["R-COV-12"]
    assert r.text_provenance == "LEDGER_FORMULATION"
    assert "6d451fde" in r.basis and "PROPOSED" in r.basis


def test_twin_the_same_path_still_alarms_on_a_false_owner_claim(owners):
    rel = "adaptive_apex/research/deflated_sharpe.py"
    src = _src(rel).replace("MINTRL_CONFIDENCE = 0.95",
                            "#: R-CL-16's level, reused: 0.95.\nMINTRL_CONFIDENCE = 0.95", 1)
    assert any(p.name == "MINTRL_CONFIDENCE" and p.state == "UNBACKED" for p in cv.pairs_in(rel, src, owners))
