"""F14 / CL-858 and CL-811: the producer of the point-in-time breadth cache.

Every world is a temporary tree holding a FROZEN cache in the shape
`scripts/rebuild_breadth_pit.py --fetch` wrote, a vendor that serves adjusted
closes, and a publisher that serves two wikitext pages. The shipped
`breadth_pit_feed.produce` runs over it on fixed instants; nothing touches the
network or the clock.

PLANTS: the price half ends in August so the companion's provider cannot reach
a live window (CL-858); the roster is the August page for ever (CL-811).
TWINS: the same path with nothing new at the vendor or the publisher.
"""

import hashlib
import json
import os
from datetime import date, datetime, timedelta, timezone
from pathlib import Path

from adaptive_apex.data_vendors import aux_feeds as AF
from adaptive_apex.data_vendors import breadth_pit_feed as B
from adaptive_apex.data_vendors import index_membership as im
from adaptive_apex.research import pit_companion as pc

REPO = Path(__file__).resolve().parents[1]
FROZEN_END = date(2026, 8, 21)
MONTHS = ["January", "February", "March", "April", "May", "June", "July",
          "August", "September", "October", "November", "December"]


def _roster(tickers):
    rows = "".join(f"|-\n| {{{{NyseSymbol|{t}}}}} || [[{t} Co]] || Sector || 2000-01-03\n"
                   for t in tickers)
    return ('{| class="wikitable sortable"\n|-\n! Symbol !! Security !! Sector !! Date added\n'
            + rows + "|}\n")


def _changes(extra=()):
    """A log dense enough (15 a year, the module's own floor) that 2024 is its
    horizon whether or not a 2026 row is appended."""
    rows = []
    for year in (2024, 2025):
        for i in range(15):
            a, r = ("PPP", "QQQ") if i % 2 == 0 else ("QQQ", "PPP")
            rows.append((f"{MONTHS[i % 12]} {i + 1}, {year}", a, r))
    rows.append(("June 20, 2022", "XOM", "AET"))
    rows.append(("December 4, 2019", "AAPL", "CBS"))
    rows.append(("June 30, 2021", "", "CAG"))
    rows.extend(extra)
    body = "".join(f"|-\n| {d} || {a} || {a} Co || {r} || {r} Co || reason\n" for d, a, r in rows)
    return ('{| class="wikitable sortable"\n|-\n! Date !! Added !! Name !! Removed !! Name !! Reason\n'
            + body + "|}\n")


OLD_PAGES = {B.PAGES[0]: _roster(["MMM", "AAPL", "BRK.B", "XOM", "QQQ"]),
             B.PAGES[1]: _changes()}
NEW_PAGES = {B.PAGES[0]: _roster(["MMM", "AAPL", "BRK.B", "NEW", "QQQ"]),
             B.PAGES[1]: _changes([("September 22, 2026", "NEW", "XOM")])}


def _days(start, end):
    d, out = start, []
    while d <= end:
        if d.weekday() < 5:
            out.append(d)
        d += timedelta(days=1)
    return out


def _series(base, start, end, factor=1.0):
    return {d.isoformat(): round((base + i * 0.25) * factor, 4)
            for i, d in enumerate(_days(start, end))}


START = date(2026, 1, 1)


class Bar:
    def __init__(self, d, v):
        self.date, self.adjusted_close = date.fromisoformat(d), v


class Vendor:
    """Serves each code's adjusted closes inside the asked window."""

    def __init__(self, end, *, factor=None, down=()):
        self.end, self.calls, self.down = end, [], set(down)
        f = factor or {}
        self.book = {
            "MMM": _series(100, START, end, f.get("MMM", 1.0)),
            "AAPL": _series(200, START, end, f.get("AAPL", 1.0)),
            "XOM": _series(50, START, end),
            "PPP": _series(30, START, end),
            "QQQ": _series(40, START, end),
            "NEW": _series(10, START, end),
            "BRK-B": _series(400, START, end),
        }

    def fetch_ohlcv(self, code, start, end, expect_delisting=False):
        self.calls.append((code, start, end))
        assert expect_delisting is True
        if code in self.down:
            raise ConnectionError(f"{code}: down")
        if code == "BRK.B":
            raise ValueError("Ticker Not Found.")
        return [Bar(d, v) for d, v in sorted(self.book.get(code, {}).items())
                if start.isoformat() <= d <= end.isoformat()]


class Publisher:
    def __init__(self, pages):
        self.pages, self.calls = pages, 0

    def __call__(self, page):
        self.calls += 1
        return self.pages[page]


def _world(root):
    frozen = Path(root) / B.FROZEN_REL
    (frozen / B.WIKI).mkdir(parents=True)
    for page, text in OLD_PAGES.items():
        (frozen / B.WIKI / B._page_file(page)).write_text(text, encoding="utf-8")
    held = Vendor(FROZEN_END).book
    for t in ("MMM", "AAPL", "XOM", "PPP", "QQQ"):
        (frozen / B._name_file(t)).write_text(json.dumps(held[t]), encoding="utf-8")
    (frozen / "BRK_B.json").write_text(json.dumps({"__error__": "MalformedVendorResponseError"}),
                                       encoding="utf-8")
    (frozen / "AET.json").write_text(json.dumps(_series(70, date(2022, 1, 3), date(2022, 6, 17))),
                                     encoding="utf-8")
    for t in ("CAG", "CBS"):
        (frozen / f"{t}.json").write_text("{}", encoding="utf-8")
    return frozen


def _at(y, m, d):
    return datetime(y, m, d, 12, 0, tzinfo=timezone.utc)


NOW = _at(2026, 11, 20)                  # a Friday: the pass asks through Thursday
THROUGH = "2026-11-19"


def _tree_digest(folder):
    h = hashlib.sha256()
    for base, _d, files in sorted(os.walk(folder)):
        for name in sorted(files):
            h.update(name.encode())
            h.update(Path(base, name).read_bytes())
    return h.hexdigest()


def _run(root, now=NOW, pages=NEW_PAGES, **kw):
    vendor = kw.pop("vendor", None) or Vendor(now.date() - timedelta(days=1), **kw)
    pub = Publisher(pages)
    return B.produce(str(root), now, adapter=vendor, wikitext=pub), vendor, pub


# -- the plants ----------------------------------------------------------------
def test_plant_cl858_the_price_half_reaches_the_live_window_after_one_pass(tmp_path):
    _world(tmp_path)
    before = pc.CacheProvider(B.resolve(str(tmp_path)))
    assert before.last_date() == "2026-08-21"          # the gap: every live window defers
    out, _, _ = _run(tmp_path)
    assert B.resolve(str(tmp_path)) == B.live_dir(str(tmp_path))
    after = pc.CacheProvider(B.resolve(str(tmp_path)))
    assert after.last_date() == THROUGH == out["through"]
    assert after.all_series()["MMM"][-1][0] == THROUGH
    assert out["extended"] >= 4 and out["restated"] == 0


def test_plant_cl811_the_roster_follows_an_index_change_after_august(tmp_path):
    frozen = _world(tmp_path)
    _run(tmp_path)
    live = im.load(B._held_opener(B.resolve(str(tmp_path))))
    assert "NEW" in live.members_on("2026-10-01") and "XOM" not in live.members_on("2026-10-01")
    assert "XOM" in live.members_on("2026-09-01")       # still a member before the change
    old = im.load(B._held_opener(str(frozen)))
    assert "XOM" in old.members_on("2026-10-01")        # the gap, as the frozen page reads


def test_plant_the_two_readers_open_the_resolved_folder():
    panel = (REPO / "adaptive_apex" / "runtime" / "cross_asset_panel.py").read_text(encoding="utf-8")
    assert '_bp.resolve(str(REPO))) / "_wikitext"' in panel
    assert 'REPO / "artifacts" / "breadth_pit_cache" / "_wikitext"' not in panel
    comp = (REPO / "adaptive_apex" / "research" / "pit_companion.py").read_text(encoding="utf-8")
    assert "_bp.resolve(str(live_root()))" in comp
    feed = {f.name: f for f in AF.FEEDS}["breadth_pit"]
    assert feed.producer is AF.produce_breadth_pit and feed.max_age_days == 0


# -- the twins -----------------------------------------------------------------
def test_twin_a_second_pass_with_nothing_new_changes_no_byte_and_asks_no_page(tmp_path):
    _world(tmp_path)
    _run(tmp_path)
    live = B.live_dir(str(tmp_path))
    names = {n: Path(live, n).read_bytes() for n in os.listdir(live) if n.endswith(".json")}
    out, _, pub = _run(tmp_path)                        # same day, same vendor day
    assert (out["extended"], out["restated"], out["new"]) == (0, 0, 0)
    assert pub.calls == 0 and out["roster"]["fetched"] is False
    assert names == {n: Path(live, n).read_bytes() for n in names}
    assert B.through(live) == THROUGH


def test_twin_the_frozen_original_is_never_written(tmp_path):
    frozen = _world(tmp_path)
    before = _tree_digest(frozen)
    _run(tmp_path)
    _run(tmp_path, now=_at(2026, 11, 24), factor={"AAPL": 0.5})
    assert _tree_digest(frozen) == before
    src = (REPO / "adaptive_apex" / "data_vendors" / "breadth_pit_feed.py").read_text(encoding="utf-8")
    for clock in ("time.time", ".now(", ".today(", "utcnow"):
        assert clock not in src


# -- what the mechanism does that the check does not require --------------------
def test_a_split_restates_the_whole_history_and_never_appends_across_it(tmp_path):
    _world(tmp_path)
    _run(tmp_path)
    live = Path(B.live_dir(str(tmp_path)))
    held = (live / "AAPL.json").read_text(encoding="utf-8")
    out, vendor, _ = _run(tmp_path, now=_at(2026, 11, 24), factor={"AAPL": 0.5})
    assert out["restated"] == 1 and out["extended"] >= 3
    now_held = json.loads((live / "AAPL.json").read_text(encoding="utf-8"))
    assert now_held == vendor.book["AAPL"]              # one basis, the vendor's
    vals = [now_held[d] for d in sorted(now_held)]
    assert min(b / a for a, b in zip(vals, vals[1:])) > 0.9   # no fake halving
    kept = live / B.REPLACED / "AAPL.2026-11-24.json"
    assert kept.read_text(encoding="utf-8") == held     # what was replaced is kept
    rows = [json.loads(x) for x in (live / B.VINTAGES).read_text(encoding="utf-8").splitlines()]
    r = [x for x in rows if x["kind"] == "restated"]
    assert len(r) == 1 and r[0]["ticker"] == "AAPL" and r[0]["first_differing"] <= THROUGH


def test_a_name_that_stopped_reporting_is_not_asked_and_an_unserved_one_only_with_a_new_roster(tmp_path):
    _world(tmp_path)
    _, v1, _ = _run(tmp_path)
    asked1 = {c[0] for c in v1.calls}
    assert "AET" not in asked1                          # ended 2022: dead for the right reason
    assert {"CAG", "CBS"} <= asked1                     # never served: asked, the roster was read
    out, v2, _ = _run(tmp_path, now=_at(2026, 11, 23))
    asked2 = {c[0] for c in v2.calls}
    assert not {"CAG", "CBS", "AET"} & asked2 and out["unserved_not_asked"] == 2
    assert out["dead"] >= 1


def test_a_share_class_is_fetched_under_the_vendors_spelling_and_a_new_member_whole(tmp_path):
    _world(tmp_path)
    out, vendor, _ = _run(tmp_path)
    live = Path(B.live_dir(str(tmp_path)))
    assert json.loads((live / "BRK_B.json").read_text(encoding="utf-8")) == vendor.book["BRK-B"]
    assert json.loads((live / "NEW.json").read_text(encoding="utf-8")) == vendor.book["NEW"]
    assert out["new"] >= 2
    assert [c for c in vendor.calls if c[0] == "NEW"][0][1] == B.PRICE_START


def test_a_pass_the_vendor_mostly_failed_does_not_move_how_far_the_cache_reaches(tmp_path):
    _world(tmp_path)
    _run(tmp_path)
    out, _, _ = _run(tmp_path, now=_at(2026, 11, 24),
                     down=("AAPL", "XOM", "PPP", "QQQ", "NEW", "BRK.B", "BRK-B"))
    live = B.live_dir(str(tmp_path))
    prov = pc.CacheProvider(live)
    assert prov.all_series()["MMM"][-1][0] == "2026-11-23"     # one name went ahead
    assert prov.last_date() == THROUGH == out["through"]       # the cache did not
    # ~~assert out["failed"] == 6~~ (2026-11-20, F14 / CL-917, R-CL917-1 RATIFIED, session A11):
    # this world's own change log removes PPP on 2025-12-12 and holds a PPP series that starts
    # 2026-01-01, which is a REUSED symbol by the ratified rule. PPP is settled on the first pass
    # and never asked again, so six names are down and five are asked and fail.
    assert out["failed"] == 5 and "PPP" in B.read_reused(live)


def test_a_page_that_reaches_less_far_is_refused_and_the_held_roster_stands(tmp_path):
    _world(tmp_path)
    _run(tmp_path)
    live = Path(B.live_dir(str(tmp_path)))
    held = (live / B.WIKI / B._page_file(B.PAGES[1])).read_bytes()
    out, _, _ = _run(tmp_path, now=_at(2026, 11, 30), pages=OLD_PAGES)   # the September change is gone
    assert out["roster"]["accepted"] is False and "Refused" in out["roster"]["why"]
    assert (live / B.WIKI / B._page_file(B.PAGES[1])).read_bytes() == held
    assert out["through"] == "2026-11-27"               # the price pass still ran
    out2, _, _ = _run(tmp_path, now=_at(2026, 12, 1), pages={B.PAGES[0]: "", B.PAGES[1]: ""})
    assert out2["roster"]["accepted"] is False and out2["through"] == "2026-11-30"
    kinds = [json.loads(x)["kind"] for x in (live / B.VINTAGES).read_text(encoding="utf-8").splitlines()]
    assert "roster_refused" in kinds and "roster_failed" in kinds


def test_every_accepted_page_is_kept_under_its_own_day_and_reread_weekly(tmp_path):
    _world(tmp_path)
    _, _, p1 = _run(tmp_path)
    assert p1.calls == 2
    _, _, p2 = _run(tmp_path, now=_at(2026, 11, 26))
    assert p2.calls == 0                                # six days: not yet
    _, _, p3 = _run(tmp_path, now=_at(2026, 11, 27))
    assert p3.calls == 2
    wiki = Path(B.live_dir(str(tmp_path))) / B.WIKI
    dated = sorted(n for n in os.listdir(wiki) if n.count(".") == 2)
    assert [n.split(".")[1] for n in dated] == ["2026-11-20", "2026-11-27"] * 2 or \
        sorted(n.split(".")[1] for n in dated) == ["2026-11-20", "2026-11-20", "2026-11-27", "2026-11-27"]


def test_the_feed_is_due_once_a_day_and_the_loops_provider_rereads_a_new_pass(tmp_path, monkeypatch):
    _world(tmp_path)
    feed = {f.name: f for f in AF.FEEDS}["breadth_pit"]
    assert AF.due(feed, str(tmp_path), NOW)[0] is True
    _run(tmp_path)
    assert AF.due(feed, str(tmp_path), NOW)[0] is False
    assert AF.due(feed, str(tmp_path), _at(2026, 11, 21))[0] is True    # a Saturday: once, then quiet
    from adaptive_apex.governance import live_root as LR
    monkeypatch.setattr(LR, "live_root", lambda: Path(tmp_path))
    monkeypatch.setattr(pc, "_LIVE", {})
    first = pc.live_provider()
    assert first is pc.live_provider() and first.last_date() == THROUGH
    _run(tmp_path, now=_at(2026, 11, 24))
    second = pc.live_provider()
    assert second is not first and second.last_date() == "2026-11-23"


def test_a_tree_with_no_pass_on_record_reads_the_frozen_original_as_before(tmp_path):
    frozen = _world(tmp_path)
    assert B.resolve(str(tmp_path)) == str(frozen)
    assert B.through(str(frozen)) is None
    assert pc.CacheProvider(frozen).last_date() == "2026-08-21"
