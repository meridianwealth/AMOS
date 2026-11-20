"""F14 / CL-917, R-CL917-1 (RATIFIED by Hussain, ledger 6d451fde): the producer
of the point-in-time breadth cache settles a REUSED symbol.

The world is CL-858's (tests/test_cl858_breadth_pit_feed.py), with three more
departed members whose frozen series is a LATER listing under the same symbol,
in the shape measured on the real cache (research/R-CL917-reused-symbols.md):

  STI   removed 2019-12-09; the vendor serves STI_old to 2019-12-06: RESTORED
  TE    removed 2016-07-01; TE_old exists but ends 2015-03-31: fails the date
        test, a NAMED GAP
  INFO  removed 2022-03-02; INFO_old is not found: a NAMED GAP

PLANT: before the build, each of the three reads the later listing's prices.
TWIN: AET (removed 2022-06-20, its own series ends by its removal) is untouched,
and so is every name that was never reused.
"""

import json
from datetime import date
from pathlib import Path

import pytest

from adaptive_apex.data_vendors import breadth_pit_feed as B
from adaptive_apex.research import pit_companion as pc
from tests import test_cl858_breadth_pit_feed as W

EXTRA = (("December 9, 2019", "", "STI"), ("July 1, 2016", "", "TE"),
         ("March 2, 2022", "", "INFO"))
PAGES = {B.PAGES[0]: W.NEW_PAGES[B.PAGES[0]], B.PAGES[1]: W._changes(EXTRA)}
LATER = {"STI": W._series(60, date(2022, 5, 2), W.FROZEN_END),
         "TE": W._series(20, date(2020, 1, 10), W.FROZEN_END),
         "INFO": W._series(15, date(2024, 10, 10), W.FROZEN_END)}
STI_OLD = W._series(45, date(2018, 1, 2), date(2019, 12, 6))
TE_OLD = W._series(33, date(2013, 1, 2), date(2015, 3, 31))


class Vendor(W.Vendor):
    def __init__(self, end, **kw):
        super().__init__(end, **kw)
        self.book.update({"STI": W._series(60, date(2022, 5, 2), end),
                          "TE": W._series(20, date(2020, 1, 10), end),
                          "INFO": W._series(15, date(2024, 10, 10), end),
                          "STI_old": STI_OLD, "TE_old": TE_OLD})

    def fetch_ohlcv(self, code, start, end, expect_delisting=False):
        if code == "INFO_old":
            self.calls.append((code, start, end))
            raise ValueError("Ticker Not Found.")
        return super().fetch_ohlcv(code, start, end, expect_delisting)


def _world(root):
    frozen = W._world(root)
    for page, text in PAGES.items():
        (frozen / B.WIKI / B._page_file(page)).write_text(text, encoding="utf-8")
    for t, ser in LATER.items():
        (frozen / B._name_file(t)).write_text(json.dumps(ser), encoding="utf-8")
    return frozen


def _run(root, now=W.NOW):
    vendor = Vendor(now.date().fromordinal(now.date().toordinal() - 1))
    out = B.produce(str(root), now, adapter=vendor, wikitext=W.Publisher(PAGES))
    return out, vendor


def _held(root, t):
    p = Path(B.live_dir(str(root))) / B._name_file(t)
    return json.loads(p.read_text(encoding="utf-8")) if p.exists() else None


# -- the plant -----------------------------------------------------------------
def test_plant_a_reused_symbol_no_longer_reads_the_later_listing(tmp_path):
    frozen = _world(tmp_path)
    assert min(json.loads((frozen / "STI.json").read_text())) > "2019-12-09"   # the fault, as held
    out, vendor = _run(tmp_path)
    assert _held(tmp_path, "STI") == STI_OLD                                 # restored
    assert _held(tmp_path, "TE") == {} and _held(tmp_path, "INFO") == {}     # named gaps
    series = pc.CacheProvider(B.live_dir(str(tmp_path))).all_series()
    assert series["STI"][-1][0] == "2019-12-06"
    assert "TE" not in series and "INFO" not in series
    # PPP is the base world's own reused symbol (its log removes it 2025-12-12, its series
    # starts 2026-01-01; see test_cl858's vendor-mostly-failed test): a named gap too.
    assert out["reused"] == {"restored": 1, "named_gap": 3}


# -- the twin ------------------------------------------------------------------
def test_twin_a_departed_member_with_its_own_series_and_every_survivor_are_untouched(tmp_path):
    frozen = _world(tmp_path)
    _run(tmp_path)
    assert _held(tmp_path, "AET") == json.loads((frozen / "AET.json").read_text())
    settled = B.read_reused(B.live_dir(str(tmp_path)))
    assert set(settled) == {"STI", "TE", "INFO", "PPP"}
    assert _held(tmp_path, "MMM")[W.THROUGH] is not None


# -- what the mechanism does that the check does not require --------------------
def test_the_later_listing_is_kept_and_the_plain_code_is_never_asked_again(tmp_path):
    _world(tmp_path)
    _, v1 = _run(tmp_path)
    live = Path(B.live_dir(str(tmp_path)))
    kept = live / B.REPLACED / "STI.reused.2026-11-20.json"
    assert json.loads(kept.read_text(encoding="utf-8")) == LATER["STI"]
    assert {c[0] for c in v1.calls} >= {"STI_old", "TE_old", "INFO_old"}
    assert not {"STI", "TE", "INFO"} & {c[0] for c in v1.calls}
    out2, v2 = _run(tmp_path, now=W._at(2026, 11, 24))
    asked2 = {c[0] for c in v2.calls}
    assert not {"STI", "TE", "INFO", "STI_old", "TE_old", "INFO_old"} & asked2
    assert out2["reused"] == {} and _held(tmp_path, "STI") == STI_OLD


def test_the_date_test_reads_the_removal_day_not_the_existence_of_a_code(tmp_path):
    assert B.has_bar_by_removal({"2019-12-06": 1.0}, "2019-12-09")
    assert B.has_bar_by_removal({"2019-11-09": 1.0}, "2019-12-09")          # 30 days, inclusive
    assert not B.has_bar_by_removal({"2019-11-08": 1.0}, "2019-12-09")
    assert not B.has_bar_by_removal({"2019-12-10": 1.0}, "2019-12-09")
    _world(tmp_path)
    _run(tmp_path)
    row = B.read_reused(B.live_dir(str(tmp_path)))
    assert row["TE"]["outcome"] == "named_gap" and row["TE"]["asked_bars"] > 0   # served, wrong dates
    assert row["INFO"]["outcome"] == "named_gap" and "asked_error" in row["INFO"]
    assert row["STI"]["outcome"] == "restored"


def test_every_settlement_is_a_dated_row_of_the_vintage_record(tmp_path):
    _world(tmp_path)
    _run(tmp_path)
    rows = [json.loads(x) for x in (Path(B.live_dir(str(tmp_path))) / B.VINTAGES)
            .read_text(encoding="utf-8").splitlines()]
    mine = {r["ticker"]: r for r in rows if r["kind"] == "reused_symbol"}
    assert set(mine) == {"STI", "TE", "INFO", "PPP"}
    assert mine["STI"]["removed"] == "2019-12-09" and mine["STI"]["set_aside_first"] == "2022-05-02"


def test_the_frozen_original_is_never_written_and_the_marker_is_no_price_file(tmp_path):
    frozen = _world(tmp_path)
    before = W._tree_digest(frozen)
    _run(tmp_path)
    assert W._tree_digest(frozen) == before
    assert not B.REUSED.endswith(".json")
    names = set(pc.CacheProvider(B.live_dir(str(tmp_path))).all_series())
    assert not any(n.startswith("_") for n in names)


def test_last_removals_leaves_out_a_ticker_that_is_a_member_again():
    class C:
        def __init__(self, e, a, r):
            self.effective, self.added, self.removed = e, a, r
    class M:
        _current = {"AAA"}
        _changes = [C("2015-01-02", "", "AAA"), C("2016-01-04", "BBB", ""),
                    C("2017-01-03", "", "BBB"), C("2018-01-02", "BBB", ""),
                    C("2019-01-02", "", "CCC"), C("2020-01-02", "", "CCC")]
    assert B.last_removals(M) == {"CCC": "2020-01-02"}
