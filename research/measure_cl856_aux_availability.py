"""CL-856 step 1 measurements (session A10, 2026-11-30). Reads the live stores; writes nothing.

    py -3.14 research/measure_cl856_aux_availability.py [LIVE_ROOT]

M1  hash-rate ARRIVAL: every creation-loop sweep logs "feeds last hash-rate <date>" in
    data/loop_state/bg_run.log. Each line is a sighting: at instant T the newest hash-rate date
    in the store was N. k = (the newest daily bar CLOSED before T, i.e. date(T) - 1) - N.
    Sightings before 2026-10-19 (the live producer's first write, aux_feeds.py) read the frozen
    August artifact and are reported apart. A sighting is OUR fetch, so it bounds arrival from
    above by up to one fetch gap; a date ABSENT at T is a hard lower bound (it was not there).
M2  what the look-ahead is worth to aux_trend: r_aux_trend over BTC-USD.CC daily, the grid's N,
    with hash-rate dated D re-keyed to D + k (readable only k days later), k = 0..3.
"""
import csv
import datetime as dt
import math
import re
import sys
from collections import Counter
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO))
LIVE = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(r"C:/dev/AdaptiveApex/Adaptive_Apex_OneClick_Prod")
LIVE_FROM = dt.date(2026, 10, 19)


def sightings():
    rows = []
    with open(LIVE / "data/loop_state/bg_run.log", encoding="utf-8", errors="replace") as fh:
        for line in fh:
            m = re.search(r"feeds last hash-rate (\d{4}-\d\d-\d\d)", line)
            if m:
                rows.append((dt.datetime.fromisoformat(line[:23]), dt.date.fromisoformat(m.group(1))))
    return rows


def m1():
    rows = sightings()
    live = [r for r in rows if r[0].date() >= LIVE_FROM]
    frozen = [r for r in rows if r[0].date() < LIVE_FROM]
    k = Counter((T.date() - dt.timedelta(days=1) - N).days for T, N in live)
    near = [(T, N) for T, N in live if T.hour == 0]
    ages = [(T - dt.datetime.combine(N + dt.timedelta(days=1), dt.time())).total_seconds() / 3600
            for T, N in live]
    print(f"M1 sightings: {len(rows)} logged; {len(frozen)} before {LIVE_FROM} (frozen artifact), "
          f"{len(live)} live, {live[0][0]} .. {live[-1][0]}")
    print(f"M1 k distribution (live): {sorted(k.items())}")
    print(f"M1 sightings in the hour after a UTC midnight: {len(near)}; carrying the day just "
          f"closed: {sum(1 for T, N in near if N == T.date() - dt.timedelta(days=1))}")
    print(f"M1 smallest age of the newest point after its UTC day ended: {min(ages):.2f} h")


def m2():
    import scripts.run_specifications as rs

    def wide(p):
        r = csv.reader(open(p, encoding="utf-8"))
        h = next(r)
        out = {}
        for row in r:
            for c, x in zip(h[1:], row[1:]):
                if x:
                    out.setdefault(c, {})[row[0]] = float(x)
        return out

    hr = wide(LIVE / "data/aux/onchain_series.csv")["hash-rate"]
    s = []
    for row in csv.reader(open(LIVE / "data/cache/BTC-USD_CC_daily.csv", encoding="utf-8")):
        try:
            s.append((row[0][:10], float(row[1])))
        except (ValueError, IndexError):
            pass

    def run(aux_hr, n):
        rs._AUX.clear()
        rs._AUX["hash-rate"] = aux_hr
        rs._AUX_STAMP = ()
        pos, out = 0, []
        for i in range(len(s)):
            pos = rs.r_aux_trend(s, i, {"series": "hash-rate", "N": n}, pos)
            out.append(pos)
        return out

    def held(p):
        return sum(math.log(s[i][1] / s[i - 1][1]) for i in range(1, len(s)) if p[i - 1])

    print(f"M2 BTC-USD.CC daily {len(s)} bars {s[0][0]}..{s[-1][0]}; hash-rate {min(hr)}..{max(hr)}")
    for n in (63, 126, 252):
        base = run(hr, n)
        for k in (1, 2, 3):
            lag = {(dt.date.fromisoformat(d) + dt.timedelta(days=k)).isoformat(): v for d, v in hr.items()}
            p = run(lag, n)
            diff = sum(1 for a, b in zip(base, p) if bool(a) != bool(b))
            print(f"M2 N={n} k={k}: positions differ on {diff}/{len(s)} bars; held log-return "
                  f"{held(base):+.3f} as built vs {held(p):+.3f} readable-at-k")


if __name__ == "__main__":
    m1()
    m2()
