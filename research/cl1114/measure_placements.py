"""R-CL1114-1 section 21: do W5 and S7-`early` ask for different SERVED series,
or only different BAR labels? (section 20's first question)

Both worlds carry a post-split print on D-1's last bar. For each world, the
record is applied by HEAD's own `apply_at` + `misplaced_prints` at each of
two placements - A, the early print's bar (S7 (b)'s, HEAD's full-series
placement), and B, D's first bar (gate 1's C5) - and the served series is
compared, BY DATE, with the true adjusted series. Design measurement on SEEN
seeds only (20261213, 20261214 as the S7 seed); nothing is scored.

Run: py -3.14 research/cl1114/measure_placements.py --out research/cl1114/measure_placements.out.json
"""
from __future__ import annotations

import argparse
import json
import math
import random
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE / "scripts"))

from adaptive_apex.series import split_adjust as SA  # noqa: E402  (HEAD, this tree)
from adaptive_apex.series.seam_repair import apply_at  # noqa: E402
import mc_r_cl1114_1_located_witness as G1  # noqa: E402
import mc_f70_data_acts as F70  # noqa: E402


def serve(dates, px, j, f):
    """HEAD's application at bar j, with its misplaced-print deletion."""
    q = apply_at(px, j, f)
    drop = set(SA.misplaced_prints(dates, q, j, math.log(f)))
    return {d: v for k, (d, v) in enumerate(zip(dates, q)) if k not in drop}, sorted(drop)


def compare(served, truth, dates):
    gaps = [d for d in dates if d not in served]
    wrong = [d for d, v in served.items() if abs(math.log(v / truth[d])) > 1e-6]
    return gaps, wrong


def w5_rows(seed):
    G1.load_shipped()
    out = []
    for ratio in G1.RATIOS:
        for s_q in G1.Q_NOISE:
            rng = random.Random(f"{seed}|{ratio}|{s_q}|placements")
            f = 1.0 / ratio
            for _ in range(50):
                bars, wit, recs, ev_bar, ev_day = G1.world(rng, "W5", ratio, s_q)
                dates = [t for t, _ in bars]
                px = [v for _, v in bars]
                early = dates.index(f"{G1.weekdays(G1.DAYS)[G1.EVENT - 1]} 20:00")
                first = dates.index(ev_bar)
                # truth: every bar before the early print scaled by f; the print and after as printed
                truth = {d: (v * f if k < early else v) for k, (d, v) in enumerate(zip(dates, px))}
                ra = serve(dates, px, early, f)
                rb = serve(dates, px, first, f)
                ga, wa = compare(ra[0], truth, dates)
                gb, wb = compare(rb[0], truth, dates)
                same = ra[0] == rb[0]
                out.append({"ratio": ratio, "s_q": s_q, "A_gaps": ga, "A_wrong": wa,
                            "B_gaps": gb, "B_wrong": wb, "served_equal": same,
                            "B_minus_A": sorted(set(ra[0]) - set(rb[0]))})
    return out


def s7_rows(seed):
    rng = random.Random(seed ^ 0x5EA3)
    out, k = [], 900_000
    for sigma in F70.SIGMAS:
        for ratio in F70.S7_RATIOS:
            for rep in range(F70.REPS):
                k += 1
                dates, clean = F70._world(seed, k, sigma, "intraday")
                e = F70.BARS_PER_DAY * rng.randrange(300 // F70.BARS_PER_DAY,
                                                     (F70.N_BARS - 300) // F70.BARS_PER_DAY)
                px = [p * ratio if i < e - 1 else p for i, p in enumerate(clean)]
                f = 1.0 / ratio
                truth = dict(zip(dates, clean))
                ra = serve(dates, px, e - 1, f)
                rb = serve(dates, px, e, f)
                ga, wa = compare(ra[0], truth, dates)
                gb, wb = compare(rb[0], truth, dates)
                out.append({"sigma": sigma, "ratio": ratio, "A_gaps": ga, "A_wrong": wa,
                            "B_gaps": gb, "B_wrong": wb, "served_equal": ra[0] == rb[0],
                            "B_minus_A": sorted(set(ra[0]) - set(rb[0]))})
    return out


def tally(rows, keys):
    t = {}
    for r in rows:
        key = "|".join(str(r[k]) for k in keys)
        c = t.setdefault(key, {"n": 0, "served_equal": 0, "A_exact": 0, "B_exact": 0,
                               "B_print_deleted": 0, "B_print_wrong": 0, "A_any_gap": 0})
        c["n"] += 1
        c["served_equal"] += r["served_equal"]
        c["A_exact"] += not r["A_gaps"] and not r["A_wrong"]
        c["B_exact"] += not r["B_gaps"] and not r["B_wrong"]
        c["B_print_deleted"] += bool(r["B_gaps"])
        c["B_print_wrong"] += bool(r["B_wrong"])
        c["A_any_gap"] += bool(r["A_gaps"])
    return t


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--w5-seed", type=int, default=20261213)
    ap.add_argument("--s7-seed", type=int, default=20261214)
    ap.add_argument("--out", required=True)
    a = ap.parse_args(argv)
    w5 = w5_rows(a.w5_seed)
    s7 = s7_rows(a.s7_seed)
    res = {"w5_seed": a.w5_seed, "s7_seed": a.s7_seed,
           "w5": tally(w5, ("ratio", "s_q")), "s7": tally(s7, ("sigma", "ratio")),
           "w5_examples": [r for r in w5 if r["B_wrong"] or r["A_gaps"] or r["A_wrong"]][:5],
           "s7_examples": [r for r in s7 if r["B_wrong"] or r["A_gaps"] or r["A_wrong"]][:5]}
    for part in ("w5", "s7"):
        tot = {k: sum(c[k] for c in res[part].values()) for k in next(iter(res[part].values()))}
        res[part + "_total"] = tot
        print(part, json.dumps(tot))
    from adaptive_apex.governance.gate_report import write_record
    write_record(json.dumps(res, indent=1, sort_keys=True) + "\n", a.out)


if __name__ == "__main__":
    main()
