"""F58 / CL-404 — the receipt chain is a live store (D), leaves git, and an
out-of-tree anchor heals a rewound chain and refuses a diverged one.

Research: `research/R-CL404-receipt-chain-store.md`. Gate:
`scripts/mc_cl404_receipt_chain_anchor.py` (H1-H5 on simulated worlds); the
tests here are its H6 (one mirror for the junction and the live path), H7 (the
anchor's place) and the literature's E3 (a missing anchor fails closed).
Every anchor here is a tmp folder: no test reads or writes the live chain.
"""
from __future__ import annotations

import json
import os
import subprocess
import sys

import pytest

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, "scripts"))

from adaptive_apex.governance import git_env  # noqa: E402
from adaptive_apex.governance import live_stores as LS  # noqa: E402
from adaptive_apex.reporting import receipts  # noqa: E402

CHAIN = "data/receipts/chain.jsonl"


@pytest.fixture
def anchored(tmp_path, monkeypatch):
    """A chain under tmp_path/root, anchored in tmp_path/anchor (out of 'the tree')."""
    root = tmp_path / "root"
    anchor = tmp_path / "anchor"
    monkeypatch.setattr(receipts, "anchor_dir", lambda p: str(anchor))
    monkeypatch.setattr(receipts, "_snapshot_rows", lambda p: None)
    monkeypatch.setattr(receipts, "HEAL_POLICY", "heal")
    return str(root), receipts.chain_path(str(root)), str(anchor)


def _lines(path):
    with open(path, encoding="utf-8") as fh:
        return [ln for ln in fh.read().split("\n") if ln]


def _cut(path, n):
    keep = _lines(path)[:n]
    with open(path, "w", encoding="utf-8", newline="\n") as fh:
        fh.write("".join(ln + "\n" for ln in keep))


def _events(anchor):
    p = os.path.join(anchor, receipts.ANCHOR_EVENTS)
    if not os.path.exists(p):
        return []
    with open(p, encoding="utf-8") as fh:
        return [json.loads(ln) for ln in fh if ln.strip()]


# ------------------------------------------------------------ the class
def test_the_chain_is_a_dedup_and_evidence_store_that_leaves_git():
    assert LS.classify(CHAIN) == LS.D
    assert LS.leaves_git(CHAIN) and LS.snapshotted(CHAIN)
    # the census the ruling was given on is untouched: the reading is AFTER_CENSUS's
    assert LS.census_class(CHAIN) == LS.F
    assert CHAIN in LS.AFTER_CENSUS


def test_the_fixture_walk_reaches_the_receipts_folder_and_no_other(tmp_path):
    for rel in (CHAIN, "data/plants/x.jsonl", "data/backtests/y.jsonl"):
        p = tmp_path / rel
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text("", encoding="utf-8")
    got = LS.on_disk(str(tmp_path), LS.SNAPSHOT)
    assert CHAIN in got
    assert not any(p.startswith(("data/plants/", "data/backtests/")) for p in got)


def test_without_the_walk_fix_the_chain_is_invisible_to_the_snapshot(tmp_path, monkeypatch):
    """The plant: pruning `receipts` as before hides the chain from every reader
    that walks the disk (snapshot, ignore block, the `lost` record)."""
    p = tmp_path / CHAIN
    p.parent.mkdir(parents=True)
    p.write_text("", encoding="utf-8")
    monkeypatch.setattr(LS, "_fixture_dirs_with_live_stores", lambda: frozenset())
    assert CHAIN not in LS.on_disk(str(tmp_path), LS.SNAPSHOT)


def test_the_shipped_policy_is_heal_by_ruling_r_cl404_2():
    """The ruled policy is "heal": R-CL404-2, RULED by Hussain 2026-10-28,
    ledger addendum 927 ("yes").

    History, kept: this test was `test_the_shipped_policy_is_off_by_the_
    preregistered_rule` and asserted "off" — D1 of the gate's pre-registration
    adopts "heal" only if every invariant holds, H1 failed on every run
    (amendment 4), so the fold shipped "off" (addendum 924). It was changed
    deliberately on the ruling, as its own docstring required. A revert to
    "off" is another ruling, and this test should fail on it."""
    assert receipts.HEAL_POLICY == "heal"


# ------------------------------------------------------------ the heal
def _five(path):
    return [receipts.append(path, t="2026-10-27", kind="fill", event={"fill_id": f"F{i}"})
            for i in range(5)]


def test_a_rewound_chain_still_verifies_which_is_the_gap(anchored):
    _root, path, _a = anchored
    _five(path)
    _cut(path, 2)
    assert receipts.verify(path)["posture"] == receipts.VALID       # the truncation is invisible
    assert receipts.anchor_posture(path)["posture"] == receipts.BEHIND


def test_a_rewound_chain_is_healed_and_keeps_every_receipt_id(anchored):
    _root, path, anchor = anchored
    rows = _five(path)
    _cut(path, 2)
    nxt = receipts.append(path, t="2026-10-27", kind="run", event={"run_id": "R1"})
    after = [json.loads(ln) for ln in _lines(path)]
    assert [receipts.receipt_id(r) for r in after[:5]] == [receipts.receipt_id(r) for r in rows]
    assert after[5]["hash"] == nxt["hash"] and receipts.verify(path)["posture"] == receipts.VALID
    assert [e["state"] for e in _events(anchor)].count("HEALED") == 1


def test_without_the_anchor_a_rewind_loses_the_cut_receipts(anchored, monkeypatch):
    """The twin of the heal: policy "off" is the behaviour before CL-404."""
    _root, path, _a = anchored
    monkeypatch.setattr(receipts, "HEAL_POLICY", "off")
    rows = _five(path)
    _cut(path, 2)
    receipts.append(path, t="2026-10-27", kind="run", event={"run_id": "R1"})
    ids = {receipts.receipt_id(json.loads(ln)) for ln in _lines(path)}
    assert receipts.receipt_id(rows[4]) not in ids


def test_a_deleted_chain_is_healed_and_the_backfill_finds_its_events(anchored):
    _root, path, _a = anchored
    rows = _five(path)
    os.remove(path)                                              # clean -x, stash --all
    row, appended = receipts.append_once(path, t="2026-10-27", kind="fill",
                                         event={"fill_id": "F3"}, key="fill_id")
    assert not appended and row["hash"] == rows[3]["hash"]
    assert len(_lines(path)) == 5


def test_the_refuse_policy_writes_nothing_on_a_rewind(anchored, monkeypatch):
    _root, path, anchor = anchored
    _five(path)
    _cut(path, 2)
    monkeypatch.setattr(receipts, "HEAL_POLICY", "refuse")
    with pytest.raises(ValueError, match="BEHIND"):
        receipts.append(path, t="2026-10-27", kind="run", event={"run_id": "R1"})
    assert len(_lines(path)) == 2
    assert _events(anchor)[-1]["state"] == "BEHIND"


# ------------------------------------------------------------ what it refuses
def test_a_diverged_chain_is_refused_never_healed_over(anchored, monkeypatch):
    _root, path, anchor = anchored
    _five(path)
    _cut(path, 2)
    monkeypatch.setattr(receipts, "HEAL_POLICY", "off")          # a writer on older code
    foreign = receipts.append(path, t="2026-10-27", kind="run", event={"run_id": "FOREIGN"})
    monkeypatch.setattr(receipts, "HEAL_POLICY", "heal")
    before = _lines(path)
    with pytest.raises(ValueError, match="DIVERGED"):
        receipts.append(path, t="2026-10-27", kind="run", event={"run_id": "R1"})
    assert _lines(path) == before and json.loads(before[-1])["hash"] == foreign["hash"]
    assert _events(anchor)[-1]["state"] == "DIVERGED"


def test_the_backfill_reports_a_refusal_in_words(anchored, monkeypatch):
    import receipt_events
    root, path, _a = anchored
    _five(path)
    _cut(path, 1)
    monkeypatch.setattr(receipts, "HEAL_POLICY", "off")
    receipts.append(path, t="2026-10-27", kind="run", event={"run_id": "FOREIGN"})
    monkeypatch.setattr(receipts, "HEAL_POLICY", "heal")
    fills = os.path.join(root, "data", "forward", "fills_unattributed.jsonl")
    os.makedirs(os.path.dirname(fills), exist_ok=True)
    with open(fills, "w", encoding="utf-8") as fh:
        fh.write(json.dumps({"fill_id": "F9", "executed_at": 1.7e9}) + "\n")
    out = receipt_events.run(root)
    assert out["posture"] == "REFUSED" and "DIVERGED" in out["reason"]


def test_a_torn_tail_never_enters_the_mirror(anchored):
    _root, path, anchor = anchored
    _five(path)
    with open(path, "a", encoding="utf-8") as fh:
        fh.write('{"seq": 5, "torn')                               # a power cut mid-write
    with pytest.raises(ValueError, match="TORN"):
        receipts.append(path, t="2026-10-27", kind="run", event={"run_id": "R1"})
    _cut(path, 5)                                                # the operator's repair
    assert receipts.anchor_posture(path)["posture"] == receipts.SAME
    receipts.append(path, t="2026-10-27", kind="run", event={"run_id": "R1"})
    assert receipts.verify(path)["rows"] == 6


class _Died(Exception):
    pass


def test_a_writer_killed_between_the_two_writes_loses_no_row(anchored, monkeypatch):
    """Memoir's crash case (Parno et al. 2011), in the shipped order: the
    mirror is written FIRST, so a writer killed before the chain's write
    leaves the mirror one row ahead, and the next sync completes the row.
    (The first gate run, chain first, lost a cited receipt this way.)"""
    _root, path, anchor = anchored
    _five(path)
    real = receipts._append_bytes

    def dies_before_the_chain(p, data):
        if os.path.basename(p) == receipts.CHAIN_BASENAME:
            raise _Died()
        return real(p, data)

    monkeypatch.setattr(receipts, "_append_bytes", dies_before_the_chain)
    with pytest.raises(_Died):
        receipts.append(path, t="2026-10-27", kind="fill", event={"fill_id": "F5"})
    monkeypatch.setattr(receipts, "_append_bytes", real)
    assert receipts.anchor_posture(path)["posture"] == receipts.BEHIND
    _cut(path, 2)                                 # and a rewind before the next append
    row, appended = receipts.append_once(path, t="2026-10-27", kind="fill",
                                         event={"fill_id": "F5"}, key="fill_id")
    assert not appended and len(_lines(path)) == 6    # the dead writer's row, found, not re-receipted
    assert receipts.verify(path)["posture"] == receipts.VALID


def test_a_failed_mirror_write_is_caught_up_not_refused(anchored, monkeypatch):
    """The twin: the mirror's write fails and the chain's lands, so the chain is
    AHEAD; the next append raises the mirror to it, never refuses."""
    _root, path, anchor = anchored
    _five(path)
    real = receipts._append_bytes

    def mirror_refuses(p, data):
        if p.endswith(receipts.MIRROR):
            raise OSError("disk full")
        return real(p, data)

    monkeypatch.setattr(receipts, "_append_bytes", mirror_refuses)
    receipts.append(path, t="2026-10-27", kind="run", event={"run_id": "R1"})
    monkeypatch.setattr(receipts, "_append_bytes", real)
    assert receipts.anchor_posture(path)["posture"] == receipts.AHEAD
    receipts.append(path, t="2026-10-27", kind="run", event={"run_id": "R2"})
    assert receipts.anchor_posture(path)["posture"] == receipts.SAME
    assert "CAUGHT_UP" in [e["state"] for e in _events(anchor)]


def test_a_torn_mirror_tail_is_trimmed_never_healed_into_the_chain(anchored):
    _root, path, anchor = anchored
    _five(path)
    with open(os.path.join(anchor, receipts.MIRROR), "ab") as fh:
        fh.write(b'{"seq": 5, "par')                # a power cut inside the mirror's write
    receipts.append(path, t="2026-10-27", kind="run", event={"run_id": "R1"})
    assert receipts.verify(path)["rows"] == 6 and receipts.anchor_posture(path)["posture"] == receipts.SAME
    assert "MIRROR_TAIL_TRIMMED" in [e["state"] for e in _events(anchor)]


def test_a_missing_anchor_does_not_anchor_a_chain_the_snapshot_outgrows(anchored, monkeypatch):
    """E3: a deleted mirror must fail closed while the newest evidence snapshot
    holds more rows than the chain, never re-anchor the rewound chain."""
    _root, path, anchor = anchored
    _five(path)
    _cut(path, 2)
    os.remove(os.path.join(anchor, receipts.MIRROR))
    monkeypatch.setattr(receipts, "_snapshot_rows", lambda p: 5)
    with pytest.raises(ValueError, match="newest evidence snapshot"):
        receipts.append(path, t="2026-10-27", kind="run", event={"run_id": "R1"})
    assert not os.path.exists(os.path.join(anchor, receipts.MIRROR))
    monkeypatch.setattr(receipts, "_snapshot_rows", lambda p: 2)   # the twin: not outgrown
    receipts.append(path, t="2026-10-27", kind="run", event={"run_id": "R1"})
    assert receipts.anchor_posture(path)["posture"] == receipts.SAME


def test_accept_is_a_logged_person_act(anchored, monkeypatch):
    _root, path, anchor = anchored
    _five(path)
    _cut(path, 2)
    with pytest.raises(ValueError, match="reason"):
        receipts.accept(path, reason="  ", on="2026-10-27")
    row = receipts.accept(path, reason="rows 2-4 were a test's", on="2026-10-27")
    assert row["rows_mirror_before"] == 5 and row["rows_chain"] == 2
    assert receipts.anchor_posture(path)["posture"] == receipts.SAME
    assert _events(anchor)[-1]["state"] == "ACCEPTED"


# ------------------------------------------------------------ H7: where the anchor lives
def _git_init(d):
    subprocess.run(["git", "init", "-q", str(d)], check=True, env=git_env.scratch_env(d))


def test_an_unversioned_root_is_unanchored(tmp_path):
    receipts._ANCHOR_CACHE.clear()
    assert receipts.anchor_dir(receipts.chain_path(str(tmp_path))) is None


def test_a_live_trees_anchor_is_under_its_git_dir_not_its_data(tmp_path):
    receipts._ANCHOR_CACHE.clear()
    live = tmp_path / "live"
    live.mkdir()
    _git_init(live)
    a = receipts.anchor_dir(receipts.chain_path(str(live)))
    assert a is not None
    assert os.path.normcase(a).startswith(os.path.normcase(str(live / ".git")))
    assert not os.path.normcase(a).startswith(os.path.normcase(str(live / "data")))


def test_an_estate_copy_carrying_its_private_clone_writes_no_anchor(tmp_path):
    receipts._ANCHOR_CACHE.clear()
    copy = tmp_path / "copy"
    copy.mkdir()
    _git_init(copy)
    (copy / ".git" / git_env.CLONE_MARK).write_text("{}", encoding="utf-8")
    assert receipts.anchor_dir(receipts.chain_path(str(copy))) is None


@pytest.mark.skipif(os.name != "nt", reason="the release model's junction is a Windows directory junction")
def test_a_release_through_its_junction_and_the_live_path_share_one_mirror(tmp_path, monkeypatch):
    """H6: the release writes through `data/` as a junction onto the live tree;
    a rewind made through the live path is healed by an append through the
    release, from the one mirror."""
    receipts._ANCHOR_CACHE.clear()
    monkeypatch.setattr(receipts, "HEAL_POLICY", "heal")   # the mechanism, as R-CL404-2 would set it
    live = tmp_path / "live"
    (live / "data" / "receipts").mkdir(parents=True)
    _git_init(live)
    rel = tmp_path / "release"
    rel.mkdir()
    (rel / "RELEASE.json").write_text(json.dumps({"live_root": str(live)}), encoding="utf-8")
    subprocess.run(["cmd", "/c", "mklink", "/J", str(rel / "data"), str(live / "data")],
                   check=True, capture_output=True)
    live_path = receipts.chain_path(str(live))
    rel_path = receipts.chain_path(str(rel))
    assert receipts.anchor_dir(live_path) == receipts.anchor_dir(rel_path) is not None
    rows = [receipts.append(live_path, t="2026-10-27", kind="fill", event={"fill_id": f"F{i}"})
            for i in range(4)]
    _cut(live_path, 1)
    receipts.append(rel_path, t="2026-10-27", kind="run", event={"run_id": "R1"})
    after = [json.loads(ln) for ln in _lines(live_path)]
    assert [r["hash"] for r in after[:4]] == [r["hash"] for r in rows]
    receipts._ANCHOR_CACHE.clear()
