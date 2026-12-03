"""F272 / CL-1043 — a build resting on a SELF-RESOLVED ruling reading (R-CLn-k) must stand on a READY four-step note,
whatever the row's Needs-a-ruling cell says, and the note is read again at the close.
Research: research/R-CL1043-four-step-enforcement.md.

Two paths, each with a PLANT (the fault: it fails on the code as it stood at 076131f6) and a TWIN (the same path,
healthy, passing before and after):
  P1  the claim: `fold_claim --provisional NOTE` on a cluster no ruling holds was ignored without a word, so a NOT
      READY note was granted an ordinary claim;
  P2  the close: check A passed an addendum declaring a self-resolved reading whose note is NOT READY, and a note
      READY at the provisional claim that fell NOT READY before the close (CL-914);
  T   a build on a ruling HUSSAIN gave ("R-CLn-k RULED by Hussain") owes no note: it passes.
Every world is planted; the readers are replaced at their module seams, none reads the live estate.
"""
from __future__ import annotations

from types import SimpleNamespace

from adaptive_apex.governance import assignments as AS
from adaptive_apex.governance import fold_claims as FCL
from adaptive_apex.governance import handoff_check as HC
from adaptive_apex.governance import provisional_build as PB

KEY = "F99-PLANTED"
NOTE = "research/R-CL901-planted.md"


# ------------------------------------------------------------------------------------------- P1: the claim --

def _tool(tmp_path, monkeypatch, ready, open_rows=("CL-901",)):
    from tools import fold_claim as TOOL
    from tools import fold_clusters as FC
    from adaptive_apex.governance import session_binding as SB
    from adaptive_apex.governance import sanction_ladder as LAD
    monkeypatch.setattr(SB, "route_refusal", lambda *a, **k: None)
    monkeypatch.setattr(LAD, "live_standing", lambda *a, **k: None)
    monkeypatch.setattr(TOOL, "_cluster", lambda key: SimpleNamespace(key=KEY, rows=("901",), alone=False))
    monkeypatch.setattr(TOOL, "_behind_note", lambda *a, **k: None)
    monkeypatch.setattr(TOOL.SC, "rev", lambda *a, **k: "f" * 40)
    monkeypatch.setattr(FC, "ruling_blocked", lambda q, live=None: {})         # no ruling holds the cluster
    cells = ["| **CL-901** ", "**[GOVERNANCE]** a planted fault", "w", "t", "e", "why", "eng", "no", "—", "OPEN"]
    monkeypatch.setattr(TOOL, "_row_cells", lambda ids: {i: list(cells) for i in ids}, raising=False)
    monkeypatch.setattr(TOOL, "_open_of", lambda c: list(open_rows), raising=False)
    monkeypatch.setattr(PB, "readiness_of", lambda repo, rev="HEAD": (lambda n: ready))
    p = tmp_path / NOTE
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text("# R-CL901-1, self-resolved\n\nCL-901: step 1 ...\n", encoding="utf-8")
    led = tmp_path / "claims.jsonl"
    led.write_text("", encoding="utf-8")
    return TOOL, str(led)


def test_p1_plant_a_not_ready_note_on_a_no_ruling_row_is_refused_at_the_claim(tmp_path, monkeypatch, capsys):
    TOOL, led = _tool(tmp_path, monkeypatch, (False, ["C1: results cite no pre-registration"]))
    rc = TOOL.main(["claim", KEY, "--session", "s", "--file", "a.py", "--provisional", NOTE],
                   repo=str(tmp_path), ledger=led, queue_ids=set())
    out = capsys.readouterr().out
    assert rc == 1 and "NOT READY" in out and "CL-1043" in out, out
    assert FCL.load(led) == []


def test_p1_twin_a_ready_note_is_admitted_and_the_claim_row_records_it(tmp_path, monkeypatch, capsys):
    TOOL, led = _tool(tmp_path, monkeypatch, (True, []))
    rc = TOOL.main(["claim", KEY, "--session", "s", "--file", "a.py", "--provisional", NOTE],
                   repo=str(tmp_path), ledger=led, queue_ids=set())
    out = capsys.readouterr().out
    assert rc == 0 and "CLAIMED s/" + KEY in out, out
    row = FCL.load(led)[-1]
    assert row["provisional"]["notes"] == [NOTE] and row["provisional"]["kind"] == "self-resolved"
    assert row["provisional"]["rows"] == ["CL-901"]


def test_p1_a_note_citing_no_open_row_of_the_cluster_is_refused(tmp_path, monkeypatch, capsys):
    TOOL, led = _tool(tmp_path, monkeypatch, (True, []), open_rows=("CL-902",))
    rc = TOOL.main(["claim", KEY, "--session", "s", "--file", "a.py", "--provisional", NOTE],
                   repo=str(tmp_path), ledger=led, queue_ids=set())
    out = capsys.readouterr().out
    assert rc == 1 and "cites no open row" in out, out


def test_p1_an_ordinary_claim_is_granted_and_told_the_route(tmp_path, monkeypatch, capsys):
    TOOL, led = _tool(tmp_path, monkeypatch, (True, []))
    rc = TOOL.main(["claim", KEY, "--session", "s", "--file", "a.py"], repo=str(tmp_path), ledger=led,
                   queue_ids=set())
    out = capsys.readouterr().out
    assert rc == 0 and "--provisional" in out and "CL-1043" in out, out
    assert "provisional" not in FCL.load(led)[-1]


# ------------------------------------------------------------------------------------------- P2: the close --

def _close(tmp_path, monkeypatch, *, rulings, ready, claim_notes=(), date="2026-12-03", note_text=None,
           provisionals="none"):
    AS.hand(KEY, "s1", by="a", on="2026-12-01", rows=["CL-901"], root=tmp_path)
    AS.record_handoff(KEY, "s1", on="2026-12-03", by="a",
                      sections={s: (provisionals if s == "provisionals" else f"see {NOTE}" if s == "rulings"
                                    else "none") for s in AS.SECTIONS}, root=tmp_path)
    led = (f"## Addendum 9001 — {KEY} ({date})\n\nbuilt in a1b2c3d, note {NOTE}.\n\n**LEFTOVERS:**\n"
           f"- CL-901: FAULT\n\nRULINGS: {rulings}\n\nFILES: none.\n")
    text = note_text if note_text is not None else "# R-CL901-1\n\nCL-901, step 1\n"
    monkeypatch.setattr(HC, "_note_text", lambda repo, n: text if n == NOTE else None, raising=False)
    monkeypatch.setattr(HC, "_note_ready", lambda repo, n: ready, raising=False)
    monkeypatch.setattr(HC, "_claim_provisional_notes", lambda *a, **k: list(claim_notes), raising=False)
    from adaptive_apex.governance import ask_readiness as AR
    monkeypatch.setattr(AR, "check", lambda root, n, rev="HEAD": AR.Verdict(note=n, ready=ready[0],
                                                                             findings=list(ready[1])))
    return HC.verify(KEY, state=AS.load(tmp_path), clusters={KEY: SimpleNamespace(key=KEY, rows=("901",),
                                                                                   files=("adaptive_apex/x.py",))},
                     open_rows=set(), ledger=led, handoff_rows=AS.handoffs(tmp_path),
                     known_cl=lambda i: i == "CL-901", is_commit_f=lambda t: t == "a1b2c3d",
                     is_ancestor_f=lambda t: True, at_head_f=lambda fs: (True, []),
                     tests_f=lambda ts: (True, "x"), select_f=lambda f, extra=(): ["tests/test_x.py"], head="h",
                     exists_f=lambda t: True)


NOT_READY = (False, ["C1: results fce3c8e1 cite no pre-registration"])


def test_p2_plant_a_declared_self_resolved_reading_on_a_not_ready_note_fails_check_a(tmp_path, monkeypatch):
    v = _close(tmp_path, monkeypatch, rulings="R-CL901-1 PROVISIONAL, self-resolved, to amos-assistant.",
               ready=NOT_READY)
    ok, why = v["checks"]["A"]
    assert not ok and "R-CL901-1" in why and "NOT READY" in why, why
    assert not v["passed"]


def test_p2_plant_a_claim_note_that_decayed_before_the_close_fails_check_a(tmp_path, monkeypatch):
    v = _close(tmp_path, monkeypatch, rulings="none yet; none needed.", ready=NOT_READY, claim_notes=[NOTE])
    ok, why = v["checks"]["A"]
    assert not ok and "NOT READY now" in why, why


def test_p2_plant_a_self_resolved_reading_no_cited_note_carries_fails(tmp_path, monkeypatch):
    v = _close(tmp_path, monkeypatch, rulings="R-CL901-2 PROVISIONAL, self-resolved.", ready=(True, []))
    ok, why = v["checks"]["A"]
    assert not ok and "R-CL901-2" in why and "no note the build cites carries it" in why, why


def test_p2_plant_the_hand_off_provisionals_section_is_read_too(tmp_path, monkeypatch):
    v = _close(tmp_path, monkeypatch, rulings="none yet.", ready=NOT_READY,
               provisionals="R-CL901-1, built as recommended, awaiting his confirm")
    assert not v["checks"]["A"][0], v["checks"]["A"]


def test_p2_twin_a_ready_note_passes_and_says_what_it_read(tmp_path, monkeypatch):
    v = _close(tmp_path, monkeypatch, rulings="R-CL901-1 PROVISIONAL, self-resolved, to amos-assistant.",
               ready=(True, []), claim_notes=[NOTE])
    ok, why = v["checks"]["A"]
    assert ok and "READY now" in why, why
    assert v["passed"], v["missing"]


def test_t_twin_a_ruling_hussain_gave_owes_no_note(tmp_path, monkeypatch):
    v = _close(tmp_path, monkeypatch, rulings="R-CL901-1 RULED by Hussain in addendum 1542, \"yes\".",
               ready=NOT_READY)
    assert v["checks"]["A"][0], v["checks"]["A"]
    assert v["passed"], v["missing"]


def test_a_closed_hands_re_verify_does_not_reapply_it(tmp_path, monkeypatch):
    AS.hand(KEY, "s1", by="a", on="2026-12-01", rows=["CL-901"], root=tmp_path)
    AS.close(KEY, by="a", on="2026-12-02", verdict={"passed": False}, why="planted: closed before", root=tmp_path)
    monkeypatch.setattr(AS, "hand", lambda *a, **k: None)          # _close re-hands; the hand stays CLOSED
    v = _close(tmp_path, monkeypatch, rulings="R-CL901-1 PROVISIONAL, self-resolved.", ready=NOT_READY)
    assert AS.current(KEY, tmp_path).state == "CLOSED"
    assert v["checks"]["A"][0], v["checks"]["A"]


def test_an_unreadable_claims_ledger_fails_closed(tmp_path, monkeypatch):
    def boom(*a, **k):
        raise OSError("claims ledger locked")
    AS.hand(KEY, "s1", by="a", on="2026-12-03", rows=["CL-901"], root=tmp_path)
    monkeypatch.setattr(HC, "_claim_provisional_notes", boom, raising=False)
    r = HC.provisional_readiness((9001, "2026-12-03", "RULINGS: none.\n"), [], KEY, "s1", "2026-12-03",
                                 repo=tmp_path)
    assert r is not None and r[0] is False and "could not be read" in r[1], r


# ------------------------------------------------------------------------------------------ the pure core --

def test_self_resolved_ids_reads_the_sittings_own_provisional_reading():
    text = ("## Addendum 1 — X (2026-12-03)\n\nRULINGS: PROVISIONAL R-CL989-2; asks R-CL989-1 keep/drop, his. "
            "R-CL1015-1 RULED by Hussain. ~~R-CL5-1 PROVISIONAL~~\n\nFILES: none.\n")
    assert PB.self_resolved_ids(text) == ["R-CL989-2"]
    assert PB.self_resolved_ids("", "R-F256-1 self-resolved") == ["R-F256-1"]
