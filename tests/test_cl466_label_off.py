"""F122 / CL-466 — item 11's PROVISIONAL label comes off every sized basis, citing the ruling.

RULED by Hussain, "yes", option (1), as R-CL466-1 in ledger addendum 1008 (2026-10-30): the
evidence shrink's measured growth trade IS item 11's intent, and the ruled 30-observation count
floor STANDS beneath it — a row below the floor stays UNSIZED_BELOW_FLOOR and its WOULD-read is
a record, never a size. Before this build every sized basis still read "PROVISIONAL ... awaits
the ruling" fourteen days after the ruling was given (the plant).

The plant: every surface that carried the label carries the ruling instead, read through the
SAME callers the T2 station and the envelope engine use. The twin: the floor half of the
ruling — the shrink never sizes a series below 30 informative observations, however strong.
"""
from __future__ import annotations

import random
from pathlib import Path

from adaptive_apex.testing import evidence_sizing as ev
from adaptive_apex.testing.budget_estimator import estimate_budget
from adaptive_apex.testing.dynamic_envelope import compute_envelope

REPO = Path(__file__).resolve().parents[1]
CITE = "R-CL466-1"


def _trades(n, mean=0.01, sd=0.03, seed=1):
    rng = random.Random(seed)
    return [rng.gauss(mean, sd) for _ in range(n)]


def _budget(returns):
    return estimate_budget(strategy_id="S", venue="kraken", declared_side_cost_bps=80.0,
                           median_dollar_volume=50_000_000.0, capital_gbp=1000.0,
                           forward_returns=returns, current_drawdown=0.0, ruled_dd_limit=0.30)


def test_the_ruling_is_named_once_in_item_11s_own_module():
    assert CITE in ev.RULED_BASIS and "addendum 1008" in ev.RULED_BASIS
    assert "PROVISIONAL" not in ev.RULED_BASIS


def test_plant_a_sized_budget_basis_cites_the_ruling_not_the_label():
    b = _budget(_trades(60))
    assert b.evidence["status"] == ev.SIZED and b.recommended_gbp is not None
    assert "PROVISIONAL" not in b.basis
    assert ev.RULED_BASIS in b.basis


def test_plant_a_sized_envelope_reason_cites_the_ruling_not_the_label(tmp_path):
    out = compute_envelope(
        tmp_path / "env.jsonl", computed_on="2026-11-13",
        book_returns=_trades(200, mean=0.0006, sd=0.008), ladder_ceiling_fraction=1.0,
        class_vols={"spot_equity": 0.01},
        strategies=[{"strategy_id": "S-EVID", "slot_class": "spot_equity",
                     "forward_returns": _trades(60), "current_drawdown": 0.0}],
        ruled_dd_limit=0.2)
    (s,) = out.sizings
    assert s.size_fraction > 0
    assert "PROVISIONAL" not in s.reason and CITE in s.reason


def test_plant_the_nightly_line_and_the_gate_docstring_cite_the_ruling():
    night = (REPO / "adaptive_apex" / "health" / "full_assurance.py").read_text(encoding="utf-8")
    block = night.split("def _size_by_evidence")[1].split("guarded(")[0]
    assert "item 11 ruling open" not in block and "RULED_BASIS" in block
    gate = (REPO / "scripts" / "mc_size_by_evidence.py").read_text(encoding="utf-8")
    doc = gate.split('"""')[1]
    assert CITE in doc and "addendum 1008" in doc
    assert "VERDICT: RED on the pre-registration" in doc        # the record stays as measured


def test_twin_the_floor_stands_beneath_the_shrink():
    strong = _trades(29, mean=0.03, sd=0.01)                   # t^2 far above 1, one short
    e = ev.evidence_sizing(strong)
    assert e.status == ev.UNSIZED_BELOW_FLOOR and e.sized_fraction == 0.0
    assert e.shrink > 0.9 and "WOULD be" in e.basis
    b = _budget(strong)
    assert b.recommended_gbp is None and b.evidence["status"] == ev.UNSIZED_BELOW_FLOOR
    at = ev.evidence_sizing(_trades(30, mean=0.03, sd=0.01))
    assert at.status == ev.SIZED and at.sized_fraction > 0
