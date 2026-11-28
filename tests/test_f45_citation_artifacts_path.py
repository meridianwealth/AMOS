r"""F45 / CL-145: the citation path test asks whether a cited file is one a
clone of the tree can carry — not whether it sits under a code root.

Before F45, `citation_check.unresolvable_paths` documented itself as
reporting spans *"naming no file that exists"* and returned every span
`resolve_code_path` could not place among the CODE ROOTS. A tracked
break-test under `artifacts/rulings_sitting_<date>/` therefore read as
missing (addenda 620, 642, 643), and a bare basename naming TWO code files
read as naming none.

These tests pin the reconciled criterion (research/R-F45-citation-artifacts-path.md):

    CODE / EVIDENCE      resolves  (a code-root file; a tracked file elsewhere)
    UNTRACKED            resolves, and is NAMED (commit it with the addendum)
    IGNORED              refused   (on disk, in no clone, ever)
    AMBIGUOUS            refused, with every candidate named
    MISSING              refused   (including a `../` escape from the repo)

and that `resolve_code_path` — which `done_index.py` credits rows by — is
unchanged.
"""

from __future__ import annotations

import subprocess
from pathlib import Path

import pytest

from adaptive_apex.governance import git_env
from adaptive_apex.governance import citation_check as cc
from adaptive_apex.governance.citation_check import (
    AMBIGUOUS, CODE, EVIDENCE, IGNORED, MISSING, UNJUDGED, UNTRACKED,
    ledger_text, path_states, resolve_code_path, split_addenda,
    unresolvable_paths,
)


def _git(root: Path, *args: str) -> None:
    subprocess.run(["git", "-C", str(root), *args], check=True,
                   capture_output=True, env=git_env.scrubbed())


def _write(root: Path, rel: str, body: str = "x = 1\n") -> None:
    f = root / rel
    f.parent.mkdir(parents=True, exist_ok=True)
    f.write_text(body, encoding="utf-8")


@pytest.fixture()
def world(tmp_path: Path) -> Path:
    """A small tree with one file in every state the reader distinguishes."""
    root = tmp_path / "repo"
    root.mkdir()
    _git(root, "init", "-q")
    _write(root, ".gitignore", "artifacts/scratch/\n")
    _write(root, "scripts/run_thing.py")
    _write(root, "adaptive_apex/a/base.py")
    _write(root, "adaptive_apex/b/base.py")
    _write(root, "artifacts/sitting/sim.py")
    _write(root, "artifacts/scratch/tmp.py")
    _git(root, "add", ".gitignore", "scripts", "adaptive_apex",
         "artifacts/sitting/sim.py")
    _write(root, "artifacts/sitting/new_sim.py")        # written, not yet added
    (tmp_path / "outside.py").write_text("y = 2\n", encoding="utf-8")
    return root


def _states(text: str, root: Path) -> dict:
    return {ps.token: ps for ps in path_states(text, root)}


def test_every_state_is_read_from_the_tree_itself(world):
    text = ("`scripts/run_thing.py` `run_thing.py` `artifacts/sitting/sim.py` "
            "`artifacts/sitting/new_sim.py` `artifacts/scratch/tmp.py` "
            "`base.py` `artifacts/sitting/gone.py` `../outside.py` `sim.py`")
    s = _states(text, world)
    assert s["scripts/run_thing.py"].state == CODE
    assert s["run_thing.py"].state == CODE
    assert s["artifacts/sitting/sim.py"].state == EVIDENCE
    assert s["artifacts/sitting/new_sim.py"].state == UNTRACKED
    assert s["artifacts/scratch/tmp.py"].state == IGNORED
    assert s["base.py"].state == AMBIGUOUS
    assert sorted(s["base.py"].candidates) == [
        "adaptive_apex/a/base.py", "adaptive_apex/b/base.py"]
    assert s["artifacts/sitting/gone.py"].state == MISSING
    assert s["../outside.py"].state == MISSING, "a `../` escape is not ours"
    assert s["sim.py"].state == MISSING, (
        "a bare basename resolves among the code roots only: evidence is "
        "cited by its repo-relative path")


def test_unresolvable_is_exactly_the_refusing_states(world):
    text = ("`artifacts/sitting/sim.py` `artifacts/sitting/new_sim.py` "
            "`artifacts/scratch/tmp.py` `base.py` `artifacts/sitting/gone.py`")
    assert unresolvable_paths(text, world) == (
        "artifacts/scratch/tmp.py", "base.py", "artifacts/sitting/gone.py")


def test_the_instance_a_tracked_rulings_sitting_script_resolves():
    """CL-145's own instance, on the real tree."""
    tok = "artifacts/rulings_sitting_2026-10-08/cl140b_reread_policy_sim.py"
    (ps,) = path_states(f"`{tok}`")
    assert ps.state == EVIDENCE and ps.resolves, ps
    assert unresolvable_paths(f"`{tok}`") == ()


def test_resolve_code_path_keeps_its_code_root_scope():
    """`done_index.py` credits a row by this resolver; F45 must not widen it."""
    tok = "artifacts/rulings_sitting_2026-10-08/cl140b_reread_policy_sim.py"
    assert resolve_code_path(tok) is None
    assert resolve_code_path("loop_background.py") == "scripts/loop_background.py"


def test_no_citation_that_resolved_before_is_refused_now():
    """The replay leg on the live ledger: the change only ever RESOLVES more.

    Every span the pre-F45 rule accepted (`resolve_code_path` not None) still
    resolves, so the IGNORED rule refuses nothing that passed before
    (measured 2026-10-08: 944 cited code files, 0 ignored).
    """
    for a in split_addenda(ledger_text()):
        for ps in path_states(a.text):
            if resolve_code_path(ps.token) is not None:
                assert ps.resolves, (a.number, ps)


def test_an_ambiguous_basename_on_the_real_ledger_is_named_not_missing():
    head = [a for a in split_addenda(ledger_text()) if a.number == 43][0]
    s = {ps.token: ps for ps in path_states(head.text)}
    assert s["base.py"].state == AMBIGUOUS
    assert len(s["base.py"].candidates) >= 2


def test_without_git_evidence_is_unjudged_and_code_keeps_its_answer(
        world, monkeypatch):
    monkeypatch.setattr(cc, "_git_lines", lambda *a, **k: None)
    s = _states("`scripts/run_thing.py` `artifacts/sitting/sim.py`", world)
    assert s["scripts/run_thing.py"].state == CODE
    assert s["artifacts/sitting/sim.py"].state == UNJUDGED
    assert not s["artifacts/sitting/sim.py"].resolves


def test_the_basename_cache_is_keyed_by_the_root_it_was_built_from(tmp_path):
    """Before F45 the cache was one global: the second root was answered
    from the first root's scan."""
    one, two = tmp_path / "one", tmp_path / "two"
    _write(one, "scripts/only_in_one.py")
    _write(two, "tools/only_in_two.py")
    assert resolve_code_path("only_in_one.py", one) == "scripts/only_in_one.py"
    assert resolve_code_path("only_in_two.py", two) == "tools/only_in_two.py"
    assert resolve_code_path("only_in_one.py", two) is None
