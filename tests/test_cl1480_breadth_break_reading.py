"""F47 / CL-1499 and CL-1480: the breadth stores on ONE adjustment basis, read at
their split records.

CL-1499: `aux_feeds.produce_breadth` appended each vendor window to the held rows
without re-reading any, so a vendor restatement (a split) left two bases in one
symbol's series and the TRIN builder read the seam as a one-day return (APH,
2026-08-25, 155.55 -> 79.2671 in the live store). CL-1480: the CL-1442 break
reading reached neither breadth store's reader.

Plants (RED on HEAD) and twins (GREEN on HEAD and after), per FIX_DRILL step 12.
"""
from __future__ import annotations

import json
import math
import os
import shutil
from datetime import date, datetime, timedelta, timezone
from pathlib import Path

from adaptive_apex.data_vendors import aux_feeds as AF
from adaptive_apex.data_vendors import breadth_pit_feed as B
from adaptive_apex.data_vendors import split_records as sr
from adaptive_apex.governance import adjusted_reader_census as arc
from adaptive_apex.research import pit_companion as pc
from adaptive_apex.series import adjusted_breaks as ab

REPO = Path(__file__).resolve().parents[1]
NOW = datetime(2026, 6, 20, 22, 0, tzinfo=timezone.utc)
SPLIT = "2026-06-10"            # a 2:1 split, effective this session


def _days(start, end):
    d, out = start, []
    while d <= end:
        if d.weekday() < 5:
            out.append(d.isoformat())
        d += timedelta(days=1)
    return out


DAYS = _days(date(2026, 1, 2), date(2026, 6, 19))


def _wiggle(i):
    return 1.0 + 0.004 * math.sin(i * 1.7) + 0.0005 * i


def _true_closes():
    """What the vendor serves TODAY for SPL: the whole history on the post-split
    basis (pre-split sessions halved), a smooth series with no step."""
    return {d: round(50.0 * _wiggle(i), 4) for i, d in enumerate(DAYS)}


def _pre_split_print():
    """What the vendor served BEFORE the split: the pre-split sessions at twice
    today's figure (the basis then)."""
    return {d: round(v * 2.0, 4) for d, v in _true_closes().items() if d < SPLIT}


class Bar:
    def __init__(self, d, close, vol):
        self.date, self.adjusted_close, self.volume = date.fromisoformat(d), close, vol


class Vendor:
    """Serves each code's CURRENT history inside the asked window."""

    def __init__(self, book, vol_factor=None):
        self.book, self.calls, self.vol_factor = book, [], vol_factor or {}

    def fetch_ohlcv(self, code, start, end, expect_delisting=False):
        self.calls.append((code, start.isoformat(), end.isoformat()))
        if code not in self.book:
            raise ValueError("Ticker Not Found.")
        f = self.vol_factor.get(code, lambda d: 1.0)
        return [Bar(d, v, (1000.0 + i) * f(d)) for i, (d, v) in enumerate(sorted(self.book[code].items()))
                if start.isoformat() <= d <= end.isoformat()]


def _flat(n, base):
    return {d: round(base * _wiggle(i + n), 4) for i, d in enumerate(DAYS)}


def _world(tmp_path, held_through, *, spl_held):
    """A root holding the TRIN builder, a seed and a live constituent-volume
    store whose rows end at `held_through`; SPL's held rows are `spl_held`."""
    root = tmp_path
    (root / "scripts").mkdir(parents=True, exist_ok=True)
    shutil.copy(REPO / "scripts" / "build_breadth_series.py", root / "scripts")
    others = {f"N{k}": _flat(k, 20.0 + k) for k in range(110)}
    lines = ["symbol,date,volume,adjusted_close"]
    for sym, ser in sorted(others.items()):
        lines += [f"{sym},{d},{1000.0 + i},{v}" for i, (d, v) in enumerate(sorted(ser.items()))
                  if d <= held_through]
    lines += [f"SPL,{d},{1000.0 + i},{v}" for i, (d, v) in enumerate(sorted(spl_held.items()))
              if d <= held_through]
    text = "\n".join(lines) + "\n"
    for rel in (AF.CONSTITUENT_SEED, AF.CONSTITUENT_VOLUME):
        p = root / rel
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(text, encoding="utf-8")
    return str(root), dict(others, SPL=_true_closes())


def _store(root, sym):
    out = {}
    with open(os.path.join(root, AF.CONSTITUENT_VOLUME), encoding="utf-8") as fh:
        next(fh)
        for line in fh:
            s, d, _v, c = line.rstrip("\n").split(",")
            if s == sym:
                out[d] = float(c)
    return out


def _run(monkeypatch, root, book):
    v = Vendor(book)
    monkeypatch.setattr(AF, "_eodhd", lambda: v)
    res = AF.produce_breadth(root, NOW)
    return res, v


# -- CL-1499: one basis -------------------------------------------------------
def test_plant_restated_history_is_not_appended_onto_the_old_basis(tmp_path, monkeypatch):
    """RED on HEAD: SPL's held rows end 2026-06-09 on the pre-split basis; the
    vendor now serves the post-split basis. HEAD appends 2026-06-10 onward, so
    the store reads a halving on the split day. The fix re-reads the overlap,
    sees the restatement and holds the vendor's whole current history."""
    root, book = _world(tmp_path, "2026-06-09", spl_held=_pre_split_print())
    _run(monkeypatch, root, book)
    held = _store(root, "SPL")
    ds = sorted(held)
    worst = max(abs(math.log(held[b] / held[a])) for a, b in zip(ds, ds[1:]))
    assert worst < 0.05, f"a basis seam is held: worst one-day move {worst:.3f} log"
    assert held == book["SPL"]


def test_twin_unrestated_history_extends_and_keeps_every_held_value(tmp_path, monkeypatch):
    """GREEN on HEAD and after: nothing restated, so every held value stands and
    the new sessions are added."""
    true = _true_closes()
    root, book = _world(tmp_path, "2026-06-09", spl_held=true)
    _run(monkeypatch, root, book)
    for sym, ser in book.items():
        assert _store(root, sym) == ser, sym


def test_plant_a_held_seam_from_before_the_guard_is_repaired_once(tmp_path, monkeypatch):
    """RED on HEAD: the seam is ALREADY in the store (the live APH case): rows
    through 2026-06-19 hold the old basis before the split day and the new one
    after. An overlap re-read cannot see it (the overlap is all new basis), so a
    symbol this producer never re-read whole is re-read whole once."""
    seam = dict(_pre_split_print())
    seam.update({d: v for d, v in _true_closes().items() if d >= SPLIT and d <= "2026-06-12"})
    root, book = _world(tmp_path, "2026-06-12", spl_held=seam)
    _run(monkeypatch, root, book)
    assert _store(root, "SPL") == book["SPL"]


def test_restatement_is_recorded_and_what_it_replaced_is_kept(tmp_path, monkeypatch):
    root, book = _world(tmp_path, "2026-06-09", spl_held=_pre_split_print())
    res, _ = _run(monkeypatch, root, book)
    assert res.get("restated", 0) >= 1
    rows = [json.loads(x) for x in Path(root, AF.CONSTITUENT_RESTATED).read_text(encoding="utf-8").splitlines()]
    spl = [r for r in rows if r["symbol"] == "SPL"]
    assert spl and spl[-1]["bars_before"] == len(_pre_split_print())
    kept = list(Path(root, AF.CONSTITUENT_REPLACED).glob("SPL.*.csv"))
    assert kept, "the replaced rows are kept"


def test_a_certified_symbol_is_never_read_whole_when_nothing_moved(tmp_path, monkeypatch):
    """Replaced by function identity 2026-12-22 (F47 / CL-1508): this pin said a
    certified symbol is asked over its overlap ONLY; CL-1508 adds the head, whose
    pin is tests/test_cl1508_late_event_head.py
    ::test_a_certified_symbol_is_asked_over_its_head_and_its_overlap. What still
    holds here: once certified, nothing unmoved is asked from the seed's start."""
    root, book = _world(tmp_path, "2026-06-09", spl_held=_true_closes())
    _run(monkeypatch, root, book)                      # first pass: certifies
    later = datetime(2026, 6, 23, 22, 0, tzinfo=timezone.utc)
    v = Vendor(book)
    monkeypatch.setattr(AF, "_eodhd", lambda: v)
    AF.produce_breadth(root, later)
    starts = {c[1] for c in v.calls if c[0] == "SPL"}
    assert AF.CONSTITUENT_START.isoformat() not in starts
    assert (date(2026, 6, 19) - timedelta(days=B.OVERLAP_DAYS)).isoformat() in starts


def _store_volume(root, sym):
    out = {}
    with open(os.path.join(root, AF.CONSTITUENT_VOLUME), encoding="utf-8") as fh:
        next(fh)
        for line in fh:
            s, d, v, _c = line.rstrip(chr(10)).split(",")
            if s == sym:
                out[d] = float(v)
    return out


def test_plant_a_volume_only_rebase_is_a_restatement(tmp_path, monkeypatch):
    """RED on HEAD. EODHD re-bases every past VOLUME at a split ("Historical volume
    is expressed in post-split share units": its methodology FAQ, read 2026-12-22).
    A certified symbol whose overlap closes are unchanged but whose overlap volume
    was re-based is re-read whole, so its volume sits on one basis."""
    root, book = _world(tmp_path, "2026-06-09", spl_held=_true_closes())
    _run(monkeypatch, root, book)                      # first pass: certifies
    v = Vendor(book, vol_factor={"SPL": lambda d: 2.0 if d < "2026-06-22" else 1.0})
    monkeypatch.setattr(AF, "_eodhd", lambda: v)
    AF.produce_breadth(root, datetime(2026, 6, 23, 22, 0, tzinfo=timezone.utc))
    held = _store_volume(root, "SPL")
    assert held["2026-01-02"] == 2000.0, "past volume re-based by the vendor is held re-based"


# -- CL-1480: the break reading reaches both stores' readers ------------------
def _records(cache, sym):
    p = Path(cache) / "splits" / f"{sr._safe(sym)}_splits.csv"
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(f"date,split\n{SPLIT},2.000000/1.000000\n", encoding="utf-8")


def _left_inside(n=160):
    """A series the VENDOR left the split inside: whole, one basis per print,
    and a halving on SPLIT."""
    days = _days(date(2025, 11, 3), date(2026, 6, 19))
    return [(d, round((100.0 if d < SPLIT else 50.0) * _wiggle(i), 4)) for i, d in enumerate(days)]


def test_plant_pit_companion_reads_the_held_file_through_the_door(tmp_path, monkeypatch):
    """RED on HEAD: with the cut served, a held point-in-time file carrying a
    vendor-left split is served from the split day; HEAD serves it whole."""
    cache = tmp_path / "cache"
    _records(cache, "SPL.US")
    d = tmp_path / "pit"
    d.mkdir()
    ser = _left_inside()
    (d / "SPL.json").write_text(json.dumps(dict(ser)), encoding="utf-8")
    monkeypatch.setattr(ab, "CUT_SERVED", True)
    monkeypatch.setattr(sr.md, "CACHE", cache)
    got = pc.CacheProvider(d).all_series()["SPL"]
    assert got[0][0] == SPLIT


def test_twin_pit_companion_whole_while_the_cut_is_not_served(tmp_path, monkeypatch):
    cache = tmp_path / "cache"
    _records(cache, "SPL.US")
    d = tmp_path / "pit"
    d.mkdir()
    ser = _left_inside()
    (d / "SPL.json").write_text(json.dumps(dict(ser)), encoding="utf-8")
    monkeypatch.setattr(sr.md, "CACHE", cache)
    assert pc.CacheProvider(d).all_series()["SPL"] == sorted(ser)


def test_plant_trin_builder_reads_the_volume_store_through_the_door(tmp_path, monkeypatch):
    """RED on HEAD: the producer hands the builder the door, so with the cut
    served a vendor-left split casts no vote on its day."""
    cache = tmp_path / "cache"
    _records(cache, "SPL.US")
    monkeypatch.setattr(ab, "CUT_SERVED", True)
    monkeypatch.setattr(sr.md, "CACHE", cache)
    root, book = _world(tmp_path / "w", "2026-06-19", spl_held=dict(_left_inside()))
    book["SPL"] = dict(_left_inside())
    _run(monkeypatch, root, book)
    out = Path(root, AF.FILES["breadth"][0]).read_text(encoding="utf-8").splitlines()
    head = out[0].split(",")
    row = dict(zip(head, next(r for r in out if r.startswith(SPLIT)).split(",")))
    assert int(row["names"]) == 110, "SPL's split day is withheld, so it casts no vote"


def test_census_names_no_breadth_function_not_reached():
    res = arc.census()
    assert not [k for k in res["not_reached"] if "breadth" in k[0] or "aux_feeds" in k[0]]
    assert not res["findings"] and not res["stale"]
