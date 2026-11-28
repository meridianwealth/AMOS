"""Crowding v2 — the planted-world gate and the ratified steps' pins
(operator instruction 2026-09-02, addendum 178).

Pins: every world reads inside its band; the two diagnostics prove steps
1 and 3 necessary (fixed betas drift on world E, the missing benchmark
fails world F outright); raw-return v1 is blind in sector worlds; the
quintile tilt is slow (thin history unmeasured); the index term is
neutral-with-gap when unmeasured; hygiene excludes with reasons; and the
switch-on gate is fail-closed on an absent record.
"""

from __future__ import annotations

import pytest

from adaptive_apex.prospecting.crowding import (
    crowding_index_term,
    hygiene_filter,
    quintile_score,
)
from adaptive_apex.prospecting.crowding_harness import (
    BANDS,
    WORLDS,
    gate_is_open,
    measure_world,
    run_gate,
)

SEEDS = (7, 8, 9)  # fixed for suite determinism; the OPERATIONAL gate
                   # runs fresh seeds per H9 — that run's record is the
                   # switch-on evidence, not this test's.


@pytest.fixture(scope="module")
def worlds():
    return {w: [measure_world(w, 1000 * ord(w) + s) for s in SEEDS]
            for w in WORLDS}


def test_every_world_reads_inside_its_band(worlds):
    for w in WORLDS:
        mean = sum(r["v2"] for r in worlds[w]) / len(SEEDS)
        lo, hi = BANDS[w]
        assert lo <= mean <= hi, f"world {w}: {mean:.3f} outside [{lo},{hi}]"


def test_step1_rolling_betas_beat_fixed_on_the_loading_jump(worlds):
    e = worlds["E"]
    v2 = abs(sum(r["v2"] for r in e) / len(SEEDS))
    fixed = abs(sum(r["fixed_beta"] for r in e) / len(SEEDS))
    assert fixed > 2 * v2, (
        "world E: fixed betas should read the loading jump as crowding "
        f"while rolling betas absorb it (fixed {fixed:.3f} vs v2 {v2:.3f})")


def test_step3_the_benchmark_nets_the_hidden_factor(worlds):
    f = worlds["F"]
    v2 = abs(sum(r["v2"] for r in f) / len(SEEDS))
    nobench = sum(r["no_benchmark"] for r in f) / len(SEEDS)
    assert nobench > 0.2 and v2 < 0.13, (
        f"world F: without the benchmark the hidden factor reads as "
        f"crowding ({nobench:.3f}); with it, {v2:.3f}")


def test_raw_return_v1_is_blind_in_sector_worlds(worlds):
    for w in ("A", "E", "F"):  # no crowding planted in any of these
        raw = sum(r["raw_v1"] for r in worlds[w]) / len(SEEDS)
        assert raw > 0.4, f"world {w}: raw v1 read {raw:.3f}"


def test_the_gate_refuses_to_write_a_failing_record(tmp_path):
    record = run_gate(seed_base=99, n_seeds=3, run_on="2026-09-02",
                      out_path=tmp_path / "gate.json")
    assert record["passed"] and (tmp_path / "gate.json").exists()
    ok, reason = gate_is_open(tmp_path / "gate.json")
    assert ok
    ok2, reason2 = gate_is_open(tmp_path / "absent.json")
    assert not ok2 and "OFF" in reason2  # fail-closed on absence


def test_the_quintile_tilt_is_slow_and_the_term_neutral_when_unmeasured():
    score, basis = quintile_score(0.3, history=[0.1] * 5)
    assert score is None and "slow by design" in basis
    score2, _ = quintile_score(0.3, history=[0.0, 0.05, 0.1, 0.15, 0.2,
                                             0.25, 0.28, 0.32, 0.4, 0.5])
    assert score2 == pytest.approx(0.75)  # 4th quintile of 5
    term, note = crowding_index_term(None)
    assert term == 1.0 and "gap declared" in note
    term2, _ = crowding_index_term(1.0)
    assert term2 == pytest.approx(1.0 - 0.999)  # clipped, never zero-kills


def test_hygiene_excludes_with_reasons():
    v = hygiene_filter(
        ["GOOD", "PENNY", "THIN", "UNVETTED"],
        last_price={"GOOD": 50.0, "PENNY": 0.4, "THIN": 12.0,
                    "UNVETTED": 30.0},
        median_dollar_volume={"GOOD": 5e6, "PENNY": 5e6, "THIN": 2e4,
                              "UNVETTED": None})
    assert v.eligible == ("GOOD",)
    assert "penny" in v.excluded["PENNY"]
    assert "thin" in v.excluded["THIN"]
    assert "unvetted" in v.excluded["UNVETTED"]
