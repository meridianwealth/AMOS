"""F06 / CL-758: a multi-name hold trial carries F06's regime label in the POOLED form, counted by R-SUM.

RATIFIED by Hussain, "yes" (ledger note 09c2797a under addendum 1284): store member-bars per state x M members;
count looks by R-SUM (a state is examined when its member-bars reach the minimum); R-MEAN rejected.
Research: research/R-CL758-basket-regime-label.md (steps 1-4, pre-registration bf422976, results 77ca6b13).

RED plants (fail before CL-758):
  * the pooled join writes `FILTERED-<n> N bars x M members: ...` with member-bars per state;
  * the parser reads it back, and `regimes_examined` counts by member-bars (R-SUM);
  * a BUCKET-SCREEN look and a HOLD-BASKET nomination are registered with the pooled label of their window.
GREEN twins (pass before and after):
  * a single-instrument label is byte-identical and parses as before;
  * a malformed label (counts not summing to bars x members) is refused.
"""
from __future__ import annotations

import json
import math

import pytest

from adaptive_apex.research import hold_route as hr
from adaptive_apex.research import premium_stage as ps
from adaptive_apex.research import trial_registry as tr

F = tr.FILTERED
LV, VA, VD = "LOW_VOLATILITY_RANGE", "VOLATILE_ADVANCE", "VOLATILE_DRAWDOWN"


def _lab(states):
    return {f"d{i:03d}": (s, F) for i, s in enumerate(states)}


DATES = [f"d{i:03d}" for i in range(10)]
A = _lab([LV] * 10)
B = _lab([LV] * 6 + [VA] * 4)
C = _lab([VD] * 10)


# ---------------------------------------------------------------- RED plants

def test_the_pooled_join_counts_member_bars_and_names_its_members():
    label = tr.join_pooled_regime_label({"A": A, "B": B, "C": C}, DATES, labeller="FILTERED-2")
    assert label == f"FILTERED-2 10 bars x 3 members: {LV} 16, {VA} 4, {VD} 10"


def test_the_pooled_label_parses_and_reports_its_members():
    label = tr.join_pooled_regime_label({"A": A, "B": B, "C": C}, DATES, labeller="FILTERED-2")
    assert tr.parse_regime_label(label) == {LV: 16, VA: 4, VD: 10}
    assert tr.regime_label_members(label) == 3
    assert tr.labeller_of(label) == "FILTERED-2"


def test_regimes_examined_counts_member_bars_r_sum():
    """R-SUM: VA has 4 member-bars across the window; examined at 4, not at 5. R-MEAN (4/3) would never
    reach 4."""
    label = tr.join_pooled_regime_label({"A": A, "B": B, "C": C}, DATES, labeller="FILTERED-2")
    assert VA in tr.regimes_examined(label, minimum_bars=4)
    assert VA not in tr.regimes_examined(label, minimum_bars=5)
    assert set(tr.regimes_examined(label, minimum_bars=10)) == {LV, VD}


def test_the_pooled_join_refuses_a_member_bar_with_no_label():
    with pytest.raises(tr.TrialRegistryMisuse):
        tr.join_pooled_regime_label({"A": A, "B": dict(list(B.items())[:5])}, DATES)


def _series(n=420, drift=0.004, base=100.0, phase=0):
    out, v = [], base
    for k in range(n):
        v *= math.exp(drift + (0.01 if (k + phase) % 2 else -0.01))
        out.append((f"{2010 + k // 200}-{1 + (k % 200) // 28:02d}-{1 + (k % 200) % 28:02d}", float(f"{v:.6f}")))
    return out


def _fake_judge(dev, held, **kw):
    return {"judgement": "PASSED", "g2_creation_score": 1.0, "final_pass": True, "judgement_reason": "stub"}


@pytest.fixture
def stage(tmp_path, monkeypatch):
    monkeypatch.setattr(hr, "judge_hold", _fake_judge)
    monkeypatch.setattr(ps.bv, "MIN_BARS", 30, raising=False)
    return ps.PremiumStage(pool_path=tmp_path / "pool.jsonl", passes_path=tmp_path / "passes.jsonl",
                           failures_path=tmp_path / "failures.jsonl",
                           bucket_record=tmp_path / "bucket.jsonl", run_on="2026-11-17",
                           seed=1, bucket_of={s: "b1" for s in ("AAA.US", "BBB.US", "CCC.US")},
                           log=lambda *_: None, asset_class_of=lambda s: hr.EQUITY)


def test_a_bucket_screen_is_registered_with_the_pooled_label_of_its_dev_window(stage):
    states = (LV, VA, VD)
    for j, sym in enumerate(("AAA.US", "BBB.US", "CCC.US")):
        ser = _series(phase=j)
        stage.observe(sym=sym, interval="1d", series=ser, cost=0.001,
                      labels={d: (states[(i // 17 + j) % 3], F) for i, (d, _) in enumerate(ser)})
    stage.sweep_end()
    regs = [json.loads(x) for x in stage.pool.read_text(encoding="utf-8").splitlines()
            if '"REGISTERED"' in x]
    bucket = [r for r in regs if r["trial_id"].startswith("BUCKET-SCREEN-")]
    assert bucket, "the stage registered no bucket screen in this world"
    label = bucket[0]["regime_label"]
    assert label and " x 3 members: " in label
    assert tr.regime_label_members(label) == 3
    baskets = [r for r in regs if r["trial_id"].startswith("HOLD-BASKET-")]
    for r in baskets:
        assert r["regime_label"] and tr.regime_label_members(r["regime_label"]) == 3


# ---------------------------------------------------------------- GREEN twins

def test_a_single_instrument_label_is_unchanged():
    label = tr.join_regime_label(B, DATES, labeller="FILTERED-2")
    assert label == f"FILTERED-2 10 bars: {LV} 6, {VA} 4"
    assert tr.parse_regime_label(label) == {LV: 6, VA: 4}


def test_a_pooled_label_whose_counts_do_not_sum_is_refused():
    with pytest.raises(tr.TrialRegistryMisuse):
        tr.parse_regime_label(f"FILTERED-2 10 bars x 3 members: {LV} 16, {VA} 4, {VD} 9")
