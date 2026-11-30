"""R-CL978-1 step 1: each option for the forward expectation's walk-forward test, measured on the live
judged rows (read only). Session A6, 2026-11-30.

    py -3.14 research/measure_rcl978_1_options.py [--live C:/dev/AdaptiveApex/Adaptive_Apex_OneClick_Prod]

Options:
  (d) as shipped: wf = dev (five tests, EB_HC v as gated);
  (b) four tests: wf dropped (v re-weighted to four tests: c_dev = (1 + n_dev/n)/4);
  (c) wf := the row's recorded walk-forward PLUS holdout reading (sample_reading.sharpe_per_bar,
      annualised by sqrt(bars_per_year)), convention-converted like the others, v as gated;
  (a) wf := a walk-forward-ONLY Sharpe: not recorded on any row, so not computable; counted only.
Prints, per option: cells, the prior (m, tau2), eb_hc median and quartiles, and against (d): how many
cells move by more than 0.1 annual Sharpe, how many change sign, and the rank correlation.
"""
from __future__ import annotations

import argparse
import math
import statistics
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO))
from adaptive_apex.research import forward_expectation as FE  # noqa: E402


def wf_reading(row):
    sr = row.get("sample_reading") or {}
    if sr.get("reading") != "walk_forward_refit_plus_holdout":
        return None, None, None
    spb = FE._num(sr.get("sharpe_per_bar"))
    return spb, sr.get("oos_bars"), sr.get("holdout_bars")


def option_parts(f, opt, wf_ann=None):
    g = f.gap
    full = (f.n_dev * f.dev + f.n_ho * f.holdout) / (f.n_dev + f.n_ho)
    p = {"dev": f.dev - g, "holdout": f.holdout - g, "replay": f.replay, "full_history": full - g}
    if opt == "d":
        p["walk_forward"] = f.dev - g
    elif opt == "c":
        p["walk_forward"] = wf_ann - g
    return p


def option_v(f, opt):
    n = f.n_dev + f.n_ho
    k = 4 if opt == "b" else 5
    dev_w = (1.0 if opt in ("b", "c") else 2.0) + f.n_dev / n
    ho_w = (1.0 if opt == "b" else 2.0) + f.n_ho / n
    # (c): the walk-forward+holdout reading carries the holdout noise once more, its fold bars
    # sit inside dev; carried as the gate's noise model with dev's double count moved to the holdout
    if opt == "c":
        ho_w = 3.0 + f.n_ho / n
    c_dev, c_ho = dev_w / k, ho_w / k
    return c_dev ** 2 * (f.bars_per_year / f.n_dev) + c_ho ** 2 * (f.bars_per_year / f.n_ho) + FE.REPLAY_NOISE_VAR


def rank(xs):
    o = sorted(range(len(xs)), key=lambda i: xs[i])
    r = [0] * len(xs)
    for k, i in enumerate(o):
        r[i] = k
    return r


def spearman(a, b):
    ra, rb = rank(a), rank(b)
    n = len(a)
    return 1 - 6 * sum((x - y) ** 2 for x, y in zip(ra, rb)) / (n * (n * n - 1))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--live", default=r"C:/dev/AdaptiveApex/Adaptive_Apex_OneClick_Prod")
    a = ap.parse_args()
    rows = FE.judged_rows(a.live)
    print(f"judged rows {len(rows)}")
    first = {}
    for r in rows:
        sid = r.get("strategy_id")
        if sid and sid not in first:
            f, st, _ = FE.figures(r)
            if f is not None:
                first[sid] = (r, f)
    with_wf = {s: (r, f) for s, (r, f) in first.items() if wf_reading(r)[0] is not None}
    oos0 = sum(1 for r, f in with_wf.values() if not wf_reading(r)[1])
    any_reading = sum(1 for r in rows if wf_reading(r)[0] is not None)
    print(f"cells (earliest measured row per strategy) {len(first)}; of them carrying the walk-forward+holdout "
          f"reading {len(with_wf)} ({oos0} with oos_bars 0, i.e. holdout only); rows with the reading at all {any_reading}")
    print("(a) a walk-forward-ONLY Sharpe: recorded on 0 rows (sample_reading carries only the concatenation)")
    for label, cells in (("all cells", first), ("cells with the reading", with_wf)):
        if len(cells) < 2:
            print(label, "too few cells"); continue
        res = {}
        for opt in ("d", "b", "c"):
            if opt == "c" and label == "all cells":
                continue
            hs, vs = [], []
            for s, (r, f) in cells.items():
                wf_ann = None
                if opt == "c":
                    spb = wf_reading(r)[0]
                    wf_ann = spb * math.sqrt(f.bars_per_year)
                p = option_parts(f, opt, wf_ann)
                hs.append(sum(p.values()) / len(p)); vs.append(option_v(f, opt))
            m = sum(hs) / len(hs)
            var = sum((x - m) ** 2 for x in hs) / len(hs)
            tau2 = max(var - sum(vs) / len(vs), 1e-9)
            eb = [m + tau2 / (tau2 + v) * (h - m) for h, v in zip(hs, vs)]
            res[opt] = eb
            q = statistics.quantiles(eb, n=4)
            print(f"  [{label}] ({opt}) n {len(eb)} m {m:.3f} tau2 {tau2:.4f} eb_hc median {statistics.median(eb):.3f} "
                  f"IQR [{q[0]:.3f}, {q[2]:.3f}] positive {sum(x > 0 for x in eb)}")
        for opt in [o for o in ("b", "c") if o in res]:
            d, o = res["d"], res[opt]
            moved = sum(abs(x - y) > 0.1 for x, y in zip(d, o))
            flips = sum((x > 0) != (y > 0) for x, y in zip(d, o))
            print(f"  [{label}] ({opt}) vs (d): |diff| > 0.1 on {moved} of {len(d)}; sign flips {flips}; "
                  f"Spearman {spearman(d, o):.3f}; median diff {statistics.median(y - x for x, y in zip(d, o)):.3f}")


if __name__ == "__main__":
    main()
