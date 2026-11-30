"""CL-957 (F43): `scripts/mc_barclose.py`'s I4 world must hold only UNREGISTERED venues.

I4 (*"UNDETERMINED withholds the final bar, always"*) is written for a symbol
whose suffix has no calendar in
`adaptive_apex/data_vendors/bar_completeness.py` `EQUITY_SUFFIX_VENUE`. A ruled
registration (addendum 768, then CL-62 / acc626a2 for `.KO`) moves a suffix
into that table. A draw of it is then answered correctly with "trusted all",
and the gate reads RED, indistinguishable from plant P1. The note is
`research/R-CL957-barclose-stale-world.md`.

These tests pin the fault's MECHANISM on the gate's own function, with the
draw forced by a stub RNG, so they hold whichever example list the gate
carries.
"""

from __future__ import annotations

import importlib.util
import pathlib
import random

from adaptive_apex.data_vendors import bar_completeness as bc

REPO = pathlib.Path(__file__).resolve().parents[1]


def _gate():
    spec = importlib.util.spec_from_file_location(
        "mc_barclose_cl957", REPO / "scripts" / "mc_barclose.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


class _Forced(random.Random):
    """A seeded RNG whose `choice` returns `symbol` when it is offered a list
    holding equity symbols, and records every list it was offered."""

    def __init__(self, seed, symbol):
        super().__init__(seed)
        self.symbol = symbol
        self.offered = []

    def choice(self, seq):
        seq = list(seq)
        if seq and all(isinstance(s, str) and "." in s for s in seq):
            self.offered.append(seq)
            return self.symbol
        return super().choice(seq)


def test_i4_reads_false_when_its_draw_is_a_registered_venue():
    """The fault: `.KO` is registered (CL-62, ruled fe8a297e), so I4 drawn on
    `000270.KO` is answered "trusted all" and I4 returns False on a CORRECT
    module."""
    gate = _gate()
    assert bc.venue_for("000270.KO") == "krx"
    assert gate.i4_undetermined_is_conservative(_Forced(20261005, "000270.KO")) is False


def test_i4_holds_when_its_draw_is_an_unregistered_venue():
    """The twin, on the same path: `ASML.AS` keeps addendum 768's withhold,
    so I4 holds."""
    gate = _gate()
    assert bc.venue_for("ASML.AS") is None
    assert gate.i4_undetermined_is_conservative(_Forced(20261005, "ASML.AS")) is True
