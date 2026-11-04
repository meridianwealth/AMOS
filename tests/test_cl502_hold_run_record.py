"""CL-502 (F09 LOOP-RECORD-UNTIMED): the hold judge's rows carry F09's run
record and the hold judgement is journaled write-ahead, as the timing judge's
have been since addendum 693.

On 2026-11-03 none of the 204 `HOLD-*` judged rows (34 passes, 170 failures)
carried `record` or `batch_id`, the run journal held no hold event, and
`tools/judgement_record.py` raised KeyError on the first hold row — the one
reader of the creation loop's count could not run. Built: the premium stage
journals each hold judgement through `loop_record.Judgement` (the class the
timing judge's decorator now also writes through), the intent BEFORE the
nomination is registered; its row carries `batch_id` and `record`; and the
reader counts both judges, keyed by `batch_id` or a pre-CL-502 row's
`strategy_id`.

The judge (`hold_route.judge_hold`) is stubbed to a fixed PASS, as in
`tests/test_cl503_hold_cost_record.py`: these tests pin the RECORD. Hermetic
(tmp_path cache and stores).
"""
from __future__ import annotations

import json
import math
import pathlib

import pytest

from adaptive_apex.data_vendors import market_data as md
from adaptive_apex.research import hold_route as hr
from adaptive_apex.research import judgement_record as jr
from adaptive_apex.research import loop_record as lr
from adaptive_apex.research import premium_stage as ps
from adaptive_apex.research import trial_registry as tr

REPO = pathlib.Path(__file__).resolve().parents[1]
LOOP_SRC = (REPO / "scripts" / "loop_background.py").read_text(encoding="utf-8")


def _series(n=400, drift=0.004, base=100.0, y0=2010):
    out, v = [], base
    for k in range(n):
        v *= math.exp(drift + (0.01 if k % 2 else -0.01))
        out.append((f"{y0 + k // 200}-{1 + (k % 200) // 28:02d}-{1 + (k % 200) % 28:02d}",
                    float(f"{v:.6f}")))
    return out


def _fake_judge(dev, held, **kw):
    return {"judgement": "PASS", "g2_creation_score": 1.0, "final_pass": True,
            "judgement_reason": "stub"}


@pytest.fixture
def cache(tmp_path, monkeypatch):
    c = tmp_path / "cache"
    monkeypatch.setattr(md, "CACHE", c)
    monkeypatch.setattr(md, "VINTAGES", c / "vintages", raising=False)
    monkeypatch.setattr(md, "_TOUCHED", {}, raising=False)
    monkeypatch.setattr(hr, "judge_hold", _fake_judge)
    return c


def _record(tmp_path, run_id="bg-test-1", armed=True):
    rec = lr.RunRecord(lambda: tmp_path / "s" / lr.EVENTS_BASENAME,
                       run_id=run_id)
    rec.armed = armed
    return rec


def _stage(tmp_path, rec=None):
    d = tmp_path / "s"
    d.mkdir(parents=True, exist_ok=True)
    return ps.PremiumStage(pool_path=d / "pool.jsonl", passes_path=d / "passes.jsonl",
                           failures_path=d / "failures.jsonl",
                           bucket_record=d / "bucket.jsonl", run_on="2026-11-03",
                           seed=1, bucket_of={}, log=lambda *_: None,
                           asset_class_of=lambda s: hr.EQUITY,
                           record_fn=(lambda: rec) if rec is not None else None)


def _rows(path):
    if path is None or not path.exists():
        return []
    return [json.loads(x) for x in path.read_text(encoding="utf-8").splitlines() if x.strip()]


def _observe(stage, sym="ZZZ.US"):
    rows = _series()
    return stage.observe(sym=sym, interval="1d", series=rows,
                         labels={d for d, _ in rows}, cost=0.002)


def _events(tmp_path):
    return lr.read_events(tmp_path / "s" / lr.EVENTS_BASENAME)


def _reconcile(tmp_path):
    d = tmp_path / "s"
    return jr.reconcile(pool=d / "pool.jsonl", passes=d / "passes.jsonl",
                        failures=d / "failures.jsonl",
                        events=d / lr.EVENTS_BASENAME,
                        bucket_record=d / "bucket.jsonl")


# ─────────────────────────────────────────────── the row says WHEN and WHICH

def test_an_armed_hold_judgement_writes_its_record_on_the_row(cache, tmp_path):
    rec = _record(tmp_path)
    st = _stage(tmp_path, rec)
    row = _observe(st)
    assert row["batch_id"] == row["strategy_id"] == "HOLD-ZZZ.US-1d"
    r = row["record"]
    assert r["run_id"] == "bg-test-1"
    assert r["t_start"] <= r["t_end"] and r["duration_s"] >= 0
    # the data's own time is the newest bar the judge read: the last holdout date
    assert r["data_as_of"] == _series()[-1][0]
    on_disk = _rows(st.passes)[-1]
    assert on_disk["record"] == r and on_disk["batch_id"] == "HOLD-ZZZ.US-1d"


def test_the_journal_holds_intent_then_end_for_the_hold_batch(cache, tmp_path):
    rec = _record(tmp_path)
    row = _observe(_stage(tmp_path, rec))
    ev = [e for e in _events(tmp_path) if e.get("batch_id") == "HOLD-ZZZ.US-1d"]
    assert [e["event"] for e in ev] == ["judge_start", "judge_end"]
    start, end = ev
    assert start["route"] == "hold-premium" and start["family"] == hr.FAMILY
    assert end["ref_seq"] == start["seq"] == row["record"]["judge_start_seq"]
    assert end["final_pass"] is True and end["judgement"] == "PASS"
    assert start["t"] == row["record"]["t_start"]
    assert end["t"] == row["record"]["t_end"]


def test_the_intent_is_journaled_before_the_nomination_is_registered(cache, tmp_path, monkeypatch):
    rec = _record(tmp_path)
    seen = {}
    real = hr.register_nomination

    def spy(pool_path, **kw):
        seen["intents"] = [e for e in _events(tmp_path)
                           if e.get("event") == "judge_start"
                           and e.get("batch_id") == "HOLD-ZZZ.US-1d"]
        return real(pool_path, **kw)

    monkeypatch.setattr(hr, "register_nomination", spy)
    _observe(_stage(tmp_path, rec))
    assert len(seen["intents"]) == 1


def test_an_unarmed_record_journals_nothing_and_writes_no_record(cache, tmp_path):
    rec = _record(tmp_path, armed=False)
    row = _observe(_stage(tmp_path, rec))
    assert "record" not in row and row["batch_id"] == "HOLD-ZZZ.US-1d"
    assert _events(tmp_path) == []
    row2 = _observe(_stage(tmp_path / "b"), sym="YYY.US")     # no record_fn at all
    assert "record" not in row2


# ─────────────────────────────────────────────── a raise and a kill are on the record

def test_a_raising_hold_judge_is_journaled_and_still_propagates(cache, tmp_path, monkeypatch):
    def boom(*a, **k):
        raise hr.HoldRouteMisuse("planted")
    monkeypatch.setattr(hr, "judge_hold", boom)
    rec = _record(tmp_path)
    with pytest.raises(hr.HoldRouteMisuse):
        _observe(_stage(tmp_path, rec))
    raised = [e for e in _events(tmp_path) if e.get("event") == "judge_raised"]
    assert len(raised) == 1 and raised[0]["batch_id"] == "HOLD-ZZZ.US-1d"
    assert raised[0]["exception.type"] == "HoldRouteMisuse"
    assert _reconcile(tmp_path)["HOLD-ZZZ.US-1d"]["status"] == jr.OPEN_RAISED


class _Killed(BaseException):
    """A planted process death: the record is disarmed first, so nothing
    after this point reaches the journal, exactly as a killed process."""


def test_a_run_killed_after_registration_is_recovered_as_abandoned(cache, tmp_path, monkeypatch):
    rec = _record(tmp_path, run_id="bg-dead-1")
    real = hr.register_nomination

    def die_after(pool_path, **kw):
        out = real(pool_path, **kw)
        rec.armed = False
        raise _Killed()

    monkeypatch.setattr(hr, "register_nomination", die_after)
    with pytest.raises(_Killed):
        _observe(_stage(tmp_path, rec))
    rec2 = lr.RunRecord(lambda: tmp_path / "s" / lr.EVENTS_BASENAME,
                        run_id="bg-next-2")
    out = rec2.arm(alive=lambda start: False)
    assert out["abandoned"] == 1
    status = _reconcile(tmp_path)["HOLD-ZZZ.US-1d"]
    assert status["status"] == jr.OPEN_ABANDONED and status["judge"] == jr.HOLD


def test_a_duplicate_nomination_writes_no_intent(cache, tmp_path):
    rec = _record(tmp_path)
    st = _stage(tmp_path, rec)
    _observe(st)
    n = len(_events(tmp_path))
    st2 = _stage(tmp_path, rec)              # same pool: the hold already exists
    out = st2._nominate_and_judge(sym="ZZZ.US", members=("ZZZ.US",), dev=[0.01] * 40,
                                  held=[0.01] * 40, held_dates=[f"d{k}" for k in range(40)],
                                  route="hold-premium", dev_psr=0.9, basis="x",
                                  cost=0.002)
    assert out["duplicate"] is True
    assert len(_events(tmp_path)) == n


# ─────────────────────────────────────────────── the reader counts both judges

def _write(path, rows):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("".join(json.dumps(r) + "\n" for r in rows), encoding="utf-8")


def test_the_reader_reads_a_pre_cl502_hold_row_and_counts_both_judges(tmp_path):
    d = tmp_path / "s"
    pool = d / "pool.jsonl"
    for tid, ttype, summ in (
            ("BG-S-BG-1", tr.TrialType.HELD_OUT_BATCH, "FAIL; SPA p=0.5; g2=0.1; final no"),
            ("HOLD-SCREEN-AAA.US-1d", tr.TrialType.EPISODE, "hold-screen dev_sr=0.1 psr=0.9 nominate=True"),
            ("HOLD-AAA.US-1d", tr.TrialType.EPISODE, "hold judge PASS; g2=1.0000; final PASS"),
            ("HOLD-BBB.US-1d", tr.TrialType.EPISODE, "hold judge FAIL; g2=0.1000; final no")):
        tr.register(pool, tr.Trial(trial_id=tid, date="2026-10-29", trial_type=ttype,
                                   instrument_bar_size="x 1d", basis="a planted trial for the CL-502 reader test"))
        tr.resolve(pool, tid, date="2026-10-29", result_summary=summ)
    # the 2026-10-29 shape: a hold row with no batch_id and no record
    _write(d / "passes.jsonl", [{"strategy_id": "HOLD-AAA.US-1d", "judgement": "PASS",
                                 "final_pass": True, "route": "hold-premium"}])
    _write(d / "failures.jsonl", [{"batch_id": "BG-S-BG-1", "strategy_id": "S-BG-1",
                                   "judgement": "FAIL", "final_pass": False}])
    rec = _reconcile(tmp_path)
    assert "HOLD-SCREEN-AAA.US-1d" not in rec            # a look, never a judgement
    assert rec["HOLD-AAA.US-1d"]["status"] == jr.ROW
    assert rec["HOLD-AAA.US-1d"]["judge"] == jr.HOLD
    assert rec["HOLD-BBB.US-1d"]["status"] == jr.SUMMARY_ONLY
    assert rec["HOLD-BBB.US-1d"]["judgement"] == "FAIL"   # "hold judge " read off
    c = jr.counts(rec)
    assert c["answered"] == 3 and c["passed"] == 1 and c["failed"] == 2
    assert c["by_judge"]["hold"] == {"answered": 2, "passed": 1, "failed": 1, "open": 0}
    assert c["by_judge"]["timing"]["answered"] == 1
    assert c["rows_without_run_record"] == 2
    assert c["sentence"].startswith("2 FAILED and 1 PASSED in 3 judgements (1 carried only")
    assert "hold judge 2, timing judge 1" in c["sentence"]


def test_a_row_with_no_key_is_skipped_never_fatal(tmp_path):
    d = tmp_path / "s"
    _write(d / "passes.jsonl", [{"judgement": "PASS"}, {"batch_id": "BG-S-BG-9",
                                                       "final_pass": True}])
    rows = jr._rows([d / "passes.jsonl"])
    assert list(rows) == ["BG-S-BG-9"]


def test_a_basket_row_is_read_from_the_bucket_record_only_by_kind():
    assert jr.judge_of("HOLD-BASKET-B1-v1-abc-1d", tr.TrialType.EPISODE) == jr.HOLD
    assert jr.judge_of("HOLD-SCREEN-X-1d", tr.TrialType.EPISODE) is None
    assert jr.judge_of("BG-S-BG-1", tr.TrialType.HELD_OUT_BATCH) == jr.TIMING
    assert jr.judge_of("BG-S-BG-1", tr.TrialType.EPISODE) is None


# ─────────────────────────────────────────────── one class, both judges, wired

def test_the_timing_decorator_and_the_hold_judge_share_one_journal_class():
    src = (REPO / "adaptive_apex" / "research" / "loop_record.py").read_text(encoding="utf-8")
    body = src.split("def journaled_judge", 1)[1]
    assert "Judgement(" in body and 'event("judge_start"' not in body
    stage = (REPO / "adaptive_apex" / "research" / "premium_stage.py").read_text(encoding="utf-8")
    assert "Judgement(" in stage and 'event("judge_start"' not in stage


def test_the_loop_hands_its_run_record_to_the_premium_stage():
    assert "record_fn=_record" in LOOP_SRC
