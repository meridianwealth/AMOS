"""R-CL1559-1 step 1 measurement (session A3, 2026-12-23). Read-only on the
live tree's stores. Usage: py -3.14 measure_step1.py <live tree root>

The opening-cross gap a market-on-open order fills at, against the decision
price, over T2's equity roster (the 34 non-crypto names of R-CL1510-1's
roster). Decision price = the bar's close; fill = the next session's open.
Both are put on the ADJUSTED basis (open_t * adj_t / close_t against adj_t-1)
so a split or dividend between the two is not read as a gap.

Windows: W = the last 500 gaps per series; H = the 500 before W.
Per band k: how often a buy limit-on-open at d*(1+k) would MISS (open above),
how often a sell limit-on-open at d*(1-k) would miss (open below), and what a
market-on-open buy pays beyond the band (sum of (g - k)+ in bps per entry)."""
import csv, math, statistics, sys
from pathlib import Path

L = Path(sys.argv[1])
ROSTER = ["ISUS.LSE", "005930.KO", "1308.HK", "AAPL.US", "ADI.US", "AI.PA", "ASML.AS",
          "AVGO.US", "AZO.US", "BHP.AU", "CAH.US", "CAT.US", "COR.US",
          "COST.US", "CTAS.US", "DE.US", "DOL.TO", "DPLM.LSE", "EXPD.US", "FAST.US",
          "GWW.US", "IMO.TO", "LIN.US", "LRCX.US", "MSFT.US", "ORLY.US", "PME.AU",
          "RSG.US", "SCCO.US", "STN.TO", "TIH.TO", "TJX.US", "TT.US", "WM.US"]
N = 500
#: the instruments `order_session.LISTINGS` declares with an opening auction (read 2026-12-23):
#: the only ones a NEXT_OPEN_AUCTION order can be sent for today. The 34 HOLD-* names have no
#: declared listing, so `resolve` REFUSES them before any session is chosen.
DECLARED = ["ISUS.LSE", "SGLN.LSE", "AMD.US", "CHRW.US", "SPY.US"]
BANDS = [0.02, 0.05, 0.10, 0.20, 0.50]


def gaps(sym):
    p = L / "data" / "cache" / (sym.replace(".", "_") + "_ohlcv.csv")
    if not p.exists():
        return None, 0
    rows = []
    with open(p, encoding="utf-8") as fh:
        r = csv.DictReader(fh)
        for row in r:
            try:
                o, c, a = float(row["open"]), float(row["close"]), float(row["adjusted_close"])
            except (ValueError, KeyError, TypeError):
                continue
            if o > 0 and c > 0 and a > 0:
                rows.append((row["date"][:10], o, c, a))
    out, flat = [], 0
    for i in range(1, len(rows)):
        d0, _, c0, a0 = rows[i - 1]
        d1, o1, c1, a1 = rows[i]
        g = (o1 * a1 / c1) / a0 - 1.0
        out.append((d1, g))
        flat += (o1 == c0)
    return out, flat


def tally(name, seq):
    n = len(seq)
    print(f"\n[{name}] gaps {n}")
    ab = sorted(abs(g) for _, g in seq)
    print(f"  |gap| median {statistics.median(ab)*100:.2f}%  p99 {ab[int(0.99*(n-1))]*100:.2f}%  "
          f"p99.9 {ab[int(0.999*(n-1))]*100:.2f}%  max {ab[-1]*100:.2f}%")
    for k in BANDS:
        up = sum(1 for _, g in seq if g > k)
        dn = sum(1 for _, g in seq if g < -k)
        excess = sum(max(0.0, g - k) for _, g in seq) / n * 1e4
        print(f"  k={k:>4.0%}: buy-LOO misses {up:5d} ({up/n:.3%})  sell-LOO misses {dn:5d} "
              f"({dn/n:.3%})  MOO buy pays beyond k {excess:.3f} bp/entry")


def main():
    W, H, missing, flats, per = [], [], [], {}, {}
    for s in ROSTER:
        seq, flat = gaps(s)
        if not seq or len(seq) < N:
            missing.append(s)
            continue
        w = seq[-N:]
        h = seq[-2 * N:-N] if len(seq) >= 2 * N else []
        W += [(s, d, g) for d, g in w]
        H += [(s, d, g) for d, g in h]
        flats[s] = round(sum(1 for d, g in w if g == 0.0) / len(w), 3)
        per[s] = (w[-1][0], max(abs(g) for _, g in w))
    print(f"series used {len(ROSTER) - len(missing)} of {len(ROSTER)}; absent or short: {missing}")
    print("newest date / max |gap| in W per series:",
          {s: (d, round(m * 100, 1)) for s, (d, m) in per.items()})
    print("share of exactly-zero gaps in W (open copied from the close):",
          {s: f for s, f in flats.items() if f > 0.05})
    tally("W: last 500 per series", [(d, g) for _, d, g in W])
    tally("H: the 500 before W", [(d, g) for _, d, g in H])
    D = []
    for s in DECLARED:
        seq, _ = gaps(s)
        if seq:
            D += [(d, g) for d, g in seq[-2 * N:]]
            print(f"declared {s}: {len(seq[-2 * N:])} gaps to {seq[-1][0]}")
        else:
            print(f"declared {s}: no ohlcv cache")
    tally("DECLARED auction listings: last 1000 per series", D)
    big = sorted(((abs(g), s, d, g) for s, d, g in W + H), reverse=True)[:12]
    print("\nlargest gaps in W+H:")
    for _, s, d, g in big:
        print(f"  {s:10s} {d} {g*100:+.1f}%")


if __name__ == "__main__":
    main()
