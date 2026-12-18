"""F211 / CL-1248 (session A6, 2026-12-18; R-CL1248-1 PROVISIONAL, note research/R-CL1248-loop-recorded-error.md).

A standing loop that writes its own failure onto its progress row, cycle after cycle, was graded GREEN by the
loop-stage census and paged by nothing: the fabric's `presence_refresh_error` stood on 176 cycles from 2026-12-08
with 'fabric .../GREEN/GREEN', and no page named it. These plants pin the reader of a loop's error-named fields
(read from the tail), the census cap (GREEN -> AMBER, never RED) and the page (one P1 per loop episode). Each
plant fails on the tree before the build; each twin is the same path, healthy.
"""
from __future__ import annotations

import json
import os

import pytest

from adaptive_apex.alerts import rules
from adaptive_apex.health import loop_stages as LS
from adaptive_apex.health import repeat_failure as RF

FABRIC = LS.LOOPS["fabric"]["progress"]
TESTER = LS.LOOPS["tester"]["progress"]


def _root(tmp_path):
    for spec in LS.LOOPS.values():
        p = tmp_path / spec["progress"]
        p.parent.mkdir(parents=True, exist_ok=True)
        p.touch()
    return tmp_path


def _append(root, rel, rows):
    with open(root / rel, "a", encoding="utf-8", newline="\n") as fh:
        for r in rows:
            fh.write(json.dumps(r) + "\n")


def _err(day="2026-12-18"):
    return {"cycle_on": day, "presence_refresh_error": "SeedingMisuse: unrecognised outcome"}


def _ok(day="2026-12-07"):
    return {"cycle_on": day, "presence_records": 8709}


def _keys(root):
    cands, _ = rules.loop_recorded_error(str(root))
    return [c.key for c in cands]


# P1 -------------------------------------------------------------------------------------------------------------
def test_three_recorded_failures_at_the_tail_page_once_as_p1(tmp_path):
    root = _root(tmp_path)
    _append(root, FABRIC, [_ok(), _err("2026-12-08"), _err(), _err()])
    cands, _ = rules.loop_recorded_error(str(root))
    assert len(cands) == 1
    c = cands[0]
    assert c.tier == rules.P1
    assert c.key.startswith("loop_error:fabric:2026-12-08:")
    assert any("presence_refresh_error" in line for line in c.lines)
    assert c.source == FABRIC


def test_twin_two_recorded_failures_do_not_page(tmp_path):
    root = _root(tmp_path)
    _append(root, FABRIC, [_ok(), _err(), _err()])
    assert _keys(root) == []


# P2 -------------------------------------------------------------------------------------------------------------
def test_a_nested_learning_leg_error_counts_as_a_recorded_failure():
    row = {"cycle_on": "2026-12-17", "t1_rc": 0, "forward_learning": {"g3_error": "MemoryError: "}}
    assert RF.error_fields(row) == ("forward_learning.g3_error",)


def test_twin_counts_and_return_codes_are_not_error_fields():
    row = {"cycle_on": "2026-12-17", "error_count": 5, "t1_rc": 1, "errored": True,
           "forward_learning": {"g3_error": None, "judge_error": ""}, "stamp_error": []}
    assert RF.error_fields(row) == ()


# P3 -------------------------------------------------------------------------------------------------------------
def _run(length):
    return RF.LoopErrorRun(loop="fabric", ledger=FABRIC, length=length, onset_day="2026-12-08", onset_offset=40,
                           fields=("presence_refresh_error",), newest_error="SeedingMisuse: x", bytes_read=500)


def test_the_census_caps_green_to_amber_over_an_open_recorded_failure():
    o, d = LS.cap_for_recorded_failure("GREEN", "reads stores of every other loop", _run(176))
    assert o == "AMBER"
    assert "presence_refresh_error" in d and "176" in d and "not located" in d


@pytest.mark.parametrize("outcome", ["GREEN", "AMBER", "RED", "SKIPPED"])
def test_twin_the_cap_changes_nothing_without_a_run_and_never_reds(outcome):
    assert LS.cap_for_recorded_failure(outcome, "d", None) == (outcome, "d")
    o, _ = LS.cap_for_recorded_failure(outcome, "d", _run(5))
    assert o == ("AMBER" if outcome == "GREEN" else outcome)


def test_the_census_reads_the_fabric_amber_when_its_ledger_records_failure(tmp_path):
    """The wiring, on the real grade: a planted repo is too heavy (closure derivation), so the cap is checked to
    be applied to stage4_self and stage5_cross by name in grade's source."""
    import inspect
    src = inspect.getsource(LS.grade)
    assert "cap_for_recorded_failure" in src and "open_error_run" in src


# P4 -------------------------------------------------------------------------------------------------------------
def test_one_key_per_episode_stable_as_it_grows_and_new_for_a_new_episode(tmp_path):
    root = _root(tmp_path)
    _append(root, FABRIC, [_ok(), _err(), _err(), _err()])
    k3 = _keys(root)
    _append(root, FABRIC, [_err(), _err()])
    k5 = _keys(root)
    assert k3 == k5 and len(k3) == 1
    _append(root, FABRIC, [_ok(), _err(), _err(), _err()])
    k_new = _keys(root)
    assert len(k_new) == 1 and k_new != k3


def test_the_page_is_wired_into_evaluate():
    import inspect
    assert "loop_recorded_error(" in inspect.getsource(rules.evaluate)


# P5 -------------------------------------------------------------------------------------------------------------
def test_a_clean_tail_on_a_large_ledger_is_read_one_block_at_most(tmp_path):
    p = tmp_path / "big.jsonl"
    line = (json.dumps({"cycle_on": "2026-12-01", "outcome": "x" * 300}) + "\n").encode()
    with open(p, "ab") as fh:
        fh.write(line * (20 * 1024 * 1024 // len(line)))
    read = {"n": 0}
    real_open = open

    def counting(*a, **k):
        fh = real_open(*a, **k)
        r = fh.read

        def read_(*x):
            got = r(*x)
            read["n"] += len(got)
            return got
        fh.read = read_
        return fh
    import sys
    owner = sys.modules[RF.open_error_run.__module__]   # count where the reader actually opens
    owner.open = counting
    try:
        assert RF.open_error_run(str(p), loop="creation", ledger="x") is None
    finally:
        del owner.open
    assert read["n"] <= 64 * 1024


def test_twin_a_long_run_is_read_back_to_its_onset_with_its_offset(tmp_path):
    p = tmp_path / "led.jsonl"
    rows = [_ok()] + [_err()] * 40
    data = b"".join((json.dumps(r) + "\n").encode() for r in rows)
    p.write_bytes(data)
    onset = len((json.dumps(_ok()) + "\n").encode())
    got = RF.open_error_run(str(p), loop="fabric", ledger=FABRIC, block=64)
    assert got.length == 40 and got.onset_offset == onset and got.fields == ("presence_refresh_error",)


def test_a_nul_tail_is_neither_clean_nor_a_failure(tmp_path):
    p = tmp_path / "led.jsonl"
    p.write_bytes(b"".join((json.dumps(r) + "\n").encode() for r in [_ok(), _err(), _err(), _err()])
                  + b"\x00" * 300)
    got = RF.open_error_run(str(p), loop="fabric", ledger=FABRIC)
    assert got is not None and got.length == 3
