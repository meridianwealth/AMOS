"""P5 = inter-write SPANS. Between two observations `elapsed` apart, a write
happened iff age_now < age_prev + elapsed; the span between the last writes
seen is elapsed + age_prev - age_now. The baseline holds spans; the open gap
(age_now) is judged against their limit and never recorded.
Worlds add LATE RUNS: the observation's time of day moves."""
import random, statistics, sys
from alive_policy_study import limit

def world(rng, kind, days, stall=None, late=0.0):
    t_write = -rng.random()
    nxt = t_write + (1.0 if kind == "daily" else rng.expovariate(1/3.0) + 0.2)
    out = []
    for day in range(days):
        obs_t = day + 0.1 + (rng.uniform(0, 0.6) if rng.random() < late else 0.0)
        while nxt <= obs_t:
            if not (stall and stall[0] <= nxt < stall[0] + stall[1]):
                t_write = nxt
            nxt += (1.0 + rng.uniform(-0.3, 0.3)) if kind == "daily" else rng.expovariate(1/3.0) + 0.2
        out.append((obs_t, obs_t - t_write))
    return out

def run(policy, obs):
    xs, prev, out = [], None, []
    for t, a in obs:
        if policy == "P0":
            xs.append(a); lim = limit(xs)
        elif policy == "P3":
            if prev is not None and a < prev[1]:
                xs.append(prev[1])
            lim = limit(xs)
        else:  # P5
            if prev is not None:
                el = t - prev[0]
                if a < prev[1] + el - 1e-9:
                    xs.append(el + prev[1] - a)
            lim = limit(xs)
        out.append((lim is not None and a > lim, lim))
        prev = (t, a)
    return out

W = int(sys.argv[1]) if len(sys.argv) > 1 else 400
rng = random.Random(11)
print("%-3s %-30s %8s %7s %8s %9s" % ("pol", "world", "FA/100n", "detect", "delay_d", "persist%"))
for kind, stall, late, days in (("daily", None, 0.0, 150), ("daily", None, 0.2, 150), ("irregular", None, 0.0, 300),
                                ("irregular", None, 0.2, 300), ("daily", (80, 30), 0.2, 150), ("irregular", (150, 40), 0.2, 300)):
    seeds = [rng.randrange(10**9) for _ in range(W)]
    for pol in ("P0", "P3", "P5"):
        fa_n = fa_d = det = 0; delays = []; pers = []
        for s in seeds:
            res = run(pol, world(random.Random(s), kind, days, stall, late))
            end = stall[0] if stall else days
            fa_n += sum(1 for al, _ in res[30:end] if al); fa_d += end - 30
            if stall:
                hits = [i for i in range(stall[0], stall[0] + stall[1]) if res[i][0]]
                if hits:
                    det += 1; delays.append(hits[0] - stall[0]); pers.append(len(hits) / (stall[0] + stall[1] - hits[0]))
        name = "%s%s%s" % (kind, " + stall" if stall else " healthy", " (1 in 5 runs late)" if late else "")
        print("%-3s %-30s %8.2f %7s %8s %9s" % (pol, name, 100.0 * fa_n / fa_d,
              "-" if not stall else "%d%%" % round(100 * det / W),
              "-" if not delays else "%.1f" % statistics.fmean(delays),
              "-" if not pers else "%.0f" % (100 * statistics.fmean(pers))))
    print()
