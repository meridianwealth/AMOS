"""F48 / CL-148: the ledger's commit path refuses an addendum whose cited
evidence the commit would not hold.

Every case is a real git repository in a temporary directory, because the
judgement is git's (index, ignore rules, HEAD's tree) and a fake would test
the fake. `adaptive_apex/governance/ledger_stage.py` carries the reasoning;
research/R-F48-cited-evidence-unstaged.md the measurements.
"""

from __future__ import annotations

import importlib.util
import subprocess
from pathlib import Path

import pytest

from adaptive_apex.governance import git_env
from adaptive_apex.governance.ledger_stage import (evidence_not_in_commit,
                                                   prove_stageable)

REPO = Path(__file__).resolve().parents[1]
SEAMS = "\nRULINGS: none.\nFILES: as cited.\n"


def _git(root: Path, *args: str) -> str:
    return subprocess.run(["git", "-C", str(root), *args], check=True,
                          capture_output=True, env=git_env.scrubbed()).stdout.decode("utf-8")


def _put(root: Path, rel: str, body: str = "x = 1\n") -> None:
    f = root / rel
    f.parent.mkdir(parents=True, exist_ok=True)
    f.write_text(body, encoding="utf-8")


def _add(n: int, body: str) -> str:
    return f"\n## Addendum {n} — test {n} (2026-10-08)\n\n{body}\n{SEAMS}"


HEAD_LEDGER = "# Ledger\n" + _add(500, "The first. Cites `scripts/old.py`.")


@pytest.fixture
def repo(tmp_path):
    root = tmp_path / "r"
    root.mkdir()
    _git(root, "init", "-q")
    _git(root, "config", "user.email", "t@t")
    _git(root, "config", "user.name", "t")
    _put(root, ".gitignore", "data/\n*.local.py\n")
    _put(root, "scripts/old.py")
    _put(root, "MILESTONE_LEDGER.md", HEAD_LEDGER)
    _git(root, "add", ".")
    _git(root, "commit", "-q", "-m", "head")
    return root


def _judge(root, wt, **kw):
    return evidence_not_in_commit(HEAD_LEDGER, wt, root, **kw)


def test_my_addendum_citing_an_untracked_file_is_refused_until_passed(repo):
    _put(repo, "scripts/mc_new.py")
    wt = HEAD_LEDGER + _add(501, "Gate `scripts/mc_new.py`.")
    v = _judge(repo, wt, mine=(501,))
    assert not v.ok and [c.rel for c in v.refused] == ["scripts/mc_new.py"]
    assert v.refused[0].mine and "pass them as paths" in v.reasons[0]
    assert _judge(repo, wt, mine=(501,), also_staged=("scripts/mc_new.py",)).ok


def test_a_file_already_in_the_index_is_in_the_commit(repo):
    _put(repo, "scripts/mc_new.py")
    _git(repo, "add", "scripts/mc_new.py")
    assert _judge(repo, HEAD_LEDGER + _add(501, "`scripts/mc_new.py`"),
                  mine=(501,)).ok


def test_an_untracked_CODE_ROOT_file_is_caught_where_path_states_reads_CODE(repo):
    """The blind spot the fault row did not see: `path_states` judges
    tracked-ness only outside the code roots. Bare basename too."""
    from adaptive_apex.governance.citation_check import path_states
    _put(repo, "adaptive_apex/research/sim_new.py")
    text = "`adaptive_apex/research/sim_new.py` and `sim_new.py`"
    assert {p.state for p in path_states(text, repo)} == {"CODE"}
    v = _judge(repo, HEAD_LEDGER + _add(501, text), mine=(501,))
    # one entry per (addendum, file): the two spellings name one file
    assert [(c.rel, c.token) for c in v.refused] == [
        ("adaptive_apex/research/sim_new.py", "adaptive_apex/research/sim_new.py")]


def test_a_tracked_style_store_under_data_is_judged_like_any_file(repo):
    """`data/` is not ignored wholesale in this estate (500+ stores are
    tracked); only what `.gitignore` names is exempt. Found on the live tree
    when 657 and 660 each cited an untracked store."""
    _put(repo, "data/x_runs/mc_new.json", "{}\n")
    (repo / ".gitignore").write_text("data/cache/\n", encoding="utf-8")
    _put(repo, "data/cache/c.json", "{}\n")
    v = _judge(repo, HEAD_LEDGER + _add(
        501, "`data/x_runs/mc_new.json` and `data/cache/c.json`"), mine=(501,))
    assert [c.rel for c in v.refused] == ["data/x_runs/mc_new.json"]


def test_non_py_evidence_is_read_too(repo):
    _put(repo, "research/R-new.md", "# note\n")
    _put(repo, "artifacts/mc_new.json", "{}\n")
    v = _judge(repo, HEAD_LEDGER + _add(
        501, "`research/R-new.md`, `artifacts/mc_new.json:3`"), mine=(501,))
    assert {c.rel for c in v.refused} == {"research/R-new.md",
                                          "artifacts/mc_new.json"}


@pytest.mark.parametrize("cite", ["`data/store.jsonl`", "`scripts/x.local.py`",
                                  "`zipline/finance/commission.py`",
                                  "`../outside.py`", "`scripts/never_written.py`"])
def test_ignored_missing_and_outside_files_are_not_this_checks_to_refuse(repo, cite):
    _put(repo, "data/store.jsonl", "{}\n")
    _put(repo, "scripts/x.local.py")
    _put(repo.parent, "outside.py")
    assert _judge(repo, HEAD_LEDGER + _add(501, cite), mine=(501,)).ok


def test_a_peers_addendum_refuses_until_named_and_the_name_is_recorded(repo):
    _put(repo, "scripts/mc_peer.py")
    wt = HEAD_LEDGER + _add(501, "`scripts/mc_peer.py`")
    v = _judge(repo, wt, mine=())
    assert not v.ok and not v.refused[0].mine and "travelling" in v.reasons[0]
    v = _judge(repo, wt, mine=(), allow=(501,))
    assert v.ok and [c.rel for c in v.allowed] == ["scripts/mc_peer.py"]


def test_naming_cannot_excuse_your_own_addendum(repo):
    _put(repo, "scripts/mc_new.py")
    v = _judge(repo, HEAD_LEDGER + _add(501, "`scripts/mc_new.py`"),
               mine=(501,), allow=(501,))
    assert not v.ok and v.refused[0].mine and not v.allowed


def test_a_note_inside_an_existing_block_is_carried_text(repo):
    _put(repo, "scripts/mc_note.py")
    wt = HEAD_LEDGER.replace("Cites `scripts/old.py`.",
                             "Cites `scripts/old.py`.\n\n*Dated note:* "
                             "`scripts/mc_note.py`.")
    assert not _judge(repo, wt).ok                       # a peer's note
    assert _judge(repo, wt, allow=(500,)).ok
    v = _judge(repo, wt, notes_under=(500,))             # my note
    assert not v.ok and v.refused[0].mine


def test_heads_own_debt_is_named_and_a_re_citation_of_it_is_not_refused(repo):
    """An orphan HEAD already carries is advice on every stage; citing it
    again creates no NEW absence, so it is named (`recited`), not refused —
    the deadlock the live tree showed on the day (addendum 653)."""
    _put(repo, "scripts/orphan.py")
    head = HEAD_LEDGER + _add(501, "`scripts/orphan.py`")
    wt = head + _add(502, "Does not duplicate `scripts/orphan.py`.")
    v = evidence_not_in_commit(head, wt, repo, mine=(502,))
    assert v.ok and not v.refused
    assert [(c.number, c.rel) for c in v.head_debt] == [(501, "scripts/orphan.py")]
    assert [(c.number, c.rel) for c in v.recited] == [(502, "scripts/orphan.py")]
    # staging the orphan mends the debt
    assert not evidence_not_in_commit(head, wt, repo, mine=(502,),
                                      also_staged=("scripts/orphan.py",)).head_debt


def test_old_addenda_are_not_re_judged(repo):
    """A file HEAD's ledger cites and HEAD holds is fine; only CARRIED text
    is judged, so an unchanged old addendum can never refuse a commit."""
    assert _judge(repo, HEAD_LEDGER + _add(501, "no citation")).ok


def test_the_text_proof_is_unchanged_by_the_lift(repo):
    """`prove_stageable` now reads new addenda through `_new_addenda`; the
    same three readings hold (peer travels, mine found, corrected heading
    is not new)."""
    wt = HEAD_LEDGER + _add(501, "mine") + _add(502, "peer")
    v = prove_stageable(HEAD_LEDGER, wt, mine=(501,))
    assert v.ok and v.mine == (501,) and [n for n, _ in v.travelling] == [502]


def _stager(monkeypatch, root):
    spec = importlib.util.spec_from_file_location(
        "stage_ledger_f48", REPO / "tools" / "stage_ledger.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    monkeypatch.setattr(mod, "REPO_ROOT", root)
    return mod


def test_the_stager_refuses_and_stages_nothing(repo, monkeypatch, capsys):
    _put(repo, "scripts/mc_new.py")
    _put(repo, "MILESTONE_LEDGER.md", HEAD_LEDGER + _add(501, "`scripts/mc_new.py`"))
    mod = _stager(monkeypatch, repo)
    assert mod.main(["--mine", "501"]) == 1
    out = capsys.readouterr().out
    assert "CITED EVIDENCE NOT IN THIS COMMIT: 1 refused" in out
    assert "yours addendum 501: scripts/mc_new.py" in out
    assert _git(repo, "diff", "--cached", "--name-only") == ""


def test_the_stager_stages_the_ledger_with_its_evidence(repo, monkeypatch, capsys):
    _put(repo, "scripts/mc_new.py")
    _put(repo, "MILESTONE_LEDGER.md", HEAD_LEDGER + _add(501, "`scripts/mc_new.py`"))
    mod = _stager(monkeypatch, repo)
    assert mod.main(["--mine", "501", "scripts/mc_new.py"]) == 0
    staged = set(_git(repo, "diff", "--cached", "--name-only").split())
    assert staged == {"MILESTONE_LEDGER.md", "scripts/mc_new.py"}


def test_the_stager_prints_a_paste_line_for_a_named_peer(repo, monkeypatch, capsys):
    _put(repo, "scripts/mc_peer.py")
    _put(repo, "MILESTONE_LEDGER.md", HEAD_LEDGER + _add(501, "`scripts/mc_peer.py`"))
    mod = _stager(monkeypatch, repo)
    assert mod.main(["--allow-unstaged-evidence", "501"]) == 0
    out = capsys.readouterr().out
    assert ("paste: Travels WITHOUT its cited files, named by the committer: "
            "addendum 501 (scripts/mc_peer.py).") in out


# ---- F48 / CL-173: a committed file the INDEX deletes -----------------------
# The fault row (CL-173) read the shared index as the wrong tree. Routed (R4
# step 4, who consumes the verdict): the stager's index IS the next plain
# commit, so a cited HEAD file the index lacks is a staged DELETION the
# commit would make — refusing is right, the reason and the remedy were not.
# The commit route (`tools/safe_commit.py`) judges HEAD's tree plus its paths
# and never meets it. research/R-CL173-stale-index-evidence.md.

def test_cl173_plant_a_named_peer_cannot_carry_a_cited_file_the_index_deletes(repo):
    """RED plant: a peer's addendum, NAMED, cites a committed file the index
    has a staged deletion of. Before CL-173 it went to `allowed`, so the
    commit passed and DELETED the evidence while recording it as travelling
    without its basis."""
    _git(repo, "rm", "--cached", "-q", "scripts/old.py")
    wt = HEAD_LEDGER + _add(501, "Re-reads `scripts/old.py`.")
    v = _judge(repo, wt, allow=(501,))
    assert not v.ok
    assert [c.rel for c in v.deleted] == ["scripts/old.py"]
    assert v.allowed == () and v.refused == ()
    assert any("DELETE" in r and "git reset -q --" in r for r in v.reasons)
    assert not any("--allow-unstaged-evidence" in r for r in v.reasons)


def test_cl173_twin_the_same_citation_with_a_whole_index_passes(repo):
    """GREEN twin: the same path, the same named peer, a healthy index."""
    wt = HEAD_LEDGER + _add(501, "Re-reads `scripts/old.py`.")
    v = _judge(repo, wt, allow=(501,))
    assert v.ok and v.deleted == () and v.refused == ()


def test_cl173_my_own_deleted_citation_is_refused_with_the_restore_remedy(repo):
    _git(repo, "rm", "--cached", "-q", "scripts/old.py")
    v = _judge(repo, HEAD_LEDGER + _add(501, "`scripts/old.py`"), mine=(501,))
    assert not v.ok and [c.mine for c in v.deleted] == [True]
    assert not any("pass them as paths" in r for r in v.reasons)


def test_cl173_the_commit_routes_tree_cannot_be_refused_by_a_stale_index(repo):
    """`safe_commit.ledger_reasons` passes HEAD's tree as `index`: a stale
    shared index never decides it (the route's commit is HEAD + its paths)."""
    _git(repo, "rm", "--cached", "-q", "scripts/old.py")
    tree = _git(repo, "ls-tree", "-r", "--name-only", "HEAD").split()
    v = _judge(repo, HEAD_LEDGER + _add(501, "`scripts/old.py`"),
               mine=(501,), index=tree)
    assert v.ok and v.deleted == ()


def test_cl173_the_stager_names_the_deletion_and_every_uncited_one(repo, monkeypatch, capsys):
    _put(repo, "scripts/other.py")
    _git(repo, "add", "scripts/other.py")
    _git(repo, "commit", "-q", "-m", "other")
    _git(repo, "rm", "--cached", "-q", "scripts/old.py", "scripts/other.py")
    _put(repo, "MILESTONE_LEDGER.md", HEAD_LEDGER + _add(501, "`scripts/old.py`"))
    mod = _stager(monkeypatch, repo)
    assert mod.main(["--mine", "501"]) == 1
    out = capsys.readouterr().out
    assert "WOULD DELETE COMMITTED EVIDENCE: 1" in out
    assert "yours addendum 501: scripts/old.py" in out
    assert "STAGED DELETIONS YOU DID NOT PASS: 2" in out
    assert "scripts/other.py" in out
    staged = _git(repo, "diff", "--cached", "--name-status").split()
    assert "MILESTONE_LEDGER.md" not in staged
