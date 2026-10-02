"""Two repairs found by RUNNING the re-base, 2026-10-02 (ledger addendum 493).

**1. A real parity run could not record its verdict for a data date already
on the ledger.** `run_parity` appended only `if data_date not in prior`, so
the first run for a date wrote its verdict and every later run computed one
and discarded it. Measured: the re-base of S-BG-7685's 2026-09-11 bar ran,
the replay recomputed PARITY_OK for all 15 strategies, and **c34 stayed
RED** — its newest row for that strategy was `2026-10-01
DEFECT_DATA_REVISION`, written the day before, and the confirming run wrote
nothing.

That DEFEATED a pinned ruling rather than implementing it. Addendum 478
chose `data_date` ordering deliberately — *"Grading by ledger order would
turn c34 green the instant a re-base was written, before any run had
confirmed the flip was gone; grading by data_date waits for the next real
parity run"* — and promised *"the verdict can now RECOVER, once the re-base
is run."* The guard is what silenced the next real parity run.

**2. `resolve()` emitted one resolution per lesson ROW, not per LESSON.**
Measured on the first real run: **424 rows for 15 distinct lessons**, the
per-id counts mirroring the legacy REAL-row counts exactly (88, 75, 36 …).
Its own docstring says *"a resolution row per REAL lesson"*. The dedupe was
against ids already on the STORE, which catches a second run and not a
first.

THE TRAP IN THE FIRST FIX, designed around rather than discovered: a
superseding row must NEVER rewrite the stored `signal`. That value is the
point-in-time record of what the rule produced when the date was the newest
bar, and the flip detection compares today's recomputation against it.
Rewriting it would make every vendor restatement heal itself on the next
run and erase the only evidence one happened. A signal changes by
`scripts/t0_rebase.py` alone, which is an operator act.
"""

import json
import os

import pytest

from adaptive_apex.testing import lesson_resolution as lr
from adaptive_apex.testing.t0_parity import run_parity

SID = "S-SUP"
DAYS = [f"2026-09-{d:02d}" for d in range(1, 13)]


def _series(upto):
    return [(d, 100.0 + i) for i, d in enumerate(DAYS[:upto])]


def _rows(path):
    if not os.path.exists(path):
        return []
    return [json.loads(l) for l in
            open(path, encoding="utf-8").read().splitlines() if l.strip()]


def _seed(path, flipped, upto):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8") as fh:
        for d in DAYS[:upto]:
            fh.write(json.dumps({
                "strategy_id": SID, "data_date": d,
                "signal": 0 if d in flipped else 1, "spec_hash": "h",
                "verdict": "PARITY_OK", "flips": []}) + "\n")


def _run(root, *, flipped, upto, run_on, seed=False):
    parity = os.path.join(root, "data/tester/t0_parity.jsonl")
    frozen = os.path.join(root, "data/tester/frozen.jsonl")
    if seed:
        _seed(parity, flipped, upto)
    return run_parity(parity, frozen, strategy_id=SID,
                      family="buy_and_hold", instrument="X.US", params={},
                      spec_hash="h", series=_series(upto),
                      lessons_path=os.path.join(root,
                                                "data/forward/lessons.jsonl"),
                      run_on=run_on)


# ---- 1. a later run may supersede a stale verdict -----------------------

def test_a_changed_verdict_appends_a_superseding_row(tmp_path):
    root = str(tmp_path)
    parity = os.path.join(root, "data/tester/t0_parity.jsonl")
    flip = DAYS[4]
    # a run that FINDS the flip: writes DEFECT for the newest date
    _run(root, flipped={flip}, upto=len(DAYS), run_on="2026-10-01", seed=True)
    rows = [r for r in _rows(parity) if r["data_date"] == DAYS[-1]]
    assert rows and rows[-1]["verdict"] == "DEFECT_DATA_REVISION"

    # the operator re-bases: the recorded signal for the flipped date is
    # corrected, so the flip no longer exists
    with open(parity, "a", encoding="utf-8") as fh:
        fh.write(json.dumps({
            "strategy_id": SID, "data_date": flip, "signal": 1,
            "spec_hash": "h", "verdict": "PARITY_OK", "flips": [],
            "rebased": {"from_recorded": 0, "to": 1}}) + "\n")

    # the CONFIRMING run, same data date, must now be able to speak
    r = _run(root, flipped={flip}, upto=len(DAYS), run_on="2026-10-02")
    assert r["verdict"] == "PARITY_OK"
    newest = [x for x in _rows(parity) if x["data_date"] == DAYS[-1]][-1]
    assert newest["verdict"] == "PARITY_OK"
    assert newest["checked_on"] == "2026-10-02"
    assert newest["supersedes"]["previous_verdict"] == "DEFECT_DATA_REVISION"


def test_the_superseding_row_never_rewrites_the_recorded_signal(tmp_path):
    """THE TRAP. If a supersede carried the recomputed signal, every vendor
    restatement would heal itself on the next run and the evidence of the
    restatement would be gone."""
    root = str(tmp_path)
    parity = os.path.join(root, "data/tester/t0_parity.jsonl")
    flip = DAYS[-1]                      # the NEWEST date is the flipped one
    _run(root, flipped={flip}, upto=len(DAYS), run_on="2026-10-01", seed=True)
    first = [x for x in _rows(parity) if x["data_date"] == flip][-1]
    recorded = first["signal"]

    # a second run on the same date, no re-base: the flip is still there, so
    # the verdict is unchanged and NOTHING is appended
    before = len(_rows(parity))
    _run(root, flipped={flip}, upto=len(DAYS), run_on="2026-10-02")
    assert len(_rows(parity)) == before

    # force a verdict change WITHOUT a re-base by clearing the prior flip,
    # and assert the signal is carried over rather than recomputed
    with open(parity, "a", encoding="utf-8") as fh:
        fh.write(json.dumps({
            "strategy_id": SID, "data_date": DAYS[4], "signal": 1,
            "spec_hash": "h", "verdict": "PARITY_OK", "flips": []}) + "\n")
    _run(root, flipped={DAYS[4]}, upto=len(DAYS), run_on="2026-10-03")
    newest = [x for x in _rows(parity) if x["data_date"] == flip][-1]
    if "supersedes" in newest:
        assert newest["signal"] == recorded, "the PIT signal was rewritten"
        assert newest["supersedes"]["signal_carried_over"] == recorded


def test_an_identical_verdict_appends_nothing_so_a_rerun_never_stacks(tmp_path):
    """What the original guard was protecting, and it is kept."""
    root = str(tmp_path)
    parity = os.path.join(root, "data/tester/t0_parity.jsonl")
    _run(root, flipped=set(), upto=len(DAYS), run_on="2026-10-01", seed=True)
    n = len(_rows(parity))
    for day in ("2026-10-02", "2026-10-03", "2026-10-04"):
        _run(root, flipped=set(), upto=len(DAYS), run_on=day)
    assert len(_rows(parity)) == n


def test_checked_on_is_distinct_from_the_data_date(tmp_path):
    """A parity verdict is a statement about a RUN, not about a bar. The row
    carried only `data_date`, which conflated the two."""
    root = str(tmp_path)
    parity = os.path.join(root, "data/tester/t0_parity.jsonl")
    _run(root, flipped={DAYS[4]}, upto=len(DAYS), run_on="2026-10-01",
         seed=True)
    newest = _rows(parity)[-1]
    assert newest["data_date"] == DAYS[-1] == "2026-09-12"
    assert newest["checked_on"] == "2026-10-01"
    assert newest["data_date"] != newest["checked_on"]


# ---- 2. a lesson resolves ONCE -----------------------------------------

def _lesson(lid, *, date, sid="S1", cause="data_revision", kind="REAL"):
    return {"lesson_id": lid, "kind": kind, "cause": cause,
            "strategy_id": sid, "date": date}


def test_a_lesson_filed_many_times_resolves_once():
    """424 rows for 15 lessons, measured. The per-id counts mirrored the
    legacy REAL-row counts exactly."""
    lessons = [_lesson("L1", date="2026-09-12")] * 88 \
        + [_lesson("L2", date="2026-09-13")] * 36
    parity = [{"strategy_id": "S1", "data_date": "2026-09-20",
               "verdict": "PARITY_OK"}]
    out = lr.resolve(lessons, [], parity, [])
    ids = {r["lesson_id"] for r in out["resolved"]}
    assert len(out["resolved"]) == len(ids) == 2, out["resolved"]


def test_the_count_equals_the_distinct_lesson_count_for_every_cause():
    lessons = ([_lesson("D1", date="2026-09-12")] * 5
               + [_lesson("I1", date="2026-09-12", cause="intake_mismatch")] * 7
               + [_lesson("P1", date="2026-09-12", kind="PLACEHOLDER")] * 3)
    parity = [{"strategy_id": "S1", "data_date": "2026-09-20",
               "verdict": "PARITY_OK"}]
    reg = [{"strategy_id": "S1", "verified_on": "2026-09-13"}]
    out = lr.resolve(lessons, [], parity, reg)
    ids = {r["lesson_id"] for r in out["resolved"]}
    assert len(out["resolved"]) == len(ids)
    assert ids == {"D1", "I1"}            # the placeholder never resolves


def test_a_repeat_does_not_also_count_as_open():
    """A deduped repeat must not fall through to the open tally either."""
    lessons = [_lesson("L1", date="2026-09-12")] * 10
    parity = [{"strategy_id": "S1", "data_date": "2026-09-20",
               "verdict": "PARITY_OK"}]
    out = lr.resolve(lessons, [], parity, [])
    assert len(out["resolved"]) == 1
    assert out["open"] == 0


def test_an_unresolvable_lesson_filed_many_times_is_ONE_open_lesson():
    """One pass per LESSON for the open tally too. The first spelling of this
    pin asserted `open == 4` for four copies — which would have pinned the
    same row-vs-id inflation as correct, on the other side of the branch."""
    lessons = [_lesson("L9", date="2026-09-12")] * 4
    out = lr.resolve(lessons, [], [], [])          # no parity -> unresolvable
    assert out["resolved"] == []
    assert out["open"] == 1


def test_resolved_plus_open_equals_the_distinct_real_lessons():
    """THE BALANCE, which is the cleanest statement of the fix. Every REAL
    lesson is counted exactly once, as resolved or as open, never as both
    and never twice.

    On the live ledger, 2026-10-02: resolved 29 + open 32 = 61 = the
    distinct REAL lesson ids. Before the fix it read 424 + 537 = 961
    against the same 61 lessons.
    """
    lessons = ([_lesson("A", date="2026-09-12")] * 9        # resolvable
               + [_lesson("B", date="2026-09-12")] * 4      # resolvable
               + [_lesson("C", date="2026-09-25")] * 7      # too late: open
               + [_lesson("D", date="2026-09-12", cause="mystery")] * 3)
    parity = [{"strategy_id": "S1", "data_date": "2026-09-20",
               "verdict": "PARITY_OK"}]
    out = lr.resolve(lessons, [], parity, [])
    distinct_real = {x["lesson_id"] for x in lessons if x["kind"] == "REAL"}
    assert len(out["resolved"]) + out["open"] == len(distinct_real) == 4
    assert {r["lesson_id"] for r in out["resolved"]} == {"A", "B"}
    assert out["unruled"] == ["mystery"]
