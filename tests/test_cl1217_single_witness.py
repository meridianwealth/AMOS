"""F14 / CL-1217, R-CL1217-1 V0 PROVISIONAL: a Stage 1 reading over S1-1's window declares its common mode.

The leg series and the S1-1 comparator both come from one vendor, and no second witness cross-checks either,
so a vendor fault and a strategy result cannot be told apart. Plants (RED on HEAD db2aae99, where the reading
carries no declaration and `witnesses.book_declaration` does not exist): S1-1's MET and NOT_MET readings and
S1-6's reading each carry the declaration. Twins: the AWAITING reading, which measures nothing, carries none,
and the declaration never claims a cross-check ran. Research: research/R-F14-16-rulings-1111-1217.md.
"""
from __future__ import annotations

from adaptive_apex.health import milestone_score as M
from tests.test_cl746_s42_instruments import C, V, _estate, _read

DECLARED = "single witness"


def test_plant_a_met_s1_1_reading_declares_one_witness(tmp_path):
    ds = _estate(tmp_path, book_extra=0.002)
    r = _read(M.read_value_proposition, tmp_path, ds[-1], V)
    assert r.state == "MET" and DECLARED in r.detail and "CL-1217" in r.detail, r.detail


def test_plant_a_not_met_s1_1_reading_declares_one_witness(tmp_path):
    # F53 hand #8 (2026-12-22, A10): R-CL1159-1 RULED (addendum 1845 item 15): S1-1 reads O5h, NOT_MET only at
    # look 12, so the estate is twelve windows long (was one, n = S.WINDOW + 1); the assertion is unchanged.
    from adaptive_apex.health import s42_instruments as S
    ds = _estate(tmp_path, n=S.WINDOW * S.GS_LOOKS + 1, book_extra=0.0)
    r = _read(M.read_value_proposition, tmp_path, ds[-1], V)
    assert r.state == "NOT_MET" and DECLARED in r.detail, r.detail


def test_plant_the_continuation_reading_declares_one_witness(tmp_path):
    ds = _estate(tmp_path, book_extra=0.002, equity_gbp=1e6)
    r = _read(M.read_continuation, tmp_path, ds[-1], C)
    assert r.state == "MET" and DECLARED in r.detail, r.detail


def test_twin_an_awaiting_reading_carries_no_declaration(tmp_path):
    ds = _estate(tmp_path, n=3)
    r = _read(M.read_value_proposition, tmp_path, ds[-1], V)
    assert r.reason == "AWAITING_HORIZON" and DECLARED not in r.detail


def test_twin_the_declaration_never_claims_a_cross_check_ran():
    from adaptive_apex.data_vendors import witnesses as W
    s = W.book_declaration()
    assert W.CROSS_CHECKS_RUN == 0 and "0 cross-checks run" in s
    assert "cannot be told apart" in s
    for c in ("equity", "fx", "crypto"):
        assert f"{c} {W.witness_count(c)} of {W.REQUIRED}" in s
