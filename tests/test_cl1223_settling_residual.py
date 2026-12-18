"""F257 / CL-1223 D3: a fault-log row settled on the vault commit route declares its residual.

The fault: a settled first word written over remaining work (CL-946: "FIXED PROVISIONAL ... Still OPEN: the
throughput gap") reads finished to every open-row reader, and the route never asked where the rest went. 12 of 80
hand-labelled settlings state remaining work, 5 name no carrier (`research/R-CL946-close-queue-backlog.md` section
47). The plants settle a row on a throwaway vault through `safe_commit.plan`, as a session does; each is RED on the
pre-build module (nothing refused). The twins are the same edit with a valid declaration, or no settling at all.
"""
from __future__ import annotations

import subprocess

import pytest

from adaptive_apex.governance import git_env as GE
from adaptive_apex.governance import register_schema as RS
from adaptive_apex.governance import safe_commit as SC
from adaptive_apex.governance.id_registry import FAULT_LOG_SITE, ISSUANCE_SITES

LIVE = ISSUANCE_SITES[0].header
FLOG = FAULT_LOG_SITE.header


def _live_row(rid: str) -> str:
    cells = {h: "-" for h in LIVE}
    cells.update({"Seq": "1", "Order": "1", "id": rid, "Item": "A short item", "Status": "OPEN",
                  "Verified by": "`tests/x.py`", "Source": "addendum 1"})
    return "| " + " | ".join(cells[h] for h in LIVE) + " |"


def _fault_row(rid: str, status: str) -> str:
    cells = {h: "-" for h in FLOG}
    cells.update({"ID": rid, "Fault": f"fault {rid}", "Status": status})
    return "| " + " | ".join(cells[h].replace("|", "\\|") for h in FLOG) + " |"


def _table(header, rows) -> str:
    return "\n".join(["| " + " | ".join(header) + " |", "|" + "|".join("---" for _ in header) + "|", *rows])


def _register(**status: str) -> str:
    rows = {"CL-1": "OPEN", "CL-2": "OPEN", "CL-3": "FIXED 2026-12-01 (addendum 1)"}
    rows.update({k.replace("_", "-"): v for k, v in status.items()})
    faults = [_fault_row(k, v) for k, v in rows.items()]
    return ("# Open items\n\n" + _table(LIVE, [_live_row("CR-ALPHA")]) + "\n\n## Fault log\n\n"
            + _table(FLOG, faults) + "\n")


def _git(repo, *a):
    return subprocess.run(["git", "-C", str(repo), *a], check=True, capture_output=True, text=True,
                          env=GE.scratch_env(repo)).stdout


@pytest.fixture()
def vault(tmp_path):
    repo = tmp_path / "vault"
    (repo / "05-build").mkdir(parents=True)
    _git(tmp_path, "init", "-q", str(repo))
    _git(repo, "config", "user.email", "t@t")
    _git(repo, "config", "user.name", "t")
    (repo / RS.REGISTER_PATH).write_text(_register(), encoding="utf-8")
    _git(repo, "add", "-A")
    _git(repo, "commit", "-q", "-m", "base")
    return repo


def _refusals(repo, text, **kw):
    (repo / RS.REGISTER_PATH).write_text(text, encoding="utf-8")
    p = SC.plan(str(repo), [RS.REGISTER_PATH], estate=False, **kw)
    return [r for r in p.reasons if "settled-residual-undeclared" in r]


FIX = "FIXED 2026-12-18 (session A9, addendum 1)"


def test_the_base_register_is_clean(vault):
    """The fixture itself draws no refusal of any register-schema check."""
    (vault / RS.REGISTER_PATH).write_text(_register(), encoding="utf-8")
    p = SC.plan(str(vault), [RS.REGISTER_PATH], estate=False)
    assert not [r for r in p.reasons if "register" in r]


@pytest.mark.parametrize("status", [
    FIX,                                          # P1 no declaration (CL-946's shape)
    FIX + ". Residual: CL-3",                     # P2 names a settled row
    FIX + ". Residual: CL-999",                   # P3 names no row
    FIX + ". ~~Residual: none~~",                 # P4 the declaration only in struck text
    FIX + ". Residual: see CL-2",                 # P5a not the grammar
    FIX + ". Residual: TBD",                      # P5b not the grammar
    FIX + ". Residual: none. Residual: later",     # P5c one declaration in, one out
], ids=["P1", "P2", "P3", "P4", "P5a", "P5b", "P5c"])
def test_plant_a_settling_without_a_valid_declaration_is_refused(vault, status):
    """RED on the pre-build module: the route read no fault-log row, so each landed."""
    rs = _refusals(vault, _register(CL_1=status))
    assert len(rs) == 1 and "row CL-1 " in rs[0], rs


def test_plant_a_residual_named_but_settled_in_the_same_commit_is_refused(vault):
    """Settling the carrier in the same commit leaves the work in no OPEN row."""
    rs = _refusals(vault, _register(CL_1=FIX + ". Residual: CL-2", CL_2=FIX + ". Residual: none"))
    assert len(rs) == 1 and "row CL-1 " in rs[0] and "CL-2" in rs[0]


@pytest.mark.parametrize("status", [
    FIX + ". Residual: none",
    FIX + " (Residual: none)",
    FIX + ". Residual: CL-2",
    FIX + ". Residual: CL-2, CL-4",
    "**" + FIX + "**. Residual: none",
], ids=["none", "none-in-parens", "open-carrier", "carrier-logged-in-the-commit", "bold"])
def test_twin_a_valid_declaration_lands(vault, status):
    extra = {"CL_4": "OPEN (logged by the door in this commit)"} if "CL-4" in status else {}
    assert _refusals(vault, _register(CL_1=status, **extra)) == []


def test_twin_an_already_settled_row_edited_without_a_declaration_lands(vault):
    """Not a transition: the census rule, nothing inherited refuses."""
    assert _refusals(vault, _register(CL_3="FIXED 2026-12-01 (addendum 1); a dated note added")) == []


def test_twin_an_open_row_edited_and_still_open_lands(vault):
    assert _refusals(vault, _register(CL_1="OPEN (2026-12-18: evidence added)")) == []


def test_twin_the_routes_one_escape_lands_a_named_row(vault):
    assert _refusals(vault, _register(CL_1=FIX), allow_register_schema=["CL-1"]) == []


def test_limit_a_row_born_settled_is_not_a_transition(vault):
    """Stated limit (section 46): the door logs rows OPEN; a row absent at HEAD and born settled is not read."""
    assert _refusals(vault, _register(CL_9=FIX)) == []


def test_a_struck_open_over_a_new_settled_word_is_a_transition(vault):
    """The readers ignore struck text, so does the check: ~~OPEN~~ FIXED is a settling."""
    rs = _refusals(vault, _register(CL_1="~~OPEN~~ " + FIX))
    assert len(rs) == 1 and "row CL-1 " in rs[0]
