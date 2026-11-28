"""The clustering correction of 2026-10-08 — CL-166 and the intake rule.

A cluster is a MECHANISM (the owner module of the fix + the gap); file overlap
decides SCHEDULING, never membership (research/R-CLUSTER-INTAKE.md;
scripts/mc_cluster_intake.py). Each rule is pinned both ways on planted
inputs, so nothing here depends on what the live register says today.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parents[1]
if str(REPO) not in sys.path:
    sys.path.insert(0, str(REPO))

from adaptive_apex.governance import fault_intake as FI  # noqa: E402
from tools import fold_clusters as FC  # noqa: E402

OWNER = "adaptive_apex/governance/fault_intake.py"


def draft(**over) -> FI.FaultDraft:
    d = dict(
        fault="**[HEALTH]** a planted fault",
        where=f"`{OWNER}` `validate`; `tools/log_fault.py`",
        today="nothing checks it",
        evidence="measured 2026-10-08: one planted instance",
        why="a row nobody can read is work nobody can pick up",
        owner="eng", needs_ruling="no", fault_class="K00:design",
        class_comment="planted", cluster="F27-FAULT-INTAKE", owner_module=OWNER)
    d.update(over)
    return FI.FaultDraft.from_dict(d)


def codes(d, proposals=()):
    keys = list(FI._cluster_rows((REPO / "tools" / "fold_clusters.py")
                                 .read_text(encoding="utf-8")))
    return {p.code for p in FI.validate(d, cluster_keys=keys,
                                        proposals=list(proposals)) if p.fatal}


NEW = {"key": "F999-PLANTED", "mechanism": "m", "files": [OWNER], "tier": 3}


# ------------------------------------------------------------- owner module

def test_a_draft_naming_its_owner_first_passes():
    assert "OWNER_MODULE" not in codes(draft())
    assert "OWNER_MODULE_NOT_FIRST" not in codes(draft())


def test_a_draft_without_an_owner_module_is_refused():
    assert "OWNER_MODULE" in codes(draft(owner_module=""))


def test_an_owner_module_that_is_not_the_first_path_is_refused():
    assert "OWNER_MODULE_NOT_FIRST" in codes(draft(owner_module="tools/log_fault.py"))


# ------------------------------------------------------ declining a proposal

def test_a_new_cluster_with_no_proposals_needs_no_reason():
    d = draft(cluster=None, new_cluster=NEW)
    assert "NOT_JOINED_UNREASONED" not in codes(d, proposals=[])


def test_a_new_cluster_declining_a_proposal_silently_is_refused():
    d = draft(cluster=None, new_cluster=NEW)
    assert "NOT_JOINED_UNREASONED" in codes(d, proposals=[("F27-FAULT-INTAKE", 1, ["x"])])


def test_a_token_reason_is_refused_and_a_real_one_is_accepted():
    props = [("F27-FAULT-INTAKE", 1, ["x"]), ("F21-GOVERNANCE-TOOLING", 1, ["y"])]
    short = draft(cluster=None, new_cluster=NEW,
                  not_joined={"F27-FAULT-INTAKE": "no", "F21-GOVERNANCE-TOOLING": "no"})
    assert "NOT_JOINED_UNREASONED" in codes(short, proposals=props)
    half = draft(cluster=None, new_cluster=NEW, not_joined={
        "F27-FAULT-INTAKE": "a different mechanism: the door's id lock, not its rows"})
    assert "NOT_JOINED_UNREASONED" in codes(half, proposals=props)
    full = draft(cluster=None, new_cluster=NEW, not_joined={
        "F27-FAULT-INTAKE": "a different mechanism: the door's id lock, not its rows",
        "F21-GOVERNANCE-TOOLING": "shares only the hub file; the gap is in the stager"})
    assert "NOT_JOINED_UNREASONED" not in codes(full, proposals=props)


def test_joining_an_existing_cluster_needs_no_decline_reason():
    assert "NOT_JOINED_UNREASONED" not in codes(
        draft(), proposals=[("F21-GOVERNANCE-TOOLING", 1, ["y"])])


def test_declines_are_recorded_in_the_new_clusters_note():
    nc = FI.note_with_declines(dict(NEW, note="found today."),
                               {"F27-FAULT-INTAKE": "a different mechanism entirely"})
    assert nc["note"].startswith("found today. DECLINED PROPOSALS at intake")
    assert "F27-FAULT-INTAKE: a different mechanism entirely" in nc["note"]
    assert FI.note_with_declines(NEW, None) is NEW


# ------------------------------------------- CL-166: partly folded is not a fault

def _world(monkeypatch, clusters, live):
    monkeypatch.setattr(FC, "CLUSTERS", tuple(clusters))
    monkeypatch.setattr(FC, "open_rows", lambda: set(live))
    # CL-771: a synthetic world has no register items outside its clusters
    monkeypatch.setattr(FC, "unowned_items", lambda index=None, carries=None: [])


def test_a_partly_folded_cluster_reads_ok_and_lists_open_and_folded(monkeypatch, capsys):
    _world(monkeypatch, [FC.Cluster("F1-A", "m", ("1", "2"), ("a.py",), 2)], {"2"})
    assert FC.main(["--check"]) == 0
    out = capsys.readouterr().out
    assert "PARTLY FOLDED (1) — reported, not a fault" in out
    assert "F1-A: open CL-2; already folded CL-1" in out
    assert "OK — every open fault is in exactly one cluster" in out


def test_an_unclustered_open_fault_still_fails_the_check(monkeypatch, capsys):
    """The refusal that remains is the one that guards something."""
    _world(monkeypatch, [FC.Cluster("F1-A", "m", ("1",), ("a.py",), 2)], {"1", "9"})
    assert FC.main(["--check"]) == 1
    assert "UNCLUSTERED" in capsys.readouterr().out


def test_a_window_is_handed_only_the_open_rows_of_a_partly_folded_cluster():
    c = FC.Cluster("F1-A", "m", ("1", "2", "3"), ("a.py",), 2)
    assert FC.open_in(c, {"3"}) == ("3",)
    assert FC.folded_in(c, {"3"}) == ("1", "2")
