"""gbm fixture shared by the F308 measurement scripts."""
import datetime as dt, math, random

def gbm(seed, n=900, start="2022-01-03"):
    r = random.Random(seed); px = 100.0; d0 = dt.date.fromisoformat(start); out = []
    for i in range(n):
        px *= math.exp(r.gauss(0.0003, 0.02))
        out.append(((d0 + dt.timedelta(days=i)).isoformat(), px))
    return out

