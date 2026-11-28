"""CL-304: `HC.governance.commit_route` reads the vault too.

The vault holds the register and the fault log every fold reads, and
`tools/safe_commit.py --repo` routes its commits (CL-241). Before this, the
nightly question read this repository only, so a vault commit made around the
route was seen by nothing. Plant: a vault bypass on the run day reads AMBER;
twin: the same day with every vault commit routed reads GREEN.
"""
from __future__ import annotations

import os
import subprocess

import pytest

from adaptive_apex.governance import git_env
from adaptive_apex.governance import safe_commit as SC
from adaptive_apex.health import commit_route as CR

DAY = "2026-10-17"


def _repo(d):
    os.makedirs(d)
    for a in (("init", "-q", "-b", "main"), ("config", "user.email", "t@t"),
              ("config", "user.name", "t"), ("config", "core.autocrlf", "false"),
              ("config", "commit.gpgsign", "false")):
        subprocess.run(["git", *a], cwd=d, check=True, capture_output=True, env=git_env.scrubbed())
    return d


def _commit(d, name, routed):
    with open(os.path.join(d, name), "w", encoding="utf-8") as fh:
        fh.write(name + "\n")
    env = git_env.scrubbed(GIT_COMMITTER_DATE=f"{DAY}T12:00:00", GIT_AUTHOR_DATE=f"{DAY}T12:00:00")
    subprocess.run(["git", "add", name], cwd=d, check=True, env=env)
    msg = SC.with_route_trailer(name) if routed else name
    subprocess.run(["git", "commit", "-q", "-m", msg], cwd=d, check=True, env=env)


@pytest.fixture
def two(tmp_path):
    estate, vault = _repo(str(tmp_path / "estate")), _repo(str(tmp_path / "vault"))
    _commit(estate, "e1", True)
    _commit(vault, "v1", True)                      # the vault's own adoption point
    return estate, vault


def test_a_vault_bypass_on_the_run_day_reads_amber_and_names_the_vault(two):
    estate, vault = two
    _commit(vault, "v2", False)
    r, _ = CR.commit_route_receipt(DAY, estate, vault=vault)
    assert r.outcome == "AMBER" and "vault:" in r.detail and "v2" in r.detail


def test_every_vault_commit_routed_reads_green(two):
    estate, vault = two
    _commit(vault, "v2", True)
    r, _ = CR.commit_route_receipt(DAY, estate, vault=vault)
    assert r.outcome == "GREEN"


def test_without_a_vault_the_estate_alone_is_read_as_before(two):
    estate, vault = two
    _commit(vault, "v2", False)
    r, _ = CR.commit_route_receipt(DAY, estate, vault=None)
    assert r.outcome == "GREEN" and "vault" not in r.detail


def test_the_shadow_cap_holds_for_the_vault(two):
    estate, vault = two
    _commit(vault, "v2", False)
    r, _ = CR.commit_route_receipt(DAY, estate, shadow=True, vault=vault)
    assert r.outcome != "AMBER" and "would read AMBER" in r.detail
