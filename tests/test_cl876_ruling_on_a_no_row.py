"""CL-876 (F35, session A2): a ruling that arose AFTER its row was logged `no` can be recorded.

FIX_DRILL step 6 parks a row logged `Needs a ruling: no` when the fix touches compliance, money or an amendment,
and Hussain rules it. `record_ruling` refused every such row: *"the cell's `**YES** — ...` lead is gone and
neither its own `- was:` tail nor the vault's history holds it"* (measured 2026-11-19, addendum 1339, CL-850 and
CL-854; again 2026-12-04 for 1609's CL-1057, CL-781, CL-748 and CL-1021). The ruling stood in the ledger only.

The cell keeps its `no` lead (the sitting never asked the row and still does not) and carries the RULED note
citing N. Plants are RED on 1aea57af; twins are GREEN on both sides. Research: `research/R-CL876-no-row-ruling.md`.
"""
from __future__ import annotations

import subprocess
from pathlib import Path

import pytest

from adaptive_apex.alerts import rulings as RL
from adaptive_apex.governance import git_env
from adaptive_apex.governance import ruling_record as RR

REPO = Path(__file__).resolve().parents[1]
N = 990876
NO_CELL = "no — engineering's fix; parked at FIX_DRILL step 6 (compliance) for his ruling"


# ------------------------------------------------------------------ PLANTS (RED before the fix)
def test_plant_a_no_row_takes_the_ruling_note_without_a_yes_lead():
    out = RR.build_cell(NO_CELL, addendum=N, quote="recommendation taken", on="2026-12-04", by="t",
                        history=lambda: ())
    assert out.startswith(NO_CELL) and RR._cited(out, N) and '"recommendation taken"' in out


def test_plant_the_writer_records_a_no_row_end_to_end(world):
    p = RR.plan(str(world["repo"]), str(world["vault"]), N, [world["row"]], on="2026-12-04", by="t")
    after = p.cells[world["row"]][1]
    assert RR._cited(after, N) and RL.ruling_cell(after)[0] == RL.NOT_OWED
    assert world["row"] not in p.queued_after


# ------------------------------------------------------------------ TWINS (GREEN on both sides)
def test_twin_a_no_row_reads_not_owed_with_or_without_the_note():
    assert RL.ruling_cell(NO_CELL)[0] == RL.NOT_OWED


def test_twin_a_yes_row_still_recovers_its_lead():
    cell = "**YES** — which bar governs is Hussain's"
    out = RR.build_cell(cell, addendum=N, quote="a", on="2026-12-04", by="t")
    assert RL.ruling_cell(out)[0] == RL.RULED


def test_twin_a_lead_that_is_neither_yes_nor_no_still_refuses():
    with pytest.raises(RR.RulingRefused):
        RR.build_cell("RULED earlier by hand", addendum=N, quote="a", on="2026-12-04", by="t",
                      history=lambda: ())


# ------------------------------------------------------------------ fixtures
@pytest.fixture(scope="module")
def world(tmp_path_factory):
    from adaptive_apex.governance.vault_path import vault_root
    r = subprocess.run(["git", "-C", str(vault_root()), "show", f"HEAD:{RR.OPEN_ITEMS_GIT}"],
                       capture_output=True, env=git_env.scrubbed())
    if r.returncode != 0:
        pytest.skip("the vault is not mounted")
    text = r.stdout.decode("utf-8")
    row = next((l.split(" | ")[0].strip("| *") for l in text.split("\n")
                if l.startswith("| **CL-") and len(l.split(" | ")) == 10
                and l.split(" | ")[9].strip(" |").upper().startswith("OPEN")
                and RL.ruling_cell(l.split(" | ")[7])[0] == RL.NOT_OWED
                and RL._lead_parts(l.split(" | ")[7])[0].lower().startswith("no")
                and "addendum" not in l.split(" | ")[7]), None)
    if row is None:
        pytest.skip("no OPEN row reads `no` today")
    block = (f"## Addendum {N} — fixture\n\n"
             f'RULINGS: {row} RULED by Hussain, *"recommendation taken"* (parked at FIX_DRILL step 6).\n'
             "FILES: none.\n")
    root = tmp_path_factory.mktemp("cl876")
    vault, repo = root / "vault", root / "repo"
    (vault / "05-build").mkdir(parents=True)
    (vault / RR.OPEN_ITEMS_REL).write_bytes(text.encode("utf-8"))
    for args in (["init", "-q"], ["config", "user.name", "t"], ["config", "user.email", "t@t"],
                 ["config", "core.autocrlf", "false"], ["add", "-A"], ["commit", "-q", "-m", "fixture"]):
        subprocess.run(["git", "-C", str(vault), *args], check=True, env=git_env.scrubbed())
    repo.mkdir()
    led = (REPO / "MILESTONE_LEDGER.md").read_text(encoding="utf-8")
    (repo / "MILESTONE_LEDGER.md").write_text(led + "\n\n" + block, encoding="utf-8")
    return {"vault": vault, "repo": repo, "row": row}
