"""I15 HC-SIGNALS-AND-PAGE — the constraint from the funnel (R-14), the
rotation a named SKIP (R-13), the signals fed from the night, the crew
page from tonight's receipts with the open orders.
"""

from __future__ import annotations

import ast
import re
from pathlib import Path

from adaptive_apex.health.funnel_constraint import QUESTION_ID, funnel_constraint_receipt

REPO = Path(__file__).resolve().parents[1]


def _funnel(**over):
    base = {"state": "FLOWING", "window_days": 7, "judged_in_window": 481,
            "failing_doors": [("sample_sufficiency", 442), ("kc3_fragility", 390)],
            "cells_tail": 3000,
            "top_outcomes": [("gate: # bars < # (#h floor)", 1268), ("no data", 558)]}
    base.update(over)
    return base


def test_the_constraint_is_the_door_killing_most_cells_in_the_funnels_unit():
    r = funnel_constraint_receipt("2026-10-03", funnel=_funnel())
    assert r.outcome == "GREEN" and r.question_id == QUESTION_ID
    assert "door sample_sufficiency — 442 of 481 judged cells in the 7-day window" in r.detail
    assert "ended 1268 of the last 3000 cells" in r.detail
    assert "days lost UNMEASURED" in r.detail and "unit: cells" in r.detail


def test_an_unreadable_or_empty_funnel_is_unmeasured_never_a_zero():
    assert funnel_constraint_receipt("2026-10-03", funnel=None, root="/nonexistent").outcome == "SKIPPED"
    r = funnel_constraint_receipt("2026-10-03", funnel=_funnel(failing_doors=[], top_outcomes=[]))
    assert r.outcome == "SKIPPED" and "nothing was killed" in r.detail
    assert "0 days" not in r.detail


def test_the_nightly_wires_the_four_surfaces_as_ruled():
    src = (REPO / "scripts" / "run_health_checker.py").read_text(encoding="utf-8")
    tree = ast.parse(src)
    calls = [n for n in ast.walk(tree) if isinstance(n, ast.Call)]
    names = [getattr(n.func, "id", "") for n in calls]
    assert names.count("funnel_constraint_receipt") == 1 and "constraint_receipt" not in names
    # R-13: the rotation receipt is never built with a constant GREEN
    rot = [n for n in calls if getattr(n.func, "id", "") == "CheckReceipt"
           and any(k.arg == "question_id" and getattr(k.value, "value", "") == "H29.rotation"
                   for k in n.keywords)]
    assert len(rot) == 1
    outcome = [k.value for k in rot[0].keywords if k.arg == "outcome"][0]
    assert isinstance(outcome, ast.Constant) and outcome.value == "SKIPPED"
    # the crew page is rendered from tonight's receipts and the open orders
    page = [n for n in calls if getattr(n.func, "id", "") == "render_crew_page"][0]
    assert ast.unparse(page.args[0]) == "_tonight" and ast.unparse(page.args[1]) == "_open"


def test_the_signals_are_fed_from_the_night_not_constants():
    src = (REPO / "adaptive_apex" / "health" / "full_assurance.py").read_text(encoding="utf-8")
    tree = ast.parse(src)
    sig = [n for n in ast.walk(tree) if isinstance(n, ast.Call)
           and getattr(n.func, "id", "") == "compute_signals"][0]
    consts = [k.arg for k in sig.keywords if isinstance(k.value, ast.Constant)
              or (isinstance(k.value, ast.List) and not k.value.elts)]
    assert consts == [], f"constant inputs to compute_signals: {consts}"
    assert re.search(r"status.*==\s*\"missing\"", src)
