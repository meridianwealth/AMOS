"""CL-313 (F35): a ruling recorded as a dated NOTE is read in one structured shape; a ruling
that names NO owner is listed until a dated note anchors it; the door's draft for it is
refused until a session fills the owner; and the writer commits a cell HEAD lacks even
when the working copy already carries it (the third defect, found by running the writer).

Pre-registered: artifacts/mc_cl313_ruling_anchor/preregistration.md. The gate is
scripts/mc_cl313_ruling_anchor.py; these are its unit-level plants and twins.
"""
from __future__ import annotations

import subprocess

import pytest

from adaptive_apex.governance import git_env
from adaptive_apex.governance import ruling_record as RR

# ----------------------------------------------------------------- fixtures: notes in the live shapes
WHOLE = ('*Dated note 2026-10-12 (rulings sitting): CL-167 RULED.* **Hussain, verbatim:** *"yes"*, '
         'in answer to: "Agree?" The register leaves git.\n')
WRAPPED = ('*Dated note, 2026-10-12 (rulings sitting): CL-11 RULED - the four implemented non-price families '
           'enter the hunt,\nscoped by mechanism and data.* Evidence: `x.py`. His answer, verbatim: *"yes"*.\n')
PARTIAL = ('*Dated note, 2026-10-09, same sitting: CL-39, sub-ruling 1 of 7 (RULED).* Put to Hussain: '
           '*"accept"*; his answer, verbatim: *"accept"*.\n')
BODY_PARTIAL = ('*Dated note 2026-10-12 (rulings sitting): CL-39, the top-gainers tick route (RULED: HOLD).* '
                'Question 4 of the seven put to Hussain, verbatim: *"hold"*.\n')
STILL_HIS = ('*Dated note, 2026-10-09, same sitting: CL-65 decision 1 (RATIFIED; L still OWED).* '
             'Hussain, verbatim: *"yes"*.\n')
UNATTRIBUTED = ('*Dated note 2026-10-15 (session prod-07) — CL-265 candidate CONFIRMED and CL-270 break-tested '
                '(asked by prod-35 for Hussain; nothing built).* The candidate holds: "F". Both rulings remain '
                "Hussain's.\n")
UNQUOTED = '*Dated note 2026-10-12 (rulings sitting): CL-168 RULED.* By Hussain, in session; no words kept.\n'
CONTEXT_ONLY = ('*Dated note 2026-10-09 (CL-196) — ADD-572 RULED: CL-02 at line 76287 ("one ruled by Hussain '
                'in session — CL-02").* The reader now sees it.\n')
SEMICOLON = ('*Dated note 2026-10-15 (session prod-f66) — R-F66b-1..5 RATIFIED; CL-262 found, logged and FIXED.* '
             'Hussain, verbatim: *"ratified"*.\n')
LIFTED = ('*Dated note, 2026-10-12 (rulings sitting): CL-30, `martingale_dca`\'s shape CONFIRMED as "stretch" '
          '(RULED); the\nprovisional flag set by the note above is lifted.* Hussain, verbatim: *"yes"*.\n')
PROVISIONAL = ('*Dated note, 2026-10-09, same sitting: CL-77, the declared-horizon threshold (RULED, provisional).* '
               'Hussain, verbatim: *"keep it"*.\n')


def _block(n, *notes, rulings="RULINGS: none asked; none self-resolved.\n"):
    return f"## Addendum {n} — x\n\nbody\n\n{rulings}\n" + "\n".join(notes) + "\n"


def _ids(block, n=665):
    return [(r.ids, r.partial) for r in RR.note_rulings(block, n)]


def test_a_whole_attributed_quoted_note_rules_its_row_with_the_notes_date():
    recs = RR.note_rulings(_block(665, WHOLE), 665)
    assert len(recs) == 1 and recs[0].ids == ["CL-167"] and not recs[0].partial
    assert recs[0].date == "2026-10-12" and recs[0].quote == "yes" and recs[0].source == "NOTE1"


def test_a_head_that_wraps_across_a_line_is_still_one_head():
    assert _ids(_block(665, WRAPPED)) == [(["CL-11"], False)]


@pytest.mark.parametrize("note", [PARTIAL, BODY_PARTIAL, PROVISIONAL])
def test_a_partial_note_is_read_partial_and_never_rules_the_row_whole(note):
    recs = RR.note_rulings(_block(665, note), 665)
    assert len(recs) == 1 and recs[0].partial
    assert RR.ruled_rows(_block(665, note)) == {}


@pytest.mark.parametrize("note,why", [(STILL_HIS, "remains his"), (UNATTRIBUTED, "not attributed"),
                                      (UNQUOTED, "no verbatim quote")])
def test_a_note_that_fails_a_clause_rules_nothing_and_names_the_clause(note, why):
    assert RR.note_rulings(_block(665, note), 665) == []
    misses = RR.note_ruling_misses(_block(665, note), 665)
    assert len(misses) == 1 and why in misses[0]["clause"]


def test_an_item_subject_rules_the_item_not_the_rows_it_cites():
    recs = RR.note_rulings(_block(676, CONTEXT_ONLY), 676)
    assert len(recs) == 1 and recs[0].ids == [] and recs[0].item == "ADD-572"
    assert "CL-02" not in RR.ruled_rows(_block(676, CONTEXT_ONLY))


def test_a_row_in_a_clause_without_the_ruled_word_is_not_ruled():
    recs = RR.note_rulings(_block(707, SEMICOLON), 707)
    assert len(recs) == 1 and recs[0].ids == []


def test_lifting_a_provisional_flag_is_a_whole_ruling():
    assert _ids(_block(665, LIFTED)) == [(["CL-30"], False)]


def test_ids_match_exactly_in_a_note_head():
    note = WHOLE.replace("CL-167", "CL-279")
    assert RR.ruled_rows(_block(665, note)).keys() == {"CL-279"}
    assert "CL-27" not in RR.ruled_rows(_block(665, note))


def test_ledger_rules_reads_a_note_by_its_addendum_and_the_newest_wins():
    text = _block(665, WHOLE) + _block(700, WHOLE.replace("2026-10-12", "2026-10-14").replace('*"yes"*', '*"yes again"*'))
    hits = RR.ledger_rules(text, "CL-167", addendum=665)
    assert len(hits) == 1 and hits[0].date == "2026-10-12" and hits[0].source == "NOTE1"
    assert RR.ruled_rows(text)["CL-167"].addendum == 700


# ----------------------------------------------------------------- anchors
def _add(n, seg, quote='*"yes"*', notes=""):
    return (f"## Addendum {n} — x\n\n**Ruled (Hussain, verbatim):** {quote}\n\n"
            f"RULINGS: {seg}; none asked; none self-resolved.\n\n{notes}")


CN = {16: "F16-PAPER", 66: "F66-X"}


@pytest.mark.parametrize("seg,klass,targets", [
    ("one ruled by Hussain 2026-10-16, verbatim above (CL-279)", RR.ANCHOR_ROW, ["CL-279"]),
    ("one ruled by Hussain (R-CL48-1 as the design)", RR.ANCHOR_RULING_ROW, ["CL-48"]),
    ("R-F16-1 and R-F16-2 RATIFIED by Hussain 2026-10-07", RR.ANCHOR_RULING_CLUSTER, ["F16-PAPER"]),
    ("R-F66b-1..4 RATIFIED by Hussain 2026-10-15", RR.ANCHOR_RULING_CLUSTER, ["F66-X"]),
    ("`G09`'s route RULED BY HUSSAIN", RR.ANCHOR_REGISTER, ["G09"]),
    ("one ruled by Hussain (ADD-672.L26.a)", RR.ANCHOR_ITEM, ["ADD-672.L26.a"]),
    ("one ruled by Hussain in session — R-ECON-2's text", RR.ANCHOR_UNRESOLVED, ["R-ECON-2"]),
    ("four ruled by Hussain 2026-10-15, verbatim above (release model)", RR.ANCHOR_UNANCHORED, []),
])
def test_classify_anchor(seg, klass, targets):
    assert RR.classify_anchor(seg, CN) == (klass, targets)


def test_unanchored_lists_exactly_the_ownerless_and_a_note_anchors_only_its_own_id():
    text = (_add(9001, "one ruled by Hussain (CL-279)")
            + _add(9002, "four ruled by Hussain 2026-10-15, verbatim above (release model)")
            + _add(9003, "one ruled by Hussain in session — R-ECON-2's text")
            + _add(9004, "two ruled by Hussain 2026-10-15, verbatim above (the hand-off)"))
    assert [a.id for a in RR.unanchored(text, cluster_numbers=CN)] == ["ADD-9002", "ADD-9003", "ADD-9004"]
    text += "\n*Dated note 2026-10-19 (prod-07) — ADD-9002 ANCHORED TO CL-244 (ROW L73, addendum 783).*\n"
    text += "\n*Dated note 2026-10-19 (prod-07) — ADD-9004 BUILT (FIX_DRILL.md, addendum 733).*\n"
    assert [a.id for a in RR.unanchored(text, cluster_numbers=CN)] == ["ADD-9003"]
    assert RR.anchor_dispositions(text)["ADD-9002"].startswith("CL-244")
    # a note under another addendum that does NOT name this id disposes of nothing
    text += "\n*Dated note 2026-10-19 (prod-07) — ADD-9999 ANCHORED TO CL-1.*\n"
    assert [a.id for a in RR.unanchored(text, cluster_numbers=CN)] == ["ADD-9003"]


def test_a_second_rulings_paragraph_and_a_note_carry_their_own_anchor_ids():
    text = _add(9001, "one ruled by Hussain (CL-279)",
                notes="*Dated note 2026-10-10 (x):* more.\n\nRULINGS (this note): one ruled by Hussain in session"
                      " — R-ECON-2's text. None self-resolved.\n\n" + WHOLE.replace("2026-10-12", "2026-10-11"))
    ids = {a.id: a.klass for a in RR.anchors(text, cluster_numbers=CN)}
    assert ids["ADD-9001"] == RR.ANCHOR_ROW and ids["ADD-9001.r2"] == RR.ANCHOR_UNRESOLVED
    assert ids["ADD-9001.note2"] == RR.ANCHOR_ROW


# ----------------------------------------------------------------- the draft, refused by the door
def test_the_draft_is_refused_by_the_door_until_filled_and_conforms_once_filled():
    from adaptive_apex.governance import fault_intake as FI
    text = _add(9002, "four ruled by Hussain 2026-10-15, verbatim above (release model)")
    d = RR.draft_row(text, 9002, on="2026-10-19", by="t")
    assert "K09" == d["fault_class"] and "2026-10-19" in d["evidence"] and "yes" in d["evidence"]
    probs = FI.validate(FI.FaultDraft.from_dict(d), cluster_keys=["F22-HARNESS-HYGIENE"], proposals=[])
    codes = {p.code for p in probs if p.fatal}
    assert {"WHERE_NO_PATH", "CLUSTER_UNKNOWN"} <= codes
    d["where"] = "`adaptive_apex/governance/release.py` (absent)"
    d["owner_module"] = "adaptive_apex/governance/release.py"
    d["cluster"] = "F22-HARNESS-HYGIENE"
    probs = FI.validate(FI.FaultDraft.from_dict(d), cluster_keys=["F22-HARNESS-HYGIENE"], proposals=[])
    assert not [p for p in probs if p.fatal], [str(p) for p in probs]
    with pytest.raises(RR.RulingRefused):
        RR.draft_row(_add(9001, "one ruled by Hussain (CL-279)"), 9001, on="2026-10-19", by="t")


# ----------------------------------------------------------------- found by the first live run (2026-10-19)
def test_his_quoted_words_never_class_the_cell():
    """Addendum 718's quote says 'provisional rulings ... write it off': the cell's OWN words say RULED."""
    from adaptive_apex.alerts import rulings as RL
    cell = ('**YES** — whether provisionals enter the sitting *Dated note 2026-10-15 (Hussain, via a):* RULED '
            '(ledger addendum 718): "okay so provisional rulings since theyve gone through research, write it off".')
    assert RL.ruling_cell(cell)[0] == RL.RULED
    # the twin: the cell's own word still governs
    twin = cell.replace("RULED (ledger addendum 718)", "SELF-RESOLVED, provisional (ledger addendum 718)")
    assert RL.ruling_cell(twin)[0] == RL.PROVISIONAL
    still = cell.replace('write it off".', 'write it off"; links 2 and 4 still open.')
    assert RL.ruling_cell(still)[0] == RL.OWED


def test_assign_writes_the_ruled_event_the_nightly_reads(tmp_path):
    """CL-314 (addendum 792): `record_ruled` is the assistant's record that a row was ruled. The
    writer's hand-on must write it whether or not a session is named (the first form looked for a
    function named `ruled`, which does not exist, and wrote nothing — found 2026-10-19)."""
    A = pytest.importorskip("adaptive_apex.governance.assignments")
    if not hasattr(A, "record_ruled"):
        pytest.skip("the ruled event has not landed")
    root = tmp_path / "assign"
    a = RR.assign("CL-1", addendum=9001, by="t", on="2026-10-19", session=None, root=root, cluster="F-X")
    assert a.state == "UNASSIGNED"
    assert "1" in A.load_ruled(root) or "CL-1" in A.load_ruled(root)
    b = RR.assign("CL-2", addendum=9002, by="t", on="2026-10-19", session="prod-a", root=root, cluster="F-Y")
    assert b.state == "HANDED"
    assert any(k in A.load_ruled(root) for k in ("2", "CL-2"))


@pytest.mark.parametrize("cell,ok", [("**YES** — x", True), ("YES — the merge line", True), ("YES", True),
                                     ("**YES**", True), ("no", False), ("YESTERDAY", False),
                                     ("RULED 2026-10-16 by Hussain (...) - was: **YES** — x", False)])
def test_the_writer_accepts_the_leads_the_sitting_reads(cell, ok):
    assert RR._lead_ok(cell) is ok


# ----------------------------------------------------------------- the writer: HEAD lags the working copy
HEADER = ("| Id | Fault | Where | Today | Evidence | Why | Owner | Needs a ruling | Register | Status |\n"
          "|---|---|---|---|---|---|---|---|---|---|\n")


from adaptive_apex.governance.vault_path import vault_root  # noqa: E402

VAULT = str(vault_root())               # F100: the one resolver


def _real_register() -> str:
    """The live register at vault HEAD: the shape check needs the whole file (a toy table reads UNPARSEABLE)."""
    r = subprocess.run(["git", "-C", VAULT, "show", f"HEAD:{RR.OPEN_ITEMS_GIT}"], capture_output=True, env=git_env.scrubbed())
    if r.returncode != 0:
        pytest.skip("the vault is not mounted")
    return r.stdout.decode("utf-8")


def _owed_row(text: str) -> str:
    from adaptive_apex.alerts import rulings as RL
    for line in text.split("\n"):
        c = line.split(" | ")
        if line.startswith("| **CL-") and len(c) == 10 and c[9].strip(" |").upper().startswith("OPEN") \
                and RR._lead_ok(c[7]) and RL.ruling_cell(c[7])[0] == RL.OWED:
            return c[0].strip("| *")
    pytest.skip("no OPEN row reads OWED today")


def _vault(tmp_path):
    v = tmp_path / "vault"
    (v / "05-build").mkdir(parents=True)
    (v / RR.OPEN_ITEMS_REL).write_bytes(_real_register().encode("utf-8"))
    for args in (["init", "-q"], ["config", "user.name", "t"], ["config", "user.email", "t@t"],
                 ["config", "core.autocrlf", "false"], ["add", "-A"], ["commit", "-q", "-m", "fixture"]):
        subprocess.run(["git", "-C", str(v), *args], check=True, env=git_env.scrubbed())
    return v


def _repo(tmp_path, row):
    r = tmp_path / "repo"
    r.mkdir()
    (r / "MILESTONE_LEDGER.md").write_text(_add(9001, f"one ruled by Hussain 2026-10-17, verbatim above ({row})"),
                                           encoding="utf-8")
    return r


def test_a_cell_the_working_copy_carries_and_head_lacks_is_still_committed(tmp_path):
    v = _vault(tmp_path)
    wc = (v / RR.OPEN_ITEMS_REL).read_bytes().decode("utf-8")
    row = _owed_row(wc)
    r = _repo(tmp_path, row)
    # the working copy already carries the hand-written note (the live case of 2026-10-17)
    i, line = RR.find_row(wc, row)
    c = line.split(" | ")
    c[7] = c[7].rstrip() + ' *Dated note 2026-10-17 (Hussain, via a):* RULED (ledger addendum 9001): "yes".'
    lines = wc.split("\n"); lines[i] = " | ".join(c)
    (v / RR.OPEN_ITEMS_REL).write_bytes("\n".join(lines).encode("utf-8"))
    p = RR.plan(str(r), str(v), 9001, [row], on="2026-10-17", by="t")
    assert p.cells[row][0] == p.cells[row][1], "the working copy is unchanged by the plan"
    assert p.changed == [row], "HEAD lags, so the row counts as changed"
    sha = RR.commit(str(v), p, message="t\n", session="t")
    head = subprocess.run(["git", "-C", str(v), "show", f"{sha}:{RR.OPEN_ITEMS_GIT}"], capture_output=True,
                          check=True, env=git_env.scrubbed()).stdout.decode("utf-8")
    assert "RULED (ledger addendum 9001)" in head
    body = subprocess.run(["git", "-C", str(v), "log", "-1", "--format=%B"], capture_output=True, text=True, env=git_env.scrubbed()).stdout
    assert "Commit-Route: safe_commit" in body
    # the plant: `changed` from the working copy only reads nothing to commit
    p2 = RR.plan(str(r), str(v), 9001, [row], on="2026-10-17", by="t", _skip={"wc_only_changed"})
    assert p2.changed == []
