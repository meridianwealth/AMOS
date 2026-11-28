"""F146 / CL-603: a citation under a junctioned folder resolves.

Every clean close worktree since CL-599, and every release, carries `artifacts/`
as a junction onto the live tree. `citation_check._evidence_rel` checked
containment with `resolve()`, which follows the junction OUT of the tree, so a
tracked, present file read MISSING. The plant builds that shape for real with
the estate's own `release.make_junction`; the twins hold the `../` guard.
"""
from pathlib import Path

import pytest

from adaptive_apex.governance import citation_check as CC
from adaptive_apex.governance import release as RL


@pytest.fixture
def tree(tmp_path):
    root = tmp_path / "wt"
    live = tmp_path / "live_artifacts"
    (live / "sitting").mkdir(parents=True)
    (live / "sitting" / "sim.py").write_text("x = 1\n", encoding="utf-8")
    (tmp_path / "outside.py").write_text("y = 2\n", encoding="utf-8")
    (root / "scripts").mkdir(parents=True)
    (root / "scripts" / "gate.py").write_text("z = 3\n", encoding="utf-8")
    RL.make_junction(root / "artifacts", live)
    return root


def test_plant_a_file_under_a_junction_resolves(tree):
    assert (tree / "artifacts" / "sitting" / "sim.py").is_file()
    assert CC._evidence_rel("artifacts/sitting/sim.py", tree) == "artifacts/sitting/sim.py"


def test_twin_a_plain_file_still_resolves(tree):
    assert CC._evidence_rel("scripts/gate.py", tree) == "scripts/gate.py"


def test_twin_a_missing_file_under_the_junction_is_none(tree):
    assert CC._evidence_rel("artifacts/sitting/absent.py", tree) is None


@pytest.mark.parametrize("tok", ["../outside.py", "artifacts/../../outside.py", "scripts/../../outside.py"])
def test_twin_dotdot_out_of_the_root_is_refused(tree, tok):
    assert (tree / tok).resolve().is_file()            # the file really exists outside
    assert CC._evidence_rel(tok, tree) is None


def test_twin_an_absolute_token_is_refused(tree):
    tok = str((tree.parent / "outside.py")).replace("\\", "/")
    assert CC._evidence_rel(tok, tree) is None


def test_twin_dotdot_inside_the_root_folds_and_resolves(tree):
    assert CC._evidence_rel("artifacts/../scripts/gate.py", tree) == "scripts/gate.py"


def test_path_states_no_longer_reads_the_junctioned_citation_missing(tree):
    """The tmp tree is no git repository, so the tracked/ignored step reads
    UNJUDGED; what CL-603 changes is that the file is FOUND, never MISSING."""
    (ps,) = CC.path_states("`artifacts/sitting/sim.py`", repo_root=tree)
    assert ps.state != CC.MISSING and ps.rel == "artifacts/sitting/sim.py", ps
