"""F29 `RESTATED-CACHES` (fault CL-120): a judged trial names the bytes it was
scored on, the cache sidecar names the bytes it describes, and a vintage
ledger says WHERE a later fetch differs — without keeping the bars.

The two PLANTS (RED on HEAD 3bfe6dc before the fix, run in a throwaway
worktree; recorded in the addendum) and their GREEN twins (the same path,
healthy, green before and after):

  * plant: `market_data._publish` writes a sidecar with NO content digest;
    twin: `_publish` still writes the CSV and its sidecar as one pair whose
    `bars` agrees with the CSV (the L06 / L04 rule, unchanged).
  * plant: `judge_survivor`'s row carries no `data` block; twin: the row still
    carries `holdout_discipline` (the F-rows this fold does not touch).

Everything else pins the module's own contract: the classification fixed in
`research/R-F29-restated-caches.md` §0, determinism, and that nothing here
gates — `holdout_discipline.decide` takes no new input.
"""
from __future__ import annotations

import inspect
import json
import pathlib

import pytest

from adaptive_apex.data_vendors import market_data as md
from adaptive_apex.research import holdout_discipline as hd
from adaptive_apex.series import fingerprint as fp

REPO = pathlib.Path(__file__).resolve().parents[1]
LOOP_SRC = (REPO / "scripts" / "loop_background.py").read_text(encoding="utf-8")


def _csv(rows):
    return "date,value\n" + "\n".join(f"{d},{v}" for d, v in rows) + "\n"


def _series(years=(2019, 2020, 2021), per_year=3, base=1.0):
    out = []
    v = base
    for y in years:
        for m in range(1, per_year + 1):
            out.append((f"{y}-{m:02d}-15", round(v, 6)))
            v *= 1.01
    return out


@pytest.fixture
def cache(tmp_path, monkeypatch):
    c = tmp_path / "cache"
    monkeypatch.setattr(md, "CACHE", c)
    # `raising=False`: the twin must stay GREEN on a HEAD that has no ledger
    monkeypatch.setattr(md, "VINTAGES", c / "vintages", raising=False)
    return c


# --------------------------------------------------------------------------
# PLANT 1 and its twin — the sidecar
# --------------------------------------------------------------------------

def test_plant_a_published_sidecar_names_the_bytes_it_describes(cache):
    """RED on HEAD: the sidecar carried `fetched_on` and never an identity."""
    text = _csv(_series())
    p = cache / "W_US_daily.csv"
    md._publish(p, text, {"symbol": "W.US", "bars": 9, "fetched_on": "2026-10-16"})
    sc = json.loads(p.with_suffix(".provenance.json").read_text(encoding="utf-8"))
    expect = fp.fingerprint_text(text)
    assert sc[fp.SIDECAR_DIGEST] == expect.digest
    assert sc[fp.SIDECAR_BLOCKS] == expect.blocks == {
        "2019": expect.blocks["2019"], "2020": expect.blocks["2020"],
        "2021": expect.blocks["2021"]}
    assert sc[fp.SIDECAR_ALGO] == "sha256"
    assert sc["fetched_on"] == "2026-10-16"      # nothing the writer had is lost


def test_twin_the_pair_is_still_one_pair_and_bars_still_agree(cache):
    """GREEN before and after: the L06 pair rule and L04's `bars` are untouched."""
    text = _csv(_series())
    p = cache / "W_US_daily.csv"
    md._publish(p, text, {"bars": 9})
    assert p.read_text(encoding="utf-8") == text
    sc = json.loads(p.with_suffix(".provenance.json").read_text(encoding="utf-8"))
    assert sc["bars"] == 9 == len(fp.csv_body_lines(text))


# --------------------------------------------------------------------------
# PLANT 2 and its twin — the judged row
# --------------------------------------------------------------------------

def _judge_src():
    i = LOOP_SRC.index("def judge_survivor(")
    j = LOOP_SRC.index("\ndef ", i + 10)
    return LOOP_SRC[i:j]


def test_plant_the_judged_row_carries_a_data_block_computed_before_registration():
    """RED on HEAD: `judge_survivor` wrote no identity of its input."""
    src = _judge_src()
    assert '"data": _data_block' in src
    assert "judged_data_block(" in src
    # computed BEFORE the batch trial is registered, and carried in its basis
    assert src.index("judged_data_block(") < src.index("trial_type=TrialType.HELD_OUT_BATCH")
    assert "+ _data_note" in src


def test_twin_the_judged_row_still_carries_the_discipline_block():
    """GREEN before and after: F-rows this fold does not touch are intact."""
    src = _judge_src()
    assert '"holdout_discipline": (' in src
    assert '"cost"' not in src          # the cost block is still run_cell_pipeline's


def test_the_call_site_hands_the_judge_the_same_prior_rows_the_discipline_read():
    i = LOOP_SRC.index("final, row = judge_survivor(")
    call = LOOP_SRC[i:i + 1600]
    assert "prior_rows=_prior_cell_rows().get((sym, family, hunt_iv), [])" in call
    assert "prior_judgements=_prior_cell_reads().get(" in call


def test_the_slim_prior_rows_keep_the_consumed_digest_and_nothing_else_of_data():
    i = LOOP_SRC.index("def _prior_cell_rows(")
    seg = LOOP_SRC[i:LOOP_SRC.index("\ndef ", i + 10)]
    assert 'slim["data"] = {"consumed": {"digest": _dg}}' in seg


def test_prepare_instrument_reads_the_source_identity_before_the_prefix_cut():
    i = LOOP_SRC.index("def prepare_instrument(")
    j = LOOP_SRC.find("\ndef ", i + 10)
    seg = LOOP_SRC[i:j if j > 0 else len(LOOP_SRC)]
    a = seg.index("_SOURCE_READINGS[(sym, hunt_iv)] = _source_identity(")
    b = seg.index("_tr = tsx.trusted_reading(series")
    assert a < b


# --------------------------------------------------------------------------
# the source identity is ASKED of the data layer, never re-derived beside the
# live cache (prod-49's I5 finding on mc_loop_stage_noop, the same day)
# --------------------------------------------------------------------------

def test_plant_the_loop_asks_the_data_layer_and_opens_no_live_sidecar_itself():
    """RED on 9465cf1: prepare_instrument re-derived `cache_path` beside the
    live cache and opened the sidecar there even when `get_bars` was faked."""
    i = LOOP_SRC.index("def prepare_instrument(")
    j = LOOP_SRC.find("\ndef ", i + 10)
    seg = LOOP_SRC[i:j if j > 0 else len(LOOP_SRC)]
    assert "source_identity(" in seg
    assert "cache_path" not in seg and "read_sidecar" not in seg


def test_source_identity_opens_nothing_for_a_file_this_process_never_served(cache, monkeypatch):
    md._TOUCHED.clear()
    monkeypatch.setattr(md, "read_sidecar",
                        lambda p: (_ for _ in ()).throw(AssertionError(f"opened {p}")))
    s = md.source_identity("FLAT0-USD.CC", "1d")
    assert s["digest"] is None and s["file"] is None and "served" in s["why"] or "no cache file" in s["why"]


def test_twin_source_identity_names_the_file_the_data_layer_served_from(cache):
    md._TOUCHED.clear()
    text = _csv(_series())
    p = cache / "W_US_daily.csv"
    md._publish(p, text, {"symbol": "W.US", "fetched_on": "2026-10-16", "bars": 9,
                          "first": "2019-01-15", "last": "2021-03-15"})
    s = md.source_identity("W.US", "1d")
    assert s["digest"] == fp.fingerprint_text(text).digest and s["op"] == "publish"
    assert s["file"] == "W_US_daily.csv" and s["fetched_on"] == "2026-10-16"
    md._TOUCHED.clear()
    md._read_cached(p, lambda rows: rows)
    assert md.source_identity("W.US", "1d")["op"] == "read"
    # 4h is served from the 1h file: the identity follows the file, not the ask
    md._TOUCHED.clear()
    q = cache / "B-USD_CC_1h.csv"
    md._publish(q, text, {"symbol": "B-USD.CC", "fetched_on": "2026-10-16"})
    assert md.source_identity("B-USD.CC", "4h")["file"] == "B-USD_CC_1h.csv"
    assert md.source_identity("B-USD.CC", "15m")["digest"] is None


# --------------------------------------------------------------------------
# the fingerprint itself
# --------------------------------------------------------------------------

def test_the_text_digest_ignores_line_endings_and_the_header_and_not_a_value():
    rows = _series()
    a = fp.fingerprint_text(_csv(rows))
    b = fp.fingerprint_text(_csv(rows).replace("\n", "\r\n"))
    c = fp.fingerprint_text("date,value,extra_header_col\n" + _csv(rows).split("\n", 1)[1])
    assert a.digest == b.digest == c.digest
    moved = [(d, v if d != "2020-02-15" else v + 1e-4) for d, v in rows]
    assert fp.fingerprint_text(_csv(moved)).digest != a.digest
    assert a.bars == 9 and a.first == "2019-01-15" and a.last == "2021-03-15"
    assert len(a.digest) == fp.DIGEST_HEX and all(len(v) == fp.BLOCK_HEX for v in a.blocks.values())


def test_the_consumed_digest_hashes_the_parsed_value_not_its_spelling():
    a = fp.fingerprint_rows([("2020-01-02", 1.0), ("2020-01-03", "1.10")])
    b = fp.fingerprint_rows([("2020-01-02", "1.00"), ("2020-01-03", 1.1)])
    assert a.digest == b.digest and a.basis == "consumed-rows"
    assert fp.fingerprint_rows([("2020-01-02", 1.0), ("2020-01-03", 1.1001)]).digest != a.digest
    with pytest.raises(fp.FingerprintMisuse, match="non-numeric"):
        fp.fingerprint_rows([("2020-01-02", "n/a")])


def test_the_text_and_consumed_digests_coincide_exactly_when_the_text_is_canonical():
    """A file published as `date,repr(value)` hashes equal to its parsed rows;
    a file spelling a value otherwise does not. The two identities differ on
    a judged row because the judge consumes a CUT and ADJUSTED series, never
    because the hash differs — pinned so nobody 'fixes' the coincidence."""
    rows = _series()
    assert fp.fingerprint_text(_csv(rows)).digest == fp.fingerprint_rows(rows).digest
    spelled = "date,value\n" + "\n".join(f"{d},{v:.8f}" for d, v in rows) + "\n"
    assert fp.fingerprint_text(spelled).digest != fp.fingerprint_rows(rows).digest
    cut = rows[:-1]
    assert fp.fingerprint_rows(cut).digest != fp.fingerprint_rows(rows).digest


def test_locate_reads_an_extension_as_EXTENDED_and_identical_bytes_as_SAME():
    rows = _series()
    old = fp.fingerprint_text(_csv(rows))
    assert fp.locate_text(old, _csv(rows)).kind == "SAME"
    ext = fp.locate_text(old, _csv(rows + [("2021-04-15", 2.0), ("2022-01-15", 2.1)]))
    assert ext.kind == "EXTENDED" and ext.extended and not ext.history_differs
    assert ext.changed_years == () and ext.new_last == "2022-01-15"


def test_locate_reads_a_rescaled_prefix_as_BACK_ADJUSTED_through_its_last_year():
    rows = _series(years=(2018, 2019, 2020, 2021))
    old = fp.fingerprint_text(_csv(rows))
    # a dividend on 2020-02-15 re-scales every bar before it
    new = [(d, round(v * 0.98, 6) if d < "2020-02-15" else v) for d, v in rows]
    ch = fp.locate_text(old, _csv(new + [("2021-04-15", 9.9)]))
    assert ch.kind == "BACK_ADJUSTED" and ch.through == "2020"
    assert ch.changed_years == ("2018", "2019", "2020") and ch.extended
    assert ch.ambiguous is False and ch.history_differs


def test_locate_reads_isolated_bars_as_CORRECTED_and_locates_the_years():
    rows = _series(years=(2018, 2019, 2020, 2021))
    old = fp.fingerprint_text(_csv(rows))
    new = [(d, v + 0.5 if d in ("2019-02-15", "2021-01-15") else v) for d, v in rows]
    ch = fp.locate_text(old, _csv(new))
    assert ch.kind == "CORRECTED" and ch.changed_years == ("2019", "2021")
    assert ch.through is None and not ch.extended


def test_a_change_confined_to_the_first_year_is_flagged_AMBIGUOUS_not_hidden():
    rows = _series(years=(2018, 2019, 2020))
    old = fp.fingerprint_text(_csv(rows))
    new = [(d, v + 0.5 if d == "2018-02-15" else v) for d, v in rows]
    ch = fp.locate_text(old, _csv(new))
    assert ch.kind == "BACK_ADJUSTED" and ch.ambiguous is True and ch.through == "2018"


def test_a_vintage_beginning_on_another_date_reads_RESPANNED_with_both_firsts():
    rows = _series(years=(2019, 2020))
    old = fp.fingerprint_text(_csv(rows))
    ch = fp.locate_text(old, _csv([("2018-06-15", 0.9)] + rows))
    assert ch.kind == "RESPANNED" and ch.old_first == "2019-01-15" and ch.new_first == "2018-06-15"
    assert ch.changed_years == ()          # the shared years are unchanged


def test_an_extension_inside_the_last_shared_year_is_not_read_as_a_change_to_it():
    rows = _series(years=(2019, 2020))
    old = fp.fingerprint_text(_csv(rows))
    ch = fp.locate_text(old, _csv(rows + [("2020-04-15", 5.0)]))
    assert ch.kind == "EXTENDED" and ch.changed_years == ()


def test_the_fingerprint_is_deterministic_and_reads_no_clock():
    rows = _series()
    assert fp.fingerprint_text(_csv(rows)) == fp.fingerprint_text(_csv(rows))
    assert fp.fingerprint_rows(rows) == fp.fingerprint_rows(list(rows))
    src = inspect.getsource(fp)
    for mod in ("datetime", "random", "time"):
        assert f"import {mod}" not in src and f"from {mod} " not in src


def test_a_record_without_a_digest_is_refused_as_a_fingerprint():
    with pytest.raises(fp.FingerprintMisuse, match="UNRECORDED"):
        fp.Fingerprint.from_record({"bars": 3})


# --------------------------------------------------------------------------
# the vintage ledger
# --------------------------------------------------------------------------

def test_every_publish_appends_a_vintage_row_locating_the_change(cache):
    rows = _series(years=(2018, 2019, 2020, 2021))
    p = cache / "W_US_daily.csv"
    md._publish(p, _csv(rows), {"fetched_on": "2026-09-02", "vendor": "EODHD"})
    new = [(d, round(v * 0.98, 6) if d < "2020-02-15" else v) for d, v in rows]
    md._publish(p, _csv(new + [("2021-04-15", 9.9)]), {"fetched_on": "2026-10-15"})
    v = md.read_vintages(p)
    assert [r["fetched_on"] for r in v] == ["2026-09-02", "2026-10-15"]
    assert v[0]["change"] is None and v[0]["previous_digest"] is None
    assert v[1]["previous_digest"] == v[0]["digest"]
    assert v[1]["change"]["kind"] == "BACK_ADJUSTED" and v[1]["change"]["through"] == "2020"
    assert v[1]["change"]["extended"] is True
    # the ledger carries EVERY block of each vintage, keyed by its digest
    assert md.vintage_blocks(p, v[0]["digest"]) == v[0]["blocks"]
    assert md.vintage_blocks(p, "nope") is None
    assert md.read_vintages(cache / "never_daily.csv") == []


def test_the_ledger_never_stops_a_publish(cache, monkeypatch):
    p = cache / "W_US_daily.csv"
    monkeypatch.setattr(md, "vintage_path", lambda _p: (_ for _ in ()).throw(OSError("disk")))
    md._publish(p, _csv(_series()), {"bars": 9})
    assert p.exists() and p.with_suffix(".provenance.json").exists()


def test_cache_path_spells_the_file_get_bars_reads():
    assert md.cache_path("MO.US", "1d").name == "MO_US_daily.csv"
    assert md.cache_path("BTC-USD.CC", "4h").name == "BTC-USD_CC_1h.csv"
    assert md.cache_path("BTC-USD.CC", "8h").name == "BTC-USD_CC_1h.csv"
    assert md.cache_path("AMD.US", "15m").name == "AMD_US_15m.csv"
    assert md.cache_path("EUR/USD.FOREX", "1h").name == "EUR-USD_FOREX_1h.csv"


def test_read_sidecar_reads_none_rather_than_raising(cache):
    assert md.read_sidecar(cache / "absent_daily.csv") is None
    cache.mkdir(parents=True)
    (cache / "bad_daily.provenance.json").write_text("[1,2]", encoding="utf-8")
    assert md.read_sidecar(cache / "bad_daily.csv") is None


# --------------------------------------------------------------------------
# the judged row's block and the reader's verdict
# --------------------------------------------------------------------------

def test_the_source_block_says_when_the_sidecar_carries_no_identity():
    s = fp.source_from_sidecar({"fetched_on": "2026-09-02", "bars": 3}, file="X_daily.csv")
    assert s["digest"] is None and "before F29" in s["why"] and s["fetched_on"] == "2026-09-02"
    s2 = fp.source_from_sidecar({fp.SIDECAR_DIGEST: "abc", fp.SIDECAR_BLOCKS: {"2020": "x"},
                                 "fetched_on": "2026-10-15"}, file="X_daily.csv")
    assert s2["digest"] == "abc" and "blocks" not in s2 and "why" not in s2


def test_the_judged_block_counts_prior_reads_by_vintage_and_gates_nothing():
    series = _series()
    mine = fp.fingerprint_rows(series).digest
    prior = [{"data": {"consumed": {"digest": mine}}},
             {"data": {"consumed": {"digest": "0000000000000000"}}},
             {"run_on": "2026-09-01"}]
    blk = fp.judged_data_block(series, source=None, prior_rows=prior)
    assert blk["consumed"]["digest"] == mine and blk["consumed"]["bars"] == 9
    assert blk["prior_reads"] == {"same_vintage": 1, "other_vintage": 1, "unrecorded": 1}
    assert blk["source"]["digest"] is None and "did not name" in blk["source"]["why"]
    assert "gates" not in blk and "final" not in blk
    assert fp.judged_data_block(series, source=None)["prior_reads"] == {
        "same_vintage": 0, "other_vintage": 0, "unrecorded": 0}


def test_the_reader_reads_UNRECORDED_ABSENT_SAME_EXTENDED_and_RESTATED(cache):
    rows = _series(years=(2018, 2019, 2020, 2021))
    p = cache / "W_US_daily.csv"
    md._publish(p, _csv(rows), {"fetched_on": "2026-09-02"})
    sc = md.read_sidecar(p)
    row = {"data": {"source": fp.source_from_sidecar(sc, file=p.name)}}
    assert fp.verdict_for_row({"run_on": "x"}, _csv(rows))["verdict"] == "UNRECORDED"
    assert fp.verdict_for_row(row, None)["verdict"] == "ABSENT"
    assert fp.verdict_for_row(row, _csv(rows))["verdict"] == "SAME"
    vin = md.vintage_record(p, sc[fp.SIDECAR_DIGEST])
    assert vin["digest"] == sc[fp.SIDECAR_DIGEST] and vin["last"] == "2021-03-15"
    ext = fp.verdict_for_row(row, _csv(rows + [("2021-04-15", 9.9)]), old_vintage=vin)
    assert ext["verdict"] == "EXTENDED"
    new = [(d, round(v * 0.98, 6) if d < "2020-02-15" else v) for d, v in rows]
    res = fp.verdict_for_row(row, _csv(new), old_vintage=vin)
    assert res["verdict"] == "RESTATED" and res["change"]["kind"] == "BACK_ADJUSTED"
    assert res["change"]["through"] == "2020"
    # a ledger row for ANOTHER vintage is ignored, not misapplied
    other = dict(vin, digest="ffffffffffffffff")
    assert fp.verdict_for_row(row, _csv(new), old_vintage=other)["change"] is None
    # without the blocks a difference is seen and said to be unlocatable
    unl = fp.verdict_for_row(row, _csv(new))
    assert unl["verdict"] == "DIFFERS" and unl["change"] is None and "locate" in unl["why"]


def test_the_holdout_discipline_takes_no_new_input_from_this_fold():
    """Whether a restated trial is re-judged is Hussain's (the row's own
    words); the gate's signature is pinned so the block cannot reach it."""
    assert list(inspect.signature(hd.decide).parameters) == ["prior", "new_observations"]
    assert "fingerprint" not in inspect.getsource(hd)
