"""Read-only measurement for CL-479's part 2: should the next-open order be
conditioned on the overnight gap? (research/R-CL479-equity-order-session.md
sections 9 and 10; ledger addendum 1028.)

Part 1, the GAP STATISTICS: the overnight gap |log(open / previous close)| on
the live-able names from 2020-10 (adjusted daily OHLCV from the cache), its
correlation with the day's open-to-close move, the FX crosses' and gold's
weekend gap, SGLN's and ISUS's gap read from the 1h file, and the move from the
first 15-minute bar to 30 minutes later on the US names (the cost of waiting).

Part 2, the GAP-CONDITIONED VARIANTS, PRE-REGISTERED before the run
(2026-11-02): seven variants per frozen US pass (cancel an entry when the gap
is ADVERSE by 1, 2 or 3%; cancel when FAVOURABLE by 1, 2 or 3%; fill 30
minutes after the open), each against the BLIND market-on-open order. A
variant beats BLIND only if the paired daily return difference has |t| > 3.2
(Bonferroni over 35 looks, 5% two-sided). Exits are never cancelled. 30 bps a
round trip on every turn (`measure_cl479_order_session.COST`), as in that
harness. Then the gap's next-day reaction per name.

Nothing is written. Run: py -3.14 scripts/measure_cl479_gap_condition.py
"""
import csv, io, math, sys, statistics as st, datetime as dt
from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO)); sys.path.insert(0, str(REPO / "scripts"))
from adaptive_apex.runtime.durable_replace import read_shared_text  # noqa: E402
import measure_cl479_order_session as M  # noqa: E402
import run_specifications as rs  # noqa: E402

C = REPO / "data" / "cache"
NY, UTC = ZoneInfo("America/New_York"), ZoneInfo("UTC")


def _rows(path):
    """A cache file's rows, read without blocking a publish (CL-351)."""
    return csv.DictReader(io.StringIO(read_shared_text(path)))

LO = "2020-10-01"
def q(xs, p):
    xs = sorted(xs); return xs[min(len(xs)-1, int(p*len(xs)))]
def ohlcv(stem):
    out = []
    for r in _rows(C/f"{stem}_ohlcv.csv"):
        try:
            o, c, a = float(r["open"]), float(r["close"]), float(r["adjusted_close"])
        except (ValueError, KeyError):
            continue
        if r["date"] < LO or o <= 0 or c <= 0: continue
        f = a / c
        out.append((r["date"], o*f, c*f))
    return out
def report(name, rows, weekend_only=False):
    gaps, rev = [], []
    for (d0, o0, c0), (d1, o1, c1) in zip(rows, rows[1:]):
        wd = dt.date.fromisoformat(d1).weekday()
        if weekend_only and wd != 0: continue
        g = math.log(o1/c0); gaps.append(g); rev.append((g, math.log(c1/o1)))
    a = [abs(g) for g in gaps]
    n = len(a)
    corr = st.correlation([g for g, _ in rev], [r for _, r in rev]) if n > 30 else float("nan")
    print(f"{name:22s} n={n:5d} median|gap|={st.median(a)*1e4:6.1f}bp p90={q(a,.9)*1e4:6.1f}bp "
          f"p99={q(a,.99)*1e4:7.1f}bp >2%={sum(x>.02 for x in a)/n*100:5.1f}% >5%={sum(x>.05 for x in a)/n*100:4.1f}% "
          f"max={max(a)*1e4:7.0f}bp corr(gap,open->close)={corr:+.3f}")
def hourly_gap(stem):
    days = {}
    for r in _rows(C/f"{stem}_1h.csv"):
        d = r["date"][:10]
        if d < LO: continue
        days.setdefault(d, []).append(float(r["value"]))
    ks = sorted(days); a = []
    for k0, k1 in zip(ks, ks[1:]):
        a.append(abs(math.log(days[k1][0]/days[k0][-1])))
    n = len(a)
    print(f"{stem+' (1h proxy)':22s} n={n:5d} median|gap|={st.median(a)*1e4:6.1f}bp p90={q(a,.9)*1e4:6.1f}bp "
          f"p99={q(a,.99)*1e4:7.1f}bp >2%={sum(x>.02 for x in a)/n*100:5.1f}%")
def drift(stem, k=2):
    days = {}
    for r in _rows(C/f"{stem}_15m.csv"):
        days.setdefault(r["date"][:10], []).append(float(r["value"]))
    a = [abs(math.log(v[k]/v[0])) for d, v in days.items() if d >= LO and len(v) > k]
    print(f"{stem:22s} first-bar to +{15*k}min: median={st.median(a)*1e4:5.1f}bp p90={q(a,.9)*1e4:6.1f}bp n={len(a)}")
def p30(stem):
    """day -> unadjusted value of the first 15m bar starting >= 30 min after the day's first bar"""
    days = {}
    for r in _rows(C / f"{stem}_15m.csv"):
        t = datetime.strptime(r["date"], "%Y-%m-%d %H:%M").replace(tzinfo=UTC).astimezone(NY)
        if (t.hour, t.minute) < (9, 30) or t.hour >= 16: continue
        days.setdefault(t.strftime("%Y-%m-%d"), []).append((t, float(r["value"])))
    out = {}
    for d, v in days.items():
        t0 = v[0][0]
        for t, x in v:
            if (t - t0).total_seconds() >= 1800:
                out[d] = x; break
    return out

def tstat(xs):
    n = len(xs); m = sum(xs) / n; sd = st.pstdev(xs)
    return m / (sd / math.sqrt(n)) if sd > 0 else 0.0

def sharpe(r):
    m = sum(r) / len(r); sd = st.pstdev(r)
    return m / sd * math.sqrt(252) if sd else 0.0

def run(sid, row):
    fn, p = rs.SINGLE[row["family"]], row["params"]
    stem = row["instrument"].replace(".", "_")
    daily = M._daily(stem)                      # (date, adj close, adj open, factor)
    s = [(d, a) for d, a, _, _ in daily]
    P30 = p30(stem)
    pos, ps = {}, 0
    for i in range(rs.WARMUP, len(s)):
        ps = fn(s, i, p, ps); pos[i] = ps
    win = [i for i in range(rs.WARMUP + 2, len(s) - 2) if s[i][0] >= "2020-10-13"
           and s[i][0] in P30 and s[i + 1][0] in P30]
    def sim(rule, price):
        a_prev, rets, cancels = 0, [], 0
        for i in win:
            target = pos.get(i - 1, 0)
            gap = math.log(daily[i][2] / daily[i - 1][1])
            a = target
            if target != a_prev and target != 0:
                d = 1 if target > 0 else -1
                if rule and rule(d * gap):
                    a = a_prev; cancels += 1
            px0 = daily[i][2] if price == "open" else P30[s[i][0]] * daily[i][3]
            px1 = daily[i + 1][2] if price == "open" else P30[s[i + 1][0]] * daily[i + 1][3]
            r = (math.log(px1 / px0) * (1 if a > 0 else -1)) if a else 0.0
            if a != a_prev: r -= M.COST / 2
            rets.append(r); a_prev = a
        return rets, cancels
    base, _ = sim(None, "open")
    out = [f"{sid} {row['instrument']:9s} {row['family']:10s} BLIND SR={sharpe(base):.3f}"]
    for name, rule, price in (
            [(f"adv{x}", (lambda g, x=x: g < -x / 100), "open") for x in (1, 2, 3)]
            + [(f"fav{x}", (lambda g, x=x: g > x / 100), "open") for x in (1, 2, 3)]
            + [("delay30", None, "p30")]):
        r, k = sim(rule, price)
        out.append(f"   {name:8s} SR={sharpe(r):.3f} dSR={sharpe(r)-sharpe(base):+.3f} t={tstat([a-b for a,b in zip(r,base)]):+.2f} cancels={k}")
    print("\n".join(out))

def gap_reaction(stem):
    d = M._daily(stem); out = []
    for lo, hi in ((0.01, 0.02), (0.02, 1)):
        xs = []
        for (d0, c0, _, _), (d1, c1, o1, _) in zip(d, d[1:]):
            if d1 < "2020-10-01": continue
            g = math.log(o1 / c0)
            if lo <= abs(g) < hi: xs.append((1 if g > 0 else -1) * math.log(c1 / o1))
        if len(xs) > 10:
            out.append(f"|gap| {lo*100:.0f}-{'' if hi<1 else '+'}{hi*100 if hi<1 else '':}%: n={len(xs)} mean continuation={sum(xs)/len(xs)*1e4:+.0f}bp t={tstat(xs):+.2f}")
        else:
            out.append(f"|gap| {lo*100:.0f}%+ bucket n={len(xs)} (too few)")
    print(f"{stem:10s} " + " | ".join(out))


def main() -> int:
    for s in ("AMD_US", "CHRW_US", "SPY_US", "AIQUY_US", "ATEYY_US", "ISUS_LSE"):
        report(s, ohlcv(s))
    for s in ("CHFZAR_FOREX", "CHFSGD_FOREX", "MXNZAR_FOREX", "XAUUSD_FOREX"):
        report(s + " weekend", ohlcv(s), weekend_only=True)
    # SGLN had no daily OHLCV when this was measured (it was fetched on
    # 2026-11-02 for the auction size cap), so its gap reads the 1h file: the
    # first bar's close against the previous day's last; ISUS beside it as a check
    hourly_gap("SGLN_LSE"); hourly_gap("ISUS_LSE")
    # Waiting after the open (route a): |move| from the first 15m bar to ~30 min later, US names
    for s in ("AMD_US", "CHRW_US", "SPY_US", "AIQUY_US", "ATEYY_US"):
        drift(s)
    for sid, row in sorted(M._frozen().items()):
        run(sid, row)
    print("GAP -> DAY (open to close), signed by the gap: + continues, - fades")
    for s in ("SPY_US", "CHRW_US", "AMD_US", "AIQUY_US", "ATEYY_US", "ISUS_LSE"):
        gap_reaction(s)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
