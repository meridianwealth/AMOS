"""CL-1393 step 1c: what the repeated rows do to the close-to-close returns a fit
reads, per affected series: the zero returns the identical repeats inject, the
returns the 13 conflicting pairs alter, and the change in return std when the
identical repeats are collapsed and both rows of a conflicting pair are dropped
(fx_candle's conflicting-minute rule, addendum 797). Read-only.
Usage: py -3.14 research/R-CL1393-gate/measure_return_effect.py <cache_dir>
"""
import csv, math, pathlib, statistics, sys
cache = pathlib.Path(sys.argv[1])
def collapse(rows):
    out, i = [], 0
    while i < len(rows):
        j = i
        while j + 1 < len(rows) and rows[j + 1][0] == rows[i][0]:
            j += 1
        vals = {r[1] for r in rows[i:j + 1]}
        if len(vals) == 1:
            out.append(rows[i])
        i = j + 1
    return out
def rets(rows):
    v = [float(r[1]) for r in rows]
    return [math.log(v[k] / v[k - 1]) for k in range(1, len(v)) if v[k - 1] > 0 and v[k] > 0]
worst = []
tot_zero = tot_rows = 0
for suf in ("1h", "15m"):
    for p in sorted(cache.glob(f"*_{suf}.csv")):
        rows = [r for r in csv.reader(open(p, encoding="utf-8", newline="")) if r][1:]
        if not any(rows[i][0] == rows[i - 1][0] for i in range(1, len(rows))):
            continue
        a, b = rets(rows), rets(collapse(rows))
        injected = len(a) - len(b)
        sa, sb = statistics.pstdev(a), statistics.pstdev(b)
        tot_zero += injected; tot_rows += len(a)
        if sb == 0:
            print("  flat series (std 0 after collapse):", p.name, len(a), injected); continue
        worst.append((abs(sa / sb - 1), p.name, len(a), injected, sa, sb))
worst.sort(reverse=True)
print("series", len(worst), "returns", tot_rows, "returns removed by the collapse", tot_zero,
      f"({tot_zero / tot_rows:.5%})")
print("largest relative change in return std (series, returns, removed, std before, std after):")
for w in worst[:8]:
    print(f"  {w[1]:28s} n={w[2]:7d} removed={w[3]:3d} std {w[4]:.6f} -> {w[5]:.6f}  ({w[0]:.4%})")
print("median relative change", f"{statistics.median(w[0] for w in worst):.5%}")
