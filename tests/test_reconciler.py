"""G-11 per-identity reconciler — pins + the V-gate.

V-gate method (chosen in R-G11 before this file): MONTE CARLO under
simulated discrepancy distributions, per the Builder Track's own naming
of the reconciler as an MC case. Seed and N fixed; every injected
discrepancy must surface as a typed verdict — a reconciler that misses
a planted discrepancy fails here, and the seed replays it exactly.
"""

import random

import pytest

from adaptive_apex.runtime.reconciler import (
    PerIdentityReconciler, MISSING_AT_VENUE, MISSING_LOCALLY,
    QTY_MISMATCH, MATCHED, UNIDENTIFIABLE, CASH_MISMATCH, CASH_MATCHED,
    CASH_UNOBSERVED)

SEED = 20260916
N = 300
SYMBOLS = [f"SYM{i}" for i in range(12)]


def test_swapped_symbols_at_equal_count_are_not_reconciled():
    """The exact lie the count-only reconciler accepts."""
    r = PerIdentityReconciler()
    out = r.reconcile_positions(
        venue=[{"symbol": "AAA", "quantity": 1.0}],
        local=[{"symbol": "BBB", "quantity": 1.0}])
    kinds = {v.kind for v in out}
    assert kinds == {MISSING_LOCALLY, MISSING_AT_VENUE}


def test_duplicate_lots_are_netted_before_comparing():
    r = PerIdentityReconciler()
    out = r.reconcile_positions(
        venue=[{"symbol": "AAA", "quantity": 0.6},
               {"symbol": "AAA", "quantity": 0.4}],
        local=[{"symbol": "AAA", "quantity": 1.0}])
    assert [v.kind for v in out] == [MATCHED]


def test_idless_order_is_unidentifiable_never_joined():
    r = PerIdentityReconciler()
    out = r.reconcile_orders(venue=[{"symbol": "AAA"}],
                             local=[{"order_id": "O1", "symbol": "AAA"}])
    kinds = sorted(v.kind for v in out)
    assert UNIDENTIFIABLE in kinds and MISSING_AT_VENUE in kinds


def test_unobserved_cash_is_not_matched():
    r = PerIdentityReconciler()
    assert r.reconcile_cash(None, 100.0).kind == CASH_UNOBSERVED


def test_negative_tolerance_refused():
    with pytest.raises(ValueError):
        PerIdentityReconciler(qty_tolerance=-1)


def test_vgate_monte_carlo_every_planted_discrepancy_surfaces():
    """N seeded trials: build a clean book, plant 0-3 typed
    discrepancies, assert the report's counts recover exactly what was
    planted. Worst case observed is reported in the assertion message
    on failure (seed + trial replays it)."""
    rng = random.Random(SEED)
    r = PerIdentityReconciler(qty_tolerance=1e-9, cash_tolerance=1e-9)
    for trial in range(N):
        syms = rng.sample(SYMBOLS, rng.randrange(1, 8))
        venue = [{"symbol": s, "quantity": round(rng.uniform(0.1, 5), 6)}
                 for s in syms]
        local = [dict(row) for row in venue]
        planted = {MISSING_AT_VENUE: 0, MISSING_LOCALLY: 0,
                   QTY_MISMATCH: 0}
        for _ in range(rng.randrange(0, 4)):
            kind = rng.choice(list(planted))
            if kind == MISSING_AT_VENUE and venue:
                venue.pop(rng.randrange(len(venue)))
                planted[kind] += 1
            elif kind == MISSING_LOCALLY and local:
                local.pop(rng.randrange(len(local)))
                planted[kind] += 1
            elif kind == QTY_MISMATCH and local:
                i = rng.randrange(len(local))
                sym = local[i]["symbol"]
                if any(v["symbol"] == sym for v in venue):
                    local[i]["quantity"] += 1.0
                    planted[kind] += 1
        # a row removed from one side can also have been qty-bumped on
        # the other — recompute expectations from the final books:
        vsyms = {v["symbol"] for v in venue}
        lsyms = {l["symbol"] for l in local}
        report = r.reconcile(venue_positions=venue,
                             local_positions=local,
                             venue_orders=[], local_orders=[],
                             venue_cash=100.0, ledger_cash=100.0)
        counts = report["counts"]
        assert counts.get(MISSING_AT_VENUE, 0) == len(lsyms - vsyms), \
            f"seed {SEED} trial {trial}"
        assert counts.get(MISSING_LOCALLY, 0) == len(vsyms - lsyms), \
            f"seed {SEED} trial {trial}"
        both = vsyms & lsyms
        vq = {v["symbol"]: v["quantity"] for v in venue}
        lq = {l["symbol"]: l["quantity"] for l in local}
        expect_qty = sum(1 for s in both
                         if abs(vq[s] - lq[s]) > 1e-9)
        assert counts.get(QTY_MISMATCH, 0) == expect_qty, \
            f"seed {SEED} trial {trial}"
        assert report["clean"] == (not (lsyms ^ vsyms) and expect_qty == 0)


def test_vgate_cash_leg_mc():
    rng = random.Random(SEED + 1)
    r = PerIdentityReconciler(cash_tolerance=0.01)
    for trial in range(N):
        cash = round(rng.uniform(0, 1000), 2)
        drift = rng.choice([0.0, 0.005, 0.5])
        v = r.reconcile_cash(cash, cash + drift)
        expect = CASH_MATCHED if drift <= 0.01 else CASH_MISMATCH
        assert v.kind == expect, f"seed {SEED + 1} trial {trial}"
