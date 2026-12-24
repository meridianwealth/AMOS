"""F308 / CL-1324 own measurement: which engine families keep the
metamorphic relations. Read-only; writes only stdout.

  py -3.14 research/data/R-F308/measure_metamorphic.py [CSV]

Relations, per SINGLE family at its GRIDS default params (rs.GRIDS[f][1]):
  M1 scale x2   every close x2.0 (exact in IEEE 754) -> returns bit-identical
  M2 scale x3   every close x3.0 (not exact)        -> returns equal to 1e-12
  M3 date shift every date +7 days (weekday kept)    -> returns bit-identical
  M4 additivity single_returns({A,B}) == mean(single_returns({A}), ({B}))
Series: a seeded GBM (seed 20261224, 900 bars), and CSV if given.
"""
import csv, datetime as dt, math, pathlib, random, sys
REPO = pathlib.Path(__file__).resolve().parents[3]
sys.path.insert(0, str(REPO))
import scripts.run_specifications as rs  # noqa: E402

def gbm(seed, n=900, start="2022-01-03"):
    r = random.Random(seed); px = 100.0; d0 = dt.date.fromisoformat(start); out = []
    for i in range(n):
        px *= math.exp(r.gauss(0.0003, 0.02))
        out.append(((d0 + dt.timedelta(days=i)).isoformat(), px))
    return out

def shift(s, k=7):
    return [((dt.date.fromisoformat(d) + dt.timedelta(days=k)).isoformat(), c) for d, c in s]

def run(fam, per):
    return rs.single_returns(per, fam, rs.GRIDS[fam][1], 0.004)

def main():
    series = {"gbm": gbm(20261224)}
    if len(sys.argv) > 1:
        rows = list(csv.DictReader(open(sys.argv[1], encoding="utf-8")))
        k = next(c for c in rows[0] if c.lower() in ("date", "timestamp", "day", "ts"))
        v = next(c for c in rows[0] if c.lower() == "close")
        day = (lambda x: dt.datetime.fromtimestamp(int(x), dt.timezone.utc).date().isoformat()) if k == "ts" else (lambda x: x[:10])
        series["csv"] = [(day(r[k]), float(r[v])) for r in rows if r[v]]
    b = gbm(777)
    tally = {}
    for fam in sorted(rs.SINGLE):
        res = []
        for name, s in series.items():
            try:
                base = run(fam, {"A": s})
                trades = sum(1 for x in base if x != 0.0)
                m1 = run(fam, {"A": [(d, c * 2.0) for d, c in s]}) == base
                s3 = run(fam, {"A": [(d, c * 3.0) for d, c in s]})
                m2 = len(s3) == len(base) and all(abs(x - y) <= 1e-12 for x, y in zip(s3, base))
                m3 = run(fam, {"A": shift(s)}) == base
                ab = run(fam, {"A": s, "B": b[:len(s)]}); a1 = base; b1 = run(fam, {"B": b[:len(s)]})
                m4 = all(abs(x - (y + z) / 2) <= 1e-12 for x, y, z in zip(ab, a1, b1))
                res.append(f"{name}: n={len(base)} nz={trades} M1={'ok' if m1 else 'BREAK'} M2={'ok' if m2 else 'BREAK'} M3={'ok' if m3 else 'BREAK'} M4={'ok' if m4 else 'BREAK'}")
            except Exception as exc:
                res.append(f"{name}: UNMEASURED {type(exc).__name__}: {str(exc)[:90]}")
        print(f"{fam:24s} " + " | ".join(res))
main()
