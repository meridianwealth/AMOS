"""F156 / CL-804 (register row G35, CP-GATE-NORMALISE): the prospecting gate
reduces a crypto spelling through the ONE declared normaliser.

THE GAP. `crypto_screener_v1` carried its own strip,
`instrument.split("-")[0].split(".")[0]`, so any quote and any vendor suffix
was dropped before the §8 lookup: `ETH-EUR`, `ETH-BTC`, `BTC-USDT` and
`ETH.US` all read as the spot asset and were APPROVED. The declared
normaliser, `crypto_screening.normalise`, removes only the declared quote
(`USD`) and the declared suffix (`.CC`); it was not called here.

THE PLANTS are the spellings the old strip approved and §8 does not name.
THE TWINS are the same paths on the spellings the estate holds, which must
not move: the measurement of 2026-11-20 read 1,112 crypto spellings on the
live stores, every one `-USD`, with no asset and no bucket changed
(research/R-CL804-gate-normalise.md).
"""

import inspect
import json
from pathlib import Path

import pytest
import yaml

from adaptive_apex.compliance import crypto_screening
from adaptive_apex.prospecting import screening_gate
from adaptive_apex.prospecting.screening_gate import (
    APPROVED, PENDING, crypto_screener_v1)

REPO = Path(__file__).resolve().parents[1]
ON = "2026-11-20"


def _screen(instrument, queue=None):
    return crypto_screener_v1(pass_valid_until="2026-12-31",
                              review_queue_path=queue)(instrument, "kraken", ON)


# ---------------------------------------------------------------- the plants
@pytest.mark.parametrize("instrument", [
    "ETH-EUR",        # the row's own case: a EUR cross
    "ETH-BTC",        # a crypto cross
    "BTC-USDT",       # a stablecoin quote is not the declared quote
    "ETH-USDC.CC",    # the declared suffix over an undeclared quote
    "ETH.US",         # an equity vendor suffix must not open the §8 screen
    "BTC-USD.US",     # the declared quote under an undeclared suffix
])
def test_a_spelling_the_normaliser_does_not_reduce_is_not_read_as_the_spot_asset(instrument):
    v = _screen(instrument)
    assert v.bucket == PENDING, (instrument, v.bucket, v.basis)
    assert "Group A" not in v.basis, v.basis
    assert v.valid_until is None, "a refused spelling carries no approval window"


def test_a_board_asset_on_a_cross_is_not_admitted_and_queues_no_review(tmp_path):
    """UNI is a screening-board asset; UNI-EUR is not a spelling of it."""
    q = tmp_path / "queue.jsonl"
    v = _screen("UNI-EUR", queue=str(q))
    assert v.bucket == PENDING, (v.bucket, v.basis)
    assert not q.exists() or not q.read_text(encoding="utf-8").strip(), \
        "no operator-review row for a spelling that was not admitted"


def test_the_refusal_names_the_spelling_it_refused():
    """A reader of the bucket store must see the cross, not the spot asset."""
    v = _screen("ETH-EUR")
    assert "ETH-EUR" in v.basis, v.basis


def test_the_gate_holds_no_shortening_rule_of_its_own():
    """G35's done criterion: the gate calls the one declared normaliser."""
    src = inspect.getsource(screening_gate.crypto_screener_v1)
    assert "crypto_screening.normalise(" in src
    assert ".split(" not in src, "the crypto screener carries its own strip"


# ----------------------------------------------------------------- the twins
@pytest.mark.parametrize("instrument", ["ETH", "ETH-USD", "ETH-USD.CC",
                                        "XETH", "XETH-USD", "eth-usd.cc"])
def test_every_held_spelling_of_a_group_a_asset_still_approves(instrument):
    v = _screen(instrument)
    assert v.bucket == APPROVED, (instrument, v.basis)
    assert "§8 Group A spot-route" in v.basis


def test_a_group_b_asset_stays_research_only():
    v = _screen("DOGE-USD.CC")
    assert v.bucket == PENDING
    assert "Group B" in v.basis


def test_a_board_asset_on_the_declared_quote_still_admits_under_its_plain_name(tmp_path):
    q = tmp_path / "queue.jsonl"
    v = _screen("UNI-USD.CC", queue=str(q))
    assert v.bucket == APPROVED
    rows = [json.loads(l) for l in q.read_text(encoding="utf-8").splitlines()]
    assert rows and rows[-1]["asset"] == "UNI" and rows[-1]["instrument"] == "UNI-USD.CC"


def test_a_wrapped_or_unnamed_asset_is_not_read_as_group_a():
    for instrument in ("WETH-USD", "ETH3L-USD", "NOTANASSET-USD"):
        assert "Group A" not in _screen(instrument).basis, instrument


def test_the_hand_universe_reduces_the_same_under_both_readings():
    """The tracked crypto universe: the declared normaliser and the strip it
    replaces agree on every spelling, so the swap moves no held instrument."""
    hand = yaml.safe_load((REPO / "config" / "instrument_universe.yaml")
                          .read_text(encoding="utf-8"))
    spellings = set()
    for row in hand["crypto"]:
        spellings.add(str(row["symbol"]))
        via = str(row.get("trade_via", ""))
        if " @ " in via:
            spellings.add(via.split(" @ ")[0])
    assert len(spellings) >= 50
    for s in sorted(spellings):
        assert crypto_screening.normalise(s) == s.split("-")[0].split(".")[0].upper(), s
