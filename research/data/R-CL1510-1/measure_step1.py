"""R-CL1510-1 step 1 measurement (session A3, 2026-12-22). Read-only on the
live tree's stores. Usage: py -3.14 measure_step1.py <live tree root>
(a) a divergence refusal band's false-refusal rate on real moves, and its
catch rate on planted bad quotes, over the T2 roster's cached dailies;
(b) quote age at read on the two venues' recorded samples."""
import csv, json, math, random, statistics, sys
from pathlib import Path

L = Path(sys.argv[1])
ROSTER = ["ISUS.LSE", "005930.KO", "1308.HK", "AAPL.US", "ADI.US", "AI.PA", "ASML.AS",
          "AVGO.US", "AZO.US", "BHP.AU", "BTC-USD.CC", "CAH.US", "CAT.US", "COR.US",
          "COST.US", "CTAS.US", "DE.US", "DOL.TO", "DPLM.LSE", "EXPD.US", "FAST.US",
          "GWW.US", "IMO.TO", "LIN.US", "LRCX.US", "MSFT.US", "ORLY.US", "PME.AU",
          "RSG.US", "SCCO.US", "STN.TO", "TIH.TO", "TJX.US", "TT.US", "WM.US"]
N_BARS = 500          # last 500 bars per series (as R-F268 section 8)
SIG_WIN = 60          # trailing window for sigma, causal (ends at the decision bar)
FIXED = [0.05, 0.10, 0.20, 0.50]
SIGMAS = [4, 6, 8, 10]


def series(sym):
    p = L / "data" / "cache" / (sym.replace("/", "-").replace(".", "_") + "_daily.csv")
    out = []
    if not p.exists():
        return out
    with open(p, encoding="utf-8") as fh:
        r = csv.reader(fh)
        next(r, None)
        for row in r:
            try:
                v = float(row[1])
            except (ValueError, IndexError):
                continue
            if v > 0:
                out.append((row[0][:10], v))
    return out


def main():
    data = {s: series(s) for s in ROSTER}
    missing = [s for s, v in data.items() if len(v) < N_BARS + SIG_WIN + 2]
    used = [s for s in ROSTER if s not in missing]
    print(f"(a) series used {len(used)} of {len(ROSTER)}; short or absent: {missing}")
    fx = {k: 0 for k in FIXED}
    sg = {k: 0 for k in SIGMAS}
    n = 0
    worst = []
    per = {}
    for s in used:
        v = [x[1] for x in data[s]][-(N_BARS + SIG_WIN + 1):]
        rets = [math.log(v[i] / v[i - 1]) for i in range(1, len(v))]
        cnt = {k: 0 for k in SIGMAS}
        for i in range(SIG_WIN, len(rets)):
            sigma = statistics.pstdev(rets[i - SIG_WIN:i])
            m = abs(rets[i])                      # decision = close i-1, quote = close i
            n += 1
            for k in FIXED:
                fx[k] += abs(math.exp(rets[i]) - 1) > k
            for k in SIGMAS:
                hit = sigma > 0 and m > k * sigma
                sg[k] += hit
                cnt[k] += hit
            worst.append((m, s, data[s][-(len(rets) - i)][0] if False else None))
        per[s] = cnt
    print(f"    real moves n={n} (decision = previous close, quote = next close)")
    for k in FIXED:
        print(f"    fixed band {k:.0%}: refuses {fx[k]} ({fx[k]/n:.3%})")
    for k in SIGMAS:
        names = sorted(s for s in used if per[s][k])
        print(f"    {k} sigma band: refuses {sg[k]} ({sg[k]/n:.3%}) in {names}")
    worst.sort(reverse=True)
    print("    largest real moves |ln|:", [(round(m, 3), s) for m, s, _ in worst[:5]])

    # plants: each a quote that is WRONG, decision price = the true close
    rnd = random.Random(1510)
    plants = {"82pct_low": 0, "unit_x100": 0, "unit_div100": 0, "wrong_instrument": 0}
    caught = {p: {**{f"fix{k}": 0 for k in FIXED}, **{f"sig{k}": 0 for k in SIGMAS}} for p in plants}
    for s in used:
        v = [x[1] for x in data[s]][-(N_BARS + SIG_WIN + 1):]
        rets = [math.log(v[i] / v[i - 1]) for i in range(1, len(v))]
        others = [o for o in used if o != s]
        for i in range(SIG_WIN, len(rets)):
            sigma = statistics.pstdev(rets[i - SIG_WIN:i])
            d = v[i]
            o = data[rnd.choice(others)]
            q_wrong = o[-(len(rets) - i) - 1][1]
            for p, q in (("82pct_low", d * 0.18), ("unit_x100", d * 100), ("unit_div100", d / 100),
                         ("wrong_instrument", q_wrong)):
                plants[p] += 1
                m = abs(math.log(q / d))
                for k in FIXED:
                    caught[p][f"fix{k}"] += abs(q / d - 1) > k
                for k in SIGMAS:
                    caught[p][f"sig{k}"] += sigma > 0 and m > k * sigma
    for p, c in caught.items():
        print(f"    plant {p} n={plants[p]}: " + ", ".join(f"{k} {v/plants[p]:.1%}" for k, v in c.items()))

    # (b) quote age at read
    ages = []
    with open(L / "data" / "health" / "kraken_kappa_samples.jsonl", encoding="utf-8") as fh:
        for line in fh:
            try:
                a = json.loads(line).get("snapshot_age_s")
            except ValueError:
                continue
            if isinstance(a, (int, float)):
                ages.append(a)
    ages.sort()
    q = lambda xs, p: xs[min(len(xs) - 1, int(p * len(xs)))]
    print(f"(b) Kraken snapshot_age_s n={len(ages)}: median {q(ages,.5):.3f}s p99 {q(ages,.99):.3f}s max {ages[-1]:.3f}s")
    by = {}
    from datetime import datetime, timezone
    with open(L / "data" / "health" / "ibkr_quote_spreads.jsonl", encoding="utf-8") as fh:
        for line in fh:
            try:
                run = json.loads(line)
            except ValueError:
                continue
            for smp in run.get("series") or []:
                raw = smp.get("raw") or {}
                up = raw.get("_updated")
                g = str(raw.get("6509") or "")[:1] or "absent"
                by.setdefault(g, {"n": 0, "lag": []})
                by[g]["n"] += 1
                if up and smp.get("stamp"):
                    by[g]["lag"].append((smp["stamp"], up / 1000.0))
    for g, d in sorted(by.items()):
        print(f"    IBKR grade {g}: samples {d['n']}; first (stamp, _updated utc) "
              f"{[(st, datetime.fromtimestamp(u, timezone.utc).strftime('%Y-%m-%d %H:%M:%S')) for st, u in d['lag'][:2]]}")
    return by


if __name__ == "__main__":
    main()
