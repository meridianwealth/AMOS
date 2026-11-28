"""F247 — the claim route's ruling check (CL-921), the wait nobody served (CL-930), and the provisional build of a
ruling-held cluster (CL-947, Hussain's direction, ledger 0766b79b). Research: research/R-F247-claim-ruling-check.md.

Each PLANT reproduces the fault on the code as it stood at 5c16b51b (it fails there); each TWIN is the same path,
healthy, and passes before and after.
"""
from __future__ import annotations

import json

import pytest

from adaptive_apex.governance import fold_claims as FCL
from adaptive_apex.governance import provisional_build as PB


# ----------------------------------------------------------------------------------------------- the world --

def _tool(tmp_path, monkeypatch, *, cluster=None, blocked=None, cells=None, open_rows=None):
    from tools import fold_claim as TOOL
    from tools import fold_clusters as FC
    from adaptive_apex.governance import session_binding as SB
    from adaptive_apex.governance import sanction_ladder as LAD
    monkeypatch.setattr(SB, "route_refusal", lambda *a, **k: None)
    monkeypatch.setattr(LAD, "live_standing", lambda *a, **k: None)
    monkeypatch.setattr(TOOL, "_cluster", lambda key: cluster)
    monkeypatch.setattr(TOOL, "_behind_note", lambda *a, **k: None)
    monkeypatch.setattr(TOOL.SC, "rev", lambda *a, **k: "f" * 40)
    blocked = blocked or {}
    monkeypatch.setattr(FC, "ruling_blocked", lambda q, live=None: dict(blocked))
    cells = cells or {}
    monkeypatch.setattr(TOOL, "_block_cells", lambda ids, repo: ({i: cells.get(i, ["", "", "", "", "", "", "",
                                                                                     "**YES** — his"])[7]
                                                                   for i in ids}, set()))
    monkeypatch.setattr(TOOL, "_row_cells", lambda ids: {i: cells.get(i) for i in ids}, raising=False)
    monkeypatch.setattr(TOOL, "_open_of", lambda c: list(open_rows or []), raising=False)
    led = tmp_path / "claims.jsonl"
    led.write_text("", encoding="utf-8")
    return TOOL, str(led)


class _C:
    def __init__(self, key, rows=("1",)):
        self.key, self.rows, self.alone = key, rows, False


def _cells(rid, fault, ruling="**YES** — option A or B, his"):
    return [f"| **{rid}** ", fault, "where", "today", "evidence", "why", "eng", ruling, "—", "OPEN"]


def _note(tmp_path, name, text):
    p = tmp_path / "research" / name
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(text, encoding="utf-8")
    return f"research/{name}"


# ------------------------------------------------------------------------------------------------- CL-921 --

def test_cl921_plant_a_key_not_in_the_cluster_table_is_refused(tmp_path, monkeypatch, capsys):
    TOOL, led = _tool(tmp_path, monkeypatch, cluster=None)
    rc = TOOL.main(["claim", "F999-NOT-YET-A-CLUSTER", "--session", "s", "--file", "a.py"],
                   repo=str(tmp_path), ledger=led, queue_ids={"CL-914"})
    out = capsys.readouterr().out
    assert rc == 1 and "CL-921" in out and "not in the cluster table" in out, out
    assert FCL.load(led) == []


def test_cl921_twin_a_known_cluster_with_no_open_ruling_is_granted(tmp_path, monkeypatch, capsys):
    TOOL, led = _tool(tmp_path, monkeypatch, cluster=_C("F1-KNOWN"))
    rc = TOOL.main(["claim", "F1-KNOWN", "--session", "s", "--file", "a.py"],
                   repo=str(tmp_path), ledger=led, queue_ids=set())
    out = capsys.readouterr().out
    assert rc == 0 and "CLAIMED s/F1-KNOWN" in out, out


def test_cl921_the_override_still_admits_an_unknown_key_and_says_so_on_the_row(tmp_path, monkeypatch, capsys):
    TOOL, led = _tool(tmp_path, monkeypatch, cluster=None)
    rc = TOOL.main(["claim", "F999-NOT-YET-A-CLUSTER", "--session", "s", "--file", "a.py", "--no-ruling-check"],
                   repo=str(tmp_path), ledger=led, queue_ids=set())
    assert rc == 0, capsys.readouterr().out
    assert FCL.load(led)[-1]["ruling_check"] == "overridden"


# ------------------------------------------------------------------------------------------------- CL-930 --

def test_cl930_plant_a_release_is_read_by_its_waiters(tmp_path):
    led = str(tmp_path / "c.jsonl")
    assert FCL.claim(led, "A", "CA", ["x.py"], on="d").verb == "claim"
    assert FCL.claim(led, "B", "CB", ["x.py"], on="d").verb == "wait"
    FCL.release(led, "A", "CA", on="d", notices_live="")
    st = FCL.fold(FCL.load(led))
    assert st.waiting[("B", "CB")]["holders"] == []          # the board names no holder that holds nothing


def test_cl930_twin_a_wait_on_a_holder_still_holding_names_it(tmp_path):
    led = str(tmp_path / "c.jsonl")
    FCL.claim(led, "A", "CA", ["x.py"], on="d")
    FCL.claim(led, "B", "CB", ["x.py"], on="d")
    assert FCL.fold(FCL.load(led)).waiting[("B", "CB")]["holders"] == [["A", "CA"]]


def test_cl930_plant_an_ordinary_wait_reserves_its_units_against_a_newer_claimant(tmp_path):
    led = str(tmp_path / "c.jsonl")
    FCL.claim(led, "A", "CA", ["x.py"], on="d")
    assert FCL.claim(led, "B", "CB", ["x.py", "y.py"], on="d").verb == "wait"
    d = FCL.claim(led, "C", "CC", ["y.py"], on="d")           # y.py is free, but B queued for it first
    assert d.verb == "wait" and ["B", "CB"] in d.holders, d
    assert "CL-930" in d.reason


def test_cl930_twin_a_newer_claimant_on_other_units_passes_the_wait(tmp_path):
    led = str(tmp_path / "c.jsonl")
    FCL.claim(led, "A", "CA", ["x.py"], on="d")
    FCL.claim(led, "B", "CB", ["x.py", "y.py"], on="d")
    assert FCL.claim(led, "C", "CC", ["z.py"], on="d").verb == "claim"


def test_cl930_the_reserving_waiter_is_granted_first_once_its_holder_releases(tmp_path):
    led = str(tmp_path / "c.jsonl")
    FCL.claim(led, "A", "CA", ["x.py"], on="d")
    FCL.claim(led, "B", "CB", ["x.py", "y.py"], on="d")
    FCL.claim(led, "C", "CC", ["y.py"], on="d")
    FCL.release(led, "A", "CA", on="d", notices_live="")
    assert FCL.claim(led, "C", "CC", ["y.py"], on="d").verb == "wait"     # C queued after B
    assert FCL.claim(led, "B", "CB", ["x.py", "y.py"], on="d").verb == "claim"


def test_cl930_plant_an_override_typed_on_a_wait_is_carried_to_its_reclaim(tmp_path, monkeypatch, capsys):
    TOOL, led = _tool(tmp_path, monkeypatch, cluster=_C("F2-HELD", rows=("5",)),
                      blocked={"F2-HELD": ["CL-5"]}, cells={"CL-5": _cells("CL-5", "**[GOVERNANCE]** x")})
    FCL.claim(led, "P", "F9-PEER", ["a.py"], on="d")
    rc = TOOL.main(["claim", "F2-HELD", "--session", "s", "--file", "a.py", "--no-ruling-check"],
                   repo=str(tmp_path), ledger=led, queue_ids={"CL-5"})
    assert rc == 2, capsys.readouterr().out
    assert FCL.load(led)[-1]["verb"] == "wait" and FCL.load(led)[-1]["ruling_check"] == "overridden"
    FCL.release(led, "P", "F9-PEER", on="d", notices_live="")
    rc = TOOL.main(["claim", "F2-HELD", "--session", "s", "--file", "a.py"],
                   repo=str(tmp_path), ledger=led, queue_ids={"CL-5"})
    out = capsys.readouterr().out
    assert rc == 0 and "carried" in out, out
    assert FCL.load(led)[-1]["ruling_check"] == "overridden"


def test_cl930_twin_with_no_override_on_the_wait_the_reclaim_meets_the_check(tmp_path, monkeypatch, capsys):
    TOOL, led = _tool(tmp_path, monkeypatch, cluster=_C("F2-HELD", rows=("5",)),
                      blocked={"F2-HELD": ["CL-5"]}, cells={"CL-5": _cells("CL-5", "**[GOVERNANCE]** x")})
    rc = TOOL.main(["claim", "F2-HELD", "--session", "s", "--file", "a.py"],
                   repo=str(tmp_path), ledger=led, queue_ids={"CL-5"})
    out = capsys.readouterr().out
    assert rc == 1 and "ruling-blocked by CL-5" in out, out


# ------------------------------------------------------------------------------------------------- CL-947 --

READY = lambda n: (True, [])                                   # noqa: E731
NOT_READY = lambda n: (False, ["O1: step 3 after the pre-registration"])   # noqa: E731


def _prov_world(tmp_path, monkeypatch, fault="**[GOVERNANCE]** a register reader", ready=READY,
                key="F2-HELD", note_text="Four steps for CL-5.\n"):
    cells = {"CL-5": _cells("CL-5", fault)}
    TOOL, led = _tool(tmp_path, monkeypatch, cluster=_C(key, rows=("5",)), blocked={key: ["CL-5"]},
                      cells=cells, open_rows=["CL-5"])
    monkeypatch.setattr(PB, "readiness_of", lambda repo, rev="HEAD": ready)
    note = _note(tmp_path, "R-CL5-four-step.md", note_text)
    return TOOL, led, note


def test_cl947_plant_a_ready_note_admits_a_provisional_build_and_the_row_records_it(tmp_path, monkeypatch, capsys):
    TOOL, led, note = _prov_world(tmp_path, monkeypatch)
    rc = TOOL.main(["claim", "F2-HELD", "--session", "s", "--file", "a.py", "--provisional", note],
                   repo=str(tmp_path), ledger=led, queue_ids={"CL-5"})
    out = capsys.readouterr().out
    assert rc == 0 and "PROVISIONAL BUILD" in out, out
    row = FCL.load(led)[-1]
    assert row["verb"] == "claim" and row["provisional"]["rows"] == ["CL-5"]
    assert row["provisional"]["notes"] == [note] and row["provisional"]["ruling"] == "0766b79b"


def test_cl947_twin_without_provisional_a_ruling_held_cluster_is_still_refused(tmp_path, monkeypatch, capsys):
    TOOL, led, _note_ = _prov_world(tmp_path, monkeypatch)
    rc = TOOL.main(["claim", "F2-HELD", "--session", "s", "--file", "a.py"],
                   repo=str(tmp_path), ledger=led, queue_ids={"CL-5"})
    out = capsys.readouterr().out
    assert rc == 1 and "--provisional" in out, out
    assert FCL.load(led) == []


@pytest.mark.parametrize("fault,key,why", [
    ("**[COMPLIANCE]** the Sharia screen reads a stale ratio", "F2-HELD", "Sharia"),
    ("**[LIVE]** the venue order path has no kill switch", "F2-HELD", "live orders or money"),
    ("**[GOVERNANCE]** the position sizing of the swing book", "F2-HELD", "live orders or money"),
    ("**[GOVERNANCE]** an architecture default nobody ratified", "F203-ARCH-RATIFICATIONS-UNRULED", "F203"),
])
def test_cl947_the_three_kinds_he_kept_are_refused_however_ready(tmp_path, monkeypatch, capsys, fault, key, why):
    TOOL, led, note = _prov_world(tmp_path, monkeypatch, fault=fault, key=key)
    rc = TOOL.main(["claim", key, "--session", "s", "--file", "a.py", "--provisional", note],
                   repo=str(tmp_path), ledger=led, queue_ids={"CL-5"})
    out = capsys.readouterr().out
    assert rc == 1 and "three kinds Hussain kept" in out and why in out, out
    assert FCL.load(led) == []


def test_cl947_a_not_ready_note_is_refused(tmp_path, monkeypatch, capsys):
    TOOL, led, note = _prov_world(tmp_path, monkeypatch, ready=NOT_READY)
    rc = TOOL.main(["claim", "F2-HELD", "--session", "s", "--file", "a.py", "--provisional", note],
                   repo=str(tmp_path), ledger=led, queue_ids={"CL-5"})
    out = capsys.readouterr().out
    assert rc == 1 and "NOT READY" in out, out


def test_cl947_a_note_that_does_not_cite_the_blocking_row_is_refused(tmp_path, monkeypatch, capsys):
    TOOL, led, note = _prov_world(tmp_path, monkeypatch, note_text="Four steps for CL-55 and CL-500.\n")
    rc = TOOL.main(["claim", "F2-HELD", "--session", "s", "--file", "a.py", "--provisional", note],
                   repo=str(tmp_path), ledger=led, queue_ids={"CL-5"})
    out = capsys.readouterr().out
    assert rc == 1 and "CL-5: no offered note cites it" in out, out


def test_cl947_an_unreadable_row_keeps_the_cluster():
    assert PB.kept_kinds("F2-X", {"CL-5": None})


def test_cl947_plant_the_dispatcher_hands_an_admitted_cluster_for_a_provisional_build():
    from adaptive_apex.governance import dispatcher as D
    batch = D.Batch(batch_id="B-T", on="2026-11-20", by="t", quote="yes", clusters=("F2-HELD",))
    p = D.pick_next(batch, [], blocked={"F2-HELD": ["CL-5"]}, finished=(), held={}, known={"F2-HELD"},
                    researched={"F2-HELD": ["research/R-CL5.md"]}, provisional={"F2-HELD": "research/R-CL5.md"})
    assert p.cluster == "F2-HELD" and p.provisional and not p.research_only, p
    assert "PROVISIONAL BUILD" in p.why and "0766b79b" in p.why


def test_cl947_twin_the_dispatcher_still_skips_a_researched_cluster_not_admitted():
    from adaptive_apex.governance import dispatcher as D
    batch = D.Batch(batch_id="B-T", on="2026-11-20", by="t", quote="yes", clusters=("F2-HELD",))
    p = D.pick_next(batch, [], blocked={"F2-HELD": ["CL-5"]}, finished=(), held={}, known={"F2-HELD"},
                    researched={"F2-HELD": ["research/R-CL5.md"]}, provisional={})
    assert p.cluster is None
    assert any(k == "F2-HELD" and D.RESEARCHED in w for k, w in p.skipped)


def test_cl947_the_dispatcher_holds_a_provisional_build_behind_an_alone_build():
    from adaptive_apex.governance import dispatcher as D
    batch = D.Batch(batch_id="B-T", on="2026-11-20", by="t", quote="yes", clusters=("F2-HELD",))
    p = D.pick_next(batch, [], blocked={"F2-HELD": ["CL-5"]}, finished=(), held={}, known={"F2-HELD"},
                    alone={"F21-X"}, building={"F21-X"},
                    researched={"F2-HELD": ["research/R-CL5.md"]}, provisional={"F2-HELD": "research/R-CL5.md"})
    assert p.cluster == "F2-HELD" and p.research_only and p.hold == "order", p


def test_cl947_the_kept_kinds_read_the_live_directive_words():
    """The pins of the reading: the words the directive names keep a row; an ordinary governance row does not."""
    assert PB.kept_kinds("F1", {"CL-1": _cells("CL-1", "**[GOVERNANCE]** the claims board reads stale")}) == []
    for w in ("Sharia", "G1-CERT", "kill switch", "venue execution", "sizing", "live orders"):
        assert PB.kept_kinds("F1", {"CL-1": _cells("CL-1", f"**[GOVERNANCE]** touches {w}")}), w
