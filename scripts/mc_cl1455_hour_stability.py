r"""R-CL1455-1 step-4 gate: is the hour direction E2-3's amendment would fix stable on our Kraken record?

    py -3.14 scripts/mc_cl1455_hour_stability.py --live <live tree root> [--b 2000] [--out DIR]

Pre-registered in `research/R-CL1455-1-e2-3-oracle-direction-four-steps.md` section 4a (71c5c102), committed before
this file. Reads, never writes, `<live>/data/health/kraken_kappa_samples.jsonl`, BTC-USD rows with `ts` before CUTOFF.
A cell is one (UTC hour, day) with >= MIN_ROWS rows, valued at that day's p90 of |first_fill_vs_touch_bps|.
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
import sys
from collections import defaultdict
from pathlib import Path

import numpy as np

REPO = Path(__file__).resolve().parents[1]
if str(REPO) not in sys.path:
    sys.path.insert(0, str(REPO))

from adaptive_apex.governance.gate_report import write_record  # noqa: E402

R24 = {
    "red": ["H-RED: cell values permuted across each day's hours (no hourly shape); share with 14 > 11 must lie in "
            "[0.2, 0.8]"],
    "green": ["H-GREEN: every cell set to L_day * m(h) * lognormal(0, 0.5), m(14) = 4, m(11) = 1, else 2, on the same "
              "cell layout; share with 14 > 11 >= 0.95"],
    "same_path": "plant, twin and REAL share the same cells, days, bootstrap and hour statistic; only the values differ",
    "seeds": {"fixed": [1455], "fresh": [2026121401]},
}
OUT = REPO / "artifacts" / "mc_cl1455_hour_stability"
CUTOFF = dt.datetime(2026, 12, 14, 21, 0, 0, tzinfo=dt.timezone.utc).timestamp()
MIN_ROWS = 30
MIN_CELLS = 5
WIDE, NARROW = 14, 11


def load_cells(live: Path) -> dict:
    """{(hour, day): p90} for cells with >= MIN_ROWS rows, rows before CUTOFF."""
    raw = defaultdict(list)
    with (live / "data" / "health" / "kraken_kappa_samples.jsonl").open(encoding="utf-8") as fh:
        for line in fh:
            try:
                d = json.loads(line)
            except json.JSONDecodeError:
                continue
            v, ts = d.get("first_fill_vs_touch_bps"), d.get("ts")
            if d.get("pair") != "BTC-USD" or v is None or ts is None or float(ts) >= CUTOFF:
                continue
            t = dt.datetime.fromtimestamp(float(ts), tz=dt.timezone.utc)
            raw[(t.hour, t.date().isoformat())].append(abs(float(v)))
    cells = {}
    for k, xs in raw.items():
        if len(xs) >= MIN_ROWS:
            xs = sorted(xs)
            cells[k] = xs[min(len(xs) - 1, int(0.9 * len(xs)))]
    return cells


def by_day(cells: dict) -> dict:
    days = defaultdict(dict)
    for (h, day), v in cells.items():
        days[day][h] = v
    return dict(sorted(days.items()))


def usable_hours(days: dict) -> list:
    n = defaultdict(int)
    for hv in days.values():
        for h in hv:
            n[h] += 1
    return sorted(h for h, c in n.items() if c >= MIN_CELLS)


def hour_stat(days: list, hours: list) -> dict:
    """Median cell value per usable hour over the given (possibly repeated) day dicts."""
    acc = defaultdict(list)
    for hv in days:
        for h, v in hv.items():
            if h in hours:
                acc[h].append(v)
    return {h: float(np.median(acc[h])) for h in hours if acc[h]}


def boot(days: dict, hours: list, rng, b: int) -> dict:
    keys = list(days)
    dir_hits, pair_hits, n = 0, 0, 0
    full = hour_stat(list(days.values()), hours)
    full_pair = (max(full, key=full.get), min(full, key=full.get))
    for _ in range(b):
        pick = rng.integers(0, len(keys), size=len(keys))
        st = hour_stat([days[keys[i]] for i in pick], hours)
        if WIDE not in st or NARROW not in st:
            continue
        n += 1
        dir_hits += st[WIDE] > st[NARROW]
        pair_hits += (max(st, key=st.get), min(st, key=st.get)) == (WIDE, NARROW)
    return {"resamples_scored": n, "share_wide_gt_narrow": round(dir_hits / n, 4) if n else None,
            "share_pair_is_14_11": round(pair_hits / n, 4) if n else None,
            "full_widest": full_pair[0], "full_narrowest": full_pair[1],
            "full_stat": {str(h): round(v, 4) for h, v in sorted(full.items())}}


def run(seed: int, cells: dict, b: int) -> dict:
    rng = np.random.default_rng(seed)
    days = by_day(cells)
    hours = usable_hours(days)
    real = boot(days, hours, rng, b)
    keys = list(days)
    half = len(keys) // 2
    split = {}
    for name, ks in (("early", keys[:half]), ("late", keys[half:])):
        st = hour_stat([days[k] for k in ks], hours)
        split[name] = {"days": len(ks), "widest": max(st, key=st.get), "narrowest": min(st, key=st.get),
                       "wide_gt_narrow": (st.get(WIDE, float("nan")) > st.get(NARROW, float("nan")))
                       if WIDE in st and NARROW in st else None}
    shuffled = {}
    for k, hv in days.items():
        hs = list(hv)
        vals = rng.permutation([hv[h] for h in hs])
        shuffled[k] = {h: float(v) for h, v in zip(hs, vals)}
    red = boot(shuffled, hours, rng, b)
    planted = {}
    for k, hv in days.items():
        level = float(np.median(list(hv.values())))
        planted[k] = {h: level * {WIDE: 4.0, NARROW: 1.0}.get(h, 2.0) * float(rng.lognormal(0.0, 0.5)) for h in hv}
    green = boot(planted, hours, rng, b)
    crit = {"H-RED": red["share_wide_gt_narrow"] is not None and 0.2 <= red["share_wide_gt_narrow"] <= 0.8,
            "H-GREEN": (green["share_wide_gt_narrow"] or 0.0) >= 0.95}
    return {"usable_hours": hours, "days": len(keys), "cells": len(cells), "real": real, "split": split,
            "shuffled": red, "planted": green, "criteria": crit,
            "predictions": {"S-DIR >= 0.95": (real["share_wide_gt_narrow"] or 0.0) >= 0.95,
                            "S-PAIR < 0.5": (real["share_pair_is_14_11"] or 0.0) < 0.5,
                            "halves agree on direction": (split["early"]["wide_gt_narrow"] is True
                                                          and split["late"]["wide_gt_narrow"] is True),
                            "halves agree on widest": split["early"]["widest"] == split["late"]["widest"]}}


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--live", required=True)
    ap.add_argument("--b", type=int, default=2000)
    ap.add_argument("--out", default=str(OUT))
    a = ap.parse_args(argv)
    cells = load_cells(Path(a.live))
    seeds = R24["seeds"]["fixed"] + R24["seeds"]["fresh"]
    res = {s: run(s, cells, a.b) for s in seeds}
    again = run(R24["seeds"]["fixed"][0], cells, a.b)
    reproduces = json.dumps(again, sort_keys=True) == json.dumps(res[R24["seeds"]["fixed"][0]], sort_keys=True)
    ok = reproduces and all(all(res[s]["criteria"].values()) for s in seeds)
    report = {"R24": R24, "b": a.b, "cutoff": "2026-12-14T21:00:00Z", "reproduces": reproduces,
              "exit": 0 if ok else 1, "runs": {str(s): res[s] for s in seeds}}
    text = json.dumps(report, indent=1, sort_keys=True) + "\n"
    write_record(text, Path(a.out) / ("run_" + "_".join(str(s) for s in seeds) + ".json"))
    print(text)
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
