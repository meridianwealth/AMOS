"""F247 / CL-1603: a WAITING claim whose session has stopped is read as stopped, and drops out of the queue.

research/R-CL1603-dead-waiter.md. A waiter whose session AND window the session registry shows not running
(the operating system's word, `session_identity.is_alive`) loses its place on the next claim or release, with
the reading written on the drop row, and every claim queued behind it is told to claim again. Only a PURE
waiter is dropped: a waiter that also holds keeps both (a dead holder is reported, never released, CL-615).
A registry that could not be read whole drops nothing. Planted readings only; no live registry is read here.
"""
import json
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

from adaptive_apex.governance import fold_claims as FCL  # noqa: E402

ON = "2026-12-23"


def _ledger(tmp_path, rows):
    p = tmp_path / "claims.jsonl"
    p.write_text("".join(json.dumps(r, sort_keys=True) + "\n" for r in rows), encoding="utf-8")
    return str(p)


def _queue(tmp_path):
    """The measured shape (live claims ledger 2026-12-23, rows 6283-6322): H held x.py and released; DEAD waited
    on H in window w-dead and stopped; NEXT waits behind DEAD's reservation."""
    return _ledger(tmp_path, [
        {"verb": "claim", "session": "H", "cluster": "FH", "units": ["x.py"], "on": ON, "context": "w-h"},
        {"verb": "wait", "session": "DEAD", "cluster": "FD", "units": ["x.py"], "on": ON,
         "holders": [["H", "FH"]], "alone": False, "context": "w-dead", "at": "2026-12-23T13:32:26Z"},
        {"verb": "release", "session": "H", "cluster": "FH", "units": ["x.py"], "on": ON},
        {"verb": "wait", "session": "NEXT", "cluster": "FN", "units": ["x.py"], "on": ON,
         "holders": [["DEAD", "FD"]], "alone": False, "context": "w-next"},
    ])


def _reading(names=(), windows=(), complete=True):
    return {"names": sorted(names), "windows": sorted(windows), "complete": complete,
            "source": "planted registry"}


ALL_BUT_DEAD = _reading(names=["H", "NEXT", "LATE"], windows=["w-h", "w-next", "w-late"])


# ----------------------------------------------------------------------------------------------- plants (RED)

def test_plant_a_dead_waiter_no_longer_reserves_and_its_drop_is_recorded(tmp_path):
    led = _queue(tmp_path)
    # on HEAD the dead waiter reserves: LATE waits behind it
    d = FCL.claim(led, "LATE", "FL", ["x.py"], on=ON, gone=ALL_BUT_DEAD)
    assert d.verb == "wait"            # NEXT is earlier and alive: LATE queues behind NEXT, not DEAD
    assert ["DEAD", "FD"] not in d.holders
    st = FCL.fold(FCL.load(led))
    assert ("DEAD", "FD") not in st.waiting
    drop = [r for r in FCL.load(led) if r["session"] == "DEAD" and r["verb"] == "release"]
    assert len(drop) == 1
    assert drop[0]["dropped"]["by"] == "LATE"
    assert drop[0]["dropped"]["window"] == "w-dead"
    assert drop[0]["dropped"]["why"] == FCL.GONE_KIND
    # and NEXT, now at the head with nothing in the way, is granted on its re-claim
    assert FCL.claim(led, "NEXT", "FN", ["x.py"], on=ON, gone=ALL_BUT_DEAD).verb == "claim"


def test_plant_drop_gone_tells_the_claims_queued_behind_the_dropped_wait(tmp_path):
    led = _queue(tmp_path)
    live = tmp_path / "live"
    live.mkdir()
    dropped = FCL.drop_gone(led, ALL_BUT_DEAD, by="amos-assistant", on=ON, at="2026-12-23T17:05:00Z",
                            notices_live=str(live))
    assert dropped == [["DEAD", "FD"]]
    from adaptive_apex.governance import session_state as SS
    notes = SS.pending(str(live), "NEXT")
    assert [n["kind"] for n in notes] == ["claim_wait_dropped"]
    assert "DEAD" in notes[0]["text"] and "fold_claim.py claim FN --session NEXT" in notes[0]["text"]


def test_plant_a_release_drops_a_told_waiter_that_is_gone(tmp_path):
    led = _ledger(tmp_path, [
        {"verb": "claim", "session": "H", "cluster": "FH", "units": ["x.py"], "on": ON, "context": "w-h"},
        {"verb": "wait", "session": "DEAD", "cluster": "FD", "units": ["x.py"], "on": ON,
         "holders": [["H", "FH"]], "alone": False, "context": "w-dead"},
        {"verb": "wait", "session": "NEXT", "cluster": "FN", "units": ["x.py"], "on": ON,
         "holders": [["H", "FH"], ["DEAD", "FD"]], "alone": False, "context": "w-next"},
    ])
    live = tmp_path / "live"
    live.mkdir()
    assert FCL.release(led, "H", "FH", on=ON, notices_live=str(live), gone=ALL_BUT_DEAD)
    st = FCL.fold(FCL.load(led))
    assert ("DEAD", "FD") not in st.waiting
    assert st.waiting[("NEXT", "FN")]["holders"] == []
    from adaptive_apex.governance import session_state as SS
    kinds = sorted(n["kind"] for n in SS.pending(str(live), "NEXT"))
    assert kinds == ["claim_released", "claim_wait_dropped"]


def test_plant_dead_holders_reads_waiters_too():
    from adaptive_apex.governance import build_progress as BP
    st = FCL.fold([
        {"verb": "claim", "session": "H", "cluster": "FH", "units": ["x.py"], "on": ON},
        {"verb": "wait", "session": "DEAD", "cluster": "FD", "units": ["x.py"], "on": ON,
         "holders": [["H", "FH"]], "alone": False},
    ])
    out = BP.dead_holders(st.active.values(), {"H": "LIVE"}, waiting=st.waiting)
    assert [(d["session"], d["role"], d["state"], d["units"]) for d in out] == [("DEAD", "WAITING", "DEAD",
                                                                                   ["x.py"])]


def test_plant_status_names_a_gone_waiter(tmp_path, capsys):
    sys.path.insert(0, os.path.join(ROOT, "tools"))
    import fold_claim as T
    led = _queue(tmp_path)
    assert T.main(["status"], ledger=led, now="2026-12-23T17:05:00Z", gone_reading=ALL_BUT_DEAD) == 0
    out = capsys.readouterr().out
    line = [ln for ln in out.splitlines() if "DEAD" in ln and "GONE" in ln]
    assert line, out
    assert "w-dead" in line[0] and "CL-1603" in line[0]


# ------------------------------------------------------------------------------------------------- twins

def test_twin_a_live_waiter_keeps_its_place(tmp_path):
    led = _queue(tmp_path)
    reading = _reading(names=["H", "DEAD", "NEXT", "LATE"], windows=["w-h", "w-next", "w-late"])
    d = FCL.claim(led, "LATE", "FL", ["x.py"], on=ON, gone=reading)
    assert d.verb == "wait" and ["DEAD", "FD"] in d.holders
    assert ("DEAD", "FD") in FCL.fold(FCL.load(led)).waiting


def test_twin_a_live_window_under_another_name_keeps_its_place(tmp_path):
    led = _queue(tmp_path)
    reading = _reading(names=["H", "NEXT", "LATE"], windows=["w-h", "w-next", "w-late", "w-dead"])
    assert FCL.gone_waiters(FCL.fold(FCL.load(led)), reading) == {}


def test_twin_an_incomplete_registry_read_drops_nothing(tmp_path):
    led = _queue(tmp_path)
    reading = dict(ALL_BUT_DEAD, complete=False)
    assert FCL.gone_waiters(FCL.fold(FCL.load(led)), reading) == {}
    assert FCL.drop_gone(led, reading, by="X", on=ON) == []


def test_twin_a_waiter_that_also_holds_is_never_dropped(tmp_path):
    led = _ledger(tmp_path, [
        {"verb": "claim", "session": "H", "cluster": "FH", "units": ["x.py"], "on": ON},
        {"verb": "claim", "session": "DEAD", "cluster": "FD", "units": ["y.py"], "on": ON, "context": "w-dead"},
        {"verb": "wait", "session": "DEAD", "cluster": "FD", "units": ["x.py", "y.py"], "on": ON,
         "holders": [["H", "FH"]], "alone": False, "context": "w-dead"},
    ])
    assert FCL.drop_gone(led, ALL_BUT_DEAD, by="X", on=ON) == []
    st = FCL.fold(FCL.load(led))
    assert ("DEAD", "FD") in st.active and ("DEAD", "FD") in st.waiting


def test_twin_a_waiter_with_no_recorded_window_is_never_dropped(tmp_path):
    led = _ledger(tmp_path, [
        {"verb": "claim", "session": "H", "cluster": "FH", "units": ["x.py"], "on": ON},
        {"verb": "wait", "session": "OLD", "cluster": "FO", "units": ["x.py"], "on": ON,
         "holders": [["H", "FH"]], "alone": False},
    ])
    assert FCL.gone_waiters(FCL.fold(FCL.load(led)), _reading(names=["H"], windows=["w-h"])) == {}


def test_twin_the_claimant_is_never_dropped_by_its_own_claim(tmp_path):
    led = _queue(tmp_path)
    reading = _reading(names=["H", "LATE"], windows=["w-h", "w-late"])    # NEXT absent from the registry
    d = FCL.claim(led, "NEXT", "FN", ["x.py"], on=ON, gone=reading)
    # DEAD is dropped; NEXT itself is the claimant and is granted, never dropped
    assert d.verb == "claim"
    assert not [r for r in FCL.load(led) if r["session"] == "NEXT" and r.get("dropped")]


def test_twin_no_reading_behaves_as_before(tmp_path):
    led = _queue(tmp_path)
    d = FCL.claim(led, "LATE", "FL", ["x.py"], on=ON)
    assert d.verb == "wait" and ["DEAD", "FD"] in d.holders
    assert not [r for r in FCL.load(led) if r.get("dropped")]


def test_decide_stays_pure_and_reads_no_registry(tmp_path):
    """`decide` is unchanged: the drop happens before it, in `claim`, under the same lock."""
    import inspect
    src = inspect.getsource(FCL.decide)
    assert "registry" not in src and "gone" not in src
