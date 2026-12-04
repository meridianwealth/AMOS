"""F58 / CL-1074 — a live store under a Windows-reserved folder name
(`data/aux/`) must reach the evidence snapshot's TREE, not only its manifest.

The fault (vault `05-build/open-items.md`, CL-1074): git for Windows prints
"Ignoring path live-stores/data/aux/..." and exits 0, so every snapshot listed
the two aux stores in MANIFEST.json while its tree held neither; the blobs
were left unreachable and git's gc pruned them; `holds` read the manifest only
and said HELD. Measured on the live tree's branch 2026-12-04.

The plant is the fault on its own path, and the twin the same path with an
ordinary folder name.
"""

from __future__ import annotations

import json
import os
import subprocess
import sys
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO))

from adaptive_apex.governance import git_env  # noqa: E402
from adaptive_apex.governance import evidence_snapshot as ES  # noqa: E402
from adaptive_apex.governance import live_stores as LS  # noqa: E402

AUX = "data/aux/attempts.jsonl"
PLAIN = "data/trials/kc4_pool.jsonl"


def git(d, *a, inp=None):
    return subprocess.run(["git", "-C", str(d), *a], capture_output=True, text=True,
                          input=inp, env=git_env.scrubbed())


@pytest.fixture
def repo(tmp_path):
    d = tmp_path / "r"
    d.mkdir()
    git(d, "init", "-q", "-b", "main")
    git(d, "config", "user.email", "t@t")
    git(d, "config", "user.name", "t")
    git(d, "config", "core.autocrlf", "false")
    for rel in (AUX, PLAIN):
        (d / rel).parent.mkdir(parents=True, exist_ok=True)
        (d / rel).write_bytes(b"".join(b'{"i":%d}\n' % i for i in range(4)))
    (d / "code.py").write_text("x = 1\n")
    git(d, "add", "code.py")
    git(d, "commit", "-qm", "base")
    return d


def _tree(repo, commit):
    return set(git(repo, "ls-tree", "-r", "--name-only", commit).stdout.splitlines())


def test_both_stores_are_snapshot_class():
    assert LS.snapshotted(AUX) and LS.snapshotted(PLAIN)


def test_the_tree_path_marks_only_a_reserved_component():
    assert ES.tree_path(PLAIN) == ES.PREFIX + PLAIN
    assert ES.tree_path(AUX) == ES.PREFIX + "data/_rn_aux/attempts.jsonl"
    assert ES.tree_path("data/x/nul.jsonl") == ES.PREFIX + "data/x/_rn_nul.jsonl"
    assert ES.tree_path("data/auxiliary/a.jsonl") == ES.PREFIX + "data/auxiliary/a.jsonl"
    assert ES.tree_path("data/COM1/a.jsonl") == ES.PREFIX + "data/_rn_COM1/a.jsonl"
    assert ES.tree_path("data/lpt0/a.jsonl") == ES.PREFIX + "data/_rn_lpt0/a.jsonl"
    assert ES.tree_path("data/com10/a.jsonl") == ES.PREFIX + "data/com10/a.jsonl"


# ------------------------------------------------------------------ the plant and the twin
def test_cl1074_plant_a_reserved_name_store_is_in_the_snapshot_tree(repo):
    """RED on the unfixed code on Windows: the tree lacks the store, while
    `holds` vouches for it from the manifest."""
    s = ES.take(str(repo), "2026-12-04", paths=[AUX])
    entry = ES.manifest(str(repo), s.commit)[AUX]
    where = entry.get("tree") or ES.PREFIX + AUX
    assert where in _tree(repo, s.commit), "the manifest claims a store its tree does not hold"
    assert git(repo, "cat-file", "-t", entry["blob"]).stdout.strip() == "blob"
    assert ES.holds(str(repo), s.commit, AUX)


def test_cl1074_twin_an_ordinary_store_is_in_the_snapshot_tree(repo):
    s = ES.take(str(repo), "2026-12-04", paths=[PLAIN])
    assert ES.PREFIX + PLAIN in _tree(repo, s.commit)
    assert ES.holds(str(repo), s.commit, PLAIN)
    assert "tree" not in ES.manifest(str(repo), s.commit)[PLAIN]   # no mark where none is needed


# ------------------------------------------------------------------ the general guard
def _hole(repo):
    """A snapshot as the old writer left it: the manifest lists AUX with its
    blob, the tree does not hold it (built by plumbing, so on any OS)."""
    s = ES.take(str(repo), "2026-12-04", paths=[PLAIN])
    meta = ES.manifest_meta(str(repo), s.commit)
    data = (repo / AUX).read_bytes()
    blob = git(repo, "hash-object", "-w", "--stdin", inp=data.decode()).stdout.strip()
    meta["stores"][AUX] = {"class": LS.classify(AUX), "captured_on": "2026-12-04",
                           "bytes": len(data), "rows": data.count(b"\n"),
                           "sha256": "x", "blob": blob}
    man = git(repo, "hash-object", "-w", "--stdin",
              inp=json.dumps(meta, indent=1, sort_keys=True) + "\n").stdout.strip()
    idx = str(repo.parent / "idx")
    env = {**git_env.scrubbed(), "GIT_INDEX_FILE": idx}
    subprocess.run(["git", "-C", str(repo), "read-tree", s.commit], env=env, check=True)
    subprocess.run(["git", "-C", str(repo), "update-index", "--add", "--cacheinfo",
                    f"100644,{man},{ES.MANIFEST}"], env=env, check=True)
    tree = subprocess.run(["git", "-C", str(repo), "write-tree"], env=env, capture_output=True,
                          text=True, check=True).stdout.strip()
    c = git(repo, "commit-tree", tree, "-p", s.commit, inp="hole\n").stdout.strip()
    git(repo, "update-ref", ES.REF, c, s.commit)
    return c


def test_a_manifest_entry_the_tree_does_not_hold_is_not_held(repo):
    c = _hole(repo)
    assert AUX in ES.manifest(str(repo), c)
    assert ES.holds(str(repo), c, AUX) is None


def test_the_next_take_heals_the_hole_even_when_it_names_another_store(repo):
    c = _hole(repo)
    (repo / PLAIN).write_bytes((repo / PLAIN).read_bytes() + b'{"g":1}\n')
    s = ES.take(str(repo), "2026-12-05", paths=[PLAIN])
    assert s.parent == c and AUX in s.captured
    assert ES.holds(str(repo), s.commit, AUX)
    assert ES.tree_path(AUX) in _tree(repo, s.commit)


def test_a_write_that_drops_a_path_is_refused_and_the_ref_does_not_move(repo, monkeypatch):
    """Whatever git drops in future, the snapshot proves its tree before the
    ref moves."""
    s0 = ES.take(str(repo), "2026-12-04", paths=[PLAIN])
    (repo / PLAIN).write_bytes((repo / PLAIN).read_bytes() + b'{"g":1}\n')
    real = ES._git

    def dropping(r, *args, **kw):
        if args[:2] == ("update-index", "--add"):
            kw = dict(kw)
            kw["inp"] = b"\n".join(ln for ln in kw["inp"].split(b"\n")
                                   if ln and b"kc4_pool" not in ln) + b"\n"
        return real(r, *args, **kw)

    monkeypatch.setattr(ES, "_git", dropping)
    with pytest.raises(ES.SnapshotError, match="does not hold what the manifest claims"):
        ES.take(str(repo), "2026-12-05", paths=[PLAIN])
    assert ES.newest(str(repo)) == s0.commit


def test_restore_reads_the_marked_path(repo, tmp_path):
    s = ES.take(str(repo), "2026-12-04", paths=[AUX])
    out = tmp_path / "out.jsonl"
    ES.restore_to(str(repo), s.commit, AUX, str(out))
    assert out.read_bytes() == (repo / AUX).read_bytes()
