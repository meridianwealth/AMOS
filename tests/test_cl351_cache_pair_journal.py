"""CL-351 (F98's second row) — the cache pair is never written in place, a
pair cut between its renames is finished or detected, and no standing loop
reads the cache with a plain open.

Research note `research/R-CL351-cache-pair-journal.md`; gate
`scripts/mc_cl351_cache_pair_journal.py`. Every plant has a healthy twin on
the same path, differing only by the defect.
"""
from __future__ import annotations

import json
import os
import subprocess
import sys
import time
from pathlib import Path

import pytest

from adaptive_apex.runtime import durable_replace as D

WIN = os.name == "nt"


def _refuse_on_apply(monkeypatch, refuse_dst_suffixes=(".csv",)):
    """Refuse the APPLY rename onto a live file (a reader holding it), never
    the staging rename into `.pending`."""
    real = D.replace

    def fake(src, dst, **kw):
        if not dst.endswith(D.PENDING_SUFFIX) and dst.endswith(refuse_dst_suffixes):
            raise D.ReplaceRefused(src, dst, PermissionError(13, "held"), 7)
        return real(src, dst, **kw)
    monkeypatch.setattr(D, "replace", fake)


# ------------------------------------------------------------ the journal
def test_a_refused_apply_defers_and_writes_nothing_in_place(tmp_path, monkeypatch):
    a, b = tmp_path / "s.csv", tmp_path / "s.side"
    a.write_text("old\n"), b.write_text("old-side")
    before = (a.read_bytes(), b.read_bytes())
    _refuse_on_apply(monkeypatch, (".csv",))
    r = D.write_texts(((a, "new\n"), (b, "new-side")), if_refused="defer")
    assert r == D.DEFERRED
    assert (a.read_bytes(), b.read_bytes()) == before        # nothing written in place
    assert D.pending_state([a, b]) == "COMMITTED"
    monkeypatch.undo()
    out = D.recover_set([a, b])
    assert out["state"] == "COMMITTED" and not out["refused"]
    assert a.read_text() == "new\n" and b.read_text() == "new-side"
    assert D.pending_state([a, b]) == "CLEAN"


def test_the_in_place_plant_is_the_harm_and_defer_is_its_twin(tmp_path, monkeypatch):
    """Same set, same refusal: R-F98-2's `in_place` writes the live file
    (truncate then fill, what a kill tears); `defer` never opens it."""
    opened = []
    real_open = open

    def spy(p, mode="r", *a, **k):
        if "w" in mode and not str(p).endswith((".tmp", D.PENDING_SUFFIX)):
            opened.append(str(p))
        return real_open(p, mode, *a, **k)
    for mode, expect in (("in_place", True), ("defer", False)):
        a, b = tmp_path / f"{mode}.csv", tmp_path / f"{mode}.side"
        a.write_text("old\n"), b.write_text("o")
        opened.clear()
        _refuse_on_apply(monkeypatch, (".csv",))
        monkeypatch.setattr("builtins.open", spy)
        D.write_texts(((a, "new\n"), (b, "n")), if_refused=mode)
        monkeypatch.undo()
        assert (str(a) in opened) is expect, (mode, opened)


@pytest.mark.parametrize("present,state,result", [
    ((True, False), "UNCOMMITTED", ("old", "old")),   # staging cut: discarded
    ((False, True), "COMMITTED", ("old", "new")),     # first applied earlier: finish
    ((True, True), "COMMITTED", ("new", "new")),      # staged whole: apply both
    ((False, False), "CLEAN", ("old", "old")),
])
def test_the_last_files_pending_is_the_commit_record(tmp_path, present, state, result):
    a, b = tmp_path / "x.csv", tmp_path / "x.side"
    a.write_text("old"), b.write_text("old")
    for p, has in zip((a, b), present):
        if has:
            Path(D.pending_path(p)).write_text("new")
    assert D.pending_state([a, b]) == state
    D.recover_set([a, b])
    assert (a.read_text(), b.read_text()) == result
    assert D.pending_state([a, b]) == "CLEAN"


def test_a_newer_publish_supersedes_a_deferred_one_and_never_applies_it(tmp_path, monkeypatch):
    a, b = tmp_path / "y.csv", tmp_path / "y.side"
    a.write_text("v0"), b.write_text("v0")
    _refuse_on_apply(monkeypatch, (".csv", ".side"))
    assert D.write_texts(((a, "v1"), (b, "v1")), if_refused="defer") == D.DEFERRED
    assert D.write_texts(((a, "v2"), (b, "v2")), if_refused="defer") == D.DEFERRED
    assert Path(D.pending_path(a)).read_text() == "v2"
    monkeypatch.undo()
    D.recover_set([a, b])
    assert (a.read_text(), b.read_text()) == ("v2", "v2")


def test_clean_up_removes_the_commit_record_first(tmp_path, monkeypatch):
    """A kill mid-clean-up must leave UNCOMMITTED, never a stale commit
    record: removal runs last file first."""
    a, b = tmp_path / "z.csv", tmp_path / "z.side"
    a.write_text("v0"), b.write_text("v0")
    for p in (a, b):
        Path(D.pending_path(p)).write_text("stale")
    removed = []
    real = D._remove_quiet
    monkeypatch.setattr(D, "recover_set", lambda paths, **k: {"state": "X"})
    monkeypatch.setattr(D, "_remove_quiet", lambda p: (removed.append(p), real(p))[1])
    D.write_texts(((a, "v1"), (b, "v1")), if_refused="defer")
    assert removed[:2] == [D.pending_path(b), D.pending_path(a)]


@pytest.mark.skipif(not WIN, reason="the manager's kill is taskkill")
@pytest.mark.parametrize("point,raw,rec", [
    ("post_stage", "OLD", "OLD"),        # commit record not staged: discarded
    ("post_stage2", "OLD", "NEW"),       # staged whole: committed
    ("post_apply", "MISMATCH", "NEW"),   # cut between the two applies: finished
])
def test_a_real_kill_leaves_old_or_new_after_recovery(tmp_path, point, raw, rec):
    from adaptive_apex.runtime import kill_trial as K
    assert K._one_journal(str(tmp_path), point) == (raw, rec)


# ------------------------------------------------------------ the door
@pytest.fixture
def md(tmp_path, monkeypatch):
    from adaptive_apex.data_vendors import market_data as M
    monkeypatch.setattr(M, "CACHE", tmp_path)
    monkeypatch.setattr(M, "VINTAGES", tmp_path / "vintages")
    return M


def _events(p):
    f = p / "publish_events.jsonl"
    return [json.loads(l) for l in f.read_text().splitlines()] if f.exists() else []


def test_a_deferred_publish_is_served_by_the_door_and_recorded(md, tmp_path, monkeypatch):
    p = tmp_path / "A_US_daily.csv"
    md._publish(p, "date,value\n2020-01-01,1.0", {"symbol": "A.US"})
    _refuse_on_apply(monkeypatch, (".csv",))
    md._publish(p, "date,value\n2020-01-01,2.0", {"symbol": "A.US"})
    assert "1.0" in p.read_text()                              # outside readers: old, whole
    ev = [e for e in _events(tmp_path) if e["kind"] == "deferred"]
    assert ev and ev[-1]["pending"] == ["A_US_daily.csv", "A_US_daily.provenance.json"]
    # still refused at read: the door serves the COMMITTED pending pair
    rows = md._read_cached(p, lambda rows: rows)
    assert rows[0]["value"] == "2.0"
    from adaptive_apex.series import fingerprint as fp
    assert md.read_sidecar(p)[fp.SIDECAR_DIGEST] == fp.fingerprint_text(
        "date,value\n2020-01-01,2.0").digest
    monkeypatch.undo()
    assert md._read_cached(p, lambda rows: rows)[0]["value"] == "2.0"
    assert "2.0" in p.read_text()                               # applied by the read
    assert any(e["kind"] == "recovered" for e in _events(tmp_path))


def test_a_mixed_pair_is_a_miss_and_its_twin_is_data(md, tmp_path):
    p = tmp_path / "B_US_daily.csv"
    md._publish(p, "date,value\n2020-01-01,1.0", {"symbol": "B.US"})
    # twin: a whole pair whose CSV is NEWER than its sidecar but agrees
    t = time.time() + 5
    os.utime(p, (t, t))
    assert md._read_cached(p, lambda r: r)[0]["value"] == "1.0"
    # plant: the CSV replaced (a cut publish whose journal was lost)
    p.write_text("date,value\n2020-01-01,9.0", encoding="utf-8")
    os.utime(p, (t + 5, t + 5))
    with pytest.raises(md.CachePairMismatch):
        md._read_cached(p, lambda r: r)
    assert any(e["kind"] == "mismatch" for e in _events(tmp_path))


def test_a_mixed_pair_makes_get_daily_refetch(md, tmp_path, monkeypatch):
    p = tmp_path / "C_US_daily.csv"
    md._publish(p, "date,value\n2020-01-01,1.0", {"symbol": "C.US"})
    p.write_text("date,value\n2020-01-01,9.0", encoding="utf-8")
    t = time.time() + 10
    os.utime(p, (t, t))

    class Bar:
        def __init__(self, d, c):
            self.date, self.close, self.adjusted_close = d, c, c

    class Fake:
        def __init__(self, **k):
            pass

        def fetch_ohlcv(self, *a, **k):
            return [Bar("2020-01-01", 3.0)]
    import adaptive_apex.data_vendors.eodhd_adapter as E
    monkeypatch.setattr(E, "EodhdAdapter", Fake)
    monkeypatch.setattr(md, "_api_key", lambda: "k")
    monkeypatch.setattr(md, "_split_adjusted", lambda s, series: series)
    got = md.get_daily({"symbol": "C.US"}, fetched_on="2026-10-22")
    assert got == [("2020-01-01", 3.0)]
    assert md._read_cached(p, lambda r: r)[0]["value"] == "3.0"   # republished, one pair


def test_recover_pending_finishes_every_deferred_pair(md, tmp_path, monkeypatch):
    ps = [tmp_path / f"{n}_US_daily.csv" for n in "DE"]
    for p in ps:
        md._publish(p, "date,value\n2020-01-01,1.0", {"symbol": p.stem})
    monkeypatch.setattr(md, "recover_pending", lambda cache=None: {})
    _refuse_on_apply(monkeypatch, (".csv",))
    for p in ps:
        md._publish(p, "date,value\n2020-01-01,2.0", {"symbol": p.stem})
    monkeypatch.undo()
    out = md.recover_pending(tmp_path)
    assert out == {"found": 2, "applied": 2, "still_pending": 0}
    assert all("2.0" in p.read_text() for p in ps)


# ------------------------------------------------------- readers and blockers
@pytest.mark.skipif(not WIN, reason="Windows share modes")
def test_holders_names_the_process_that_holds_the_file(tmp_path):
    p = tmp_path / "held.csv"
    p.write_text("x")
    c = subprocess.Popen([sys.executable, "-c", f"f=open({str(p)!r}); import time; time.sleep(20)"])
    try:
        for _ in range(100):
            got = D.holders(p)
            if got:
                break
            time.sleep(0.05)
        assert c.pid in [h["pid"] for h in got]
    finally:
        c.kill()
    assert D.holders(tmp_path / "nobody.csv") == []


@pytest.mark.skipif(not WIN, reason="Windows share modes")
def test_a_shared_reader_does_not_block_the_rename_and_a_plain_one_does(tmp_path):
    p = tmp_path / "r.csv"
    p.write_text("old")
    for opener, refused in ((lambda q: open(q), True), (lambda q: D.open_shared(str(q)), False)):
        tmp = tmp_path / "new.tmp"
        tmp.write_text("new")
        with opener(p) as fh:
            try:
                D.replace(str(tmp), str(p), delays=(0.0,))
                got = False
            except D.ReplaceRefused:
                got = True
            assert fh.read() == "old"     # a held handle keeps the file it opened
        assert got is refused
        assert p.read_text() == ("old" if refused else "new")
        if tmp.exists():
            tmp.unlink()


def test_shared_reads_are_byte_identical_to_plain_reads(tmp_path):
    p = tmp_path / "a.csv"
    p.write_bytes(b"\xef\xbb\xbfa,b\r\n1,2\r\nx\n\xff")
    for kw in ({"encoding": "utf-8", "errors": "replace"},
               {"encoding": "utf-8", "errors": "replace", "newline": ""}):
        with open(p, **kw) as a, D.open_shared(str(p), kw["encoding"], newline=kw.get("newline"),
                                               errors="replace") as b:
            assert a.read() == b.read()
    assert D.read_shared_bytes(p) == p.read_bytes()
    q = tmp_path / "b.json"
    q.write_text('{"a": "\u00e9"}', encoding="utf-8-sig")
    assert D.read_shared_text(q, "utf-8-sig") == q.read_text(encoding="utf-8-sig")


# ------------------------------------------------------------ the census
def test_no_standing_loop_reads_the_cache_with_a_plain_open():
    from adaptive_apex.governance import cache_reader_census as C
    r = C.census()
    assert r["stale"] == [], r["stale"]
    assert r["findings"] == [], [(s["file"], s["line"], s["text"]) for s in r["findings"]]
    assert sum(s["kind"] == "SHARED" for s in r["sites"]) >= 25


@pytest.mark.parametrize("src,plain", [
    ('def f():\n    return open(CACHE / "x.csv").read()\n', 1),                 # plant
    ('def f():\n    return open_shared(str(CACHE / "x.csv")).read()\n', 0),     # twin
    ('def f():\n    p = os.path.join(root, "data", "cache", "x.csv")\n    return p and open(p).read()\n', 1),
    ('def f():\n    p = os.path.join(root, "data", "cache", "x.csv")\n    return read_shared_text(p)\n', 0),
    ('def f(symbol):\n    sc, _ = pv.resolve_sidecar(cache_path(symbol, "1d"))\n    return sc.read_text()\n', 1),
    ('def f(root):\n    c = []\n    c.append(os.path.join(root, "data", "cache", "x.csv"))\n'
     '    for p in c:\n        open(p).read()\n', 1),
    ('def f(root):\n    return open(os.path.join(root, "config", "x.yaml")).read()\n', 0),  # not the cache
    ('def f():\n    open(CACHE / "x.csv", "w").write("y")\n', 0),               # a write: F98's census
])
def test_the_census_rule_on_plants_and_twins(src, plain):
    from adaptive_apex.governance import cache_reader_census as C
    got = [s for s in C.read_sites(src, "m.py") if s["kind"] == "PLAIN"]
    assert len(got) == plain, got


def test_a_listed_reader_function_is_read_whatever_its_path_is_called():
    from adaptive_apex.governance import cache_reader_census as C
    src = "def read_closes(path):\n    with open(path) as fh:\n        return fh.read()\n"
    assert [s["kind"] for s in C.read_sites(src, "adaptive_apex/research/family_scope.py")] == ["PLAIN"]
    assert C.read_sites(src, "elsewhere.py") == []
