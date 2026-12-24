"""R-CL1559-2 step 1 measurement (session A3, 2026-12-24). Read-only on the
live tree's stores. Usage: py -3.14 measure_step1.py <live tree root>

Hussain's direction (ledger addendum 1995): bound the opening-auction BUY by the
trade's OWN RISK, not a flat 20% of the decision price. Today no T2 strategy
declares a stop or target (A9's reading, CL-1085 / CL-1622), so the risk measure
available is the instrument's own volatility.

Arm V(k, n): a buy limit-on-open at d * (1 + min(k * sigma_n, 0.20)), where d is
the decision close and sigma_n is the standard deviation of the n daily
close-to-close log returns ending ON the decision day (causal: nothing after d).
The 0.20 is QUOTE_DECISION_BAND, the ruled outer limit (R-CL1510-1).

Per arm, on every gap of the store (every day read as an entry, a proxy for the
strategies' own entries, which number too few to read: stated):
* misses: open above the limit;
* avoided overpayment: for a miss, the gap above the limit, in bp, which O0 pays;
* forgone continuation: for a miss, what the entry would have made from the
  open to the close h sessions later (h = 1, 5, 20), in bp. That is the AMD-type
  cost Hussain asked counted: a gap that continued is a winner missed;
* net per entry = (forgone - avoided) summed over misses / entries, in bp: the
  arm's cost against O0 (positive = the cap costs return).
Gaps on the adjusted basis (open * adj / close against the previous adj close).
W = last 500 gaps per roster series; H = the 500 before; D = the five declared
auction listings' last 1,000."""
import csv, math, statistics, sys
from pathlib import Path

L = Path(sys.argv[1])
ROSTER = ["ISUS.LSE", "005930.KO", "1308.HK", "AAPL.US", "ADI.US", "AI.PA", "ASML.AS",
          "AVGO.US", "AZO.US", "BHP.AU", "CAH.US", "CAT.US", "COR.US",
          "COST.US", "CTAS.US", "DE.US", "DOL.TO", "DPLM.LSE", "EXPD.US", "FAST.US",
          "GWW.US", "IMO.TO", "LIN.US", "LRCX.US", "MSFT.US", "ORLY.US", "PME.AU",
          "RSG.US", "SCCO.US", "STN.TO", "TIH.TO", "TJX.US", "TT.US", "WM.US"]
DECLARED = ["ISUS.LSE", "SGLN.LSE", "AMD.US", "CHRW.US", "SPY.US"]
N = 500
OUTER = 0.20
KS = [1.0, 2.0, 3.0, 4.0, 5.0]
NS = [20, 60]
HS = [1, 5, 20]


def series(sym):
    p = L / "data" / "cache" / (sym.replace(".", "_") + "_ohlcv.csv")
    if not p.exists():
        return None
    rows = []
    with open(p, encoding="utf-8") as fh:
        for row in csv.DictReader(fh):
            try:
                o, c, a = float(row["open"]), float(row["close"]), float(row["adjusted_close"])
            except (ValueError, KeyError, TypeError):
                continue
            if o > 0 and c > 0 and a > 0:
                rows.append((row["date"][:10], o * a / c, a))   # adjusted open, adjusted close
    return rows


def entries(rows):
    """One entry per day i >= 61: (date, gap, sigma by n, continuation by h)."""
    out = []
    lr = [math.log(rows[j][2] / rows[j - 1][2]) for j in range(1, len(rows))]   # lr[j-1]: day j
    for i in range(61, len(rows)):
        d = rows[i - 1][2]                      # decision close (day i-1)
        o = rows[i][1]                          # open of day i
        sig = {n: statistics.pstdev(lr[i - 1 - n:i - 1]) for n in NS}   # returns ending day i-1
        cont = {h: (rows[i + h - 1][2] / o - 1.0) if i + h - 1 < len(rows) else None for h in HS}
        out.append((rows[i][0], o / d - 1.0, sig, cont))
    return out


def tally(name, seq):
    n = len(seq)
    print(f"\n[{name}] entries {n}")
    sig20 = sorted(e[2][20] for e in seq)
    print(f"  sigma20 median {statistics.median(sig20)*100:.2f}%  p90 {sig20[int(.9*(n-1))]*100:.2f}%")
    arms = [("O1' flat 20%", None, None)] + [(f"V(k={k:g}, n={nn})", k, nn) for nn in NS for k in KS]
    for label, k, nn in arms:
        miss = 0
        avoided = 0.0
        forgone = {h: 0.0 for h in HS}
        nfor = {h: 0 for h in HS}
        worst = []
        for dte, g, sig, cont in seq:
            band = OUTER if k is None else min(k * sig[nn], OUTER)
            if g > band:
                miss += 1
                avoided += (g - band) * 1e4
                for h in HS:
                    if cont[h] is not None:
                        forgone[h] += cont[h] * 1e4
                        nfor[h] += 1
                worst.append((g, dte, cont[20]))
        line = (f"  {label:16s} miss {miss:5d} ({miss/n:6.3%})  avoided {avoided/n:7.2f} bp/entry")
        for h in HS:
            line += f"  h{h:<2d} forgone {forgone[h]/n:7.2f} net {(forgone[h]-avoided)/n:+7.2f}"
        print(line)
        if k is not None and k == 3.0 and nn == 20:
            top = sorted(worst, reverse=True)[:5]
            print("    largest misses (gap, date, open->close h20):",
                  [(f"{g*100:+.1f}%", d, None if c is None else f"{c*100:+.1f}%") for g, d, c in top])


def main():
    W, H, missing = [], [], []
    for s in ROSTER:
        rows = series(s)
        if not rows or len(rows) < N + 62:
            missing.append(s)
            continue
        e = entries(rows)
        W += e[-N:]
        H += e[-2 * N:-N] if len(e) >= 2 * N else []
    print(f"roster series used {len(ROSTER) - len(missing)} of {len(ROSTER)}; absent or short: {missing}")
    tally("W: last 500 per roster series", W)
    tally("H: the 500 before W", H)
    D = []
    for s in DECLARED:
        rows = series(s)
        if rows:
            D += entries(rows)[-2 * N:]
    tally("D: declared auction listings, last 1000 per series", D)


if __name__ == "__main__":
    main()
