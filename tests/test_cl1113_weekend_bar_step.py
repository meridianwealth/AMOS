"""F14 / CL-1113: the forward stage (T0 and T1, through `forward_series.consumable`) must not consume a
daily bar dated on a day its venue's session calendar says never traded.

The vendor stamps FX daily bars on Saturdays and Sundays (CL-966: 117 since 2025 on EURUSD alone); the
paper step loop stepped them as trading bars (audit V-112: 10 Saturday-dated leg-bars in
`data/tester/t1_state.jsonl`). `series_clock`'s ruled rule for a CLOSE on a weekday calendar's weekend
is DROP (a close-to-close return across the gap still carries the move).

PLANTS (red on HEAD): a Saturday- or Sunday-dated FX bar is in the consumable series, and the paper
step books a bar on it. TWINS (green on HEAD and build): a crypto series keeps its weekend bars; a
weekday-only equity series comes back unchanged; a symbol with no registered venue is untouched.
"""
from __future__ import annotations

import datetime as dt

from adaptive_apex.testing import forward_series as fs
from adaptive_apex.testing import t1_paper as tp


def _series(start: str, n: int, *, weekends: bool):
    d0 = dt.date.fromisoformat(start)
    out, px = [], 1.0
    for k in range(n):
        d = d0 + dt.timedelta(days=k)
        if not weekends and d.weekday() >= 5:
            continue
        px *= 1.001 if k % 3 else 0.999
        out.append((d.isoformat(), round(px, 6)))
    return out


def _weekend(dates):
    return [d for d in dates if dt.date.fromisoformat(d).weekday() >= 5]


def test_plant_a_weekend_fx_bar_is_not_consumable(tmp_path):
    s = _series("2026-10-01", 40, weekends=True)
    got = fs.consumable(s, "MXNZAR.FOREX", "1d", cache_dir=tmp_path)
    assert _weekend([d for d, _ in got.kept]) == []


def test_plant_the_record_names_the_dropped_weekend_bars(tmp_path):
    s = _series("2026-10-01", 40, weekends=True)
    got = fs.consumable(s, "MXNZAR.FOREX", "1d", cache_dir=tmp_path)
    rec = got.record()
    assert rec.get("off_session_dropped") == len(_weekend([d for d, _ in s])), rec


def test_plant_the_paper_step_books_no_weekend_bar(tmp_path):
    s = _series("2026-10-01", 40, weekends=True)
    kept = fs.consumable(s, "MXNZAR.FOREX", "1d", cache_dir=tmp_path).kept
    r = tp.step_paper(tmp_path / "st.jsonl", tmp_path / "tel.jsonl", strategy_id="X",
                      family="buy_and_hold", instrument="MXNZAR.FOREX", params={},
                      series=kept, cost_side=0.001, start_after="2026-10-02")
    booked = [p[0] for p in (r.get("bar_equity") or [])]
    assert booked and _weekend(booked) == [], booked


def test_twin_crypto_keeps_its_weekend_bars(tmp_path):
    s = _series("2026-10-01", 40, weekends=True)
    got = fs.consumable(s, "BTC-USD.CC", "1d", cache_dir=tmp_path)
    assert [d for d, _ in got.kept] == [d for d, _ in s]


def test_twin_a_weekday_equity_series_is_unchanged(tmp_path):
    s = _series("2026-10-01", 40, weekends=False)
    got = fs.consumable(s, "AAPL.US", "1d", cache_dir=tmp_path)
    assert [d for d, _ in got.kept] == [d for d, _ in s]


def test_twin_an_unregistered_venue_is_untouched(tmp_path):
    s = _series("2026-10-01", 40, weekends=True)
    got = fs.consumable(s, "NESN.SW", "1d", cache_dir=tmp_path)
    assert [d for d, _ in got.kept] == [d for d, _ in s]
