"""F150 / CL-621: the ledger and the vault registers are copied on every change
and a loss pages.

PLANTS (red on 926e9213, where the only copy was the alerts loop's per-cycle
shape snapshot of SOUND registers, and nothing watched the ledger): a peer's
edit followed one poll later by an emptying keeps the peer's edit in a copy and
raises a P1; a lost line raises one; a loss while the loop was DOWN is seen at
restart.

TWINS: an append, an unchanged file, a short read that settles, and a loss made
good by a later copy raise nothing. Every root is a temporary folder."""
from __future__ import annotations

from pathlib import Path

import pytest

from adaptive_apex.alerts import rules, wording
from adaptive_apex.governance import live_stores, shared_watch as SW


@pytest.fixture
def env(tmp_path):
    root = tmp_path / "live"
    root.mkdir()
    ledger = root / "MILESTONE_LEDGER.md"
    reg = tmp_path / "vault" / "05-build" / "open-items.md"
    reg.parent.mkdir(parents=True)
    ledger.write_bytes(b"# ledger\nA\nB\n")
    reg.write_bytes(b"| Seq | Row |\n|---|---|\n| 1 | a |\n")
    files = [SW.Watched("ledger", str(ledger)), SW.Watched("register-open-items", str(reg))]
    return root, ledger, reg, files


def _watcher(root, files, read=None):
    return SW.Watcher(str(root), files, read or (lambda p: Path(p).read_bytes()), sleep=lambda s: None)


def _bump(p: Path, data: bytes):
    """Write and move the mtime on, so a same-size write is seen as a change."""
    import os
    p.write_bytes(data)
    st = p.stat()
    os.utime(p, ns=(st.st_atime_ns, st.st_mtime_ns + 1_000_000_000))


def test_plant_an_emptying_keeps_the_peer_edit_and_pages(env):
    root, ledger, reg, files = env
    w = _watcher(root, files)
    assert w.step("2026-11-10T09:58:56") == []                     # baseline copies
    _bump(reg, reg.read_bytes() + b"| 2 | a peer's uncommitted row |\n")
    assert w.step("2026-11-10T10:30:00") == []
    _bump(reg, b"")                                                # the 11:15 emptying
    ev = w.step("2026-11-10T11:15:00")
    assert [e["kind"] for e in ev] == [SW.EMPTIED] and ev[0]["lines_before"] == 4
    before = [c for c in SW.copies(str(root), "register-open-items") if c["file"] == ev[0]["copy_before"]]
    assert b"a peer's uncommitted row" in SW.read_copy(before[0]["copy_path"])
    cands, diags = rules.shared_file_loss(str(root))
    assert diags == [] and [c.tier for c in cands] == [rules.P1]
    assert cands[0].key == f"shared_file:register-open-items:{ev[0]['copy_before']}"
    what, means, _yours = wording.plain(cands[0])
    assert "register-open-items" in what and "emptied" in what


def test_plant_a_lost_line_in_the_ledger_pages(env):
    root, ledger, reg, files = env
    w = _watcher(root, files)
    w.step("2026-11-10T12:00:00")
    _bump(ledger, b"# ledger\nA\n")
    ev = w.step("2026-11-10T12:00:01")
    assert [(e["kind"], e["file"], e["lines_before"], e["lines_after"]) for e in ev] == \
        [(SW.LOST_LINES, "ledger", 3, 2)]


def test_plant_a_loss_while_the_loop_was_down_is_seen_at_restart(env):
    root, ledger, reg, files = env
    _watcher(root, files).step("2026-11-10T12:00:00")
    _bump(ledger, b"")
    ev = _watcher(root, files).step("2026-11-10T13:00:00")         # a fresh process
    assert [e["kind"] for e in ev] == [SW.EMPTIED]


def test_twin_an_append_and_an_unchanged_file_raise_nothing(env):
    root, ledger, reg, files = env
    w = _watcher(root, files)
    w.step("2026-11-10T12:00:00")
    n0 = len(SW.copies(str(root), "ledger"))
    assert w.step("2026-11-10T12:00:01") == [] and len(SW.copies(str(root), "ledger")) == n0
    _bump(ledger, ledger.read_bytes() + b"C\n")
    assert w.step("2026-11-10T12:00:02") == [] and len(SW.copies(str(root), "ledger")) == n0 + 1
    assert SW.open_events(str(root)) == [] and rules.shared_file_loss(str(root)) == ([], [])


def test_twin_a_short_read_that_settles_is_not_a_loss(env):
    root, ledger, reg, files = env
    w = _watcher(root, files)
    w.step("2026-11-10T12:00:00")
    full = ledger.read_bytes() + b"C\n"
    _bump(ledger, full)
    reads = iter([b"# led", full])                                  # mid-replace, then whole
    w.read = lambda p: next(reads) if p == str(ledger) else Path(p).read_bytes()
    assert w.step("2026-11-10T12:00:01") == []


def test_twin_a_loss_made_good_closes_and_its_copy_is_kept(env, monkeypatch):
    root, ledger, reg, files = env
    monkeypatch.setitem(SW.KEEP, "ledger", 2)
    w = _watcher(root, files)
    w.step("2026-11-10T12:00:00")
    _bump(ledger, b"# ledger\n")
    ev = w.step("2026-11-10T12:00:01")
    for k in range(3):                                              # churn past KEEP, still short
        _bump(ledger, b"# ledger\n" + bytes([65 + k]))
        w.step(f"2026-11-10T12:00:0{2 + k}")
    kept = {c["file"] for c in SW.copies(str(root), "ledger")}
    assert ev[0]["copy_before"] in kept                             # pinned while the event stands
    _bump(ledger, b"# ledger\nA\nB\nC\n")                           # restored
    w.step("2026-11-10T12:00:09")
    assert SW.open_events(str(root)) == [] and rules.shared_file_loss(str(root))[0] == []


def test_a_vanished_file_is_a_loss(env):
    root, ledger, reg, files = env
    w = _watcher(root, files)
    w.step("2026-11-10T12:00:00")
    reg.unlink()
    assert [e["kind"] for e in w.step("2026-11-10T12:00:01")] == [SW.VANISHED]


def test_the_loop_is_managed_and_its_store_is_classified():
    """Registration in LOOPS is the P0 if it stops; the ghost pattern lets the
    manager clear a stale copy; the store is a classified memory, never U."""
    import scripts.daemon_manager as dm
    argv, log = dm.LOOPS["shared_watch"]
    assert argv[0] == "scripts/loop_shared_watch.py" and "--continuous" in argv
    src = Path(dm.__file__).read_text(encoding="utf-8")
    assert "loop_shared_watch\\\\.py" in src
    for p in ("data/governance/shared_watch/events.jsonl", "data/governance/shared_watch/ledger/index.jsonl",
              log.replace("\\", "/")):
        assert live_stores.classify(p) == live_stores.M, p
    assert "shared_file:" in wording.WORDED
