"""F247 / CL-1466: a claim that EXTENDS an active holding waits its turn too.

THE GAP. `fold_claims.decide` read reservations only for a claimant holding nothing (`if mine is None`) and
skipped every waiter whose key also held (`wk in st.active`), so between two extending holders the CL-930
FIFO queue did not exist. Live claims ledger rows 5577-5592 (2026-12-18): A14/F18, holding its build files,
waited on benchmark.py::module::FAULT_CLASS at 5577; A1/F341, holding its own, waited at 5588; A6 released at
5589; A1 was GRANTED at 5591 and A14 re-waited behind it at 5592.

The exemption was a deadlock guard. It is kept, made exact: a reservation is skipped only when its waiter
reaches the claimant through recorded waits (research/R-CL1466-extender-wait-order.md; PostgreSQL's lock
manager serves holders in arrival order and reorders only around a cycle).

Every test runs in a temp ledger; nothing reads the live claims ledger. Each RED plant has a GREEN twin.
"""
from __future__ import annotations

import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
if str(REPO) not in sys.path:
    sys.path.insert(0, str(REPO))

from adaptive_apex.governance import fold_claims as FCL  # noqa: E402

FC = "adaptive_apex/health/benchmark.py::FAULT_CLASS"


def _ledger(tmp_path):
    return str(tmp_path / "claims.jsonl")


def _incident(L):
    """Rows 5558-5589 in small: A6 holds the shared unit; A14 (holding its files) waits on it first, A1
    (holding its own) second; A6 releases."""
    FCL.claim(L, "A6", "F17", [FC], on="d")
    FCL.claim(L, "A14", "F18", ["a14.py"], on="d")
    FCL.claim(L, "A1", "F341", ["a1.py"], on="d")
    assert FCL.claim(L, "A14", "F18", [FC], on="d").verb == "wait"
    assert FCL.claim(L, "A1", "F341", [FC], on="d").verb == "wait"
    FCL.release(L, "A6", "F17", on="d")


def test_plant_the_later_extending_waiter_waits_behind_the_earlier_one(tmp_path):
    """RED on 79915398c: A1 polled first after the release and was GRANTED past A14."""
    L = _ledger(tmp_path)
    _incident(L)
    d = FCL.claim(L, "A1", "F341", [FC], on="d")
    assert d.verb == "wait", d
    assert ["A14", "F18"] in d.holders
    assert "reserved" in d.reason and "CL-1466" in d.reason


def test_order_the_earlier_extending_waiter_is_granted_then_the_later(tmp_path):
    """RED on 79915398c (A1's first poll was granted)."""
    L = _ledger(tmp_path)
    _incident(L)
    FCL.claim(L, "A1", "F341", [FC], on="d")                       # polls first: waits (the plant)
    d = FCL.claim(L, "A14", "F18", [FC], on="d")
    assert d.verb == "claim" and d.units == sorted(["a14.py", FC]), d
    FCL.release(L, "A14", "F18", on="d")
    d = FCL.claim(L, "A1", "F341", [FC], on="d")
    assert d.verb == "claim" and d.units == sorted(["a1.py", FC]), d


def test_plant_a_new_claimant_waits_behind_an_extending_waiter(tmp_path):
    """RED on 79915398c: a waiter that also held reserved nothing, so a newcomer took its unit."""
    L = _ledger(tmp_path)
    _incident(L)
    d = FCL.claim(L, "A9", "F99", [FC], on="d")
    assert d.verb == "wait", d
    assert ["A14", "F18"] in d.holders and ["A1", "F341"] in d.holders


def test_twin_an_extender_on_units_no_earlier_waiter_wants_is_granted(tmp_path):
    """Green on 79915398c and after: the reservation binds only overlapping units."""
    L = _ledger(tmp_path)
    _incident(L)
    FCL.claim(L, "A5", "F5", ["x.py"], on="d")
    d = FCL.claim(L, "A5", "F5", ["y.py"], on="d")
    assert d.verb == "claim" and d.units == ["x.py", "y.py"], d


def test_twin_the_deadlock_guard_a_waiter_on_the_extender_does_not_bind_it(tmp_path):
    """Green on 79915398c and after. The direct cycle (PostgreSQL's 'inserted ... just ahead of the first such waiter'): W waits on what E
    holds and also wants u; E extends to u and is granted, as before CL-1466."""
    L = _ledger(tmp_path)
    FCL.claim(L, "E", "CE", ["e.py"], on="d")
    assert FCL.claim(L, "W", "CW", ["e.py", "u.py"], on="d").verb == "wait"
    d = FCL.claim(L, "E", "CE", ["u.py"], on="d")
    assert d.verb == "claim", d


def test_plant_the_deadlock_guard_holds_through_a_chain(tmp_path):
    """RED on 79915398c (A was granted past B, so no chain formed). The TRANSITIVE cycle no blanket rule names: E waits on A; A waits behind B's reservation; B waits on
    C; C extends to a unit E wants. Honouring E's reservation would close E -> A -> B -> C -> E, so C is
    granted; every claim then completes in order."""
    L = _ledger(tmp_path)
    FCL.claim(L, "C", "CC", ["c.py"], on="d")
    FCL.claim(L, "A", "CA", ["a.py"], on="d")
    assert FCL.claim(L, "E", "CE", ["a.py", "v.py"], on="d").verb == "wait"    # E -> A (holder)
    assert FCL.claim(L, "B", "CB", ["c.py", "u.py"], on="d").verb == "wait"    # B -> C (holder)
    d = FCL.claim(L, "A", "CA", ["u.py"], on="d")                             # A -> B (reservation)
    assert d.verb == "wait" and ["B", "CB"] in d.holders, d
    d = FCL.claim(L, "C", "CC", ["v.py"], on="d")
    assert d.verb == "claim", d                                                # cycle: not bound by E
    FCL.release(L, "C", "CC", on="d")
    assert FCL.claim(L, "B", "CB", ["c.py", "u.py"], on="d").verb == "claim"
    FCL.release(L, "B", "CB", on="d")
    assert FCL.claim(L, "A", "CA", ["u.py"], on="d").verb == "claim"
    FCL.release(L, "A", "CA", on="d")
    assert FCL.claim(L, "E", "CE", ["a.py", "v.py"], on="d").verb == "claim"


def test_plant_without_the_chain_the_same_extender_waits(tmp_path):
    """RED on 79915398c (C was granted past E). The contrast to the chain test: E does not wait on A, so nothing reaches C and E's earlier wait binds C."""
    L = _ledger(tmp_path)
    FCL.claim(L, "C", "CC", ["c.py"], on="d")
    FCL.claim(L, "Z", "CZ", ["v.py"], on="d")
    assert FCL.claim(L, "E", "CE", ["v.py"], on="d").verb == "wait"           # E -> Z (holder)
    FCL.release(L, "Z", "CZ", on="d")
    d = FCL.claim(L, "C", "CC", ["v.py"], on="d")
    assert d.verb == "wait" and ["E", "CE"] in d.holders, d


def test_plant_the_commit_route_honours_an_extending_waiters_unheld_want(tmp_path):
    """RED on 79915398c: `reserved_by_waiting` skipped a waiter that also held, so an unclaimed commit of
    the unit A14 waits for was not refused."""
    L = _ledger(tmp_path)
    _incident(L)
    st = FCL.fold(FCL.load(L))
    out = FCL.reserved_by_waiting(st, "A9", "adaptive_apex/health/benchmark.py", {"FAULT_CLASS"})
    assert any("A14/F18" in r for r in out), out


def test_twin_the_commit_route_leaves_a_waiters_held_units_to_the_holding_check(tmp_path):
    """Green on 79915398c and after."""
    L = _ledger(tmp_path)
    _incident(L)
    st = FCL.fold(FCL.load(L))
    assert FCL.reserved_by_waiting(st, "A9", "a14.py", None) == []


def test_plant_a_waiting_holder_that_does_not_reach_the_claimant_is_waited_on_not_yielded_to(tmp_path):
    """RED on 79915398c (trial 2's half): any waiting holder in the way made the claimant YIELD, releasing
    its holdings, though waiting could close no cycle. H holds h and waits on Z; C holds c and wants h: C
    does not lie on H's wait, so C waits on H and keeps c (research/R-CL1466-extender-wait-order.md, trial 2:
    yields 2,062 to 155 on the gate's worlds)."""
    L = _ledger(tmp_path)
    FCL.claim(L, "Z", "CZ", ["z.py"], on="d")
    FCL.claim(L, "H", "CH", ["h.py"], on="d")
    assert FCL.claim(L, "H", "CH", ["z.py"], on="d").verb == "wait"           # H -> Z
    FCL.claim(L, "C", "CC", ["c.py"], on="d")
    d = FCL.claim(L, "C", "CC", ["h.py"], on="d")
    assert d.verb == "wait" and ["H", "CH"] in d.holders, d
    st = FCL.fold(FCL.load(L))
    assert st.active[("C", "CC")].units == {"c.py"}


def test_twin_a_waiting_holder_that_reaches_the_claimant_still_makes_it_yield(tmp_path):
    """Green on 79915398c and after: the real cycle (H waits on C; C wants what H holds) still yields."""
    L = _ledger(tmp_path)
    FCL.claim(L, "C", "CC", ["c.py"], on="d")
    FCL.claim(L, "H", "CH", ["h.py"], on="d")
    assert FCL.claim(L, "H", "CH", ["c.py"], on="d").verb == "wait"           # H -> C
    assert FCL.claim(L, "C", "CC", ["h.py"], on="d").verb == "yield"
