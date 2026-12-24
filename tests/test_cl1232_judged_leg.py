"""F287 / CL-1232: the weekly cost-sensitivity JUDGED leg could not resolve a
zero at any grid point by its own rule, and never measured the registry's own
crypto round trip. Plants written 2026-12-24 (session A1) BEFORE the fix, each
run on HEAD f1192fc9 and seen to fail; research/R-CL1232-judged-leg-by-construction.md.

Four mechanisms, each planted through the shipped path (`run_once` with the
re-judge replaced by a runner-shaped stub, as tests/test_cost_sensitivity.py
does):

  1. the censoring reference is the JUDGED CLASS's own pass rate, not the
     all-class rate (crypto 1 in 2,228 on the live record against 57 in 7,220
     for all classes, so the all-class need of ~375 read an uninformative
     crypto zero as RESOLVED);
  2. each run and each point draws its own seed (a fixed seed re-judged the
     same cells week after week: 3,704 judged rows, ~1,450 distinct cells);
  3. the registry's own round trip is judged FIRST, then outward by distance
     (ascending order skipped 160 bps in 8 of the last 9 runs);
  4. each point reads the POOLED count over every dated run to that day, a
     cell judged twice counted once, so the weekly spend accumulates.

The GREEN twins hold the healthy path: one run day with matching class and
all-class rates reads as before, no registry figure keeps the ruled ascending
order, a same-day restart draws the same seeds, and the pool reads only dated
run folders up to the run day.
"""
from __future__ import annotations

import importlib.util
import json
import pathlib
import sys

import pytest

REPO = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO))

from adaptive_apex.research import cost_sensitivity as cs   # noqa: E402


def _script(name):
    spec = importlib.util.spec_from_file_location(name, REPO / "scripts" / f"{name}.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def _toll(sym, fam, cap, cost=160):
    return json.dumps({"cell": f"{sym}|{fam}|2026-09-18",
                       "outcome": f"toll gate: {cap}bps/trip < 1.0x cost {cost}bps"})


def _estate(tmp_path, monkeypatch, *, crypto_pass=1, crypto_fail=999,
            equity_pass=9, equity_fail=90):
    """A fixture estate: toll rows clearing every grid point, and a judged
    record whose crypto rate and all-class rate are set apart on purpose."""
    w = _script("cost_sensitivity_weekly")
    ls = tmp_path / "data" / "loop_state"
    ls.mkdir(parents=True)
    (ls / "bg_progress.jsonl").write_text("\n".join(
        _toll(f"C{i}-USD.CC", "macd", 400.0) for i in range(50)) + "\n", encoding="utf-8")
    fails = ([json.dumps({"instrument": f"F{i}-USD.CC", "family": "macd"}) for i in range(crypto_fail)]
             + [json.dumps({"instrument": f"E{i}.US", "family": "vcp"}) for i in range(equity_fail)])
    passes = ([json.dumps({"instrument": f"P{i}-USD.CC", "family": "macd"}) for i in range(crypto_pass)]
              + [json.dumps({"instrument": f"Q{i}.US", "family": "vcp"}) for i in range(equity_pass)])
    (ls / "bg_failures.jsonl").write_text("\n".join(fails) + "\n", encoding="utf-8")
    (ls / "bg_passes.jsonl").write_text("\n".join(passes) + "\n", encoding="utf-8")
    pool = tmp_path / "data" / "trials" / "kc4_pool.jsonl"
    pool.parent.mkdir(parents=True)
    pool.write_text('{"trial_id": "S-BG-1"}\n', encoding="utf-8")
    monkeypatch.setattr(w, "REPO", tmp_path)
    monkeypatch.setattr(w, "POOL", pool)
    monkeypatch.setattr(w, "PROGRESS", ls / "bg_progress.jsonl")
    monkeypatch.setattr(w, "LATEST", tmp_path / "data" / "health" / "cost_sensitivity_latest.json")
    monkeypatch.setattr(w, "THROUGHPUT_REF", tmp_path / "nope.json")
    return w


def _stub(tmp_path, calls, *, judged=None, cells=None, passes_at=()):
    """A runner-shaped re-judge: writes rt<cost>/summary.json and rows.jsonl.
    `cells(cost, tag)` names the cells judged (one row each)."""
    def rejudge(cost, tag, limit, run_on, workers, seed):
        calls.append((cost, tag, limit, seed))
        d = tmp_path / "artifacts" / "counterfactual" / tag
        d.mkdir(parents=True, exist_ok=True)
        names = cells(cost, tag) if cells else [f"X{k}" for k in range(judged or limit)]
        rows = [{"cell": [n, "macd", "1d"], "final_pass": n in passes_at} for n in names]
        tally = {"judged": len(rows), "final_pass": sum(1 for r in rows if r["final_pass"])}
        (d / "summary.json").write_text(json.dumps(
            {"cost_rt_bps": cost, "tally": tally, "sample_seed": seed}), encoding="utf-8")
        (d / "rows.jsonl").write_text("\n".join(json.dumps(r) for r in rows) + "\n",
                                      encoding="utf-8")
        return {"tally": tally, "elapsed_s": 1.0}
    return rejudge


def _crypto_point(s, cost):
    return {p["cost_rt_bps"]: p for p in s["classes"]["crypto"]["judged_leg"]["curve"]}[float(cost)]


# ------------------------------------------------------------- RED plants

def test_red_a_crypto_zero_is_censored_by_the_crypto_rate_not_the_all_class_rate(
        tmp_path, monkeypatch):
    """400 judged, no pass. All-class 10 / 1,099 needs 330 (RESOLVED on HEAD);
    crypto's own 1 / 1,000 needs 3,000: the zero says nothing (CENSORED)."""
    w = _estate(tmp_path, monkeypatch)
    calls = []
    s = w.run_once(run_on="2026-09-19", budget_s=2_000.0, workers=8, dry_run=False,
                   sample_seed=7, rejudge=_stub(tmp_path, calls, judged=400))
    assert s["reference_pass_rate"]["value"] == pytest.approx(1 / 1000)
    pt = _crypto_point(s, 160)
    assert pt["judged"] == 400 and pt["final_pass"] == 0
    assert pt["status"] == cs.CENSORED and pt["judged_needed_rule_of_three"] == 3000


def test_red_each_run_and_point_draws_its_own_seed(tmp_path, monkeypatch):
    w = _estate(tmp_path, monkeypatch)
    calls = []
    w.run_once(run_on="2026-09-19", budget_s=2_000.0, workers=8, dry_run=False,
               sample_seed=7, rejudge=_stub(tmp_path, calls))
    day1 = {c[0]: c[3] for c in calls}
    calls.clear()
    w.run_once(run_on="2026-09-26", budget_s=2_000.0, workers=8, dry_run=False,
               sample_seed=7, rejudge=_stub(tmp_path, calls))
    day2 = {c[0]: c[3] for c in calls}
    assert len(set(day1.values())) == len(cs.CRYPTO_GRID_BPS)        # per point
    assert all(day1[c] != day2[c] for c in day1)                       # per run


def test_red_the_registry_round_trip_is_judged_first_and_survives_a_short_budget(
        tmp_path, monkeypatch):
    w = _estate(tmp_path, monkeypatch)
    calls = []
    import types
    clock = iter([0.0, 0.0] + [10_000.0] * 50)          # the budget is gone after one point
    monkeypatch.setattr(w, "time", types.SimpleNamespace(time=lambda: next(clock),
                                                         sleep=lambda s: None))
    s = w.run_once(run_on="2026-09-19", budget_s=2_000.0, workers=8, dry_run=False,
                   sample_seed=7, rejudge=_stub(tmp_path, calls))
    assert [c[0] for c in calls] == [160.0]             # BTC-USD/kraken v1 x 2 on the day
    order = [p["cost_rt_bps"] for p in s["sample"]["points"]]
    assert order[:3] == [160, 140, 200]                 # outward, a tie to the dearer
    assert _crypto_point(s, 160)["judged"] > 0


def test_red_a_point_reads_the_pooled_count_with_a_twice_judged_cell_once(
        tmp_path, monkeypatch):
    w = _estate(tmp_path, monkeypatch)
    calls = []
    first = lambda cost, tag: ["A", "B", "C"] if tag.startswith("2026-09-19") else ["C", "D"]
    w.run_once(run_on="2026-09-19", budget_s=2_000.0, workers=8, dry_run=False,
               sample_seed=7, rejudge=_stub(tmp_path, calls, cells=first, passes_at=("B",)))
    s = w.run_once(run_on="2026-09-26", budget_s=2_000.0, workers=8, dry_run=False,
                   sample_seed=7, rejudge=_stub(tmp_path, calls, cells=first, passes_at=("B",)))
    pt = _crypto_point(s, 160)
    assert pt["judged"] == 4 and pt["final_pass"] == 1          # A B C D, C once
    assert pt["this_run"] == {"judged": 2, "final_pass": 0}
    assert pt["pooled_runs"] == ["2026-09-19", "2026-09-26"]


# ------------------------------------------------------------ GREEN twins

def test_green_matching_rates_read_as_before(tmp_path, monkeypatch):
    """Crypto 1/2 and all classes 1/2: the reference does not move, and a
    point with a pass is RESOLVED, a zero at 5 judged CENSORED (need 6)."""
    w = _estate(tmp_path, monkeypatch, crypto_pass=1, crypto_fail=1, equity_pass=0, equity_fail=0)
    calls = []
    s = w.run_once(run_on="2026-09-19", budget_s=2_000.0, workers=8, dry_run=False,
                   sample_seed=7, rejudge=_stub(tmp_path, calls, judged=5,
                                               cells=lambda c, t: ["P"] if c <= 33 else
                                               [f"Z{k}" for k in range(5)], passes_at=("P",)))
    assert s["reference_pass_rate"]["value"] == pytest.approx(0.5)
    assert _crypto_point(s, 20)["status"] == cs.RESOLVED
    assert _crypto_point(s, 160)["status"] == cs.CENSORED


def test_green_no_registry_figure_keeps_the_ruled_ascending_order():
    assert cs.judging_order(cs.CRYPTO_GRID_BPS, None) == list(cs.CRYPTO_GRID_BPS)
    assert cs.judging_order(cs.CRYPTO_GRID_BPS, 160.0)[0] == 160
    assert sorted(cs.judging_order(cs.CRYPTO_GRID_BPS, 100.0)) == list(cs.CRYPTO_GRID_BPS)


def test_green_a_same_day_restart_draws_the_same_seeds():
    assert cs.point_seed(7, "2026-09-19", 160) == cs.point_seed(7, "2026-09-19", 160.0)
    assert cs.point_seed(7, "2026-09-19", 160) != cs.point_seed(8, "2026-09-19", 160)


def test_green_the_pool_reads_only_dated_runs_up_to_the_run_day(tmp_path):
    base = tmp_path / "artifacts" / "counterfactual"
    for day, n in (("2026-09-19", 2), ("2026-09-19-partial-rerun", 5), ("rt33_full", 7),
                   ("2026-10-03", 3)):
        d = base / day / "rt160"
        d.mkdir(parents=True)
        (d / "summary.json").write_text(json.dumps(
            {"cost_rt_bps": 160.0, "tally": {"judged": n, "final_pass": 0}}), encoding="utf-8")
        (d / "rows.jsonl").write_text("\n".join(json.dumps(
            {"cell": [f"{day}-{k}", "macd", "1d"], "final_pass": False}) for k in range(n)) + "\n",
            encoding="utf-8")
    p = cs.pooled_judged(tmp_path, cost_rt_bps=160, through="2026-09-30")
    assert p["judged"] == 2 and p["runs"] == ["2026-09-19"]
    assert cs.pooled_judged(tmp_path, cost_rt_bps=160, through="2026-10-03")["judged"] == 5
