"""CL-701 (F91): a WAITING ALONE claim RESERVES the estate against NEW claimants.

THE GAP. `fold_claims.decide` built its holders from `st.active` only, so a
claim that was WAITING with `alone` reserved nothing: a fresh claimant was
granted past it and the alone claim could starve. On 2026-11-13 A5's
F21-GOVERNANCE-TOOLING waited alone on A9/F114 and A6/F17 while A10 released
F172 and re-claimed it, and the re-claim was GRANTED at once (live claims
ledger rows 2274-2281). The same alone claim YIELDED three times later that day
(rows 2370-2376), and a yield records no place at all.

Every plant here runs in a temp ledger; nothing reads the live claims ledger.
Each RED plant has a GREEN twin on the same path.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
if str(REPO) not in sys.path:
    sys.path.insert(0, str(REPO))

from adaptive_apex.governance import fold_claims as FCL  # noqa: E402


def _ledger(tmp_path):
    p = tmp_path / "claims.jsonl"
    p.parent.mkdir(parents=True, exist_ok=True)
    return str(p)


def _incident(L):
    """The 11-12/11-13 shape: two holders, an alone claim waiting on both,
    and a third session holding something the alone claim also waits on."""
    FCL.claim(L, "A9", "F114", ["a.py"], on="d")
    FCL.claim(L, "A6", "F17", ["b.py"], on="d")
    FCL.claim(L, "A10", "F172", ["c.py"], on="d")
    d = FCL.claim(L, "A5", "F21", ["tools/x.py"], on="d", alone=True)
    assert d.verb == "wait"
    return d


# --------------------------------------------------------------------------
# RED plant and its twins
# --------------------------------------------------------------------------

def test_plant_a_release_and_reclaim_waits_behind_the_waiting_alone_claim(tmp_path):
    """RED on HEAD 0d9c6f43: the re-claim was GRANTED past A5's waiting alone claim."""
    L = _ledger(tmp_path)
    _incident(L)
    FCL.release(L, "A10", "F172", on="d")
    d = FCL.claim(L, "A10", "F172", ["c.py"], on="d")
    assert d.verb == "wait", d
    assert ["A5", "F21"] in d.holders
    assert "reserved" in d.reason


def test_twin_an_existing_holder_extends_its_own_claim_and_is_granted(tmp_path):
    """An active holder is not NEW: extending mid-build must not deadlock
    against the alone claim that is already waiting on it."""
    L = _ledger(tmp_path)
    _incident(L)
    d = FCL.claim(L, "A9", "F114", ["a2.py"], on="d")
    assert d.verb == "claim" and d.units == ["a.py", "a2.py"]


def test_twin_an_alone_claim_with_no_waiters_and_no_holders_is_granted(tmp_path):
    L = _ledger(tmp_path)
    assert FCL.claim(L, "A5", "F21", ["tools/x.py"], on="d", alone=True).verb == "claim"
    assert FCL.claim(L, "A2", "F91", ["y.py"], on="d").verb == "wait"   # unchanged


def test_twin_a_waiting_claim_that_is_not_alone_reserves_nothing(tmp_path):
    """The reservation is the ALONE claim's: an ordinary wait keeps its old meaning."""
    L = _ledger(tmp_path)
    FCL.claim(L, "s1", "A", ["f.py"], on="d")
    assert FCL.claim(L, "s2", "B", ["f.py"], on="d").verb == "wait"
    assert FCL.claim(L, "s3", "C", ["g.py"], on="d").verb == "claim"


def test_order_the_alone_claim_is_granted_after_its_holders_then_the_queue_after_it(tmp_path):
    L = _ledger(tmp_path)
    _incident(L)
    FCL.release(L, "A10", "F172", on="d")
    assert FCL.claim(L, "A10", "F172", ["c.py"], on="d").verb == "wait"
    FCL.release(L, "A9", "F114", on="d")
    FCL.release(L, "A6", "F17", on="d")
    # A10 re-polls first: still behind the alone claim, which has not yet re-polled
    assert FCL.claim(L, "A10", "F172", ["c.py"], on="d").verb == "wait"
    # the alone claim re-polls: A10's later wait reserves nothing against it
    assert FCL.claim(L, "A5", "F21", ["tools/x.py"], on="d", alone=True).verb == "claim"
    # A10 now waits on an ACTIVE alone holder, as before CL-701
    d = FCL.claim(L, "A10", "F172", ["c.py"], on="d")
    assert d.verb == "wait" and d.holders == [["A5", "F21"]]
    FCL.release(L, "A5", "F21", on="d")
    assert FCL.claim(L, "A10", "F172", ["c.py"], on="d").verb == "claim"


def test_two_waiting_alone_claims_queue_in_ledger_order_and_never_block_each_other(tmp_path):
    """Without an order, two waiting alone claims would each reserve against
    the other once the holder left: a deadlock the reservation would create."""
    L = _ledger(tmp_path)
    FCL.claim(L, "s0", "H", ["h.py"], on="d")
    assert FCL.claim(L, "s1", "W1", ["x.py"], on="d", alone=True).verb == "wait"
    d = FCL.claim(L, "s2", "W2", ["y.py"], on="d", alone=True)
    assert d.verb == "wait" and ["s1", "W1"] in d.holders
    FCL.release(L, "s0", "H", on="d")
    # the second re-polls first: the first's earlier place still reserves
    assert FCL.claim(L, "s2", "W2", ["y.py"], on="d", alone=True).verb == "wait"
    assert FCL.claim(L, "s1", "W1", ["x.py"], on="d", alone=True).verb == "claim"
    FCL.release(L, "s1", "W1", on="d")
    assert FCL.claim(L, "s2", "W2", ["y.py"], on="d", alone=True).verb == "claim"


def test_a_re_wait_keeps_its_first_place(tmp_path):
    L = _ledger(tmp_path)
    FCL.claim(L, "s0", "H", ["h.py"], on="d")
    FCL.claim(L, "s9", "K", ["k.py"], on="d")
    FCL.claim(L, "s1", "W1", ["x.py"], on="d", alone=True)       # waits on H and K
    FCL.claim(L, "s2", "W2", ["y.py"], on="d", alone=True)       # waits behind W1
    FCL.release(L, "s9", "K", on="d")
    FCL.claim(L, "s1", "W1", ["x.py"], on="d", alone=True)       # re-wait, fewer holders
    st = FCL.fold(FCL.load(L))
    assert st.waiting[("s1", "W1")]["seq"] < st.waiting[("s2", "W2")]["seq"]


def test_an_alone_claimant_holding_nothing_waits_rather_than_yields(tmp_path):
    """A yield records no place, so a yielding alone claim reserves nothing:
    rows 2370-2376 of the live ledger. With no holdings no cycle can pass
    through the claimant (nobody waits on a key that holds nothing, and a
    reservation never binds an active holder), so waiting is safe."""
    L = _ledger(tmp_path)
    FCL.claim(L, "s1", "A", ["f.py"], on="d")
    FCL.claim(L, "s2", "B", ["g.py"], on="d")
    assert FCL.claim(L, "s1", "A", ["g.py"], on="d").verb == "wait"   # s1 now waiting
    d = FCL.claim(L, "s3", "W", ["x.py"], on="d", alone=True)
    assert d.verb == "wait", d
    assert FCL.claim(L, "s4", "N", ["z.py"], on="d").verb == "wait"   # reserved


def test_twin_the_deadlock_rule_still_yields_a_holder_that_extends(tmp_path):
    L = _ledger(tmp_path)
    FCL.claim(L, "s1", "A", ["f.py"], on="d")
    FCL.claim(L, "s2", "B", ["g.py"], on="d")
    assert FCL.claim(L, "s1", "A", ["g.py"], on="d").verb == "wait"
    assert FCL.claim(L, "s2", "B", ["f.py"], on="d", alone=True).verb == "yield"


def test_the_wait_row_records_alone_and_an_old_unmarked_wait_is_rewritten(tmp_path):
    """A wait row written before CL-701 carries no `alone`; the claimant's next
    poll must write it, or the reservation never starts."""
    L = _ledger(tmp_path)
    FCL.claim(L, "s0", "H", ["h.py"], on="d")
    with open(L, "a", encoding="utf-8") as fh:        # an old-shape wait row
        fh.write(json.dumps({"verb": "wait", "session": "s1", "cluster": "W",
                             "units": ["x.py"], "on": "d",
                             "holders": [["s0", "H"]]}, sort_keys=True) + "\n")
    assert FCL.claim(L, "s2", "N", ["z.py"], on="d").verb == "claim"   # old row: no reservation
    FCL.release(L, "s2", "N", on="d")
    FCL.claim(L, "s1", "W", ["x.py"], on="d", alone=True)
    rows = FCL.load(L)
    assert rows[-1]["verb"] == "wait" and rows[-1]["alone"] is True
    assert FCL.claim(L, "s2", "N", ["z.py"], on="d").verb == "wait"


def test_release_of_a_waiting_alone_claim_ends_the_reservation(tmp_path):
    L = _ledger(tmp_path)
    _incident(L)
    FCL.release(L, "A5", "F21", on="d")
    assert FCL.claim(L, "A2", "F91", ["y.py"], on="d").verb == "claim"
