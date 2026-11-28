"""F09 `LOOP-RECORD-UNTIMED` (CL-49, CL-69, CL-87): the creation loop's record
says WHEN, WHICH and WHY; the judged row carries its performance profile and
nothing in it selects; one reader gives the full judgement record.

The gate is `scripts/mc_f09_loop_record.py` (it drives the REAL loop in child
processes, killed and raising); these are the unit pins."""
from __future__ import annotations

import ast
import importlib
import json
import math
import pathlib
import random
import sys

import pytest

REPO = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO))
sys.path.insert(0, str(REPO / "scripts"))

from adaptive_apex.research import judgement_record as jr  # noqa: E402
from adaptive_apex.research import loop_record as lr  # noqa: E402
from adaptive_apex.research import performance_profile as pp  # noqa: E402
from adaptive_apex.research.trial_registry import (  # noqa: E402
    Trial, TrialType, register, resolve)


@pytest.fixture()
def lb(tmp_path, monkeypatch):
    mod = importlib.import_module("loop_background")
    monkeypatch.setattr(mod, "STATE", tmp_path)
    monkeypatch.setattr(mod, "PROGRESS", tmp_path / "bg_progress.jsonl")
    monkeypatch.setattr(mod, "_PRED_SEAM", None)
    monkeypatch.setattr(mod, "_RECORD", None)
    return mod


def _rows(p):
    return [json.loads(x) for x in p.read_text(encoding="utf-8").splitlines()
            if x.strip()]


# ------------------------------------------------------------ CL-49 profile
def test_the_profile_uses_the_judges_own_estimators(lb):
    rng = random.Random(49)
    for _ in range(50):
        xs = [rng.gauss(0.0002, 0.01) for _ in range(rng.randint(20, 400))]
        p = pp.profile(xs, bars_per_year=252)
        sk, ku = lb.moments(xs)
        assert p["sharpe"] == pytest.approx(lb.sharpe(xs), abs=1e-12)
        assert p["skewness"] == pytest.approx(sk, abs=1e-12)
        assert p["kurtosis"] == pytest.approx(ku, abs=1e-12)


def test_kurtosis_is_raw_and_says_so():
    rng = random.Random(3)
    p = pp.profile([rng.gauss(0, 1) for _ in range(20000)], bars_per_year=252)
    assert p["kurtosis"] == pytest.approx(3.0, abs=0.15)
    assert p["kurtosis_convention"] == "raw"


def test_a_zero_variance_window_reads_none_not_a_stand_in():
    p = pp.profile([0.0] * 50, bars_per_year=252)
    assert p["sharpe"] is None and p["skewness"] is None and p["kurtosis"] is None


@pytest.mark.parametrize("path,fall,tuw,end", [
    ([-0.1, -0.1, 0.05], 0.2, 3, True),
    ([0.1, -0.05, -0.05, 0.1], 0.1, 2, False),
    ([0.05, 0.05], 0.0, 0, False),
])
def test_the_drawdown_counts_the_start_as_a_peak(path, fall, tuw, end):
    d = pp.drawdown_path(path)
    assert d["max_drawdown_log"] == pytest.approx(fall)
    assert d["max_drawdown"] == pytest.approx(1 - math.exp(-fall))
    assert d["time_under_water_bars"] == tuw and d["under_water_at_end"] is end


def test_trades_are_those_entered_in_the_window_and_losses_include_zero():
    dates = ["d0", "d1", "d2", "d3", "d4"]
    trades = [{"entry_bar_index": 0, "exit_bar_index": 2,
               "entry_fill_price": 100, "exit_fill_price": 110},
              {"entry_bar_index": 3, "exit_bar_index": 4,
               "entry_fill_price": 100, "exit_fill_price": 100}]
    rets, holds = pp.trades_in_window(trades, dates, first="d2", last="d4")
    assert rets == [0.0] and holds == [1]
    s = pp.trade_stats(rets, holds)
    assert s["hit_ratio"] == 0.0 and s["avg_loss"] == 0.0 and s["avg_win"] is None


def test_the_block_gates_nothing_and_the_judges_final_never_reads_it():
    assert pp.record(development={}, holdout={})["gates"] is False
    src = (REPO / "scripts" / "loop_background.py").read_text(encoding="utf-8")
    fn = next(n for n in ast.parse(src).body if isinstance(n, ast.FunctionDef)
              and n.name == "judge_survivor")
    for node in ast.walk(fn):
        if isinstance(node, ast.Assign) and any(
                isinstance(t, ast.Name) and t.id == "final" for t in node.targets):
            names = {n.id for n in ast.walk(node.value) if isinstance(n, ast.Name)}
            assert not names & {"_performance", "_pp", "_dd_detail"}
    assert '"performance": _performance' in src


# ------------------------------------------------------------ CL-69 stamps
def test_every_progress_row_is_stamped_and_a_judged_one_joins(lb, tmp_path):
    lb.mark("X|trend", "toll gate: x", tier="known_known", family="macd")
    lb._record().set_context(data_as_of="2026-10-10")
    lb.mark("X|macd", "judged: FAILED",
            judged={"strategy_id": "S-BG-1", "batch_id": "BG-S-BG-1"})
    a, b = _rows(tmp_path / "bg_progress.jsonl")
    assert a["run_id"] == b["run_id"] and (a["seq"], b["seq"]) == (1, 2)
    lr.parse_t(a["t"])                                  # ISO, UTC, Z
    assert "data_as_of" not in a and b["data_as_of"] == "2026-10-10"
    assert b["strategy_id"] == "S-BG-1" and b["batch_id"] == "BG-S-BG-1"
    assert a["tier"] == "known_known"                   # older fields kept


def test_a_log_line_carries_time_and_run_and_keeps_leading_blank_lines(lb, capsys):
    lb.log("\n*** FINAL PASS: x")
    out = capsys.readouterr().out
    assert out.startswith("\n")
    t, run, rest = out[1:].split(" ", 2)
    lr.parse_t(t)
    assert run == lb._record().run_id and rest.startswith("*** FINAL PASS")


def test_nothing_is_journaled_until_main_arms_the_run(lb, tmp_path):
    @lr.journaled_judge(lambda: lb._record())
    def judge(sid, family, inst_key, series, *a, **k):
        return False, {"judgement": "FAILED"}
    judge("S-1", "macd", "X", [("2026-01-01", 1.0)])
    lb.mark("X|t", "toll gate: x")
    assert not (tmp_path / lr.EVENTS_BASENAME).exists()


def test_the_judge_is_journaled_intent_first_and_a_raise_still_propagates(tmp_path):
    rec = lr.RunRecord(lambda: tmp_path / "ev.jsonl", run_id="r1")
    rec.armed = True
    calls = []

    @lr.journaled_judge(lambda: rec)
    def judge(sid, family, inst_key, series, *a, **k):
        calls.append(_rows(tmp_path / "ev.jsonl")[-1]["event"])
        if sid == "BAD":
            raise ValueError("boom apikey=SECRET123 at door")
        return True, {"judgement": "PASSED"}
    final, row = judge("S-1", "macd", "X.CC", [("2026-10-01", 1.0)],
                       interval="4h")
    assert calls == ["judge_start"] and final is True
    assert row["record"]["run_id"] == "r1" and row["record"]["judge_start_seq"] == 1
    with pytest.raises(ValueError):
        judge("BAD", "macd", "X.CC", [("2026-10-01", 1.0)])
    ev = _rows(tmp_path / "ev.jsonl")
    assert [e["event"] for e in ev] == ["judge_start", "judge_end",
                                        "judge_start", "judge_raised"]
    rz = ev[-1]
    assert rz["exception.type"] == "ValueError" and rz["ref_seq"] == ev[2]["seq"]
    assert "SECRET123" not in json.dumps(rz) and "<redacted>" in rz["exception.message"]
    assert rz["inputs"]["instrument"] == "X.CC" and rz["severity_number"] == 17


def test_the_stamp_clock_is_pinnable(monkeypatch, tmp_path):
    import datetime as dt
    fixed = dt.datetime(2026, 1, 2, 3, 4, 5, 678000, tzinfo=dt.timezone.utc)
    monkeypatch.setattr(lr, "clock", lambda: fixed)
    assert lr.RunRecord(lambda: tmp_path / "e", run_id="r").stamp()["t"] == \
        "2026-01-02T03:04:05.678Z"


# ------------------------------------------------------------ CL-87 recovery
def _ev(ev, run, seq, t, **kw):
    return {"event": ev, "run_id": run, "seq": seq,
            "t": f"2026-10-13T00:00:{t:02d}.000Z", **kw}


JOURNAL = [
    _ev("run_start", "dead", 1, 0, pid=1),
    _ev("judge_start", "dead", 2, 1, batch_id="BG-A"),
    _ev("judge_start", "dead", 3, 2, batch_id="BG-B"),
    _ev("judge_end", "dead", 4, 3, ref_seq=3, batch_id="BG-B"),
    _ev("judge_start", "dead", 5, 4, batch_id="BG-C"),
    _ev("judge_raised", "dead", 6, 5, ref_seq=5, batch_id="BG-C"),
    _ev("sweep_start", "dead", 7, 9),
    _ev("run_start", "live", 1, 6, pid=2),
    _ev("judge_start", "live", 2, 7, batch_id="BG-D"),
    _ev("run_start", "unk", 1, 6, pid=3),
    _ev("judge_start", "unk", 2, 7, batch_id="BG-E"),
]
ALIVE = {"dead": False, "live": True, "unk": None}


def _alive(rs):
    return ALIVE.get(rs.get("run_id") if rs else None)


def test_recovery_claims_only_a_dead_runs_unended_intent_bounded_by_its_last_row():
    out = lr.recover(JOURNAL, current_run_id="me", now_t="2026-10-13T00:01:00.000Z",
                     alive=_alive)
    assert [a["batch_id"] for a in out] == ["BG-A"]
    assert out[0]["bounded_between"] == ["2026-10-13T00:00:09.000Z",
                                         "2026-10-13T00:01:00.000Z"]
    assert (out[0]["ref_run_id"], out[0]["ref_seq"]) == ("dead", 2)


def test_recovery_is_idempotent():
    out = lr.recover(JOURNAL, current_run_id="me", now_t="x", alive=_alive)
    written = [_ev("judge_abandoned", "me", 1, 59, **a) for a in out]
    assert lr.recover(JOURNAL + written, current_run_id="me2", now_t="y",
                      alive=_alive) == []


def test_arm_recovers_then_writes_run_start_naming_the_prior_run(tmp_path, monkeypatch):
    p = tmp_path / "ev.jsonl"
    p.write_text("".join(json.dumps(r) + "\n" for r in JOURNAL), encoding="utf-8")
    rec = lr.RunRecord(lambda: p, run_id="me")
    summ = rec.arm(alive=_alive, pid=99, create_time=1.0)
    rows = _rows(p)[len(JOURNAL):]
    assert [r["event"] for r in rows] == ["judge_abandoned", "run_start"]
    assert rows[-1]["prior_run_id"] == "unk" and summ["abandoned"] == 1
    assert rows[0]["run_id"] == "me" and rows[1]["seq"] > rows[0]["seq"]


def test_a_torn_final_row_is_skipped_not_fatal(tmp_path):
    p = tmp_path / "ev.jsonl"
    p.write_text(json.dumps(JOURNAL[0]) + "\n{\"event\": \"judge_st", encoding="utf-8")
    assert len(lr.read_events(p)) == 1


# ------------------------------------------------------------ CL-87 reader
def _pool(tmp_path):
    pool = tmp_path / "pool.jsonl"
    for b in ("BG-S-1", "BG-S-2", "BG-S-3", "BG-S-4", "BG-S-5", "BG-S-6"):
        register(pool, Trial(trial_id=b, date="2026-10-01",
                             trial_type=TrialType.HELD_OUT_BATCH,
                             basis="planted held-out batch for the F09 reader",
                             held_out_batch_id=b))
    resolve(pool, "BG-S-1", result_summary="FAILED; SPA p=0.5 (f); g2=0.1; final no",
            date="2026-10-01")
    resolve(pool, "BG-S-2", result_summary="PASSED; SPA p=0.01 (p); g2=0.9; final PASS",
            date="2026-10-01")
    return pool


def test_every_batch_gets_one_status_and_the_count_states_its_coverage(tmp_path):
    pool = _pool(tmp_path)
    fails = tmp_path / "f.jsonl"
    fails.write_text(json.dumps({"batch_id": "BG-S-1", "judgement": "FAILED",
                                 "final_pass": False}) + "\n", encoding="utf-8")
    ev = tmp_path / "ev.jsonl"
    ev.write_text("".join(json.dumps(r) + "\n" for r in [
        {"event": "judge_raised", "batch_id": "BG-S-3", "exception.type": "KeyError"},
        {"event": "judge_abandoned", "batch_id": "BG-S-4", "bounded_between": ["a", "b"]},
        {"event": "judge_abandoned", "batch_id": "BG-S-5", "retrospective": True,
         "basis": "log"}]), encoding="utf-8")
    rec = jr.reconcile(pool=pool, passes=tmp_path / "none.jsonl", failures=fails,
                       events=ev)
    assert {b: r["status"] for b, r in rec.items()} == {
        "BG-S-1": jr.ROW, "BG-S-2": jr.SUMMARY_ONLY, "BG-S-3": jr.OPEN_RAISED,
        "BG-S-4": jr.OPEN_ABANDONED, "BG-S-5": jr.OPEN_RECONSTRUCTED,
        "BG-S-6": jr.OPEN_UNEXPLAINED}
    c = jr.counts(rec)
    assert (c["answered"], c["passed"], c["failed"], c["summary_only"]) == (2, 1, 1, 1)
    assert "1 FAILED and 1 PASSED in 2 judgements (1 carried only" in c["sentence"]


def test_the_log_reconstruction_quotes_its_evidence_and_claims_only_a_restart():
    lines = ["  [A|x] pilot survivor S-BG-0001 — judging",
             "attention handoff: 5 cell(s) front-loaded",
             "  [B|x] pilot survivor S-BG-0002 — judging",
             "  [C|x] pilot survivor S-BG-0003 — judging"]
    out = jr.reconstruct_from_log(lines, ["BG-S-BG-0001", "BG-S-BG-0002",
                                          "BG-S-BG-0009"])
    assert [o["batch_id"] for o in out] == ["BG-S-BG-0001"]
    assert out[0]["retrospective"] is True and len(out[0]["evidence"]) == 2
