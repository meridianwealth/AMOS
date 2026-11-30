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


def test_every_i4_example_the_gate_draws_is_an_unregistered_venue():
    """The repair's plant (RED on 5d30b8a8, which draws `000270.KO`; GREEN
    after): every symbol I4 can draw resolves to NO venue, and the
    old-series break test no longer reads 'I4 does not hold here'."""
    gate = _gate()
    rng = _Forced(20261005, "ASML.AS")
    gate.i4_undetermined_is_conservative(rng)
    assert rng.offered, "I4 drew no equity symbol: the stub no longer sees its draw"
    registered = [s for s in rng.offered[0] if bc.venue_for(s) is not None]
    assert registered == [], f"I4's world holds registered venues {registered}"
    verdicts = [b["verdict"] for b in gate.break_tests()]
    assert not any("does not hold" in v for v in verdicts), verdicts


def test_world_check_names_an_i4_example_a_ruling_registers(monkeypatch):
    """Act 2's plant (RED before world_check exists): register `.AS` in the
    ruled table, as the next ruling might, and the gate names `ASML.AS` as
    a STALE WORLD, so the I4 RED it causes reads as the gate's."""
    gate = _gate()
    assert gate.world_check()["registered_in_table"] == []
    monkeypatch.setitem(bc.EQUITY_SUFFIX_VENUE, ".AS", "euronext")
    wc = gate.world_check()
    assert wc["registered_in_table"] == ["ASML.AS"]
    assert wc["reading"].startswith("STALE WORLD")


def test_world_check_leaves_a_permissive_venue_for_to_the_module(monkeypatch):
    """The twin: plant P1's shape, a real defect (`venue_for` gives every
    symbol a venue while the ruled table is unchanged). I4 goes RED, and the
    world check names NOTHING, so the defect is not blamed on the harness."""
    gate = _gate()
    monkeypatch.setattr(bc, "venue_for", lambda symbol: "kraken")
    assert gate.i4_undetermined_is_conservative(_Forced(1, "ABBN.SW")) is False
    assert gate.world_check()["registered_in_table"] == []
