"""F280 / CL-1629, R-CL1629-1 (RULED by Hussain 2026-12-23, ledger addendum 1980, "yes for tonights back up"):
G4 may acknowledge a `private_id` hit, EXACTLY; a commit-message hit stays unacknowledgeable; the three
ruled entries are valid. Synthetic values only (S11)."""
from __future__ import annotations

import hashlib

import pytest

from adaptive_apex.governance import backup as B

SYN_SHA = hashlib.sha256(b"U0000017").hexdigest()
C = "a" * 40


def _ack(kind="private_id", commit=C, path="x.md", line=3, sha=SYN_SHA):
    return B.Acknowledged(commit, path, line, kind, sha, "2026-12-23", "test", "test")


def test_plant_private_id_kind_is_admitted_to_the_acknowledge_route():
    # F280 / CL-1638 (session A2, 2026-12-24): a private_id entry is admitted with NO digest (""); one carrying
    # a sha256 of the value is refused, since that sha256 is reversible (tests/test_cl1638_private_digest.py).
    B.validate_acknowledged([_ack(sha="")])
    with pytest.raises(B.BackupMisuse):
        B.validate_acknowledged([_ack()])


def test_twin_a_commit_message_hit_stays_unacknowledgeable():
    with pytest.raises(B.BackupMisuse):
        B.validate_acknowledged([_ack(kind="private_id_message")])


def test_twin_acknowledgement_is_exact():
    hit = B.Hit(C, "x.md", 3, "private_id", SYN_SHA)
    assert B.acknowledged_by(hit, [_ack()]) is not None
    for other in (_ack(line=4), _ack(path="y.md"), _ack(commit="b" * 40), _ack(sha="f" * 64)):
        assert B.acknowledged_by(hit, [other]) is None


def test_the_three_ruled_entries_are_present_and_valid():
    B.validate_acknowledged(B.ACKNOWLEDGED)
    ruled = sorted((a.commit[:9], a.path, a.line) for a in B.ACKNOWLEDGED if a.kind == "private_id")
    assert ruled == sorted([
        ("04a8a99a8", "research/data/R-FOLDREAD/vault_open_items_blob_over_3f107e248.md", 132),
        ("04a8a99a8", "research/data/R-FOLDREAD/vault_open_items_blob_over_3f107e248.md", 702),
        ("e16543a64", "05-build/open-items.md", 702)])
    assert all("1980" in a.ruling for a in B.ACKNOWLEDGED if a.kind == "private_id")
