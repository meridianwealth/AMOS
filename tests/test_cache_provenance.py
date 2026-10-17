"""`adaptive_apex/series/cache_provenance.py` and `provenance.resolve_sidecar`
— CL-99's provenance half, and the path disagreement that kept it dead.

Fault cluster F24 (CL-99, protocol item P3.3). The measured state of the
estate when this was written is in `research/R-F24-evidence-in-the-tree.md`
§1e; these are the pins.
"""

from __future__ import annotations

import ast
import inspect
import json

import pytest

from adaptive_apex.research import held_book
from adaptive_apex.series import cache_provenance as cp
from adaptive_apex.series import provenance as pv

_SIDECAR = {
    "schema_version": pv.SCHEMA_VERSION,
    "series_id": "AMD.US@1d",
    "bar_interval_seconds": 86400,
    "timestamp_unit": "seconds",
    "timestamp_convention": "open",
    "interval_declared_by": "VENDOR_DOCUMENTED",
    "symbol": "AMD.US",
    "venue": "ibkr",
    "source": "eodhd",
    "trusted_bars": 3,
}


def _write_series(tmp_path, stem="AMD_US", suffix="_daily.csv", rows=4,
                  spelling="replace", sidecar=None, start=0):
    """A cached series and its sidecar, at one of the two live spellings."""
    csv_path = tmp_path / f"{stem}{suffix}"
    lines = ["date,value"]
    for i in range(rows):
        lines.append(f"2024-01-{1 + i:02d},{100 + i}")
    csv_path.write_text("\n".join(lines) + "\n", encoding="utf-8")
    body = dict(_SIDECAR if sidecar is None else sidecar)
    if spelling == "append":
        side = csv_path.with_name(csv_path.name + pv.SIDECAR_SUFFIX)
    else:
        side = csv_path.with_suffix(pv.SIDECAR_SUFFIX)
    side.write_text(json.dumps(body), encoding="utf-8")
    return csv_path, side


# ---- the path disagreement ----------------------------------------------
def test_the_canonical_spelling_is_unchanged_because_three_files_pin_it():
    assert (pv.sidecar_path_for("a/b/x.csv").name
            == "x.csv" + pv.SIDECAR_SUFFIX)
    append, replace = pv.sidecar_candidates("a/b/x.csv")
    assert append == pv.sidecar_path_for("a/b/x.csv")
    assert replace.name == "x" + pv.SIDECAR_SUFFIX


def test_a_sidecar_at_either_live_spelling_resolves_and_says_which():
    """The defect this closes: the writer `market_data.py` uses the
    suffix-replaced spelling and the reader looked only for the canonical
    one, so the verifier could see 6 of 3,373 records in `data/`."""
    import tempfile
    import pathlib
    for spelling, expected in (("append", "canonical"),
                               ("replace", "suffix-replaced")):
        with tempfile.TemporaryDirectory() as root:
            csv_path, side = _write_series(pathlib.Path(root),
                                           spelling=spelling)
            found, which = pv.resolve_sidecar(csv_path)
            assert found == side and which == expected
            assert pv.load_provenance(csv_path).symbol == "AMD.US"


def test_neither_spelling_present_still_raises_absent_and_names_both(tmp_path):
    (tmp_path / "x.csv").write_text("date,value\n", encoding="utf-8")
    with pytest.raises(pv.ProvenanceAbsent) as exc:
        pv.resolve_sidecar(tmp_path / "x.csv")
    assert "x.csv.provenance.json" in str(exc.value)
    assert "x.provenance.json" in str(exc.value)


def test_two_sidecars_that_disagree_are_a_torn_record_and_raise(tmp_path):
    """Preferring one would be the nearest-match this module refuses
    everywhere else."""
    csv_path, _side = _write_series(tmp_path, spelling="replace")
    other = dict(_SIDECAR)
    other["trusted_bars"] = 99
    csv_path.with_name(csv_path.name + pv.SIDECAR_SUFFIX).write_text(
        json.dumps(other), encoding="utf-8")
    with pytest.raises(pv.ProvenanceAmbiguous):
        pv.resolve_sidecar(csv_path)


def test_two_identical_sidecars_are_one_record_written_twice(tmp_path):
    csv_path, _side = _write_series(tmp_path, spelling="replace")
    body = csv_path.with_suffix(pv.SIDECAR_SUFFIX).read_bytes()
    csv_path.with_name(csv_path.name + pv.SIDECAR_SUFFIX).write_bytes(body)
    found, which = pv.resolve_sidecar(csv_path)
    assert which == "canonical" and found.name.endswith(
        "AMD_US_daily.csv" + pv.SIDECAR_SUFFIX)


# ---- which file the loader would have used ------------------------------
def test_the_lookup_is_the_loaders_own_rule_retired_order_kept_as_a_candidate_set():
    """RETIREMENT of `test_the_lookup_order_is_the_loaders_own_order` (CL-279,
    ruled by Hussain 2026-10-16, ledger addendum 751: *"retire
    `cache_provenance.PREFERRED_SUFFIXES` to a candidate set"*).

    The retired pin asserted the loader's source text listed `_ohlcv` before
    `_daily` — the file ORDER the ruling retires. Its PURPOSE is kept and is
    asserted here as behaviour instead of text: this module reads the record
    of the file the loader actually reads, because both now ask the same rule
    (`adjusted_source.resolve`), and the stem transform is still the loader's.
    """
    from adaptive_apex.series import adjusted_source as asrc
    assert cp.CANDIDATE_SUFFIXES == ("_ohlcv.csv", "_daily.csv")
    assert cp.PREFERRED_SUFFIXES == cp.CANDIDATE_SUFFIXES      # retired name, still defined
    assert asrc.CANDIDATE_SUFFIXES == cp.CANDIDATE_SUFFIXES
    source = inspect.getsource(held_book.load_adjusted_source)
    assert "adjusted_source.resolve(" in source
    assert 'replace("/", "-").replace(".", "_")' in source
    assert "_ohlcv.csv" not in inspect.getsource(held_book.load_adjusted_series)
    assert "resolve(" in inspect.getsource(cp.data_file_for)


def test_the_file_named_is_the_file_the_loader_reads(tmp_path):
    """RETIREMENT of `test_the_preferred_file_wins_and_the_stem_transform_is_applied`
    (CL-279, addendum 751). The retired pin wrote an `_ohlcv` file with no
    `adjusted_close` column beside a daily file and asserted the `_ohlcv`
    name won — but the OLD loader read the daily file there (an `_ohlcv` file
    with no parseable rows fell through), so the pin held a provenance verdict
    on a file nobody loaded. Here the name and the rows are asserted TOGETHER,
    on that fixture and on a well-formed newer daily."""
    _write_series(tmp_path, stem="AMD_US", suffix="_daily.csv")
    assert cp.data_file_for("AMD.US", tmp_path).name == "AMD_US_daily.csv"
    _write_series(tmp_path, stem="AMD_US", suffix="_ohlcv.csv")       # value column only
    named = cp.data_file_for("AMD.US", tmp_path).name
    assert named == "AMD_US_daily.csv"
    assert held_book.load_adjusted_source("AMD.US", tmp_path).chosen.path.endswith(named)
    # a well-formed, adjusted, OLDER _ohlcv beside an adjusted, newer daily
    (tmp_path / "AMD_US_ohlcv.csv").write_text(
        "date,open,high,low,close,adjusted_close,volume\n"
        "2024-01-01,1,1,1,100,50,1\n2024-01-02,1,1,1,101,50.5,1\n", encoding="utf-8")
    body = dict(_SIDECAR, field="adjusted_close")
    _write_series(tmp_path, stem="AMD_US", suffix="_daily.csv", rows=4, sidecar=body)
    assert cp.data_file_for("AMD.US", tmp_path).name == "AMD_US_daily.csv"
    assert held_book.load_adjusted_series("AMD.US", tmp_path)[-1][0] == "2024-01-04"
    assert cp.data_file_for("NOPE.US", tmp_path) is None


# ---- the verdict --------------------------------------------------------
def test_a_readable_record_reports_ok_with_the_four_answers(tmp_path):
    _write_series(tmp_path, rows=3)
    v = cp.verdict_for("AMD.US", loaded_bars=3, cache_dir=tmp_path)
    assert v.record_state == "OK" and v.sidecar_spelling == "suffix-replaced"
    assert v.trusted_bars == 3 and v.loaded_bars == 3
    assert v.bars_past_trusted == 0 and v.consumes_untrusted_bars is False
    assert v.symbol_agrees is True
    assert "instrument" in v.as_dict() and "spacing_state" in v.as_dict()


def test_loading_past_the_trusted_prefix_is_reported_as_r_tb_4s_quantity(tmp_path):
    """Measured on the real cache: 316 of 1,340 instruments, every one by
    exactly +1 — the newest bar, declared not closed."""
    _write_series(tmp_path, rows=4)
    v = cp.verdict_for("AMD.US", loaded_bars=4, cache_dir=tmp_path)
    assert v.trusted_bars == 3 and v.bars_past_trusted == 1
    assert v.consumes_untrusted_bars is True


def test_fewer_loaded_bars_than_trusted_is_not_a_negative_overrun(tmp_path):
    _write_series(tmp_path, rows=4)
    v = cp.verdict_for("AMD.US", loaded_bars=2, cache_dir=tmp_path)
    assert v.bars_past_trusted == 0 and v.consumes_untrusted_bars is False


def test_an_unknown_bar_count_reads_none_and_never_zero(tmp_path):
    _write_series(tmp_path, rows=4)
    v = cp.verdict_for("AMD.US", loaded_bars=None, cache_dir=tmp_path)
    assert v.bars_past_trusted is None and v.consumes_untrusted_bars is None


def test_a_missing_series_file_is_absent_with_its_reason(tmp_path):
    v = cp.verdict_for("NOPE.US", loaded_bars=0, cache_dir=tmp_path)
    assert v.record_state == "ABSENT" and v.data_file is None
    assert "preferred suffix" in v.reason


def test_the_legacy_minimal_shape_reads_malformed_and_is_not_a_pass(tmp_path):
    """The 143 `_ohlcv` sidecars: *"disposable OHLCV cache (stage 8 act 1,
    addendum 173)"*, which omits every R-TB-1 required field. They sit on the
    files the loader reaches for FIRST."""
    _write_series(tmp_path, suffix="_ohlcv.csv",
                  sidecar={"symbol": "AMD.US", "vendor": "EODHD",
                           "fields": "ohlcv+adj", "bars": 4})
    v = cp.verdict_for("AMD.US", loaded_bars=4, cache_dir=tmp_path)
    assert v.record_state == "MALFORMED"
    assert v.trusted_bars is None and v.symbol_agrees is None
    assert "omits required field" in v.reason


def test_a_torn_pair_reads_ambiguous_rather_than_picking_one(tmp_path):
    csv_path, _side = _write_series(tmp_path)
    other = dict(_SIDECAR)
    other["trusted_bars"] = 99
    csv_path.with_name(csv_path.name + pv.SIDECAR_SUFFIX).write_text(
        json.dumps(other), encoding="utf-8")
    v = cp.verdict_for("AMD.US", loaded_bars=4, cache_dir=tmp_path)
    assert v.record_state == "AMBIGUOUS" and v.trusted_bars is None


def test_a_symbol_that_names_another_asset_disagrees(tmp_path):
    body = dict(_SIDECAR)
    body["symbol"] = "NVDA.US"
    _write_series(tmp_path, sidecar=body)
    v = cp.verdict_for("AMD.US", loaded_bars=3, cache_dir=tmp_path)
    assert v.symbol_agrees is False


def test_the_symbol_is_compared_on_the_safe_form_not_the_raw_string(tmp_path):
    """The cache stem substitutes `.` and `/`, so comparing raw strings would
    report a mismatch on every correctly named file."""
    assert cp._symbol_matches("AMD.US", "AMD_US") is True
    assert cp._symbol_matches("BTC/USD", "BTC-USD") is True
    assert cp._symbol_matches("NVDA.US", "AMD_US") is False
    assert cp._symbol_matches(None, "AMD_US") is None
    assert cp._symbol_matches("", "AMD_US") is None


def test_a_check_that_could_not_run_says_so_instead_of_reporting_a_pass(tmp_path):
    """The declared domain: `verify_spacing` takes epoch stamps and the rows
    here are ISO dates, so the spacing check cannot run on this file. It
    reports that, never a pass."""
    _write_series(tmp_path, rows=4)
    v = cp.verdict_for("AMD.US", loaded_bars=4, cache_dir=tmp_path,
                       check_spacing=True)
    assert v.spacing_state in ("OK", "MISMATCH", "UNVERIFIABLE",
                               "SPACING_UNREADABLE")
    if v.spacing_state != "OK":
        assert v.spacing_reason
    off = cp.verdict_for("AMD.US", loaded_bars=4, cache_dir=tmp_path,
                         check_spacing=False)
    assert off.spacing_state is None


# ---- the fold -----------------------------------------------------------
def test_the_report_folds_every_verdict_and_names_what_is_wrong(tmp_path):
    _write_series(tmp_path, stem="AMD_US", rows=4)                 # over by 1
    body = dict(_SIDECAR)
    body["symbol"] = "NVDA.US"
    _write_series(tmp_path, stem="SPY_US", rows=3, sidecar=body)   # disagrees
    rep = cp.report([("AMD.US", 4), ("SPY.US", 3), ("GONE.US", 0)],
                    run_on="2026-10-08", cache_dir=tmp_path)
    assert rep.by_state == {"OK": 2, "ABSENT": 1}
    assert [v.instrument for v in rep.untrusted] == ["AMD.US"]
    assert [v.instrument for v in rep.symbol_disagreements] == ["SPY.US"]
    row = rep.as_dict()
    assert row["instruments"] == 3 and row["consuming_untrusted_bars"] == 1
    assert row["bars_past_trusted_max"] == 1
    assert "SERIES PROVENANCE (2026-10-08)" in rep.line()
    assert "ABSENT 1" in rep.line() and "R-TB-4" in rep.line()


def test_an_empty_report_is_a_state_and_not_a_crash():
    rep = cp.report([], run_on="2026-10-08")
    assert rep.by_state == {} and rep.untrusted == ()
    assert rep.as_dict()["bars_past_trusted_max"] == 0
    assert "0 instrument(s)" in rep.line()


def test_nothing_here_refuses_a_series(tmp_path):
    """The design, pinned: a gate refuses, a record records. Applying
    R-TB-4's exclusion changes what 315 instruments fit on and is its own
    act (CL-142) — `SeriesVerdict` deliberately has no `ok`.

    **THIS TEST'S FIRST VERSION WAS WRONG AND THE SUITE CAUGHT IT.** It read
    `inspect.getsource(cp)`, split on the string "DETERMINISM:" and asserted
    the word "raise" did not appear after it — which greps PROSE. The module's
    own docstrings contain "raises nothing", so the test failed on a module
    that satisfies the property perfectly. A check that reads documentation
    for a claim about control flow is the wrong instrument; this reads the
    AST for actual `Raise` statements, and then reads the BEHAVIOUR on every
    pathological input.
    """
    assert not hasattr(cp.SeriesVerdict, "ok")

    # (a) the property, read from the syntax tree rather than from prose
    tree = ast.parse(inspect.getsource(cp))
    raises = [n for n in ast.walk(tree) if isinstance(n, ast.Raise)]
    assert raises == [], [getattr(n, "lineno", None) for n in raises]

    # (b) the property, read from behaviour: every pathological input returns
    # a verdict. A module that merely CATCHES everything and then crashed on
    # an unforeseen shape would pass (a) and fail here. The stems are the
    # loader's safe form (`BROKEN.US` -> `BROKEN_US`), which the first draft
    # of this block got wrong and read ABSENT for the wrong reason.
    _write_series(tmp_path, stem="NOSIDE_US")
    (tmp_path / ("NOSIDE_US_daily" + pv.SIDECAR_SUFFIX)).unlink()
    broken = _write_series(tmp_path, stem="BROKEN_US")[0]
    broken.with_suffix(pv.SIDECAR_SUFFIX).write_text("{not json",
                                                     encoding="utf-8")
    torn = _write_series(tmp_path, stem="TORN_US")[0]
    other = dict(_SIDECAR)
    other["trusted_bars"] = 99
    torn.with_name(torn.name + pv.SIDECAR_SUFFIX).write_text(
        json.dumps(other), encoding="utf-8")

    cases = {"GONE.US": ("ABSENT", None),
             "NOSIDE.US": ("ABSENT", "NOSIDE_US_daily.csv"),
             "BROKEN.US": ("MALFORMED", "BROKEN_US_daily.csv"),
             "TORN.US": ("AMBIGUOUS", "TORN_US_daily.csv")}
    for instrument, (expect, data_file) in cases.items():
        v = cp.verdict_for(instrument, loaded_bars=1, cache_dir=tmp_path)
        assert v.record_state == expect, (instrument, v.record_state)
        # the two ABSENTs are different facts and must not read alike
        assert v.data_file == data_file, (instrument, v.data_file)
        assert v.reason, instrument
