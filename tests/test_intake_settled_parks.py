"""A DECIDED park is not a defect (2026-09-07, the watcher's
intake-starvation finding): the authority still wins — nothing admits —
but the park is recorded ONCE, files no lesson row, stops re-reporting,
and lifts by itself the day the authority stops saying parked.

Rewritten 2026-09-18 when the authority moved from the scorecard
workbook to the creation loop's pass ledger. The park is now DERIVED
from the ledger — a duplicate re-ask of an identical (family,
instrument) is one strategy, addendum 141 — rather than read from a
cell, so these tests build a ledger where they used to build a book.
The behaviour they pin is unchanged, deliberately: same park, recorded
once, same quiet, same lift."""

import importlib.util
import json
import pathlib

import pytest

from adaptive_apex.research.trial_registry import Trial, TrialType, register
from adaptive_apex.testing.intake import IntakeHalted, IntakeParked, verify

#: the row that makes S-T-001 a DUPLICATE re-ask, and so parks it
FIRST_CLAIM = {"strategy_id": "S-T-000", "family": "breakout",
               "instrument": "AMD.US", "final_pass": True,
               "batch_id": "BG-S-T-000"}


def _ledger(tmp_path, rows, name="bg_passes.jsonl"):
    """The pass ledger, in the order the creation loop wrote it —
    order is what decides a duplicate."""
    p = tmp_path / name
    with p.open("w", encoding="utf-8") as fh:
        for r in rows:
            fh.write(json.dumps(r) + "\n")
    return p


def _pool(tmp_path, sid="S-T-001"):
    p = tmp_path / "pool.jsonl"
    register(p, Trial(
        trial_id=sid, date="2026-08-30", trial_type=TrialType.EPISODE,
        strategy_id=sid, family="breakout",
        instrument_bar_size="AMD.US 1d",
        basis="spawned from shape breakout; convention cutoff 2026-08-25; "
              "origin mechanism-cited; E-fields frozen at spawn"))
    return p


FEED = {"strategy_id": "S-T-001", "family": "breakout",
        "instrument": "AMD.US", "final_pass": True,
        "batch_id": "BG-S-T-001"}


def test_parked_raises_intake_parked_and_files_no_lesson(tmp_path):
    pool = _pool(tmp_path)
    led = _ledger(tmp_path, [FIRST_CLAIM, FEED])
    lessons = tmp_path / "lessons.jsonl"
    with pytest.raises(IntakeParked, match="settled decision"):
        verify(FEED, pool_path=pool, passes_path=led,
               verified_on="2026-09-07", lessons_path=lessons)
    assert not lessons.exists()      # a decision is not a defect to file


def test_parked_still_refuses_admission_for_undistinguishing_callers(tmp_path):
    pool = _pool(tmp_path)
    led = _ledger(tmp_path, [FIRST_CLAIM, FEED])
    with pytest.raises(IntakeHalted):    # subclass: authority still wins
        verify(FEED, pool_path=pool, passes_path=led,
               verified_on="2026-09-07")


def test_other_disagreements_still_halt_loudly_with_lessons(tmp_path):
    pool = _pool(tmp_path)
    led = _ledger(tmp_path, [{**FEED, "final_pass": False}])
    lessons = tmp_path / "lessons.jsonl"
    with pytest.raises(IntakeHalted, match="not passed"):
        verify(FEED, pool_path=pool, passes_path=led,
               verified_on="2026-09-07", lessons_path=lessons)
    assert lessons.exists()          # a real defect still files


# ---- the sweep: record once, quiet thereafter, lifts on passed ------------

def _loop_tester():
    spec = importlib.util.spec_from_file_location(
        "loop_tester_under_test",
        pathlib.Path("scripts/loop_tester.py"))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def _pool_for(tmp_path, sids):
    """A spawn pool registering EVERY id the sweep will walk.

    The sweep reads the whole ledger, so a fixture that registers only
    the strategy under test makes the OTHER rows halt for want of a
    spawn record — a real refusal, but not the one these tests are
    about."""
    p = tmp_path / "pool_multi.jsonl"
    for sid in sids:
        register(p, Trial(
            trial_id=sid, date="2026-08-30",
            trial_type=TrialType.EPISODE, strategy_id=sid,
            family="breakout", instrument_bar_size="AMD.US 1d",
            basis="spawned from shape breakout; convention cutoff "
                  "2026-08-25; origin mechanism-cited; E-fields frozen "
                  "at spawn"))
    return p


def _wire(mod, tmp_path, rows):
    """Point the loop at a synthetic ledger. `rows` ARE the ledger now —
    there is no second record to disagree with it."""
    mod.PASSES = _ledger(tmp_path, rows)
    mod.POOL = _pool_for(tmp_path,
                         [str(r["strategy_id"]) for r in rows])
    mod.REGISTRY = tmp_path / "registry.jsonl"
    mod.LESSONS = tmp_path / "lessons.jsonl"
    mod.SETTLED_PARKS = tmp_path / "settled_parks.jsonl"


def test_sweep_records_park_once_then_goes_quiet(tmp_path):
    mod = _loop_tester()
    _wire(mod, tmp_path, [FIRST_CLAIM, FEED])
    s1 = mod.intake_sweep("2026-09-07")
    assert s1["parked_settled"] and not s1["halted"]
    assert mod.SETTLED_PARKS.exists()
    s2 = mod.intake_sweep("2026-09-08")
    assert s2["parked_settled"] == [] and s2["halted"] == []
    rows = [l for l in mod.SETTLED_PARKS.read_text(
        encoding="utf-8").splitlines() if l.strip()]
    assert len(rows) == 1            # once means once


def test_park_lifts_by_itself_when_the_ledger_stops_deriving_it(tmp_path):
    """THE REGRESSION GUARD for the authority move. A park is derived,
    never stored, so withdrawing the earlier claim on the spec lifts it.
    A draft that read `settled_parks.jsonl` as a STATUS made the park
    permanent and this test failed against it."""
    mod = _loop_tester()
    _wire(mod, tmp_path, [FIRST_CLAIM, FEED])
    mod.intake_sweep("2026-09-07")   # settles the park
    # the authority changes its word: S-T-001 is now the only claim
    mod.PASSES = _ledger(tmp_path, [FEED], name="lifted.jsonl")
    s = mod.intake_sweep("2026-09-08")
    assert s["admitted"] == ["S-T-001"]


def test_genuine_halts_unaffected_by_the_park_path(tmp_path):
    mod = _loop_tester()
    _wire(mod, tmp_path, [{**FEED, "final_pass": False}])
    s = mod.intake_sweep("2026-09-07")
    assert s["halted"] and s["parked_settled"] == []
    assert mod.LESSONS.exists()      # real defects still file lessons
