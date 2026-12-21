"""CL-1485 (F02, session A14): mc_f70_data_acts's S4 plant must red S4 by a GUESS, not by starvation.

`--plant guess_small` used to set only `split_adjust.NOISE_K = 0`. S4's scope read that same planted
value (z_nominal < 0.25 * NOISE_K), so it selected no rows, and S4's `len(small) > 0` failed. S4 read
RED, but its catch (a sub-noise split applied at a guess) was never exercised. Condition 3's floor
(NOISE_MIN_LOG) still refused every small split. A7 measured it at blob 347cf28c on seed 20261013:
150 small rows, 0 applied.

RED plant: under the plant, S4 has rows in scope AND a guess is applied among them. GREEN twin: the
same part and judge, unplanted, are GREEN on the same scope. Both run the gate in-process on
part_s only. monkeypatch restores every constant the plant moves.
"""
import importlib.util
import pathlib

import pytest

from adaptive_apex.data_vendors import market_data as md
from adaptive_apex.series import split_adjust as sa

GATE = pathlib.Path(__file__).resolve().parents[1] / "scripts" / "mc_f70_data_acts.py"
SEED = 20261013


def _gate():
    spec = importlib.util.spec_from_file_location("mc_f70_data_acts_cl1485", GATE)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


@pytest.fixture
def gate(monkeypatch):
    # snapshot what the plant (and main's CL-984 pin) may move, so teardown restores it
    for name in ("NOISE_K", "NOISE_MIN_LOG"):
        monkeypatch.setattr(sa, name, getattr(sa, name))
    monkeypatch.setattr(md, "NON_US_ADJUSTED_DEFAULT", False)
    return _gate()


def _small_rows(g, res):
    return [r for r in res["rows"] if r["state"] == "RAW" and r["off"] <= 3
            and r["z_nominal"] < 0.25 * sa.NOISE_K
            and (r.get("shape") != "intraday" or abs(g.math.log(r["ratio"])) < sa.WITNESS_MIN_LOG)]


def test_red_plant_guess_small_reds_s4_by_an_applied_guess_not_an_empty_scope(gate):
    gate._apply_plant("guess_small")
    res = gate.part_s(SEED)
    ok = gate.judge_s(res)
    counts = ok["_counts"]
    assert counts["small_raw"] > 0, f"S4's scope is empty under the plant: {counts}"
    small = [r for r in res["rows"] if r["state"] == "RAW" and r["off"] <= 3
             and r["z_nominal"] < 0.25 * gate.SCOPE_NOISE_K
             and (r.get("shape") != "intraday" or abs(gate.math.log(r["ratio"])) < sa.WITNESS_MIN_LOG)]
    assert any(r["verdict"] == sa.APPLIED or r["changed"] for r in small), \
        "the plant applied no sub-noise split, so S4's catch is never exercised"
    assert ok["S4"] is False


def test_green_twin_unplanted_s4_is_green_on_the_same_scope(gate):
    res = gate.part_s(SEED)
    ok = gate.judge_s(res)
    assert gate.SCOPE_NOISE_K == sa.NOISE_K
    assert ok["_counts"]["small_raw"] == len(_small_rows(gate, res)) > 0
    assert ok["S4"] is True
