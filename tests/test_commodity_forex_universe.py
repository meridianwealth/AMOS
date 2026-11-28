"""Commodities + forex enter the fabric (addendum 228).

Membership single-sourced from the operator's hand universe file
(ratified at addenda 136-137); the gate honors hand-ruled PASSes and
stays fail-closed for everything else. The builder reads only what the
runner threads in — never a file (the H40 lesson).
"""

from __future__ import annotations

from adaptive_apex.prospecting.emission import build_universe_v1
from adaptive_apex.prospecting.screening_gate import (
    APPROVED, PENDING, ScreenOnTouchGate, ScreeningBuckets,
    hand_ruled_screener)


HAND = {
    "commodities": [
        {"symbol": "XAUUSD.FOREX", "screening": "PASS-physical-route"},
        {"symbol": "GLD.US", "screening": "PASS-physical"},
    ],
    "forex": [
        {"symbol": "EURUSD.FOREX",
         "screening": "PASS-ratified-spot-conditions"},
    ],
}


def test_hand_classes_enter_the_graph_with_their_own_patches():
    u = build_universe_v1(version="t", taken_on="2026-09-09",
                          hand_universe=HAND)
    by_inst = {n.instrument: n for n in u.all_nodes}
    gold = by_inst["XAUUSD.FOREX"]
    assert gold.asset_class == "commodity"
    assert gold.patch_id == "commodity/global/spot-metals"
    assert by_inst["GLD.US"].patch_id == "commodity/global/physical-etf"
    assert by_inst["EURUSD.FOREX"].patch_id == "forex/global/majors"
    # Research symbols resolve to the cache naming the provider uses.
    assert gold.catalogue["research_symbol"] == "XAUUSD.FOREX"


def test_without_hand_universe_the_graph_is_unchanged():
    base = build_universe_v1(version="t", taken_on="2026-09-09")
    classes = {n.asset_class for n in base.all_nodes}
    assert classes == {"crypto", "equity"}


def test_hand_ruled_screener_approves_pass_and_fails_closed():
    notes = {"XAUUSD.FOREX": "PASS-physical-route",
             "WEIRD.FOREX": "under review"}
    screen = hand_ruled_screener(notes, pass_valid_until="2026-12-31")
    ok = screen("XAUUSD.FOREX", "ibkr", "2026-09-09")
    assert ok.bucket == APPROVED
    assert "addenda 136-137" in ok.basis
    assert ok.valid_until == "2026-12-31"
    for sym in ("WEIRD.FOREX", "NEVER-RULED.US"):
        v = screen(sym, "ibkr", "2026-09-09")
        assert v.bucket == PENDING
        assert "fail-closed" in v.basis


def test_gate_routes_commodity_class_through_the_hand_screener():
    gate = ScreenOnTouchGate(ScreeningBuckets(), {
        "commodity": hand_ruled_screener(
            {"GLD.US": "PASS-physical"}, pass_valid_until="2026-12-31")})
    v = gate.route("GLD.US", "ibkr", "commodity", on="2026-09-09")
    assert v.bucket == APPROVED
    # Unregistered class stays the existing fail-closed PENDING path.
    v2 = gate.route("OIL.US", "ibkr", "energy-futures", on="2026-09-09")
    assert v2.bucket == PENDING
    assert "no screener registered" in v2.basis
