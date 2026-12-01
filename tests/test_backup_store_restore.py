"""F104 / CL-974: the QUARTERLY store-restore drill (run-5 decision 6, RULED by
Hussain, ledger note 905f4bc5): restore the newest copy of every live store to
a scratch tree, then diff each store's row count and last-row hash against the
live tree. Research note `research/R-CL974-store-restore-drill.md`.

Each RED plant is a way a backup can fail to give the stores back while the
existing drill (`restore_drill`, which re-hashes the copy against its OWN
manifest) still passes; each has a GREEN twin on the same path where the live
tree moved on legitimately after the copy began. Synthetic estates only, built
by the real `copy_estate`.
"""
from __future__ import annotations

import hashlib
import json
import os
import shutil
import tempfile
from pathlib import Path

import pytest

from adaptive_apex.governance import backup as B
from adaptive_apex.governance import git_env

#: the copy's start, passed in (S8); every live file is written before it unless
#: a test moves its mtime past it
SINCE = 2_000_000_000.0
AFTER = SINCE + 60


def _g(repo, *a):
    env = git_env.scratch_env(repo, GIT_AUTHOR_NAME="s", GIT_AUTHOR_EMAIL="s@s",
                              GIT_COMMITTER_NAME="s", GIT_COMMITTER_EMAIL="s@s")
    r = git_env.run_scratch(["git", "-C", str(repo), *a], check=False, text=True, encoding="utf-8",
                            errors="replace", env=env)
    assert r.returncode == 0, r.stderr


@pytest.fixture()
def short():
    d = Path(tempfile.mkdtemp(prefix="b974_"))
    yield d
    shutil.rmtree(d, ignore_errors=True)


@pytest.fixture()
def copied(short):
    """A live tree with an append-only store, a whole-file store and the vendor
    cache; its nightly copy made by the real `copy_estate`."""
    live = short / "live"
    (live / "data" / "s").mkdir(parents=True)
    (live / "data" / "cache").mkdir(parents=True)
    (live / "data" / "s" / "rows.jsonl").write_bytes(b'{"a":1}\n{"a":2}\n{"a":3}\n{"a":4, "to')
    (live / "data" / "s" / "x.json").write_text('{"x": 1}')
    (live / "data" / "s" / "other.json").write_text('{"o": 1}')
    (live / "data" / "cache" / "SER.csv").write_text("c\n")
    git_env.run_scratch(["git", "init", "-q", "-b", "main", str(live)], env=git_env.scratch_env(live), check=True)
    (live / ".gitignore").write_text("data/\n")
    (live / "code.py").write_text("1\n")
    _g(live, "add", "-A")
    _g(live, "commit", "-q", "-m", "c")
    dest = short / "dest"
    c = B.copy_estate(str(live), {"repo": str(live)}, str(dest), "2026-12-01")
    assert c.ok, c.error
    return live, Path(c.path), short / "scratch"


def _drill(live, copy, scratch):
    return B.store_restore_drill(str(copy), str(live), str(scratch), copy_started_epoch=SINCE)


def _reseal(copy, rel, data):
    """Rewrite a copied store AND its manifest entry, so the copy is
    self-consistent: the existing drill cannot see the change."""
    (copy / "stores" / rel).write_bytes(data)
    man = json.loads((copy / B.MANIFEST).read_text(encoding="utf-8"))
    man["files"]["stores/" + rel] = {"sha256": hashlib.sha256(data).hexdigest(), "bytes": len(data)}
    (copy / B.MANIFEST).write_text(json.dumps(man), encoding="utf-8")


def _touch_after(p):
    os.utime(p, (AFTER, AFTER))


# ------------------------------------------------------------------ green
def test_green_an_untouched_estate_restores_every_store_into_scratch(copied):
    live, copy, scratch = copied
    d = _drill(live, copy, scratch)
    assert d.ok, d.problems
    assert d.stores == 3 and d.restored == 3 and d.held == 1 and d.unchanged == 2
    assert (scratch / "data" / "s" / "rows.jsonl").read_bytes() == b'{"a":1}\n{"a":2}\n{"a":3}\n'
    assert not (scratch / "data" / "cache").exists()


def test_green_twin_the_live_tree_moved_on_after_the_copy_began(copied):
    live, copy, scratch = copied
    p = live / "data" / "s" / "rows.jsonl"
    p.write_bytes(b'{"a":1}\n{"a":2}\n{"a":3}\n{"a":4}\n{"a":5}\n')       # rows appended
    x = live / "data" / "s" / "x.json"
    x.write_text('{"x": 2}')                                              # rewritten whole
    _touch_after(x)
    n = live / "data" / "s" / "new.json"
    n.write_text("{}")                                                    # born since
    _touch_after(n)
    (live / "data" / "s" / "other.json").unlink()                         # gone since
    d = _drill(live, copy, scratch)
    assert d.ok, d.problems
    assert (d.held, d.grown_rows, d.changed_since, d.born_since, d.gone_since) == (1, 2, 1, 1, 1)


# ------------------------------------------------------------------ red plants
def test_plant_a_copy_that_lost_a_row_fails_although_its_own_manifest_agrees(copied):
    live, copy, scratch = copied
    _reseal(copy, "data/s/rows.jsonl", b'{"a":1}\n{"a":3}\n')
    assert B.restore_drill(str(copy), str(scratch / "old")).ok      # the existing drill passes it
    d = _drill(live, copy, scratch)
    assert not d.ok and any("rows.jsonl" in s and "last-row" in s for s in d.problems), d.problems


def test_plant_a_middle_row_changed_with_count_and_last_row_equal_fails(copied):
    """The ruled check alone (row count + last-row hash) passes this copy; the
    whole-prefix comparison (RFC 9162 s2.1.4's consistency: the first m inputs
    equal) does not. What the mechanism does that the ruled check does not."""
    live, copy, scratch = copied
    bad = b'{"a":1}\n{"a":9}\n{"a":3}\n'
    good = (live / "data" / "s" / "rows.jsonl").read_bytes()[:len(bad)]
    assert bad.count(b"\n") == good.count(b"\n") and bad.splitlines()[-1] == good.splitlines()[-1]
    _reseal(copy, "data/s/rows.jsonl", bad)
    d = _drill(live, copy, scratch)
    assert not d.ok and any("rows.jsonl" in s and "not a prefix" in s for s in d.problems), d.problems


def test_plant_a_byte_flipped_on_the_way_back_fails_the_restore(copied):
    live, copy, scratch = copied
    p = copy / "stores" / "data" / "s" / "x.json"
    p.write_bytes(p.read_bytes().replace(b"1", b"7"))
    d = _drill(live, copy, scratch)
    assert not d.ok and any("x.json" in s and "restored" in s for s in d.problems), d.problems


def test_plant_a_store_missing_from_the_copy_fails(copied):
    live, copy, scratch = copied
    (copy / "stores" / "data" / "s" / "other.json").unlink()
    d = _drill(live, copy, scratch)
    assert not d.ok and any("other.json" in s and "missing" in s for s in d.problems), d.problems


def test_plant_a_live_store_the_copy_never_held_fails(copied):
    live, copy, scratch = copied
    (live / "data" / "s" / "old.jsonl").write_bytes(b'{"b":1}\n')        # written BEFORE the copy began
    d = _drill(live, copy, scratch)
    assert not d.ok and any("old.jsonl" in s and "not in the copy" in s for s in d.problems), d.problems


def test_plant_a_whole_file_store_the_copy_holds_stale_fails(copied):
    live, copy, scratch = copied
    _reseal(copy, "data/s/x.json", b'{"x": 0}')
    d = _drill(live, copy, scratch)
    assert not d.ok and any("x.json" in s and "before the copy began" in s for s in d.problems), d.problems


def test_plant_a_live_store_with_fewer_rows_than_its_copy_fails(copied):
    live, copy, scratch = copied
    p = live / "data" / "s" / "rows.jsonl"
    p.write_bytes(b'{"a":1}\n')
    _touch_after(p)                         # even written after the copy: an append-only store never shrinks
    d = _drill(live, copy, scratch)
    assert not d.ok and any("rows.jsonl" in s and "1 row(s)" in s for s in d.problems), d.problems


# ------------------------------------------------------------------ cadence and reading
NOW = 1_000_000_000.0
RUN = {"kind": "run", "stamp": "d", "epoch": NOW - 3600, "copy_ok": True, "drill_ok": True, "pushes": []}


def test_the_store_drill_is_due_quarterly_as_ruled():
    rows = [dict(RUN, stamp="2026-01-01", store_drill_ok=True)]
    assert not B.drill_due(rows, "2026-04-01", B.STORE_DRILL_EVERY_DAYS, key="store_drill_ok")
    assert B.drill_due(rows, "2026-04-02", B.STORE_DRILL_EVERY_DAYS, key="store_drill_ok")
    assert B.drill_due([dict(RUN, stamp="2026-01-01")], "2026-01-02", B.STORE_DRILL_EVERY_DAYS,
                       key="store_drill_ok")                         # never drilled: due at once


@pytest.mark.parametrize("rows,state", [
    ([dict(RUN, store_drill_ok=True)], "OK"),
    ([dict(RUN, store_drill_ok=False, store_drill_problems=["x"])], "STORE_DRILL_FAILED"),
    ([dict(RUN, epoch=NOW - 100 * 86400, store_drill_ok=None), dict(RUN)], "STORE_DRILL_OVERDUE"),
    ([dict(RUN, epoch=NOW - 100 * 86400), dict(RUN, epoch=NOW - 60 * 86400, store_drill_ok=True),
      dict(RUN)], "OK"),
])
def test_the_reading_names_a_failed_or_overdue_store_drill(rows, state):
    r = B.reading(rows, NOW)
    assert r["state"] == state, r
    assert r["severity"] == (None if state == "OK" else "AMBER")
