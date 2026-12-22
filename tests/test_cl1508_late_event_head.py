"""F47 / CL-1508: a restatement the vendor makes LATE, for an event dated BEFORE
the overlap, is seen by both breadth producers.

CL-1499's guard re-reads the last `OVERLAP_DAYS` held. The vendor re-bases only
the history BEFORE an event (EODHD: "on a new event all adjusted prices BEFORE it
change, those after stay the same"), so a split or dividend it adds or corrects
late, dated before the overlap, leaves the overlap unchanged and the held rows
before the event on the old basis: a seam nothing records. The earliest held
bars (the HEAD) lie before every event in the held span, so a re-read of the
head sees any such re-base.

Plants (RED on HEAD) and twins (GREEN on HEAD and after), per FIX_DRILL step 12.
The fake vendor and the world are CL-1480's (tests/test_cl1480_breadth_break_reading.py).
"""
from __future__ import annotations

import json
import os
from datetime import date, datetime, timedelta, timezone
from pathlib import Path

from adaptive_apex.data_vendors import aux_feeds as AF
from adaptive_apex.data_vendors import breadth_pit_feed as B
from tests.test_cl1480_breadth_break_reading import (
    DAYS, NOW, Vendor, _store, _store_volume, _true_closes, _world)

#: The late event: a dividend dated well before the overlap (June), which the
#: vendor publishes only now. Every adjusted close BEFORE it is re-based.
LATE = "2026-03-02"
FACTOR = 0.98


def _late_basis(closes):
    """The vendor's history after it publishes the late event."""
    return {d: (round(v * FACTOR, 4) if d < LATE else v) for d, v in closes.items()}


def _certified(root, syms, on="2026-06-01"):
    p = Path(root, AF.CONSTITUENT_BASIS)
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(json.dumps({s: on for s in syms}), encoding="utf-8")


def _volume_world(tmp_path, monkeypatch, *, late):
    """Every symbol certified (read whole once already), held through 06-09 on
    the OLD basis; the vendor serves SPL on the late basis when `late`."""
    root, book = _world(tmp_path, "2026-06-09", spl_held=_true_closes())
    _certified(root, list(book))
    if late:
        book = dict(book, SPL=_late_basis(book["SPL"]))
    v = Vendor(book)
    monkeypatch.setattr(AF, "_eodhd", lambda: v)
    res = AF.produce_breadth(root, NOW)
    return root, book, v, res


# -- the constituent-volume store (aux_feeds.produce_breadth) -----------------
def test_plant_volume_store_a_late_event_before_the_overlap_is_a_restatement(tmp_path, monkeypatch):
    """RED on HEAD: the overlap (June) is unchanged by a March event, so HEAD
    appends onto the old basis and keeps a 2% seam at 2026-03-02 that no row
    records. The fix re-reads the head, sees the re-base and holds the vendor's
    whole current history, recording why."""
    root, book, _v, res = _volume_world(tmp_path, monkeypatch, late=True)
    held = _store(root, "SPL")
    assert held == book["SPL"], "the held rows before the late event keep the old basis"
    assert res["restated"] == 1
    rows = [json.loads(x) for x in Path(root, AF.CONSTITUENT_RESTATED).read_text(encoding="utf-8").splitlines()]
    spl = [r for r in rows if r["symbol"] == "SPL"]
    assert spl and spl[-1]["why"] == "head_differs"
    assert spl[-1]["first_differing"] == DAYS[0]


def test_twin_volume_store_no_late_event_extends_and_keeps_every_held_value(tmp_path, monkeypatch):
    """GREEN on HEAD and after: nothing restated, so nothing is re-read whole
    and every held value stands."""
    root, book, _v, res = _volume_world(tmp_path, monkeypatch, late=False)
    assert res["restated"] == 0
    for sym, ser in book.items():
        assert _store(root, sym) == ser, sym


def test_a_certified_symbol_is_asked_over_its_head_and_its_overlap(tmp_path, monkeypatch):
    """The successor of CL-1499's overlap-only pin: a certified symbol costs two
    asks a pass, its head and its overlap, and is never read whole unprompted."""
    _root, _book, v, _res = _volume_world(tmp_path, monkeypatch, late=False)
    asks = sorted(c[1:] for c in v.calls if c[0] == "SPL")
    head = (DAYS[0], (date.fromisoformat(DAYS[0]) + timedelta(days=B.OVERLAP_DAYS)).isoformat())
    over = ((date(2026, 6, 9) - timedelta(days=B.OVERLAP_DAYS)).isoformat(), NOW.date().isoformat())
    assert asks == sorted([head, over])


def test_plant_volume_store_a_late_split_rebases_volume_too(tmp_path, monkeypatch):
    """RED on HEAD: a late SPLIT before the overlap re-bases past volume as well
    (EODHD: historical volume is in post-split share units). Held rows before it
    keep the old volume; the fix replaces them."""
    root, book = _world(tmp_path, "2026-06-09", spl_held=_true_closes())
    _certified(root, list(book))
    v = Vendor(book, vol_factor={"SPL": lambda d: 2.0 if d < LATE else 1.0})
    monkeypatch.setattr(AF, "_eodhd", lambda: v)
    AF.produce_breadth(root, NOW)
    vols = _store_volume(root, "SPL")
    assert vols[DAYS[0]] == 2.0 * 1000.0, "the held volume before the late split keeps the old basis"


# -- the point-in-time store (breadth_pit_feed.refresh_name) ------------------
def _pit(tmp_path, held, served):
    root = str(tmp_path)
    live = B.live_dir(root)
    os.makedirs(live, exist_ok=True)
    Path(live, "SPL.json").write_text(json.dumps(held), encoding="utf-8")
    v = Vendor({"SPL": served})
    out = B.refresh_name(root, "SPL", NOW.date(), v, run_on="2026-06-20")
    with open(os.path.join(live, "SPL.json"), encoding="utf-8") as fh:
        return out, json.load(fh), v


def test_plant_pit_a_late_event_before_the_overlap_is_a_restatement(tmp_path):
    """RED on HEAD: HEAD answers "extended" and keeps the seam at 2026-03-02."""
    true = _true_closes()
    held = {d: x for d, x in true.items() if d <= "2026-06-09"}
    out, now_held, _v = _pit(tmp_path, held, _late_basis(true))
    assert out == "restated"
    assert now_held == _late_basis(true)
    rows = [json.loads(x) for x in Path(B.live_dir(str(tmp_path)), B.VINTAGES).read_text(encoding="utf-8").splitlines()] \
        if Path(B.live_dir(str(tmp_path)), B.VINTAGES).exists() else \
        [json.loads(x) for x in Path(str(tmp_path), "data", "aux", "breadth_pit", B.VINTAGES).read_text(encoding="utf-8").splitlines()]
    assert rows[-1]["ticker"] == "SPL" and rows[-1]["first_differing"] == DAYS[0]


def test_twin_pit_no_late_event_extends_and_keeps_every_held_value(tmp_path):
    true = _true_closes()
    held = {d: x for d, x in true.items() if d <= "2026-06-09"}
    out, now_held, _v = _pit(tmp_path, held, true)
    assert out == "extended"
    assert now_held == true


def test_pit_a_held_name_is_asked_over_its_head_and_its_overlap(tmp_path):
    true = _true_closes()
    held = {d: x for d, x in true.items() if d <= "2026-06-09"}
    _out, _held, v = _pit(tmp_path, held, true)
    head = (DAYS[0], (date.fromisoformat(DAYS[0]) + timedelta(days=B.OVERLAP_DAYS)).isoformat())
    over = ((date(2026, 6, 9) - timedelta(days=B.OVERLAP_DAYS)).isoformat(), NOW.date().isoformat())
    assert sorted(c[1:] for c in v.calls) == sorted([head, over])
