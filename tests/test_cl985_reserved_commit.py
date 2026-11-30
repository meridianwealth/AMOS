"""CL-985 (F91-SESSION-ACCOUNTABILITY): the commit route honours the reservation
the claim route honours.

A waiting claim RESERVES the units it wants (CL-701 for an ALONE wait, CL-930
for an ordinary one): `fold_claims.decide` makes a NEW claimant on those units
wait behind it. `check_commit` read only HELD claims and returned nothing when
nobody held the path, so on 2026-11-20 A2, whose own claim read "WAIT: reserved
by the waiting ALONE claim of A3/F21-GOVERNANCE-TOOLING", committed ca36d8d0
(FAULT_CLASS and CLUSTERS, the very units A3's wait wanted; claims ledger row
4102) with no refusal. A commit of a unit another session's earlier waiting
claim wants, and that the committer does not hold, is now refused, naming the
waiter.

Each plant has a GREEN twin on the same path. research/R-CL1000-close-verifier-five-rows.md.
"""
from __future__ import annotations

import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
if str(REPO) not in sys.path:
    sys.path.insert(0, str(REPO))

from adaptive_apex.governance import fold_claims as FCL  # noqa: E402

BENCH = "adaptive_apex/health/benchmark.py"
CLUSTERS = "tools/fold_clusters.py"
UNITS = [f"{BENCH}::module::FAULT_CLASS", f"{CLUSTERS}::module::CLUSTERS"]


def _world(tmp_path, *, alone=True, want=UNITS):
    """The 2026-11-20 shape: A11 holds something, A3 waits (ALONE) on it wanting `want`."""
    led = str(tmp_path / "claims.jsonl")
    FCL.claim(led, "A11", "F14-VENDOR-FETCH-AND-TIME", ["adaptive_apex/x/held.py"], on="2026-11-20")
    d = FCL.claim(led, "A3", "F21-GOVERNANCE-TOOLING", want, on="2026-11-20", alone=alone)
    assert d.verb == "wait"
    return led


def test_plant_a_commit_of_a_unit_a_waiting_alone_claim_wants_is_refused(tmp_path):
    st = FCL.fold(FCL.load(_world(tmp_path)))
    reasons = FCL.check_commit(st, "A2", BENCH, {"module::FAULT_CLASS"})
    assert reasons and "A3/F21-GOVERNANCE-TOOLING" in reasons[0] and "reserved" in reasons[0]


def test_plant_a_commit_of_a_unit_an_ordinary_waiting_claim_wants_is_refused(tmp_path):
    st = FCL.fold(FCL.load(_world(tmp_path, alone=False, want=[f"{BENCH}::module::FAULT_CLASS",
                                                                  "adaptive_apex/x/held.py"])))
    assert FCL.check_commit(st, "A2", BENCH, {"module::FAULT_CLASS"})


def test_plant_a_whole_file_commit_over_a_reserved_name_is_refused(tmp_path):
    st = FCL.fold(FCL.load(_world(tmp_path)))
    assert FCL.check_commit(st, "A2", CLUSTERS, None)


def test_twin_with_no_waiting_claim_the_unheld_unit_commits(tmp_path):
    led = str(tmp_path / "claims.jsonl")
    FCL.claim(led, "A11", "F14-VENDOR-FETCH-AND-TIME", ["adaptive_apex/x/held.py"], on="2026-11-20")
    st = FCL.fold(FCL.load(led))
    assert FCL.check_commit(st, "A2", BENCH, {"module::FAULT_CLASS"}) == []


def test_twin_a_unit_the_waiting_claim_does_not_want_commits(tmp_path):
    st = FCL.fold(FCL.load(_world(tmp_path)))
    assert FCL.check_commit(st, "A2", BENCH, {"module::CLASSES"}) == []


def test_twin_the_waiter_itself_is_not_refused_by_its_own_reservation(tmp_path):
    st = FCL.fold(FCL.load(_world(tmp_path)))
    assert FCL.check_commit(st, "A3", BENCH, {"module::FAULT_CLASS"}) == []


def test_twin_a_proven_append_record_is_never_reserved(tmp_path):
    st = FCL.fold(FCL.load(_world(tmp_path, want=UNITS + ["MILESTONE_LEDGER.md"])))
    assert FCL.check_commit(st, "A2", "MILESTONE_LEDGER.md", None) == []


def test_twin_a_holder_granted_before_the_wait_still_commits_its_own_unit(tmp_path):
    """The waiter waits ON the holder; refusing the holder would deadlock the two."""
    led = str(tmp_path / "claims.jsonl")
    FCL.claim(led, "A11", "F14-VENDOR-FETCH-AND-TIME", [UNITS[0]], on="2026-11-20")
    assert FCL.claim(led, "A3", "F21-GOVERNANCE-TOOLING", UNITS, on="2026-11-20", alone=True).verb == "wait"
    st = FCL.fold(FCL.load(led))
    assert FCL.check_commit(st, "A11", BENCH, {"module::FAULT_CLASS"}) == []
