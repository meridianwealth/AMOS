"""F20 / CL-896 (session A8, 2026-11-20): an estate copy carried the in-tree append-only baseline frozen on
2026-10-12 (5 stores), because the live baseline left the tree that day (F58 / CL-167). In every copy the
nightly therefore read ~104 of ~109 watched stores as "first sight" (SKIPPED) and snapshotted them AS
PLANTED, so no copy-based plant could ever turn `ARCH.append_only` non-GREEN (measured: pre-registration 2
of research/R-CL812-aimed-plants.md, results 649125e8).

The fix (research/R-CL896-copy-baseline.md): `benchmark.make_estate_copy` reads the live tree's out-of-tree
baseline BEFORE it copies the stores and seeds the copy's in-tree baseline from it; `benchmark.plant` re-bases
that baseline for every file a K-class plant wrote, so the tamper check cannot take credit for the planting
(the module's own FOOTPRINTS rule, kept by 9 of its planters' write sites by hand until now).

On the base 20e09eec: 8 RED (every plant and the two unnamed pins that need the seed), 2 GREEN (the twins).
"""
from __future__ import annotations

import gzip
import json
import os
import random
import subprocess
from pathlib import Path

import pytest

from adaptive_apex.governance import git_env
from adaptive_apex.governance.live_tree import home
from adaptive_apex.health import benchmark as bm
from adaptive_apex.health.checkers.architecture import PREV_DIR, SNAPSHOT_BASENAME, AppendOnlyMonitor

STORE = "data/loop_state/zz_cl896.jsonl"
OTHER = "data/loop_state/zz_cl896_other.jsonl"
LEDGER = "MILESTONE_LEDGER.md"
STALE = {"data/health/zz_cl896_old.jsonl": {"length": 3, "sha256": "0" * 64, "format": 2}}


def _rows(n: int, tag: str = "r") -> str:
    return "".join(json.dumps({"i": i, "v": f"{tag}{i}"}) + "\n" for i in range(n))


def _live(tmp_path: Path, git: bool = True, baseline: bool = True) -> Path:
    """A small live tree: two machine stores and the text ledger, the stale IN-TREE baseline the real tree
    still carries, and (with `baseline`) the real out-of-tree baseline, taken by the monitor itself."""
    live = tmp_path / "live"
    for rel, text in {STORE: _rows(6), OTHER: _rows(4, "o"), LEDGER: "# ledger\n\nline one\n",
                      "adaptive_apex/x.py": "x = 1\n"}.items():
        p = live / rel
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_bytes(text.encode("utf-8"))
    (live / "data" / "health").mkdir(parents=True, exist_ok=True)
    (live / "data" / "health" / SNAPSHOT_BASENAME).write_text(json.dumps(STALE), encoding="utf-8")
    if git:
        subprocess.run(["git", "init", "-q", str(live)], check=True, capture_output=True,
                       env=git_env.scratch_env(str(live)))
    if git and baseline:
        cwd = os.getcwd()
        os.chdir(live)
        try:
            mon = AppendOnlyMonitor(root=os.path.join("data", "health"),
                                    baseline_root=os.path.join(home("."), "append_only"))
            for rel in (LEDGER, STORE, OTHER):
                mon.check_and_update(rel)
        finally:
            os.chdir(cwd)
    return live


def _nightly_monitor(copy: Path, monkeypatch) -> AppendOnlyMonitor:
    """The monitor as the nightly builds it inside a copy: in-tree, relative paths, cwd at the copy's root."""
    monkeypatch.chdir(copy)
    return AppendOnlyMonitor(root=os.path.join("data", "health"))


def _rewrite_first_row(path: Path) -> None:
    lines = path.read_bytes().split(b"\n")
    row = json.loads(lines[0])
    row["v"] = "REWRITTEN"
    lines[0] = json.dumps(row).encode("utf-8")
    path.write_bytes(b"\n".join(lines))


# ------------------------------------------------------------------ the seed

def test_plant_a_rewritten_history_row_in_a_copy_reads_red_not_first_sight(tmp_path, monkeypatch):
    live = _live(tmp_path)
    copy = tmp_path / "copy"
    bm.make_estate_copy(str(live), str(copy))
    _rewrite_first_row(copy / STORE)
    mon = _nightly_monitor(copy, monkeypatch)
    assert mon.check_and_update(STORE) == "RED", mon.last.get(STORE)
    assert mon.check_and_update(OTHER) == "GREEN"          # and only the rewritten store


def test_plant_an_untouched_copy_reads_green_not_first_sight_on_every_store_the_live_baseline_holds(tmp_path, monkeypatch):
    live = _live(tmp_path)
    copy = tmp_path / "copy"
    bm.make_estate_copy(str(live), str(copy))
    with open(copy / STORE, "ab") as fh:                   # an append is what a loop does: still GREEN
        fh.write(_rows(1, "new").encode("utf-8"))
    mon = _nightly_monitor(copy, monkeypatch)
    assert [mon.check_and_update(r) for r in (STORE, OTHER, LEDGER)] == ["GREEN"] * 3


def test_plant_the_copy_carries_the_live_baseline_whole_and_the_ledgers_last_seen_text(tmp_path):
    live = _live(tmp_path)
    copy = tmp_path / "copy"
    bm.make_estate_copy(str(live), str(copy))
    want = json.loads(Path(home(str(live)), "append_only", SNAPSHOT_BASENAME).read_text(encoding="utf-8"))
    got = json.loads((copy / "data" / "health" / SNAPSHOT_BASENAME).read_text(encoding="utf-8"))
    assert got == want and set(got) == {LEDGER, STORE, OTHER} | set(STALE)   # the migration seed rode along
    with gzip.open(copy / "data" / "health" / PREV_DIR / (LEDGER + ".gz"), "rb") as fh:
        assert fh.read() == (live / LEDGER).read_bytes()


def test_plant_a_sanctioned_ledger_correction_in_a_copy_is_diffed_against_the_live_last_seen_text(
        tmp_path, monkeypatch):
    live = _live(tmp_path)
    copy = tmp_path / "copy"
    bm.make_estate_copy(str(live), str(copy))
    (copy / LEDGER).write_bytes(b"# ledger\n\n~~line one~~ *(struck 2026-11-20)* line 1\n")
    mon = _nightly_monitor(copy, monkeypatch)
    assert mon.check_and_update(LEDGER) == "GREEN", mon.last.get(LEDGER)
    (copy / LEDGER).write_bytes(b"# ledger\n\nsomething else entirely\n")
    assert mon.check_and_update(LEDGER) == "RED"


def test_the_live_baseline_is_read_before_the_stores_are_copied(tmp_path, monkeypatch):
    """A live nightly that lands DURING the copy moves the live baseline past the bytes already copied. Read
    after the copy, that baseline is longer than the copy's store and the control reads RED on nothing."""
    live = _live(tmp_path)
    copy = tmp_path / "copy"
    real = bm.shutil.copytree
    base = Path(home(str(live)), "append_only", SNAPSHOT_BASENAME)

    def copy_then_a_nightly_lands(src, dst, *a, **k):
        out = real(src, dst, *a, **k)
        if os.path.basename(str(src)) == "data":
            table = json.loads(base.read_text(encoding="utf-8"))
            table[STORE] = {"length": 10 ** 6, "sha256": "f" * 64, "format": 2}
            base.write_text(json.dumps(table), encoding="utf-8")
        return out

    monkeypatch.setattr(bm.shutil, "copytree", copy_then_a_nightly_lands)
    bm.make_estate_copy(str(live), str(copy))
    monkeypatch.undo()
    mon = _nightly_monitor(copy, monkeypatch)
    assert mon.check_and_update(STORE) == "GREEN", mon.last.get(STORE)


def test_twin_a_tree_with_no_out_of_tree_baseline_copies_exactly_as_before(tmp_path):
    for git, baseline in ((False, False), (True, False)):
        root = tmp_path / f"g{int(git)}"
        root.mkdir()
        live = _live(root, git=git, baseline=baseline)
        copy = root / "copy"
        bm.make_estate_copy(str(live), str(copy))
        assert json.loads((copy / "data" / "health" / SNAPSHOT_BASENAME).read_text(encoding="utf-8")) == STALE
        assert not (copy / "data" / "health" / PREV_DIR).exists()


def test_the_live_baseline_is_never_written_by_a_copy(tmp_path, monkeypatch):
    live = _live(tmp_path)
    base = Path(home(str(live)), "append_only")
    before = {p.name: p.read_bytes() for p in base.rglob("*") if p.is_file()}
    copy = tmp_path / "copy"
    bm.make_estate_copy(str(live), str(copy))
    _rewrite_first_row(copy / STORE)
    mon = _nightly_monitor(copy, monkeypatch)
    mon.check_and_update(STORE)
    assert {p.name: p.read_bytes() for p in base.rglob("*") if p.is_file()} == before


# ------------------------------------------------------------------ the central re-base

def _fake_planter(root: Path, rng: random.Random, run_on: str, now: float, benign: bool) -> bm.Plant:
    """A K-class plant as six of the real planters' write sites are: rows rewritten, no re-base of its own."""
    assert bm._rewrite(root / STORE, lambda i, row: dict(row, v="planted") if i == 1 else None) == 1
    return bm.Plant("K99", "a planted value in zz_cl896", (STORE,), (("zz_cl896",),), benign)


def test_plant_a_k_class_plant_that_rewrites_rows_is_never_credited_to_the_tamper_check(tmp_path, monkeypatch):
    live = _live(tmp_path)
    copy = tmp_path / "copy"
    bm.make_estate_copy(str(live), str(copy))
    monkeypatch.setitem(bm.PLANTERS, "K99", _fake_planter)
    bm.plant("K99", str(copy), 1, "2026-11-20", 0.0)
    mon = _nightly_monitor(copy, monkeypatch)
    assert mon.check_and_update(STORE) == "GREEN", mon.last.get(STORE)
    assert mon.check_and_update(OTHER) == "GREEN"


def test_plant_the_re_base_touches_only_the_files_the_plant_wrote(tmp_path, monkeypatch):
    live = _live(tmp_path)
    copy = tmp_path / "copy"
    bm.make_estate_copy(str(live), str(copy))
    snap = copy / "data" / "health" / SNAPSHOT_BASENAME
    before = json.loads(snap.read_text(encoding="utf-8"))
    monkeypatch.setitem(bm.PLANTERS, "K99", _fake_planter)
    bm.plant("K99", str(copy), 1, "2026-11-20", 0.0)
    after = json.loads(snap.read_text(encoding="utf-8"))
    assert {k for k in before if before[k] != after.get(k)} == {STORE}
    assert after[STORE]["format"] == 2                     # a re-based entry is still one the monitor reads


def test_the_aimed_append_only_plant_is_not_re_based(tmp_path, monkeypatch):
    """The aimed plant IS the tamper: it goes through `aimed_plants.aim`, never `benchmark.plant`."""
    from adaptive_apex.health import aimed_plants as ap
    live = _live(tmp_path)
    copy = tmp_path / "copy"
    bm.make_estate_copy(str(live), str(copy))
    monkeypatch.setattr("adaptive_apex.governance.live_stores.on_disk", lambda root, classes=None: [STORE])
    p = ap.aim("ARCH.append_only", str(copy), 20261123, "2026-11-20")
    mon = _nightly_monitor(copy, monkeypatch)
    assert p.files == (STORE,) and mon.check_and_update(STORE) == "RED"
