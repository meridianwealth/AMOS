"""F20 / CL-1214, CL-1273 (PROVISIONAL R-CL1214-1): the benchmark's producer, its age, and the bound on proof.

Plants (RED on the code before the build) and their healthy twins (GREEN on both), through the shipped readers:
`question_proof.question_proof_receipt` over a fixture estate, and `benchmark_cadence`'s receipt, launcher and
runner. Research note research/R-CL1214-1-benchmark-cadence-four-steps.md.
"""
from __future__ import annotations

import json
import os
import sys

import pytest

from adaptive_apex.health import question_proof as qp

TONIGHT = "2026-12-21"
Q = "HC.planted.q"


def _hist_row(run_on, klass, grade, flipped=True, live=True, q=Q):
    ev = [f"receipt CORRECT/50/{q} {'RED' if flipped else 'GREEN'}: planted"] if grade != "NOT PLANTED" else []
    return {"run_on": run_on, "head": "abc1234", "stores": {"live": live, "root": "x"},
            "rows": [{"klass": klass, "grade": grade, "evidence": ev, "seed": 1, "fresh": False}]}


def _estate(tmp_path, history, aimed=()):
    led = tmp_path / qp.LEDGER
    led.parent.mkdir(parents=True, exist_ok=True)
    led.write_text("".join(json.dumps({"question_id": q, "run_on": "2026-12-20", "outcome": "GREEN", "detail": ""})
                           + "\n" for q in (Q, "ARCH.append_only.storeA")), encoding="utf-8")
    h = tmp_path / qp.HISTORY
    h.parent.mkdir(parents=True, exist_ok=True)
    h.write_text("".join(json.dumps(r) + "\n" for r in history), encoding="utf-8")
    a = tmp_path / qp.AIMED_HISTORY
    a.parent.mkdir(parents=True, exist_ok=True)
    a.write_text("".join(json.dumps(r) + "\n" for r in aimed), encoding="utf-8")
    return str(tmp_path)


def _state(tmp_path, history, aimed=()):
    _, readings = qp.question_proof_receipt(TONIGHT, _estate(tmp_path, history, aimed))
    return {r.question: r.state for r in readings}


# ---- CL-1273: a flip of any age was standing proof ----------------------------------------------------------

def test_plant_a_79_day_old_flip_is_not_proof_tonight(tmp_path):
    assert _state(tmp_path, [_hist_row("2026-10-03", "K01", "CAUGHT")])[Q] == qp.UNPROVEN


def test_twin_a_flip_from_this_weeks_run_is_proof(tmp_path):
    assert _state(tmp_path, [_hist_row("2026-12-20", "K01", "CAUGHT")])[Q] == qp.PLANTED


def test_plant_a_later_run_of_the_class_that_did_not_flip_withdraws_the_flip(tmp_path):
    hist = [_hist_row("2026-12-15", "K03", "CAUGHT"), _hist_row("2026-12-20", "K03", "MISSED", flipped=False)]
    assert _state(tmp_path, hist)[Q] == qp.UNPROVEN


def test_twin_a_later_run_that_flips_again_keeps_it(tmp_path):
    hist = [_hist_row("2026-12-14", "K03", "MISSED", flipped=False), _hist_row("2026-12-20", "K03", "CAUGHT")]
    assert _state(tmp_path, hist)[Q] == qp.PLANTED


def test_plant_a_store_less_worktree_row_is_not_proof(tmp_path):
    assert _state(tmp_path, [_hist_row("2026-12-20", "K09", "CAUGHT", live=False)])[Q] == qp.UNPROVEN


def test_plant_an_aimed_proven_family_older_than_the_bound_no_longer_covers(tmp_path):
    aimed = [{"family": "ARCH.append_only", "verdict": "PROVEN", "run_on": "2026-11-20", "seed": 1}]
    rec, _ = qp.question_proof_receipt(TONIGHT, _estate(tmp_path, [], aimed))
    assert "0 UNPROVEN id(s) covered" in rec.detail


def test_twin_a_recent_aimed_proven_family_still_covers(tmp_path):
    aimed = [{"family": "ARCH.append_only", "verdict": "PROVEN", "run_on": "2026-12-19", "seed": 1}]
    rec, _ = qp.question_proof_receipt(TONIGHT, _estate(tmp_path, [], aimed))
    assert "1 UNPROVEN id(s) covered" in rec.detail


# ---- CL-1214: nothing ran the benchmark and nothing read its age ---------------------------------------------

def test_plant_a_class_beyond_the_bound_reads_amber_and_is_named(tmp_path):
    from adaptive_apex.health import benchmark_cadence as bc
    hist = [_hist_row("2026-12-20", "K01", "CAUGHT"), _hist_row("2026-10-03", "K02", "MISSED", flipped=False)]
    r = bc.age_receipt(TONIGHT, hist, ["K01", "K02", "K03"], ("run_2026-12-20.log", "benchmark_launch: END rc=0"))
    assert r.outcome == "AMBER" and r.question_id == "HC.benchmark.age"
    assert "K02 79 d" in r.detail and "K03 never on the live stores" in r.detail and "K01" not in r.detail.split("||")[0]
    assert "END rc=0" in r.detail


def test_twin_every_class_within_the_bound_reads_green(tmp_path):
    from adaptive_apex.health import benchmark_cadence as bc
    hist = [_hist_row("2026-12-20", k, "CAUGHT") for k in ("K01", "K02")]
    assert bc.age_receipt(TONIGHT, hist, ["K01", "K02"]).outcome == "GREEN"


def test_a_store_less_run_never_counts_as_a_run_and_shadow_caps(tmp_path):
    from adaptive_apex.health import benchmark_cadence as bc
    r = bc.age_receipt(TONIGHT, [_hist_row("2026-12-20", "K01", "CAUGHT", live=False)], ["K01"], shadow=True)
    assert r.outcome == "SKIPPED" and "would read AMBER" in r.detail and "K01 never" in r.detail


def test_launch_starts_the_runner_once_a_day_with_the_jobs(tmp_path):
    from adaptive_apex.health import benchmark_cadence as bc
    calls = []

    def popen(argv, **kw):
        calls.append(argv)
        open(argv[2], "w").close()          # the runner would create the log
    assert bc.launch(TONIGHT, str(tmp_path), python="py", popen=popen) is None
    assert calls[0][1].endswith("benchmark_launch.py") and calls[0][-2] == str(bc.JOBS)
    assert calls[0][4].endswith(os.path.join("scripts", "run_health_benchmark.py"))
    assert "already launched" in bc.launch(TONIGHT, str(tmp_path), python="py", popen=popen)
    assert len(calls) == 1


def test_the_nightly_never_launches_where_told_not_to(tmp_path, monkeypatch):
    from adaptive_apex.health import benchmark_cadence as bc
    monkeypatch.setattr(bc, "launch", lambda *a, **k: pytest.fail("launched from a copy"))
    out = bc.nightly_receipts(TONIGHT, str(tmp_path), weekly=True, do_launch=False)
    assert out[0].question_id == "HC.benchmark.age"


def test_the_runner_writes_its_own_log_and_the_exit_code(tmp_path):
    from adaptive_apex.health import benchmark_cadence as bc
    from adaptive_apex.health import benchmark_launch as bl
    script = tmp_path / "fake_bench.py"
    script.write_text("import sys\nprint('cannot import adaptive_apex')\nsys.exit(3)\n", encoding="utf-8")
    log = tmp_path / bc.LOG_DIR / "run_2026-12-20.log"
    log.parent.mkdir(parents=True)
    assert bl.run(str(log), sys.executable, str(script), "8", str(tmp_path)) == 3
    text = log.read_text(encoding="utf-8")
    assert "started" in text and "cannot import adaptive_apex" in text and "END rc=3" in text
    assert bc.newest_log(str(tmp_path)) == ("run_2026-12-20.log", "benchmark_launch: END rc=3")
