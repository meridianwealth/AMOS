"""CL-503 (F10 LOOP-COST-INPUT): the hold-premium route's judged rows carry
the charged cost, and a hold pass T2 cannot price names its registration —
F10's contract (CL-06, CL-14) on the estate's second judge.

On 2026-11-03 all 34 `HOLD-*` passes in the pass ledger carried no `cost`
block and none wrote a registration need, though 33 of their instruments were
refused at T2 for want of a schedule. Built: `PremiumStage.observe` takes the
loop's `cost_source` and `cost_basis`, every judged hold row carries
`cell_cost.cost_record`, and a single-name final pass whose source is not the
registry appends `cell_cost.registration_need` to the loop's needs store.

The judge (`hold_route.judge_hold`) is stubbed to a fixed PASS, as in
`tests/test_cl484_premium_data_block.py`: these tests pin the RECORD. Hermetic
(tmp_path cache and stores).
"""
from __future__ import annotations

import json
import math
import pathlib

import pytest

from adaptive_apex.data_vendors import market_data as md
from adaptive_apex.research import cell_cost as cc
from adaptive_apex.research import hold_route as hr
from adaptive_apex.research import premium_stage as ps

REPO = pathlib.Path(__file__).resolve().parents[1]
LOOP_SRC = (REPO / "scripts" / "loop_background.py").read_text(encoding="utf-8")


def _series(n=400, drift=0.004, base=100.0, y0=2010):
    out, v = [], base
    for k in range(n):
        v *= math.exp(drift + (0.01 if k % 2 else -0.01))
        out.append((f"{y0 + k // 200}-{1 + (k % 200) // 28:02d}-{1 + (k % 200) % 28:02d}",
                    float(f"{v:.6f}")))
    return out


def _fake_judge(dev, held, **kw):
    return {"judgement": "PASS", "g2_creation_score": 1.0, "final_pass": True,
            "judgement_reason": "stub"}


@pytest.fixture
def cache(tmp_path, monkeypatch):
    c = tmp_path / "cache"
    monkeypatch.setattr(md, "CACHE", c)
    monkeypatch.setattr(md, "VINTAGES", c / "vintages", raising=False)
    monkeypatch.setattr(md, "_TOUCHED", {}, raising=False)
    monkeypatch.setattr(hr, "judge_hold", _fake_judge)
    return c


def _stage(tmp_path, needs=True):
    d = tmp_path / "s"
    d.mkdir(parents=True, exist_ok=True)
    return ps.PremiumStage(pool_path=d / "pool.jsonl", passes_path=d / "passes.jsonl",
                           failures_path=d / "failures.jsonl",
                           bucket_record=d / "bucket.jsonl", run_on="2026-11-03",
                           seed=1, bucket_of={}, log=lambda *_: None,
                           asset_class_of=lambda s: hr.EQUITY,
                           needs_path=(d / cc.REGISTRATION_NEEDS_BASENAME) if needs else None)


def _rows(path):
    if path is None or not path.exists():
        return []
    return [json.loads(x) for x in path.read_text(encoding="utf-8").splitlines() if x.strip()]


def _pass(stage, sym, **kw):
    rows = _series()
    stage.observe(sym=sym, interval="1d", series=rows, labels={d for d, _ in rows},
                  cost=0.002, **kw)
    return next(r for r in _rows(stage.passes) if r.get("instrument") == sym)


# ─────────────────────────────────────────────── the row carries its cost

def test_plant_a_hold_pass_on_an_unregistered_instrument_records_cost_and_names_its_need(cache, tmp_path):
    st = _stage(tmp_path)
    row = _pass(st, "ZZZ.US", cost_source="class_interim", cost_basis="equity interim 20 bps")
    assert row["cost"]["source"] == "class_interim"
    assert row["cost"]["t2_priceable"] is False
    assert row["cost"]["round_trip_bps"] == pytest.approx(20.0)
    needs = _rows(st.needs)
    assert len(needs) == 1 and needs[0]["instrument"] == "ZZZ.US"
    assert needs[0]["strategy_id"] == row["strategy_id"]
    assert "register a dated cost schedule" in needs[0]["act"]


def test_twin_a_registry_priced_hold_pass_records_cost_and_writes_no_need(cache, tmp_path):
    st = _stage(tmp_path)
    row = _pass(st, "AAA.US", cost_source=cc.REGISTRY, cost_basis="registry schedule")
    assert row["cost"]["source"] == cc.REGISTRY and row["cost"]["t2_priceable"] is True
    assert _rows(st.needs) == []


def test_a_caller_naming_no_source_is_unrecorded_never_guessed(cache, tmp_path):
    st = _stage(tmp_path)
    row = _pass(st, "BBB.US")                      # HEAD's call shape
    assert row["cost"]["source"] == "unrecorded"
    assert row["cost"]["t2_priceable"] is None
    assert _rows(st.needs) == []


def test_no_needs_path_writes_no_need_but_still_records_cost(cache, tmp_path):
    st = _stage(tmp_path, needs=False)
    row = _pass(st, "CCC.US", cost_source="class_interim", cost_basis="x")
    assert row["cost"]["t2_priceable"] is False and st.needs is None


def test_a_basket_records_its_members_and_is_never_priceable(tmp_path):
    st = _stage(tmp_path)
    st._cost_src.update({"M1.US": (cc.REGISTRY, "r"), "M2.US": ("class_interim", "i")})
    block = st._cost_block(0.003, ["M1.US", "M2.US"])
    assert block["source"] == "basket-mean" and block["t2_priceable"] is False
    assert block["members"] == {"M1.US": cc.REGISTRY, "M2.US": "class_interim"}


def test_the_creation_loop_hands_the_cost_source_and_the_needs_store_to_the_stage():
    assert "cost_source=cell_ctx.cost_source" in LOOP_SRC
    assert "cost_basis=cell_ctx.cost_basis" in LOOP_SRC
    assert "needs_path=STATE / _cc_needs.REGISTRATION_NEEDS_BASENAME" in LOOP_SRC


def test_the_registration_needs_reader_now_lists_a_hold_pass_as_a_creation_pass(cache, tmp_path, monkeypatch):
    """The point of the row: `open_registration_needs` reads a hold pass's
    need as origin "creation pass", so the alert rule that pages creation
    needs (CL-06) sees it as it sees a timing pass."""
    st = _stage(tmp_path)
    _pass(st, "ZZZ.US", cost_source="class_interim", cost_basis="i")
    root = tmp_path / "root"
    (root / "data" / "loop_state").mkdir(parents=True)
    (root / "data" / "loop_state" / cc.REGISTRATION_NEEDS_BASENAME).write_text(
        st.needs.read_text(encoding="utf-8"), encoding="utf-8")
    needs = cc.open_registration_needs(on="2026-11-03", root=str(root))
    z = [n for n in needs if n["instrument"] == "ZZZ.US"]
    assert z and "creation pass" in z[0]["origins"]
