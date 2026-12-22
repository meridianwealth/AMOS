r"""CL-1522 step 1: where does the F70 gate's POSITIONAL exactness (zip(a.series, clean))
read a by-date-exact application as inexact, with LOCATED_STEP on?

Loads scripts/mc_f70_data_acts.py as it is in this tree, applies its main() pin
(NON_US_ADJUSTED_DEFAULT False), turns the step on in-process (the switch is parked:
research/data/R-CL1520/switch_unlanded.patch), and re-reads part_s's RAW APPLIED rows
three ways: positional (the gate today), by date over the bars served, and by date with
the missing bars required to equal the reading's declared `dropped`. part_s9 is counted
through a wrapper on split_adjust.adjust (applications that declared a deletion).

    py -3.14 research/cl1522/measure_step1.py --seed 20270303 [--step off]
"""
from __future__ import annotations
import argparse, importlib.util, json, math, random, sys
from pathlib import Path

HERE = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(HERE))


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--seed", type=int, required=True)
    ap.add_argument("--step", default="on")
    a = ap.parse_args(argv)
    spec = importlib.util.spec_from_file_location("mc_f70_cl1522", HERE / "scripts" / "mc_f70_data_acts.py")
    g = importlib.util.module_from_spec(spec); sys.modules[spec.name] = g; spec.loader.exec_module(g)
    from adaptive_apex.series import split_adjust as sa
    from adaptive_apex.data_vendors import market_data as md
    md.NON_US_ADJUSTED_DEFAULT = False
    sa.LOCATED_STEP = a.step == "on"
    seed = a.seed
    # part_s, its loop as in the gate, with three exactness readings
    rng = random.Random(seed)
    rows = []
    k = 0
    for shape in ("daily", "intraday"):
      for sigma in g.SIGMAS:
        for ratio in g.RATIOS:
            for rep in range(g.REPS):
                k += 1
                dates, clean = g._world(seed, k, sigma, shape)
                if shape == "intraday":
                    e = g.BARS_PER_DAY * rng.randrange(300 // g.BARS_PER_DAY, (g.N_BARS - 300) // g.BARS_PER_DAY)
                    event_sd = sigma * g.OPEN_MULT
                else:
                    e = rng.randrange(300, g.N_BARS - 300)
                    event_sd = sigma
                raw = [p * ratio if i < e else p for i, p in enumerate(clean)]
                wit = g._witness(dates, clean, e, div=(rep % 2 == 1)) if shape == "intraday" else None
                for state, px in (("RAW", raw), ("ADJ", clean)):
                    for off in g.OFFSETS[shape]:
                        bar = e + off * (g.BARS_PER_DAY if shape == "intraday" else 1)
                        rec = g._record(dates, bar, ratio)
                        ad = sa.adjust("PLANT.US", list(zip(dates, px)), [rec],
                                       witness=(g.WITNESS_FROM(dates, raw, clean, e, rep) if wit is not None else None))
                        r0 = ad.readings[0]
                        if not (state == "RAW" and r0.verdict == sa.APPLIED):
                            continue
                        pos = max(abs(math.log(p / c)) for (_, p), c in zip(ad.series, clean)) < 1e-6
                        cd = dict(zip(dates, clean))
                        bydate_err = max(abs(math.log(p / cd[d])) for d, p in ad.series)
                        bydate = bydate_err < 1e-6
                        served = {d for d, _ in ad.series}
                        last = ad.series[-1][0] if ad.series else None
                        missing = [d for d in dates if d not in served and (last is None or d <= last)]
                        declared = sorted(x for rr in ad.readings for x in rr.dropped)
                        rows.append({"k": k, "shape": shape, "sigma": sigma, "ratio": ratio, "off": off,
                                     "by": r0.by, "z_nominal": round(abs(math.log(ratio)) / event_sd, 2),
                                     "pos": pos, "bydate": bydate, "bydate_err": bydate_err,
                                     "missing": missing, "declared": declared,
                                     "tail_cut": len(ad.series) < len(dates)})
    # part_s9 through a wrapper: applications that declared a deletion
    real = sa.adjust
    s9 = {"applied": 0, "applied_with_drop": 0, "drops": []}
    def wrap(*aa, **kk):
        out = real(*aa, **kk)
        r0 = out.readings[0] if out.readings else None
        if r0 is not None and r0.verdict == sa.APPLIED:
            s9["applied"] += 1
            if r0.dropped:
                s9["applied_with_drop"] += 1
                s9["drops"].append([r0.bar, r0.by, list(r0.dropped)])
        return out
    sa.adjust = wrap
    j9 = g.judge_s9(g.part_s9(seed))
    sa.adjust = real
    diff = [r for r in rows if r["pos"] != r["bydate"]]
    undeclared = [r for r in rows if sorted(r["missing"]) != r["declared"]]
    out = {"seed": seed, "step": a.step, "part_s_raw_applied": len(rows),
           "pos_inexact": sum(not r["pos"] for r in rows),
           "bydate_inexact": sum(not r["bydate"] for r in rows),
           "pos_ne_bydate": len(diff), "with_drop": sum(bool(r["declared"]) for r in rows),
           "missing_ne_declared": len(undeclared),
           "diff_rows": diff[:10], "inexact_rows": [r for r in rows if not r["bydate"]][:5], "undeclared_rows": undeclared[:5],
           "s9": {"S9": j9["S9"], **{k_: v for k_, v in s9.items() if k_ != "drops"}, "drops": s9["drops"][:10]}}
    print(json.dumps(out, default=str))

if __name__ == "__main__":
    main()
