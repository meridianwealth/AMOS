"""CL-756 (F140-CLOSE-COST, session A9, 2026-11-17; URGENT by Hussain's direction via amos-assistant).

Two owners disagreed (R4 clause (a)): `tools/assignments.py release` writes `closed` with
`{"passed": False, "missing": ["released unverified, deliberately"]}` and prints "it may now be handed again",
while the nightly's REOPENED rule (`assignment_health.assess`) reopens EVERY closed assignment that does not
verify onto its last holder. On 2026-11-17 it reopened 15 released hands (20 in the ledger's history), so no
released hand returned to the pool and the door's owner check refused new rows (OWNER_BUSY).

The mechanism: a release is its OWN act (`assignments.release`, a `closed` row marked `release`), and an assignment it ends is POOLED (held by nobody,
offered by the dispatcher, named ORPHAN by the nightly when rows are open), never reopened. A release written
before this build (the legacy `closed` + marker) reads the same, so no ledger row is rewritten. A REAL close
that stops verifying is still reopened: that act is ruled (addendum 665, ruling 2), and the twin pins it."""
import pytest

from adaptive_apex.governance import assignments as AS
from adaptive_apex.health import assignment_health as AH

ON = "2026-11-17"


def _hand(root, cluster="F900-X", session="A1", rows=("CL-9001",)):
    AS.hand(cluster, session, by="amos-assistant", on="2026-11-10", rows=list(rows), root=root)


def _assess(state, verify_passed, open_rows, reopened):
    return AH.assess(ON, state=state, clusters={}, open_rows=set(open_rows),
                     verify_f=lambda c: {"passed": verify_passed, "missing": ["planted: does not verify"]},
                     progress_f=lambda *a: [], claims=[],
                     reopen_f=lambda c, v: reopened.append(c))


def test_plant_the_nightly_never_reopens_a_release_onto_its_releaser(tmp_path):
    """RED on 37a66f85: the released hand was reopened onto A1 and read REOPENED."""
    _hand(tmp_path)
    AS.release("F900-X", by="A1", on="2026-11-12", why="handing it back", root=tmp_path)
    reopened = []
    out = _assess(AS.load(tmp_path), verify_passed=False, open_rows={"9001"}, reopened=reopened)
    assert reopened == []
    kinds = {f["kind"] for f in out["findings"] if f["cluster"] == "F900-X"}
    assert "REOPENED" not in kinds and "ORPHAN" in kinds


def test_plant_a_legacy_release_reads_as_a_release(tmp_path):
    """The 199 releases already on the ledger were written as `closed` + the marker; none is rewritten."""
    _hand(tmp_path)
    AS.close("F900-X", by="A1", on="2026-11-12", why="legacy release",
             verdict={"passed": False, "missing": [AS.RELEASE_MARK]}, root=tmp_path)
    a = AS.load(tmp_path)["F900-X"][-1]
    assert a.released and a.state == "CLOSED"
    reopened = []
    _assess(AS.load(tmp_path), verify_passed=False, open_rows={"9001"}, reopened=reopened)
    assert reopened == []


def test_twin_a_real_close_that_stops_verifying_is_still_reopened(tmp_path):
    """The ruled act (addendum 665, ruling 2) is kept for a REAL close."""
    _hand(tmp_path)
    AS.close("F900-X", by="A1", on="2026-11-12", verdict={"passed": True, "missing": []}, root=tmp_path)
    assert not AS.load(tmp_path)["F900-X"][-1].released
    reopened = []
    out = _assess(AS.load(tmp_path), verify_passed=False, open_rows={"9001"}, reopened=reopened)
    assert reopened == ["F900-X"]
    assert "REOPENED" in {f["kind"] for f in out["findings"]}


def test_a_release_is_pooled_held_by_nobody(tmp_path):
    _hand(tmp_path)
    AS.release("F900-X", by="A1", on="2026-11-12", why="handing it back", root=tmp_path)
    assert AS.open_owner("F900-X", root=tmp_path) is None
    rows = AS._rows(AS.ledger_path(tmp_path))
    # written as a `closed` row so code built before CL-756 (the adopted release) reads it ended, never OPEN
    assert rows[-1]["event"] == "closed" and rows[-1]["release"] is True and AS.is_release(rows[-1])


def test_the_reopen_act_refuses_a_release(tmp_path):
    _hand(tmp_path)
    AS.release("F900-X", by="A1", on="2026-11-12", why="handing it back", root=tmp_path)
    with pytest.raises(AS.AssignmentRefused):
        AS.reopen("F900-X", by="nightly", on=ON, verdict={"passed": False, "missing": ["x"]}, root=tmp_path)


def test_a_release_is_not_counted_as_finished(tmp_path):
    _hand(tmp_path)
    AS.release("F900-X", by="A1", on="2026-11-12", why="handing it back", root=tmp_path)
    s = AS.scoreboard(AS.load(tmp_path))["A1"]
    assert s["finished"] == 0 and s["handed"] == 1


def test_a_released_cluster_can_be_handed_again(tmp_path):
    """The release says "it may now be handed again": the board takes a new hand-out."""
    _hand(tmp_path)
    AS.release("F900-X", by="A1", on="2026-11-12", why="handing it back", root=tmp_path)
    _hand(tmp_path, session="A2")
    assert AS.open_owner("F900-X", root=tmp_path) == "A2"


def test_a_reopened_release_is_repaired_by_releasing_it_again(tmp_path):
    """Tonight's reopens are undone through the tool: release again, and the nightly leaves it pooled."""
    _hand(tmp_path)
    AS.close("F900-X", by="A1", on="2026-11-12", why="legacy release",
             verdict={"passed": False, "missing": [AS.RELEASE_MARK]}, root=tmp_path)
    # the faulty nightly's act, as written on 2026-11-17 (before this build)
    AS._append(tmp_path, {"event": "reopened", "cluster": "F900-X", "session": "A1", "by": "nightly",
                          "on": ON, "verdict": {"passed": False, "missing": ["x"]}})
    assert AS.open_owner("F900-X", root=tmp_path) == "A1"
    AS.release("F900-X", by="A9", on=ON, why="CL-756 repair", root=tmp_path)
    assert AS.open_owner("F900-X", root=tmp_path) is None
    reopened = []
    _assess(AS.load(tmp_path), verify_passed=False, open_rows={"9001"}, reopened=reopened)
    assert reopened == []
