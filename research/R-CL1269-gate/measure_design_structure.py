"""F62 / CL-1269, addendum 1717 question 2, step 1: each candidate holdout
design, laid over OUR series, measured for what needs no simulation.

Read-only, session A3, 2026-12-11. For every (instrument, bar size) with a
reservation in `data/trials/holdout_reservations.jsonl`, today's series is
rebuilt as the creation loop builds `dated` (see measure_split_reliability.py),
and each design's holdout is laid over it:

  D1  last 25% (ARCH-06 s46.9 as built)
  D2  a 25% block whose END sits one year before the series end, shifted
      four weeks later (Hussain's example, read at block size 25%)
  D2s the seasonal WINDOW itself: 13 weeks from (end - 365 d + 21 d)
  D3  five disjoint 5% blocks centred at 10/30/50/70/90% of the span
  D4  purged 5-fold CV (every bar out-of-fold once; 1% embargo)
  D5  walk-forward over the last 25% in five 5% steps (D1's bars, refit per step)

Per design it reports:
  H        holdout bars (D4: all bars; per-fold N/5)
  H/MinTRL holdout over Bailey & Lopez de Prado eq. 13 MinTRL at an annual
           Sharpe of 1.0 (holdout_discipline.mintrl_at_target, the estate's
           own target, R-CL774-1 (d)), moments from the series' own returns
  AFTER    share of development bars dated AFTER the holdout's first bar
           (the look-ahead exposure: training on the holdout's future)
  TV       total-variation distance between the holdout's causal regime-label
           mix (regime_estimator.filtered_labels) and the whole series'
  MISSING  regime labels present in the series and absent from the holdout
  AGE      median age of holdout bars at the series end, in days

Usage: py -3.14 research/R-CL1269-gate/measure_design_structure.py <live repo root> <out.jsonl>
"""
from __future__ import annotations

import collections
import datetime as dt
import json
import math
import pathlib
import statistics
import sys

HERE = pathlib.Path(__file__).resolve()
sys.path.insert(0, str(HERE.parents[2]))
sys.path.insert(0, str(HERE.parent))

from measure_split_reliability import WARMUP, _read_csv, _truncate  # noqa: E402


def _blocks(n, end_dates):
    """index ranges [a, b) per design; end_dates = list of date strings."""
    d = {}
    d["D1"] = [(int(n * 0.75), n)]
    last = dt.date.fromisoformat(end_dates[-1][:10])
    tgt = (last - dt.timedelta(days=365) + dt.timedelta(days=28)).isoformat()
    e = next((i for i, x in enumerate(end_dates) if x[:10] > tgt), None)
    if e is not None and e - int(n * 0.25) >= 0:
        d["D2"] = [(e - int(n * 0.25), e)]
    s0 = (last - dt.timedelta(days=365) + dt.timedelta(days=21)).isoformat()
    s1 = (last - dt.timedelta(days=365) + dt.timedelta(days=21 + 91)).isoformat()
    a = next((i for i, x in enumerate(end_dates) if x[:10] >= s0), None)
    b = next((i for i, x in enumerate(end_dates) if x[:10] >= s1), None)
    if a is not None and b is not None and b > a and a > 0:
        d["D2s"] = [(a, b)]
    w = int(n * 0.05)
    d["D3"] = [(int(n * c) - w // 2, int(n * c) - w // 2 + w) for c in (0.1, 0.3, 0.5, 0.7, 0.9)]
    d["D5"] = [(int(n * 0.75), n)]
    return d


def main(root, out):
    root = pathlib.Path(root)
    from adaptive_apex.data_vendors import market_data as md
    from adaptive_apex.series import trusted_series as tsx
    from adaptive_apex.series import clock_bars as cb
    from adaptive_apex.runtime.regime_estimator import filtered_labels
    from adaptive_apex.research.holdout_discipline import mintrl_at_target
    cache = root / "data" / "cache"
    md.CACHE = cache
    trunc = _truncate(root)
    keys = sorted({(json.loads(l)["instrument"], json.loads(l)["bar_size"])
                   for l in open(root / "data/trials/holdout_reservations.jsonl", encoding="utf-8") if l.strip()})
    with open(out, "w", encoding="utf-8") as fo:
        for sym, iv in keys:
            row = {"instrument": sym, "bar_size": iv}
            try:
                p = md.cache_path(sym, iv)
                if not p.exists():
                    row["state"] = "NO_FILE"
                    fo.write(json.dumps(row) + "\n")
                    continue
                s = _read_csv(p)
                if iv in ("4h", "8h"):
                    s = cb.cut_for(sym, s, span_minutes=60 * int(iv[0]), step_minutes=60)
                s = list(tsx.trusted_reading(s, sym, iv, cache_dir=cache).kept)
                if sym in trunc:
                    s = [(d, v) for d, v in s if d >= trunc[sym]]
                lab = filtered_labels([{"ts": d, "close": v} for d, v in s])
                idx = [i for i in range(WARMUP, len(s)) if s[i][0] in lab]
                dates = [s[i][0] for i in idx]
                rets = [math.log(s[i][1] / s[i - 1][1]) if s[i - 1][1] > 0 and s[i][1] > 0 else 0.0 for i in idx]
                labs = [str(lab[s[i][0]]) for i in idx]
                n = len(dates)
                d0 = dt.date.fromisoformat(dates[0][:10])
                d1 = dt.date.fromisoformat(dates[-1][:10])
                yrs = max((d1 - d0).days / 365.25, 1e-9)
                bpy = n / yrs
                mu = statistics.fmean(rets)
                sd = statistics.pstdev(rets) or 1e-12
                sk = statistics.fmean([((x - mu) / sd) ** 3 for x in rets])
                ku = statistics.fmean([((x - mu) / sd) ** 4 for x in rets])
                mt = mintrl_at_target(bpy, sk, ku)
                row.update(state="OK", n=n, years=round(yrs, 2), bars_per_year=round(bpy, 1),
                           skew=round(sk, 3), kurt=round(ku, 2), mintrl=round(mt, 1) if mt else None)
                full = collections.Counter(labs)
                designs = {}
                for name, bl in _blocks(n, dates).items():
                    hold = set()
                    for a, b in bl:
                        hold.update(range(max(0, a), min(n, b)))
                    if not hold:
                        continue
                    h0 = min(hold)
                    dev = [i for i in range(n) if i not in hold]
                    after = sum(1 for i in dev if i > h0) / max(1, len(dev))
                    hc = collections.Counter(labs[i] for i in hold)
                    tv = 0.5 * sum(abs(hc[k] / len(hold) - full[k] / n) for k in full)
                    age = statistics.median((d1 - dt.date.fromisoformat(dates[i][:10])).days for i in hold)
                    designs[name] = {"H": len(hold), "H_over_mintrl": round(len(hold) / mt, 3) if mt else None,
                                     "after": round(after, 4), "tv": round(tv, 4),
                                     "missing": sorted(k for k in full if hc[k] == 0), "age_days": age}
                fold = n // 5
                designs["D4"] = {"H": n, "fold": fold, "H_over_mintrl": round(n / mt, 3) if mt else None,
                                 "after": 0.5,  # mean over 5 folds of (4-j)/4
                                 "tv": 0.0, "missing": [], "age_days": statistics.median(
                                     (d1 - dt.date.fromisoformat(x[:10])).days for x in dates)}
                row["designs"] = designs
            except Exception as exc:  # noqa: BLE001
                row["state"] = f"ERROR {type(exc).__name__}: {str(exc)[:160]}"
            fo.write(json.dumps(row) + "\n")


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
