"""F101 / CL-1183 wiring (R-CL1183-1, PROVISIONAL; research/R-CL1183-book-es-budget.md): the T2 runner computes
the book-level ES budget on the paper book once, hands it to every budget, and feeds the book ladder's ES arm.

RED plants (each failed on HEAD 93d7e6e9):
* `budget_estimator.paper_book_es` builds the paper book from the sizer's own paths, says why a zero is a zero,
  and leaves out a path with an unmarked rescale (S-BG-7900's x1001 step);
* `scripts/t2_live_run.py` main passes the book budget to `_budget_for`, `_budget_for` passes it to
  `estimate_budget`, and main passes `es_used_fraction` to `book_tier` (it read a constant 0.0).
GREEN twin (same computation, healthy): `dynamic_envelope.es_budget_fraction` on a calm 150-day book is above 0,
on HEAD and after, so the paper book can fund once it is long enough. A second twin (the rescale cut's
break-test) holds a genuine -50% day IN the paper book; it runs on the build only, the function being new.
"""
from __future__ import annotations

import ast
import pathlib
import random

from adaptive_apex.testing.dynamic_envelope import es_budget_fraction

REPO = pathlib.Path(__file__).resolve().parent.parent


def _rows(sid, closes, start="2026-01-01"):
    """T1 state rows for one breakout-free held leg: one snapshot per bar with its equity."""
    import datetime as dt
    d0 = dt.date.fromisoformat(start)
    out = []
    for i, e in enumerate(closes):
        d = str(d0 + dt.timedelta(days=i))
        out.append({"strategy_id": sid, "equity": e, "last_date": d, "held": False, "hold_px": None,
                    "pending": None, "trades_this_step": 0, "bars_this_step": 1, "bar_equity": [[d, e]]})
    return out


def test_cl1183_plant_paper_book_es_names_a_short_book_and_leaves_out_an_unmarked_step():
    from adaptive_apex.testing.budget_estimator import paper_book_es
    rng = random.Random(1183)
    eq, path = 1.0, []
    for _ in range(40):
        eq *= 1 + rng.gauss(0.001, 0.01)
        path.append(eq)
    bad = [1.0, 1.0, 1000.0, 1000.0] + [1000.0] * 36
    rows = _rows("S-A", path) + _rows("S-B", bad)
    frac, basis = paper_book_es(rows, [], ["S-A", "S-B"], judge_day="2026-03-01")
    assert frac == 0.0
    assert "below the 30-observation floor" in basis or "path_risk needs 100 periods" in basis
    assert "S-B" in basis and "unmarked step" in basis
    assert "PROXY" in basis


def _calls(fn_src, name):
    tree = ast.parse(fn_src)
    return [n for n in ast.walk(tree) if isinstance(n, ast.Call)
            and getattr(n.func, "id", getattr(n.func, "attr", None)) == name]


def _function_source(name):
    src = (REPO / "scripts" / "t2_live_run.py").read_text(encoding="utf-8")
    tree = ast.parse(src)
    fn = next(n for n in tree.body if isinstance(n, ast.FunctionDef) and n.name == name)
    return ast.get_source_segment(src, fn)


def test_cl1183_plant_main_hands_the_book_budget_to_every_budget_and_the_ladder():
    main = _function_source("main")
    budget_calls = _calls(main, "_budget_for")
    assert budget_calls and all(any(k.arg == "book_es" for k in c.keywords) for c in budget_calls)
    tier_calls = _calls(main, "book_tier")
    assert tier_calls and all(any(k.arg == "es_used_fraction" for k in c.keywords) for c in tier_calls)
    assert _calls(main, "paper_book_es")


def test_cl1183_plant_budget_for_passes_the_book_budget_to_the_estimator():
    bf = _function_source("_budget_for")
    est = _calls(bf, "estimate_budget")
    assert est and all({"book_es_fraction", "book_es_basis"} <= {k.arg for k in c.keywords} for c in est)


def test_cl1183_twin_a_calm_long_book_funds():
    rng = random.Random(20261211)
    book = [rng.gauss(0.001, 0.005) for _ in range(150)]
    assert es_budget_fraction(book) > 0.0


def test_cl1183_twin_a_genuine_large_loss_stays_in_the_paper_book():
    """Break-test of the rescale cut (R-CL1183-1): a real -50% day is a tail loss the book must carry, so it
    is NOT left out; only an order-of-magnitude rescale is."""
    from adaptive_apex.testing.budget_estimator import paper_book_es
    crash = [1.0, 1.0, 0.5, 0.5] + [0.5] * 36
    frac, basis = paper_book_es(_rows("S-C", crash), [], ["S-C"], judge_day="2026-03-01")
    assert "left out" not in basis
    assert "mean of 1 budgeted" in basis
