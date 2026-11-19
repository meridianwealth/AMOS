"""F03 / CL-847: screening reaches a strategy that is ALREADY admitted.

The row: *"Screening is read only at the forward intake ... an already-admitted
strategy is not held when its instrument later reads NEEDS_LOOKTHROUGH or
FAIL"*. `forward_holds.screening_held` applies sub-ruling 2's testing column
(addendum 665) to the admitted pool.

RED plants: a downgraded instrument, a FAIL instrument, and a downgraded basket
member each hold the admitted strategy. GREEN twins: a PASS pool holds nothing,
and a quarantine that is later lifted releases the strategy.
"""

from __future__ import annotations

import json
import os

import pytest

from adaptive_apex.testing import forward_holds as fh


def _root(tmp_path, register_rows, universe):
    root = tmp_path / "estate"
    (root / "data" / "compliance").mkdir(parents=True)
    with open(root / "data" / "compliance" / "screening_register.jsonl", "w",
              encoding="utf-8") as f:
        for r in register_rows:
            f.write(json.dumps(r) + "\n")
    fh._UNIVERSE[str(root)] = universe
    return str(root)


@pytest.fixture(autouse=True)
def _clear_universe_cache():
    yield
    fh._UNIVERSE.clear()


def _scr(inst, verdict):
    return {"instrument": inst, "verdict": verdict, "basis": "b",
            "screened_on": "2026-08-28"}


def _rat(inst, verdict, on):
    return dict(_scr(inst, verdict), kind="ratification", screened_on=on)


UNI = {"DE.US": {"symbol": "DE.US", "screening": "PASS", "_class": "us_equity"},
       "IEF": {"symbol": "IEF", "screening": "FAIL", "_class": "etf"},
       "SPUS": {"symbol": "SPUS", "screening": "PASS", "_class": "etf"},
       "HON.US": {"symbol": "HON.US", "screening": "PASS", "_class": "us_equity"}}


# ---- RED plants ----------------------------------------------------------

def test_a_quarantine_holds_a_strategy_already_admitted(tmp_path):
    root = _root(tmp_path, [_rat("DE.US", "NEEDS_LOOKTHROUGH", "2026-11-19")], UNI)
    held = fh.screening_held([{"strategy_id": "HOLD-DE.US-1d",
                               "instrument": "DE.US"}], root=root)
    assert list(held) == ["HOLD-DE.US-1d"]
    assert "WAITING ON SCREENING" in held["HOLD-DE.US-1d"]


def test_a_fail_instrument_is_never_tested_after_admission(tmp_path):
    root = _root(tmp_path, [_scr("IEF", "FAIL")], UNI)
    held = fh.screening_held([{"strategy_id": "S-IEF", "instrument": "IEF"}],
                             root=root)
    assert "never tested" in held["S-IEF"]


def test_one_downgraded_basket_member_holds_the_basket(tmp_path):
    root = _root(tmp_path, [_rat("HON.US", "NEEDS_LOOKTHROUGH", "2026-11-19")], UNI)
    held = fh.screening_held([{"strategy_id": "B-1", "instrument": "DE.US",
                               "instruments": ["DE.US", "HON.US"]}], root=root)
    assert "HON.US" in held["B-1"]


# ---- GREEN twins ---------------------------------------------------------

def test_a_screened_pool_holds_nothing(tmp_path):
    root = _root(tmp_path, [_scr("SPUS", "PASS")], UNI)
    rows = [{"strategy_id": "BH-SPUS", "instrument": "SPUS"},
            {"strategy_id": "HOLD-DE.US-1d", "instrument": "DE.US"}]
    assert fh.screening_held(rows, root=root) == {}


def test_a_lifted_quarantine_releases_the_strategy(tmp_path):
    root = _root(tmp_path, [_rat("DE.US", "NEEDS_LOOKTHROUGH", "2026-11-19"),
                            _rat("DE.US", "PASS", "2026-12-01")], UNI)
    assert fh.screening_held([{"strategy_id": "HOLD-DE.US-1d",
                               "instrument": "DE.US"}], root=root) == {}


# ---- beyond the check (R3) -----------------------------------------------

def test_an_unreadable_register_refuses_rather_than_admitting(tmp_path):
    root = _root(tmp_path, [], UNI)
    p = os.path.join(root, "data", "compliance", "screening_register.jsonl")
    with open(p, "w", encoding="utf-8") as f:
        f.write('{"instrument": "DE.US", "verdict": \n')
    with pytest.raises(ValueError):
        fh.screening_held([{"strategy_id": "X", "instrument": "DE.US"}], root=root)


# ---- the runner wiring (part 2) -------------------------------------------

def _source(path):
    import pathlib
    return (pathlib.Path(__file__).resolve().parents[1] / path).read_text(
        encoding="utf-8")


def test_the_t1_paper_runner_holds_a_screening_held_strategy_by_name():
    """RED on part 1 (no caller); GREEN once T1 reads the hold before it steps
    and records the hold in its blocked snapshot."""
    import ast
    src = _source("scripts/t1_paper_run.py")
    calls = [n for n in ast.walk(ast.parse(src)) if isinstance(n, ast.Call)
             and getattr(n.func, "id", getattr(n.func, "attr", None))
             in ("screening_held", "_screening_held")]
    assert calls, "T1 never asks the screening hold"
    i_hold = src.index("_screening_held(strategies")
    i_step = src.index("forward_params(s)")
    assert i_hold < i_step, "the hold must be read before a strategy steps"
    assert "if sid in _scr_held:" in src


def test_the_t2_runner_holds_a_screening_held_strategy_at_t1_by_name():
    """RED at ff3c4d5d (only T1 reads the hold); GREEN once T2 reads it once,
    before any strategy is gated, and a held strategy reads HOLDING_AT_T1 with
    its screening reason: sub-ruling 2's testing column covers T2 too."""
    import ast
    src = _source("scripts/t2_live_run.py")
    calls = [n for n in ast.walk(ast.parse(src)) if isinstance(n, ast.Call)
             and getattr(n.func, "id", getattr(n.func, "attr", None))
             in ("screening_held", "_screening_held")]
    assert len(calls) == 1, "T2 never asks the screening hold (or asks twice)"
    i_hold = src.index("_screening_held(strategies")
    i_gate = src.index("gate = t2_promotion_gate(")
    assert i_hold < i_gate, "the hold must be read before a strategy is gated"
    i_test = src.index("if sid in _scr_held:")
    assert i_test < i_gate
    assert '"HOLDING_AT_T1"' in src[i_test:i_gate]
