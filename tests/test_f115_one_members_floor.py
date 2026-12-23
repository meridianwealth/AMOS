"""F115 / CL-401, re-close by session A12 (2026-12-23): one owner of the basket members floor.

`basket_hold.MIN_MEMBERS` says of itself *"The stage's existing MIN_BUCKET_MEMBERS
... not a new number: premium_stage imports it from here."* At 18692d3f the stage
carried its own literal (`MIN_BUCKET_MEMBERS = 3`), so the floor the stage
NOMINATES with and the floor T1 RETIRES a paper basket with
(`scripts/t1_paper_run.py`, `_bh.MIN_MEMBERS`) were two numbers that only
happened to agree. Break test F115-BASKET-PAPER-ROUTE#1 found it.
"""
from __future__ import annotations

import ast
from pathlib import Path

from adaptive_apex.research import basket_hold, premium_stage

ROOT = Path(__file__).resolve().parents[1]


def _floor_assign():
    tree = ast.parse((ROOT / "adaptive_apex/research/premium_stage.py")
                     .read_text(encoding="utf-8"))
    hits = [n for n in tree.body if isinstance(n, ast.Assign)
            and any(isinstance(t, ast.Name) and t.id == "MIN_BUCKET_MEMBERS"
                    for t in n.targets)]
    assert len(hits) == 1, "premium_stage must assign MIN_BUCKET_MEMBERS exactly once"
    return hits[0].value


def test_plant_the_stage_floor_is_read_from_basket_hold_not_restated():
    """RED on 18692d3f: the stage restated the floor as the literal 3."""
    value = _floor_assign()
    assert not isinstance(value, ast.Constant), (
        "premium_stage.MIN_BUCKET_MEMBERS is a literal: a second owner of the floor")
    assert (isinstance(value, ast.Attribute) and value.attr == "MIN_MEMBERS"
            and isinstance(value.value, ast.Name) and value.value.id == "bh"), ast.dump(value)


def test_twin_the_floor_is_three_in_both_places():
    """GREEN before and after: the number does not move (R-CL401-1, addendum 1588)."""
    assert premium_stage.MIN_BUCKET_MEMBERS == basket_hold.MIN_MEMBERS == 3
