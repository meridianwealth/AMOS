"""Which order should ALIVE judge and record in? Four policies, four worlds.

P0 as built      : record, then judge against a limit that includes the point
P1 judge-first   : judge against the limit without the point, record always
P2 in-control    : judge first, record only a point that did not breach
P3 closed-gaps   : the baseline holds the age reached before each observed
                   write (a completed gap); an open gap is judged, never recorded
"""
import random
import statistics
import sys

XMR = 2.66
FLOOR = 6


def limit(xs):
    if len(xs) < FLOOR:
        return None
    mrs = [abs(b - a) for a, b in zip(xs, xs[1:])]
    mr = statistics.fmean(mrs) if mrs else 0.0
    if mr == 0:
        return None
    return statistics.fmean(xs) + XMR * mr


def world(rng, kind, days, stall=None):
    """Daily observed ages. kind: 'daily' or 'irregular'. stall=(start,len)."""
    t_write = -rng.random()
    ages = []
    next_write = t_write + (1.0 if kind == "daily" else rng.expovariate(1 / 3.0) + 0.2)
    for day in range(days):
        obs_t = day + 0.1
        while next_write <= obs_t:
            in_stall = stall and stall[0] <= next_write < stall[0] + stall[1]
            if not in_stall:
                t_write = next_write
            if kind == "daily":
                next_write += 1.0 + rng.uniform(-0.3, 0.3)
            else:
                next_write += rng.expovariate(1 / 3.0) + 0.2
        ages.append(obs_t - t_write)
    return ages


def run(policy, ages):
    xs, prev, out = [], None, []
    for a in ages:
        if policy == "P0":
            xs.append(a)
            lim = limit(xs)
        elif policy in ("P1", "P2"):
            lim = limit(xs)
        else:  # P3
            if prev is not None and a < prev:
                xs.append(prev)          # the gap that just closed
            lim = limit(xs)
        alarm = lim is not None and a > lim
        if policy == "P1" or (policy == "P2" and not alarm):
            xs.append(a)
        prev = a
        out.append((alarm, lim))
    return out


def main(worlds=400, seed=20261002):
    rng = random.Random(seed)
    print("%-3s %-22s %8s %8s %8s %9s %9s" % (
        "pol", "world", "FA/100n", "detect", "delay_d", "persist%", "lim_x"))
    for kind, stall, days in (("daily", None, 120), ("irregular", None, 240),
                              ("daily", (60, 30), 120), ("irregular", (120, 40), 240)):
        seeds = [rng.randrange(10 ** 9) for _ in range(worlds)]
        for pol in ("P0", "P1", "P2", "P3"):
            fa_n = fa_d = det = 0
            delays, persist, infl = [], [], []
            for s in seeds:
                r = random.Random(s)
                ages = world(r, kind, days, stall)
                res = run(pol, ages)
                warm = 30
                if stall is None:
                    fa_n += sum(1 for a, _l in res[warm:] if a)
                    fa_d += len(res) - warm
                else:
                    s0, s1 = stall[0], stall[0] + stall[1]
                    fa_n += sum(1 for a, _l in res[warm:s0] if a)
                    fa_d += s0 - warm
                    hits = [i for i in range(s0, s1) if res[i][0]]
                    if hits:
                        det += 1
                        delays.append(hits[0] - s0)
                        persist.append(len(hits) / (s1 - hits[0]))
                    before = res[s0 - 1][1]
                    after = res[min(s1 + 5, days - 1)][1]
                    if before and after:
                        infl.append(after / before)
            name = kind + (" + stall" if stall else " healthy")
            print("%-3s %-22s %8.2f %8s %8s %9s %9s" % (
                pol, name, 100.0 * fa_n / max(fa_d, 1),
                "-" if stall is None else "%d%%" % round(100 * det / worlds),
                "-" if not delays else "%.1f" % statistics.fmean(delays),
                "-" if not persist else "%.0f" % (100 * statistics.fmean(persist)),
                "-" if not infl else "%.1f" % statistics.median(infl)))
        print()


if __name__ == "__main__":
    main(int(sys.argv[1]) if len(sys.argv) > 1 else 400)
