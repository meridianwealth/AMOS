"""F46 / CL-1014: a register Status write that moves the derived Order column
is refused on the vault commit route unless the column is regenerated.

The fault: vault 18d91c5 (CL-1009's own cell fix) rewrote I30's DONE, not a
settled word, as CLOSED, a settled one; the Order column still read the row
live and `tests/test_register_order_is_derived.py` went red for every close
until a43649ca regenerated it by hand. I60/I61 drifted the same way at
a2502085 (2026-11-18).
"""
from __future__ import annotations

import subprocess
import sys
from pathlib import Path

import pytest

from adaptive_apex.governance import git_env as GE
from adaptive_apex.governance import register_schema as RS
from adaptive_apex.governance import safe_commit as SC

sys.path.insert(0, str(Path(__file__).parent))
from test_cl1009_register_schema_route import _git, _register, _row  # noqa: E402

from tools.register_order import plan_write  # noqa: E402


def _derived(text: str) -> str:
    return plan_write(text)[0]


@pytest.fixture()
def vault(tmp_path):
    repo = tmp_path / "vault"
    (repo / "05-build").mkdir(parents=True)
    _git(tmp_path, "init", "-q", str(repo))
    _git(repo, "config", "user.email", "t@t")
    _git(repo, "config", "user.name", "t")
    base = _derived(_register(_row("CR-ALPHA", "OPEN"), _row("CR-BETA", "OPEN")))
    assert RS.order_drift(base) == []
    (repo / RS.REGISTER_PATH).write_text(base, encoding="utf-8")
    _git(repo, "add", "-A")
    _git(repo, "commit", "-q", "-m", "base")
    return repo, base


def _reasons(repo, text, **kw):
    (repo / RS.REGISTER_PATH).write_text(text, encoding="utf-8")
    p = SC.plan(str(repo), [RS.REGISTER_PATH], estate=False, **kw)
    return [r for r in p.reasons if RS.REGISTER_PATH in r]


def test_plant_a_settling_status_write_without_the_order_is_refused(vault):
    """RED on HEAD: the route never read the Order column (18d91c5's shape)."""
    repo, base = vault
    text = base.replace("OPEN | -", "CLOSED 2026-12-01 | -", 1)
    assert RS.order_drift(text)
    rs = _reasons(repo, text)
    assert len(rs) == 1 and "order-derived" in rs[0]


def test_twin_the_same_write_with_the_order_regenerated_passes(vault):
    repo, base = vault
    text = _derived(base.replace("OPEN | -", "CLOSED 2026-12-01 | -", 1))
    assert RS.order_drift(text) == []
    assert _reasons(repo, text) == []


def test_a_drift_head_already_carries_is_inherited(vault):
    repo, base = vault
    drifted = base.replace("OPEN | -", "CLOSED 2026-12-01 | -", 1)
    (repo / RS.REGISTER_PATH).write_text(drifted, encoding="utf-8")
    _git(repo, "commit", "-q", "-am", "a drift landed before the guard")
    assert _reasons(repo, drifted.replace("CR-BETA", "CR-BETA", 1) + "\n") == []


#: a2502085 is refused at the live rows whose numbers its write shifted
#: (L21, L24, X09, ...), not at I60/I61, which the diff leaves equal at HEAD
@pytest.mark.parametrize("commit,seqs", [("18d91c5", {"I30"}), ("a2502085", set())])
def test_replay_the_real_drifting_writes_are_refused(commit, seqs):
    from adaptive_apex.governance.vault_path import vault_root
    v = vault_root()
    if not (Path(v) / ".git").exists():
        pytest.skip("the vault is not mounted in this environment")

    def show(c):
        r = subprocess.run(["git", "-C", str(v), "show", f"{c}:{RS.REGISTER_PATH}"],
                           capture_output=True, env=GE.scrubbed())
        if r.returncode:
            pytest.skip(f"vault commit {c} is not in this clone")
        return r.stdout.decode("utf-8")
    rs = [r for r in RS.regressions(show(f"{commit}^"), show(commit)) if "order-derived" in r]
    assert rs, "the real drifting write passed the route"
    assert {r.split(" row ", 1)[1].split(" ", 1)[0] for r in rs} >= seqs, rs
