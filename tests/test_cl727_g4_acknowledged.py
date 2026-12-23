"""CL-727 (F104): G4's acknowledged-findings list, RULED by Hussain ("1", ledger note e0247061).

G4 rescans the whole unpushed range, so before this one reviewed false positive refused the off-site repo
push for ever (19 nights from 2026-10-29). Now a finding is skipped ONLY when its exact (commit, path,
line, kind, sha256 of the value) is listed with a dated ruling and a reason.

PLANTS. A new hit still refuses. The SAME text in another commit still refuses. TWIN: the listed exact
hit no longer refuses. No secret-shaped literal sits on one source line here: each value is built at
runtime, so this file adds no G4 hit of its own.
"""
from __future__ import annotations

import os
import subprocess

import pytest

from adaptive_apex.governance import backup as B
from tests.test_backup import _codes, _g, short, world  # noqa: F401  (fixtures)

#: Built at runtime, so no source line matches G4's assignment rule.
FAKE = "Qw3rTy" * 5
LINE = "KRAKEN_SECRET=" + FAKE + "\n"


def _commit(repo, name, text, msg):
    with open(os.path.join(str(repo), name), "w", encoding="utf-8") as fh:
        fh.write(text)
    _g(repo, "add", "-A")
    _g(repo, "commit", "-q", "-m", msg)


def _head(repo):
    return _g(repo, "rev-parse", "HEAD").strip()


def _ack(hit, **over):
    d = dict(commit=hit.commit, path=hit.path, line=hit.line, kind=hit.kind,
             value_sha256=hit.value_sha256, ruled="2026-11-16",
             ruling="CL-727, ledger note e0247061 (test)", reason="a test plant")
    d.update(over)
    return B.Acknowledged(**d)


def _hits(local, remote_head):
    return B.scan_range(str(local), [_head(local), "--not", remote_head])


def _remote_head(local):
    return _g(local, "rev-parse", "origin/main").strip()


def test_a_hit_carries_its_commit_path_line_and_kind_never_its_value(world):
    local, remote, t = world
    _commit(local, "cfg.txt", "a\n" + LINE, "work")
    hits = _hits(local, _remote_head(local))
    assert [(h.commit, h.path, h.line, h.kind) for h in hits] == [(_head(local), "cfg.txt", 2, "assignment")]
    assert FAKE not in repr(hits[0])                       # the hash only
    g = B.guard(str(local), t, _remote_head(local), allowed=[t], acknowledged=())
    assert "G4" in _codes(g)
    assert _head(local)[:10] in " ".join(f.why for f in g.findings)   # the record keeps the commit
    assert FAKE not in " ".join(f.why for f in g.findings)


def test_TWIN_the_listed_exact_hit_no_longer_refuses(world):
    local, remote, t = world
    _commit(local, "cfg.txt", LINE, "work")
    (hit,) = _hits(local, _remote_head(local))
    g = B.guard(str(local), t, _remote_head(local), allowed=[t], acknowledged=(_ack(hit),))
    assert "G4" not in _codes(g)
    assert [a["commit"] for a in g.acknowledged] == [hit.commit]


def test_PLANT_the_same_text_in_another_commit_still_refuses(world):
    local, remote, t = world
    _commit(local, "cfg.txt", LINE, "first")
    (hit,) = _hits(local, _remote_head(local))
    _commit(local, "cfg2.txt", LINE, "the same text again")
    g = B.guard(str(local), t, _remote_head(local), allowed=[t], acknowledged=(_ack(hit),))
    assert "G4" in _codes(g)
    assert _head(local)[:10] in " ".join(f.why for f in g.findings)


def test_PLANT_a_new_hit_still_refuses_with_the_list_in_force(world):
    local, remote, t = world
    _commit(local, "cfg.txt", LINE, "first")
    (hit,) = _hits(local, _remote_head(local))
    _commit(local, "other.txt", "IBKR_TOKEN=" + "Zx9Pq" * 5 + "\n", "a new one")
    g = B.guard(str(local), t, _remote_head(local), allowed=[t], acknowledged=(_ack(hit),))
    assert "G4" in _codes(g)


@pytest.mark.parametrize("field,value", [("line", 3), ("path", "x.txt"), ("kind", "aws_key"),
                                         ("value_sha256", "0" * 64)])
def test_PLANT_any_field_off_by_one_still_refuses(world, field, value):
    local, remote, t = world
    _commit(local, "cfg.txt", LINE, "work")
    (hit,) = _hits(local, _remote_head(local))
    g = B.guard(str(local), t, _remote_head(local), allowed=[t], acknowledged=(_ack(hit, **{field: value}),))
    assert "G4" in _codes(g)


@pytest.mark.parametrize("field", ["ruled", "ruling", "reason"])
def test_an_entry_without_its_ruling_date_or_reason_is_refused(field):
    a = B.Acknowledged("a" * 40, "p.py", 1, "assignment", "b" * 64, "2026-11-16", "r", "why")
    with pytest.raises(B.BackupMisuse):
        B.validate_acknowledged((a._replace(**{field: ""}),))
    with pytest.raises(B.BackupMisuse):
        B.validate_acknowledged((a._replace(commit="abc"),))       # an abbreviated commit is not exact


def test_the_ruled_list_is_valid_and_names_exactly_the_two_routed_findings():
    # F280 / CL-1638 (session A2, 2026-12-23): this test went red at 03841242, which added the three
    # R-CL1629-1 private_id entries (RULED by Hussain, ledger addendum 1980) without updating it. The two
    # CL-727 entries are unchanged; the three ruled entries are named here with their own ruling.
    B.validate_acknowledged(B.ACKNOWLEDGED)
    got = sorted((a.commit[:10], a.path, a.line, a.kind) for a in B.ACKNOWLEDGED)
    fold = "research/data/R-FOLDREAD/vault_open_items_blob_over_3f107e248.md"
    assert got == [("04a8a99a8d", fold, 132, "private_id"), ("04a8a99a8d", fold, 702, "private_id"),
                   ("76dbb59a39", "tests/test_backup.py", 127, "assignment"),
                   ("84fdda0e9e", "adaptive_apex/governance/role_adapters.py", 34, "assignment"),
                   ("e16543a64f", "05-build/open-items.md", 702, "private_id")]
    assert all("e0247061" in a.ruling for a in B.ACKNOWLEDGED if a.kind == "assignment")
    assert all("addendum 1980" in a.ruling for a in B.ACKNOWLEDGED if a.kind == "private_id")


def test_each_ruled_entry_matches_its_commit_in_the_real_history_exactly():
    """The list is exact against history: each entry is the one hit its commit adds, and that commit
    adds no other hit."""
    repo = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    for a in B.ACKNOWLEDGED:
        if subprocess.run(["git", "-C", repo, "cat-file", "-e", a.commit + "^{commit}"]).returncode:
            pytest.skip("the ruled commits are not in this clone")
        hits = B.scan_range(repo, [a.commit, "--not", a.commit + "^"])
        assert len(hits) == 1 and B.acknowledged_by(hits[0], B.ACKNOWLEDGED) == a


def test_the_respelled_sources_add_no_g4_hit():
    repo = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    for rel in ("tests/test_backup.py", "adaptive_apex/governance/role_adapters.py",
                "tests/test_cl727_g4_acknowledged.py", "adaptive_apex/governance/backup.py"):
        with open(os.path.join(repo, rel), encoding="utf-8") as fh:
            text = fh.read()
        patch = "+++ b/" + rel + "\n" + "".join("+" + ln + "\n" for ln in text.splitlines())
        assert B.scan_added_lines(patch) == [], rel


def test_the_stamp_label_is_unchanged_at_runtime():
    """The respelling splits the literal; the label generated files carry is the same string."""
    import hashlib
    from adaptive_apex.governance import role_adapters as RA
    assert hashlib.sha256(RA.STAMP_KEY.encode()).hexdigest() == next(
        a.value_sha256 for a in B.ACKNOWLEDGED if a.path.endswith("role_adapters.py"))
