"""F321 / CL-1433 (PROVISIONAL R-CL1433-1): C-O10's diversification factor and
C-O9's measured latency reach the attention index.

Plants (RED on HEAD a80f5c9f..293ae7ff, before the build):
  a  run_prospecting's PatchEvidence call passes `diversification=` and a
     `factor_basis` carrying both producers' bases (read by AST).
  b  a patch basket that co-moves with the book in the tail scores
     diversification = the slot score's D of g4's rho, strictly below 1.
  c  the index multiplies by a measured diversification and writes the
     producer's basis beside it.
Twins (GREEN, same path, healthy):
  b' a basket independent of the book in the tail reads UNMEASURED (None),
     never 1.0 and never 0.0 (R4 clause (c), R-CL-25).
  c' no factor_basis, no diversification: the index basis is unchanged in
     kind (the prior and its consequence named).
Plus: the D form is the scheduler's own; the latency fold excludes a spawn
after its pass and says the half-life is unmeasured.
"""
from __future__ import annotations

import ast
import random
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parents[1]


def _dates(n):
    from datetime import date, timedelta
    d0 = date(2010, 1, 1)
    return [(d0 + timedelta(days=i)).isoformat() for i in range(n)]


def _world(seed, *, coupled, n=3000):
    """A book of two members and a three-member patch. `coupled`: the patch
    loads on the book's common shock; else it is independent of it."""
    rnd = random.Random(seed)
    dates = _dates(n + 1)
    m = [rnd.gauss(0, 1) for _ in range(n)]
    book = []
    for k in range(2):
        r = {dates[i + 1]: 0.8 * m[i] + 0.6 * rnd.gauss(0, 1) for i in range(n)}
        book.append((f"B{k}", r, 1.0))
    members = {}
    for j in range(3):
        px, rows = 100.0, [(dates[0], 100.0)]
        for i in range(n):
            shock = (0.9 * m[i] if coupled else 0.0) + 0.5 * rnd.gauss(0, 1)
            px *= pow(2.718281828459045, 0.01 * shock)
            rows.append((dates[i + 1], px))
        members[f"P{j}"] = rows
    return book, members


def _call_kwargs():
    tree = ast.parse((REPO / "scripts" / "run_prospecting.py")
                     .read_text(encoding="utf-8"))
    for node in ast.walk(tree):
        if (isinstance(node, ast.Call) and getattr(node.func, "id", "")
                == "PatchEvidence"):
            return {k.arg: ast.unparse(k.value) for k in node.keywords}
    raise AssertionError("no PatchEvidence(...) call in run_prospecting")


def test_plant_a_run_prospecting_passes_diversification_and_factor_basis():
    kw = _call_kwargs()
    assert "diversification" in kw, "C-O10 never reaches the index"
    assert "factor_basis" in kw
    assert "diversification" in kw["factor_basis"]
    assert "life_remaining" in kw["factor_basis"]
    # C-O9 stays on its prior: no life_remaining factor is fabricated.
    assert "life_remaining" not in kw


def test_plant_b_coupled_basket_scores_the_slot_scores_d_of_g4_rho():
    from adaptive_apex.prospecting.diversification import (
        basket_returns, d_of, patch_diversification)
    from adaptive_apex.research.judge import g4_correlation_to_book
    book, members = _world(1433, coupled=True)
    basket = basket_returns(members)
    got = patch_diversification("x/y/z", basket, held_book=book)
    g4 = g4_correlation_to_book(basket, held_book=book)
    assert got.rho == g4.correlation_to_book
    assert got.value == d_of(g4.correlation_to_book)
    assert got.value < 0.9
    assert got.measured_pairs == 2 and got.book_size == 2
    assert "C-O10" in got.basis and "2/2" in got.basis


def test_twin_b_independent_basket_is_unmeasured_not_one_not_zero():
    from adaptive_apex.prospecting.diversification import (
        basket_returns, patch_diversification)
    book, members = _world(1433, coupled=False)
    got = patch_diversification("x/y/z", basket_returns(members),
                                held_book=book)
    assert got.value is None
    assert "UNMEASURED" in got.basis and "C-O10 unenforced" in got.basis


def test_empty_book_and_empty_basket_are_unmeasured():
    from adaptive_apex.prospecting.diversification import (
        basket_returns, patch_diversification)
    _book, members = _world(7, coupled=True, n=200)
    assert patch_diversification("p", basket_returns(members),
                                 held_book=()).value is None
    assert patch_diversification("p", {}, held_book=_book).value is None


def test_d_is_the_scheduler_slot_scores_own_form():
    from adaptive_apex.prospecting.diversification import d_of
    from adaptive_apex.testing.scheduler import Candidate
    for rho in (-0.3, 0.0, 0.25, 0.7, 1.0, 1.4):
        c = Candidate("s", "c", edge=1.0, regime_weight=1.0,
                      downside_rho=rho, footprint=1.0)
        assert c.score() == pytest.approx(d_of(rho), abs=1e-15)


def _ev(**kw):
    from adaptive_apex.prospecting.attention_index import PatchEvidence
    base = dict(patch_id="p", looks=4, finds=2.0, spend=4.0,
                trials_in_cluster=0)
    base.update(kw)
    return PatchEvidence(**base)


def test_plant_c_index_multiplies_by_measured_diversification_with_basis():
    from adaptive_apex.prospecting.attention_index import attention_index
    full = attention_index(_ev(), pool_yield_per_cost=0.5, window_looks=10)
    half = attention_index(
        _ev(diversification=0.5,
            factor_basis=(("diversification", "planted basis D-0.5"),)),
        pool_yield_per_cost=0.5, window_looks=10)
    bonus = min(1.0, 0.5 * (__import__("math").log(10) / 4) ** 0.5)
    assert half.value - bonus == pytest.approx((full.value - bonus) * 0.5)
    assert "diversification: planted basis D-0.5" in half.basis
    assert "C-O10 unenforced" not in half.basis


def test_twin_c_no_factor_basis_keeps_the_prior_and_its_consequence():
    from adaptive_apex.prospecting.attention_index import attention_index
    v = attention_index(_ev(), pool_yield_per_cost=0.5, window_looks=10)
    assert "diversification=1.0 neutral prior" in v.basis
    assert "C-O10 unenforced" in v.basis


def test_c_o8_exact_zero_keeps_the_factor_bases():
    from adaptive_apex.prospecting.attention_index import attention_index
    v = attention_index(
        _ev(long_leg_share=0.0,
            factor_basis=(("life_remaining", "planted L"),)),
        pool_yield_per_cost=0.5, window_looks=10)
    assert v.value == 0.0 and "life_remaining: planted L" in v.basis


def test_creation_latency_median_exclusions_and_unmeasured_half_life():
    from adaptive_apex.prospecting.life_remaining import (
        H_UNMEASURED, creation_latency, life_basis)
    pool = [
        {"event": "REGISTERED", "strategy_id": "A", "date": "2019-01-01",
         "registered_on": "2026-09-01"},
        {"event": "REGISTERED", "strategy_id": "B", "date": "2019-01-01",
         "registered_on": "2026-09-05 10:00"},
        {"event": "REGISTERED", "strategy_id": "C", "registered_on": "2026-10-01"},
        {"event": "RESOLVED", "strategy_id": "A", "registered_on": "2026-08-01"},
        # a bar-dated row with no registered_on (CL-1415): never a spawn day
        {"event": "REGISTERED", "strategy_id": "D", "date": "2026-09-19"},
    ]
    reg = [
        {"strategy_id": "A", "instrument": "X.US", "verified_on": "2026-09-11"},
        {"strategy_id": "B", "instrument": "Y.US", "verified_on": "2026-09-06"},
        # spawn AFTER pass (a bar-dated or misjoined row, CL-1415): excluded
        {"strategy_id": "C", "instrument": "X.US", "verified_on": "2026-09-20"},
        {"strategy_id": "D", "instrument": "X.US", "verified_on": "2026-09-20"},
    ]
    lat = creation_latency(pool, reg, lambda i: "p" if i in ("X.US", "Y.US")
                           else None)
    assert lat["p"] == (5.5, 2, 2)
    text = life_basis("p", lat)
    assert "median 5.5 day(s)" in text and "(2 excluded)" in text
    assert H_UNMEASURED in text
    assert "no admitted strategy" in life_basis("q", lat)
