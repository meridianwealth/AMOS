"""F252 / CL-1632 (session A15, 2026-12-23): a claim queued behind another session's WAITING claim is never told when
that waiting claim is released. `fold_claims.release` tells the waiters only `if k in st.active and live`, so a
release of a WAITING key (a reservation, CL-930) posts nothing, although the fold records the claims behind it with
that key among their `holders` (A4/F118's wait rows list A3/F268, measured on the live claims ledger). Replayed:
A3 released its WAITING F268 claim at 19:11:30Z ("units": [], no "told"), and A4, queued behind it, read "waiting on
nobody now ... re-run its claim" with no notice. The mechanism is F250's (`session_state.notify_release`, CL-926
part 4); the row is F252's by amos-assistant's routing. PLANT red on HEAD, TWINS green."""
from __future__ import annotations

import json

from adaptive_apex.governance import fold_claims as FCL
from adaptive_apex.governance import session_state as SS

ON = "2026-12-23"
F = "05-build/open-items.md"


def _world(tmp_path):
    live = tmp_path / "live"
    (live / "data" / "governance").mkdir(parents=True)
    return str(tmp_path / "claims.jsonl"), str(live)


def _told(live, to):
    return [n for n in SS.pending(live, to) if n.get("kind") == "claim_released"]


def test_plant_release_of_a_waiting_claim_tells_the_claims_queued_behind_it(tmp_path):
    led, live = _world(tmp_path)
    assert FCL.claim(led, "H", "FH", [F], on=ON, notices_live=live).verb == "claim"
    assert FCL.claim(led, "A3", "F268", [F], on=ON, notices_live=live).verb == "wait"  # waits on H
    assert FCL.claim(led, "A4", "F118", [F], on=ON, notices_live=live).verb == "wait"  # behind H and A3
    assert FCL.release(led, "H", "FH", on=ON, notices_live=live)                          # H goes: both told
    SS.mark_delivered(live, [n["id"] for n in SS.pending(live, "A4")], by="A4", on=ON)
    assert FCL.release(led, "A3", "F268", on=ON, notices_live=live)                       # A3 drops its WAIT
    got = _told(live, "A4")
    assert got and "A3" in got[0]["text"] and "F268" in got[0]["text"], SS.pending(live, "A4")
    row = [json.loads(l) for l in open(led, encoding="utf-8") if l.strip()][-1]
    assert row["verb"] == "release" and row.get("told") == [["A4", "F118"]]


def test_twin_release_of_a_held_claim_still_tells_its_waiters(tmp_path):
    led, live = _world(tmp_path)
    FCL.claim(led, "H", "FH", [F], on=ON, notices_live=live)
    FCL.claim(led, "A4", "F118", [F], on=ON, notices_live=live)
    FCL.release(led, "H", "FH", on=ON, notices_live=live)
    assert _told(live, "A4")


def test_twin_a_waiting_claim_with_nobody_behind_it_tells_nobody(tmp_path):
    led, live = _world(tmp_path)
    FCL.claim(led, "H", "FH", [F], on=ON, notices_live=live)
    FCL.claim(led, "A3", "F268", [F], on=ON, notices_live=live)
    FCL.release(led, "A3", "F268", on=ON, notices_live=live)
    assert not _told(live, "H")
    row = [json.loads(l) for l in open(led, encoding="utf-8") if l.strip()][-1]
    assert "told" not in row
