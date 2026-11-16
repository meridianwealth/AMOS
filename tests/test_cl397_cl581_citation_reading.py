r"""F45 / CL-397 and CL-581: two more ways the newest-addendum path test read a
correct citation as a refused one.

CL-397 — a tracked file at the repository ROOT, cited by its bare name
(`conftest.py`), read MISSING: a slash-less token resolved only through the
code-root basename map. Measured 2026-11-16 on the live ledger: 5 citations
of `conftest.py` in addenda 879, 1079, 1163, 1190 and 1229 read MISSING; no root `.py`
file shares a basename with a code-root file.

CL-581 — a citation the ledger's own correction rule had STRUCK still read as
a citation. The stager requires a correction to keep the HEAD words struck
(S6); the path test failed on those struck words wherever they stood, so the
only way through was to strike AND un-backtick the token (bf112f0d, addendum
1100), and a correction note naming the wrong token in backticks re-armed the
same refusal. Struck text is retracted text (S6; `done_index._STRUCK` reads it
the same way), and GFM fixes what a strike IS: a matching pair of tildes, never
three, ended by a new paragraph, and never a delimiter inside a code span.

Plants are RED on the pre-fix reader; twins hold the healthy boundary.
research/R-F45-cl397-cl581-root-and-struck.md carries the measurement.
"""

from __future__ import annotations

import subprocess
from pathlib import Path

import pytest

from adaptive_apex.governance import git_env
from adaptive_apex.governance import citation_check as cc
from adaptive_apex.governance.citation_check import (
    AMBIGUOUS, CODE, EVIDENCE, IGNORED, MISSING, UNTRACKED, Addendum,
    path_states, unresolvable_paths, verify,
)


def _git(root: Path, *args: str) -> None:
    subprocess.run(["git", "-C", str(root), *args], check=True,
                   capture_output=True, env=git_env.scrubbed())


def _write(root: Path, rel: str, body: str = "x = 1\n") -> None:
    f = root / rel
    f.parent.mkdir(parents=True, exist_ok=True)
    f.write_text(body, encoding="utf-8")


@pytest.fixture()
def repo(tmp_path: Path) -> Path:
    root = tmp_path / "repo"
    root.mkdir()
    _git(root, "init", "-q")
    _write(root, ".gitignore", "*.local.py\n")
    _write(root, "conftest.py", "ROOT_FIXTURE_MARKER = 'present at the root'\n")
    _write(root, "adaptive_apex/research/rule_programme.py",
           "# A rule counts for a cell only where its candidate entry names that cell\n")
    _write(root, "tools/rule_programme.py", "x = 2\n")
    _write(root, "scripts/run_thing.py")
    _write(root, "scripts/shared_name.py")
    _write(root, "shared_name.py")                       # collides with scripts/
    _git(root, "add", ".gitignore", "conftest.py", "adaptive_apex", "tools",
         "scripts", "shared_name.py")
    _write(root, "throwaway_new.py")                     # written, not yet added
    _write(root, "scratch.local.py")                     # git-ignored at the root
    return root


def _states(text: str, root: Path) -> dict:
    return {ps.token: ps for ps in path_states(text, root)}


# --------------------------------------------------------------------------
# CL-397 — a root file cited by its bare name
# --------------------------------------------------------------------------

def test_plant_cl397_a_tracked_root_file_cited_bare_resolves(repo):
    """RED before the fix: `conftest.py` read MISSING."""
    s = _states("cites `conftest.py`", repo)
    assert s["conftest.py"].state == EVIDENCE
    assert s["conftest.py"].rel == "conftest.py"
    assert unresolvable_paths("cites `conftest.py`", repo) == ()


def test_twin_cl397_a_bare_name_with_no_file_anywhere_stays_missing(repo):
    assert _states("`nowhere_at_all.py`", repo)["nowhere_at_all.py"].state == MISSING


def test_twin_cl397_root_files_get_the_same_git_judgement_as_any_evidence(repo):
    s = _states("`throwaway_new.py` and `scratch.local.py`", repo)
    assert s["throwaway_new.py"].state == UNTRACKED      # resolves: commit it with the addendum
    assert s["scratch.local.py"].state == IGNORED        # refused: no clone carries it
    assert unresolvable_paths("`throwaway_new.py` `scratch.local.py`", repo) == (
        "scratch.local.py",)


def test_twin_cl397_a_root_file_sharing_a_code_basename_is_ambiguous(repo):
    """Two carried files answer to one bare name; the reader never picks.
    `resolve_code_path` keeps its code-root answer (done_index credits by it)."""
    ps = _states("`shared_name.py`", repo)["shared_name.py"]
    assert ps.state == AMBIGUOUS
    assert set(ps.candidates) == {"scripts/shared_name.py", "shared_name.py"}
    assert cc.resolve_code_path("shared_name.py", repo) == "scripts/shared_name.py"


def test_twin_cl397_a_bare_code_basename_is_still_code(repo):
    assert _states("`run_thing.py`", repo)["run_thing.py"].state == CODE


def test_cl397_the_live_ledger_instance_resolves():
    """Addenda 879, 1079, 1163, 1190 and 1229 cite the repository's own
    `conftest.py`."""
    hits = [a for a in cc.split_addenda(cc.ledger_text())
            if a.number in (879, 1079, 1163, 1190, 1229) and "`conftest.py`" in a.text]
    assert hits, "the measured instance is no longer in the ledger"
    for a in hits:
        assert "conftest.py" not in unresolvable_paths(a.text), a.number


# --------------------------------------------------------------------------
# CL-581 — struck text is retracted, not cited
# --------------------------------------------------------------------------

#: Addendum 1100's sentence in the form its corrector first tried: the
#: ambiguous bare name struck in place, the full path written beside it.
STRUCK_1100 = ("Today: ~~`rule_programme.py`~~ "
               "`adaptive_apex/research/rule_programme.py` says *\"A rule counts "
               "for a cell only where its candidate entry names that cell\"*.")


def test_plant_cl581_a_struck_ambiguous_citation_is_not_refused(repo):
    """RED before the fix: the struck token still read AMBIGUOUS."""
    assert unresolvable_paths(STRUCK_1100, repo) == ()
    s = _states(STRUCK_1100, repo)
    assert s["rule_programme.py"].struck                 # named, not hidden
    assert s["rule_programme.py"].state == AMBIGUOUS     # and what it names
    assert s["adaptive_apex/research/rule_programme.py"].state == CODE


def test_twin_cl581_the_same_token_unstruck_is_still_refused(repo):
    text = STRUCK_1100.replace("~~`rule_programme.py`~~", "`rule_programme.py`")
    assert unresolvable_paths(text, repo) == ("rule_programme.py",)


def test_twin_cl581_a_token_struck_once_and_cited_live_once_is_judged(repo):
    text = "~~`rule_programme.py`~~ then later `rule_programme.py` again"
    assert unresolvable_paths(text, repo) == ("rule_programme.py",)


def test_twin_cl581_a_new_paragraph_ends_a_strike(repo):
    """GFM: 'a new paragraph will cause strikethrough parsing to cease'."""
    text = "~~an opened strike\n\n`missing_after_blank.py`~~"
    assert unresolvable_paths(text, repo) == ("missing_after_blank.py",)


def test_twin_cl581_three_tildes_are_not_a_strike(repo):
    """GFM: 'Three or more tildes do not create a strikethrough'."""
    text = "~~~`missing_in_fence.py`~~~"
    assert unresolvable_paths(text, repo) == ("missing_in_fence.py",)


def test_twin_cl581_tildes_inside_a_code_span_are_not_a_delimiter(repo):
    """Addendum 919 carries a lone `~~` inside backticks; it must not pair with
    a later strike and swallow the citations between them."""
    text = ("it accepted `~~R-CC-1 RATIFIED by Hussain` once; "
            "`missing_between.py` and ~~old words~~ after")
    assert unresolvable_paths(text, repo) == ("missing_between.py",)


def test_cl581_a_struck_path_or_quote_is_no_basis_for_verified(repo):
    """The mechanism beyond the check: a retracted citation cannot VERIFY."""
    quote = "A rule counts for a cell only where its candidate entry names that cell"
    struck_path = Addendum(999, "## Addendum 999", f'~~`adaptive_apex/research/rule_programme.py`~~ says *"{quote}"*', 1)
    struck_quote = Addendum(999, "## Addendum 999", f'`adaptive_apex/research/rule_programme.py` says ~~*"{quote}"*~~', 1)
    live = Addendum(999, "## Addendum 999", f'`adaptive_apex/research/rule_programme.py` says *"{quote}"*', 1)
    assert verify(live, repo).state == "VERIFIED"
    assert verify(struck_path, repo).state == "EXEMPT"
    assert verify(struck_quote, repo).state == "UNVERIFIED"


def test_cl581_live_text_keeps_every_offset_and_newline():
    text = "a ~~b\nc~~ d `~~e` f"
    live = cc.live_text(text)
    assert len(live) == len(text) and live.count("\n") == 1
    assert "b" not in live and "c" not in live.replace("`~~e`", "")
    assert "`~~e`" in live
