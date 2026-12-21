"""F118 / CL-1094 (session A4, 2026-12-21): five step-4 result gates on settled rows enter R-CL958-1's class
(RATIFIED, addendum 1542 item 16), each on exactly the clauses its committed recorded run reads RED.

RED plants: each gate's real output of 2026-12-21 (tests/fixtures/cl958_gate_outputs/, run at 17232239) reads
ACCEPTED. On HEAD before the build none of the five has an entry, so each FAILS ("no accepted-RED entry").
GREEN twins (the rule still bites): a clause outside the recorded set, a failed plant, an unreadable print and a
verdict its own clauses contradict each FAIL. And each entry's clauses are re-read from its committed record, so
an entry cannot drift from the run it cites.
"""
import json
import re
from pathlib import Path

import pytest

from adaptive_apex.governance import accepted_reds as ar

ROOT = Path(__file__).resolve().parents[1]
RUNS = ROOT / "tests" / "fixtures" / "cl958_gate_outputs"

GATES = {
    "scripts/mc_cl1006_calibration_bytes.py": "cl1006_calibration_bytes.txt",
    "scripts/mc_cl910_fresh_step4.py": "cl910_fresh_step4.txt",
    "scripts/mc_cl910_registration_options.py": "cl910_registration_options.txt",
    "scripts/mc_cl955_turnover_basis.py": "cl955_turnover_basis.txt",
    "scripts/mc_cl973_1_extent.py": "cl973_1_extent.txt",
}


def _today(gate: str) -> str:
    return (RUNS / Path(gate).name.replace(".py", ".txt")).read_text(encoding="utf-8")


def _judge(gate: str, out: str):
    return ar.judge(gate, {"verdict": "RED", "red_clauses": ar.red_clauses(gate, out)})


# ------------------------------------------------------------------ RED plants: today's real output is accepted
@pytest.mark.parametrize("gate", sorted(GATES))
def test_plant_todays_red_of_a_settled_result_gate_reads_accepted(gate):
    ok, why = _judge(gate, _today(gate))
    assert ok, why
    assert "R-CL958-1" in why


# ------------------------------------------------------------------ the entry stands on its record, not on today
def _recorded_red(entry: ar.ClassEntry) -> set:
    rec = json.loads((ROOT / entry.record).read_text(encoding="utf-8"))
    if "runs" in rec:                                         # cl910 x2: one invariants dict per seed
        return {k for r in rec["runs"] for k, v in r["invariants"].items() if v is not True}
    if "criteria" in rec:                                     # cl955
        return {k for k, v in rec["criteria"].items() if v is not True}
    if "J1" in rec:                                           # cl973_1
        return {k for k in ("J1", "J2", "J3") if rec[k]["holds"] is not True}
    return {k for k, v in rec["invariants"].items() if v is not True}    # cl1006


@pytest.mark.parametrize("gate", sorted(GATES))
def test_each_entry_carries_exactly_its_recorded_runs_red_clauses(gate):
    e = ar.CLASS_ENTRIES[gate]
    assert e.settled in ar.CLASS_SETTLED
    assert (ROOT / e.record).is_file(), e.record
    assert set(e.clauses) == _recorded_red(e)
    assert gate in ar.ACCEPTED and ar.ACCEPTED[gate].ruling == "R-CL958-1"


# ------------------------------------------------------------------ GREEN twins: everything else still FAILS
def test_twin_cl1006_a_third_failed_invariant_fails_naming_it():
    out = _today("scripts/mc_cl1006_calibration_bytes.py").replace(
        "  OK   I3_CS_pass_on_every_append", "  FAIL I3_CS_pass_on_every_append").replace(
        "4 of 6 invariants hold", "3 of 6 invariants hold")
    ok, why = _judge("scripts/mc_cl1006_calibration_bytes.py", out)
    assert not ok and "I3_CS_pass_on_every_append" in why


def test_twin_cl1006_a_count_that_disagrees_with_the_lines_is_unreadable():
    out = _today("scripts/mc_cl1006_calibration_bytes.py").replace("4 of 6", "5 of 6")
    ok, why = _judge("scripts/mc_cl1006_calibration_bytes.py", out)
    assert not ok and ar.UNREADABLE in why


@pytest.mark.parametrize("gate,flip", [
    ("scripts/mc_cl910_fresh_step4.py", '"J1_recommended_beats_refusing_at_c6": true'),
    ("scripts/mc_cl910_registration_options.py", '"I2_pooled_level_holds": true'),
])
def test_twin_cl910_another_invariant_false_fails_naming_it(gate, flip):
    out = _today(gate).replace(flip, flip.replace("true", "false"), 1)
    ok, why = _judge(gate, out)
    assert not ok and flip.split('"')[1] in why


def test_twin_cl910_a_planted_run_or_a_missing_seed_is_unreadable():
    gate = "scripts/mc_cl910_fresh_step4.py"
    out = _today(gate)
    planted = out.replace('"plant": null', '"plant": "hindsight"', 1)
    assert not _judge(gate, planted)[0]
    one_seed = "\n".join(l for l in out.splitlines() if '"seed": 1243' not in l)
    ok, why = _judge(gate, one_seed)
    assert not ok and ar.UNREADABLE in why


def test_twin_cl955_a_failed_plant_or_a_third_criterion_fails():
    gate = "scripts/mc_cl955_turnover_basis.py"
    out = _today(gate)
    ok, why = _judge(gate, out.replace("plants [True, True, True]", "plants [True, False, True]"))
    assert not ok and "plant" in why
    ok, why = _judge(gate, out.replace("'T1': True", "'T1': False"))
    assert not ok and "T1" in why


def test_twin_cl973_a_plant_that_did_not_fail_is_outside_the_set():
    gate = "scripts/mc_cl973_1_extent.py"
    out = _today(gate)
    i = out.index('"fails_as_required": true')
    ok, why = _judge(gate, out[:i] + '"fails_as_required": false' + out[i + len('"fails_as_required": true'):])
    assert not ok and "plant" in why


def test_twin_cl973_an_early_refusal_with_no_record_is_unreadable():
    ok, why = _judge("scripts/mc_cl973_1_extent.py", "RED: the live tree has no SPY series\n")
    assert not ok and ar.UNREADABLE in why


@pytest.mark.parametrize("gate", sorted(GATES))
def test_twin_a_timeout_or_green_is_never_accepted(gate):
    e = ar.ACCEPTED[gate]
    assert not ar.judge(gate, {"verdict": "TIMEOUT", "red_clauses": None})[0]
    assert not ar.judge(gate, {"verdict": "GREEN", "red_clauses": sorted(e.clauses)})[0]
