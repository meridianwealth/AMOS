"""F53-MILESTONE-UNSCORED hand #8 (session A10, 2026-12-22): R-CL1159-1 RULED by Hussain, ledger addendum 1845
item (15), "yes" — S1-1 is read by O5h (12 cumulative looks, Newey-West t against the Pocock constant 2.3863),
switched on in place of the window rule. research/R-F53-7-stage1-asks.md §3.3 and §7.

Plants (RED on 28488de9, where the switch was OFF and the window rule read S1-1):
  * by default S1-1 reads O5h and carries O5h's criterion text;
  * the criteria version moves with the criterion (CL-745), so no reading under O5h pools with the window rule's;
  * a window after look 12 cannot refuse or move a verdict fixed at look 12;
  * switched off, the window rule reads with its own criterion text, not O5h's.
Twin: a gap inside the looked-at data still refuses (CL-1337).
"""
from __future__ import annotations

from adaptive_apex.health import milestone_score as M
from adaptive_apex.health import s42_instruments as S
from tests.test_cl746_s42_instruments import V, _estate
from tests.test_f53_hand7_part2 import _drop_comparator_dates


def test_rcl1159_plant_s1_1_is_read_by_o5h_by_default(tmp_path):
    ds = _estate(tmp_path, book_extra=0.002)
    r = M.read_value_proposition(str(tmp_path), ds[-1], V)
    assert r.state == M.MET and "O5h" in r.detail and "RULED addendum 1845" in r.detail, r
    assert r.criterion == M._S11 and "O5h" in r.criterion and "2.3863155126879425" in r.criterion, r.criterion


def test_rcl1159_plant_the_criteria_version_moves_with_the_ruled_criterion():
    assert M.CRITERIA_VERSION == 5
    assert M.CRITERIA_FINGERPRINTS[5] == M.criteria_fingerprint()
    assert M.CRITERIA_FINGERPRINTS[4] != M.CRITERIA_FINGERPRINTS[5]


def test_rcl1159_plant_a_window_after_look_12_cannot_refuse_the_verdict(tmp_path):
    # Thirteen windows of a zero-excess book: O5h is NOT_MET at look 12. A comparator gap in window 13 lies
    # outside the data any look reads, so it neither refuses the reading nor moves its date.
    ds = _estate(tmp_path, n=S.WINDOW * (S.GS_LOOKS + 1) + 1, book_extra=0.0)
    _drop_comparator_dates(tmp_path, "X1.US", set(ds[-20:]))
    r = M.read_value_proposition(str(tmp_path), ds[-1], V)
    assert r.state == M.NOT_MET and "look 12 of 12" in r.detail, r
    assert r.as_of == ds[S.WINDOW * S.GS_LOOKS], r


def test_rcl1159_twin_a_gap_inside_the_looked_at_data_still_refuses(tmp_path):
    ds = _estate(tmp_path, book_extra=0.002)
    _drop_comparator_dates(tmp_path, "X1.US", set(ds[:20]))
    r = M.read_value_proposition(str(tmp_path), ds[-1], V)
    assert r.state == M.UNMEASURED and "CL-1337" in r.detail and "S-B" in r.detail, r


def test_rcl1159_plant_switched_off_the_window_rule_carries_its_own_criterion(tmp_path, monkeypatch):
    monkeypatch.setattr(S, "S11_GROUP_SEQUENTIAL", False)
    ds = _estate(tmp_path, book_extra=0.002)
    r = M.read_value_proposition(str(tmp_path), ds[-1], V)
    assert r.state == M.MET and "lower 95%" in r.detail and "O5h" not in r.detail, r
    assert r.criterion == getattr(M, "_S11_WINDOW", None) and "O5h" not in r.criterion, r.criterion
