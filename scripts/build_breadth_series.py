"""Compute NYSE-style breadth from the PIT constituent roster.

**THE GAP, NAMED BEFORE THE BUILD (R3).** S012 (Arms Index / TRIN) needs four
numbers per day — advancing issues, declining issues, advancing volume,
declining volume — and no series in the estate supplies any of them. It was
labelled "PIT volume", which read as a purchase; EODHD's EOD endpoint serves
volume on the plan already held, so it was a fetch.

**What Apex does in its absence:** S012 is unrunnable, and so is every other
strategy that conditions on market internals rather than on one price.

    TRIN = (advancing issues / declining issues)
         / (advancing volume / declining volume)

WHAT THIS DOES THAT NO CHECK REQUIRES
======================================
**IT USES THE POINT-IN-TIME ROSTER, INCLUDING THE DEAD.** The 806 cached
tickers are a survivorship-free reconstruction: companies that LEFT the index
are in it. Breadth computed from today's 500 members would count only the
survivors, and the days that matter most for a panic indicator are exactly the
days when the eventual losers were falling hardest. That is the same
survivorship defect `index_membership` was built to remove, and it would
re-enter here through the back door.

**IT REFUSES A THIN DAY.** A breadth reading from 30 names is not a breadth
reading. Days with fewer than `MIN_NAMES` are omitted rather than published
with a wide error nobody can see.

**IT STATES ITS OWN SUBSTITUTION.** TRIN is defined on the full NYSE — roughly
2,800 listed issues. This is roughly 500 large caps. Directionally the same
measure; not the same number. That travels on the output and on S012's record
rather than being treated as equivalent.

DETERMINISM
===========
No clock, no randomness. Reads two files, writes one.
"""
from __future__ import annotations

import csv
import json
import math
import pathlib
import sys

REPO = pathlib.Path(__file__).resolve().parent.parent
sys.stdout.reconfigure(encoding="utf-8", errors="replace")

VOLUME = REPO / "artifacts" / "constituent_volume_raw.csv"
OUT = REPO / "artifacts" / "breadth_series_raw.csv"

#: Below this, a day's reading is an artefact of who reported, not breadth.
#: R1 — BASIS: chosen a priori. 100 is a fifth of the index; a ratio over
#: fewer names swings on individual constituents.
MIN_NAMES = 100


def main(volume=None, out=None, keep=None) -> int:
    """`volume` and `out` default to the frozen artifacts paths, so a bare run
    is exactly what it was. F14 / CL-10: `data_vendors/aux_feeds.py` passes
    the LIVE paths under data/aux, so the daily producer never rewrites the
    append-only artifacts originals.

    F47 / CL-1480: `keep(symbol, rows)` returns the rows to read, each row
    (date, adjusted close, volume) ascending; the producer passes the CL-1442
    break door (`aux_feeds.breadth_door`). None reads every row, as before,
    so this script stays stdlib-only."""
    for _stream in (sys.stdout, sys.stderr):   # UTF-8 on a pipe (CL-981); stdlib-only script
        if hasattr(_stream, "reconfigure"):
            _stream.reconfigure(encoding='utf-8', errors='backslashreplace')
    VOLUME_ = pathlib.Path(volume) if volume else VOLUME
    OUT_ = pathlib.Path(out) if out else OUT
    if not VOLUME_.exists():
        print(f"{VOLUME_} absent — run scripts/fetch_constituent_volume.py")
        return 1

    # symbol -> {date: (volume, close)}
    series: dict = {}
    with VOLUME_.open(encoding="utf-8") as fh:
        r = csv.reader(fh)
        next(r)
        for sym, d, vol, px in r:
            try:
                series.setdefault(sym, {})[d] = (float(vol), float(px))
            except ValueError:
                continue
    print(f"  {len(series)} tickers loaded")

    if keep is not None:
        for sym in list(series):
            rows = keep(sym, [(d, px, vol) for d, (vol, px) in sorted(series[sym].items())])
            series[sym] = {d: (vol, px) for d, px, vol in rows}

    # Per ticker, the previous TRADING day's close — never a calendar shift.
    dates_by = {s: sorted(v) for s, v in series.items()}
    daily: dict = {}
    for sym, ds in dates_by.items():
        for j in range(1, len(ds)):
            d, prev = ds[j], ds[j - 1]
            vol, px = series[sym][d]
            _, ppx = series[sym][prev]
            if ppx <= 0 or vol <= 0:
                continue
            b = daily.setdefault(d, {"adv": 0, "dec": 0, "advol": 0.0,
                                     "decvol": 0.0, "n": 0})
            b["n"] += 1
            if px > ppx:
                b["adv"] += 1
                b["advol"] += vol
            elif px < ppx:
                b["dec"] += 1
                b["decvol"] += vol
            # Unchanged closes count toward `n` and toward neither leg, which
            # is how the Arms Index is defined.

    rows, thin = [], 0
    for d in sorted(daily):
        b = daily[d]
        if b["n"] < MIN_NAMES:
            thin += 1
            continue
        if not (b["dec"] and b["decvol"] and b["adv"] and b["advol"]):
            # A day with no decliners at all makes the ratio undefined, not
            # infinite. Omitted rather than clipped to a large number that a
            # threshold rule would then read as a signal.
            continue
        ad_ratio = b["adv"] / b["dec"]
        vol_ratio = b["advol"] / b["decvol"]
        trin = ad_ratio / vol_ratio
        # **PCT_ADVANCING IS NORMALISED; RAW COUNTS ARE NOT.** The roster
        # size changes over the sample, so a raw advancing count of 300
        # means different things in different years. A thrust rule reading
        # the raw count would be reading roster size as signal.
        pct_adv = b["adv"] / b["n"]
        rows.append((d, round(trin, 6), b["adv"], b["dec"], b["n"],
                     round(math.log(trin), 6), round(pct_adv, 6),
                     round(ad_ratio, 6)))

    OUT_.parent.mkdir(parents=True, exist_ok=True)
    with OUT_.open("w", newline="", encoding="utf-8") as fh:
        w = csv.writer(fh)
        w.writerow(["", "trin", "advancing", "declining", "names",
                    "log_trin", "pct_advancing", "ad_ratio"])
        w.writerows(rows)

    tv = sorted(r[1] for r in rows)
    print(f"  {len(rows)} days -> {OUT_}")
    print(f"  {thin} days omitted as thin (< {MIN_NAMES} names reporting)")
    print(f"  span {rows[0][0]} -> {rows[-1][0]}")
    print(f"  TRIN  median {tv[len(tv)//2]:.3f}  "
          f"p05 {tv[int(len(tv)*0.05)]:.3f}  p95 {tv[int(len(tv)*0.95)]:.3f}")
    print()
    print("  **SUBSTITUTION STATED.** TRIN is defined on the full NYSE, "
          "roughly 2,800\n  listed issues. This is roughly 500 large caps — "
          "the same measure,\n  computed on a different population, and not "
          "the same number.")
    print("  Built from the SURVIVORSHIP-FREE roster: companies that left the "
          "index\n  are included, which is what makes a panic reading honest.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
