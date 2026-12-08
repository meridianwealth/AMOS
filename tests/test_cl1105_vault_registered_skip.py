"""F104 / CL-1105: the vault's push reads its registered ids from the CODE repo's committed cluster table.

Hussain, 2026-12-08, option (a): extend R-CL1073-2's registered-id skip to the vault target, the cluster keys read
from the code repo's committed `tools/fold_clusters.py` at the head being pushed for the repo. Still assignment-kind
only, still an exact sha256 match, still fails CLOSED (an absent or unreadable table skips nothing). The vault has no
`tools/fold_clusters.py`, so before this its skip set was always empty and the vault's own CL-1073 row, which quotes
the test constant, refused every night from 2026-12-06 (data/governance/backup/runs.jsonl, refusals.vault).

Planted names and values are built at runtime, so this file is not itself a G4 hit.
"""
from __future__ import annotations

import importlib.util
import pathlib
import subprocess

import pytest

from adaptive_apex.governance import backup as B

NAME = "ALONE" + "_KEY"
REG = "F" + "777-REGISTERED-ESTATE-CLUSTER"        # registered in the CODE repo's table
UNREG = "F" + "778-NEVER-REGISTERED-CLUSTER"       # cluster-shaped, registered nowhere
URL = "git@example.invalid:vault.git"
REF = "refs/heads/master"
CODE_REF = "refs/heads/m14/trunk"


def _git(repo, *a):
    from adaptive_apex.governance import git_env as GE
    return subprocess.run(["git", "-C", str(repo), *a], capture_output=True, text=True, check=True,
                          env=GE.scratch_env(repo)).stdout.strip()


def _init(r, branch):
    r.mkdir()
    _git(r, "init", "-q", "-b", branch)
    _git(r, "config", "user.email", "t@e.st")
    _git(r, "config", "user.name", "t")


@pytest.fixture
def code(tmp_path):
    """The code repo: the one cluster table, committed on the ref the repo target pushes."""
    r = tmp_path / "code"
    _init(r, "m14/trunk")
    (r / "tools").mkdir()
    (r / "tools" / "fold_clusters.py").write_text("CLUSTERS = (\n    Cluster(key=%r),\n)\n" % REG,
                                                  encoding="utf-8")
    _git(r, "add", "-A")
    _git(r, "commit", "-q", "-m", "table")
    return r


@pytest.fixture
def vault(tmp_path):
    """A vault-shaped repo: notes only, NO tools/fold_clusters.py, a declared remote."""
    r = tmp_path / "vault"
    _init(r, "master")
    (r / "05-build").mkdir()
    (r / "05-build" / "open-items.md").write_text("| CL-1 | a row |\n", encoding="utf-8")
    _git(r, "add", "-A")
    _git(r, "commit", "-q", "-m", "base")
    _git(r, "remote", "add", "origin", URL)
    return r


def _plant(vault, value):
    """A register row that quotes an assignment of `value`, as the vault's CL-1073 row did."""
    base = _git(vault, "rev-parse", "HEAD")
    p = vault / "05-build" / "open-items.md"
    p.write_text(p.read_text(encoding="utf-8") + '| CL-2 | quotes `%s = "%s"` |\n' % (NAME, value),
                 encoding="utf-8")
    _git(vault, "add", "-A")
    _git(vault, "commit", "-q", "-m", "row")
    return base


def _guard(vault, base, **kw):
    t = B.Target("vault", str(vault), "origin", URL, REF)
    return B.guard(str(vault), t, base, allowed=[t], fsck=False, **kw)


def _g4(g):
    return [f for f in g.findings if f.code == "G4"]


# ------------------------------------------------------------------ the plant and its twin
def test_plant_a_registered_key_in_the_vault_is_skipped_by_the_code_repos_table(code, vault):
    """RED on HEAD (guard takes no registry): the CL-1105 nights. GREEN: skipped and recorded, no value."""
    base = _plant(vault, REG)
    g = _guard(vault, base, registry=(str(code), CODE_REF))
    assert _g4(g) == [] and g.ok
    assert len(g.acknowledged) == 1
    a = g.acknowledged[0]
    assert a["by"] == "registered_id" and a["path"] == "05-build/open-items.md" and a["kind"] == "assignment"
    assert REG not in repr(a)


def test_twin_without_a_registry_the_vault_still_fails_closed(vault):
    """Today's behaviour kept as the default: the vault's own table is absent, so nothing is skipped."""
    base = _plant(vault, REG)
    assert _g4(_guard(vault, base))


def test_an_unregistered_cluster_shaped_value_still_refuses(code, vault):
    base = _plant(vault, UNREG)
    assert _g4(_guard(vault, base, registry=(str(code), CODE_REF)))


@pytest.mark.parametrize("which", ["no-repo", "no-ref", "no-table"])
def test_an_unreadable_registry_fails_closed(code, vault, tmp_path, which):
    base = _plant(vault, REG)
    reg = {"no-repo": (str(tmp_path / "absent"), CODE_REF),
           "no-ref": (str(code), "refs/heads/never"),
           "no-table": (str(vault), REF)}[which]
    assert _g4(_guard(vault, base, registry=reg))


def test_the_table_is_read_at_the_named_head_not_the_working_copy(code, vault):
    """An uncommitted edit adding a key to the code repo's table registers nothing."""
    base = _plant(vault, UNREG)
    p = code / "tools" / "fold_clusters.py"
    p.write_text("CLUSTERS = (\n    Cluster(key=%r),\n    Cluster(key=%r),\n)\n" % (REG, UNREG), encoding="utf-8")
    assert _g4(_guard(vault, base, registry=(str(code), CODE_REF)))


def test_a_private_key_in_the_vault_is_never_skipped_by_registration(code, vault):
    base = _git(vault, "rev-parse", "HEAD")
    (vault / "k.md").write_text("-----BEGIN " + "RSA PRIVATE KEY-----\n", encoding="utf-8")
    _git(vault, "add", "-A")
    _git(vault, "commit", "-q", "-m", "k")
    assert _g4(_guard(vault, base, registry=(str(code), CODE_REF)))


# ------------------------------------------------------------------ the nightly's wiring
def _run_backup():
    p = pathlib.Path(__file__).resolve().parents[1] / "scripts" / "run_backup.py"
    spec = importlib.util.spec_from_file_location("run_backup_cl1105", p)
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


def test_the_nightly_points_the_vault_at_the_repo_targets_pushed_head():
    rb = _run_backup()
    ts = rb.targets("LIVE", "VAULT")
    repo = next(t for t in ts if t.name == "repo")
    assert rb.code_registry(ts, "vault") == ("LIVE", repo.ref)
    assert rb.code_registry(ts, "repo") is None          # the repo reads its own head, as CL-1073 built
    assert rb.code_registry([t for t in ts if t.name != "repo"], "vault") is None   # no code target: closed
