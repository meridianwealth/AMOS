"""F46 / CL-1009: the vault commit route reads the register's schema.

The fault: six register Status cells written on 2026-11-29 (vault cf591cc,
89cb4f3, fe64619, 622fad1, ba9e597, 7c54757) broke
`tests/test_register_schema_conformance.py` and landed through
`safe_commit.plan` unread. The plant replays that shape on a throwaway vault;
the twin is the same edit written in the declared form.
"""
from __future__ import annotations

import os
import subprocess
import sys
from pathlib import Path

import pytest

from adaptive_apex.governance import git_env as GE
from adaptive_apex.governance import register_schema as RS
from adaptive_apex.governance import safe_commit as SC
from adaptive_apex.governance.id_registry import ISSUANCE_SITES

HEADER = ISSUANCE_SITES[0].header


def _row(rid: str, status: str, item: str = "A short item", verified: str = "`tests/x.py`") -> str:
    cells = {h: "-" for h in HEADER}
    cells.update({"Seq": "1", "Order": "DONE", "id": rid, "Item": item,
                  "Status": status, "Verified by": verified, "Source": "addendum 1"})
    return "| " + " | ".join(cells[h] for h in HEADER) + " |"


def _register(*rows: str) -> str:
    head = "| " + " | ".join(HEADER) + " |"
    rule = "|" + "|".join("---" for _ in HEADER) + "|"
    return "# Open items\n\n" + "\n".join((head, rule) + rows) + "\n"


def _git(repo, *a):
    return subprocess.run(["git", "-C", str(repo), *a], check=True,
                          capture_output=True, text=True,
                          env=GE.scratch_env(repo)).stdout


@pytest.fixture()
def vault(tmp_path):
    repo = tmp_path / "vault"
    (repo / "05-build").mkdir(parents=True)
    _git(tmp_path, "init", "-q", str(repo))
    _git(repo, "config", "user.email", "t@t")
    _git(repo, "config", "user.name", "t")
    (repo / RS.REGISTER_PATH).write_text(
        _register(_row("CR-ALPHA", "OPEN"), _row("CR-BETA", "OPEN")), encoding="utf-8")
    _git(repo, "add", "-A")
    _git(repo, "commit", "-q", "-m", "base")
    return repo


def _plan_reasons(repo, text, **kw):
    (repo / RS.REGISTER_PATH).write_text(text, encoding="utf-8")
    p = SC.plan(str(repo), [RS.REGISTER_PATH], estate=False, **kw)
    return [r for r in p.reasons if "register schema" in r or "live table" in r]


def test_plant_a_closing_word_outside_the_vocabulary_is_refused(vault):
    """RED on HEAD: the route read no schema, so FIXED landed (cf591cc's shape)."""
    rs = _plan_reasons(vault, _register(
        _row("CR-ALPHA", "FIXED 2026-11-29 (session A1)"), _row("CR-BETA", "OPEN")))
    assert len(rs) == 1 and "CR-ALPHA" in rs[0] and "status-vocabulary" in rs[0]


def test_plant_a_built_row_with_no_verifier_and_a_long_item_is_refused(vault):
    """RED on HEAD: 7c54757 (no verifier) and ba9e597 (Item of 134 characters)."""
    rs = _plan_reasons(vault, _register(
        _row("CR-ALPHA", "CLOSED 2026-11-29: every rule is BUILT", item="x" * 134, verified="—"),
        _row("CR-BETA", "OPEN")))
    assert {r.split("(", 1)[1].split(":", 1)[0] for r in rs} == {
        "built-item-one-line", "built-names-verifier"}


def test_plant_a_struck_word_at_the_start_of_the_status_is_refused(vault):
    """RED on HEAD: 622fad1's ~~**OPEN ...**~~ **CLOSED** shape."""
    rs = _plan_reasons(vault, _register(
        _row("CR-ALPHA", "~~**OPEN**~~ **CLOSED 2026-11-29**"), _row("CR-BETA", "OPEN")))
    assert len(rs) == 1 and "CR-ALPHA" in rs[0]


def test_twin_the_same_close_in_the_declared_form_passes(vault):
    rs = _plan_reasons(vault, _register(
        _row("CR-ALPHA", "CLOSED 2026-11-29 — ~~FIXED~~ (session A1)"),
        _row("CR-BETA", "**BUILT** 2026-11-29 (addendum 1)")))
    assert rs == []


def test_a_breach_head_already_carries_is_inherited_not_refused(vault):
    _plan_reasons(vault, _register(_row("CR-ALPHA", "FIXED"), _row("CR-BETA", "OPEN")))
    _git(vault, "commit", "-q", "-am", "an inherited breach, landed before the guard")
    rs = _plan_reasons(vault, _register(_row("CR-ALPHA", "FIXED, edited again"),
                                        _row("CR-BETA", "OPEN")))
    assert rs == []


def test_a_named_row_is_allowed_and_only_that_row(vault):
    text = _register(_row("CR-ALPHA", "FIXED"), _row("CR-BETA", "DONE"))
    rs = _plan_reasons(vault, text, allow_register_schema=["CR-ALPHA"])
    assert len(rs) == 1 and "CR-BETA" in rs[0]


def test_a_misshaped_row_is_refused(vault):
    bad = _row("CR-ALPHA", "OPEN").replace("A short item", "a | bare pipe")
    rs = _plan_reasons(vault, _register(bad, _row("CR-BETA", "OPEN")))
    assert len(rs) == 1 and "row-shape" in rs[0]


def test_the_estate_route_does_not_read_a_file_of_that_name():
    assert RS.regressions(None, None) == []


def test_the_constants_equal_the_schema_tests_own():
    """One copy of the schema: the library restates the test's constants."""
    sys.path.insert(0, str(Path(__file__).parent))
    import test_register_schema_conformance as T
    assert RS.STATUS_VOCABULARY == T.STATUS_VOCABULARY
    assert RS.ITEM_MAX_CHARS == T.ITEM_MAX_CHARS


@pytest.mark.parametrize("commit,row", [
    ("cf591cc", "HC-PERSIST-ASK"), ("89cb4f3", "CR-TRUSTED-PREFIX"),
    ("fe64619", "CR-CROSS-ASSET-PANEL"), ("622fad1", "HC-ZERO-TOLERANCE-RAISE"),
    ("ba9e597", "CR-DATA-GATE"), ("7c54757", "CP-GATE-NORMALISE"),
])
def test_replay_each_2026_11_29_write_is_refused(commit, row):
    """The real fault, replayed on the vault's own history where it is mounted."""
    from adaptive_apex.governance.vault_path import vault_root
    v = vault_root()
    if v is None or not (Path(v) / ".git").exists():
        pytest.skip("the vault is not mounted in this environment")

    def show(c):
        r = subprocess.run(["git", "-C", str(v), "show", f"{c}:{RS.REGISTER_PATH}"],
                           capture_output=True, env=GE.scrubbed())
        if r.returncode:
            pytest.skip(f"vault commit {c} is not in this clone")
        return r.stdout.decode("utf-8")
    rs = RS.regressions(show(f"{commit}^"), show(commit))
    assert any(f"row {row} " in r for r in rs), rs
