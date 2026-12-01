"""F265 / CL-1001: a row that joins a cluster whose close is QUEUED leaves that close stale and the cluster out of
the dispatcher's pool. The runner skips a close whose cluster has open rows (it is certain to fail R), the dispatcher
reads an OPEN hand against its own closes AND its open rows, and a draft batch names every cluster it leaves out."""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import List, Optional

from adaptive_apex.governance import close_queue as CQ
from adaptive_apex.governance import dispatcher as D

T = "2026-11-30T12:00:00Z"


def _submit(p, cluster, t, hand=None):
    return CQ.submit(p, cluster=cluster, session="s", owner="s", state="OPEN", at_head="abc", t=t, preflight=(),
                     hand=hand)


def _tick(p, open_of, cap=2, started=None):
    started = started if started is not None else []

    def start(j):
        started.append(j.id)
        return {"pid": len(started), "create_time": 1.0, "output": "o"}

    left = CQ.tick(p, alive=lambda j: True, start=start, read_output=lambda j: "", now=lambda: T, cap=cap,
                   open_of=open_of)
    return left, started


# ---------------------------------------------------------------- the runner

def test_plant_a_queued_close_whose_cluster_has_open_rows_is_skipped_and_named(tmp_path):
    p = tmp_path / "q.jsonl"
    _submit(p, "F1-A", "2026-11-30T01:00:00Z")
    left, started = _tick(p, lambda c: ["CL-999"] if c == "F1-A" else [])
    assert started == []
    assert left == []                                   # a runner holding only stale closes stops
    j = next(iter(CQ.fold(CQ.read(p)).values()))
    assert j.state == CQ.QUEUED and j.stale == ["999"]  # skipped, never canceled
    assert [r["event"] for r in CQ.read(p)] == ["submitted", "staled"]


def test_twin_a_queued_close_with_no_open_row_starts_as_before(tmp_path):
    p = tmp_path / "q.jsonl"
    _submit(p, "F1-A", "2026-11-30T01:00:00Z")
    left, started = _tick(p, lambda c: [])
    assert len(started) == 1 and left[0].state == CQ.RUNNING


def test_twin_an_unread_register_is_never_read_as_stale(tmp_path):
    p = tmp_path / "q.jsonl"
    _submit(p, "F1-A", "2026-11-30T01:00:00Z")
    _left, started = _tick(p, lambda c: None)
    assert len(started) == 1


def test_a_stale_close_keeps_no_slot_so_the_one_behind_it_starts(tmp_path):
    p = tmp_path / "q.jsonl"
    _submit(p, "F1-A", "2026-11-30T01:00:00Z")
    _submit(p, "F2-B", "2026-11-30T02:00:00Z")
    _left, started = _tick(p, lambda c: ["5"] if c == "F1-A" else [], cap=1)
    assert len(started) == 1 and started[0].startswith("F2-")


def test_the_staled_row_is_written_once_while_its_rows_stand_and_again_when_they_change(tmp_path):
    p = tmp_path / "q.jsonl"
    _submit(p, "F1-A", "2026-11-30T01:00:00Z")
    _tick(p, lambda c: ["5"])
    _tick(p, lambda c: ["CL-5"])
    _tick(p, lambda c: ["5", "6"])
    assert [r.get("rows") for r in CQ.read(p) if r["event"] == "staled"] == [["5"], ["5", "6"]]


def test_once_its_rows_are_folded_the_close_is_unstaled_and_starts(tmp_path):
    p = tmp_path / "q.jsonl"
    _submit(p, "F1-A", "2026-11-30T01:00:00Z")
    _tick(p, lambda c: ["5"])
    _left, started = _tick(p, lambda c: [])
    assert len(started) == 1
    assert [r["event"] for r in CQ.read(p)] == ["submitted", "staled", "unstaled", "started"]
    assert next(iter(CQ.fold(CQ.read(p)).values())).stale == []


def test_without_a_reading_the_tick_is_the_tick_it_always_was(tmp_path):
    p = tmp_path / "q.jsonl"
    _submit(p, "F1-A", "2026-11-30T01:00:00Z")
    left = CQ.tick(p, alive=lambda j: True, start=lambda j: {"pid": 1, "output": "o"}, read_output=lambda j: "",
                   now=lambda: T, cap=1)
    assert left[0].state == CQ.RUNNING


def test_the_runner_reader_rereads_the_register_only_after_its_interval():
    import importlib.util
    from pathlib import Path
    spec = importlib.util.spec_from_file_location(
        "_t1001_cq", Path(__file__).resolve().parents[1] / "tools" / "close_queue.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    reads, now = [], [0.0]

    def read():
        reads.append(now[0])
        return {"F1-A": ["5"]}
    open_of = mod.stale_reader(lambda: now[0], read=read)
    assert open_of("F1-A") == ["5"] and open_of("F9-Z") is None
    now[0] = CQ.STALE_CHECK_S - 1
    open_of("F1-A")
    now[0] = CQ.STALE_CHECK_S
    open_of("F1-A")
    assert reads == [0.0, CQ.STALE_CHECK_S]
    bad = mod.stale_reader(lambda: 0.0, read=lambda: (_ for _ in ()).throw(OSError("vault")))
    assert bad("F1-A") is None


# ---------------------------------------------------------------- the dispatcher

@dataclass
class _Hand:
    cluster: str
    session: str
    number: int = 1
    state: str = "OPEN"
    handed_on: str = "2026-11-20"
    events: List[dict] = field(default_factory=list)
    closed_on: Optional[str] = None
    all_rows: List[str] = field(default_factory=list)

    @property
    def key(self):
        return f"{self.cluster}#{self.number}"


def _jobs(*specs):
    out = {}
    for i, (cluster, state) in enumerate(specs):
        j = CQ.Job(id=f"J{i}", cluster=cluster, session="A9", at_head="x", submitted="2026-11-21T00:00:00Z",
                   state=state, hand=f"{cluster}#1")
        out[j.id] = j
    return out


def test_plant_an_open_hand_with_a_queued_close_and_open_rows_reads_REOPENED():
    a = _Hand("F35-X", "A9")
    kind, words = D.held_reading(a, [a], _jobs(("F35-X", CQ.QUEUED)), ["CL-999"])
    assert kind == D.REOPENED
    assert "J0" in words and "CL-999" in words and "certain to fail R" in words and "release" in words


def test_twins_closing_in_progress_and_close_owed_are_told_apart():
    a = _Hand("F35-X", "A9")
    assert D.held_reading(a, [a], _jobs(("F35-X", CQ.QUEUED)), [])[0] == "CLOSING"
    assert D.held_reading(a, [a], _jobs(("F35-X", CQ.RUNNING)), [])[0] == "CLOSING"
    assert D.held_reading(a, [a], {}, ["5"])[0] == "IN_PROGRESS"
    assert D.held_reading(a, [a], {}, [])[0] == "CLOSE_OWED"
    assert D.held_reading(a, [a], _jobs(("F35-X", CQ.QUEUED)), None)[0] == "UNREAD"
    # another hand's close (a different hand key) is not this hand's
    other = {"J0": CQ.Job(id="J0", cluster="F35-X", session="A9", at_head="x", submitted="2026-11-21",
                          hand="F35-X#7")}
    assert D.held_reading(a, [a], other, ["5"])[0] == "IN_PROGRESS"


def test_held_readings_reads_only_open_hands():
    a, b = _Hand("F1-A", "A1"), _Hand("F2-B", "A2", state="CLOSED")
    r = D.held_readings({"F1-A": [a], "F2-B": [b]}, _jobs(("F1-A", CQ.QUEUED)), lambda k: ["7"])
    assert set(r) == {"F1-A"} and r["F1-A"][0] == D.REOPENED


def _batch(*keys):
    return D.Batch(batch_id="B-T", on="2026-11-30", by="amos-assistant", quote="yes", clusters=list(keys))


def test_the_pick_names_a_reopened_cluster_by_its_reading_not_as_bare_OPEN():
    held_why = {"F1-A": (D.REOPENED, "OPEN to A1, REOPENED: its close J0 ...")}
    p = D.pick_next(_batch("F1-A"), [["F1-A"]], blocked={}, finished=(), held={"F1-A": "A1"}, known={"F1-A"},
                    held_why=held_why)
    assert p.cluster is None and p.skipped == [("F1-A", held_why["F1-A"][1])]
    p = D.pick_next(_batch("F1-A"), [["F1-A"]], blocked={}, finished=(), held={"F1-A": "A1"}, known={"F1-A"})
    assert p.skipped == [("F1-A", "OPEN to A1")]


def test_plant_the_draft_offers_a_reopened_cluster_and_names_every_exclusion():
    held = {"F1-A": (D.REOPENED, "OPEN to A1, REOPENED: J0"), "F2-B": ("IN_PROGRESS", "OPEN to A2, in progress"),
            "F3-C": ("CLOSING", "OPEN to A3, closing")}
    keys = ["F1-A", "F2-B", "F3-C", "F4-D", "F5-E", "F6-F", "F7-G", "F8-H", "F9-I"]
    p = D.propose_batch(keys, [["F4-D"]], blocked={"F5-E": ["R-1"], "F9-I": ["R-2"]}, finished={"F6-F"},
                        held=held, pooled={"F7-G": "R-P, 2026-11-01"}, researched={"F9-I": ["research/x.md"]},
                        open_of=lambda k: [] if k == "F8-H" else ["1"])
    assert [(k, kind) for k, kind, _w in p.available] == [("F1-A", D.REOPENED), ("F4-D", "BUILD"),
                                                          ("F5-E", "RESEARCH")]
    why = dict(p.excluded)
    assert set(why) == {"F2-B", "F3-C", "F7-G", "F8-H", "F9-I"}
    assert "in progress" in why["F2-B"] and "closing" in why["F3-C"] and "POOLED" in why["F7-G"]
    assert why["F8-H"] == "no open row" and D.RESEARCHED in why["F9-I"]
    assert p.finished == 1
    lines = D.proposal_lines(p)
    assert lines[0].startswith("DRAFT BATCH (not approved") and lines[-1] == "clusters: F1-A F4-D F5-E"


def test_twin_with_no_open_hand_the_draft_is_the_waves_alone():
    p = D.propose_batch(["F4-D", "F5-E"], [["F5-E"], ["F4-D"]], blocked={}, finished=(), held={},
                        open_of=lambda k: ["1"])
    assert [k for k, _kind, _w in p.available] == ["F5-E", "F4-D"] and p.excluded == []


# ------------------------------------------- R-CL1001-1 option A, PROVISIONAL (R1 owner-first, R3 place, R4 dispute)

def _stale_job(cluster="F35-X", state=CQ.QUEUED, stale=("999",)):
    return {"J0": CQ.Job(id="J0", cluster=cluster, session="A9", at_head="x", submitted="2026-11-21T00:00:00Z",
                         state=state, hand=f"{cluster}#1", stale=list(stale))}


def test_plant_r1_a_hand_whose_queued_close_went_stale_is_still_its_owners_work():
    a = _Hand("F35-X", "A9")
    jobs = _stale_job()
    why = D.hand_busy(a, [a], jobs)
    assert why is not None and D.REOPENED in why and "CL-999" in why and "J0" in why
    assert D.freedom("A9", {"F35-X": [a]}, jobs)[0] is False          # no second hand while the rows wait
    assert D.busy_hands("A9", {"F35-X": [a]}, jobs) == [("F35-X#1", why)]


def test_twin_r1_a_queued_close_not_stale_frees_its_owner_as_before():
    a = _Hand("F35-X", "A9")
    jobs = _stale_job(stale=())
    assert D.hand_busy(a, [a], jobs) is None and D.freedom("A9", {"F35-X": [a]}, jobs)[0] is True


def test_r1_close_standing_still_names_the_stale_close_for_the_start_lines():
    a = _Hand("F35-X", "A9")
    j, _later, _same = D.close_standing(a, [a], _stale_job())
    assert j is not None and j.id == "J0"


def _stale_and_cancel(p, t="2026-11-30T01:00:00Z"):
    _submit(p, "F1-A", t)
    _tick(p, lambda c: ["999"] if c == "F1-A" else [])
    jid = next(iter(CQ.fold(CQ.read(p))))
    return CQ.cancel(p, job_id=jid, by="amos-assistant", why="stale: CL-999 open", t=T,
                     open_now=["CL-999"], disputed=[])


def test_plant_r3_the_successor_close_keeps_the_canceled_stale_close_place(tmp_path):
    p = tmp_path / "q.jsonl"
    row = _stale_and_cancel(p)
    assert row["event"] == "canceled" and row["stale"] == ["999"]
    _submit(p, "F2-B", "2026-11-30T02:00:00Z")
    succ = CQ.submit(p, cluster="F1-A", session="A5", owner="A5", state="OPEN", at_head="def",
                     t="2026-11-30T09:00:00Z", preflight=())
    assert succ["place_of"] == row["id"]
    _left, started = _tick(p, lambda c: [], cap=1)
    assert started == [succ["id"]]                     # ahead of F2-B, though submitted after it


def test_twin_r3_a_close_canceled_while_not_stale_passes_on_no_place(tmp_path):
    p = tmp_path / "q.jsonl"
    first = _submit(p, "F1-A", "2026-11-30T01:00:00Z")
    CQ.cancel(p, job_id=first["id"], by="A2", why="owner withdrew it", t=T, open_now=None, disputed=None)
    _submit(p, "F2-B", "2026-11-30T02:00:00Z")
    succ = _submit(p, "F1-A", "2026-11-30T09:00:00Z")
    assert "place_of" not in succ
    _left, started = _tick(p, lambda c: [], cap=1)
    assert started[0].startswith("F2-")


def test_r3_a_place_is_passed_on_once_and_only_by_the_clusters_newest_close(tmp_path):
    p = tmp_path / "q.jsonl"
    row = _stale_and_cancel(p)
    succ = _submit(p, "F1-A", "2026-11-30T09:00:00Z")
    assert succ["place_of"] == row["id"]
    CQ.write(p, {"event": "canceled", "id": succ["id"], "by": "s", "why": "x", "t": T})
    again = _submit(p, "F1-A", "2026-11-30T10:00:00Z")
    assert "place_of" not in again                    # the newest close was not stale; the old place is spent


def test_plant_r4_a_stale_close_is_never_canceled_on_a_disputed_or_unread_register(tmp_path):
    p = tmp_path / "q.jsonl"
    _submit(p, "F1-A", "2026-11-30T01:00:00Z")
    _tick(p, lambda c: ["999"])
    jid = next(iter(CQ.fold(CQ.read(p))))
    n = len(CQ.read(p))
    import pytest
    for open_now, disputed, word in ((["999"], ["CL-999: working FIXED, committed OPEN"], "disagree"),
                                     (None, None, "could not be read"),
                                     ([], [], "starts in its turn")):
        with pytest.raises(CQ.QueueRefused, match=word):
            CQ.cancel(p, job_id=jid, by="amos-assistant", why="stale", t=T, open_now=open_now, disputed=disputed)
    assert len(CQ.read(p)) == n                       # a refused cancel writes nothing


def test_r4_the_tools_cancel_reads_the_register_and_refuses_a_disputed_stale_close(tmp_path, capsys):
    import importlib.util
    import types
    from pathlib import Path
    spec = importlib.util.spec_from_file_location(
        "_t1001_cq_cancel", Path(__file__).resolve().parents[1] / "tools" / "close_queue.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    mod._live = lambda: tmp_path
    p = tmp_path / CQ.RECORD_REL
    p.parent.mkdir(parents=True, exist_ok=True)
    jid = _submit(p, "F1-A", "2026-11-30T01:00:00Z")["id"]
    a = types.SimpleNamespace(job=jid, by="amos-assistant", why="stale")
    assert mod.cmd_cancel(a, reading=lambda c: (["5"], ["CL-5: copies differ"])) == 1
    assert "disagree" in capsys.readouterr().out
    assert mod.cmd_cancel(a, reading=lambda c: (["5"], [])) == 0
    assert "keeps its queue place" in capsys.readouterr().out


# ------------------------------- CL-1019: a row the committed fold note disposes is not open (check R's own reading)

def _tool_cq(name):
    import importlib.util
    from pathlib import Path
    spec = importlib.util.spec_from_file_location(name, Path(__file__).resolve().parents[1] / "tools" / "close_queue.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def test_plant_cl1019_the_runner_does_not_read_a_fold_noted_row_as_stale():
    mod = _tool_cq("_t1019_cq")
    asked = []

    def noted(cluster, rows):
        asked.append((cluster, sorted(rows)))
        return {"991"}
    open_of = mod.stale_reader(lambda: 0.0, read=lambda: {"F232-X": ["991"], "F1-A": ["5", "991"]}, noted=noted)
    assert open_of("F232-X") == []                     # folded by its note, as check R reads it: the close runs
    assert open_of("F1-A") == ["5"]                    # a row the note does not dispose still stands
    assert ("F232-X", ["991"]) in asked


def test_twin_cl1019_without_a_note_the_runner_reads_the_rows_as_before_and_an_unread_note_is_never_stale():
    mod = _tool_cq("_t1019_cq2")
    open_of = mod.stale_reader(lambda: 0.0, read=lambda: {"F1-A": ["5"]}, noted=lambda c, r: set())
    assert open_of("F1-A") == ["5"]
    bad = mod.stale_reader(lambda: 0.0, read=lambda: {"F1-A": ["5"]},
                           noted=lambda c, r: (_ for _ in ()).throw(OSError("note")))
    assert bad("F1-A") is None


def test_plant_cl1019_the_dispatcher_reads_a_fold_noted_cluster_as_closing_not_reopened():
    a = _Hand("F232-X", "A4")
    open_of = D.open_rows_reader({"F232-X": "c"}, {"991"}, lambda c, live: ["991"], noted=lambda k, rows: {"991"})
    assert open_of("F232-X") == [] and open_of("F9-Z") is None
    assert D.held_reading(a, [a], _jobs(("F232-X", CQ.QUEUED)), open_of("F232-X"))[0] == "CLOSING"


def test_twin_cl1019_with_no_note_reader_the_dispatcher_reads_the_rows_as_before():
    open_of = D.open_rows_reader({"F1-A": "c"}, {"5"}, lambda c, live: ["5"], noted=None)
    assert open_of("F1-A") == ["5"]
    open_of = D.open_rows_reader({"F1-A": "c"}, {"5"}, lambda c, live: ["5"],
                                 noted=lambda k, r: (_ for _ in ()).throw(OSError("note")))
    assert open_of("F1-A") == ["5"]                     # an unread note subtracts nothing (the dispatcher's reading)


def test_twin_r4_a_close_with_rows_open_in_both_copies_is_canceled_naming_them(tmp_path):
    p = tmp_path / "q.jsonl"
    _submit(p, "F1-A", "2026-11-30T01:00:00Z")          # not yet staled by the runner: the cancel's own reading counts
    jid = next(iter(CQ.fold(CQ.read(p))))
    row = CQ.cancel(p, job_id=jid, by="amos-assistant", why="stale", t=T, open_now=["CL-7"], disputed=[])
    assert row["stale"] == ["7"]
    j = CQ.fold(CQ.read(p))[jid]
    assert j.state == CQ.CANCELED and j.stale == ["7"]
