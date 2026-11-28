"""F180 / CL-710: the hold route writes g3 in the ONE persisted shape.

`hold_route.judge_hold` wrote its g3 retention prediction under its own key,
`g3_predicted_retention`, outside `judge.g3_persisted_fields` (`g3`,
`g3_in_sample`, `g3_out_of_sample`, `g3_reason`). Every hold-premium pass
therefore carried a prediction `g3_resolution.build_ledger` could not see,
and no denominator a resolution could be formed over (item 13B, addendum
304). Measured 2026-11-13 on `data/loop_state/bg_passes.jsonl`: 34 hold rows,
`g3` absent on all 34.

The plants are RED on HEAD f5568309; the twins are GREEN on HEAD and after.
`research/R-F180-hold-g3-persisted-shape.md` carries the route and research.
"""
from __future__ import annotations

import numpy as np

from adaptive_apex.research import hold_route as hr
from adaptive_apex.research.judge import (g3_persisted_fields,
                                          g3_predicted_retention)
from adaptive_apex.testing import g3_resolution as g3r

G3_KEYS = ("g3", "g3_in_sample", "g3_out_of_sample", "g3_reason")


def _series(seed: int, mu: float, n: int):
    rng = np.random.default_rng(seed)
    return list(mu + rng.normal(0.0, 0.01, n))


def _judged(dev_mu: float, held_mu: float = 0.002):
    dev = _series(710, dev_mu, 250)
    held = _series(711, held_mu, 63)
    return dev, held, hr.judge_hold(dev, held, effective_trials=10,
                                    trial_sr_variance=0.05, seed=7,
                                    round_trip_cost=0.001)


def _pass_row(judged: dict, sid: str = "HOLD-PLANT.US-1d") -> dict:
    # the premium stage spreads the judged dict into the pass row
    # (`premium_stage._judge_nominated`, `**judged`)
    return {"strategy_id": sid, "instrument": "PLANT.US",
            "family": hr.FAMILY, "run_on": "2026-11-13",
            "route": "hold-premium", **judged, "final_pass": True}


# ------------------------------------------------------------------ plants

def test_cl710_plant_hold_row_carries_the_one_persisted_g3_shape():
    dev, held, judged = _judged(0.001)
    want = g3_persisted_fields(g3_predicted_retention(
        in_sample_score=float(np.mean(dev)),
        out_of_sample_score=float(np.mean(held))))
    assert {k: judged.get(k) for k in G3_KEYS} == want


def test_cl710_plant_a_judged_hold_pass_is_registered_by_the_ledger():
    _, _, judged = _judged(0.001)
    row = _pass_row(judged)
    assert g3r.registers(row)
    ledger, report = g3r.build_ledger([row], recorded_ids=set())
    assert report["registered"] == 1 and report["no_g3"] == []
    assert ledger.registered_ids() == (row["strategy_id"],)


def test_cl710_plant_a_due_hold_resolves_scored_like_for_like():
    dev, held, judged = _judged(0.001)
    row = _pass_row(judged)
    ledger, _ = g3r.build_ledger([row], recorded_ids=set(), horizon=3)
    state = [{"strategy_id": row["strategy_id"], "date": f"2026-11-1{i}",
              "daily_return": 0.0005} for i in range(3)]
    out = g3r.resolve_due(ledger, pass_rows=[row],
                          period_counts={row["strategy_id"]: 3},
                          state_rows=state, on="2026-11-20")
    assert len(out) == 1
    rec = out[0]
    assert rec["predicted_retention"] == judged["g3"]
    # scored only if the paper reader reads this state shape; either way the
    # denominator is no longer the reason it cannot be scored
    assert "not persisted" not in rec["note"]


def test_cl710_plant_no_second_key_for_the_ratio():
    _, _, judged = _judged(0.001)
    assert "g3_predicted_retention" not in judged


# ------------------------------------------------------------------- twins

def test_cl710_twin_nonpositive_dev_mean_carries_no_ratio_and_its_reason():
    _, _, judged = _judged(-0.002)
    assert judged.get("g3") is None
    assert not g3r.registers(_pass_row(judged))


def test_cl710_twin_a_legacy_hold_row_stays_unregistered():
    """The 34 rows of 2026-10-29 carry the ratio and no denominator; they are
    not read under a second key (one shape, one reader)."""
    legacy = {"strategy_id": "HOLD-LRCX.US-1d", "final_pass": True,
              "family": hr.FAMILY, "g3_predicted_retention": 1.50}
    assert not g3r.registers(legacy)
    _, report = g3r.build_ledger([legacy], recorded_ids=set())
    assert report["no_g3"] == ["HOLD-LRCX.US-1d"]
