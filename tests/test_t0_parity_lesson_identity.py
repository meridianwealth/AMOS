"""F32b: ONE data revision is ONE lesson, forever.

The T0-parity lesson id was keyed on the day the CHECK ran, so one
revision minted a new lesson every cycle. Measured 2026-10-01 on the real
ledger: `data/forward/lessons.jsonl` carried **427 `data_revision` rows
across 15 distinct ids**, every one `T0-PARITY-S-BG-7685-<a run day>`, for
a SINGLE flip on 2026-09-11 — one of them filed 88 times. F20's dedupe
(2026-09-28) works and is not the gap: every id minted since reads REAL
once and SEEN after. It simply cannot collapse ids that are genuinely
different.

The id is now keyed on the FLIPPED DATE. The lesson's `date` deliberately
is NOT — see `test_the_lesson_date_is_the_detection_date_not_the_flip`,
which is the hazard that choice avoids and the reason it is written down.
"""

import json
import os

import pytest

from adaptive_apex.testing.lesson_filing import REAL, SEEN
from adaptive_apex.testing.t0_parity import REVISION_WINDOW, run_parity

SID = "S-F32B"
DAYS = [f"2026-09-{d:02d}" for d in range(1, 13)]


def _series(upto):
    """(date, price) bars. `buy_and_hold` recomputes signal 1 on every bar,
    so a seeded recorded signal of 0 IS a vendor revision."""
    return [(d, 100.0 + i) for i, d in enumerate(DAYS[:upto])]


def _seed_parity(path, flipped_days, upto):
    """Recorded history: signal 1 everywhere except `flipped_days`, which
    recompute to 1 and so read as flips."""
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8") as fh:
        for d in DAYS[:upto]:
            fh.write(json.dumps({
                "strategy_id": SID, "data_date": d,
                "signal": 0 if d in flipped_days else 1,
                "spec_hash": "h", "verdict": "PARITY_OK", "flips": []}) + "\n")


def _rows(path):
    if not os.path.exists(path):
        return []
    return [json.loads(l) for l in
            open(path, encoding="utf-8").read().splitlines() if l.strip()]


def _run(root, *, flipped, upto, run_on):
    parity = os.path.join(root, "data/tester/t0_parity.jsonl")
    lessons = os.path.join(root, "data/forward/lessons.jsonl")
    frozen = os.path.join(root, "data/tester/frozen.jsonl")
    if not os.path.exists(parity):
        _seed_parity(parity, flipped, len(DAYS))
    return run_parity(parity, frozen, strategy_id=SID,
                      family="buy_and_hold", instrument="X.US",
                      params={}, spec_hash="h", series=_series(upto),
                      lessons_path=lessons, run_on=run_on)


def _lessons(root):
    return [r for r in _rows(os.path.join(root, "data/forward/lessons.jsonl"))
            if r.get("cause") == "data_revision"]


# ---- the defect, and the fix in one measurement -------------------------

def test_one_revision_is_one_lesson_however_many_cycles_run(tmp_path):
    root = str(tmp_path)
    flip_day = DAYS[4]
    data_dates = []
    for i in range(5, len(DAYS)):
        r = _run(root, flipped={flip_day}, upto=i + 1,
                 run_on=f"2026-10-{i:02d}")
        assert r["verdict"] == "DEFECT_DATA_REVISION"
        data_dates.append(r["data_date"])

    les = _lessons(root)
    ids = {r["lesson_id"] for r in les}
    # the SHAPE of the defect: the check ran on many distinct data dates...
    assert len(set(data_dates)) == len(data_dates) >= 7
    # ...and yet there is exactly ONE lesson, keyed on the flipped date
    assert ids == {f"T0-PARITY-{SID}-{flip_day}"}, ids
    assert sum(1 for r in les if r["kind"] == REAL) == 1
    assert sum(1 for r in les if r["kind"] == SEEN) == len(les) - 1
    # and the id does not carry any of the days the check ran on
    only = ids.pop()
    assert not any(d in only for d in data_dates)


def test_the_id_names_the_flip_and_the_row_records_it(tmp_path):
    root = str(tmp_path)
    flip_day = DAYS[3]
    _run(root, flipped={flip_day}, upto=len(DAYS), run_on="2026-10-01")
    real = [r for r in _lessons(root) if r["kind"] == REAL]
    assert len(real) == 1
    assert real[0]["lesson_id"].endswith(flip_day)
    assert real[0]["flipped_on"] == flip_day
    assert flip_day in real[0]["statement"]
    # ~~assert str(REVISION_WINDOW) in real[0]["statement"]~~ — retired
    # 2026-11-03 by R-CL490-2 (ledger addendum 1052): the verdict checks every
    # recorded signal, so the statement names that scope and its count; the
    # window's wording returns only under the one-word revert.
    from adaptive_apex.testing import t0_parity as _t0
    assert _t0.VERDICT_SCOPE == "every_recorded"
    assert "recorded signal(s) checked" in real[0]["statement"]
    assert f"{REVISION_WINDOW}-bar window" not in real[0]["statement"]


def test_two_revisions_on_different_dates_are_two_lessons(tmp_path):
    """A count in one statement cannot be closed per revision; two
    revision events get two lessons, each closable on its own evidence."""
    root = str(tmp_path)
    a, b = DAYS[3], DAYS[6]
    for i in (9, 10, 11):
        _run(root, flipped={a, b}, upto=i + 1, run_on=f"2026-10-{i:02d}")
    ids = {r["lesson_id"] for r in _lessons(root)}
    assert ids == {f"T0-PARITY-{SID}-{a}", f"T0-PARITY-{SID}-{b}"}, ids
    real = [r for r in _lessons(root) if r["kind"] == REAL]
    assert len(real) == 2
    assert {r["flipped_on"] for r in real} == {a, b}


# ---- THE HAZARD the date choice avoids ----------------------------------

def test_the_lesson_date_is_the_detection_date_not_the_flip(tmp_path):
    """`lesson_resolution` closes a `data_revision` lesson on a parity row
    whose `data_date` is AFTER the lesson's own date. The revision window
    is 30 bars, so a flip discovered LATE sits behind PARITY_OK rows that
    were written before anyone noticed it. Dating the lesson at the flip
    would close it on that stale evidence.

    This test asserts both directions: the shipped lesson does not resolve,
    and a lesson dated at the flip DOES — which is what makes the first
    assertion a measurement rather than a hope.
    """
    from adaptive_apex.testing import lesson_resolution as lr
    root = str(tmp_path)
    flip_day = DAYS[1]                      # discovered late: day 2 of 12
    r = _run(root, flipped={flip_day}, upto=len(DAYS), run_on="2026-10-01")
    detected_on = r["data_date"]
    assert detected_on > flip_day

    real = [x for x in _lessons(root) if x["kind"] == REAL]
    assert len(real) == 1
    assert real[0]["date"] == detected_on         # NOT flip_day
    assert real[0]["flipped_on"] == flip_day

    # PARITY_OK rows dated after the FLIP exist, and are stale evidence
    parity = _rows(os.path.join(root, "data/tester/t0_parity.jsonl"))
    stale = [p for p in parity
             if p["verdict"] == "PARITY_OK" and p["data_date"] > flip_day]
    assert stale, "the hazard needs stale OK rows to exist"

    out = lr.append_resolutions(root, "2026-10-02")
    resolved = {x["lesson_id"] for x in
                _rows(os.path.join(root, lr.RESOLUTIONS))}
    assert real[0]["lesson_id"] not in resolved, out

    # the counterfactual: the same lesson dated at the flip DOES close on
    # that stale row, which is precisely why the date was left alone
    with open(os.path.join(root, "data/forward/lessons.jsonl"), "a",
              encoding="utf-8") as fh:
        fh.write(json.dumps(dict(real[0], lesson_id="T0-PARITY-COUNTERFACT",
                                 date=flip_day, filed_on=flip_day)) + "\n")
    lr.append_resolutions(root, "2026-10-03")
    resolved2 = {x["lesson_id"] for x in
                 _rows(os.path.join(root, lr.RESOLUTIONS))}
    assert "T0-PARITY-COUNTERFACT" in resolved2
    assert real[0]["lesson_id"] not in resolved2


def test_a_clean_run_files_no_lesson_at_all(tmp_path):
    root = str(tmp_path)
    r = _run(root, flipped=set(), upto=len(DAYS), run_on="2026-10-01")
    assert r["verdict"] == "PARITY_OK" and r["flips"] == []
    assert _lessons(root) == []


def test_a_second_cycle_on_the_same_day_files_nothing_new(tmp_path):
    root = str(tmp_path)
    _run(root, flipped={DAYS[4]}, upto=len(DAYS), run_on="2026-10-01")
    n = len(_lessons(root))
    _run(root, flipped={DAYS[4]}, upto=len(DAYS), run_on="2026-10-01")
    assert len(_lessons(root)) == n
