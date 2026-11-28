"""P4 = P3 (closed gaps) but a gap that breached while open is NOT recorded
when it closes. Plus a second stall, to see what the first did to the limit."""
import random, statistics, sys
from alive_policy_study import limit, world

def run(policy, ages):
    xs, prev, out, breached = [], None, [], False
    for a in ages:
        if prev is not None and a < prev:
            if policy == "P3" or not breached:
                xs.append(prev)
            breached = False
        lim = limit(xs)
        alarm = lim is not None and a > lim
        breached = breached or alarm
        prev = a
        out.append((alarm, lim))
    return out

def two_stalls(rng, kind, days, s1, s2):
    a = world(rng, kind, days, s1)
    # second stall: re-simulate by forcing ages to grow from s2[0] for s2[1] days
    out = list(a)
    base = out[s2[0] - 1]
    for i in range(s2[0], min(days, s2[0] + s2[1])):
        out[i] = base + (i - s2[0] + 1)
    return out

rng = random.Random(7)
W = int(sys.argv[1]) if len(sys.argv) > 1 else 400
print("%-3s %-24s %8s %10s %10s" % ("pol", "world", "FA/100n", "2nd detect", "2nd delay"))
for kind in ("daily", "irregular"):
    days = 260
    seeds = [rng.randrange(10**9) for _ in range(W)]
    for pol in ("P3", "P4"):
        fa_n = fa_d = det = 0; delays = []
        for s in seeds:
            r = random.Random(s)
            healthy = world(r, kind, days, None)
            res = run(pol, healthy)
            fa_n += sum(1 for al, _ in res[30:] if al); fa_d += days - 30
            r = random.Random(s)
            ages = two_stalls(r, kind, days, (60, 30), (180, 30))
            res = run(pol, ages)
            hits = [i for i in range(180, 210) if res[i][0]]
            if hits:
                det += 1; delays.append(hits[0] - 180)
        print("%-3s %-24s %8.2f %9d%% %10s" % (pol, kind, 100.0 * fa_n / fa_d, round(100 * det / W),
              "%.1f" % statistics.fmean(delays) if delays else "-"))
