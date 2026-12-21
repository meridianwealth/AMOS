"""F283 / CL-1443 — P-R40's stamp-class weights get a reader (R-CL1443-1, O2r,
built PROVISIONAL; four-step note research/R-CL1443-1-stamp-weight-reader.md,
adopted at dee0d14d section 17).

The step (`boundary_learning`) writes a weight per stamp class to
`data/prospecting/stamp_weights.json`; before this build nothing read it, so the
learning loop's output went nowhere. O2r: `creation_feedback.prior_order` takes
the weights (`class_weights`, read whole by its one caller in
`scripts/loop_background.py` through `read_class_weights`) and multiplies each
STAMPED cell's R-CL-30 try-weight by its class's weight. Stable, descending,
never a filter. An absent class reads 1.0; an unstamped cell is never weighted
(the shadow slice stays outside the weight's reach); `class_weights=None` is the
shipped order exactly.

PLANTS fail on the pre-build code (no `class_weights` keyword, no loader, no
caller wiring) and pass after; TWINS walk the same path healthy and pass on
both where the pre-build code can run them.

World chosen a priori (R1): two listings with the same R-CL-30 label, so their
base try-weights tie and only the class weight can order them; 0.9 is inside the
step's own measured range 0.7-1.3 (note section 8 item 3).
"""

from __future__ import annotations

import ast
import json
from pathlib import Path

from adaptive_apex.prospecting import vindication_arms as va
from adaptive_apex.research import creation_feedback as cf

ROOT = Path(__file__).resolve().parents[1]


def _stamps(label="SUITABLE", liq="tier1", spread="tight"):
    return {"timeframe_labels": {"1d": {"label": label}},
            "liquidity_tier": liq, "spread_tier": spread}


def _rows():
    return [{"instrument": "AAA.US", "venue": "ibkr",
             "stamps": _stamps(liq="tier3")},
            {"instrument": "BBB.US", "venue": "ibkr",
             "stamps": _stamps(liq="tier1")}]


def _cells():
    # arrival order puts the tier3 listing first
    return [{"symbol": "AAA.US"}, {"symbol": "BBB.US"}]


def _w(**by_class):
    return {k: {"weight": v, "initial": 1.0, "phases_below_shadow": 0}
            for k, v in by_class.items()}


T3 = va.stamp_class(_stamps(liq="tier3"))
T1 = va.stamp_class(_stamps(liq="tier1"))


# ------------------------------------------------------------------ plants

def test_plant_demoted_class_sorts_behind_its_sibling():
    ordered, _, _ = cf.prior_order(_cells(), _rows(),
                                   class_weights=_w(**{T3: 0.9, T1: 1.0}))
    assert [c["symbol"] for c in ordered] == ["BBB.US", "AAA.US"]


def test_plant_never_a_filter_even_far_below_the_range():
    ordered, _, _ = cf.prior_order(_cells(), _rows(),
                                   class_weights=_w(**{T3: 0.01}))
    assert sorted(c["symbol"] for c in ordered) == ["AAA.US", "BBB.US"]
    assert [c["symbol"] for c in ordered] == ["BBB.US", "AAA.US"]


def test_plant_absent_class_reads_its_initial_one():
    # T1 has no weight on record: it reads 1.0, so it outranks a 0.9 class
    ordered, _, _ = cf.prior_order(_cells(), _rows(),
                                   class_weights=_w(**{T3: 0.9}))
    assert [c["symbol"] for c in ordered] == ["BBB.US", "AAA.US"]


def test_plant_unstamped_cell_is_never_weighted():
    # the shadow slice is not a table row: a weight keyed to the class an
    # unstamped cell would compute ("?|?") must not reach it
    rows = [{"instrument": "BBB.US", "venue": "ibkr",
             "stamps": _stamps(label="UNMEASURED")}]
    cells = [{"symbol": "ZZZ.US"}, {"symbol": "BBB.US"}]
    ordered, _, _ = cf.prior_order(
        cells, rows, class_weights=_w(**{va.stamp_class(None): 0.01}))
    assert [c["symbol"] for c in ordered] == ["ZZZ.US", "BBB.US"]


def test_plant_labels_log_the_weighting_per_class():
    _, _, labels = cf.prior_order(_cells(), _rows(),
                                  class_weights=_w(**{T3: 0.9}))
    assert labels.get(f"class {T3} x0.90") == 1
    assert labels.get(f"class {T1} x1.00 (no weight on record)") == 1


def test_plant_loader_reads_the_store_whole(tmp_path):
    p = tmp_path / "stamp_weights.json"
    p.write_text(json.dumps({"stepped_on": "2026-12-20", "report": {},
                             "weights": _w(**{T3: 0.9})}), encoding="utf-8")
    weights, why = cf.read_class_weights(p)
    assert weights == _w(**{T3: 0.9})
    assert "1 class" in why


def test_plant_loader_absent_or_unreadable_reads_all_one(tmp_path):
    w, why = cf.read_class_weights(tmp_path / "missing.json")
    assert w == {} and "absent" in why
    bad = tmp_path / "bad.json"
    bad.write_text("{not json", encoding="utf-8")
    w, why = cf.read_class_weights(bad)
    assert w == {} and "unreadable" in why
    odd = tmp_path / "odd.json"
    odd.write_text(json.dumps({"weights": [1, 2]}), encoding="utf-8")
    w, why = cf.read_class_weights(odd)
    assert w == {} and "unreadable" in why


def test_plant_the_spawner_passes_the_weights():
    """The one caller passes `class_weights`, read by `read_class_weights`:
    a reader nobody calls is CL-1443's defect again."""
    tree = ast.parse((ROOT / "scripts" / "loop_background.py")
                     .read_text(encoding="utf-8"))
    calls = [n for n in ast.walk(tree) if isinstance(n, ast.Call)
             and isinstance(n.func, ast.Attribute)]
    po = [c for c in calls if c.func.attr == "prior_order"]
    assert po and all(any(k.arg == "class_weights" for k in c.keywords)
                      for c in po)
    assert any(c.func.attr == "read_class_weights" for c in calls)


# ------------------------------------------------------------------ twins

def test_twin_no_weights_is_the_shipped_order():
    base = cf.prior_order(_cells(), _rows())
    ordered, moved, labels = base
    assert [c["symbol"] for c in ordered] == ["AAA.US", "BBB.US"]
    assert moved == 2
    assert not any(k.startswith("class ") for k in labels)


def test_twin_none_weights_equals_no_argument():
    assert (cf.prior_order(_cells(), _rows(), class_weights=None)
            == cf.prior_order(_cells(), _rows()))


def test_twin_all_one_weights_keep_the_shipped_order():
    ordered, moved, _ = cf.prior_order(_cells(), _rows(),
                                       class_weights=_w(**{T3: 1.0, T1: 1.0}))
    assert [c["symbol"] for c in ordered] == ["AAA.US", "BBB.US"]
    assert moved == 2


def test_twin_empty_weights_keep_the_shipped_order():
    ordered, _, _ = cf.prior_order(_cells(), _rows(), class_weights={})
    assert [c["symbol"] for c in ordered] == ["AAA.US", "BBB.US"]
