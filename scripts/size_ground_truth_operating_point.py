"""§46.7 SIZING — how many positive predictions does each operating point yield?

**This is sizing, not selection.** §46.7 performs the same computation itself
("a 1e-5 flag rate yields approximately 1,584 positive predictions"). What it
forbids is choosing an operating point AFTER observing precision and recall at
it. No precision or recall is computed here and none may be, until an operating
point is registered.

The detector is S023's Zweig Breadth Thrust: the 10-day EMA of
advances/(advances+declines) rising from below `lower` to above `upper` within
`window` trading days. Registered point: 0.40 / 0.615 / 10 (§28).
"""
import csv, io, sys

PATH = (r"C:\dev\AdaptiveApex\Adaptive_Apex_OneClick_Prod\data\backtests"
        r"\s023\sp500_breadth_daily.csv")

rows = list(csv.DictReader(io.open(PATH, encoding="utf-8")))
ema = [float(r["ratio_ema10"]) for r in rows]
dates = [r["date"] for r in rows]
print(f"bars: {len(ema)}   {dates[0]} .. {dates[-1]}\n")


def thrusts(lower: float, upper: float, window: int) -> list:
    """Each firing: EMA below `lower`, then above `upper` within `window` bars.

    Non-overlapping — once a thrust fires, the search restarts after it, so one
    move is one prediction rather than several.
    """
    out, i, n = [], 0, len(ema)
    while i < n:
        if ema[i] < lower:
            for j in range(i + 1, min(i + 1 + window, n)):
                if ema[j] > upper:
                    out.append(dates[j])
                    i = j
                    break
        i += 1
    return out


print(f"{'lower':>6} {'upper':>7} {'window':>7} {'positives':>10}   reaches 300?")
grid = []
for lower in (0.40, 0.45, 0.50):
    for upper in (0.615, 0.58, 0.55, 0.52, 0.50):
        for window in (10, 15, 20):
            n = len(thrusts(lower, upper, window))
            grid.append((lower, upper, window, n))
            mark = "YES" if n >= 300 else ""
            reg = "   <-- REGISTERED (S023, §28)" if (
                lower == 0.40 and upper == 0.615 and window == 10) else ""
            print(f"{lower:>6.2f} {upper:>7.3f} {window:>7} {n:>10}   "
                  f"{mark}{reg}")

best = max(grid, key=lambda g: g[3])
print(f"\nmost firings in the grid: {best[3]} at "
      f"lower={best[0]} upper={best[1]} window={best[2]}")
print(f"floor required by §46.7: 300")
print("\nNOTE: one instrument (ISUS) over 2,911 bars. No precision or recall is")
print("computed here, and none may be until an operating point is registered.")
