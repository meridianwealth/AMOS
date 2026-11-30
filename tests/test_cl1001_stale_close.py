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
