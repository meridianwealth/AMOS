"""F331 / CL-1412 — the two vindication loops' inputs are written.

PLANTS (RED on the pre-build HEAD, GREEN after):
  * a boundary over a phase with judged hand-offs and same-day shadow-slice
    strategies writes MEASURED arms into the slice report, and the stamp
    step reads them (it deferred on "table arm 0 attempts" for ever);
  * a simplicity verdict names its batch and claims no closure, and the
    boundary resolves closure from the KC4 pool, refusing an open batch per
    row instead of the whole vindication, and persists the result;
  * (the hand_off row's stamp class at hand-down is pinned in
    tests/test_cl1412_handoff_class.py, landing with handoff.py)
TWINS (GREEN on both): the same path with nothing judged in the phase
defers with the measured counts; an undecided class holds; the legacy
pooled-yield shape still steps as before (tests/test_learning_wires_fabric).
"""

from __future__ import annotations

import dataclasses
import json

from adaptive_apex.prospecting import boundary_learning as bl
from adaptive_apex.prospecting import handoff as ho
from adaptive_apex.prospecting import vindication_arms as va
from adaptive_apex.prospecting.fabric_ledger import (
    FabricEntry, FabricEvent, FabricLedger)
from adaptive_apex.research import trial_registry as tr

PREV, BOUNDARY = "2026-12-31", "2027-01-01"
BASIS = "CL-1412 plant world, chosen a priori"
NL = chr(10)
ZERO = {k: 0.0 for k in ("calendar_time", "compute", "data_fetch_cost",
                          "human_attention", "pilot_capital",
                          "test_budget_trials", "tokens")}


def _estate(tmp_path, *, judged=True, n_table=400, n_shadow=200,
            table_passes=0, shadow_passes=20, verdicts=()):
    root = tmp_path
    for d in ("prospecting", "tester", "forward", "loop_state", "trials"):
        (root / "data" / d).mkdir(parents=True, exist_ok=True)
    pros = root / "data" / "prospecting"
    nodes = [{"instrument": "TAB.US", "venue": "ibkr", "asset_class": "equity",
              "market": "US", "segment": "tech", "status": "listed"},
             {"instrument": "SHD.US", "venue": "ibkr", "asset_class": "equity",
              "market": "US", "segment": "energy", "status": "listed"},
             {"instrument": "OFF.US", "venue": "ibkr", "asset_class": "equity",
              "market": "US", "segment": "media", "status": "listed"}]
    (pros / "universe_u-2026-10-01.json").write_text(json.dumps(
        {"version": "u", "taken_on": "2026-10-01", "nodes": nodes}), encoding="utf-8")
    ledger = FabricLedger(pros / "fabric_ledger.jsonl")
    pool = root / "data" / "trials" / "kc4_pool.jsonl"

    pool_rows = []

    def spawn(sid, inst, day, ok):
        pool_rows.append(tr.Trial(
            trial_id=f"EP-{sid}", date=day, trial_type=tr.TrialType.EPISODE,
            basis=BASIS, strategy_id=sid, instrument_bar_size=f"{inst} 1d"
        ).as_row(tr.TrialEvent.REGISTERED))
        bg = tr.Trial(trial_id=f"BG-{sid}", date=day, basis=BASIS,
                      trial_type=tr.TrialType.HELD_OUT_BATCH, strategy_id=sid)
        pool_rows.append(bg.as_row(tr.TrialEvent.REGISTERED))
        if judged:
            pool_rows.append(dataclasses.replace(bg, result_summary=(
                "FAILED; SPA p=0.5; g2=0; final " + ("PASS" if ok else "no"))
            ).as_row(tr.TrialEvent.RESOLVED))

    day = "2026-11-02"
    ledger.append(FabricEntry(entry_id="sc-1", event=FabricEvent.SHADOW_CHALLENGE,
                              recorded_on=day, occurred_at=day,
                              patch_id="equity/US/energy", findings="shadow"))
    for i in range(n_table):
        sid = f"S-T{i}"
        spawn(sid, "TAB.US", day, i < table_passes)
        ledger.append(FabricEntry(
            entry_id=f"h-{sid}", event=FabricEvent.LOOK, recorded_on=day,
            occurred_at=day, patch_id="equity/US/tech", stage="hand_off",
            cost_vector=dict(ZERO), strategy_id=sid,
            findings="TAB.US 1d: spawned; gate: ready; join on the CURRENT table"))
    for i in range(n_shadow):
        spawn(f"S-S{i}", "SHD.US", day, i < shadow_passes)
    spawn("S-OFF", "OFF.US", day, True)          # off both arms
    pool.write_text("".join(json.dumps(r) + NL for r in pool_rows),
                    encoding="utf-8")
    for v in verdicts:
        with open(root / "data" / "loop_state" / "simplicity_verdicts.jsonl",
                  "a", encoding="utf-8") as fh:
            fh.write(json.dumps(v) + "\n")
    rows = [{"instrument": "TAB.US", "stamps": {"liquidity_tier": "tier1",
                                                "spread_tier": "tight"}}]
    return root, rows


def _run(root, rows):
    return bl.run(root, on=BOUNDARY, previous_on=PREV,
                  ledger_path=root / "data/prospecting/fabric_ledger.jsonl",
                  table_rows=rows)


# ------------------------------------------------------------------ plants

def test_plant_boundary_writes_the_arms_the_step_reads(tmp_path):
    root, rows = _estate(tmp_path)
    rep = _run(root, rows)
    arms = json.loads((root / "data/prospecting/exploration_slice.json")
                      .read_text(encoding="utf-8"))["arms"]
    assert arms["table"] == {"passes": 0, "attempts": 400}
    assert arms["shadow"] == {"passes": 20, "attempts": 200}
    assert arms["not_in_either_arm"]["off both arms"] == 1
    assert arms["by_class"]["tier1|tight"]["attempts"] == 400
    assert arms["class_provenance"]["boundary table"] == 400
    assert arms["live_contribution"] is None and "absent" in arms["live_contribution_basis"]
    w = rep["stamp_weights"]
    assert w["deferred"] is None and w["stepped"] == 1
    sw = json.loads((root / "data/prospecting/stamp_weights.json").read_text(encoding="utf-8"))
    assert sw["weights"]["tier1|tight"]["weight"] < 1.0
    assert sw["weights"]["tier1|tight"]["phases_below_shadow"] == 1


def test_plant_simplicity_verdict_names_its_batch_not_a_closure(tmp_path):
    from adaptive_apex.research import creation_feedback as cf
    from adaptive_apex.research.simplicity_gate import SimplicityVerdict
    import adaptive_apex.research.creation_feedback as mod
    v = SimplicityVerdict.__new__(SimplicityVerdict)
    for k, x in dict(admitted=True, retired_reason=None, passive=0.0,
                     diversification=0.0, selection=0.1, basis="b").items():
        object.__setattr__(v, k, x)
    orig = mod.run_simplicity_gate
    mod.run_simplicity_gate = lambda **kw: v
    try:
        rec = cf.simplicity_for_row(
            strategy_id="S-M1", instrument=["A", "B"], pool_path=tmp_path / "p",
            on="2026-11-02", seed=1, m_returns=[0.1], single_returns_by_member={"A": [0.1]},
            bh_returns_by_member={"A": [0.1]}, bucket_id="b1")
    finally:
        mod.run_simplicity_gate = orig
    assert rec["batch_id"] == "BG-S-M1"
    assert "batch_closed" not in rec


def test_plant_boundary_reads_closure_from_the_pool_and_persists(tmp_path):
    verdicts = [
        {"strategy_id": "S-T0", "bucket_id": "b1", "admitted": True,
         "batch_id": "BG-S-T0", "on": "2026-11-02"},              # resolved
        {"strategy_id": "S-NEW", "bucket_id": "b1", "admitted": False,
         "batch_id": "BG-S-NEW", "on": "2026-11-02"},             # never resolved
        {"strategy_id": "S-OLD", "bucket_id": "b1", "admitted": True,
         "batch_closed": False, "on": "2026-11-02"}]              # pre-CL-1412 row
    root, rows = _estate(tmp_path, n_table=2, n_shadow=1, verdicts=verdicts)
    rep = _run(root, rows)
    assert rep["bucket_vindication"]["b1"]["n"] == 1
    refused = rep["bucket_vindication_closure"]["refused"]
    assert "OPEN" in refused["S-NEW"] and "no batch_id" in refused["S-OLD"]
    last = (root / "data/prospecting/router_credits.jsonl").read_text(
        encoding="utf-8").splitlines()[-1]
    assert json.loads(last)["bucket_vindication"]["b1"]["n"] == 1


# ------------------------------------------------------------------- twins

def test_twin_nothing_judged_defers_with_measured_counts(tmp_path):
    root, rows = _estate(tmp_path, judged=False)
    rep = _run(root, rows)
    w = rep["stamp_weights"]
    assert w["stepped"] == 0 and "MEASURED" in w["deferred"]
    arms = json.loads((root / "data/prospecting/exploration_slice.json")
                      .read_text(encoding="utf-8"))["arms"]
    assert arms["table"]["attempts"] == 0 and arms["not_in_either_arm"]["open batch"] == 601


def test_twin_undecided_class_holds(tmp_path):
    root, rows = _estate(tmp_path, table_passes=4, shadow_passes=2)
    rep = _run(root, rows)
    w = rep["stamp_weights"]
    assert w["stepped"] == 0 and w["held"] == 1
    assert "undecided" in w["classes"]["tier1|tight"]


def test_twin_class_off_the_table_is_unrecorded_and_steps_nothing(tmp_path):
    root, _rows = _estate(tmp_path)
    rep = _run(root, [{"instrument": "ZZZ.US", "stamps": {"liquidity_tier": "tier3"}}])
    arms = json.loads((root / "data/prospecting/exploration_slice.json")
                      .read_text(encoding="utf-8"))["arms"]
    assert arms["class_provenance"][va.UNRECORDED] == 400
    assert rep["stamp_weights"]["classes"]["tier3|?"].startswith("no table attempt")


def test_twin_off_boundary_measures_nothing(tmp_path):
    root, rows = _estate(tmp_path, n_table=1, n_shadow=1)
    rep = bl.run(root, on="2026-11-03", previous_on="2026-11-02",
                 ledger_path=root / "data/prospecting/fabric_ledger.jsonl",
                 table_rows=rows)
    assert rep["boundary"] is False
    assert not (root / "data/prospecting/exploration_slice.json").exists()
