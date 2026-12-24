"""F357 / CL-1503 step 1 O1 fixture (A15, 2026-12-24): a hold leg (its return IS its instrument's return) whose
comparator series freezes after 2026-11-19, through the shipped leg_comparator_returns and book_series."""
import os, sys
sys.path.insert(0, os.getcwd())
from adaptive_apex.health import s42_instruments as S
dates = [f"2026-11-{d:02d}" for d in range(16, 28)]
px = {d: 100.0 * (1.004 ** i) for i, d in enumerate(dates)}
frozen = {d: p for d, p in px.items() if d <= "2026-11-19"}
leg = [(d, px[d] / px[p] - 1.0) for p, d in zip(dates, dates[1:])]
for name, series in (("live comparator", px), ("frozen comparator", frozen)):
    comp = S.leg_comparator_returns(dates, [series])
    ser = S.book_series({"L": leg}, {"L": comp}, start_after="2026-11-01")
    ex = [b - c for _, b, c in ser]
    print(f"{name}: {len(ser)} book dates, zero comparator returns on {sum(1 for _, _, c in ser if c == 0.0)}, "
          f"mean excess {sum(ex) / len(ex):+.6f}, gaps {S.book_gaps({'L': leg}, {'L': comp}, start_after='2026-11-01')}")
