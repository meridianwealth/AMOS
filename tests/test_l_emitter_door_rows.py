"""C8 (ruled 2026-09-19): read-only replay per door, first shape - per G1
door the verdict counts over the window, the threshold's basis, and the
honest statement that a +-1 step replay is not computable from verdicts.
"""
from __future__ import annotations

import json
import os
import time

from adaptive_apex.reporting import l_emitter


def test_door_rows_count_verdicts_in_the_window_and_state_the_limit(tmp_path):
    ls = tmp_path / "data" / "loop_state"
    ls.mkdir(parents=True)
    now = time.time()
    today = time.strftime("%Y-%m-%d", time.localtime(now))
    old = time.strftime("%Y-%m-%d", time.localtime(now - 30 * 86400))
    rows = [
        {"run_on": f"{today} 10:00", "g1_doors": {"cost_speed_limit": "FAILED", "sample_sufficiency": "PASSED"}},
        {"run_on": f"{today} 11:00", "g1_doors": {"cost_speed_limit": "CANNOT_EVALUATE", "sample_sufficiency": "FAILED"}},
        {"run_on": f"{old} 10:00", "g1_doors": {"cost_speed_limit": "FAILED"}},   # outside the window
    ]
    (ls / "bg_failures.jsonl").write_text("\n".join(json.dumps(r) for r in rows) + "\n", encoding="utf-8")
    out = l_emitter._door_rows(str(tmp_path), now)
    by = {r[0]: r[1] for r in out}
    assert "Door cost_speed_limit" in by and "Door sample_sufficiency" in by
    assert "2 judged" in by["Door cost_speed_limit"]
    assert "FAILED 1 · PASSED 0 · CANNOT_EVALUATE 1" in by["Door cost_speed_limit"]
    assert "open item #36" in by["Door cost_speed_limit"]
    # C8b (2026-09-19): the replay is computable once values are persisted; a
    # row without them says so instead of "not computable" (edited by identity)
    assert "persisted this door's value yet" in by["Door cost_speed_limit"]
    assert "MinTRL" in by["Door sample_sufficiency"]


def test_door_rows_unreadable_store_is_not_reporting(tmp_path):
    out = l_emitter._door_rows(str(tmp_path), time.time())
    assert out == [["Doors", "judged rows unreadable - not reporting"]]


# ------------------------------------------------------------ C8b (2026-09-19)
def _judged(run_on, door, value, threshold, verdict):
    return {"run_on": run_on, "g1_doors": {door: verdict},
            "g1_door_values": {door: {"state": verdict, "value": value,
                                      "threshold": threshold, "reason": "planted"}}}


def test_door_replay_counts_flips_at_one_step_each_way():
    from adaptive_apex.reporting.l_emitter import door_replay
    # sample_sufficiency passes at value >= threshold (MinTRL); step = 1 observation
    rows = [_judged("2026-09-19", "sample_sufficiency", 29, 30, "FAILED"),   # one short: looser passes it
            _judged("2026-09-19", "sample_sufficiency", 30, 30, "PASSED"),   # at the bar: tighter fails it
            _judged("2026-09-19", "sample_sufficiency", 50, 30, "PASSED"),
            {"run_on": "2026-09-19", "g1_doors": {"sample_sufficiency": "FAILED"}}]   # pre-C8b row
    R = door_replay(rows, "sample_sufficiency")["replay"]
    assert R["with_values"] == 3 and R["no_values"] == 1
    assert (R["pass_now"], R["pass_looser"], R["pass_tighter"]) == (2, 3, 1)
    assert R["unit"] == "one observation" and R["cmp"] == ">="
    # drawdown passes at value <= limit; looser means a HIGHER limit
    rows = [_judged("2026-09-19", "drawdown_envelope", 0.105, 0.10, "FAILED"),
            _judged("2026-09-19", "drawdown_envelope", 0.095, 0.10, "PASSED")]
    R = door_replay(rows, "drawdown_envelope")["replay"]
    assert (R["pass_now"], R["pass_looser"], R["pass_tighter"]) == (1, 2, 0)   # 0.095 fails a 0.09 limit
    assert door_replay(rows, "parameter_plateau")["replay"] is None


def test_door_replay_is_monotone_over_seeded_rows():
    import random
    from adaptive_apex.reporting.l_emitter import door_replay, DOOR_STEP
    rng = random.Random(20260919)
    for door, (cmp, step, _u) in DOOR_STEP.items():
        rows = [_judged("2026-09-19", door, rng.uniform(0, 100), rng.uniform(0, 100), "x")
                for _ in range(200)]
        R = door_replay(rows, door)["replay"]
        assert R["pass_looser"] >= R["pass_now"] >= R["pass_tighter"], door
        assert R["with_values"] == 200 and R["no_values"] == 0


def test_door_rows_state_the_replay_or_its_absence(tmp_path):
    d = tmp_path / "data" / "loop_state"
    d.mkdir(parents=True)
    rows = [_judged("2026-09-19", "sample_sufficiency", 29, 30, "FAILED"),
            _judged("2026-09-19", "sample_sufficiency", 30, 30, "PASSED"),   # at the bar: tighter fails it
            {"run_on": "2026-09-19", "g1_doors": {"kc1_risk_gate": "FAILED"}}]
    (d / "bg_failures.jsonl").write_text(
        "\n".join(json.dumps(r) for r in rows) + "\n", encoding="utf-8")
    now = time.mktime(time.strptime("2026-09-19", "%Y-%m-%d")) + 3600
    out = {r[0]: r[1] for r in l_emitter._door_rows(str(tmp_path), now)}
    ss = out["Door sample_sufficiency"]
    assert "over 2 rows with values" in ss and "pass now 1" in ss
    assert "looser 2" in ss and "tighter 0" in ss and "a threshold change is a ruling" in ss
    assert "1 rows pre-date value persistence" in ss
    kc = out["Door kc1_risk_gate"]
    assert "no judged row in the window persisted this door's value yet" in kc
    assert "not computable" not in ss and "not computable" not in kc


def test_the_judged_row_persists_door_records_by_source():
    """The creation loop's judged row carries g1_door_values built by the
    gate's own serializer — pinned on the source (the row is built inline
    in the sweep function)."""
    src = open(os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
                            "scripts", "loop_background.py"), encoding="utf-8").read()
    assert '"g1_door_values": door_records(g1.doors),' in src
    assert "import assemble, door_records" in src


def test_door_records_serialise_values_thresholds_and_none():
    """PIN UPDATED 2026-10-05 (L05 `CR-DOOR-SELF-STATING`, ledger addendum 589;
    the 221/237 precedent — a pre-existing pin changed, never silently, and it
    FAILED FIRST).

    ~~`rec["sample_sufficiency"] == {"state", "value", "threshold", "reason"}`
    with `"reason": ""`~~ — struck, and the struck text's own comment said why
    it had to go: *"the gate keeps a reason only where unmet"*. That was the
    DEFECT faults CL-36 and CL-79 logged, pinned as the contract. A blank
    reason on every PASS emptied the one prose field a consumer could have read
    the comparison out of, on 8,127 of the records measured on 2026-10-05, and
    it made the contradicting fallback text ("KC1 not evaluated") the only
    reason a KC door ever persisted.

    What the record owes now: the same four fields, same values, plus the
    comparison that produced the state, the arm of its owner's rule that ran,
    the scale the pair is measured in, and whether it replays. NO VERDICT
    MOVED — the states below are the states the struck assertion expected.
    """
    from adaptive_apex.research.robustness_gate import door_records, assemble
    v = assemble(observations=40, min_track_record=30.0, plateau_passed=True,
                 median_lag_bars=2.0, median_hold_bars=5.0,
                 resampled_p95_drawdown=None, drawdown_limit=None,
                 cost_sr_per_year=0.2, family_cost_ceiling=0.5,
                 kc1_pass=True, kc1_ratio=1.2, kc2_pass=None, kc2_ratio=None,
                 kc3_pass=None)
    rec = door_records(v.doors)
    ss = rec["sample_sufficiency"]
    assert (ss["state"], ss["value"], ss["threshold"]) == ("PASSED", 40.0, 30.0)
    assert ss["reason"] == "40 observations against a MinTRL of 30"
    assert (ss["comparison"], ss["branch"], ss["scale"]) == (">=", "mintrl",
                                                             "observations")
    assert ss["replays"] is True
    assert "MinTRL" in ss["reason"]
    # a reason on a PASS, on every door, is the whole of the change
    assert all(r["reason"].strip() for r in rec.values()), rec
    # AMENDED 2026-10-08 (addendum 622, CL-02): drawdown_envelope is a
    # RETIRED record, serialised by the same function from `retired_doors`.
    ret = door_records(v.retired_doors)
    assert ret["drawdown_envelope"]["value"] is None and ret["drawdown_envelope"]["state"] == "CANNOT_EVALUATE"
    assert "drawdown_envelope" not in rec
    assert rec["parameter_plateau"]["value"] is None and rec["parameter_plateau"]["state"] == "PASSED"
    # no pair by construction reads `replays: None`, never False: "cannot be
    # replayed" and "replayed and disagreed" are different facts.
    assert rec["parameter_plateau"]["replays"] is None
    assert rec["parameter_plateau"]["comparison"] is None
    # a caller that supplies no KC record is MARKED, never read as verified
    assert rec["kc1_risk_gate"]["branch"] == "undeclared"
    assert rec["kc1_risk_gate"]["comparison"] is None
    # ~~len(rec) == 8~~ — seven doors since addendum 622 (CL-02)
    assert set(rec) == {d.name for d in v.doors} and len(rec) == 7


def test_door_records_keep_no_non_finite_figure():
    """The first live rows (2026-09-19) carried a MinTRL of inf, which json
    serialises as the non-standard token Infinity."""
    from adaptive_apex.research.robustness_gate import door_records, assemble
    v = assemble(observations=2281, min_track_record=float("inf"), plateau_passed=True,
                 median_lag_bars=0.0, median_hold_bars=9.0,
                 resampled_p95_drawdown=0.05, drawdown_limit=0.049,
                 cost_sr_per_year=None, family_cost_ceiling=None,
                 kc1_pass=None, kc1_ratio=None, kc2_pass=None, kc2_ratio=None,
                 kc3_pass=None)
    rec = door_records(v.doors)
    assert rec["sample_sufficiency"]["threshold"] is None
    assert rec["sample_sufficiency"]["state"] == "FAILED"
    assert "inf" in rec["sample_sufficiency"]["reason"]
    assert "Infinity" not in json.dumps(rec)
