r"""F43 CR-TRUSTED-PREFIX (fault CL-142) — R-TB-4 at the sweep's own loader.

The research is `research/R-CL142-trusted-prefix-at-the-sweep.md`. Read §6
before changing anything here: two designs were refuted by running them, and
one of the invariants below exists only because a plausible implementation
would have failed it silently.

WHAT IS AND IS NOT ASSERTED HERE, STATED
==========================================
**Not asserted: that `trusted_bars` is CORRECT.** `series/provenance.py` says
in its own words that the field is a CLAIM whose truth rests on whoever wrote
the sidecar, checked only for internal consistency. A test that tried to
verify it would be asserting something no bar file can answer.

**Asserted instead: that the consumer HONOURS the claim, translates it
correctly through the resample, and says so when it cannot.** Those are the
three things CL-142 found missing, and each is checkable.

The live-cache tests skip by ABSENCE only — `data/cache/` is gitignored and
disposable by ruling (addendum 132), so a clone without it must not fail
here. A clone WITH it is checked against the real files.
"""

from __future__ import annotations

import json
import pathlib

import pytest

from adaptive_apex.series import provenance as pv
from adaptive_apex.series import trusted_series as tsx

REPO = pathlib.Path(__file__).resolve().parents[1]
CACHE = REPO / "data" / "cache"

#: The sidecar fields `provenance._REQUIRED` demands, as the fetcher writes
#: them. Built from `_REQUIRED` rather than listed, so a new required field
#: makes these tests construct it instead of silently omitting it.
def _sidecar(bars: int, trusted: int, *, interval_seconds: int = 86400,
             symbol: str = "TEST.US", basis: str = "SESSION_CALENDAR") -> dict:
    out = {
        "schema_version": pv.SCHEMA_VERSION,
        "series_id": f"{symbol}@{interval_seconds}s",
        "bar_interval_seconds": interval_seconds,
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
    missing = [k for k in pv._REQUIRED if k not in out]
    assert not missing, f"this fixture no longer builds a valid sidecar: {missing}"
    return out


def _write_series(tmp_path, stem: str, bars: int, trusted: int,
                  *, interval_seconds: int = 86400, step: int = 86400,
                  basis: str = "SESSION_CALENDAR",
                  declared_bars=None) -> pathlib.Path:
    """A cache CSV and its sidecar in the spelling the fetcher uses."""
    path = tmp_path / f"{stem}.csv"
    lines = ["date,value"]
    for i in range(bars):
        lines.append(f"{1_700_000_000 + i * step},{100 + i}")
    path.write_text("\n".join(lines), encoding="utf-8")
    sc = _sidecar(bars if declared_bars is None else declared_bars, trusted,
                  interval_seconds=interval_seconds, basis=basis)
    # F43 / CL-864 (2026-11-19): the fetcher writes `first` and `last` on
    # every sidecar; the resampled path places the prefix by stamp and reads
    # `last` where `origin_close` is absent, so the fixture carries them too.
    if bars:
        sc["first"] = str(1_700_000_000)
        sc["last"] = str(1_700_000_000 + (bars - 1) * step)
    path.with_suffix(pv.SIDECAR_SUFFIX).write_text(
        json.dumps(sc), encoding="utf-8")
    return path


def _series(path) -> list:
    rows = path.read_text(encoding="utf-8").splitlines()[1:]
    return [(r.split(",")[0], float(r.split(",")[1])) for r in rows if r]


# ───────────────────────────────────────────── the rule, where it applies

def test_the_declared_tail_is_refused_and_the_record_comes_with_it(tmp_path):
    """R-TB-4's own words: the series still loads, the tail is refused, and
    the exclusion is VISIBLE rather than silent."""
    path = _write_series(tmp_path, "TEST_US_daily", bars=600, trusted=599)
    r = tsx.trusted_reading(_series(path), "TEST.US", "1d", cache_dir=tmp_path)
    assert r.state == "OK"
    assert r.bars_in == 600 and len(r.kept) == 599
    assert r.bars_excluded == 1 and r.any_excluded
    # the record travels WITH the data — a caller cannot get one without
    # the other, which is `trusted_prefix`'s own contract carried up
    assert r.exclusion is not None
    assert r.exclusion.bars_excluded == 1
    assert r.exclusion.bars_present == 600
    assert r.exclusion.bars_trusted == 599
    assert "EXCLUDED" in r.note() and "SESSION_CALENDAR" in r.note()


def test_the_kept_series_is_a_prefix_and_never_a_reordering(tmp_path):
    """The one thing every consumer downstream relies on without saying so:
    `series[i]` must still be the same bar it was."""
    path = _write_series(tmp_path, "TEST_US_daily", bars=600, trusted=597)
    whole = _series(path)
    r = tsx.trusted_reading(whole, "TEST.US", "1d", cache_dir=tmp_path)
    assert r.kept == whole[:597]
    assert r.kept[0] == whole[0] and r.kept[-1] == whole[596]


def test_a_fully_trusted_series_is_untouched_and_says_so(tmp_path):
    """"Nothing excluded" must be distinguishable from "nothing asked"."""
    path = _write_series(tmp_path, "TEST_US_daily", bars=600, trusted=600)
    r = tsx.trusted_reading(_series(path), "TEST.US", "1d", cache_dir=tmp_path)
    assert r.state == "OK" and r.bars_excluded == 0
    assert not r.any_excluded and r.rule_reached
    assert "declared complete" in r.note()
    assert "NOT APPLIED" not in r.note()


# ──────────────────────────────── the resample translation (the hard part)

@pytest.mark.parametrize("interval,k", [("4h", 4), ("8h", 8)])
def test_the_trusted_count_is_translated_through_the_resample(tmp_path,
                                                              interval, k):
    """`get_bars` returns `hourly[k-1::k]` for 4h and 8h and writes NO file
    of its own, so the count must come from the 1h file divided by k.

    **A naive build applies the 1h count to the resampled series and drops
    about k times too many bars**, which nothing downstream would report.
    Measured against the live cache in the research note §5; asserted here on
    a constructed world so it is checked in a clone with no cache.
    """
    n = 400
    path = _write_series(tmp_path, "TEST_CC_1h", bars=n, trusted=n - 1,
                         interval_seconds=3600, step=3600,
                         basis="VENDOR_CLOSE_TIME")
    hourly = _series(path)
    resampled = hourly[k - 1::k]
    assert len(resampled) == n // k, "the fixture is not the vendor's rule"

    read = tsx.resolve_cache_read("TEST.CC", interval, cache_dir=tmp_path)
    assert read.factor == k and read.resampled_from == "1h"
    assert read.path is not None and read.path.name == "TEST_CC_1h.csv", (
        "a resampled interval must resolve to its SOURCE file; no file is "
        "ever written for 4h or 8h")

    r = tsx.trusted_reading(resampled, "TEST.CC", interval, cache_dir=tmp_path)
    assert r.state == "OK"
    assert r.trusted == (n - 1) // k
    assert len(r.kept) == (n - 1) // k
    # and the NAIVE answer is refused: applying the source count would have
    # kept n-1 bars of a series only n//k long
    assert len(r.kept) < n - 1


def test_a_resample_whose_untrusted_bar_is_not_a_group_close_loses_nothing(
        tmp_path):
    """The consequence found by RUNNING the arithmetic, not by reading it.

    A resampled bar closes at source index `(j+1)*k - 1`. When the untrusted
    source bar is not such an index it sits inside a trailing group the
    resample already dropped, so honouring the prefix excludes NOTHING — and
    that is right, not a miss. Measured on the live cache at 59 of 948 cells
    at 4h and 25 at 8h, against 232 at 1h (research note §5).
    """
    k, n = 4, 401                   # 401 hours: index 400 is not a close
    path = _write_series(tmp_path, "TEST_CC_1h", bars=n, trusted=n - 1,
                         interval_seconds=3600, step=3600,
                         basis="VENDOR_CLOSE_TIME")
    resampled = _series(path)[k - 1::k]
    r = tsx.trusted_reading(resampled, "TEST.CC", "4h", cache_dir=tmp_path)
    assert r.state == "OK"
    assert n // k == (n - 1) // k == 100
    assert r.bars_excluded == 0, (
        "the untrusted hour was the first of an incomplete group the "
        "resample had already dropped; excluding a 4h bar for it would "
        "throw away a complete one")


# ───────────────────────────────────── where the record cannot answer

@pytest.mark.parametrize("state,mutate", [
    ("RECORD_ABSENT", lambda p: p.with_suffix(pv.SIDECAR_SUFFIX).unlink()),
    ("RECORD_MALFORMED",
     lambda p: p.with_suffix(pv.SIDECAR_SUFFIX).write_text(
         json.dumps({"symbol": "TEST.US", "bars": 600}), encoding="utf-8")),
])
def test_an_unanswerable_record_excludes_nothing_and_names_its_state(
        tmp_path, state, mutate):
    """**THE DELIBERATE NO-OP, and the reason is on the record.** 146 cache
    files carry a record nothing can read, 134 of them the legacy `_ohlcv`
    shape. An exclusion needs a declaration — R-TB-4's whole mechanism IS
    the declaration — and refusing here would stop the creation loop over a
    sidecar that predates the schema. So nothing is excluded, and the state
    is named so a reader can tell it from a clean pass.
    """
    path = _write_series(tmp_path, "TEST_US_daily", bars=600, trusted=599)
    whole = _series(path)
    mutate(path)
    r = tsx.trusted_reading(whole, "TEST.US", "1d", cache_dir=tmp_path)
    assert r.state == state
    assert len(r.kept) == 600 and r.bars_excluded == 0
    assert r.exclusion is None and not r.rule_reached
    assert "NOT APPLIED" in r.note() and state in r.note()
    assert r.reason


def test_a_length_disagreement_refuses_the_slice_rather_than_guessing(
        tmp_path):
    """The check that is VACUOUS on today's stores and planted anyway.

    0 of 3,215 cells disagree today (research note §6), so this is the only
    place the behaviour is observed. A trusted count counts FROM THE START,
    so applying it to a series of another length drops the wrong bars — and
    the wrong bars are indistinguishable from the right ones downstream.
    """
    path = _write_series(tmp_path, "TEST_US_daily", bars=600, trusted=599,
                         declared_bars=590)
    r = tsx.trusted_reading(_series(path), "TEST.US", "1d", cache_dir=tmp_path)
    assert r.state == "LENGTH_DISAGREES"
    assert len(r.kept) == 600 and r.bars_excluded == 0
    assert "590" in r.reason and "600" in r.reason


def test_a_declaration_the_file_cannot_support_is_reported_not_clamped(
        tmp_path):
    """`trusted_prefix` RAISES on this and is right to; a sweep must not die
    of it. The torn record is reported and nothing is excluded, because which
    bars are complete is then UNKNOWABLE rather than fewer."""
    path = _write_series(tmp_path, "TEST_US_daily", bars=600, trusted=700,
                         declared_bars=600)
    r = tsx.trusted_reading(_series(path), "TEST.US", "1d", cache_dir=tmp_path)
    assert r.state == "DECLARATION_EXCEEDS_DATA"
    assert len(r.kept) == 600 and r.exclusion is None
    assert "700" in r.reason and "600" in r.reason
    # the underlying reader still refuses, which is what this wraps
    with pytest.raises(pv.IncompleteTailConsumed):
        pv.trusted_prefix(list(range(600)),
                          pv.load_provenance(path))


def test_an_absent_file_and_an_unknown_interval_are_different_states(
        tmp_path):
    r = tsx.trusted_reading([(1, 2.0)], "NOSUCH.US", "1d", cache_dir=tmp_path)
    assert r.state == "FILE_ABSENT"
    r = tsx.trusted_reading([(1, 2.0)], "NOSUCH.US", "1w", cache_dir=tmp_path)
    assert r.state == "INTERVAL_UNKNOWN"
    assert "1w" in r.reason


# ───────────────────────────────────────────────── the fold and the line

def test_the_fold_counts_what_the_rule_could_not_reach(tmp_path):
    """A sweep in which the rule reached nothing and one in which it reached
    everything and excluded nothing are DIFFERENT RUNS."""
    good = _write_series(tmp_path, "A_US_daily", bars=600, trusted=599)
    clean = _write_series(tmp_path, "B_US_daily", bars=600, trusted=600)
    broken = _write_series(tmp_path, "C_US_daily", bars=600, trusted=599)
    broken.with_suffix(pv.SIDECAR_SUFFIX).unlink()
    readings = [
        tsx.trusted_reading(_series(good), "A.US", "1d", cache_dir=tmp_path),
        tsx.trusted_reading(_series(clean), "B.US", "1d", cache_dir=tmp_path),
        tsx.trusted_reading(_series(broken), "C.US", "1d", cache_dir=tmp_path),
    ]
    f = tsx.fold(readings)
    assert f["cells"] == 3
    assert f["rule_reached"] == 2
    assert f["excluding"] == 1 and f["bars_excluded"] == 1
    assert f["by_state"] == {"OK": 2, "RECORD_ABSENT": 1}
    assert f["largest_exclusion"] == 1
    # the fold takes the RECORDED form, which is what the loop stores
    assert tsx.fold([r.as_dict() for r in readings]) == f
    line = tsx.line(f, "2026-10-08")
    assert "RECORD_ABSENT 1" in line and "reached 2" in line


# ───────────────────────────────────── the resolver, pinned BEHAVIOURALLY

#: The series the resolver pin reads. Its skip is keyed on THESE files, never
#: on the cache folder: the folder also holds what other writers leave in it
#: (the vintage ledgers under `vintages/`), and keyed on the folder the test
#: ran and failed whenever another test had created it (CL-333, F96).
_PINNED = (("BTC-USD.CC", "1d"), ("BTC-USD.CC", "1h"),
           ("BTC-USD.CC", "15m"), ("AMD.US", "1d"))


def _pinned_series_cached(cache_dir=None) -> bool:
    """Does any series the resolver pin reads exist under `cache_dir`?"""
    return any(tsx.resolve_cache_read(s, i, cache_dir=cache_dir).path is not None
               for s, i in _PINNED)


def test_cl333_plant_a_cache_folder_holding_only_vintages_is_no_series(tmp_path):
    """RED on the old skip: a cache folder that exists and holds only the
    vintage ledgers another test wrote is NOT a cached series, so the pin
    must skip there, not run and fail."""
    (tmp_path / "vintages").mkdir()
    (tmp_path / "vintages" / "PLANT_US_daily.jsonl").write_text("{}\n", encoding="utf-8")
    assert tmp_path.is_dir()                       # the old condition: run
    assert not _pinned_series_cached(tmp_path)     # the new one: skip


def test_cl333_twin_one_pinned_series_file_is_enough_to_run(tmp_path):
    """GREEN twin: one of the pinned files present means the pin runs."""
    (tmp_path / "amd_us_daily.csv").write_text("date,close\n2026-01-02,1\n",
                                               encoding="utf-8")
    assert _pinned_series_cached(tmp_path)


@pytest.mark.skipif(not _pinned_series_cached(),
                    reason="none of the series this pins is cached: data/cache "
                           "is gitignored and disposable (addendum 132); "
                           "skipped by the absence of its own files (CL-333)")
def test_the_resolver_names_the_file_get_bars_actually_reads():
    """`safe_stem` restates `market_data`'s inline rule, so it is pinned
    against BEHAVIOUR rather than against source text: the file this names
    must be the one `get_bars` reads, and a row count is how that is
    checked. A source-text pin would pass on a rule that had moved.
    """
    from adaptive_apex.data_vendors import market_data as md

    checked = 0
    for symbol, interval in _PINNED:
        read = tsx.resolve_cache_read(symbol, interval)
        if read.path is None:
            continue
        series = md.get_bars({"symbol": symbol, "source": "eodhd"},
                             interval=interval, fetched_on="2026-10-08")
        with read.path.open(encoding="utf-8") as fh:
            fh.readline()
            rows = sum(1 for line in fh if line.strip())
        assert rows == len(series), (
            f"{read.path.name} holds {rows} rows and get_bars returned "
            f"{len(series)} for {symbol} {interval}: the resolver names a "
            "different file from the one the loader reads")
        checked += 1
    assert checked, "no cached series was available to pin the resolver"


@pytest.mark.skipif(not CACHE.is_dir(),
                    reason="data/cache is gitignored and disposable")
def test_the_live_cache_excludes_at_most_one_bar_anywhere():
    """The measured shape, pinned so a change of shape is noticed.

    Every affected file on 2026-10-08 was over by EXACTLY one bar, with no
    mass anywhere else. The figure itself is not pinned — it moved from 790
    to 786 in twenty minutes while the fetch daemons ran — but the SHAPE is,
    because a declaration refusing many bars at once would mean something
    different and would need its own before-and-after.
    """
    worst, seen = 0, 0
    for path in sorted(CACHE.glob("*_daily.csv"))[:400]:
        try:
            prov = pv.load_provenance(path)
        except (pv.ProvenanceAbsent, pv.ProvenanceMalformed,
                pv.ProvenanceAmbiguous):
            continue
        with path.open(encoding="utf-8") as fh:
            fh.readline()
            rows = sum(1 for line in fh if line.strip())
        worst = max(worst, rows - prov.trusted_bars)
        seen += 1
    if not seen:
        pytest.skip("no readable daily record in the cache")
    assert worst <= 1, (
        f"a cached series is {worst} bars past its trusted prefix. The F43 "
        "build was measured and argued on an exclusion of at most one bar "
        "(research note §3's nonsynchronicity leg in particular); a larger "
        "one re-opens that argument and needs its own before-and-after.")


# ───────────────────────────────────── the wiring, and WHERE it must sit

def test_the_loop_applies_the_prefix_above_the_front_trim():
    """**ORDER IS PART OF THE FIX, NOT AN IMPLEMENTATION DETAIL.**

    `trusted_bars` counts FROM THE START of the series and the loop trims
    three crypto series at a date (`TRUNCATE`). A slice applied after that
    trim would drop the wrong bars, silently. Asserted on source POSITION
    because that is the whole claim; there is nothing behavioural to observe
    without running a sweep.
    """
    src = (REPO / "scripts" / "loop_background.py").read_text(
        encoding="utf-8")
    at_reading = src.index("tsx.trusted_reading(")
    at_truncate = src.index("if sym in TRUNCATE:")
    at_get_bars = src.index("series = get_bars(spec, interval=hunt_iv,")
    assert at_get_bars < at_reading < at_truncate, (
        "the trusted-prefix slice must sit between get_bars and the "
        "TRUNCATE front-trim")


def test_the_loop_records_the_exclusion_where_a_reader_will_find_it():
    """R-TB-4 requires the exclusion be VISIBLE rather than silent, so it
    goes on its own key of the gate record the loop already writes, and is
    folded into one nightly line and its own store."""
    src = (REPO / "scripts" / "loop_background.py").read_text(
        encoding="utf-8")
    assert "_TRUSTED_READINGS[iv_key] = _tr.as_dict()" in src
    assert '_GATE_RECORDS[iv_key]["trusted_prefix"] = _tr.note()' in src, (
        "the note must land on a key of the record, not inside an argument "
        "the record does not return — see the test below")
    assert "tsx.line(" in src, "the sweep must print the fold"
    assert "bg_trusted_prefix.json" in src


def test_the_gate_records_provenance_argument_is_not_a_place_to_record():
    """**THE DEFECT THIS BUILD'S OWN WIRING HAD, found by RUNNING it.**

    The first wiring appended the note to `cf.data_gate_record`'s
    `provenance=` argument, on the belief the record carried it. That
    function CONSUMES the argument into `evaluate()` and returns a dict
    without it, so R-TB-4's visibility requirement was silently unmet by the
    one edit that claimed to meet it — and nothing in a passing suite would
    have said so, because the note was present in the source.

    Pinned in the direction that matters: if `data_gate_record` ever starts
    returning its provenance, this fails and the comment in
    `scripts/loop_background.py` explaining the own-key choice should be
    re-read rather than the key quietly moved.
    """
    import inspect

    from adaptive_apex.research import creation_feedback as cf

    sig = inspect.signature(cf.data_gate_record)
    assert "provenance" in sig.parameters, (
        "this test is about an argument that no longer exists; re-read it")
    body = inspect.getsource(cf.data_gate_record)
    returned = body[body.index("return {"):]
    assert "provenance" not in returned, (
        "data_gate_record now returns something named provenance. The F43 "
        "note is on its own `trusted_prefix` key precisely because it did "
        "not; check which one a reader actually opens before changing that.")
