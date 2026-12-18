"""F149 / CL-1341: RP-COORD-1's scorer reads raw Claude Code transcripts that the client deletes after 30 days, and
no estate store kept the events it reads. `coord_speed.keep` keeps the extracted events in a live store, and every
reader reads the kept store merged with what is still on disk, so a transcript the client deletes no longer
deletes the evidence. Plants are RED on the code before this build; each has a GREEN twin."""
from __future__ import annotations

import json
import os
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
if str(REPO) not in sys.path:
    sys.path.insert(0, str(REPO))

from adaptive_apex.governance import coord_speed as C   # noqa: E402


def _transcript(path: Path, sid: str = "s1"):
    lines = [
        {"type": "queue-operation", "operation": "enqueue", "timestamp": "2026-11-14T10:00:00Z",
         "content": '<cross-session-message from="x" from-name="A3">FOR HUSSAIN ruling R-CL900-1</cross-session-message>'},
        {"type": "assistant", "timestamp": "2026-11-14T12:00:00Z", "agentName": "amos-assistant",
         "message": {"id": "m1", "stop_reason": "tool_use", "content": [
             {"type": "tool_use", "id": "t1", "name": "SendMessage",
              "input": {"to": "A3", "message": "R-CL900-1 RULED by Hussain"}}]}},
        {"type": "user", "timestamp": "2026-11-14T13:00:00Z", "message": {"content": "has A3 finished yet?"}},
    ]
    path.write_text("\n".join(json.dumps(x, separators=(",", ":")) for x in lines) + "\n", encoding="utf-8")
    return path


def test_plant_events_survive_the_transcript_being_deleted(tmp_path):
    live = tmp_path / "live"
    t = _transcript(tmp_path / "a.jsonl")
    fresh = C.extract([str(t)])
    assert C.keep(str(live), fresh) == len(fresh) == 3
    os.remove(t)                                          # the client's 30-day cleanup
    assert C.merged(C.read_kept(str(live)), C.extract([])) == sorted(fresh, key=lambda e: e.ts)


def test_twin_with_nothing_kept_the_reader_is_the_transcripts_as_before(tmp_path):
    t = _transcript(tmp_path / "a.jsonl")
    fresh = C.extract([str(t)])
    assert C.read_kept(str(tmp_path / "live")) == []
    assert C.merged([], fresh) == sorted(fresh, key=lambda e: e.ts)


def test_plant_keep_is_idempotent_and_merge_counts_each_event_once(tmp_path):
    live = tmp_path / "live"
    fresh = C.extract([str(_transcript(tmp_path / "a.jsonl"))])
    C.keep(str(live), fresh)
    assert C.keep(str(live), fresh) == 0
    assert len(C.merged(C.read_kept(str(live)), fresh)) == 3


def test_plant_the_kept_events_reproduce_the_measures(tmp_path):
    live = tmp_path / "live"
    t = _transcript(tmp_path / "a.jsonl")
    fresh = C.extract([str(t)])
    C.keep(str(live), fresh)
    os.remove(t)
    kept = C.merged(C.read_kept(str(live)), [])
    assert C.s2(kept) == C.s2(fresh) and C.s2(fresh)[0] == [120.0]
    assert len(C.s3_candidates(kept)) == len(C.s3_candidates(fresh)) == 1


def test_a_kept_row_that_does_not_parse_is_counted_never_read_as_an_event(tmp_path):
    live = tmp_path / "live"
    C.keep(str(live), C.extract([str(_transcript(tmp_path / "a.jsonl"))]))
    with open(C.record_path(str(live)), "a", encoding="utf-8") as fh:
        fh.write("{not json\n")
    assert len(C.read_kept(str(live))) == 3


def test_the_store_is_a_live_store_under_data_governance():
    assert C.RECORD_REL.replace("\\", "/") == "data/governance/coord_events.jsonl"
