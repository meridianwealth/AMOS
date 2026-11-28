"""F178 / CL-704 (RULED by Hussain, ledger addendum 1198, "1 ratified"):
ARCH-06 §43 G6-2's lower 95% bound is taken ONCE, over a pre-registered
window of G62_WINDOW_BARS forward bars, and the allocator refuses any holder
below the ruled 30-observation floor. For every holder, not only re-entrants.

The defect being planted: `eligibility_from_evidence` read `edge_lower_95`,
a fixed-sample bound recomputed over ALL forward returns, at every
allocation trigger; and it never read the status, so an UNSIZED_BELOW_FLOOR
block with a positive bound was eligible. On the shipped path 37 to 40% of
no-edge holders were confirmed within 60 months against G6-2's 2.5%
(research/R-CL666-reentrant-time-limit.md section 7).
"""
import math

import numpy as np
import pytest

from adaptive_apex.testing import evidence_sizing as ES
from adaptive_apex.testing.scheduler import (
    Candidate, allocate, eligibility_from_evidence)


def _null(seed, n, sd=0.01):
    return list(np.random.default_rng(seed).standard_normal(n) * sd)


def _drifted(seed, n, mu=0.003, sd=0.01):
    return list(np.random.default_rng(seed).standard_normal(n) * sd + mu)


# ---------------------------------------------------------------- the floor

def test_plant_a_below_floor_block_with_a_positive_bound_is_refused():
    """RED on HEAD: the status was never read."""
    ok, why = eligibility_from_evidence(
        {"status": "UNSIZED_BELOW_FLOOR", "edge_lower_95": 0.02,
         "g62_lower_95": 0.02, "n_informative": 12})
    assert ok is False
    assert "floor" in why.lower()


def test_twin_a_sized_block_whose_window_bound_is_positive_is_eligible():
    ok, why = eligibility_from_evidence(
        {"status": "SIZED", "edge_lower_95": 0.02, "g62_lower_95": 0.02})
    assert ok is True and "G6-2 met" in why


# ------------------------------------------------------- the single look

def test_plant_a_positive_rolling_bound_with_the_window_still_open_is_refused():
    """RED on HEAD: the rolling bound was the G6-2 figure."""
    ok, why = eligibility_from_evidence(
        {"status": "SIZED", "edge_lower_95": 0.02, "g62_lower_95": None})
    assert ok is False and "window" in why.lower()


def test_a_block_written_before_the_window_field_existed_is_refused():
    ok, why = eligibility_from_evidence({"status": "SIZED", "edge_lower_95": 0.02})
    assert ok is False and "window" in why.lower()


def test_the_window_is_the_ruled_constant():
    assert ES.G62_WINDOW_BARS == 1260


def test_the_window_bound_is_absent_until_the_window_closes():
    es = ES.evidence_sizing(_drifted(1, ES.G62_WINDOW_BARS - 1))
    assert es.g62_lower_95 is None and es.g62_window_bars == ES.G62_WINDOW_BARS
    assert "open" in es.g62_basis


def test_the_window_bound_is_taken_once_and_later_returns_never_move_it():
    first = _drifted(2, ES.G62_WINDOW_BARS)
    at_close = ES.evidence_sizing(first)
    later = ES.evidence_sizing(first + _null(3, 400))
    alone = ES._evidence_sizing(first)
    assert at_close.g62_lower_95 == pytest.approx(alone.edge_lower_95)
    assert later.g62_lower_95 == at_close.g62_lower_95
    # the rolling figure still moves and is still reported, it just gates nothing
    assert later.edge_lower_95 != at_close.edge_lower_95


def test_the_window_counts_bars_not_informative_returns():
    """A flat bar is still a bar of the window: the window closes on the
    1,260th forward bar, whatever the strategy traded."""
    rets = _drifted(4, ES.G62_WINDOW_BARS)
    rets[::3] = [0.0] * len(rets[::3])
    es = ES.evidence_sizing(rets)
    assert es.g62_lower_95 is not None


def test_the_window_bound_is_net_of_the_fixed_fee():
    rets = _drifted(5, ES.G62_WINDOW_BARS, mu=0.0006)
    gross = ES.evidence_sizing(rets)
    net = ES.evidence_sizing(rets, fixed_fees=[0.0006] * len(rets))
    assert net.g62_lower_95 < gross.g62_lower_95


# ---------------------------------------------- the error rate, real path

def _ever_eligible(rets, step=21):
    """Ask eligibility as the allocator would, at every month-end bar."""
    looks = sorted(set(range(ES.MIN_FORWARD_OBS, len(rets) + 1, step)) | {len(rets)})
    for k in looks:
        ok, _ = eligibility_from_evidence(ES.evidence_sizing(rets[:k]).as_record())
        if ok:
            return True
    return False


def test_no_edge_holders_are_confirmed_at_about_g62s_nominal_rate():
    """Plant: on HEAD the same 400 nulls, asked monthly to 60 months, are
    confirmed far above 2.5%. Twin of the same check below: real edges
    still get through."""
    rng = np.random.default_rng(704)
    hits = sum(_ever_eligible(list(rng.standard_normal(ES.G62_WINDOW_BARS) * 0.01))
               for _ in range(400))
    p = hits / 400
    z = 1.96
    upper = (p + z * z / 800 + z * math.sqrt(p * (1 - p) / 400 + z * z / 640000)) / (1 + z * z / 400)
    assert upper < 0.06, (hits, upper)


def test_twin_holders_with_a_real_edge_are_still_confirmed():
    rng = np.random.default_rng(705)
    hits = sum(_ever_eligible(list(rng.standard_normal(ES.G62_WINDOW_BARS) * 0.01 + 0.001))
               for _ in range(100))
    assert hits >= 90


# ------------------------------------------------------ through allocate

def test_allocate_leaves_the_slot_vacant_for_a_below_floor_holder(tmp_path):
    c = Candidate("F", "spot_equity", edge=0.3, regime_weight=0.8,
                  downside_rho=0.1, footprint=1.0)
    r = allocate(tmp_path / "t.jsonl", trigger="t2_gate_met", decided_on="2026-11-13",
                 envelope={"spot_equity": {"slots": 1}}, envelope_version="v0",
                 candidates=[c], incumbents={},
                 evidence={"F": {"status": "UNSIZED_BELOW_FLOOR", "edge_lower_95": 0.05,
                                 "g62_lower_95": 0.05, "n_informative": 17}})
    assert r.filled == () and "F" in r.remainder
