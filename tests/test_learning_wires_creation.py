"""Item 14 S2 — the CREATION loop's learning edges wired (2026-09-18).

Pins, built to REFUTE:
  * regime labels already marked FILTERED pass through unnested (the
    first probe nested them and both the edge map and the gate refused);
  * the in-sample regime map records weights and CANNOT-ESTIMATE cells
    with reasons, never 0.5; the forward map's empty join names WHY;
  * the tier re-ruling refuses whole when a tier is below the floor and
    is RECORDED, never applied; rows without a tier are counted, not
    guessed;
  * the pilot floor does not move on retention evidence — only its
    provenance names the evidence (v21 line 24);
  * the stamp prior is a stable reorder that never drops a cell and never
    moves an UNMEASURED cell against its siblings;
  * the simplicity gate declares a scalar instrument not applicable and
    names the gap for a multi without member series;
  * the F28 block persists the two dials the judge measures and declares
    the three it does not — None, never a number;
  * `mark` carries tier and family; the live lag is a declared absence;
  * the wires: every creation edge is reached by the standing loop and no
    empty box sits at any call site the audit's detector can see.
"""

from __future__ import annotations

import importlib.util
import json
import pathlib

import pytest

from adaptive_apex.research import creation_feedback as cf
from adaptive_apex.research.forward_feedback import RunningScoreLedger
from adaptive_apex.research.robustness_gate import Door, DoorState

REPO = pathlib.Path(__file__).resolve().parents[1]


def _script(name):
    p = REPO / "scripts" / name
    spec = importlib.util.spec_from_file_location(name[:-3], p)
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


def test_marked_labels_pass_through_and_bare_ones_are_marked():
    assert cf.marked(("A", "FILTERED")) == ("A", "FILTERED")
    assert cf.marked("A") == ("A", "FILTERED")
    rr = cf.regime_returns_from({"d1": ("A", "FILTERED"), "d2": "B"},
                                [("d1", 0.1), ("d2", 0.2), ("d3", 0.3)])
    assert set(rr) == {("A", "FILTERED"), ("B", "FILTERED")}


def test_in_sample_regime_map_records_weights_and_cannot_estimate_cells():
    rr = {("A", "FILTERED"): [0.001 * ((i % 5) - 1.5) for i in range(60)],
          ("B", "FILTERED"): [0.001] * 5}
    out = cf.regime_weights(rr, window_kind="in_sample")
    assert "A" in out["weights"] and "B" not in out["weights"]
    assert "CANNOT-ESTIMATE" in out["cells"]["B"]["reason"]
    assert out["use"].startswith("F20")
    assert cf.regime_weights({}, window_kind="forward")["note"] == "no labelled returns"


def test_tier_rerule_refuses_below_floor_and_is_never_applied():
    rows = ([{"cell": "X|trend", "outcome": "judged: PASSED FINAL PASS",
              "tier": "known_known"}] * 40
            + [{"cell": "X|faber_sma", "outcome": "pilot: killed",
                "tier": "known_unknown"}] * 40
            + [{"cell": "Y|trend", "outcome": "pilot: killed"}] * 3)   # untiered
    rec = cf.tier_rerule(rows)
    assert rec["rows_without_tier"] == 3
    assert rec["spawned"]["known_known"] == 40 and rec["survived"]["known_known"] == 40
    assert "unknown_unknown" in rec["refused"]          # 0 UU spawns < floor
    assert rec["opening_split"] == {"known_known": 0.5, "known_unknown": 0.35,
                                    "unknown_unknown": 0.15}
    ok = cf.tier_rerule(rows + [{"cell": "Z|uu", "outcome": "pilot: killed",
                                 "tier": "unknown_unknown"}] * 40)
    assert ok["applied"] is False and ok["re_ruled_split"]["known_known"] > 0.5


def test_pilot_floor_holds_and_its_provenance_names_the_evidence():
    n, why = cf.min_trades_for("ma_cross", [], base=30, base_basis="a priori")
    assert n == 30 and "none scored yet" in why
    n, why = cf.min_trades_for("ma_cross", [
        {"family": "ma_cross", "scored": True, "shortfall": 0.4},
        {"family": "ma_cross", "scored": True, "shortfall": 0.2},
        {"family": "ma_cross", "scored": False, "shortfall": None}],
        base=30, base_basis="a priori")
    assert n == 30 and "+0.3000 over 2" in why and "not applied" in why


def test_stamp_prior_reorders_stably_and_never_filters():
    cells = [{"symbol": "AAA.US", "_iv": "1d"}, {"symbol": "BBB.US", "_iv": "1d"},
             {"symbol": "CCC.US", "_iv": "1d"}, {"symbol": "BBB.US", "_iv": "1h"}]
    # F336 / CL-1432: rows spelled as the table stores them (instrument with
    # its suffix, and a venue); the bare "BBB" matched only by the base cut.
    rows = [{"instrument": "BBB.US", "venue": "ibkr", "stamps": {"timeframe_labels": {"1d": {"label": "SUITABLE"}}}},
            {"instrument": "CCC.US", "venue": "ibkr", "stamps": {"timeframe_labels": {"1d": {"label": "UNSUITABLE"}}}}]
    out, moved, labels = cf.prior_order(cells, rows)
    assert [c["symbol"] + c["_iv"] for c in out] == ["BBB.US1d", "AAA.US1d", "BBB.US1h", "CCC.US1d"]
    assert moved == 2 and len(out) == len(cells)


def test_simplicity_declares_scalar_and_names_the_multi_gap(tmp_path):
    scalar = cf.simplicity_for_row(strategy_id="S", instrument="AMD.US",
                                   pool_path=tmp_path / "pool.jsonl",
                                   on="2026-09-18", seed=1)
    assert "scalar instrument" in scalar["not_applicable"]
    multi = cf.simplicity_for_row(strategy_id="M", instrument=["A", "B"],
                                  pool_path=tmp_path / "pool.jsonl",
                                  on="2026-09-18", seed=1)
    assert "gap filed" in multi["not_applicable"]


def test_f28_block_persists_measured_dials_and_declares_the_rest():
    doors = (Door(name="regime_lag", state=DoorState.PASSED, value=1.0,
                  threshold=7.0, reason=""),
             Door(name="drawdown_envelope", state=DoorState.PASSED,
                  value=0.18, threshold=0.25, reason=""))
    f = cf.f28_block(capture_per_trip_bps=42.0, g1_doors=doors)
    assert f["cost_dial_bps"] == 42.0
    assert f["regime_lag_dial_bars"] == 7.0 and f["bad_luck_dial_drawdown"] == 0.18
    assert f["delay_dial_bars"] is None and f["parameter_dial_steps"] is None
    assert "never measured" in f["basis"]["delay"]


def test_f25_initialises_from_the_creation_score_only():
    led = RunningScoreLedger()
    out = cf.initialise_f25(led, strategy_id="A", creation_score=0.9,
                            judged_on="2026-09-18")
    assert out["initialised"] and out["f25"] == 0.9
    assert cf.initialise_f25(led, strategy_id="B", creation_score=None,
                             judged_on="2026-09-18")["initialised"] is False


def test_live_lag_is_a_declared_absence_until_a_period_row_carries_one():
    out = cf.live_lag_vs_dial(cls="24-7", dial=3.0, period_rows=[
        {"dials_vs_f28": {"cost": "paper"}}])
    assert "not_applicable" in out["live_lag_bars"] and out["delta_bars"] is None
    out = cf.live_lag_vs_dial(cls="24-7", dial=3.0, period_rows=[
        {"dials_vs_f28": {"regime_lag": 5.0}}])
    assert out["delta_bars"] == 2.0


def test_mark_carries_tier_and_family_and_old_rows_still_read(tmp_path, monkeypatch):
    bg = _script("loop_background.py")
    monkeypatch.setattr(bg, "STATE", tmp_path)
    monkeypatch.setattr(bg, "PROGRESS", tmp_path / "p.jsonl")
    bg.mark("X|trend", "pilot: killed", tier="known_known", family="ts_momentum")
    bg.mark("X", "gate: stale")
    rows = [json.loads(l) for l in (tmp_path / "p.jsonl").read_text().splitlines()]
    assert rows[0]["tier"] == "known_known" and rows[0]["family"] == "ts_momentum"
    assert "tier" not in rows[1]
    assert bg.min_trades_for("ma_cross")[0] == bg.MIN_TRADES


def test_the_standing_creation_loop_reaches_every_creation_edge():
    audit = _script("mc_learning_wire_audit.py")
    closure = audit.reach()
    for (eid, loop, _a, _r, _w, mod, sym, _s) in audit.EDGES:
        if loop != "creation":
            continue
        assert audit.defines(mod, sym), eid
        assert mod in closure and audit.called_in_closure(sym, closure, mod), \
            f"{eid}: {mod}.{sym} is not reached by a standing loop"


def test_no_empty_box_at_the_creation_call_sites():
    audit = _script("mc_learning_wire_audit.py")
    files = [REPO / "scripts" / "loop_background.py",
             REPO / "adaptive_apex" / "research" / "creation_feedback.py"]
    assert audit.stub_calls(files) == []
