r"""CL-359 (F103) — a cache CSV and its sidecar are read as ONE pair.

The fault: the trusted-prefix rule, the source identity and the provenance
census each read the series and its record at two different moments, outside
the pair lock and without comparing the record's `content_digest` with the
bytes read, so a publish landing between the two reads paired one vintage's
series with another's record. Research: `research/R-CL359-cache-pair-joint-read.md`.
Gate: `scripts/mc_cl359_cache_pair_joint_read.py`.

Every test runs on a temporary cache (`market_data.CACHE` pointed at it), so
no live store is read or written. "Another process publishes" is played by
writing the pair on disk WITHOUT going through this process's data layer,
which is exactly what a publish from another loop looks like to it.
"""

from __future__ import annotations

import json
import pathlib

import pytest

from adaptive_apex.data_vendors import market_data as M
from adaptive_apex.series import cache_provenance as cp
from adaptive_apex.series import fingerprint as fp
from adaptive_apex.series import provenance as pv
from adaptive_apex.series import trusted_series as tsx


@pytest.fixture
def md(tmp_path, monkeypatch):
    monkeypatch.setattr(M, "CACHE", tmp_path)
    monkeypatch.setattr(M, "VINTAGES", tmp_path / "vintages")
    monkeypatch.setattr(M, "_SERVED_SIDECAR", {})
    monkeypatch.setattr(M, "_TOUCHED", {})
    return M


def _sidecar(bars: int, trusted: int, *, symbol: str = "TEST.US",
             basis: str = "SESSION_CALENDAR") -> dict:
    out = {
        "schema_version": pv.SCHEMA_VERSION,
        "series_id": f"{symbol}@86400s",
        "bar_interval_seconds": 86400,
        "timestamp_unit": "seconds",
        "timestamp_convention": "open",
        "interval_declared_by": "VENDOR_DOCUMENTED",
        "symbol": symbol,
        "venue": "ibkr",
        "source": "eodhd",
        "trusted_bars": trusted,
        "bars": bars,
        "completeness_basis": basis,
    }
    assert not [k for k in pv._REQUIRED if k not in out]
    return out


def _text(bars: int, offset: float = 0.0) -> str:
    return "date,value\n" + "\n".join(
        f"{1_700_000_000 + i * 86400},{100 + i + offset}" for i in range(bars))


def _put(path: pathlib.Path, text: str, sidecar: dict, *, digest: bool = True):
    """Write a pair on disk as ANOTHER process's publish would land: whole
    files, the sidecar carrying the digest of the text, nothing recorded in
    this process's data layer."""
    sc = dict(sidecar)
    if digest:
        sc[fp.SIDECAR_DIGEST] = fp.fingerprint_text(text).digest
    path.write_text(text, encoding="utf-8")
    path.with_suffix(".provenance.json").write_text(json.dumps(sc), encoding="utf-8")


def _rows(text: str) -> list:
    return [(r.split(",")[0], float(r.split(",")[1]))
            for r in text.splitlines()[1:] if r]


def _door(path):
    return M._read_cached(path, lambda rows: [(r["date"], float(r["value"])) for r in rows])


# ─────────────────────────────────────────────────────── the pair-read entry point

def test_read_pair_returns_one_checked_pair(md, tmp_path):
    p = tmp_path / "TEST_US_daily.csv"
    _put(p, _text(50), _sidecar(50, 49))
    pr = M.read_pair(p)
    assert pr.digest_state == "AGREE" and pr.sidecar_state == "OK"
    assert pr.rows == 50 == cp.rows_in(p)
    assert json.loads(pr.sidecar_text)["trusted_bars"] == 49
    assert pr.spelling == "suffix-replaced"


def test_read_pair_refuses_a_sidecar_describing_other_bytes(md, tmp_path):
    """The plant: the CSV is replaced and the sidecar still describes the old
    one. Its twin above (a whole pair) reads AGREE on the same path."""
    p = tmp_path / "TEST_US_daily.csv"
    _put(p, _text(50), _sidecar(50, 49))
    p.write_text(_text(51), encoding="utf-8")
    with pytest.raises(M.CachePairMismatch):
        M.read_pair(p)
    ev = [json.loads(l) for l in (tmp_path / M.PUBLISH_EVENTS).read_text().splitlines()]
    assert ev[-1]["kind"] == "mismatch" and ev[-1]["reader"] == "read_pair"


def test_read_pair_hashes_even_where_the_door_trigger_would_not(md, tmp_path):
    """The door hashes only when the CSV is newer than its sidecar. A joint
    reader hashes always: here the sidecar is the NEWER file and describes
    other bytes, which the door's trigger would pass."""
    import os
    p = tmp_path / "TEST_US_daily.csv"
    _put(p, _text(50), _sidecar(50, 49))
    side = p.with_suffix(".provenance.json")
    sc = json.loads(side.read_text())
    sc[fp.SIDECAR_DIGEST] = fp.fingerprint_text(_text(51)).digest
    side.write_text(json.dumps(sc))
    st = p.stat().st_mtime_ns
    os.utime(side, ns=(st + 10**9, st + 10**9))
    with pytest.raises(M.CachePairMismatch):
        M.read_pair(p)


def test_read_pair_serves_a_committed_pending_pair_and_writes_nothing(md, tmp_path):
    """A publish whose renames a reader refused leaves the pair COMMITTED and
    pending. `read_pair` serves it as the door would, but finishes nothing:
    the census runs in the suite and must never apply a live publish. Its
    twin, an UNCOMMITTED pending (a publish killed while staging), is ignored
    and the live pair read."""
    from adaptive_apex.runtime import durable_replace as D
    p = tmp_path / "TEST_US_daily.csv"
    side = p.with_suffix(".provenance.json")
    _put(p, _text(10), _sidecar(10, 10))
    new_text = _text(11)
    sc = _sidecar(11, 11)
    sc[fp.SIDECAR_DIGEST] = fp.fingerprint_text(new_text).digest
    pathlib.Path(D.pending_path(p)).write_text(new_text, encoding="utf-8")
    pathlib.Path(D.pending_path(side)).write_text(json.dumps(sc), encoding="utf-8")
    names = lambda: sorted(x.name for x in tmp_path.iterdir()           # noqa: E731
                           if not x.name.endswith(".rwlock"))
    before = names()
    pr = M.read_pair(p)
    assert pr.rows == 11 and pr.digest_state == "AGREE"
    assert names() == before
    assert p.read_text(encoding="utf-8") == _text(10)
    pathlib.Path(D.pending_path(side)).unlink()          # now UNCOMMITTED
    pr = M.read_pair(p)
    assert pr.rows == 10 and pr.digest_state == "AGREE"


def test_read_pair_states_what_it_could_not_check(md, tmp_path):
    p = tmp_path / "A_daily.csv"
    _put(p, _text(5), _sidecar(5, 5), digest=False)
    assert M.read_pair(p).digest_state == "NO_DIGEST"
    q = tmp_path / "B_daily.csv"
    q.write_text(_text(5), encoding="utf-8")
    assert M.read_pair(q).sidecar_state == "ABSENT"
    r = tmp_path / "C_daily.csv"
    _put(r, _text(5), _sidecar(5, 5))
    r.with_name(r.name + ".provenance.json").write_text("{}", encoding="utf-8")
    assert M.read_pair(r).sidecar_state == "AMBIGUOUS"
    with pytest.raises(FileNotFoundError):
        M.read_pair(tmp_path / "missing_daily.csv")


# ─────────────────────────────────────────────────────── the served record

def test_the_door_serves_the_sidecar_read_with_the_series(md, tmp_path):
    p = tmp_path / "TEST_US_daily.csv"
    _put(p, _text(30), _sidecar(30, 29))
    assert M.served_sidecar(p) == (False, None)
    _door(p)
    served, text = M.served_sidecar(p)
    assert served and json.loads(text)["trusted_bars"] == 29


def test_a_publish_serves_the_exact_text_it_wrote(md, tmp_path):
    p = tmp_path / "TEST_US_daily.csv"
    M._publish(p, _text(20), _sidecar(20, 19))
    served, text = M.served_sidecar(p)
    assert served
    assert text == p.with_suffix(".provenance.json").read_text(encoding="utf-8")


# ─────────────────────────────────────────────────────── the trusted-prefix rule

def test_the_rule_reads_the_record_of_the_series_in_hand(md, tmp_path):
    """THE FAULT, replayed. The loop gets a series from the door; another
    process then republishes the pair with the SAME bar count and a
    different trusted prefix (a restated tail). Before the fix the rule read
    the new record against the old series and excluded by it. Now it reads
    the record served with the series."""
    p = tmp_path / "TEST_US_daily.csv"
    _put(p, _text(40), _sidecar(40, 40))
    series = _door(p)
    _put(p, _text(40, offset=0.5), _sidecar(40, 37))      # another process's publish
    r = tsx.trusted_reading(series, "TEST.US", "1d", cache_dir=tmp_path)
    assert r.state == "OK" and r.record_read == "served"
    assert r.trusted == 40 and r.bars_excluded == 0
    assert r.as_dict()["record_read"] == "served"


def test_the_twin_a_series_not_served_here_reads_the_record_once_and_says_so(md, tmp_path):
    p = tmp_path / "TEST_US_daily.csv"
    _put(p, _text(40), _sidecar(40, 37))
    r = tsx.trusted_reading(_rows(_text(40)), "TEST.US", "1d", cache_dir=tmp_path)
    assert r.state == "OK" and r.record_read == "separate"
    assert r.trusted == 37 and r.bars_excluded == 3


def test_the_count_prefix_and_basis_come_from_one_record(md, tmp_path, monkeypatch):
    """Each of the three fields once had its own read. A sidecar that changes
    between reads must not mix them: the plant swaps the file after the first
    read of it, and every field must still be the first record's."""
    p = tmp_path / "TEST_US_daily.csv"
    _put(p, _text(40), _sidecar(40, 38, basis="FIRST"))
    import adaptive_apex.runtime.durable_replace as D
    real_read = D.read_shared_text
    seen = {"n": 0}

    def read_then_swap(path, *a, **k):
        text = real_read(path, *a, **k)
        seen["n"] += 1
        if seen["n"] == 1:
            _put(p, _text(41), _sidecar(41, 40, basis="SECOND"))
        return text

    monkeypatch.setattr(D, "read_shared_text", read_then_swap)
    r = tsx.trusted_reading(_rows(_text(40)), "TEST.US", "1d", cache_dir=tmp_path)
    assert (r.state, r.trusted, r.basis) == ("OK", 38, "FIRST"), r.as_dict()


def test_a_canonical_spelling_still_goes_through_the_ambiguity_check(md, tmp_path):
    p = tmp_path / "TEST_US_daily.csv"
    _put(p, _text(10), _sidecar(10, 10))
    series = _door(p)
    p.with_name(p.name + ".provenance.json").write_text("{}", encoding="utf-8")
    r = tsx.trusted_reading(series, "TEST.US", "1d", cache_dir=tmp_path)
    assert r.state == "RECORD_AMBIGUOUS"


# ─────────────────────────────────────────────────────── the source identity

def test_the_source_identity_is_the_record_served_with_the_series(md, tmp_path):
    p = M.cache_path("TEST.US", "1d")
    _put(p, _text(25), _sidecar(25, 25))
    _door(p)
    want = fp.fingerprint_text(_text(25)).digest
    _put(p, _text(26), _sidecar(26, 26))                 # another process's publish
    assert M.source_identity("TEST.US", "1d")["digest"] == want


# ─────────────────────────────────────────────────────── the census

def test_the_census_counts_and_reads_each_pair_in_one_read(md, tmp_path):
    p = tmp_path / "TEST_US_daily.csv"
    _put(p, _text(60), _sidecar(60, 59))
    rep = cp.census("2026-10-29", str(tmp_path))
    (v,) = rep.verdicts
    assert v.record_state == "OK" and v.loaded_bars == 60 and v.trusted_bars == 59
    assert v.loaded_bars == cp.rows_in(p)


def test_the_census_names_a_pair_whose_record_describes_other_bytes(md, tmp_path):
    p = tmp_path / "TEST_US_daily.csv"
    _put(p, _text(60), _sidecar(60, 59))
    p.write_text(_text(61), encoding="utf-8")
    (v,) = cp.census("2026-10-29", str(tmp_path)).verdicts
    assert v.record_state == "PAIR_MISMATCH" and "describes" in v.reason
    assert v.loaded_bars is None and v.trusted_bars is None


def test_the_census_agrees_with_the_per_instrument_verdict_at_rest(md, tmp_path):
    """The twin: at rest the one-read census and the old two-read path give
    the same verdict for every state they share."""
    _put(tmp_path / "A_US_daily.csv", _text(30), _sidecar(30, 29, symbol="A.US"))
    _put(tmp_path / "B_US_daily.csv", _text(30), {"bars": 30})
    (tmp_path / "C_US_daily.csv").write_text(_text(30), encoding="utf-8")
    new = {v.instrument: v for v in cp.census("2026-10-29", str(tmp_path), check_spacing=True).verdicts}
    for stem, v in new.items():
        old = cp.verdict_for(stem, cp.rows_in(tmp_path / f"{stem}_daily.csv"),
                             str(tmp_path), check_spacing=True)
        assert (v.record_state, v.loaded_bars, v.trusted_bars, v.symbol_agrees,
                v.spacing_state) == (old.record_state, old.loaded_bars,
                                     old.trusted_bars, old.symbol_agrees,
                                     old.spacing_state), stem


# ─────────────────────────────────────────────────────── the text parsers

def test_parsing_from_text_is_the_file_loader_s_parse(tmp_path):
    p = tmp_path / "X_daily.csv"
    _put(p, _text(12), _sidecar(12, 11))
    side = p.with_suffix(".provenance.json")
    assert pv.provenance_from_text(side.read_text(encoding="utf-8"), side) == pv.load_provenance(p)
    assert pv.timestamps_from_csv_text(_text(12), p) == pv.read_timestamps(p)
    with pytest.raises(pv.ProvenanceMalformed):
        pv.provenance_from_text("[1, 2]", side)
    with pytest.raises(pv.ProvenanceMalformed):
        pv.provenance_from_text("not json", side)


# ─────────────────────────────────────────────────────── the vanished name

def test_a_name_gone_mid_publish_is_looked_at_again_under_the_lock(md, tmp_path):
    """The gate's finding: a publish's rename leaves the name absent for a
    moment, and the rule read a served series as FILE_ABSENT. The plant
    holds the pair lock with the CSV renamed away, as a publish does, and
    restores it; the resolver must wait for the lock and find the file."""
    import threading
    import time as _t
    from adaptive_apex.governance.locked_append import pair_lock
    p = tmp_path / "TEST_US_daily.csv"
    _put(p, _text(10), _sidecar(10, 10))
    with pair_lock(p):
        pass                                            # the pair has a lock file
    held, done = threading.Event(), threading.Event()

    def publisher():
        with pair_lock(p):
            p.rename(p.with_suffix(".away"))
            held.set()
            _t.sleep(0.3)
            p.with_suffix(".away").rename(p)
        done.set()

    th = threading.Thread(target=publisher)
    th.start()
    held.wait()
    read = tsx.resolve_cache_read("TEST.US", "1d", cache_dir=tmp_path)
    th.join()
    assert read.path == p


def test_the_twin_a_file_that_never_existed_is_absent_and_leaves_no_lock(md, tmp_path):
    read = tsx.resolve_cache_read("NONE.US", "1d", cache_dir=tmp_path)
    assert read.path is None
    assert not list(tmp_path.glob("NONE*"))
