"""CL-242 — the rulings sitting dropped rulings the record said were owed (F25's fold, 2026-10-14).

Three ways a ruling stated owed reached no queue, each reproduced here with a twin that must stay silent:
(1) a dated note's own RULINGS paragraph was never read — only the block's first; (2) a note FILED "under
addendum N" retired every raise N still owed, whatever it ruled (addendum 665 is the sitting's home); (3) a
decision stated owed only in an addendum's PROSE (665: the 25 bps floor "is owed a ruling"; 686: "the floor's
own ruling stays owed") was on no RULINGS line at all. (1) and (2) are fixed in the queue. (3) is never put in
his queue — a prose reading is too imprecise for it — and is listed for a SESSION by `prose_audit`, beside
`closed_row_audit` for fault rows folded while their ruling cell still reads owed.
research/R-CL242-sitting-reach.md is the reasoning; scripts/mc_cl242_sitting_reach.py is the gate.
"""
from __future__ import annotations

import os
import re

from adaptive_apex.alerts import rulings as RL
from adaptive_apex.alerts import rules as AR

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

FIRST = "## Addendum 600 — a fold (2026-10-10)\n\nBody.\n\nRULINGS: none taken. ONE RAISED for Hussain: whether X.\n\n"


def _repo(tmp_path, body: str):
    (tmp_path / "MILESTONE_LEDGER.md").write_text("# ledger\n\n" + body, encoding="utf-8")
    return str(tmp_path)


def _ids(tmp_path, body: str):
    return sorted(i.id for i in RL._ledger_items(_repo(tmp_path, body), vault=str(tmp_path)))


def test_a_raise_in_a_dated_notes_own_rulings_paragraph_reaches_the_queue(tmp_path):
    note = "*Dated note 2026-10-11, under addendum 600.* More work.\n\nRULINGS: ONE RAISED for Hussain: whether Y.\n\n"
    assert _ids(tmp_path, FIRST + note) == ["ADD-600", "ADD-600.r2"]
    quiet = "*Dated note 2026-10-11, under addendum 600.* More work.\n\nRULINGS: none taken and none raised.\n\n"
    assert _ids(tmp_path, FIRST + quiet) == ["ADD-600"]


def test_a_note_filed_under_an_addendum_does_not_retire_its_raises(tmp_path):
    later = ("## Addendum 601 — the sitting (2026-10-12)\n\nBody.\n\nRULINGS: none raised.\n\n"
             "*Dated note 2026-10-12, under addendum 600 (the rulings sitting) — CL-9 RULED.* Hussain, verbatim: "
             "*\"yes\"*, ratified.\n\n")
    assert _ids(tmp_path, FIRST + later) == ["ADD-600"]
    disposed = later + "*Dated note 2026-10-12 (F25) — ADD-600 RULED: \"yes\", line 9.*\n\n"
    assert _ids(tmp_path, FIRST + disposed) == []


def test_a_note_restating_its_own_addendums_raises_is_not_asked_twice(tmp_path):
    restate = ("*Dated note 2026-10-11, under addendum 600.* Suite run.\n\n"
               "RULINGS: none taken by this note; addendum 600's raised item stands.\n\n")
    assert _ids(tmp_path, FIRST + restate) == ["ADD-600"]
    new = ("*Dated note 2026-10-11, under addendum 600.* Suite run.\n\n"
           "RULINGS: none taken by this note; ONE RAISED for Hussain: whether Z.\n\n")
    assert _ids(tmp_path, FIRST + new) == ["ADD-600", "ADD-600.r2"]


def test_a_note_item_is_retired_by_its_own_id_and_by_a_bare_disposition_written_after_it(tmp_path):
    note = "*Dated note 2026-10-11, under addendum 600.* Work.\n\nRULINGS: ONE RAISED for Hussain: whether Y.\n\n"
    own = "*Dated note 2026-10-13 (F25) — ADD-600.r2 RULED: \"no\", line 12.*\n\n"
    assert _ids(tmp_path, FIRST + note + own) == ["ADD-600"]
    bare_after = "*Dated note 2026-10-13 (F25) — ADD-600 RULED: \"yes to both\", line 12.*\n\n"
    assert _ids(tmp_path, FIRST + note + bare_after) == []
    # a bare disposition written BEFORE the note cannot have settled what the note raised later
    bare_before = FIRST.replace("ONE RAISED for Hussain: whether X.", "none raised.") \
        + "*Dated note 2026-10-10 (F25) — ADD-600 RULED: \"yes\", line 5.*\n\n" + note
    assert _ids(tmp_path, bare_before) == ["ADD-600.r2"]


def test_a_decision_owed_only_in_prose_is_listed_for_a_session_and_never_queued(tmp_path):
    body = ("## Addendum 610 — x (2026-10-11)\n\nThe floor (config/system.yaml) is owed a ruling.\n\n"
            "RULINGS: none taken and none raised.\n\n")
    repo = _repo(tmp_path, body)
    audit = RL.prose_audit(repo, vault=str(tmp_path))
    assert [a["kind"] for a in audit] == ["OWED"] and audit[0]["id"].startswith("ADD-610.p")
    assert RL._ledger_items(repo, vault=str(tmp_path)) == []
    pid = audit[0]["id"]
    _repo(tmp_path, body + f"*Dated note 2026-10-14 (F25) — {pid} RULED: \"kept\", line 4.*\n\n")
    assert RL.prose_audit(repo, vault=str(tmp_path)) == []


def test_prose_that_does_not_state_an_owed_decision_is_not_listed():
    for s in ("No blank bracket was encountered.",
              "No ruling is owed here.",
              "The floor was RULED by Hussain on 2026-10-14 and is no longer owed a ruling.",
              "R-X is self-resolved provisionally and still owed his confirm.",
              "The figures are owed by a dedicated session, not his to rule.",
              "He said \"the floor is owed a ruling\" in session.",
              "`owed a ruling` is the cue this module reads.",
              "the sitting put the item to him as a BLANK BRACKET needing his words."):
        assert RL.prose_sentence(s) == "", s
    for s in ("The floor is owed a ruling.", "L itself is a BLANK BRACKET and is not ruled",
              "the floor's own ruling stays owed (addendum 665).", "A tighter margin is Hussain's call.",
              "Blocked on: Hussain's ruling on the proposal."):
        assert RL.prose_sentence(s) == "OWED", s
    assert RL.prose_sentence("Owed when a lower L is first set: which applies.") == "CONDITIONAL"


def test_a_closed_fault_row_whose_ruling_cell_still_reads_owed_is_listed(tmp_path):
    head = ("| ID | Fault | Where | What | Evidence | Why | Owner | Needs a ruling | Register row | Status |\n"
            "|---|---|---|---|---|---|---|---|---|---|\n")
    rows = ("| **CL-7** | a fault | f.py | x | y | z | Hussain | YES — the exit design | L19 | FOLDED 2026-10-09 |\n"
            "| **CL-8** | a fault | f.py | x | y | z | Hussain | YES — the level | L20 | OPEN |\n"
            "| **CL-9** | a fault | f.py | x | y | z | Hussain | YES — the cap *Dated note 2026-10-10:* RULED by "
            "Hussain (\"yes\") | L21 | FOLDED 2026-10-10 |\n"
            "| **CL-10** | a fault | f.py | x | y | z | eng | no | L22 | FIXED 2026-10-10 |\n")
    os.makedirs(tmp_path / "05-build")
    (tmp_path / "05-build" / "open-items.md").write_text(head + rows, encoding="utf-8")
    assert [r["id"] for r in RL.closed_row_audit(str(tmp_path))] == ["CL-7"]


def test_the_newest_block_alerts_on_a_raise_in_a_later_note_under_its_own_key(tmp_path):
    note = "*Dated note 2026-10-11, under addendum 600.* Work.\n\nRULINGS: ONE RAISED for Hussain: whether Y.\n\n"
    cands, errs = AR.ruling_raised(_repo(tmp_path, FIRST + note))
    assert errs == [] and [c.key for c in cands] == ["addendum:600:rulings", "addendum:600:rulings:r2"]
    quiet = FIRST.replace("ONE RAISED for Hussain: whether X.", "none raised.")
    cands, _ = AR.ruling_raised(_repo(tmp_path, quiet + note))
    assert [c.key for c in cands] == ["addendum:600:rulings:r2"]


def test_the_retirement_prefilter_is_the_same_search_as_the_whole_ledger():
    """`_retired_by_note` searches only lines holding the number: each pattern is line-local and names
    it, so the answer must equal the full-ledger search for every addendum 500 on (measured 2026-10-14)."""
    text = open(os.path.join(REPO, "MILESTONE_LEDGER.md"), encoding="utf-8", errors="replace").read()
    nums = sorted({int(n) for n in re.findall(r"^## Addendum (\d+)", text, re.M) if int(n) >= RL.LEDGER_FROM})

    def full(n):
        return bool(re.search(rf"\bnote\b[^\n]{{0,200}}(?<!\bunder )\baddendum {n}\b[^\n]{{0,600}}\b(RESOLVED|ratif\w*|confirm\w*|taken)\b", text, re.I)
                    or re.search(rf"\bnote\b[^\n]{{0,60}}\b(RATIFICATION|RESOLUTION)\b[^\n]{{0,60}}\baddendum {n}\b", text, re.I)
                    or re.search(rf"\bof {n}\b[^\n]{{0,80}}\b(carried as resolved|resolved|ratified)\b", text, re.I))
    assert [n for n in nums if RL._retired_by_note(text, n) != full(n)] == []


def test_the_live_record_carries_cl242s_own_instances():
    """On the real ledger: the two sentences CL-242 names are read as OWED by the prose grammar, and 665's
    first RULINGS paragraph is back in the queue now that a note filed under it no longer retires it."""
    text = open(os.path.join(REPO, "MILESTONE_LEDGER.md"), encoding="utf-8", errors="replace").read()
    parts = re.split(r"^## Addendum (\d+)", text, flags=re.M)
    block = {int(parts[i]): parts[i + 1] for i in range(len(parts) - 2, 0, -2)}   # first block of a number wins
    s665 = [s for s in RL._body_prose(block[665]) if "min_net_edge_bps" in s and "owed a ruling" in s]
    s686 = [s for s in RL._body_prose(block[686]) if "floor's own ruling stays owed" in s]
    assert s665 and RL.prose_sentence(s665[0]) == "OWED"
    assert s686 and RL.prose_sentence(s686[0]) == "OWED"
    assert "ADD-665" in {i.id for i in RL._ledger_items(REPO)}
