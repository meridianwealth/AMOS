"""CL-1192 step 4 calibration (F68, session A2, 2026-12-21): the log daily-notional process of each
cached T2 equity series over its last 1,000 bars up to AS_OF: AR(1) phi on log notional minus its
trailing-250 mean, innovation sd, innovation kurtosis, and the share of days above 3x the trailing
median (spikes). Read-only. Usage: py -3.14 research/cl1192/calibrate_cl1192_volume.py LIVE_ROOT AS_OF"""
import csv, json, math, statistics, sys
from pathlib import Path
LIVE = Path(sys.argv[1]); AS_OF = sys.argv[2]
d = json.loads((Path(__file__).parent / "windows_2026-12-21.json").read_text(encoding="utf-8"))
out = []
for r in d:
    sym = r["symbol"]
    if sym.endswith(".FOREX") or sym.endswith(".CC"):
        continue
    p = LIVE / "data/cache" / f"{sym.replace('/', '-').replace('.', '_')}_ohlcv.csv"
    xs = []
    for row in csv.DictReader(p.read_text(encoding="utf-8").splitlines()):
        if row["date"][:10] <= AS_OF:
            try:
                v = float(row["close"]) * float(row["volume"])
            except ValueError:
                continue
            if v > 0:
                xs.append(math.log(v))
    xs = xs[-1250:]
    dev = [xs[i] - statistics.fmean(xs[i - 250:i]) for i in range(250, len(xs))]
    a, b = dev[:-1], dev[1:]
    ma, mb = statistics.fmean(a), statistics.fmean(b)
    phi = sum((x - ma) * (y - mb) for x, y in zip(a, b)) / sum((x - ma) ** 2 for x in a)
    e = [y - phi * x for x, y in zip(a, b)]
    sd = statistics.pstdev(e); me = statistics.fmean(e)
    kurt = statistics.fmean([((x - me) / sd) ** 4 for x in e])
    spikes = sum(1 for x in dev if x > math.log(3)) / len(dev)
    out.append({"symbol": sym, "phi": round(phi, 3), "innov_sd": round(sd, 3),
                "kurtosis": round(kurt, 2), "spike_share": round(spikes, 4)})
med = {k: statistics.median([o[k] for o in out]) for k in ("phi", "innov_sd", "kurtosis", "spike_share")}
print(json.dumps({"as_of": AS_OF, "n_series": len(out), "median": med, "series": out}, indent=1))
