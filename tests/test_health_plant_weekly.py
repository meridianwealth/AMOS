"""I23 HC-PLANT-WEEKLY — the sealed-plant harness is read weekly as a
three-state door tally and a level criterion; a dead door and a level
leak turn it non-green. Planted fixtures on a temporary plants dir.
"""

from __future__ import annotations

import ast
import hashlib
import json
from pathlib import Path

from adaptive_apex.health.plant_weekly import (fresh_seed, newest_complete_seed,
                                               plant_weekly_receipts, receipts_from_tally, tally)

REPO = Path(__file__).resolve().parents[1]


def _plants(root: Path, seed: int, rows, truth):
    root.mkdir(parents=True, exist_ok=True)
    tj = json.dumps(truth, indent=2, sort_keys=True)
    (root / f"truth_{seed}.json").write_text(tj, encoding="utf-8")
    (root / f"manifest_{seed}.json").write_text(json.dumps(
        {"seed": seed, "symbols": [v["symbol"] for v in truth.values()],
         "truth_sha256": hashlib.sha256(tj.encode("utf-8")).hexdigest()}), encoding="utf-8")
    with open(root / f"verdicts_{seed}.jsonl", "w", encoding="utf-8") as fh:
        for r in rows:
            fh.write(json.dumps(r) + "\n")


def _truth():
    return {"A": {"class": "NULL", "params": {}, "symbol": "P-A"},
            "B": {"class": "DRIFT", "params": {"sharpe": 1.0}, "symbol": "P-B"},
            "C": {"class": "TREND", "params": {}, "symbol": "P-C"}}


def _row(sym, fam, trap="none", final=False, g2=0.5, doors=None):
    d = doors or {"regime_lag": "PASSED", "kc1_risk_gate": "FAILED" if not final else "PASSED",
                  "drawdown_envelope": "CANNOT_EVALUATE" if sym == "P-A" else "PASSED"}
    return {"symbol": sym, "family": fam, "trap": trap, "final": final, "g2": g2, "g1_doors": d}


def test_a_door_with_one_state_across_every_cell_is_dead_and_amber(tmp_path):
    rows = [_row("P-A", "f"), _row("P-B", "f", final=True), _row("P-C", "f"),
            _row("P-A", "f", trap="leak", g2=0.6), _row("P-B", "f", trap="leak", final=True, g2=0.4)]
    _plants(tmp_path, 1, rows, _truth())
    t = tally(1, str(tmp_path))
    assert t["dead_doors"] == ["regime_lag"] and t["doors"]["drawdown_envelope"]["CANNOT_EVALUATE"] == 1
    assert t["power"] == {"DRIFT@1.0": (1, 1), "NULL": (0, 1), "TREND": (0, 1)}
    rs = {r.question_id: r for r in receipts_from_tally("2026-10-03", t)}
    assert rs["HC.plants.doors"].outcome == "AMBER" and "regime_lag" in rs["HC.plants.doors"].detail
    # I49 (2026-10-05): one TREND cell cannot show a shortfall against the
    # first door's ceiling, and DRIFT is buy-and-hold's class — not counted
    assert rs["HC.plants.power"].outcome == "GREEN" and "H2's 0.80" in rs["HC.plants.power"].detail
    assert "DRIFT@1.0 1/1" in rs["HC.plants.power"].detail and "not counted" in rs["HC.plants.power"].detail
    # the leak lifted one of two pairs: not a majority, GREEN, pass-rate shift printed
    assert rs["HC.plants.leak"].outcome == "GREEN" and "1/2 pairs" in rs["HC.plants.leak"].detail
    assert "pass-rate shift +0" in rs["HC.plants.leak"].detail


def test_a_leak_that_lifts_the_level_on_most_pairs_is_amber_even_when_no_verdict_moves(tmp_path):
    honest = [_row(s, "f", g2=0.5, doors={"d1": "PASSED" if s == "P-A" else "FAILED"}) for s in ("P-A", "P-B", "P-C")]
    leak = [_row(s, "f", trap="leak", g2=0.7, doors={"d1": "FAILED"}) for s in ("P-A", "P-B", "P-C")]
    _plants(tmp_path, 2, honest + leak, _truth())
    rs = {r.question_id: r for r in receipts_from_tally("2026-10-03", tally(2, str(tmp_path)))}
    assert rs["HC.plants.leak"].outcome == "AMBER" and "3/3 pairs" in rs["HC.plants.leak"].detail
    assert "pass-rate shift +0" in rs["HC.plants.leak"].detail      # invisible to a pass-rate criterion
    assert rs["HC.plants.doors"].outcome == "GREEN"                   # d1 came out both ways


def test_a_broken_seal_is_refused(tmp_path):
    _plants(tmp_path, 3, [_row("P-A", "f"), _row("P-A", "f", trap="leak")], _truth())
    (tmp_path / "truth_3.json").write_text("{}", encoding="utf-8")
    try:
        tally(3, str(tmp_path))
    except ValueError as exc:
        assert "hash" in str(exc)
    else:
        raise AssertionError("a tampered truth was accepted")


def test_the_newest_complete_seed_needs_both_phases_and_the_receipts_say_which_run_was_read(tmp_path):
    plants = tmp_path / "data" / "plants"
    _plants(plants, 20260901, [_row("P-A", "f"), _row("P-A", "f", trap="leak")], _truth())
    _plants(plants, 20260908, [_row("P-A", "f")], _truth())            # judge ran, trap did not
    assert newest_complete_seed(str(plants)) == 20260901
    rs = plant_weekly_receipts("2026-10-03", repo_root=str(tmp_path), launch=False)
    assert all("seed 20260901, the newest sound run" in r.inputs_note for r in rs)
    assert fresh_seed("2026-10-03") == 20261003
    empty = tmp_path / "e"
    (empty / "data" / "plants").mkdir(parents=True)
    rs = plant_weekly_receipts("2026-10-03", repo_root=str(empty), launch=False)
    assert len(rs) == 1 and rs[0].outcome == "SKIPPED" and "no sound" in rs[0].detail


def test_the_weekly_tier_asks_the_question():
    src = (REPO / "scripts" / "run_health_checker.py").read_text(encoding="utf-8")
    tree = ast.parse(src)
    fn = [n for n in ast.walk(tree) if isinstance(n, ast.FunctionDef) and n.name == "run_weekly_heavy"][0]
    names = [getattr(n.func, "id", "") for n in ast.walk(fn) if isinstance(n, ast.Call)]
    assert names.count("plant_weekly_receipts") == 1


def test_a_run_whose_every_cell_raised_is_a_broken_harness_not_a_vacuous_green(tmp_path):
    """2026-10-05: seed 20261004 raised FileNotFoundError on 192 of 192 cells.
    Over those rows the door tally is empty, so "every door came out more
    than one way" would read GREEN on a crashed harness. Two-way: the
    all-raised newest run reads ERROR by name and the reading falls back to
    the newest SOUND seed; a sound newest run reads GREEN."""
    plants = tmp_path / "data" / "plants"
    _plants(plants, 20260901, [_row("P-A", "f"), _row("P-B", "f", final=True),
                               _row("P-A", "f", trap="leak")], _truth())
    raised = [dict(_row("P-A", "f"), judgement="RAISED FileNotFoundError: dials", g1_doors={}),
              dict(_row("P-A", "f", trap="leak"), judgement="RAISED FileNotFoundError: dials", g1_doors={})]
    _plants(plants, 20260908, raised, _truth())
    assert newest_complete_seed(str(plants)) == 20260908
    assert newest_complete_seed(str(plants), sound=True) == 20260901
    rs = {r.question_id: r for r in plant_weekly_receipts("2026-10-05", repo_root=str(tmp_path), launch=False)}
    assert rs["HC.plants.harness"].outcome == "ERROR" and "every one of 2 cells RAISED" in rs["HC.plants.harness"].detail
    assert "FileNotFoundError" in rs["HC.plants.harness"].detail
    assert "seed 20260901, the newest sound run" in rs["HC.plants.doors"].inputs_note
    assert rs["HC.plants.doors"].outcome != "GREEN" or "regime_lag" not in rs["HC.plants.doors"].detail
    # the twin: the newest run judged every cell
    _plants(plants, 20260915, [_row("P-A", "f"), _row("P-B", "f", final=True),
                               _row("P-A", "f", trap="leak")], _truth())
    rs = {r.question_id: r for r in plant_weekly_receipts("2026-10-05", repo_root=str(tmp_path), launch=False)}
    assert rs["HC.plants.harness"].outcome == "GREEN" and "none raised" in rs["HC.plants.harness"].detail
    assert "seed 20260915" in rs["HC.plants.doors"].inputs_note


# ---- I49 (2026-10-05; research/R-I49-power-line.md): the power line grades
# the class a timing family is FOR against what MinTRL itself would pass at the
# development length, never DRIFT against H2's bare 0.80 — two-way.

def test_trend_far_below_the_first_doors_ceiling_is_amber():
    from adaptive_apex.health.plant_weekly import power_receipt
    t = {"power": {"TREND": (0, 24), "NULL": (0, 24), "DRIFT@0.25": (0, 12)}}
    r = power_receipt("2026-10-05", t, "n")
    assert r.outcome == "AMBER" and "POWER LOST BEYOND THE SIGNIFICANCE DOOR" in r.detail
    assert "ceiling 0.57" in r.detail


def test_trend_at_its_ceiling_with_drift_failing_is_green():
    from adaptive_apex.health.plant_weekly import power_receipt
    # the old line read this AMBER ("best DRIFT pass rate 0.00"); a timing
    # family failing buy-and-hold's class is the gate working
    t = {"power": {"TREND": (14, 24), "NULL": (1, 24), "DRIFT@1.0": (0, 12)}}
    r = power_receipt("2026-10-05", t, "n")
    assert r.outcome == "GREEN" and "DRIFT@1.0 0/12" in r.detail


def test_null_passing_beyond_its_band_is_amber_even_with_trend_healthy():
    from adaptive_apex.health.plant_weekly import power_receipt
    t = {"power": {"TREND": (14, 24), "NULL": (8, 24)}}
    r = power_receipt("2026-10-05", t, "n")
    assert r.outcome == "AMBER" and "NULL FALSE PASS" in r.detail


def test_the_ceiling_matches_the_simulated_power_ceiling():
    from adaptive_apex.health.plant_weekly import first_door_ceiling
    # scripts/mc_gate_power_ceiling.py measured 0.98 at Sharpe 1.0, 0.57 at 0.5
    assert abs(first_door_ceiling(1.0, 3300) - 0.98) < 0.01
    assert abs(first_door_ceiling(0.5, 3300) - 0.57) < 0.01
