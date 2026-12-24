"""Build order line 12 (item 10): the cost-sensitivity counterfactual as a
standing weekly measurement — `research/cost_sensitivity.py`, `scripts/
cost_sensitivity_weekly.py`, the runner's seeded sample, the daemon
loop and the nightly line. Pins written 2026-09-19.

The planted pass runs the weekly script's `run_once` with the re-judge
REPLACED by a stub that writes a runner-shaped artifact, so the whole
path — toll leg, judged artifacts read back, censoring, half-cost, the
pool digest before/after — is exercised without the three-hour runner.
The real one-cell runner pass is recorded in the ledger, not here.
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


def _toll(sym, fam, iv, cap, cost=160, mult="1.0"):
    cell = f"{sym}|{fam}" + (f"|@{iv}" if iv != "1d" else "") + "|2026-09-18"
    return json.dumps({"cell": cell, "outcome": f"toll gate: {cap}bps/trip < {mult}x cost {cost}bps"})


# ---------------------------------------------------------------- toll leg

def test_fold_reads_capture_per_cell_and_what_the_loop_priced_each_class_at():
    lines = [_toll("BTC-USD.CC", "macd", "15m", -5.0), _toll("BTC-USD.CC", "macd", "15m", 40.0),
             _toll("ETH-USD.CC", "vcp", "1d", 90.0), _toll("CHFSGD.FOREX", "macd", "1d", 3.0, cost=4),
             _toll("AMD.US", "vcp", "1d", 7.0, cost=11), json.dumps({"cell": "x", "outcome": "no data"}),
             "not json"]
    f = cs.fold_toll_rows(lines)
    assert f["best_capture"]["crypto"][("BTC-USD.CC", "macd", "15m")] == 40.0   # best, not last
    assert f["best_capture"]["crypto"][("ETH-USD.CC", "vcp", "1d")] == 90.0
    assert f["loop_priced_at_bps"] == {"crypto": {"160": 3}, "fx": {"4": 1}, "equity": {"11": 1}}
    assert cs.dominant_loop_cost({"160": 100, "11": 3}) == 160.0
    assert cs.dominant_loop_cost({}) is None


def test_toll_curve_is_exact_and_bands_judged_cells_without_a_capture():
    best = {("A", "f", "1d"): 100.0, ("B", "f", "1d"): 50.0, ("C", "f", "1d"): 10.0}
    judged = {("D", "f", "1d"): (None, 160.0),      # cleared 160, capture unknown
              ("E", "f", "1d"): (70.0, 160.0),      # capture on the F28 block
              ("A", "f", "1d"): (None, 160.0)}      # already exact via its toll row
    c = cs.toll_curve(best, [20, 60, 160, 200], judged=judged)
    by = {p["cost_rt_bps"]: p for p in c}
    assert (by[20]["cells_clearing_toll"], by[20]["unknown_above_recorded"]) == (4, 0)   # C(10) < 20
    assert by[60]["cells_clearing_toll"] == 3           # A(100), E(70), D(unknown, cleared 160)
    assert by[160]["cells_clearing_toll"] == 1          # D only (cleared at 160)
    assert (by[200]["cells_clearing_toll"], by[200]["unknown_above_recorded"]) == (0, 1)
    assert by[20]["of_cells"] == 5
    # the monotonicity plant, item 10's own: 0 bps clears strictly more than 160
    c0 = cs.toll_curve(best, [0, 160], judged=judged)
    assert c0[0]["cells_clearing_toll"] > c0[1]["cells_clearing_toll"]


def test_fold_judged_rows_takes_the_f28_capture_and_the_class_cleared_cost():
    lines = [json.dumps({"instrument": "BTC-USD.CC", "family": "macd", "interval": "4h",
                         "f28": {"cost_dial_bps": 210.5}}),
             json.dumps({"instrument": "BTC-USD.CC", "family": "macd", "interval": "4h",
                         "f28": {"cost_dial_bps": None}}),
             json.dumps({"instrument": "AMD.US", "family": "vcp", "interval": "1d"}),
             json.dumps({"no": "instrument"}), "junk"]
    j = cs.fold_judged_rows(lines, cleared_at_by_class={"crypto": 160.0, "equity": 11.0})
    assert j["crypto"][("BTC-USD.CC", "macd", "4h")] == (210.5, 160.0)   # the known capture wins
    assert j["equity"][("AMD.US", "vcp", "1d")] == (None, 11.0)


# -------------------------------------------------------------- judged leg

def test_censoring_is_the_rule_of_three_at_the_reference_rate_never_a_silent_zero():
    p = cs.judged_point(cost_rt_bps=100.0, judged=100, final_pass=0, candidate_cells=1500,
                        reference_pass_rate=8e-4)
    assert p["status"] == cs.CENSORED and "rule of three" in p["why"]
    assert p["judged_needed_rule_of_three"] == 3750
    q = cs.judged_point(cost_rt_bps=100.0, judged=4000, final_pass=0, candidate_cells=1500,
                        reference_pass_rate=8e-4)
    assert q["status"] == cs.RESOLVED and q["pass_rate"] == 0.0
    r = cs.judged_point(cost_rt_bps=100.0, judged=100, final_pass=1, candidate_cells=1500,
                        reference_pass_rate=8e-4,
                        rows=[{"g1_doors": {"a": "PASSED", "b": "FAILED"}, "kc4_pass": True},
                              {"g1_doors": {"a": "PASSED", "b": "PASSED"}, "kc4_pass": False}])
    assert r["status"] == cs.RESOLVED and r["door_pass_rates"] == {"a": 1.0, "b": 0.5}
    assert r["kc4_pass_rate"] == 0.5 and r["pass_rate_ci95"][0] < 0.01 < r["pass_rate_ci95"][1]
    assert cs.judged_point(cost_rt_bps=1, judged=0, final_pass=0, candidate_cells=1,
                           reference_pass_rate=0.01)["status"] == cs.CENSORED
    with pytest.raises(cs.CostSensitivityMisuse):
        cs.judged_point(cost_rt_bps=1, judged=10, final_pass=0, candidate_cells=1,
                        reference_pass_rate=None)


def test_score_interval_brackets_the_rate():
    p, lo, hi = cs.score_interval(1, 1240)
    assert lo < p < hi and lo > 0 and hi < 0.01
    assert cs.score_interval(0, 0) == (0.0, 0.0, 1.0)


# --------------------------------------------------------------- half-cost

def test_half_cost_interpolates_and_names_why_it_cannot():
    curve = [{"cost_rt_bps": 20, "n": 100}, {"cost_rt_bps": 40, "n": 80},
             {"cost_rt_bps": 60, "n": 40}, {"cost_rt_bps": 80, "n": 10}]
    h = cs.half_cost(curve, value_key="n")
    assert h["half_cost_bps"] == pytest.approx(55.0)     # 80 -> 40 crosses 50 at 55
    assert cs.half_cost(curve[:1], value_key="n")["half_cost_bps"] is None
    assert "nothing clears" in cs.half_cost([{"cost_rt_bps": 20, "n": 0},
                                             {"cost_rt_bps": 40, "n": 0}], value_key="n")["why"]
    assert "does not halve" in cs.half_cost([{"cost_rt_bps": 20, "n": 100},
                                             {"cost_rt_bps": 40, "n": 90}], value_key="n")["why"]
    assert cs.half_cost([{"cost_rt_bps": 20, "n": 100}, {"cost_rt_bps": 30, "n": 50}],
                        value_key="n")["half_cost_bps"] == 30


def test_class_grids_crypto_ruled_others_laddered_and_labelled():
    g = cs.class_grid("crypto", 999.0)
    assert g["grid_bps"] == list(cs.CRYPTO_GRID_BPS) and "RULED" in g["basis"]
    f = cs.class_grid("fx", 40.0)
    assert f["grid_bps"] == [20.0, 30.0, 40.0, 60.0, 80.0] and "UNRULED" in f["basis"]
    assert cs.class_grid("equity", None)["grid_bps"] == []


# ------------------------------------------------------------ planted pass

def test_planted_pass_the_weekly_script_runs_the_whole_path_with_a_stub_rejudge(
        tmp_path, monkeypatch):
    w = _script("cost_sensitivity_weekly")
    ls = tmp_path / "data" / "loop_state"
    ls.mkdir(parents=True)
    (ls / "bg_progress.jsonl").write_text("\n".join(
        [_toll("BTC-USD.CC", "macd", "1d", 45.0), _toll("ETH-USD.CC", "vcp", "1d", 150.0),
         _toll("SOL-USD.CC", "macd", "4h", 25.0), _toll("AMD.US", "vcp", "1d", 5.0, cost=11)]
    ) + "\n", encoding="utf-8")
    (ls / "bg_failures.jsonl").write_text(json.dumps(
        {"instrument": "XRP-USD.CC", "family": "macd", "interval": "1d",
         "f28": {"cost_dial_bps": 300.0}}) + "\n", encoding="utf-8")
    (ls / "bg_passes.jsonl").write_text(json.dumps(
        {"instrument": "BOB-USD.CC", "family": "stoch_rsi", "interval": "1d"}) + "\n",
        encoding="utf-8")
    pool = tmp_path / "data" / "trials" / "kc4_pool.jsonl"
    pool.parent.mkdir(parents=True)
    pool.write_text('{"trial_id": "S-BG-1"}\n', encoding="utf-8")
    monkeypatch.setattr(w, "REPO", tmp_path)
    monkeypatch.setattr(w, "POOL", pool)
    monkeypatch.setattr(w, "PROGRESS", ls / "bg_progress.jsonl")
    monkeypatch.setattr(w, "LATEST", tmp_path / "data" / "health" / "cost_sensitivity_latest.json")
    monkeypatch.setattr(w, "THROUGHPUT_REF", tmp_path / "nope.json")
    calls = []

    def stub_rejudge(cost, tag, limit, run_on, workers, seed):
        calls.append((cost, tag, limit, seed))
        d = tmp_path / "artifacts" / "counterfactual" / tag
        d.mkdir(parents=True, exist_ok=True)
        fp = 1 if cost <= 33 else 0
        (d / "summary.json").write_text(json.dumps(
            {"cost_rt_bps": cost, "tally": {"judged": limit, "final_pass": fp},
             "sample_seed": seed}), encoding="utf-8")
        (d / "rows.jsonl").write_text(json.dumps(
            {"g1_doors": {"cost_speed_limit": "PASSED"}, "kc4_pass": bool(fp)}) + "\n",
            encoding="utf-8")
        return {"tally": {"judged": limit, "final_pass": fp}, "elapsed_s": 1.0}

    # budget 2,000 s at the a-priori 0.0036 judged/s/worker x 8 = 5 cells a
    # point: below the rule of three at the planted 0.5 reference rate (6),
    # so a zero is CENSORED and a point with a pass is RESOLVED.
    s = w.run_once(run_on="2026-09-19", budget_s=2_000.0, workers=8, dry_run=False,
                   sample_seed=7, rejudge=stub_rejudge)
    assert s["sample"]["cells_per_point"] == 5
    # F287 / CL-1232 (2026-12-24): a seed per run day and point, derived from
    # the base seed, and the registry's own round trip (160 on the day) first;
    # this pin read a fixed seed 7 and ascending order, the defect itself.
    assert len(calls) == len(cs.CRYPTO_GRID_BPS)
    assert all(c[3] == cs.point_seed(7, "2026-09-19", c[0]) for c in calls)
    assert calls[0][1] == "2026-09-19/rt160" and calls[0][2] == s["sample"]["cells_per_point"]
    assert s["kc4_pool"]["untouched"] is True and s["kc4_pool"]["sha256_before"]
    cr = s["classes"]["crypto"]
    assert cr["toll_leg"]["exact"] is True
    by = {p["cost_rt_bps"]: p for p in cr["toll_leg"]["curve"]}
    # BTC 45, ETH 150, SOL 25 (toll rows) + XRP 300 (F28) + BOB unknown cleared at 160
    assert by[20.0]["cells_clearing_toll"] == 5 and by[200.0]["cells_clearing_toll"] == 1
    assert by[200.0]["unknown_above_recorded"] == 1
    jl = cr["judged_leg"]
    assert len(jl["curve"]) == len(cs.CRYPTO_GRID_BPS) and jl["exact"] is False
    assert {p["status"] for p in jl["curve"] if p["cost_rt_bps"] <= 33} == {cs.RESOLVED}
    assert jl["censored_points"]                       # zeros on a small sample say so
    assert s["reference_pass_rate"]["value"] == pytest.approx(0.5)   # 1 pass / 2 judged
    assert s["classes"]["equity"]["judged_leg"]["curve"] == []
    assert "crypto cells only" in s["classes"]["equity"]["judged_leg"]["half_cost"]["why"]
    assert s["classes"]["crypto"]["loop_priced_at_bps"] == {"160": 3}
    assert (tmp_path / "artifacts" / "counterfactual" / "2026-09-19" / "summary.json").exists()
    assert w.LATEST.exists()
    line = cs.one_line(s)
    assert "crypto: toll half-cost" in line and "untouched=True" in line
    # a pool that changed during the run is RED in the summary
    pool.write_text('{"trial_id": "S-BG-1"}\n{"trial_id": "CF-x"}\n', encoding="utf-8")
    s2 = w.run_once(run_on="2026-09-19", budget_s=0.0, workers=8, dry_run=True, sample_seed=7)
    assert s2["kc4_pool"]["untouched"] is True                  # dry run touches nothing
    # a budget below one cell per point never runs the runner (limit 0 = no limit)
    calls.clear()
    s3 = w.run_once(run_on="2026-09-20", budget_s=1.0, workers=1, dry_run=False,
                    sample_seed=7, rejudge=stub_rejudge)
    assert calls == [] and "budget" in s3["sample"]["skipped"]


# ------------------------------------------------------------------ wiring

def test_the_runner_samples_with_a_seed_the_daemon_and_the_nightly_are_wired():
    src = (REPO / "scripts" / "counterfactual_cost_rejudge.py").read_text(encoding="utf-8")
    assert "sample_seed" in src and "random.Random(int(sample_seed)).sample(" in src
    assert '"sampling"' in src
    dm = _script("daemon_manager")
    argv, log = dm.LOOPS["cost_sensitivity"]
    assert argv[0] == "scripts/cost_sensitivity_weekly.py" and dm.LAUNCH_DATE in argv
    assert "604800" in argv and log.endswith("cost_sensitivity_run.log")
    night = (REPO / "adaptive_apex" / "health" / "full_assurance.py").read_text(encoding="utf-8")
    assert "COST SENSITIVITY (item 10)" in night
    block = night.split("_cost_sensitivity")[1]
    assert 'outcome="SKIPPED"' in block and '"RED" if not (summ.get("kc4_pool")' in block
    mc = (REPO / "scripts" / "mc_cost_sensitivity.py").read_text(encoding="utf-8")
    assert "strictly more cells than 160" in mc and "rule of three" in mc.lower()
    lib = (REPO / "adaptive_apex" / "research" / "cost_sensitivity.py").read_text(encoding="utf-8")
    assert "date.today" not in lib and "datetime.now" not in lib and "import random" not in lib
