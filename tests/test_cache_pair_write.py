"""L06 `CR-CACHE-PAIR-WRITE` (fault CL-61, ledger addendum 590) — the series
cache is read and written under a per-pair lock, so a concurrent reader cannot
observe a half-written pair.

THE GAP THESE TESTS PIN. `data_vendors/market_data.py` rewrote a cache CSV and
its `.provenance.json` sidecar with two in-place `write_text` calls while two
other daemons read the same directory. MEASURED on this machine
(`scripts/mc_cache_pair_write.py`): without a lock, 283 of 3,617 reads were
clean — 2,042 short, 1,272 unparseable, 1,953 with a sidecar disagreeing with
the CSV beside it.

WHAT THE MECHANISM DOES THAT A CHECK DOES NOT REQUIRE. Nothing in the estate
checks cache-pair integrity, and nothing could: the window is microseconds and
the evidence is gone by the time a nightly runs. So the mechanism is not a
detector but an exclusion — and the two things it must get right, both pinned
below, are that the READER locks too (locking only the writer leaves 1,684
short reads) and that the lock is RE-ENTRANT (`get_bars` delegates to
`get_daily`, so a naive lock self-deadlocks).

NOT tmp + `os.replace`, which is what CL-61 prescribes and what
`data_vendors/storage.py` already does: on this platform it fails 99%+ of
writes with `PermissionError [WinError 5]`, because a Windows reader's open
handle denies the delete a replace needs (`research/R-CL61-cache-pair-write.md`
§4, §5).
"""

from __future__ import annotations

import ast
import csv
import json
import os
import threading
import time
from pathlib import Path

import pytest

from adaptive_apex.data_vendors import market_data as md
from adaptive_apex.governance.locked_append import AppendLockTimeout, pair_lock

REPO = Path(__file__).resolve().parents[1]
MD_SRC = (REPO / "adaptive_apex" / "data_vendors" / "market_data.py").read_text(
    encoding="utf-8")


# ----------------------------------------------------------------- the lock
def test_the_pair_lock_is_re_entrant_within_one_thread(tmp_path):
    """`get_bars`'s `1d` branch RETURNS `get_daily(...)`, so the same lock is
    taken twice in one call. Without re-entrancy that is a self-deadlock until
    the timeout — the second acquire is a different file handle on the same
    byte range."""
    p = tmp_path / "x.csv"
    p.write_text("date,value\n", encoding="utf-8")
    with pair_lock(p):
        with pair_lock(p):
            with pair_lock(p):
                pass
    # and it is genuinely released afterwards, not leaked by the nesting
    with pair_lock(p, timeout=1.0):
        pass


def test_the_lock_still_excludes_another_thread(tmp_path):
    """Re-entrancy is PER THREAD. A second thread must wait."""
    p = tmp_path / "x.csv"
    p.write_text("date,value\n", encoding="utf-8")
    got, blocked = [], []

    def other():
        try:
            with pair_lock(p, timeout=0.3):
                got.append(True)
        except AppendLockTimeout:
            blocked.append(True)

    with pair_lock(p):
        t = threading.Thread(target=other)
        t.start()
        t.join()
    assert blocked == [True] and got == [], (got, blocked)
    # once released, the same thread's lock is available again
    t2 = threading.Thread(target=other)
    t2.start()
    t2.join()
    assert got == [True]


def test_a_timeout_raises_and_never_proceeds_unlocked(tmp_path):
    """Proceeding without the lock would be the fault with extra steps."""
    p = tmp_path / "x.csv"
    p.write_text("date,value\n", encoding="utf-8")
    done = threading.Event()

    def holder():
        with pair_lock(p):
            done.wait(2.0)

    t = threading.Thread(target=holder)
    t.start()
    time.sleep(0.05)
    try:
        with pytest.raises(AppendLockTimeout):
            with pair_lock(p, timeout=0.1):
                pass
    finally:
        done.set()
        t.join()


def test_the_lock_file_sits_beside_the_thing_it_guards(tmp_path):
    """The disposable-cache ruling (addendum 132) must keep working: "delete
    the directory wholesale and everything refetches on demand". A lock kept
    anywhere else would survive the delete."""
    p = tmp_path / "sub" / "x.csv"
    p.parent.mkdir()
    p.write_text("date,value\n", encoding="utf-8")
    with pair_lock(p):
        pass
    locks = [f for f in os.listdir(p.parent) if f.endswith(".rwlock")]
    assert locks == ["x.csv.rwlock"], locks
    # nothing outside the guarded directory
    assert not [f for f in os.listdir(tmp_path) if f.endswith(".rwlock")]


def test_distinct_pairs_take_distinct_locks(tmp_path):
    """Three instruments must not wait on each other. The exact form of "the
    scope is the pair" — `scripts/mc_cache_pair_write.py`'s I7, whose first
    version compared throughput and was a coin flip."""
    for i in range(3):
        p = tmp_path / f"s{i}.csv"
        p.write_text("date,value\n", encoding="utf-8")
        with pair_lock(p):
            pass
    assert len({f for f in os.listdir(tmp_path)
                if f.endswith(".rwlock")}) == 3


# --------------------------------------------------- the door is the one owner
def test_market_data_has_exactly_one_write_pair_and_it_is_in_publish():
    """The pin that makes a new unguarded write site fail.

    Four functions wrote a CSV and a sidecar each — eight in-place writes. They
    are now one pair inside `_publish`, which holds the lock across both.

    F98 / CL-336 (2026-10-20): the pair is published by ONE kill-safe call,
    `durable_replace.write_texts`, staging both files before either is
    renamed. The invariant is unchanged — every cache write is the pair in
    `_publish` — and this pin now reads it in that shape: exactly one write
    site in the module, in `_publish`, publishing the CSV and its sidecar.
    A new `write_text` / `write_bytes` anywhere, or a second durable write,
    still fails it.
    """
    tree = ast.parse(MD_SRC)
    sites = []
    for node in ast.walk(tree):
        if isinstance(node, ast.Call) and getattr(node.func, "attr", "") \
                in ("write_text", "write_bytes", "write_texts"):
            fn = ""
            for f in ast.walk(tree):
                if isinstance(f, (ast.FunctionDef, ast.AsyncFunctionDef)) \
                        and f.lineno <= node.lineno \
                        and (f.end_lineno or f.lineno) >= node.lineno:
                    fn = f.name
            sites.append((fn, node.lineno, node))
    assert [s[0] for s in sites] == ["_publish"], [s[:2] for s in sites]
    call = sites[0][2]
    assert call.func.attr == "write_texts"
    pair = ast.unparse(call.args[0])
    assert "path, text" in pair and "provenance.json" in pair, pair


def test_every_cache_read_in_the_door_goes_through_the_locked_reader():
    """A read branch that opens the CSV itself is the fault returning."""
    assert "csv.DictReader(path.open(" not in MD_SRC
    assert MD_SRC.count("_read_cached(") == 5     # 1 def + 4 call sites


def test_the_csv_and_its_sidecar_are_published_inside_ONE_acquisition(tmp_path,
                                                                     monkeypatch):
    """The pair is the unit. L04 put the completeness declaration in the
    sidecar, so a CSV published without it is a completeness answer about a
    different series."""
    events = []
    real = md.pair_lock

    import contextlib

    @contextlib.contextmanager
    def spy(path, **kw):
        events.append(("acquire", str(path)))
        with real(path, **kw):
            yield
        events.append(("release", str(path)))

    monkeypatch.setattr(md, "pair_lock", spy)
    monkeypatch.setattr(md, "CACHE", tmp_path)
    p = tmp_path / "ZZZ_daily.csv"
    md._publish(p, "date,value\n2026-01-01,1.0", {"bars": 1})
    assert events == [("acquire", str(p)), ("release", str(p))], events
    assert p.exists() and p.with_suffix(".provenance.json").exists()
    assert json.loads(p.with_suffix(".provenance.json").read_text(
        encoding="utf-8"))["bars"] == 1


def test_the_locked_reader_takes_the_lock_and_returns_the_parse(tmp_path,
                                                               monkeypatch):
    events = []
    real = md.pair_lock
    import contextlib

    @contextlib.contextmanager
    def spy(path, **kw):
        events.append(str(path))
        with real(path, **kw):
            yield

    monkeypatch.setattr(md, "pair_lock", spy)
    p = tmp_path / "a.csv"
    p.write_text("date,value\n2026-01-01,2.5\n2026-01-02,3.5\n", encoding="utf-8")
    got = md._read_cached(p, lambda rows: [(r["date"], float(r["value"]))
                                           for r in rows])
    assert got == [("2026-01-01", 2.5), ("2026-01-02", 3.5)]
    assert events == [str(p)]


def test_get_bars_delegating_to_get_daily_does_not_deadlock(tmp_path,
                                                            monkeypatch):
    """The nesting that re-entrancy exists for, through the SHIPPED path.

    `refresh=False` with the file present keeps the fetch and the network out
    of it: this is the cache-read branch only.
    """
    monkeypatch.setattr(md, "CACHE", tmp_path)
    (tmp_path / "BTC-USD_CC_daily.csv").write_text(
        "date,value\n2026-01-01,100.0\n2026-01-02,101.0\n", encoding="utf-8")
    got = md.get_bars({"symbol": "BTC-USD.CC", "source": "eodhd"},
                      interval="1d", fetched_on="2026-10-05", refresh=False)
    assert got == [("2026-01-01", 100.0), ("2026-01-02", 101.0)]


def test_a_reader_under_the_lock_never_sees_a_half_pair(tmp_path, monkeypatch):
    """The fault, reproduced and then excluded, with the shipped functions.

    A writer thread publishes repeatedly while a reader thread reads; under the
    lock the CSV's own row count and the sidecar's `bars` must always agree.
    Without the lock this is 1,953 disagreements in 4 seconds
    (`scripts/mc_cache_pair_write.py`, arm A's `skew`).
    """
    monkeypatch.setattr(md, "CACHE", tmp_path)
    p = tmp_path / "PAIR_daily.csv"
    md._publish(p, "date,value\n2026-01-01,1.0", {"bars": 1})
    stop = threading.Event()
    skew, reads = [], []

    def write():
        n = 2
        while not stop.is_set():
            rows = "\n".join(f"2026-01-{i + 1:02d},{i}" for i in range(n))
            md._publish(p, "date,value\n" + rows, {"bars": n})
            n = 2 if n > 60 else n + 1

    def read():
        while not stop.is_set():
            with pair_lock(p):
                with p.open(encoding="utf-8") as fh:
                    rows = sum(1 for _ in csv.DictReader(fh))
                bars = json.loads(
                    p.with_suffix(".provenance.json").read_text(
                        encoding="utf-8"))["bars"]
            reads.append(1)
            if rows != bars:
                skew.append((rows, bars))

    ts = [threading.Thread(target=write), threading.Thread(target=read)]
    for t in ts:
        t.start()
    time.sleep(1.0)
    stop.set()
    for t in ts:
        t.join()
    assert len(reads) > 20, f"only {len(reads)} reads — the test proved nothing"
    assert skew == [], skew[:5]


def test_the_lock_is_imported_from_the_module_that_owns_it():
    """ONE definition of this platform's lock on this estate. `locked_append`
    owns `msvcrt.locking` / `fcntl.flock`; `market_data` must not grow its
    own."""
    assert ("from adaptive_apex.governance.locked_append import pair_lock"
            in MD_SRC)
    assert "msvcrt" not in MD_SRC and "fcntl" not in MD_SRC
