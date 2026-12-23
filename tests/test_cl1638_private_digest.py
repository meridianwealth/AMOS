"""F280 / CL-1638: a `private_id` finding must carry nothing from which the live account id can be recovered.

The row (vault `05-build/open-items.md`, CL-1638): the estate carried the live IBKR account id as its sha256 and
called that withheld, but an id of known shape (a letter and eight digits, 10^8 candidates) is recovered from its
sha256, or from any 64-bit prefix of it, by exhaustive search in seconds. Research and the reasoning:
research/R-CL1638-private-id-digest.md.

The mechanism the build gives: a `private_id` / `private_id_message` hit carries NO digest of the value (the
location is exact without one: a commit's line is immutable, so (commit, path, line, kind) already names one
text), an acknowledgement of one carries none either and `validate_acknowledged` refuses one that does, and the
gate scripts' records carry no digest prefix of the live value. Every value here is SYNTHETIC.
"""
from __future__ import annotations

import hashlib
import re
from pathlib import Path

import pytest

from adaptive_apex.governance import backup as B

ROOT = Path(__file__).resolve().parents[1]
SYN = "U76543210"
MARK = B._COMMIT_MARK
PRIVATE_KINDS = ("private_id", "private_id_message")


def _patch(added=(), path="notes/n.md", commit="a" * 40):
    lines = [f"{MARK}{commit}", f"diff --git a/{path} b/{path}", f"--- a/{path}", f"+++ b/{path}",
             f"@@ -0,0 +1,{len(added)} @@"]
    return "\n".join(lines + ["+" + x for x in added]) + "\n"


def _recoverable(digest: str) -> bool:
    """Does a search over a window of the id's own shape recover SYN from `digest` (or any hex prefix of 12
    or more)? The window is small (10^4 around SYN) so the test is fast; the real space is 10^8, which
    research/R-CL1638-private-id-digest.md section 2 measures at seconds."""
    d = (digest or "").lower()
    if len(d) < 12 or not re.fullmatch(r"[0-9a-f]+", d):
        return False
    base = int(SYN[1:])
    for n in range(base - 5000, base + 5000):
        if hashlib.sha256(f"U{n:08d}".encode()).hexdigest().startswith(d):
            return True
    return False


# ------------------------------------------------------------------ the plants (RED on HEAD 1224de71)
def test_plant_a_private_id_patch_hit_carries_nothing_recoverable():
    """RED before the build: the hit carried sha256(value), reversed by the window search."""
    hits = [h for h in B.scan_patch_hits(_patch(added=[f"id {SYN}"]), private=(SYN,)) if h.kind in PRIVATE_KINDS]
    assert [(h.path, h.line, h.kind) for h in hits] == [("notes/n.md", 1, "private_id")]
    assert not any(_recoverable(h.value_sha256) for h in hits)
    assert all(h.value_sha256 == "" for h in hits)


def test_plant_a_private_id_message_hit_carries_nothing_recoverable():
    text = f"{MARK}{'b' * 40}\nprobe on {SYN} recorded\n"
    hits = B.scan_message_hits(text, private=(SYN,))
    assert [(h.commit, h.kind) for h in hits] == [("b" * 40, "private_id_message")]
    assert all(h.value_sha256 == "" for h in hits)


def test_plant_validate_refuses_a_private_id_entry_that_carries_a_digest():
    """RED before the build: the validator REQUIRED the full sha256, so every ruled acknowledgement of a
    private_id hit wrote a reversible digest into tracked code."""
    entry = B.Acknowledged("c" * 40, "notes/n.md", 1, "private_id", hashlib.sha256(SYN.encode()).hexdigest(),
                           "2026-12-23", "a ruling", "a reason")
    with pytest.raises(B.BackupMisuse):
        B.validate_acknowledged([entry])


def test_plant_the_list_carries_no_private_id_digest():
    """RED before the build: the three R-CL1629-1 entries carried the live value's full sha256."""
    assert [a for a in B.ACKNOWLEDGED if a.kind in PRIVATE_KINDS and a.value_sha256 != ""] == []


@pytest.mark.parametrize("rel", ["scripts/mc_cl1129_private_id_guard.py", "scripts/mc_r_cl1629_1_ack.py"])
def test_plant_the_gate_scripts_record_no_digest_prefix_of_the_live_value(rel):
    """RED before the build: both gate records carried a hex prefix of the LIVE value's sha256 (12 and 16
    hex), each as decisive as the full digest at a 10^8 space."""
    src = (ROOT / rel).read_text(encoding="utf-8")
    assert not re.search(r"sha256_prefix", src)


# ------------------------------------------------------------------ the GREEN twins (same path, healthy)
def test_twin_an_exact_private_id_entry_matches_only_its_own_line():
    """The acknowledgement stays EXACT without a digest: its own (commit, path, line, kind) passes, the same
    text on another line, in another commit or under another path still refuses."""
    entry = B.Acknowledged("a" * 40, "notes/n.md", 1, "private_id", "", "2026-12-23", "a ruling", "a reason")
    B.validate_acknowledged([entry])
    hit = [h for h in B.scan_patch_hits(_patch(added=[f"id {SYN}"]), private=(SYN,))][0]
    assert B.acknowledged_by(hit, [entry]) is entry
    for other in (_patch(added=["x", f"id {SYN}"]), _patch(added=[f"id {SYN}"], commit="d" * 40),
                  _patch(added=[f"id {SYN}"], path="notes/m.md")):
        h = [x for x in B.scan_patch_hits(other, private=(SYN,)) if x.kind == "private_id"][0]
        assert B.acknowledged_by(h, [entry]) is None


def test_twin_secret_rule_entries_keep_their_digest():
    """Same path, healthy: a SHAPE-rule entry (high-entropy values) still requires and matches its sha256;
    the change is scoped to the private-value kinds."""
    good = B.Acknowledged("c" * 40, "x.py", 3, "assignment", "0" * 64, "2026-12-23", "a ruling", "a reason")
    B.validate_acknowledged([good])
    with pytest.raises(B.BackupMisuse):
        B.validate_acknowledged([good._replace(value_sha256="")])
