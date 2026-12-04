"""CL-945 and CL-1066's writer half (F35, session A2).

CL-945: a ruling recorded in a DATED NOTE under addendum N was written into the cell as `RULED (ledger addendum
N)`, citing N's own build (1393's note 6d451fde, CL-114 and CL-918). The cell now names the note:
`RULED (ledger addendum N, its note k of <date>)`, and still reads `addendum N` for the sitting's check.

CL-1066, the writer: `plan` carried ONE quote across its row loop, so `--rows A,B` wrote the LAST row's words
into every cell. Each row is now written with the quote of the record that rules IT.

Plants are RED on the commit before the fix (bc581667); twins are GREEN on both sides.
Research: `research/R-CL945-note-citation.md`.
"""
from __future__ import annotations

import subprocess
from pathlib import Path

import pytest

from adaptive_apex.alerts import rulings as RL
from adaptive_apex.governance import git_env
from adaptive_apex.governance import ruling_record as RR

REPO = Path(__file__).resolve().parents[1]
N = 990945
LEAD = "**YES** — which of the two readings governs is Hussain's"


# ------------------------------------------------------------------ PLANTS (RED before the fix)
def test_plant_a_note_ruling_is_cited_as_its_note_not_as_the_addendum():
    out = RR.build_cell(LEAD, addendum=1393, quote="the ones which are ready are ratified", on="2026-11-20",
                        by="t", source="NOTE2")
    assert "RULED (ledger addendum 1393, its note 2 of 2026-11-20):" in out


def test_plant_the_writer_writes_each_row_its_own_quote(world):
    p = RR.plan(str(world["repo"]), str(world["vault"]), N, world["rows"][:2], on="2026-12-04", by="t")
    a, b = world["rows"][:2]
    assert '"keep it same as night"' not in p.cells[a][1]          # the defect: b's words in a's cell
    assert '"yes"' in p.cells[a][1] and '"keep it same as night"' in p.cells[b][1]
    assert p.quotes == {a: "yes", b: "keep it same as night"}


def test_plant_the_writer_cites_the_note_that_rules_the_row(world):
    p = RR.plan(str(world["repo"]), str(world["vault"]), N, [world["rows"][2]], on="2026-12-04", by="t")
    assert f"RULED (ledger addendum {N}, its note 1 of 2026-12-03):" in p.cells[world["rows"][2]][1]


def test_plant_the_note_citation_still_reads_ruled_with_its_addendum_number():
    out = RR.build_cell(LEAD, addendum=1393, quote="yes", on="2026-11-20", by="t", source="NOTE3")
    cls, clause = RL.ruling_cell(out)
    assert cls == RL.RULED and "addendum 1393" in clause
    assert RR._cited(out, 1393)
    assert RR.build_cell(out, addendum=1393, quote="yes", on="2026-11-20", by="t", source="NOTE3") == out



def test_break_a_note_cited_still_open_cell_still_reads_owed():
    """Found building CL-945: a citation spelled `dated note k` is a disposition boundary to `rulings._DISPOSITION`,
    which cut the cell there, so the still-open words fell in a disposition with no ruled word and the cell read
    RULED. The citation never carries those words."""
    out = RR.build_cell(LEAD, addendum=1422, quote="yes for cl99-3", on="2026-11-20", by="t", source="NOTE1",
                        still_open="R-CL99-1 and R-CL99-2 still open")
    assert RL.ruling_cell(out)[0] == RL.OWED


# ------------------------------------------------------------------ TWINS (GREEN on both sides)
def test_twin_a_rulings_line_ruling_is_cited_as_before():
    out = RR.build_cell(LEAD, addendum=1609, quote="yes", on="2026-12-04", by="t")
    assert "RULED (ledger addendum 1609): \"yes\"." in out


def test_twin_one_row_plan_keeps_its_single_quote(world):
    p = RR.plan(str(world["repo"]), str(world["vault"]), N, [world["rows"][0]], on="2026-12-04", by="t")
    assert p.quote == "yes" and '"yes"' in p.cells[world["rows"][0]][1]


# ------------------------------------------------------------------ fixtures
def _real_register() -> str:
    from adaptive_apex.governance.vault_path import vault_root
    r = subprocess.run(["git", "-C", str(vault_root()), "show", f"HEAD:{RR.OPEN_ITEMS_GIT}"],
                       capture_output=True, env=git_env.scrubbed())
    if r.returncode != 0:
        pytest.skip("the vault is not mounted")
    return r.stdout.decode("utf-8")


@pytest.fixture(scope="module")
def world(tmp_path_factory):
    text = _real_register()
    rows = [l.split(" | ")[0].strip("| *") for l in text.split("\n")
            if l.startswith("| **CL-") and len(l.split(" | ")) == 10
            and l.split(" | ")[9].strip(" |").upper().startswith("OPEN")
            and RL.ruling_cell(l.split(" | ")[7])[0] == RL.OWED and RR._lead_ok(l.split(" | ")[7])][:3]
    if len(rows) < 3:
        pytest.skip("fewer than three OPEN rows read OWED today")
    a, b, c = rows
    block = (f"## Addendum {N} — fixture\n\n"
             f'RULINGS: {a} RULED by Hussain, *"yes"* (option A). {b} RULED by Hussain, *"keep it same as '
             f'night"* (option B).\nFILES: none.\n\n'
             f'*Dated note, 2026-12-03 (session amos-assistant) — {c} RULED by Hussain, "the ones which are '
             f'ready are ratified".* As presented.\n')
    root = tmp_path_factory.mktemp("cl945")
    vault, repo = root / "vault", root / "repo"
    (vault / "05-build").mkdir(parents=True)
    (vault / RR.OPEN_ITEMS_REL).write_bytes(text.encode("utf-8"))
    for args in (["init", "-q"], ["config", "user.name", "t"], ["config", "user.email", "t@t"],
                 ["config", "core.autocrlf", "false"], ["add", "-A"], ["commit", "-q", "-m", "fixture"]):
        subprocess.run(["git", "-C", str(vault), *args], check=True, env=git_env.scrubbed())
    repo.mkdir()
    led = (REPO / "MILESTONE_LEDGER.md").read_text(encoding="utf-8")
    (repo / "MILESTONE_LEDGER.md").write_text(led + "\n\n" + block, encoding="utf-8")
    return {"vault": vault, "repo": repo, "rows": rows}
