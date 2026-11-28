"""CL-273 harness: planted (S7, S8, drift) and real-cache measures per
variant, as pre-registered. Usage:
  harness.py planted VARIANT SEED            -> planted_VARIANT_SEED.json
  harness.py drift VARIANT SEED OPEN_MULT K  -> drift_VARIANT_SEED_OM_K.json
  harness.py real VARIANT LAG                -> real_VARIANT_LAG.json
"""
import collections
import contextlib
import json
import math
import os
import random
import sys

REPO = r"C:\dev\AdaptiveApex\Adaptive_Apex_OneClick_Prod"
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "runs")
sys.path.insert(0, REPO)
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import variants as V                                   # noqa: E402
import scripts.mc_f70_data_acts as G                   # noqa: E402
from adaptive_apex.series import split_adjust as sa    # noqa: E402

BPD = G.BARS_PER_DAY


def planted(seed):
    c = collections.Counter()
    rows = G.part_s7(seed)["rows"]
    for r in rows:
        if r["state"] == "ADJ":
            if r["verdict"] == sa.APPLIED or (r["values_changed"] and r["verdict"] != sa.PENDING):
                c["s7_wrong_adjust"] += 1
            c["s7_adj_held"] += r["verdict"] == sa.PENDING
            continue
        if r["ref"] != sa.APPLIED:
            continue
        c["s7_raw_seen"] += 1
        if r["verdict"] == sa.APPLIED and r["bar"] == r["ref_bar"] and r["exact"]:
            c["s7_applied"] += 1
        elif r["verdict"] == sa.PENDING and r["kept"] <= r["ref_index"]:
            c["s7_raw_held"] += 1
        else:
            c["s7_missed"] += 1
            c["s7_missed_read_adjusted"] += r["verdict"] == sa.ALREADY_ADJUSTED
    for r in G.part_s8(seed)["rows"]:
        if r["state"] == "ADJ":
            if r["verdict"] == sa.APPLIED:
                c["s8_wrong_adjust"] += 1
            c["s8_adj_held"] += r["verdict"] == sa.PENDING
            continue
        c["s8_raw_rows"] += 1
        if r["verdict"] == sa.PENDING:
            c["s8_raw_held"] += 1
        elif r["verdict"] == sa.APPLIED:
            c["s8_applied"] += 1
            c["s8_applied_false_step_reported"] += bool(r["steps"])
        else:
            c["s8_missed"] += 1
            c["s8_missed_read_adjusted"] += r["verdict"] == sa.ALREADY_ADJUSTED
    return dict(c)


def drift(seed, om, k):
    """The break test's drift worlds (seam_drift.py's generator, unchanged)."""
    sa.SEAM_MIN_BARS = k
    G.OPEN_MULT = om
    rng = random.Random(seed)
    cnt = collections.Counter()
    kk = 300_000
    for sigma in G.SIGMAS:
        for ratio in (0.5, 1.128, 1.25, 2.0):
            for rep in range(40):
                kk += 1
                dates, clean = G._world(seed, kk, sigma, "intraday")
                e = BPD * rng.randrange(300 // BPD, (G.N_BARS - 300) // BPD)
                wit = G._witness(dates, clean, e, div=(rep % 2 == 1))
                lo, hi = max(0, e - 600), e + 8 * BPD
                D0, C0 = dates[lo:hi], clean[lo:hi]; ee = e - lo
                rec = G._record(D0, ee, ratio)
                for m in (1, 2, 3, 7):
                    keep = [i for i in range(len(D0)) if not (ee + m <= i < ee + BPD)]
                    dk = [D0[i] for i in keep]; ck = [C0[i] for i in keep]
                    days = sorted({d[:10] for d in dk}); d0 = days.index(D0[ee][:10])
                    for state in ("RAW", "ADJ"):
                        px = [p * ratio if (state == "RAW" and i < ee) else p for i, p in enumerate(ck)]
                        ref = sa.adjust("P.US", list(zip(dk, px)), [rec], witness=wit).readings[0]
                        for n, lag in ((1, 0), (2, 1), (3, 2)):
                            last = days[d0 + n - 1]
                            cut = max(i for i, d in enumerate(dk) if d[:10] <= last) + 1
                            wend = days[d0 + n - 1 - lag]
                            w = {d: x for d, x in wit.items() if d <= wend}
                            a = sa.adjust("P.US", list(zip(dk[:cut], px[:cut])), [rec], witness=w)
                            r = a.readings[0]; served = [x for _, x in a.series]
                            if state == "ADJ":
                                if r.verdict == sa.APPLIED or (served != px[:len(served)] and r.verdict != sa.PENDING):
                                    cnt["adj_wrong"] += 1
                                cnt["adj_held"] += r.verdict == sa.PENDING
                                continue
                            if ref.verdict != sa.APPLIED:
                                continue
                            cnt["seen"] += 1
                            ri = dk.index(ref.bar)
                            exact = r.verdict == sa.APPLIED and r.bar == ref.bar and max(
                                abs(math.log(q / c)) for q, c in zip(served, ck)) < 1e-6
                            if exact:
                                cnt["applied"] += 1
                            elif r.verdict == sa.PENDING and len(served) <= ri:
                                cnt["held"] += 1
                            else:
                                cnt["raw_jump"] += 1
                                cnt["wrong_AA"] += r.verdict == sa.ALREADY_ADJUSTED
    return dict(cnt)


def real(lag):
    from adaptive_apex.data_vendors import market_data as md
    md.pair_lock = lambda p, **k: contextlib.nullcontext()
    import scripts.measure_cl243_split_window as M
    rows = M.measure(sa, lag=lag)
    return {"rows": rows, "summary": M.summarise(rows)}


if __name__ == "__main__":
    os.makedirs(OUT, exist_ok=True)
    kind, name = sys.argv[1], sys.argv[2]
    V.install(name)
    if kind == "planted":
        seed = int(sys.argv[3]); res = planted(seed); tag = f"planted_{name}_{seed}"
    elif kind == "drift":
        seed, om, k = int(sys.argv[3]), float(sys.argv[4]), int(sys.argv[5])
        res = drift(seed, om, k); tag = f"drift_{name}_{seed}_{om}_{k}"
    else:
        lag = int(sys.argv[3]); res = real(lag); tag = f"real_{name}_{lag}"
    json.dump(res, open(os.path.join(OUT, tag + ".json"), "w"), indent=1, default=str)
    print(tag, json.dumps(res.get("summary", res))[:300])
