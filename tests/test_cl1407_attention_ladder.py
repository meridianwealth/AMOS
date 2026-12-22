"""F327 / CL-1407 and CL-1494, PROVISIONAL on R-CL1407-1 (O2c refined): the
attention ladder above L0, and P-R40's drop_attention_level applied to it.

Plants (each the twin with one guard gone, from the gate
scripts/mc_r_cl1407_1_ladder.py; RED on HEAD 7fb6fec5, where
`prospecting/attention_ladder.py` does not exist and the tick calls no ladder):
  P-JUMP     no patch moves more than one level in a tick
  P-NOHOLD   nothing reaches L2; an L1 patch clearing the step is recorded held
  P-NOBAND   inside the hysteresis band a patch holds its level
  P-ONESTEP  descent is judged against the step INTO the level
  P-SILENT   an L1 patch that cannot be scanned writes a row saying so
  P-LEDGER   the level is read from the last allocating tick's L1 LOOKs
  P-DROP     (CL-1494) a patch whose every stamped row is in a flagged class
             does not climb and descends one level
  P-WIRE     the tick runs the ladder after the allocation
Twins: a scannable L1 patch writes one L1 LOOK with findings and work; a
partly flagged patch moves as the index says.
"""
from __future__ import annotations

import json
import math
import random
from pathlib import Path

from adaptive_apex.prospecting import attention_ladder as AL
from adaptive_apex.prospecting.attention_index import HYSTERESIS, level_move
from adaptive_apex.prospecting.fabric_ledger import (FabricEntry, FabricEvent,
                                                     FabricLedger)

REPO = Path(__file__).resolve().parents[1]
ON = "2026-12-22"


class _Gov:
    def __init__(self, ok=True):
        self.ok = ok

    def authorise_look(self, *, cost_vector, expected_gain, spend_so_far):
        return (self.ok, "authorised" if self.ok else "reserve not met")


def _basket(n=200, seed=1):
    rng = random.Random(seed)
    return {f"2026-{1 + i // 28:02d}-{1 + i % 28:02d}x{i:03d}":
            rng.gauss(0, 0.01) for i in range(n)}


def _l1_rows(ledger_path):
    return [e for e in FabricLedger.read_all(ledger_path)
            if e.event is FabricEvent.LOOK and e.stage == "L1"]


def _focus(ledger, tick, pid="equity/US/tech"):
    ledger.append(FabricEntry(
        entry_id=f"{tick}-focus-{pid}", event=FabricEvent.FOCUS_DECISION,
        recorded_on=ON, occurred_at=ON, patch_id=pid, expected_value=1.0,
        ev_basis="test", findings="x", reason="top-k"))


def test_plant_p_jump_one_level_a_tick():
    _s, moves = AL.ladder_moves(index_values={"a/x": 100.0, "b/y": 0.01},
                                levels={})
    assert all(abs(m.after - m.before) <= 1 for m in moves)
    assert {m.patch_id: m.after for m in moves} == {"a/x": 1, "b/y": 0}


def test_plant_p_nohold_never_above_l1_and_l2_recorded_held():
    _s, moves = AL.ladder_moves(index_values={"a/x": 100.0, "b/y": 0.01},
                                levels={"a/x": 1})
    m = {x.patch_id: x for x in moves}["a/x"]
    assert m.after == 1 and m.l2_held


def test_plant_p_noband_inside_the_band_holds():
    # mean of (1.0, 1.1) is 1.05; 1.1 is above the step but inside 1.05*(1+h)
    assert 1.1 < 1.05 * (1 + HYSTERESIS)
    _s, moves = AL.ladder_moves(index_values={"a/x": 1.1, "b/y": 1.0},
                                levels={"b/y": 1})
    got = {m.patch_id: (m.before, m.after) for m in moves}
    assert got == {"a/x": (0, 0), "b/y": (1, 1)}


def test_plant_p_onestep_descent_judged_against_the_step_into():
    # climb step 10, step into the level 1: an index of 2 holds the level
    assert level_move(index_value=2.0, cost_step=10.0, current_level=1,
                      step_into=1.0) == 1
    # the shipped single step (None) descends: unchanged behaviour
    assert level_move(index_value=2.0, cost_step=10.0, current_level=1) == 0


def test_plant_p_silent_unscannable_l1_patch_writes_a_row(tmp_path):
    led = FabricLedger(tmp_path / "l.jsonl")
    rep = AL.run_ladder(ledger=led, on=ON, tick_id=ON,
                        index_values={"a/x": 100.0, "b/y": 0.01},
                        baskets={"a/x": _basket(10)}, l0_work={"a/x": 50},
                        governor=_Gov(), spend_so_far={}, seed=3)
    assert "a/x" in rep.unscanned and "not scannable" in rep.unscanned["a/x"]
    (row,) = _l1_rows(led.path)
    assert row.entry_id == f"{ON}{AL.L1_UNSCANNED_MARK}a/x"
    assert "L1 not scanned" in row.findings


def test_twin_refused_look_writes_a_row_and_scans_nothing(tmp_path):
    led = FabricLedger(tmp_path / "l.jsonl")
    rep = AL.run_ladder(ledger=led, on=ON, tick_id=ON,
                        index_values={"a/x": 100.0, "b/y": 0.01},
                        baskets={"a/x": _basket()}, l0_work={},
                        governor=_Gov(ok=False), spend_so_far={}, seed=3)
    assert rep.scanned == () and "refused" in rep.unscanned["a/x"]


def test_twin_scannable_l1_patch_writes_one_look_with_work(tmp_path):
    led = FabricLedger(tmp_path / "l.jsonl")
    rep = AL.run_ladder(ledger=led, on=ON, tick_id=ON,
                        index_values={"a/x": 100.0, "b/y": 0.01},
                        baskets={"a/x": _basket()}, l0_work={"a/x": 400},
                        governor=_Gov(), spend_so_far={}, seed=3)
    assert rep.scanned == ("a/x",)
    (row,) = _l1_rows(led.path)
    assert row.entry_id == f"{ON}{AL.L1_MARK}a/x"
    assert "feeds nothing" in row.findings and "work" in row.findings
    l0, l1, ratio = rep.work["a"]
    assert l0 == 400 and l1 > 0 and ratio == l1 / l0
    moves = [e for e in FabricLedger.read_all(led.path)
             if e.event is FabricEvent.LEVEL_MOVE]
    assert [e.patch_id for e in moves] == ["a/x"]
    assert "L0 -> L1" in moves[0].findings
    assert "ladder:" in rep.summary()


def test_plant_p_ledger_level_read_from_the_last_allocating_tick(tmp_path):
    led = FabricLedger(tmp_path / "l.jsonl")
    _focus(led, "t1")
    AL.run_ladder(ledger=led, on=ON, tick_id="t1",
                  index_values={"a/x": 100.0, "b/y": 0.01},
                  baskets={"a/x": _basket()}, l0_work={}, governor=_Gov(),
                  spend_so_far={}, seed=1)
    assert AL.levels_from_ledger(led.path, "t2") == {"a/x": 1}
    # a re-run of t1 reads the tick before it (none), never its own rows
    assert AL.levels_from_ledger(led.path, "t1") == {}
    # an unscanned L1 patch reads L0 next tick
    _focus(led, "t2")
    AL.run_ladder(ledger=led, on=ON, tick_id="t2",
                  index_values={"a/x": 100.0, "b/y": 0.01},
                  baskets={}, l0_work={}, governor=_Gov(), spend_so_far={},
                  seed=2)
    assert AL.levels_from_ledger(led.path, "t3") == {}


def test_plant_p_drop_flagged_patch_descends_and_does_not_climb():
    flags = {"a/x": (3, 3), "b/y": (2, 2)}
    _s, moves = AL.ladder_moves(index_values={"a/x": 100.0, "b/y": 100.0,
                                              "c/z": 0.01},
                                levels={"b/y": 1}, flags=flags)
    got = {m.patch_id: (m.before, m.after, m.dropped) for m in moves}
    assert got["a/x"] == (0, 0, True)
    assert got["b/y"] == (1, 0, True)


def test_twin_partly_flagged_patch_moves_as_the_index_says():
    _s, moves = AL.ladder_moves(index_values={"a/x": 100.0, "c/z": 0.01},
                                levels={}, flags={"a/x": (1, 3)})
    m = {x.patch_id: x for x in moves}["a/x"]
    assert (m.after, m.dropped, m.flagged) == (1, False, (1, 3))


def test_drop_flags_reads_p_r40_class_keys(tmp_path):
    rows = [{"patch_id": "a/x", "stamps": {"liquidity_tier": "tier1",
                                           "spread_tier": "s"}},
            {"patch_id": "a/x", "stamps": {"liquidity_tier": "tier2",
                                           "spread_tier": "s"}},
            {"patch_id": "b/y", "stamps": None}]
    weights = {"tier1|s": {"weight": 0.9, "drop_attention_level": True},
               "tier2|s": {"weight": 1.0}}
    assert AL.drop_flags(rows, weights) == {"a/x": (1, 2)}
    t, w = tmp_path / "t.json", tmp_path / "w.json"
    t.write_text(json.dumps({"rows": rows, "generated_on": ON}))
    w.write_text(json.dumps({"weights": weights}))
    flags, why = AL.read_drop_flags(t, w)
    assert flags == {"a/x": (1, 2)} and "1 patch" in why
    assert AL.read_drop_flags(tmp_path / "no.json", w)[0] == {}


def test_basket_as_series_is_the_cumulated_level():
    s = AL.basket_as_series({"d1": math.log(1.1), "d2": math.log(0.5)})
    assert [round(c, 6) for _d, c in s] == [1.0, 1.1, 0.55]


def test_plant_p_wire_the_tick_runs_the_ladder_after_the_allocation():
    src = (REPO / "scripts" / "run_prospecting.py").read_text(encoding="utf-8")
    assert "run_ladder(" in src and "read_drop_flags(" in src
    assert src.index("result = allocate_attention(") < src.index("run_ladder(")
