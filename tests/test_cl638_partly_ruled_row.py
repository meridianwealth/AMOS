"""CL-638 (F35, session A8): the open part of a partly ruled row can be closed by the record route.

A row recorded `--still-open` under addendum N carries a RULED note citing N with a clause that says
part is still open. A LATER dated note under the SAME addendum then rules the rest (CL-616: addendum
1122 holds three notes ruling the row, "recommendation taken", "yes" and "a"). Before this fold:
- `build_cell` left any cell citing N unchanged, so the writer refused with "the cell would read
  OWED, not RULED" and the row stayed on Hussain's queue after it was fully ruled;
- `ledger_rules` bound the FIRST ruling of the row in N, never the newest;
- the sitting's contradiction list skipped every cell citing N, so the stale OWED cell was on no list.

Plants are RED on the commit before the fold; twins are GREEN on both sides.
The research note is `research/R-CL638-partly-ruled-row.md`.
"""
from __future__ import annotations

import os
import subprocess
from pathlib import Path

import pytest

from adaptive_apex.alerts import rulings as RL
from adaptive_apex.governance import git_env
from adaptive_apex.governance import ruling_record as RR

REPO = Path(__file__).resolve().parents[1]

N = 99638
LEAD = "**YES** — the roles and their tiers are Hussain's"
OPEN_CELL = (LEAD + ' *Dated note 2026-11-10 (Hussain, via amos-assistant):* RULED (ledger addendum '
             f'{N}): "recommendation taken"; the qualification bar still open (Hussain sets it later).')


def _block(row: str, *, later_partial: bool = False) -> str:
    later = (f"*Dated note, 2026-11-10, evening (session amos-assistant) — {row} RULED, part 2 of the bar.* "
             if later_partial else
             f"*Dated note, 2026-11-10, evening (session amos-assistant) — {row} RULED, the bar.* ")
    return (
        f"## Addendum {N} — fixture\n\n"
        f"RULINGS: {row} raised to Hussain through amos-assistant.\nFILES: none.\n\n"
        f"*Dated note, 2026-11-10 (session amos-assistant) — {row} RULED.* {row} RULED by Hussain in the "
        f"assistant session, *\"recommendation taken\"*, on option (b) as presented.\n\n"
        + later +
        f"{row} RULED by Hussain in the assistant session, *\"a\"*, on the qualification bar: the Wilson "
        f"lower bound at least 0.60.\n")


# ------------------------------------------------------------------ PLANTS (RED before the fold)
def test_plant_newest_ruling_in_an_addendum_is_the_last_note_not_the_first():
    hit = RR.newest_ruling(_block("CL-99"), N, "CL-99")
    assert hit is not None and hit.quote == "a"


def test_plant_an_owed_cell_citing_n_is_closed_by_a_later_whole_ruling_under_n():
    out = RR.build_cell(OPEN_CELL, addendum=N, quote="a", on="2026-11-10", by="t", closes_open=True)
    assert out != OPEN_CELL and out.startswith(OPEN_CELL.rstrip("."))
    cls, clause = RL.ruling_cell(out)
    assert cls == RL.RULED and f"addendum {N}" in clause and '"a"' in clause


def test_plant_the_contradiction_list_names_a_cited_owed_cell_whose_addendum_ruled_the_rest(tmp_path):
    repo, vault = _tiny_world(tmp_path, "CL-99", OPEN_CELL, _block("CL-99"))
    hits = [h for h in RL.ledger_contradictions(str(repo), str(vault)) if h["id"] == "CL-99"]
    assert hits and hits[0]["addendum"] == N and hits[0]["quote"] == "a"


def test_plant_the_writer_closes_the_open_part_end_to_end(world):
    p = RR.plan(str(world["repo"]), str(world["vault"]), N, [world["row"]], on="2026-11-10", by="t")
    assert p.changed == [world["row"]] and p.quote == "a"
    assert world["row"] not in p.queued_after
    after = p.cells[world["row"]][1]
    assert after.startswith(world["cell"].rstrip(".")) and RL.ruling_cell(after)[0] == RL.RULED


# ------------------------------------------------------------------ TWINS (GREEN on both sides)
def test_twin_a_cited_cell_that_reads_ruled_is_left_unchanged():
    cell = LEAD + f' *Dated note 2026-11-10 (Hussain, via t):* RULED (ledger addendum {N}): "yes".'
    assert RR.build_cell(cell, addendum=N, quote="a", on="2026-11-10", by="t") == cell


def test_twin_a_still_open_write_never_reopens_a_cell_citing_n():
    assert RR.build_cell(OPEN_CELL, addendum=N, quote="a", on="2026-11-10", by="t",
                         still_open="the bar still open") == OPEN_CELL


def test_twin_a_cell_already_carrying_the_newest_quote_is_left_as_it_is():
    cell = OPEN_CELL.rstrip(".") + f' *Dated note 2026-11-11 (Hussain, via t):* RULED (ledger addendum {N}): "a".'
    assert RR.build_cell(cell, addendum=N, quote="a", on="2026-11-11", by="t") == cell


def test_twin_the_sitting_reads_no_struck_text():
    """The row's second claim, measured and refuted on the committed bytes (vault c2e3829): a struck
    still-open clause is not read, so the hand strike DID retire CL-616. The gap was the writer."""
    struck = OPEN_CELL.replace("the qualification bar still open (Hussain sets it later)",
                               "~~the qualification bar still open (Hussain sets it later)~~")
    assert RL.ruling_cell(OPEN_CELL)[0] == RL.OWED
    assert RL.ruling_cell(struck)[0] == RL.RULED


def test_twin_one_ruling_acknowledged_open_is_not_a_contradiction(tmp_path):
    one = _block("CL-99").split("*Dated note, 2026-11-10, evening")[0]
    repo, vault = _tiny_world(tmp_path, "CL-99", OPEN_CELL, one)
    assert not [h for h in RL.ledger_contradictions(str(repo), str(vault)) if h["id"] == "CL-99"]


def test_twin_a_later_partial_note_closes_nothing(world_partial):
    with pytest.raises(RR.RulingRefused):
        RR.plan(str(world_partial["repo"]), str(world_partial["vault"]), N, [world_partial["row"]],
                on="2026-11-10", by="t")


def test_break_a_later_note_that_defers_the_rest_closes_nothing():
    """The fold's own break test, on 1122's real shape: a later "RULED, amended" note whose body sets the
    rest aside ("the bar itself is set by Hussain when ...") is not a closing ruling."""
    block = _block("CL-99").split("*Dated note, 2026-11-10, evening")[0] + (
        "*Dated note, 2026-11-10, later the same sitting (session amos-assistant) — CL-99 RULED, amended.* "
        "CL-99 RULED by Hussain, *\"yes\"*, to the proposal: a role is qualified on about 30 cases, and the "
        "bar itself is set by Hussain when prod-3d brings the result.\n")
    hit = RR.newest_ruling(block, N, "CL-99")
    assert hit is not None and hit.quote == "recommendation taken"
    out = RR.build_cell(OPEN_CELL, addendum=N, quote=hit.quote, on="2026-11-10", by="t")
    assert out == OPEN_CELL and RL.ruling_cell(out)[0] == RL.OWED


def test_break_his_quoted_words_are_not_the_records_partial_claim():
    block = _block("CL-99").replace('*\\"a\\"*', '*"a"*').replace(
        '*"a"*', '*"a, the rest is still open to debate"*')
    hit = RR.newest_ruling(block, N, "CL-99")
    assert hit is not None and hit.quote.startswith("a, the rest")


def test_twin_ledger_rules_keeps_its_first_binding():
    """`ledger_rules` and `ruled_rows` are read by the CL-382 / CL-394 / CL-413 gates and by the adopt
    authority; this fold adds `newest_ruling` beside them and changes neither."""
    hits = RR.ledger_rules(_block("CL-99"), "CL-99", addendum=N)
    assert hits and hits[0].quote == "recommendation taken"


# ------------------------------------------------------------------ fixtures
def _tiny_world(tmp_path, row, cell, block):
    vault, repo = tmp_path / "vault", tmp_path / "repo"
    (vault / "05-build").mkdir(parents=True)
    repo.mkdir()
    cells = [f"| **{row}** ", "t", "m", "e", "ev", "why", "eng", cell, "—", "OPEN |"]
    (vault / RR.OPEN_ITEMS_REL).write_text(" | ".join(cells) + "\n", encoding="utf-8")
    (repo / "MILESTONE_LEDGER.md").write_text(block, encoding="utf-8")
    return repo, vault


def _real_register() -> str:
    from adaptive_apex.governance.vault_path import vault_root
    r = subprocess.run(["git", "-C", str(vault_root()), "show", f"HEAD:{RR.OPEN_ITEMS_GIT}"],
                       capture_output=True, env=git_env.scrubbed())
    if r.returncode != 0:
        pytest.skip("the vault is not mounted")
    return r.stdout.decode("utf-8")


def _make_world(root, *, later_partial: bool):
    text = _real_register()
    row = next((l.split(" | ")[0].strip("| *") for l in text.split("\n")
                if l.startswith("| **CL-") and len(l.split(" | ")) == 10
                and l.split(" | ")[9].strip(" |").upper().startswith("OPEN")
                and RL.ruling_cell(l.split(" | ")[7])[0] == RL.OWED and RR._lead_ok(l.split(" | ")[7])), None)
    if row is None:
        pytest.skip("no OPEN row reads OWED today")
    i, line = RR.find_row(text, row)
    lead = RR.row_cells(line)[RR.NEEDS_COL]
    cell = (lead.rstrip(".") + f' *Dated note 2026-11-10 (Hussain, via t):* RULED (ledger addendum {N}): '
            '"recommendation taken"; the qualification bar still open (Hussain sets it later).')
    lines = text.split("\n")
    lines[i] = RR.set_cell(line, cell)
    text = "\n".join(lines)
    vault, repo = root / "vault", root / "repo"
    (vault / "05-build").mkdir(parents=True)
    (vault / RR.OPEN_ITEMS_REL).write_bytes(text.encode("utf-8"))
    for args in (["init", "-q"], ["config", "user.name", "t"], ["config", "user.email", "t@t"],
                 ["config", "core.autocrlf", "false"], ["add", "-A"], ["commit", "-q", "-m", "fixture"]):
        subprocess.run(["git", "-C", str(vault), *args], check=True, env=git_env.scrubbed())
    repo.mkdir()
    led = (REPO / "MILESTONE_LEDGER.md").read_text(encoding="utf-8")
    (repo / "MILESTONE_LEDGER.md").write_text(led + "\n\n" + _block(row, later_partial=later_partial),
                                              encoding="utf-8")
    assert row in RR.queued_ids(str(repo), text)        # the fixture's cell is on his queue to begin with
    return {"vault": vault, "repo": repo, "row": row, "cell": cell}


@pytest.fixture(scope="module")
def world(tmp_path_factory):
    return _make_world(tmp_path_factory.mktemp("cl638"), later_partial=False)


@pytest.fixture(scope="module")
def world_partial(tmp_path_factory):
    return _make_world(tmp_path_factory.mktemp("cl638p"), later_partial=True)


def test_break_without_a_closing_ruling_the_writer_never_closes_a_cited_owed_cell():
    """The leak the ledger-wide measurement found: where `newest_ruling` finds no closing ruling,
    `plan` falls back to the first binding, and that must never close the open part."""
    assert RR.build_cell(OPEN_CELL, addendum=N, quote="a", on="2026-11-10", by="t") == OPEN_CELL
