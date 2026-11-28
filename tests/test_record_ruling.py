"""CL-307 act 1: `tools/record_ruling.py` writes a ruling from the ledger, once.

The record is the ledger addendum's RULINGS line. These tests pin:
- the reading of that line;
- the cell the writer builds;
- the write, which touches only the named cells, through a private index;
- the hand-on to the F91 assignments ledger.

The end-to-end tests run on a throwaway git repo holding a copy of the real
register at vault HEAD. The real vault is never written. The gate is
`scripts/mc_cl307_ruling_record.py`.
"""
from __future__ import annotations

import os
import subprocess
from pathlib import Path

import pytest

from adaptive_apex.governance import git_env
from adaptive_apex.alerts import rulings as RL
from adaptive_apex.governance import ruling_record as RR

REPO = Path(__file__).resolve().parents[1]
from adaptive_apex.governance.vault_path import vault_root

VAULT = vault_root()                    # F100: the one resolver

BLOCK = (
    "## Addendum 99001 — fixture\n\n**Ruled (Hussain, verbatim):** *\"yes, do it\"*\n\n"
    "RULINGS: one ruled by Hussain 2026-10-17, verbatim above (CL-279: option (a); CL-27 is not it); "
    "none asked; none self-resolved.\nFILES: none.\n")


# ------------------------------------------------------------- reading the record
def test_split_top_keeps_a_semicolon_inside_parentheses():
    assert RR.split_top("one ruled (a; b); none asked") == ["one ruled (a; b)", " none asked"]


def test_the_ruled_segment_is_read_and_the_none_segments_are_not():
    segs = RR.ruled_segments(BLOCK)
    assert len(segs) == 1 and "CL-279" in segs[0]


def test_an_id_matches_exactly_never_as_a_prefix():
    seg = RR.ruled_segments(BLOCK)[0]
    assert RR.names_row(seg, "CL-279") and RR.names_row(seg, "CL-27")
    assert not RR.names_row(seg, "CL-2") and not RR.names_row(seg, "CL-2790")
    assert not RR.names_row("one ruled by Hussain (CL-2790)", "CL-279")


def test_a_ruling_id_of_the_row_counts_only_for_a_still_open_write():
    seg = "one ruled by Hussain 2026-10-16, verbatim above (R-CL48-1 as the design)"
    assert not RR.names_row(seg, "CL-48")
    assert RR.names_row(seg, "CL-48", ruling_ids=True)


@pytest.mark.parametrize("seg", [
    "one ruled by Hussain (CL-115's first half; the second still owed)",
    "one ruled by Hussain (CL-9, link 1 of four)",
    "one self-resolved (CL-9), provisional until his confirm",
    "one ruled by Hussain (CL-9: rulings still open on part b)",
])
def test_a_partial_segment_is_partial(seg):
    assert RR.is_partial(seg)


def test_ledger_rules_needs_a_verbatim_quote():
    assert RR.ledger_rules(BLOCK, "CL-279")
    assert not RR.ledger_rules(BLOCK.replace('*"yes, do it"*', "yes"), "CL-279")


# ------------------------------------------------------------- the cell
ORIG = "**YES** — switching both readers is a NEW NUMBER in a decision path"


def test_a_replaced_lead_is_recovered_from_its_own_was_tail():
    cell = 'RULED 2026-10-16 by Hussain ("switch", ledger addendum 751) - was: ' + ORIG
    out = RR.build_cell(cell, addendum=751, quote="switch to option a", on="2026-10-16", by="amos-assistant")
    assert out.startswith(ORIG)
    cls, clause = RL.ruling_cell(out)
    assert cls == RL.RULED and "addendum 751" in clause


def test_a_lead_is_recovered_from_history_when_the_tail_is_gone():
    out = RR.build_cell("RULED by Hussain", addendum=9, quote="yes", on="2026-10-16", by="a",
                        history=lambda: ["RULED by Hussain", ORIG])
    assert out.startswith(ORIG)


def test_no_recoverable_lead_is_refused():
    with pytest.raises(RR.RulingRefused):
        RR.build_cell("RULED by Hussain", addendum=9, quote="yes", on="2026-10-16", by="a")


def test_a_cell_already_carrying_the_addendum_is_left_unchanged():
    cell = ORIG + ' *Dated note 2026-10-16 (Hussain, via amos-assistant):* RULED — "switch" (ledger addendum 751).'
    assert RR.build_cell(cell, addendum=751, quote="x", on="2026-10-17", by="b") == cell


def test_the_addendum_number_survives_a_long_quote_in_the_clause_the_sitting_reads():
    out = RR.build_cell(ORIG, addendum=751, quote="word " * 120, on="2026-10-16", by="amos-assistant")
    cls, clause = RL.ruling_cell(out)
    assert cls == RL.RULED and "addendum 751" in clause


def test_a_still_open_write_reads_owed():
    out = RR.build_cell("**YES** — four links", addendum=764, quote="yes", on="2026-10-16", by="a",
                        still_open="links 2 and 4 still open")
    assert RL.ruling_cell(out)[0] == RL.OWED


def test_a_quote_with_a_pipe_cannot_break_the_row():
    out = RR.build_cell(ORIG, addendum=7, quote="a | b", on="2026-10-16", by="a")
    assert "|" not in out


# ------------------------------------------------------------- end to end, on a throwaway vault
def _real_register() -> str:
    r = subprocess.run(["git", "-C", str(VAULT), "show", f"HEAD:{RR.OPEN_ITEMS_GIT}"], capture_output=True, env=git_env.scrubbed())
    if r.returncode != 0:
        pytest.skip("the vault is not mounted")
    return r.stdout.decode("utf-8")


def _owed_row(text: str) -> str:
    for line in text.split("\n"):
        c = line.split(" | ")
        if line.startswith("| **CL-") and len(c) == 10 and c[9].strip(" |").upper().startswith("OPEN") \
                and RL.ruling_cell(c[7])[0] == RL.OWED and RR._lead_ok(c[7]):
            return c[0].strip("| *")
    pytest.skip("no OPEN row reads OWED today")


@pytest.fixture(scope="module")
def world(tmp_path_factory):
    text = _real_register()
    row = _owed_row(text)
    root = tmp_path_factory.mktemp("cl307")
    vault = root / "vault"
    (vault / "05-build").mkdir(parents=True)
    (vault / RR.OPEN_ITEMS_REL).write_bytes(text.encode("utf-8"))
    for args in (["init", "-q"], ["config", "user.name", "t"], ["config", "user.email", "t@t"],
                 ["config", "core.autocrlf", "false"], ["add", "-A"], ["commit", "-q", "-m", "fixture"]):
        subprocess.run(["git", "-C", str(vault), *args], check=True, env=git_env.scrubbed())
    repo = root / "repo"
    repo.mkdir()
    led = (REPO / "MILESTONE_LEDGER.md").read_text(encoding="utf-8")
    (repo / "MILESTONE_LEDGER.md").write_text(led + "\n\n" + BLOCK.replace("CL-279", row), encoding="utf-8")
    return {"vault": vault, "repo": repo, "row": row, "text": text}


def _head(vault):
    return subprocess.run(["git", "-C", str(vault), "show", f"HEAD:{RR.OPEN_ITEMS_GIT}"],
                          capture_output=True, check=True, env=git_env.scrubbed()).stdout.decode("utf-8")


def test_an_unruled_row_is_refused_and_nothing_is_written(world):
    other = next(l.split(" | ")[0].strip("| *") for l in world["text"].split("\n")
                 if l.startswith("| **CL-") and world["row"] not in l)
    with pytest.raises(RR.RulingRefused):
        RR.plan(str(world["repo"]), str(world["vault"]), 99001, [other], on="2026-10-17", by="t")
    assert (world["vault"] / RR.OPEN_ITEMS_REL).read_bytes().decode("utf-8") == world["text"]


def test_the_write_changes_only_the_named_cell_and_the_row_leaves_the_queue(world):
    p = RR.plan(str(world["repo"]), str(world["vault"]), 99001, [world["row"]], on="2026-10-17", by="t")
    assert p.changed == [world["row"]]
    RR.commit(str(world["vault"]), p, message="test\n")
    for after in ((world["vault"] / RR.OPEN_ITEMS_REL).read_bytes().decode("utf-8"), _head(world["vault"])):
        diff = [(x, y) for x, y in zip(world["text"].split("\n"), after.split("\n")) if x != y]
        assert len(diff) == 1 and diff[0][0].startswith(f"| **{world['row']}** |")
        cx, cy = diff[0][0].split(" | "), diff[0][1].split(" | ")
        assert [c for i, c in enumerate(cx) if i != 7] == [c for i, c in enumerate(cy) if i != 7]
    assert world["row"] not in RR.queued_ids(str(world["repo"]), _head(world["vault"]))
    # the second run is a no-op: the cell already carries the addendum
    assert RR.plan(str(world["repo"]), str(world["vault"]), 99001, [world["row"]],
                   on="2026-10-17", by="t").changed == []


def test_a_moved_head_refuses_the_commit(world, tmp_path):
    p = RR.plan(str(world["repo"]), str(world["vault"]), 99001, [world["row"]], on="2026-10-17", by="t")
    p.head = "0" * 40
    with pytest.raises(RR.RulingRefused):
        RR.commit(str(world["vault"]), p, message="test\n")


# ------------------------------------------------------------- the hand-on
def test_assign_hands_an_unheld_cluster_adds_to_its_own_and_refuses_anothers(tmp_path):
    # F91's assignments ledger (prod-18) may not have landed yet: skipped, by name, until it has
    A = pytest.importorskip("adaptive_apex.governance.assignments")
    root = tmp_path / "assign"
    a = RR.assign("CL-1", addendum=1, by="t", on="2026-10-17", session="prod-a", root=root, cluster="F-X")
    assert a.state == "HANDED" and A.open_owner("F-X", root) == "prod-a"
    assert RR.assign("CL-2", addendum=1, by="t", on="2026-10-17", session="prod-a", root=root,
                     cluster="F-X").state == "ADDED"
    with pytest.raises(RR.RulingRefused):
        RR.assign("CL-3", addendum=1, by="t", on="2026-10-17", session="prod-b", root=root, cluster="F-X")
    assert RR.assign("CL-4", addendum=1, by="t", on="2026-10-17", session=None, root=root,
                     cluster="F-Y").state == "UNASSIGNED"


# ------------------------------------------------------------- CL-382: which quote is the row's
#: Shapes of addenda 863, 864 and 851 (2026-10-23): two rulings on one RULINGS line, and a
#: question italicised before the answer. Before CL-382 every RULINGS hit took the block's
#: FIRST *"..."*, so each of these bound the wrong answer and the sitting released the row.
TWO_ANSWERS = (
    "## Addendum 99002 — fixture\n\n**Ruling 1.** His answer: *\"leave it\"*.\n\n"
    "**Ruling 2.** His ruling: *\"yes\"*.\n\n"
    "RULINGS: CL-368 RULED by Hussain, *\"yes\"* (option A); the rotation answered *\"leave it\"*; "
    "none self-resolved.\nFILES: none.\n")
QUESTION_FIRST = (
    "## Addendum 99003 — fixture\n\nAsked *\"Do you rule (A)?\"*, Hussain answered *\"yes\"*.\n\n"
    "RULINGS: CL-368 RULED by Hussain, *\"yes\"* (option A); none self-resolved.\nFILES: none.\n")
TWO_RULED = (
    "## Addendum 99004 — fixture\n\nprose\n\n"
    "RULINGS: R-SP-3 RULED by Hussain, *\"yes\"* (CL-321, a); R-F74-5 RULED by Hussain, "
    "*\"A' abd s1 approved\"* (CL-322, A' and S1); none self-resolved.\nFILES: none.\n")
#: As RULED (addendum 870): a quote-less segment is refused when the RULINGS segments carry two
#: or more distinct quotes. A second quote in the PROSE alone does not refuse: measured, that
#: wider rule would refuse 20 of 25 past quote-less rulings and re-queue rows on the sitting.
AMBIGUOUS = (
    "## Addendum 99005 — fixture\n\nOn CL-401 he said *\"yes\"*.\n\n"
    "RULINGS: CL-401 RULED by Hussain, verbatim above; CL-402 RULED by Hussain, *\"no, wait\"*; "
    "CL-403 RULED by Hussain, *\"yes\"*; none self-resolved.\nFILES: none.\n")


def test_a_ruled_segment_binds_its_own_quote_not_the_blocks_first():
    assert RR.ledger_rules(TWO_ANSWERS, "CL-368")[0].quote == "yes"


def test_an_italicised_question_before_the_answer_is_not_bound():
    assert RR.ledger_rules(QUESTION_FIRST, "CL-368")[0].quote == "yes"


def test_two_rulings_on_one_line_each_bind_their_own_quote():
    assert RR.ledger_rules(TWO_RULED, "CL-321")[0].quote == "yes"
    assert RR.ledger_rules(TWO_RULED, "CL-322")[0].quote == "A' abd s1 approved"
    rows = RR.ruled_rows(TWO_RULED)
    assert (rows["CL-321"].quote, rows["CL-322"].quote) == ("yes", "A' abd s1 approved")


def test_a_segment_with_no_quote_keeps_the_blocks_one_quote():
    """The twin: one quote in the block, none in the segment (the BLOCK fixture's shape) binds as before."""
    assert RR.ledger_rules(BLOCK, "CL-279")[0].quote == "yes, do it"
    assert RR.ruled_rows(BLOCK)["CL-279"].quote == "yes, do it"


def test_a_segment_with_no_quote_among_two_distinct_quotes_is_refused_never_guessed():
    hit = RR.ledger_rules(AMBIGUOUS, "CL-401")[0]
    assert hit.quote == "" and hit.quote_refused
    assert RR.ledger_rules(AMBIGUOUS, "CL-402")[0].quote == "no, wait"
    rows = RR.ruled_rows(AMBIGUOUS)
    assert "CL-401" not in rows and rows["CL-402"].quote == "no, wait"


def test_the_real_ledger_binds_the_ruled_quotes_of_863_864_and_851():
    led = (REPO / "MILESTONE_LEDGER.md").read_text(encoding="utf-8")
    assert RR.ledger_rules(led, "CL-368", addendum=863)[0].quote == "yes"
    assert RR.ledger_rules(led, "CL-368", addendum=864)[0].quote == "yes"
    assert RR.ledger_rules(led, "CL-322", addendum=851)[0].quote == "A' abd s1 approved"
