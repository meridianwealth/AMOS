"""F03 / CL-1026 (session A1, 2026-12-02): a bar the vendor's own two records
agree was no trading day (zero volume in `_ohlcv`, absent from the `_daily`
product) never reaches a reader of `series/adjusted_source.resolve` —
`adaptive_apex/series/vendor_non_trading.py`.

PLANT FIRST: `test_plant_*` reproduce the fault — NOVO-B.CO's Easter bars at
2x with zero volume, the `_ohlcv` and `_daily` files tied on their last bar,
so the resolver reads `_ohlcv` — and FAIL on the code before the build. Each
TWIN runs the same path with the bar healthy (it traded, or the daily
product carries it) and must keep it.
"""
import json
import pathlib

from adaptive_apex.series import adjusted_source as asrc
from adaptive_apex.series import vendor_non_trading as vnt

# NOVO-B.CO's own bytes around Easter 2003 (live cache, 2026-12-02): adjusted
# close, volume. The three holiday bars carry 0.0 volume at 2x.
NOVO = [("2003-04-14", 7.4790, 9876000.0), ("2003-04-15", 7.6523, 11952000.0),
        ("2003-04-16", 7.5579, 12064000.0), ("2003-04-17", 15.1158, 0.0),
        ("2003-04-18", 15.1158, 0.0), ("2003-04-21", 15.1158, 0.0),
        ("2003-04-22", 7.2430, 15034000.0), ("2003-04-23", 7.3001, 10002000.0)]
HOLIDAYS = {"2003-04-17", "2003-04-18", "2003-04-21"}


def _write(cache, stem="NOVO-B_CO", symbol="NOVO-B.CO", bars=NOVO, *,
           daily_dates=None, daily=True):
    """`_ohlcv` with every bar; `_daily` (adjusted, same last bar, so the
    resolver's tie takes `_ohlcv`) with `daily_dates`, default every
    non-holiday date, as the vendor's daily product serves them."""
    with (cache / f"{stem}_ohlcv.csv").open("w", encoding="utf-8", newline="") as fh:
        fh.write("date,open,high,low,close,adjusted_close,volume\n")
        for d, a, v in bars:
            fh.write(f"{d},{a * 32},{a * 32},{a * 32},{a * 32},{a},{v}\n")
    (cache / f"{stem}_ohlcv.provenance.json").write_text(json.dumps(
        {"symbol": symbol, "fields": "ohlcv+adj", "fetched_on": "2026-12-02"}), encoding="utf-8")
    if not daily:
        return
    keep = set(daily_dates) if daily_dates is not None else {d for d, _, _ in bars} - HOLIDAYS
    with (cache / f"{stem}_daily.csv").open("w", encoding="utf-8", newline="") as fh:
        fh.write("date,value\n")
        for d, a, _ in bars:
            if d in keep:
                fh.write(f"{d},{a}\n")
    (cache / f"{stem}_daily.provenance.json").write_text(json.dumps(
        {"symbol": symbol, "field": "adjusted_close", "fetched_on": "2026-12-02"}), encoding="utf-8")


# --------------------------------------------------------------------------- plants
def test_plant_holiday_bars_at_2x_do_not_reach_the_resolver(tmp_path):
    """THE FAULT: the tie takes `_ohlcv`, which carries the holidays at 2x."""
    _write(tmp_path)
    r = asrc.resolve("NOVO-B_CO", tmp_path)
    assert r.chosen.suffix == "_ohlcv.csv"                 # the tie, as CL-279 ruled it
    dates = [d for d, _ in r.rows]
    assert not HOLIDAYS & set(dates), f"holiday bars reached the reader: {sorted(HOLIDAYS & set(dates))}"
    rets = [b / a for (_, a), (_, b) in zip(r.rows, r.rows[1:])]
    assert max(rets) < 1.5 and min(rets) > 0.67           # no doubled day and its return back


def test_plant_the_held_book_reader_never_sees_them(tmp_path):
    """The money path: g4's held book reads `held_book.load_adjusted_series`."""
    from adaptive_apex.research import held_book
    _write(tmp_path)
    rows = held_book.load_adjusted_series("NOVO-B.CO", tmp_path)
    assert rows and not HOLIDAYS & {d for d, _ in rows}


def test_plant_the_drop_is_recorded_with_its_original_values(tmp_path):
    """A record records: every dropped bar is named with its original value."""
    _write(tmp_path)
    r = asrc.resolve("NOVO-B_CO", tmp_path)
    nt = getattr(r, "non_trading", None)
    assert nt and nt["state"] == vnt.DROPPED and nt["rule"] == vnt.RULE
    assert [x["date"] for x in nt["dropped"]] == sorted(HOLIDAYS)
    assert all(x["original"] == 15.1158 and x["volume"] == 0.0 for x in nt["dropped"])
    assert "non-trading" in r.reason and r.as_record()["non_trading"]["state"] == vnt.DROPPED


# --------------------------------------------------------------------------- twins
def test_twin_a_bar_that_traded_is_kept_even_if_the_daily_lacks_it(tmp_path):
    """Same path, healthy: the holiday bars carry volume. One record (the
    daily's absence) is not two; nothing is dropped."""
    bars = [(d, a, 5000.0 if d in HOLIDAYS else v) for d, a, v in NOVO]
    _write(tmp_path, bars=bars)
    r = asrc.resolve("NOVO-B_CO", tmp_path)
    assert [d for d, _ in r.rows] == [d for d, _, _ in NOVO]
    assert r.non_trading["state"] == vnt.CLEAN


def test_twin_a_zero_volume_bar_the_daily_carries_is_kept(tmp_path):
    """Same path, healthy: zero volume that the daily product carries (FX,
    crypto eras before volume was recorded: 'not reported', not 'no trade')."""
    _write(tmp_path, daily_dates=[d for d, _, _ in NOVO])
    r = asrc.resolve("NOVO-B_CO", tmp_path)
    assert [d for d, _ in r.rows] == [d for d, _, _ in NOVO]
    assert r.non_trading["state"] == vnt.CLEAN


def test_twin_no_sibling_is_not_judged_and_drops_nothing(tmp_path):
    _write(tmp_path, daily=False)
    r = asrc.resolve("NOVO-B_CO", tmp_path)
    assert [d for d, _ in r.rows] == [d for d, _, _ in NOVO]
    assert r.non_trading["state"] == vnt.NOT_JUDGED and "sibling" in r.non_trading["why"]


def test_twin_the_daily_file_chosen_is_untouched(tmp_path):
    """When `_daily` wins (newer), the rule does not run: the daily product
    already omits the dates, and nothing about the choice moves."""
    _write(tmp_path)
    with (tmp_path / "NOVO-B_CO_daily.csv").open("a", encoding="utf-8") as fh:
        fh.write("2003-04-24,7.31\n")
    r = asrc.resolve("NOVO-B_CO", tmp_path)
    assert r.chosen.suffix == "_daily.csv" and r.non_trading is None
    assert r.rows[-1] == ("2003-04-24", 7.31)


# --------------------------------------------------------------------------- the rule alone
def test_drop_reads_only_inside_the_siblings_span():
    rows = [("2001-01-01", 1.0), ("2001-01-02", 2.0), ("2001-01-03", 1.0), ("2001-01-04", 2.0)]
    vols = {"2001-01-01": 0.0, "2001-01-02": 0.0, "2001-01-03": 10.0, "2001-01-04": 0.0}
    kept, rd = vnt.drop(rows, vols, ["2001-01-03"], sibling="X_daily.csv")
    assert kept == rows and rd["state"] == vnt.CLEAN          # outside the span: kept
    kept, rd = vnt.drop(rows, vols, ["2001-01-01", "2001-01-03", "2001-01-04"])
    assert kept == [r for r in rows if r[0] != "2001-01-02"] and rd["state"] == vnt.DROPPED


def test_drop_never_reads_an_unread_volume_as_zero():
    rows = [("2001-01-01", 1.0), ("2001-01-02", 2.0), ("2001-01-03", 1.0)]
    kept, rd = vnt.drop(rows, {"2001-01-01": 5.0, "2001-01-03": 5.0}, ["2001-01-01", "2001-01-03"])
    assert kept == rows and rd["state"] == vnt.CLEAN
    kept, rd = vnt.drop(rows, {}, ["2001-01-01", "2001-01-03"])
    assert kept == rows and rd["state"] == vnt.NOT_JUDGED
