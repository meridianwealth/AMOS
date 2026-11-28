"""F156 / CL-652 — a screening approval names the ruling that actually
covers it.

THE FAULT: the prospecting tick screened forex and commodities with
``hand_ruled_screener`` over the MERGED notes (hand file + discovered
file), and that screener stamped every PASS with "hand-ruled screening
(addenda 136-137, ratified)". Addenda 136-137 named twenty-three of the
instruments it approves; 51 discovered crosses, 4 watchlist metals and the
25 hand-file instruments admitted at addendum 230 read as ratified by a
ruling that never named them. research/R-CL652-screen-basis.md.

The plant (`test_plant_*`) fails on the commit before this fold; its twin
(`test_twin_*`) passes on both sides.
"""

from __future__ import annotations

import pathlib
import re

import pytest

from adaptive_apex.prospecting.screening_gate import (
    APPROVED, PENDING, REJECTED_PERMANENT, ScreenVerdict, ScreeningBuckets,
    hand_ruled_screener)


def _ratified():
    from adaptive_apex.prospecting.screening_gate import RATIFIED_136_137
    return RATIFIED_136_137

REPO = pathlib.Path(__file__).resolve().parents[1]
RATIFIED_PREFIX = "hand-ruled screening (addenda 136-137, ratified)"
VU = "2026-12-31"


# ------------------------------------------------------------ plant / twin

def test_plant_an_instrument_no_ruling_named_is_not_called_ratified():
    """RED before the fold: AUDCHF.FOREX entered by catalogue discovery
    (addendum 231); no ratification names it, yet its basis said so."""
    screen = hand_ruled_screener(
        {"AUDCHF.FOREX": "PASS-ratified-spot-conditions"},
        pass_valid_until=VU)
    v = screen("AUDCHF.FOREX", "ibkr", "2026-11-11")
    assert v.bucket == APPROVED            # the approval itself is ruled (229)
    assert "addenda 136-137, ratified" not in v.basis
    assert "addendum 229" in v.basis


def test_twin_a_ratified_pair_keeps_its_ratified_basis_verbatim():
    screen = hand_ruled_screener(
        {"EURUSD.FOREX": "PASS-ratified-spot-conditions"},
        pass_valid_until=VU)
    v = screen("EURUSD.FOREX", "ibkr", "2026-11-11")
    assert v.bucket == APPROVED
    assert v.basis == (RATIFIED_PREFIX + ": PASS-ratified-spot-conditions")


# ------------------------------------------------------- the three routes

def test_a_discovered_entry_names_discovery_and_its_own_note():
    from adaptive_apex.prospecting.screening_gate import universe_screener
    hand = {"forex": [{"symbol": "EURUSD.FOREX",
                       "screening": "PASS-ratified-spot-conditions"}]}
    disc = {"forex": [{"symbol": "AUDCHF.FOREX",
                       "screening": "PASS-ratified-spot-conditions",
                       "note": "catalogue discovery 231 under delegated "
                               "admission 229; ruled currency set"}],
            "commodities": [{"symbol": "IAU.US", "screening": "PASS-physical",
                             "note": "iShares Gold Trust (issuer docs)"}]}
    screen = universe_screener(hand, disc, pass_valid_until=VU)
    for sym, piece in (("AUDCHF.FOREX", "ruled currency set"),
                       ("IAU.US", "iShares Gold Trust")):
        v = screen(sym, "ibkr", "2026-11-11")
        assert v.bucket == APPROVED and v.valid_until == VU
        assert v.basis.startswith("catalogue discovery (addendum 231)")
        assert "delegated admission (addendum 229)" in v.basis
        assert piece in v.basis
        assert "ratified)" not in v.basis
    assert screen("EURUSD.FOREX", "ibkr", "2026-11-11").basis.startswith(
        RATIFIED_PREFIX)


def test_a_hand_file_delegated_admission_names_229_not_ratification():
    from adaptive_apex.prospecting.screening_gate import universe_screener
    hand = {"forex": [{"symbol": "EURJPY.FOREX",
                       "screening": "PASS-ratified-spot-conditions"}],
            "commodities": [{"symbol": "SGOL.US", "screening": "PASS-physical",
                             "note": "abrdn Physical Gold (delegated "
                                     "admission 229)"}]}
    screen = universe_screener(hand, {}, pass_valid_until=VU)
    for sym in ("EURJPY.FOREX", "SGOL.US"):
        v = screen(sym, "ibkr", "2026-11-11")
        assert v.bucket == APPROVED
        assert v.basis.startswith("delegated admission (addendum 229)")
        assert "not among the instruments addenda 136-137 ratified" in v.basis


def test_hand_wins_a_collision_with_the_discovered_file():
    from adaptive_apex.prospecting.screening_gate import universe_screener
    hand = {"forex": [{"symbol": "EURUSD.FOREX",
                       "screening": "PASS-ratified-spot-conditions"}]}
    disc = {"forex": [{"symbol": "EURUSD.FOREX", "screening": "under review",
                       "note": "x"}]}
    v = universe_screener(hand, disc, pass_valid_until=VU)(
        "EURUSD.FOREX", "ibkr", "2026-11-11")
    assert v.bucket == APPROVED and v.basis.startswith(RATIFIED_PREFIX)


def test_no_pass_note_stays_pending_fail_closed_on_every_route():
    from adaptive_apex.prospecting.screening_gate import universe_screener
    hand = {"forex": [{"symbol": "AAABBB.FOREX", "screening": "review"}]}
    disc = {"commodities": [{"symbol": "OIL.US", "screening": "FAIL-futures"}]}
    screen = universe_screener(hand, disc, pass_valid_until=VU)
    for sym in ("AAABBB.FOREX", "OIL.US", "NEVER.FOREX"):
        v = screen(sym, "ibkr", "2026-11-11")
        assert v.bucket == PENDING and "fail-closed" in v.basis


# ----------------------------------------------- the ratified set's owner

def _addendum(n: int) -> str:
    text = (REPO / "MILESTONE_LEDGER.md").read_text(encoding="utf-8")
    m = re.search(rf"^## Addendum {n} — .*?(?=^## Addendum )", text,
                  re.S | re.M)
    assert m, f"addendum {n} not found in the ledger"
    return m.group(0)


def test_every_ratified_symbol_is_named_by_addenda_136_137():
    """The set is a frozen copy of what two dated ledger entries named; the
    ledger is its owner, so the copy is read against it. A spot metal is
    named by its metal (addendum 136 names series by metal, not ticker)."""
    named = _addendum(136) + _addendum(137)
    metals = {"XAUUSD.FOREX": "gold", "XAGUSD.FOREX": "silver",
              "XPTUSD.FOREX": "platinum", "XPDUSD.FOREX": "palladium"}
    for sym in _ratified():
        if sym in metals:
            assert metals[sym] in named.lower(), sym
        else:
            assert sym.split(".")[0] in named, sym


def test_the_ratified_forex_are_exactly_the_registers_ratification_rows():
    """Addendum 137 recorded the ten forex ratifications as `kind:
    ratification` rows (instrument_screening.ratify); the two owners agree
    or this is the finding (R4 a)."""
    ratified_fx = {s for s in _ratified() if s.endswith(".FOREX")
                   and not s.startswith("X")}
    assert ratified_fx == {
        "EURUSD.FOREX", "GBPUSD.FOREX", "USDJPY.FOREX", "USDCHF.FOREX",
        "AUDUSD.FOREX", "NZDUSD.FOREX", "USDCAD.FOREX", "EURGBP.FOREX",
        "USDSGD.FOREX", "USDZAR.FOREX"}
    named = _addendum(137)
    assert "All ten pairs ratified PASS" in named


# ------------------------------------------------ the standing register

def _row(inst, bucket=APPROVED, basis=RATIFIED_PREFIX + ": PASS-x",
         on="2026-10-01", vu=VU):
    return ScreenVerdict(instrument=inst, venue="ibkr", bucket=bucket,
                         basis=basis, screened_on=on,
                         valid_until=vu if bucket == APPROVED else None)


def _seeded():
    from adaptive_apex.prospecting.screening_gate import universe_screener
    hand = {"forex": [
        {"symbol": "EURUSD.FOREX", "screening": "PASS-ratified-spot-conditions"},
        {"symbol": "EURJPY.FOREX", "screening": "PASS-ratified-spot-conditions"}]}
    disc = {"forex": [{"symbol": "AUDCHF.FOREX",
                       "screening": "PASS-ratified-spot-conditions",
                       "note": "catalogue discovery 231"}]}
    b = ScreeningBuckets()
    for v in (_row("EURUSD.FOREX"), _row("EURJPY.FOREX"),
              _row("AUDCHF.FOREX"),
              _row("CADUSD.FOREX", on="2026-09-09", vu="2026-09-30"),
              _row("NVDA.US", basis="equity_screen v1: DJIM member"),
              _row("ZZZ.FOREX", bucket=PENDING, basis="no ratified hand ruling"),
              _row("BAD.US", bucket=REJECTED_PERMANENT, basis="activity")):
        b.put(v)
    return b, universe_screener(hand, disc, pass_valid_until=VU)


def test_rebase_corrects_the_standing_rows_and_moves_no_bucket():
    from adaptive_apex.prospecting.screening_gate import rebase_misattributed
    b, screen = _seeded()
    before = {(v.instrument, v.venue): v for v in b.all_verdicts()}
    moved = rebase_misattributed(b, screen, on="2026-11-11")
    assert moved == ["AUDCHF.FOREX", "CADUSD.FOREX", "EURJPY.FOREX"]
    for key, old in before.items():
        new = b.get(*key)
        # nothing a decision reads moves: bucket, validity, screening date
        assert (new.bucket, new.valid_until, new.screened_on) == (
            old.bucket, old.valid_until, old.screened_on)
        if key[0] in moved:
            assert "ratified)" not in new.basis.split(" [basis corrected")[0]
            assert "F156 / CL-652" in new.basis
            assert old.basis in new.basis          # the prior text is kept
        else:
            assert new.basis == old.basis
    assert b.get("AUDCHF.FOREX", "ibkr").basis.startswith(
        "catalogue discovery (addendum 231)")
    assert b.get("EURJPY.FOREX", "ibkr").basis.startswith(
        "delegated admission (addendum 229)")
    # in neither file today: approval kept, source named as not re-read
    assert "in neither universe file" in b.get("CADUSD.FOREX", "ibkr").basis


def test_rebase_is_idempotent():
    from adaptive_apex.prospecting.screening_gate import rebase_misattributed
    b, screen = _seeded()
    rebase_misattributed(b, screen, on="2026-11-11")
    snap = [v.basis for v in b.all_verdicts()]
    assert rebase_misattributed(b, screen, on="2026-11-12") == []
    assert [v.basis for v in b.all_verdicts()] == snap


def test_the_corrected_register_round_trips_through_its_store(tmp_path):
    from adaptive_apex.prospecting.screening_gate import rebase_misattributed
    b, screen = _seeded()
    rebase_misattributed(b, screen, on="2026-11-11")
    p = tmp_path / "screen_buckets.json"
    b.save(p)
    assert [v for v in ScreeningBuckets.load(p).all_verdicts()] == list(
        b.all_verdicts())


# ------------------------------------------------------- the tick's wiring

def test_the_prospecting_tick_uses_the_provenance_screener_and_the_rebase():
    """The tick is the only caller that writes the live register; read its
    source rather than run it (it fetches)."""
    src = (REPO / "scripts" / "run_prospecting.py").read_text(encoding="utf-8")
    main = src[src.index("def main("):]
    assert "universe_screener(" in main
    assert "rebase_misattributed(" in main
    assert "hand_ruled_screener(_notes" not in main
