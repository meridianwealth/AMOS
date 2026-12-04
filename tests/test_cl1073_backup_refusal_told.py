"""F104 / CL-1073: a refused or failed backup is TOLD (R-CL1073-1, PROVISIONAL), and G4 skips an assignment whose
value is a REGISTERED cluster key and nothing else (R-CL1073-2, PROVISIONAL). research/R-CL1073-g4-refusal-silent.md.

Planted names and values are built at runtime, so this file is not itself a G4 hit.
"""
from __future__ import annotations

import hashlib
import json
import os
import subprocess

import pytest

from adaptive_apex.alerts import rules as R
from adaptive_apex.governance import backup as B

NOW = 1_800_000_000.0
NAME = "ALONE" + "_KEY"
REG = "F" + "777-REGISTERED-ESTATE-CLUSTER"        # a registered key in the planted table
UNREG = "F" + "778-NEVER-REGISTERED-CLUSTER"       # cluster-shaped, not in the table


def _run(epoch, **kw):
    row = {"kind": "run", "epoch": epoch, "stamp": "2027-01-15", "copy_ok": True, "drill_ok": True,
           "store_drill_ok": True, "remote_drill_ok": True, "refusals": {},
           "pushes": [{"target": "repo", "attempted": True, "pushed": True, "matches": True}]}
    row.update(kw)
    return row


def _refused(epoch, commit="be4a4175e9"):
    return _run(epoch, pushes=[{"target": "repo", "attempted": False, "pushed": False, "refused": True,
                                "secret": True}],
                refusals={"repo": [f"G4 secret pattern added in the outgoing range: ['assignment'] in ['t.py'] "
                                   f"at commits ['{commit}']"]})


def _root(tmp_path, rows):
    p = tmp_path / B.RECORD_REL
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text("".join(json.dumps(r) + "\n" for r in rows), encoding="utf-8")
    return str(tmp_path)


# ------------------------------------------------------------------ R-CL1073-1
def test_p1_a_refused_backup_is_a_p1_candidate(tmp_path):
    cands, _ = R.backup_copy(_root(tmp_path, [_refused(NOW - 3600)]), now=NOW)
    assert len(cands) == 1
    c = cands[0]
    assert c.tier == R.P1 and c.key.startswith("backup:REFUSED:")
    assert any("be4a4175e9" in ln for ln in c.lines)
    assert c.source == B.RECORD_REL.replace(os.sep, "/")


def test_p1_twin_an_ok_backup_is_not_told(tmp_path):
    cands, diags = R.backup_copy(_root(tmp_path, [_run(NOW - 3600)]), now=NOW)
    assert cands == [] and diags == []


def test_one_episode_is_one_key_and_a_new_refusal_is_a_new_key(tmp_path):
    rows, keys = [], set()
    for i in range(5):
        rows.append(_refused(NOW - (5 - i) * 86400 + 3600))
        cands, _ = R.backup_copy(_root(tmp_path, rows), now=NOW - (5 - i - 1) * 86400)
        keys |= {c.key for c in cands}
    assert len(keys) == 1
    rows.append(_refused(NOW - 1800, commit="0123456789"))
    cands, _ = R.backup_copy(_root(tmp_path, rows), now=NOW)
    assert {c.key for c in cands} - keys


def test_stale_keeps_one_key_as_the_hours_grow(tmp_path):
    root = _root(tmp_path, [_run(NOW - 30 * 3600)])
    k1 = {c.key for c in R.backup_copy(root, now=NOW)[0]}
    k2 = {c.key for c in R.backup_copy(root, now=NOW + 5 * 3600)[0]}
    assert len(k1) == 1 and k1 == k2


def test_not_installed_is_silent_and_unreadable_is_a_diagnostic(tmp_path):
    assert R.backup_copy(str(tmp_path / "none"), now=NOW) == ([], [])
    p = tmp_path / B.RECORD_REL
    p.parent.mkdir(parents=True)
    p.write_bytes(b"\xff\xfe {not json")
    cands, diags = R.backup_copy(str(tmp_path), now=NOW)
    assert cands == [] and diags


def test_p3_evaluate_carries_the_backup_candidate(tmp_path):
    root = _root(tmp_path, [_refused(NOW - 3600)])
    cands, _ = R.evaluate(root, now=NOW, day="2027-01-15")
    assert any(c.key.startswith("backup:REFUSED:") for c in cands)


# ------------------------------------------------------------------ R-CL1073-2
def _git(repo, *a):
    from adaptive_apex.governance import git_env as GE
    return subprocess.run(["git", "-C", str(repo), *a], capture_output=True, text=True, check=True,
                          env=GE.scratch_env(repo)).stdout.strip()


@pytest.fixture
def repo(tmp_path):
    r = tmp_path / "r"
    r.mkdir()
    _git(r, "init", "-q", "-b", "main")
    _git(r, "config", "user.email", "t@e.st")
    _git(r, "config", "user.name", "t")
    (r / "tools").mkdir()
    (r / "tools" / "fold_clusters.py").write_text(
        "CLUSTERS = (\n    Cluster(key=%r),\n)\n" % REG, encoding="utf-8")
    (r / "a.txt").write_text("a\n", encoding="utf-8")
    _git(r, "add", "-A")
    _git(r, "commit", "-q", "-m", "base")
    return r


def _add(repo, value):
    base = _git(repo, "rev-parse", "HEAD")
    (repo / "t.py").write_text('%s = "%s"\n' % (NAME, value), encoding="utf-8")
    _git(repo, "add", "-A")
    _git(repo, "commit", "-q", "-m", "plant")
    return base, _git(repo, "rev-parse", "HEAD")


def test_registered_ids_reads_the_table_at_the_rev(repo):
    ids = B.registered_ids(str(repo), "HEAD")
    assert ids == frozenset({hashlib.sha256(REG.encode()).hexdigest()})
    assert B.registered_ids(str(repo), "HEAD~0:nope") == frozenset()


def test_p2_a_registered_key_is_skipped_and_recorded(repo):
    base, new = _add(repo, REG)
    out = []
    f = B._range_findings(str(repo), [new, "--not", base], new, base, 0.5, (), B.ACKNOWLEDGED, out,
                          registered=B.registered_ids(str(repo), new))
    assert not [x for x in f if x.code == "G4"]
    assert out and out[0]["by"] == "registered_id" and out[0]["path"] == "t.py"
    assert not [x for x in B.guard_range(str(repo), base, new) if x.code == "G4"]


def test_p2_twin_an_unregistered_cluster_shaped_value_still_refuses(repo):
    base, new = _add(repo, UNREG)
    assert [x for x in B.guard_range(str(repo), base, new) if x.code == "G4"]


def test_registered_by_is_assignment_only():
    h = B.Hit("c" * 40, ".env", None, "env_file", hashlib.sha256(REG.encode()).hexdigest())
    assert not B.registered_by(h, frozenset({h.value_sha256}))
