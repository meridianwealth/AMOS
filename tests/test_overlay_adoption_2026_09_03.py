"""The 2026-09-03 overlay set, pinned: Ledoit-Wolf engine (planted worlds
A-D), R-CL-27/28/29/30, P-R34/37/38/39/40, T-R19/20/21, gap-checks A/C/D/E.
"""

from __future__ import annotations

import json
from pathlib import Path

import numpy as np
import pytest

from adaptive_apex.prospecting.family_coverage import (
    coverage_matrix,
    quota_queue,
)
from adaptive_apex.prospecting.return_router import (
    RouterMisuse,
    bucket_vindication,
    passing_vindication_step,
)
from adaptive_apex.prospecting.timeframe_labels import (
    SUITABLE,
    UNMEASURED,
    UNSUITABLE,
    apply_hysteresis,
    raw_label,
)
from adaptive_apex.research.family_mechanism import (
    FAMILY_MECHANISM,
    MechanismMisuse,
    mechanism_of,
    multi_spawn_permitted,
)
from adaptive_apex.research.sharpe_difference import (
    ledoit_wolf_test,
    politis_white_block_length,
)
from adaptive_apex.research.simplicity_gate import (
    SimplicityGateMisuse,
    run_simplicity_gate,
)
from adaptive_apex.research.spawn_priors import family_bar_prior
from adaptive_apex.research.trial_registry import read as read_trials
from adaptive_apex.testing.composition import composition_test
from adaptive_apex.testing.intake import VerifiedStrategy
from adaptive_apex.testing.multi_slots import (
    MultiSlotMisuse,
    exclusivity_check,
    multi_footprint,
)

REPO = Path(__file__).resolve().parents[1]


# --- the Ledoit-Wolf engine and its planted worlds ------------------------

def _world(kind, seed, T=400, N=6, info=0.002):
    rng = np.random.default_rng(seed)
    common = rng.normal(0, 0.01, T)
    singles = np.array([0.0004 + common + rng.normal(0, 0.012, T)
                        for _ in range(N)])
    if kind == "B":      # genuine cross-sectional info, strong plant
        singles[:N // 2] += info
        w = np.array([2.0] * (N // 2) + [0.0] * (N // 2)); w /= w.sum()
        M = w @ singles
    elif kind == "A":    # same tilt, no information behind it
        w = np.array([2.0] * (N // 2) + [0.0] * (N // 2)); w /= w.sum()
        M = w @ singles
    elif kind == "C":    # pure noise
        singles = np.array([rng.normal(0, 0.012, T) for _ in range(N)])
        M = singles[:N // 2].mean(axis=0)
    else:                # D: AR(1) dependence, no info
        eps = np.array([rng.normal(0, 0.012, T) for _ in range(N)])
        for t in range(1, T):
            eps[:, t] += 0.35 * eps[:, t - 1]
        singles = 0.0004 + common + eps
        M = singles[:N // 2].mean(axis=0)
    return M, singles.mean(axis=0)


def _admit_rate(kind, seeds=12, **kw):
    hits = 0
    for s in range(seeds):
        M, S = _world(kind, 5000 + s, **kw)
        hits += ledoit_wolf_test(M, S, n_resamples=199, seed=s).better
    return hits / seeds


def test_planted_worlds_size_is_controlled_and_power_appears():
    """The station gate for R-CL-28's engine: no-info worlds admit at
    ~alpha (A: arbitrary tilt; C: noise; D: AR(1) — the block bootstrap's
    whole point), and genuine cross-sectional information is found."""
    assert _admit_rate("A") <= 0.25   # 12-seed binomial tolerance on 5%
    assert _admit_rate("C") <= 0.25
    assert _admit_rate("D") <= 0.25
    assert _admit_rate("B") >= 0.60   # strong plant: power must appear


def test_politis_white_block_grows_with_dependence():
    rng = np.random.default_rng(3)
    iid = rng.normal(0, 1, 600)
    ar = np.copy(iid)
    for t in range(1, 600):
        ar[t] += 0.7 * ar[t - 1]
    assert politis_white_block_length(ar) > politis_white_block_length(iid)


# --- R-CL-28 simplicity gate + R-CL-29 decomposition ----------------------

def _gate_inputs(kind, seed=11, N=4, T=400):
    M, _ = _world(kind, seed, T=T, N=N)
    rng = np.random.default_rng(seed)
    singles = {f"I{i}": (0.0004 + rng.normal(0, 0.012, T)) for i in range(N)}
    bh = {f"I{i}": (0.0002 + rng.normal(0, 0.012, T)) for i in range(N)}
    return M, singles, bh


def test_simplicity_gate_registers_trials_before_answering(tmp_path):
    M, singles, bh = _gate_inputs("A")
    pool = tmp_path / "pool.jsonl"
    v = run_simplicity_gate(
        strategy_id="MULTI-1", bucket_id="ebkt-001",
        membership_version="ebkt-v1", m_returns=M,
        single_returns_by_member=singles, bh_returns_by_member=bh,
        registry_path=pool, on="2026-09-03", seed=5)
    trials = read_trials(pool)
    # 4 members x 2 sides + 2 comparisons, all registered AND resolved.
    assert len({t.trial_id for t in trials}) == 4 * 2 + 2
    assert all(t.is_resolved for t in trials)
    # R-CL-29 decomposition closes: passive + div + selection = mean(M).
    assert v.passive + v.diversification + v.selection == \
        pytest.approx(float(np.mean(M)))
    if not v.admitted:
        # 2026-09-19 (line 15): the retirement now cites R-CL-28 — the
        # pin follows the fix by function identity; the phrase is kept.
        assert v.retired_reason.startswith("no incremental edge over 1/N")
        assert "R-CL-28" in v.retired_reason


def test_simplicity_gate_refuses_survivorship(tmp_path):
    M, singles, bh = _gate_inputs("A")
    bh.pop("I0")  # a member missing from one reference
    with pytest.raises(SimplicityGateMisuse, match="survivorship"):
        run_simplicity_gate(
            strategy_id="M2", bucket_id="b", membership_version="v",
            m_returns=M, single_returns_by_member=singles,
            bh_returns_by_member=bh, registry_path=tmp_path / "p.jsonl",
            on="2026-09-03", seed=1)


# --- R-CL-27 + gap-check D ------------------------------------------------

def test_time_series_families_are_single_first_and_unknown_refuses():
    ok, reason = multi_spawn_permitted("ma_cross",
                                       pooled_conventions_ruled=True)
    assert not ok and "single-first" in reason
    with pytest.raises(MechanismMisuse, match="no mechanism ruled"):
        mechanism_of("mystery_family")
    FAMILY_MECHANISM["_test_cs"] = "cross_sectional"
    try:
        no_conv, why = multi_spawn_permitted(
            "_test_cs", pooled_conventions_ruled=False)
        assert not no_conv and "second condition" in why
        yes, _ = multi_spawn_permitted("_test_cs",
                                       pooled_conventions_ruled=True)
        assert yes
    finally:
        del FAMILY_MECHANISM["_test_cs"]


# --- P-R34 labels ---------------------------------------------------------

def test_labels_reproduce_the_toll_arithmetic_and_hysteresis_holds():
    label, _ = raw_label(median_range_share=0.002, round_trip_cost=0.016,
                         vetted_volume=True)
    assert label == UNSUITABLE          # 15m crypto: range cannot pay toll
    label2, _ = raw_label(median_range_share=0.045, round_trip_cost=0.016,
                          vetted_volume=True)
    assert label2 == SUITABLE           # 1d BTC
    label3, _ = raw_label(median_range_share=None, round_trip_cost=0.016,
                          vetted_volume=True)
    assert label3 == UNMEASURED
    # One wild day cannot flip a standing label…
    held, _ = apply_hysteresis(SUITABLE, [SUITABLE] * 4 + [UNSUITABLE])
    assert held == SUITABLE
    # …five consecutive opposite days can.
    flipped, why = apply_hysteresis(SUITABLE, [UNSUITABLE] * 5)
    assert flipped == UNSUITABLE and "hysteresis" in why
    # An UNMEASURED day breaks the run.
    broken, _ = apply_hysteresis(
        SUITABLE, [UNSUITABLE, UNSUITABLE, UNMEASURED, UNSUITABLE,
                   UNSUITABLE])
    assert broken == SUITABLE


# --- P-R38 stamps: never gates, judge has no access -----------------------

def test_stamps_are_computed_after_ranking_structurally():
    src = (REPO / "adaptive_apex" / "prospecting" / "emission.py"
           ).read_text(encoding="utf-8")
    assert src.index("rows.sort") < src.index("stamps_for(")


def test_the_judge_has_no_access_to_stamps():
    for mod in ("research/judge.py", "research/robustness_gate.py",
                "testing/promotion_judge.py"):
        text = (REPO / "adaptive_apex" / mod).read_text(encoding="utf-8")
        assert "condition_stamps" not in text and "stamps_for" not in text, \
            f"{mod} reads stamps — R-CL-30: the judge cannot read them"


def test_the_live_table_carries_stamps_without_ranking_by_them():
    t = json.loads((REPO / "data" / "prospecting" / "targeting_table.json"
                    ).read_text(encoding="utf-8"))
    stamped = [r for r in t["rows"] if r.get("stamps")]
    assert stamped, "P-R38: stamps ride every emitted row"
    for r in stamped:
        assert "stamp" not in r["rank_basis"].lower()  # never a rank input


# --- R-CL-30 priors -------------------------------------------------------

def test_spawn_priors_set_what_is_tried_never_zero():
    for label, expect in (("SUITABLE", 1.0), ("UNMEASURED", 0.5),
                          ("UNSUITABLE", 0.2)):
        w, basis = family_bar_prior(
            {"timeframe_labels": {"1h": {"label": label}}},
            family="trend", bar="1h")
        assert w == expect and w > 0    # never gates, even here
        assert "never what PASSES" in basis


# --- P-R37 coverage -------------------------------------------------------

def test_coverage_matrix_and_the_one_per_untried_family_quota(tmp_path):
    p = tmp_path / "bg.jsonl"
    p.write_text("\n".join(json.dumps(r) for r in [
        {"cell": "A.US|trend", "outcome": "judged: PASSED FINAL PASS"},
        {"cell": "A.US|trend", "outcome": "screen: absent"},
        {"cell": "B.US|value", "outcome": "pilot: killed"},
        {"cell": "A.US|macd", "outcome": "toll gate: refused"},  # excluded
    ]), encoding="utf-8")
    m = coverage_matrix(p, bucket_of={"A.US": "b1", "B.US": "b2"})
    assert m[("trend", "b1")] == {"tried": 2, "passed": 1}
    assert ("macd", "b1") not in m  # toll refusals ask no presence question
    queue = quota_queue(
        m, families=["trend", "value", "macd", "breakout"],
        buckets=["b1", "b2"],
        presence_odds={("macd", "b1"): 0.9, ("breakout", "b2"): 0.7})
    fams = {q["family"] for q in queue}
    assert {"macd", "breakout"} <= fams          # every untried family
    assert queue[0]["family"] == "macd"          # ranked by odds
    assert any("prior 0.5" in q["odds_basis"] or "odds" in q["odds_basis"]
               for q in queue)


# --- P-R39 / P-R40 --------------------------------------------------------

def test_bucket_vindication_refuses_open_batches_and_shrinks():
    with pytest.raises(RouterMisuse, match="OPEN batch"):
        bucket_vindication([{"strategy_id": "M1", "bucket_id": "b",
                             "admitted": True, "batch_closed": False,
                             "matured_on": "2026-09-01"}],
                           boundary_on="2026-09-30")
    out = bucket_vindication(
        [{"strategy_id": "M1", "bucket_id": "b", "admitted": True,
          "batch_closed": True, "matured_on": "2026-09-01"}],
        boundary_on="2026-09-30")
    assert out["b"]["rate"] == pytest.approx(2 / 3)  # Beta(1,1) + 1 pass
    assert out["b"]["n"] == 1


def test_passing_vindication_moves_one_shrunk_step_and_flags_the_drop():
    up = passing_vindication_step(
        current_weight=1.0, initial_weight=1.0, row_class_yield=0.4,
        shadow_yield=0.2, phases_below_shadow=0)
    assert up["weight"] > 1.0 and not up["drop_attention_level"]
    down2 = passing_vindication_step(
        current_weight=1.0, initial_weight=1.0, row_class_yield=0.1,
        shadow_yield=0.2, phases_below_shadow=2)
    assert down2["weight"] < 1.0 and down2["drop_attention_level"]
    assert "M-R3" in down2["basis"]


# --- T-R19 / T-R21 / gap-check E ------------------------------------------

def test_composition_records_off_boundary_and_demotes_on_evidence():
    rng = np.random.default_rng(9)
    M = rng.normal(0.0, 0.01, 400)
    singles = M + 0.002  # singles decisively better
    off = composition_test(strategy_id="M1", m_paper_returns=M,
                           singles_paper_returns=singles, matured=True,
                           at_boundary=False, seed=1)
    assert not off.decided and "only records" in off.basis
    on = composition_test(strategy_id="M1", m_paper_returns=M,
                          singles_paper_returns=singles, matured=True,
                          at_boundary=True, seed=1)
    assert on.decided and on.demote_to_singles
    assert "paper-vs-paper" in on.basis  # gap-check A, named


def test_multi_footprint_sums_and_exclusivity_is_symmetric():
    assert multi_footprint({"A.US": 50.0, "B.US": 25.0}, margin=5.0) == 80.0
    with pytest.raises(MultiSlotMisuse):
        multi_footprint({})
    live = {"MULTI-9": ["A.US", "B.US"]}
    ok, why = exclusivity_check(candidate_id="SINGLE-A",
                                candidate_instruments=["A.US"],
                                candidate_is_multi=False, live_slots=live)
    assert not ok and "T-R21" in why
    ok2, _ = exclusivity_check(candidate_id="MULTI-X",
                               candidate_instruments=["A.US"],
                               candidate_is_multi=True,
                               live_slots={"S-A": ["A.US"]})
    assert not ok2
    ok3, _ = exclusivity_check(candidate_id="SINGLE-C",
                               candidate_instruments=["C.US"],
                               candidate_is_multi=False, live_slots=live)
    assert ok3


def test_intake_carries_the_analytics_fields_with_honest_defaults():
    f = VerifiedStrategy.__dataclass_fields__
    assert f["bucket_of_origin"].default == "unbucketed"
    assert f["membership_version"].default == "none"
