"""F193 / CL-748 — H45's gate measurement is CALLED, every night, on the
sealed plants, and says where its truth comes from.

Every plant here is PLANTED in tmp_path (manifest, sealed truth, verdicts);
nothing reads the live estate except the two pins that compare a copied
constant with its owner.
"""
import ast
import hashlib
import json
from pathlib import Path

import pytest

from adaptive_apex.health import gate_measurement as GM
from adaptive_apex.health import plant_weekly as PW

REPO = Path(__file__).resolve().parents[1]
FAMILIES = ("ts_momentum", "breakout", "stretch_reversion", "rsi_reversion")


def _door_states(passed: bool, failing_door: str = "sample_sufficiency") -> dict:
    return {d: ("PASSED" if passed or d != failing_door else "FAILED")
            for d in GM.G1_DOORS}


def _seed(plants: Path, seed: int, *, trend_pass: int = 0, null_pass: int = 0,
          n_trend: int = 6, n_null: int = 6, n_drift: int = 3,
          break_seal: bool = False) -> None:
    """A complete sound seed: honest rows for every family on every symbol,
    and one leak-trap row so `complete_seeds` accepts it. `trend_pass`
    owed-TREND cells (trend families) and `null_pass` NULL cells pass."""
    truth, rows = {}, []
    k = 0
    for cls, n in (("TREND", n_trend), ("NULL", n_null), ("DRIFT", n_drift)):
        for i in range(n):
            sym = f"PLANT-{cls}{i}.US"
            truth[f"s{k}"] = {"symbol": sym, "class": cls,
                              "params": {"sharpe": 0.5} if cls == "DRIFT" else {}}
            k += 1
            for fam in FAMILIES:
                if cls == "TREND" and fam in GM.TREND_FAMILIES:
                    ok = trend_pass > 0
                    trend_pass -= 1 if ok else 0
                elif cls == "NULL":
                    ok = null_pass > 0
                    null_pass -= 1 if ok else 0
                else:
                    ok = False
                rows.append({"symbol": sym, "family": fam, "trap": "none",
                             "final": ok, "kc4_pass": ok,
                             "g1_state": "PASSED" if ok else "FAILED",
                             "g1_doors": _door_states(ok), "judgement": "x"})
    rows.append(dict(rows[0], trap="leak"))
    text = json.dumps(truth)
    digest = hashlib.sha256(text.encode("utf-8")).hexdigest()
    plants.mkdir(parents=True, exist_ok=True)
    (plants / f"truth_{seed}.json").write_text(text, encoding="utf-8")
    (plants / f"manifest_{seed}.json").write_text(
        json.dumps({"truth_sha256": "0" * 64 if break_seal else digest}), encoding="utf-8")
    (plants / f"verdicts_{seed}.jsonl").write_text(
        "".join(json.dumps(r) + "\n" for r in rows), encoding="utf-8")


def _by_q(receipts):
    return {r.question_id: r for r in receipts}


# ---------------------------------------------------------------- RED plant
def test_the_nightly_asks_h45_on_the_plants():
    """CL-748's plant: the nightly calls the ratified measurement. On the
    unchanged code nothing imports gate_measurement outside a test."""
    src = (REPO / "scripts" / "run_health_checker.py").read_text(encoding="utf-8")
    assert "gate_measurement import measurement_receipts" in src
    assert "measurement_receipts(run_on" in src


def test_two_seeds_measure_every_gate_and_name_where_the_truth_came_from(tmp_path):
    root = tmp_path
    plants = root / "data" / "plants"
    _seed(plants, 20261101, trend_pass=3, null_pass=1)
    _seed(plants, 20261108, trend_pass=3, null_pass=1)
    got = _by_q(GM.measurement_receipts("2026-11-19", str(root)))
    assert set(got) == {f"H45.{g}" for g in GM.PLANT_GATES}
    fin = got["H45.final"]
    assert fin.outcome == "GREEN"
    # 24 owed TREND cells (6 symbols x 2 trend families x 2 seeds), 6 passed
    assert "FN=0.75" in fin.detail and "24 truth-positives" in fin.inputs_note
    # 48 NULL cells (6 x 4 families x 2), 2 passed
    assert "FP=0.04" in fin.detail and "48 truth-negatives" in fin.inputs_note
    assert "SEALED PLANTS only" in fin.inputs_note
    assert "20261108, 20261101" in fin.inputs_note
    assert "regime dependence UNMEASURED" in fin.detail
    assert all(r.outcome in ("GREEN", "SKIPPED") for r in got.values())


# ---------------------------------------------------------------- GREEN twin
def test_one_seed_is_under_the_floor_and_reads_unmeasured_not_a_number(tmp_path):
    plants = tmp_path / "data" / "plants"
    _seed(plants, 20261108, trend_pass=3)
    fin = _by_q(GM.measurement_receipts("2026-11-19", str(tmp_path)))["H45.final"]
    # 12 owed TREND cells < 20: FN unmeasured; 24 NULL cells: FP measured
    assert "FN=" not in fin.detail and "FP=0.00" in fin.detail
    assert "12 truth-positives" in fin.inputs_note


def test_no_sound_seed_is_one_skipped_receipt_never_an_error(tmp_path):
    got = GM.measurement_receipts("2026-11-19", str(tmp_path))
    assert [(r.question_id, r.outcome) for r in got] == [("H45.plants", "SKIPPED")]
    assert "UNMEASURED" in got[0].detail


def test_a_broken_seal_is_skipped_and_named_never_read(tmp_path):
    plants = tmp_path / "data" / "plants"
    _seed(plants, 20261101, trend_pass=12)
    _seed(plants, 20261108, break_seal=True)
    fin = _by_q(GM.measurement_receipts("2026-11-19", str(tmp_path)))["H45.final"]
    assert "seal broken: 20261108" in fin.inputs_note
    assert "seeds 20261101 " in fin.inputs_note


def test_reversion_families_on_trend_and_drift_cells_are_never_counted():
    by_symbol = {"T": {"class": "TREND"}, "D": {"class": "DRIFT"},
                 "N": {"class": "NULL"}}
    rows = [{"symbol": s, "family": f, "final": False, "kc4_pass": False,
             "g1_state": "FAILED", "g1_doors": _door_states(False)}
            for s in ("T", "D", "N") for f in FAMILIES]
    obs = [o for o in GM.plant_observations(rows, by_symbol, 1) if o.gate == "final"]
    assert sum(o.truth_positive for o in obs) == 2      # T x two trend families
    assert sum(not o.truth_positive for o in obs) == 4  # N x four families


def test_cannot_evaluate_refuses_like_failed():
    row = {"g1_doors": {"regime_lag": "CANNOT_EVALUATE"}}
    assert GM._gate_passed(row, "regime_lag") is False
    assert GM._gate_passed({}, "regime_lag") is None


def test_more_than_one_regime_still_prints_the_breakdown():
    obs = [GM.GateObservation("g", True, i % 2 == 0, reg, "planted:1")
           for reg in ("A", "B") for i in range(40)]
    r = GM.gate_receipt("2026-11-19", GM.measure_gate("g", obs))
    assert "FN[A]=" in r.detail and "FN[B]=" in r.detail


# ------------------------------------------------- pins against the owners
def test_the_doors_copy_equals_the_judges_own():
    from adaptive_apex.research.robustness_gate import GATE_ONE_DOORS
    assert GM.G1_DOORS == tuple(GATE_ONE_DOORS)


def test_the_trend_families_are_the_harness_families_minus_its_reversions():
    tree = ast.parse((REPO / "scripts" / "plant_strategies.py").read_text(encoding="utf-8"))
    fams = None
    for node in ast.walk(tree):
        if isinstance(node, ast.Assign) and any(
                getattr(t, "id", "") == "DEFAULT_FAMILIES" for t in node.targets):
            fams = ast.literal_eval(node.value)
    assert fams is not None
    assert set(GM.TREND_FAMILIES) == {f for f in fams if "reversion" not in f}


def test_complete_seeds_is_newest_first_and_newest_complete_seed_agrees(tmp_path):
    plants = tmp_path / "plants"
    _seed(plants, 20261101)
    _seed(plants, 20261108)
    assert PW.complete_seeds(str(plants), sound=True) == [20261108, 20261101]
    assert PW.newest_complete_seed(str(plants), sound=True) == 20261108
    assert PW.complete_seeds(str(tmp_path / "absent")) == []


def test_the_measurement_never_alarms():
    """H45: a measurement is information. No code path here yields AMBER/RED."""
    src = (REPO / "adaptive_apex" / "health" / "gate_measurement.py").read_text(encoding="utf-8")
    assert '"AMBER"' not in src and '"RED"' not in src
