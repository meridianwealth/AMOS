"""Item 14 S2 — the PROSPECTING FABRIC's learning edges wired (2026-09-18).

Pins, built to REFUTE:
  * the hand_off sync joins spawned strategies to the CURRENT table only,
    needs a patch, is idempotent by (strategy, gate state), upgrades an
    'unmeasured' row exactly once when the gate record lands, and never
    rewrites a measured one;
  * the boundary act does NOTHING boundary-shaped off a boundary (flags
    and odds only), and on a boundary counts refusals rather than
    raising; a first-ever tick is not a boundary;
  * a decayed member pools nothing in the refolded odds (R-CL-26), and a
    resolved lesson clears the flag;
  * the P-R40 step DEFERS below N_FLOOR with the reason and holds weights;
  * maturity needs both the period horizon and the fill floor;
  * the wires: every fabric edge is reached by the standing loop (P4's
    deferral pin was retired the same day line 6 landed).
"""

from __future__ import annotations

import importlib.util
import json
import pathlib

from adaptive_apex.prospecting import boundary_learning as bl
from adaptive_apex.prospecting import handoff as ho
from adaptive_apex.prospecting.bucket_admission import BucketCut
from adaptive_apex.prospecting.fabric_ledger import FabricEvent, FabricLedger
from adaptive_apex.prospecting.presence import PresenceRecord
from adaptive_apex.research.forward_feedback import ROUTE_DECAY

REPO = pathlib.Path(__file__).resolve().parents[1]


def _script(name):
    p = REPO / "scripts" / name
    spec = importlib.util.spec_from_file_location(name[:-3], p)
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


class _Node:
    def __init__(self, instrument, patch_id):
        self.instrument, self.patch_id = instrument, patch_id


def _pool(tmp_path, rows):
    p = tmp_path / "pool.jsonl"
    p.write_text("\n".join(json.dumps(r) for r in rows) + "\n", encoding="utf-8")
    return p


def test_handoff_joins_on_the_table_needs_a_patch_and_upgrades_unmeasured_once(tmp_path):
    pool = _pool(tmp_path, [
        {"event": "REGISTERED", "trial_type": "episode", "strategy_id": "S1",
         "instrument_bar_size": "AAA.US 1d", "date": "2026-09-01"},
        {"event": "REGISTERED", "trial_type": "episode", "strategy_id": "S2",
         "instrument_bar_size": "BBB.US 1d", "date": "2026-09-02"},
        {"event": "REGISTERED", "trial_type": "episode", "strategy_id": "S3",
         "instrument_bar_size": "CCC.US 1d", "date": "2026-09-03"},
        {"event": "RESOLVED", "trial_type": "episode", "strategy_id": "S1"}])
    ledger = FabricLedger(tmp_path / "ledger.jsonl")
    # F336 / CL-1432: rows spelled as the table stores them (suffix and
    # venue); the bare "AAA" matched only by the base cut.
    rows = [{"instrument": "AAA.US", "venue": "ibkr"},
            {"instrument": "CCC.US", "venue": "ibkr"}]
    nodes = [_Node("AAA.US", "p/a")]                      # CCC has no patch
    rep = ho.sync(ledger=ledger, on="2026-09-18", tick="t1", pool_path=pool,
                  table_rows=rows, snapshot_nodes=nodes, gate_records={})
    assert rep == {"written": 1, "already_recorded": 0, "not_on_table": 1,
                   "no_patch": 1, "findings": {"gate: unmeasured": 1}}
    rep = ho.sync(ledger=ledger, on="2026-09-18", tick="t2", pool_path=pool,
                  table_rows=rows, snapshot_nodes=nodes, gate_records={})
    assert rep["written"] == 0 and rep["already_recorded"] == 1
    gate = {"AAA.US": {"ready": False, "hard_fails": ["tradeable"],
                       "untestable_cells": []}}
    rep = ho.sync(ledger=ledger, on="2026-09-19", tick="t3", pool_path=pool,
                  table_rows=rows, snapshot_nodes=nodes, gate_records=gate)
    assert rep["written"] == 1 and rep["findings"] == {"gate: not-ready": 1}
    rep = ho.sync(ledger=ledger, on="2026-09-20", tick="t4", pool_path=pool,
                  table_rows=rows, snapshot_nodes=nodes,
                  gate_records={"AAA.US": {"ready": True}})
    assert rep["written"] == 0                            # measured is final
    entries = [e for e in FabricLedger.read_all(ledger.path)
               if e.event is FabricEvent.LOOK and e.stage == "hand_off"]
    assert len(entries) == 2 and all(e.strategy_id == "S1" for e in entries)
    assert entries[0].occurred_at == "2026-09-01"


def test_decayed_member_pools_nothing_and_a_resolved_lesson_clears_it():
    registry = [{"strategy_id": "A", "instrument": "X.US"},
                {"strategy_id": "B", "instrument": "Y.US"}]
    lessons = [{"lesson_id": "L1", "strategy_id": "A", "response_route": ROUTE_DECAY,
                "resolved": False},
               {"lesson_id": "L2", "strategy_id": "B", "response_route": ROUTE_DECAY,
                "resolved": True},
               {"lesson_id": "L3", "strategy_id": "B", "response_route": "cost",
                "resolved": False}]
    decayed = bl.decayed_instruments(lessons, registry)
    assert decayed == {"X.US": ["L1"]}
    recs = [PresenceRecord(family="f", instrument=i, present=True, n_hits=3,
                           n_attempts=4, first_attempt_on="2026-09-01",
                           last_attempt_on="2026-09-02", data_snapshot_hash="h",
                           tier="recut", statistic_basis="test fixture")
            for i in ("X.US", "Y.US")]
    cut = BucketCut(version="v", cut_on="2026-09-02", bucket_of={"X.US": "b0", "Y.US": "b0"},
                    membership_weight={"X.US": 0.8, "Y.US": 0.8},
                    uncomparable=(), basis="test")
    odds = bl.refold_odds(recs, cut, decayed)
    assert odds["decay_zeroed"] == ["X.US"]
    assert odds["odds"]["f|b0"]["n_records"] == 1            # X pooled nothing


def test_maturity_needs_both_the_horizon_and_the_fill_floor():
    tel = ([{"shape": "period", "strategy_id": "A", "period_end": f"2026-{1 + i // 28:02d}-{1 + i % 28:02d}"}
            for i in range(70)]
           + [{"shape": "trade", "strategy_id": "A", "fills": [{"px": 1}]}] * 5)
    state = [{"strategy_id": "A", "equity": 1 + 0.001 * i,
              "last_date": f"2026-{1 + i // 28:02d}-{1 + i % 28:02d}"} for i in range(70)]
    outs, rep = bl.matured_outcomes(telemetry=tel, state=state, handoffs={"A": "p"})
    assert outs == [] and rep["immature"] == 1 and "5 fills" in rep["immature_sample"]["A"]
    tel += [{"shape": "trade", "strategy_id": "A", "fills": [{"px": 1}]}] * 30
    outs, rep = bl.matured_outcomes(telemetry=tel, state=state, handoffs={"A": "p"})
    assert rep["matured"] == 1 and outs[0].membership == {"p": 1.0}


def test_router_refusal_is_counted_not_raised():
    tel = ([{"shape": "period", "strategy_id": "A", "period_end": f"2026-{1 + i // 28:02d}-{1 + i % 28:02d}"}
            for i in range(70)]
           + [{"shape": "trade", "strategy_id": "A", "fills": [{"px": 1}]}] * 30)
    state = [{"strategy_id": "A", "equity": 1 + 0.001 * i,
              "last_date": f"2026-{1 + i // 28:02d}-{1 + i % 28:02d}"} for i in range(70)]
    outs, _ = bl.matured_outcomes(telemetry=tel, state=state, handoffs={"A": "p"})
    rep, credits = bl.route_and_apply(outs, [], boundary_on="2026-10-01")
    assert rep["routed"] == 0 and "A" in rep["refused"] and credits == {}


def test_pr40_step_defers_below_floor_and_holds_weights():
    w, rep = bl.step_weights({}, classes={"tier1|tight": 3},
                             slice_report={"n_floor": 384, "arms": {
                                 "table_yield": 0.1, "shadow_yield": 0.2,
                                 "table_attempts": 10}})
    assert w["tier1|tight"]["weight"] == 1.0 and "DEFERS" in rep["deferred"]
    w, rep = bl.step_weights(w, classes={"tier1|tight": 3},
                             slice_report={"n_floor": 384, "arms": {
                                 "table_yield": 0.1, "shadow_yield": 0.2,
                                 "table_attempts": 400}})
    assert rep["stepped"] == 1 and w["tier1|tight"]["weight"] < 1.0
    assert w["tier1|tight"]["phases_below_shadow"] == 1


def test_off_boundary_the_act_records_only(tmp_path):
    for d in ("prospecting", "tester", "forward", "loop_state"):
        (tmp_path / "data" / d).mkdir(parents=True)
    rep = bl.run(tmp_path, on="2026-09-18", previous_on=None,
                 ledger_path=tmp_path / "data/prospecting/fabric_ledger.jsonl",
                 table_rows=[])
    assert rep["boundary"] is False and "none" in rep["boundary_acts"]
    assert "router" not in rep
    assert (tmp_path / "data/prospecting/decay_flags.json").exists()
    assert "error" in rep["odds"]                          # no presence store: said so


def test_the_standing_fabric_loop_reaches_every_fabric_edge():
    """Retired-and-replaced 2026-09-18 by function identity: this pin first
    asserted P4 was NOT reached (line 5 deferred it to line 6, ONE act with
    item 9). Line 6 was built the same day (research/hunt_allocation), so
    the pin now asserts what it deferred — every fabric edge reached."""
    audit = _script("mc_learning_wire_audit.py")
    closure = audit.reach()
    for (eid, loop, _a, _r, _w, mod, sym, _s) in audit.EDGES:
        if loop != "fabric":
            continue
        assert audit.defines(mod, sym), eid
        assert mod in closure and audit.called_in_closure(sym, closure, mod),             f"{eid}: {mod}.{sym} is not reached by a standing loop"


def test_no_empty_box_at_the_fabric_call_sites():
    audit = _script("mc_learning_wire_audit.py")
    files = [REPO / "scripts" / "run_prospecting.py",
             REPO / "adaptive_apex" / "prospecting" / "handoff.py",
             REPO / "adaptive_apex" / "prospecting" / "boundary_learning.py"]
    assert audit.stub_calls(files) == []
