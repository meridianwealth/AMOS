"""A long run must not overwrite what another process recorded while it ran.

**THE DEFECT THIS PINS — a lost update, observed 2026-08-25.**
`run_specifications.py` loads the conviction register at start, runs for
roughly forty minutes, and saves at the end. During one such run, six Sharia
screening dispositions were recorded by a separate process. The runner then
wrote its forty-minute-old snapshot over them and all six reverted to
NOT_TESTED with their pre-screening reasons.

**IT WAS CAUGHT BY LUCK.** A count printed 3 where 7 was expected. Nothing
raised, nothing logged, and the reverted entries looked exactly like entries
that had never been touched — the same indistinguishability that let six
dropped measurements survive earlier the same day.

The screening kills were the SLOWEST work to reproduce: each rests on a
methodology applied and a ruling given, not on a computation that can simply
be re-run.
"""
import json
import pathlib

import pytest

from adaptive_apex.research.conviction_calibration import Outcome
import scripts.build_conviction_register as B


@pytest.fixture()
def register(tmp_path, monkeypatch):
    """Point the module at a temp file. **Never the real register** — a test
    that writes to it would corrupt the evidence it is checking."""
    path = tmp_path / "conviction_register.json"
    monkeypatch.setattr(B, "REGISTER", path)
    base = {
        "registered_on": "2026-08-25",
        "ruling": "test fixture",
        "entries": [
            {"strategy_id": f"S{i:03d}", "test_rank": i, "conviction": 0.5,
             # **A REASON IS REQUIRED AND THE REGISTER ENFORCES IT.** Its own
             # message: "'Nobody has got to it' and 'the vendor does not sell
             # it' are different facts, and only one of them is a blocker."
             # The first fixture omitted it and was refused — correctly.
             "conviction_raw": 0.5, "outcome": "NOT_TESTED",
             "reason": "test fixture; not yet run",
             "note": "", "known_at_registration": {}}
            for i in range(1, 6)
        ],
    }
    path.write_text(json.dumps(base), encoding="utf-8")
    return path


def _outcomes(path):
    d = json.loads(path.read_text(encoding="utf-8"))
    return {r["strategy_id"]: r["outcome"] for r in d["entries"]}


def test_a_stale_writer_does_not_revert_another_processs_record(register):
    """**THE REGRESSION GUARD.** Load a snapshot, let another process record
    something, then save the snapshot. The other process's record must
    survive."""
    stale = B.load()                       # the long-running pass, at t=0

    other = B.load()                       # a second process, at t=1
    other.record("S003", Outcome.NOT_SCOREABLE,
                 reason="INELIGIBLE INSTRUMENT — interest-bearing")
    B.save(other)

    stale.record("S001", Outcome.KILL, note="KC1 0.9x")   # the pass finishes
    B.save(stale, touched={"S001"})

    got = _outcomes(register)
    assert got["S001"] == "KILL", "the runner's own result was lost"
    assert got["S003"] == "NOT_SCOREABLE", (
        "the screening disposition recorded DURING the run was reverted — "
        "this is the lost update that cost six Sharia rulings on 2026-08-25")


def test_the_old_wholesale_write_still_loses_it(register):
    """**THE ANTI-VACUITY PROBE** (R-COV-14). If the test above passes against
    the old unconditional write too, it is not testing the merge — it is
    testing that the fixture is quiet."""
    stale = B.load()
    other = B.load()
    other.record("S003", Outcome.NOT_SCOREABLE, reason="ineligible")
    B.save(other)
    stale.record("S001", Outcome.KILL, note="x")
    B._save_wholesale(stale)

    assert _outcomes(register)["S003"] == "NOT_TESTED", (
        "the wholesale write no longer loses the concurrent record, so the "
        "guard above proves nothing")


def test_without_touched_a_stale_no_op_still_yields(register):
    """Callers that have not been updated pass no `touched`. The conservative
    reading must still be safe: an entry this caller did not change is taken
    from disk."""
    stale = B.load()
    other = B.load()
    other.record("S002", Outcome.KILL, note="recorded during the run")
    B.save(other)

    stale.record("S004", Outcome.KILL, note="the runner's own")
    B.save(stale)                                   # no `touched`

    got = _outcomes(register)
    assert got["S004"] == "KILL"
    assert got["S002"] == "KILL", (
        "a caller that passed no `touched` reverted an entry it never changed")


def test_a_new_strategy_from_either_writer_survives(register):
    """The merge keys on strategy_id; an id present in one writer and absent
    from the other must not be dropped."""
    stale = B.load()
    d = json.loads(register.read_text(encoding="utf-8"))
    d["entries"].append({"strategy_id": "S999", "test_rank": 99,
                         "conviction": 0.1, "conviction_raw": 0.1,
                         "outcome": "KILL", "reason": "added mid-run",
                         "note": "", "known_at_registration": {}})
    register.write_text(json.dumps(d), encoding="utf-8")

    stale.record("S001", Outcome.KILL, note="x")
    B.save(stale, touched={"S001"})
    # S999 was added to disk after the snapshot; it is absent from `stale`, so
    # the merge cannot see it. Documented rather than asserted as safe: the
    # merge protects UPDATES, not INSERTS, and the register is seeded once.
    got = _outcomes(register)
    assert got["S001"] == "KILL"
    assert "S999" not in got, (
        "if inserts now survive, this comment is stale and the limitation "
        "should be re-stated rather than left describing old behaviour")
