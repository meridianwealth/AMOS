"""F118 / CL-585: mc_cl394 scores N6 and N7 on the ledger at a pinned commit, and lists live growth.

The gate read RED (N7) on the live ledger once CL-542 and ADD-1184.note7 arrived, with the ruled-by
reader behaving as ruled: a growing record scored as a regression (the CL-460 shape). N6 and N7 now
read the ledger at N7_PIN, the commit that re-pointed N7 and verified RATIFIED_ADDS. What the live
ledger moved since is listed under `since_pin` and never asserted.

GREEN twin: the shipped reader on the pinned ledger retires exactly RATIFIED_ADDS beyond OLD, and the
anchors lose exactly ADD-644 and ADD-793. RED plant: the pre-fold reader in NEW's place, on the same
pinned text, retires nothing beyond OLD, so N7 still catches a regression of the reader.
"""
from __future__ import annotations

import os
import sys

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, "scripts"))

import pytest  # noqa: E402

import mc_cl394_ruled_negation as gate  # noqa: E402
from adaptive_apex.governance import ruling_record as NEW  # noqa: E402


@pytest.fixture(scope="module")
def pinned():
    return gate.load_old(), gate._ledger_at(gate.N7_PIN)


def test_n7_holds_for_the_shipped_reader_on_the_pinned_ledger(pinned):
    OLD, led = pinned
    s = gate.arm_sitting(OLD, NEW, led)
    assert not s["rows_only_old"]
    assert s["rows_only_new"] == gate.RATIFIED_ADDS
    assert s["anchors_only_old"] == ["ADD-644", "ADD-793"] and not s["anchors_only_new"]
    assert not gate.arm_monotone(OLD, NEW, led)["gained"]


def test_n7_still_fails_when_the_pre_fold_reader_takes_the_new_readers_place(pinned):
    OLD, led = pinned
    s = gate.arm_sitting(OLD, OLD, led)
    assert s["rows_only_new"] != gate.RATIFIED_ADDS
    assert s["anchors_only_old"] != ["ADD-644", "ADD-793"]


def test_growth_since_the_pin_is_listed_and_nothing_is_listed_for_the_same_text(pinned):
    OLD, led = pinned
    mono, sit = gate.since_pin(OLD, NEW, led, led)
    assert mono == {"gained": [], "lost": []}
    assert all(v == [] for v in sit.values())
