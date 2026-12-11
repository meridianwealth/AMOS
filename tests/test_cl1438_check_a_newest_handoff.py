"""F272 / CL-1438 — a corrected hand-off record can take back a self-resolved ruling id an earlier record named, by
NAMING the record it corrects; an uncorrected later record adds to the earlier ones and retracts nothing.
Research: research/R-CL1438-check-a-newest-handoff.md.

Before the fix `provisional_readiness` joined the PROVISIONALS of EVERY record on or after the hand-out and the store
had no way to say a record was a correction, so F320's close was refused on R-CL1183-1, A4's reading that F320 only
reads: A1's first record named it in a parenthesis and the assistant's re-recorded "none" could not take it back.

The first remedy proposed, "read only the newest record, as check H does", was measured on the live store and drops a
reading still in force: one hand's reports add to each other (one per landing), so F160 (A5) carries R-CL897-1 in an
early record and "none" after it. Those twins pin that shape.

PLANT (fails on the code as it stood at bcfe8c44): a record filed with `corrects` naming the first record clears
check A. TWINS (pass before and after): an UNCORRECTED later "none" keeps the id; a correction that adds an id is read;
one record alone reads as before. The door refuses a `corrects` that names no standing record.
Every world is planted; the readers are replaced at their module seams, none reads the live estate.
"""
from __future__ import annotations

from types import SimpleNamespace

import pytest

from adaptive_apex.governance import assignments as AS
from adaptive_apex.governance import handoff_check as HC

KEY = "F99-PLANTED"
NOTE = "research/R-CL901-planted.md"
NOT_READY = (False, ["C1: results fce3c8e1 cite no pre-registration"])
NAMED = "none (the x10 bound is A4's R-CL1183-1, provisional)"


def _sections(provisionals):
    return {s: (provisionals if s == "provisionals" else f"see {NOTE}" if s == "rulings" else "none")
            for s in AS.SECTIONS}


def _close(tmp_path, monkeypatch, records, *, ready=NOT_READY):
    """`records`: (provisionals text, corrects-the-record-at-index or None) in filing order."""
    AS.hand(KEY, "s1", by="a", on="2026-12-01", rows=["CL-901"], root=tmp_path)
    filed = []
    for prov, corrects in records:
        kw = {"corrects": AS.handoff_digest(filed[corrects])} if corrects is not None else {}
        filed.append(AS.record_handoff(KEY, "s1", on="2026-12-03", by="a", sections=_sections(prov), root=tmp_path,
                                       board=[KEY], **kw))
    led = (f"## Addendum 9001 — {KEY} (2026-12-03)\n\nbuilt in a1b2c3d, note {NOTE}.\n\n**LEFTOVERS:**\n"
           f"- CL-901: FAULT\n\nRULINGS: none yet; this build declares no self-resolved reading.\n\nFILES: none.\n")
    monkeypatch.setattr(HC, "_note_text", lambda repo, n: "# R-CL901-1\n\nCL-901, step 1\n" if n == NOTE else None,
                        raising=False)
    monkeypatch.setattr(HC, "_note_ready", lambda repo, n: ready, raising=False)
    monkeypatch.setattr(HC, "_claim_provisional_notes", lambda *a, **k: [], raising=False)
    return HC.verify(KEY, state=AS.load(tmp_path), clusters={KEY: SimpleNamespace(key=KEY, rows=("901",),
                                                                                   files=("adaptive_apex/x.py",))},
                     open_rows=set(), ledger=led, handoff_rows=AS.handoffs(tmp_path),
                     known_cl=lambda i: i == "CL-901", is_commit_f=lambda t: t == "a1b2c3d",
                     is_ancestor_f=lambda t: True, at_head_f=lambda fs: (True, []),
                     tests_f=lambda ts: (True, "x"), select_f=lambda f, extra=(): ["tests/test_x.py"], head="h",
                     exists_f=lambda t: True)


def test_plant_a_record_that_names_the_record_it_corrects_takes_back_its_id(tmp_path, monkeypatch):
    """The F320 shape, cured by the act the store lacked: the correction names the first record."""
    v = _close(tmp_path, monkeypatch, [(NAMED, None), ("none", 0)])
    ok, why = v["checks"]["A"]
    assert ok, why
    assert "R-CL1183-1" not in why, why
    assert v["checks"]["H"][0], v["checks"]["H"]


def test_twin_an_uncorrected_later_none_retracts_nothing(tmp_path, monkeypatch):
    """The F160 shape: one report per landing; the later "none" says no NEW reading, the first stays in force."""
    v = _close(tmp_path, monkeypatch, [("R-CL901-1, built as recommended, awaiting his confirm", None), ("none", None)])
    ok, why = v["checks"]["A"]
    assert not ok and "R-CL901-1" in why, why


def test_twin_a_correction_that_adds_an_id_is_read(tmp_path, monkeypatch):
    v = _close(tmp_path, monkeypatch, [("none", None), ("R-CL901-1, built as recommended", 0)])
    ok, why = v["checks"]["A"]
    assert not ok and "R-CL901-1" in why, why


def test_twin_one_record_alone_reads_as_before(tmp_path, monkeypatch):
    v = _close(tmp_path, monkeypatch, [("R-CL901-1, built as recommended", None)])
    assert not v["checks"]["A"][0], v["checks"]["A"]
    v2 = _close(tmp_path / "b", monkeypatch, [("none", None)])
    assert v2["checks"]["A"][0], v2["checks"]["A"]


def test_the_door_refuses_a_correction_naming_no_standing_record(tmp_path):
    AS.hand(KEY, "s1", by="a", on="2026-12-01", rows=["CL-901"], root=tmp_path)
    first = AS.record_handoff(KEY, "s1", on="2026-12-03", by="a", sections=_sections(NAMED), root=tmp_path,
                              board=[KEY])
    with pytest.raises(AS.AssignmentRefused, match="no standing hand-off record"):
        AS.record_handoff(KEY, "s1", on="2026-12-03", by="a", sections=_sections("none"), root=tmp_path,
                          board=[KEY], corrects="0" * 12)
    with pytest.raises(AS.AssignmentRefused, match="no standing hand-off record"):
        AS.record_handoff(KEY, "s2", on="2026-12-03", by="a", sections=_sections("none"), root=tmp_path,
                          board=[KEY], corrects=AS.handoff_digest(first))
    second = AS.record_handoff(KEY, "s1", on="2026-12-03", by="a", sections=_sections("none"), root=tmp_path,
                               board=[KEY], corrects=AS.handoff_digest(first))
    assert second["corrects"] == AS.handoff_digest(first)
    with pytest.raises(AS.AssignmentRefused, match="no standing hand-off record"):   # already corrected
        AS.record_handoff(KEY, "s1", on="2026-12-03", by="a", sections=_sections("x"), root=tmp_path,
                          board=[KEY], corrects=AS.handoff_digest(first))
    assert [r["sections"]["provisionals"] for r in AS.uncorrected_handoffs(AS.handoffs(tmp_path))] == ["none"]
    assert len(AS.handoffs(tmp_path)) == 2                    # the corrected record stays in the store


def test_check_h_reads_the_newest_complete_record():
    recs = [{"cluster": KEY, "session": "s1", "on": "2026-12-03", "sections": _sections("first")},
            {"cluster": KEY, "session": "s1", "on": "2026-12-03", "sections": _sections("second")},
            {"cluster": KEY, "session": "s1", "on": "2026-12-03", "sections": {**_sections("third"), "landed": ""}}]
    assert HC.newest_handoff(recs, KEY, "s1", "2026-12-01") is recs[1]
    assert HC.check_handoff(recs, KEY, "s1", "2026-12-01")[0]
    assert HC.newest_handoff(recs, KEY, "s2", "2026-12-01") is None
