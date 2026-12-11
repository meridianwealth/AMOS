"""R-CL1114-1 section 22: the S7a `stale` ADJ rows a candidate applies by `witness_step`, read bar
by bar. Replays mc_f70_data_acts.part_s7's world loop (same rng order) with the candidate injected.
argv: candidate path, seed. Design read, SEEN seed only."""
import importlib.util, math, random, sys
ROOT = r"C:\dev\AdaptiveApex\wt-A7"
sys.path.insert(0, ROOT)
import adaptive_apex.series as pkg
spec = importlib.util.spec_from_file_location("adaptive_apex.series.split_adjust", sys.argv[1])
m = importlib.util.module_from_spec(spec); sys.modules[spec.name] = m; spec.loader.exec_module(m)
pkg.split_adjust = m
from adaptive_apex.data_vendors import market_data as md
md.NON_US_ADJUSTED_DEFAULT = False
spec = importlib.util.spec_from_file_location("gate", ROOT + r"\scripts\mc_f70_data_acts.py")
g = importlib.util.module_from_spec(spec); spec.loader.exec_module(g)
sa = g.sa
seed = int(sys.argv[2])
rng = random.Random(seed ^ 0x5EA3)
k = 900_000
B = g.BARS_PER_DAY
for sigma in g.SIGMAS:
    for ratio in g.S7_RATIOS:
        for rep in range(g.REPS):
            k += 1
            dates, clean = g._world(seed, k, sigma, "intraday")
            e = B * rng.randrange(300 // B, (g.N_BARS - 300) // B)
            wit = g.WITNESS_FROM(dates, [p * ratio if i < e else p for i, p in enumerate(clean)],
                                 clean, e, rep)
            rec = g._record(dates, e, ratio)
            days = sorted({d[:10] for d in dates})
            d0 = days.index(dates[e][:10])
            px = list(clean)
            stale_at = e + B - 1
            px[stale_at] = px[e - 1]
            for n in g.S7_DAYS:
                cut = e + n * B
                for lag in g.S7_LAGS:
                    wend = days[d0 + n - 1 - lag] if n - 1 - lag >= 0 else days[d0 - 1]
                    w = {d: v for d, v in wit.items() if d <= wend}
                    r = sa.adjust("PLANT.US", list(zip(dates[:cut], px[:cut])), [rec],
                                  witness=w).readings[0]
                    if r.verdict == sa.APPLIED and r.by == sa.BY_WITNESS_STEP:
                        print(f"sigma {sigma} ratio {ratio} rep {rep} n {n} lag {lag} bar {r.bar} "
                              f"e {math.log(rec.factor):.4f} div {rep % 2}")
                        for dd in days[d0 - 2: d0 + 2]:
                            bars = [(t[11:], round(p, 4)) for t, p in zip(dates[:cut], px[:cut])
                                    if t[:10] == dd]
                            print("  ", dd, "wit", round(w.get(dd, float('nan')), 4), bars)
