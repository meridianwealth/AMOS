"""F330 / CL-1411, CL-1435 — the shadow slice back on its pre-registration, and
the exploration slice re-derived at each boundary from a day count that counts.

Plants (RED on the shipped code) and their GREEN twins. The research and the
gate are research/R-CL1411-1435-shadow-slice.md and
scripts/mc_cl1411_shadow_slice.py (PROVISIONAL R-CL1411-1 for the slice size).
"""
from __future__ import annotations

import json
from pathlib import Path

import pytest

from adaptive_apex.prospecting import exploration_slice as XS
from adaptive_apex.prospecting import focus_allocator as FA
from adaptive_apex.prospecting.attention_index import PatchEvidence
from adaptive_apex.prospecting.budget_governor import BudgetGovernor, Envelope
from adaptive_apex.prospecting.fabric_ledger import (
    BUDGET_TYPES,
    FabricEntry,
    FabricEvent,
    FabricLedger,
)

REPO = Path(__file__).resolve().parents[1]
ZERO = {k: 0.0 for k in BUDGET_TYPES}


def _gov():
    return BudgetGovernor(Envelope.load(
        REPO / "data" / "prospecting" / "envelope_phase1.json"))


def _ev(pid, finds=1.0):
    return PatchEvidence(patch_id=pid, looks=40, finds=finds, spend=10.0,
                         trials_in_cluster=0, passes=1, pass_attempts=100)


def _focus_row(tick, pid):
    return FabricEntry(entry_id=f"{tick}-focus-{pid}",
                       event=FabricEvent.FOCUS_DECISION, recorded_on="2026-09-02",
                       occurred_at="2026-09-02", patch_id=pid,
                       expected_value=1.0, ev_basis="test", reason="test")


def _challenges(ledger):
    return [e for e in FabricLedger.read_all(ledger.path)
            if e.event is FabricEvent.SHADOW_CHALLENGE]


# ---- CL-1411: the seed is the tick ordinal --------------------------------

def test_plant_tick_ordinal_counts_distinct_earlier_allocating_ticks(tmp_path):
    led = FabricLedger(tmp_path / "fabric_ledger.jsonl")
    for t in ("2026-09-02", "2026-09-03"):
        for p in ("a", "b"):
            led.append(_focus_row(t, p))
    assert FA.tick_ordinal(led.path, "2026-09-04") == 2


def test_twin_a_rerun_tick_keeps_its_ordinal_and_an_empty_ledger_is_zero(tmp_path):
    led = FabricLedger(tmp_path / "fabric_ledger.jsonl")
    assert FA.tick_ordinal(led.path, "2026-09-02") == 0
    for t in ("2026-09-02", "2026-09-03"):
        led.append(_focus_row(t, "a"))
    assert FA.tick_ordinal(led.path, "2026-09-03") == 1


def test_plant_the_tick_seeds_the_rotation_with_the_ordinal_not_a_char_sum():
    src = (REPO / "scripts" / "run_prospecting.py").read_text(encoding="utf-8")
    assert "rotation_seed=tick_ordinal(ledger.path, tick)" in src
    assert "rotation_seed=sum(ord(c) for c in tick)" not in src


def test_twin_consecutive_ordinals_challenge_every_passive_patch(tmp_path):
    led = FabricLedger(tmp_path / "fabric_ledger.jsonl")
    pids = ["p0", "p1", "p2", "p3", "p4", "p5"]
    for i in range(5):
        tick = f"2026-10-{i + 1:02d}"
        FA.allocate_attention(
            evidence=[_ev(p, finds=10.0 if p == "p0" else 1.0) for p in pids],
            governor=_gov(), spend_so_far=dict(ZERO), ledger=led,
            on=tick, tick_id=tick, top_k=1,
            rotation_seed=FA.tick_ordinal(led.path, tick))
    challenged = {e.patch_id for e in _challenges(led)}
    focused = {e.patch_id for e in FabricLedger.read_all(led.path)
               if e.event is FabricEvent.FOCUS_DECISION}
    assert challenged | focused == set(pids)
    assert len(challenged) == 5


# ---- CL-1411: one challenger, its look share on the record ------------------

def test_plant_one_challenger_a_tick_however_many_patches_are_focused(tmp_path):
    led = FabricLedger(tmp_path / "fabric_ledger.jsonl")
    FA.allocate_attention(
        evidence=[_ev(f"p{i:02d}") for i in range(25)], governor=_gov(),
        spend_so_far=dict(ZERO), ledger=led, on="2026-11-17",
        tick_id="t1", top_k=20, rotation_seed=0)
    assert len(_challenges(led)) == 1


def test_plant_the_challenge_row_records_its_share_of_the_ticks_l0_looks(tmp_path):
    led = FabricLedger(tmp_path / "fabric_ledger.jsonl")
    pids = ["a", "b", "c"]
    FA.allocate_attention(
        evidence=[_ev(p, finds=10.0 if p == "a" else 1.0) for p in pids],
        governor=_gov(), spend_so_far=dict(ZERO), ledger=led,
        on="2026-11-17", tick_id="t1", top_k=1, rotation_seed=0,
        tick_looks={"a": 80, "b": 15, "c": 5})
    (row,) = _challenges(led)
    looks = {"b": 15, "c": 5}[row.patch_id]
    assert f"{looks} of the tick's 100 L0 looks" in row.findings
    assert "against the pre-registered 10%" in row.findings
    assert "rotation seed 0 (tick ordinal)" in row.findings


def test_twin_no_look_counts_reads_unmeasured_never_a_zero_share(tmp_path):
    led = FabricLedger(tmp_path / "fabric_ledger.jsonl")
    FA.allocate_attention(
        evidence=[_ev("a", 10.0), _ev("b")], governor=_gov(),
        spend_so_far=dict(ZERO), ledger=led, on="2026-11-17",
        tick_id="t1", top_k=1, rotation_seed=0)
    (row,) = _challenges(led)
    assert "UNMEASURED" in row.findings and "(0.0000)" not in row.findings


# ---- CL-1435: the day count, the merge, the boundary ------------------------

def _progress(path, rows):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("".join(json.dumps(r) + "\n" for r in rows), encoding="utf-8")
    return path


def _day_rows():
    rows = []
    for d, n in (("2026-12-09", 3), ("2026-12-10", 3), ("2026-12-11", 3)):
        for i in range(n):
            rows.append({"cell": f"X{i}-USD.CC|trend|2023-0{i + 1}-01",
                         "outcome": "screen: ok" if i == 0 else "gate: no",
                         "t": f"{d}T10:00:00Z"})
    rows.append({"cell": "OLD.US|value|2022-02-04", "outcome": "pilot: x"})
    rows.append({"cell": "X0-USD.CC|trend|@15m|2026-12-11 01:00",
                 "outcome": "screen: ok", "t": "2026-12-11T10:00:00Z"})
    return rows


def test_plant_a_visit_day_is_its_run_stamp_not_a_constant_eight(tmp_path):
    tp = XS.measured_throughput(_progress(tmp_path / "p.jsonl", _day_rows()))
    assert tp["days"] == 3
    assert tp["visits_per_day"] == pytest.approx(3.0)
    assert tp["screen_reach"] == pytest.approx(1 / 3)
    assert tp["rows_without_stamp"] == 1


def test_twin_no_stamped_visit_refuses_rather_than_divide_by_a_constant(tmp_path):
    p = _progress(tmp_path / "p.jsonl",
                  [{"cell": "OLD.US|value|2022-02-04", "outcome": "pilot: x"}])
    with pytest.raises(XS.SliceMisuse, match="UNMEASURED"):
        XS.measured_throughput(p)


def _inputs(root):
    (root / "data" / "prospecting").mkdir(parents=True, exist_ok=True)
    (root / "config").mkdir(parents=True, exist_ok=True)
    (root / "data" / "prospecting" / "targeting_table.json").write_text(
        json.dumps({"rows": [{"instrument": "NEW-USD"}, {"instrument": "BTC-USD"}]}),
        encoding="utf-8")
    (root / "config" / "instrument_universe.yaml").write_text(
        "crypto:\n  - symbol: BTC-USD.CC\n", encoding="utf-8")
    _progress(root / "data" / "loop_state" / "bg_progress.jsonl", _day_rows())


def test_plant_build_slice_keeps_the_arms_byte_for_byte(tmp_path):
    _inputs(tmp_path)
    out = tmp_path / "data" / "prospecting" / "exploration_slice.json"
    arms = {"phase": "P3", "table": {"attempts": 7, "passes": 1},
            "shadow": {"attempts": 4, "passes": 0}, "by_class": {"a|b": {"attempts": 7}}}
    out.write_text(json.dumps({"as_of": "2026-09-04", "arms": arms,
                               "arms_measured_on": "2026-12-01"}), encoding="utf-8")
    d = tmp_path / "data" / "prospecting"
    XS.build_slice(table_path=d / "targeting_table.json",
                   universe_yaml_path=tmp_path / "config" / "instrument_universe.yaml",
                   bg_progress_path=tmp_path / "data" / "loop_state" / "bg_progress.jsonl",
                   out_path=out, as_of="2026-12-11")
    got = json.loads(out.read_text(encoding="utf-8"))
    assert json.dumps(got["arms"], sort_keys=True) == json.dumps(arms, sort_keys=True)
    assert got["arms_measured_on"] == "2026-12-01"
    assert got["as_of"] == "2026-12-11" and got["instruments"] == ["NEW-USD"]
    assert got["consumer"] == XS.CONSUMER_NOTE


def test_twin_the_boundary_rederives_the_slice_and_records_a_refusal(tmp_path):
    from adaptive_apex.prospecting.boundary_learning import rederive_slice
    out_dir = tmp_path / "data" / "prospecting"
    out_dir.mkdir(parents=True)
    rep = rederive_slice(tmp_path, out_dir, "2026-12-11")
    assert "refused" in rep and not (out_dir / "exploration_slice.json").exists()
    _inputs(tmp_path)
    rep = rederive_slice(tmp_path, out_dir, "2026-12-11")
    assert rep["as_of"] == "2026-12-11"
    assert rep["measured"]["visits_per_day"] == pytest.approx(3.0)
    assert json.loads((out_dir / "exploration_slice.json").read_text(
        encoding="utf-8"))["as_of"] == "2026-12-11"
