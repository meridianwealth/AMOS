"""F216 / CL-777 wave 4, amendment 1: the duplicate door `run_rule_bench` could not read for a sub-day-only rule, and
the family false pass for each bench ADMIT.

    py -3.14 scripts/measure_cl777_wave4_overlap.py [--write]

The excess phi of `abnormal_day_momentum` is recomputed as `run_rule_bench.bench_family` computes it, with the null
worlds stamped at the cell's own interval (the bench's are daily, on which a sub-day-only rule never holds). Reads the
bench's own records and seeded worlds only: no store and no return of a rule. NOT a decision path; it writes a record
a building session reads. Pre-registered in `artifacts/rule_programme_wave4_2026-11-20/preregistration_amendment_1.md`.

DETERMINISM: seeded by the bench's own seeds; no clock is read.
"""
from __future__ import annotations

import datetime as dt
import json
import math
import os
import statistics
import sys

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, REPO)

from adaptive_apex.research import rule_bench as rb  # noqa: E402
from adaptive_apex.research import rule_library as rl  # noqa: E402

OUT = os.path.join(REPO, "artifacts", "rule_programme_wave4_2026-11-20")
FAMILY = "abnormal_day_momentum"
_STEP = {"8h": 480, "4h": 240, "1h": 60}
_FX_DAYS = 252.0
ADMITS = (("abnormal_rise_fx", "1d"), ("abnormal_rise_fx", "8h"), ("abnormal_day_momentum", "8h"))


def _record(fam: str, interval: str) -> dict:
    with open(os.path.join(OUT, "bench", f"{fam}__fx__{interval}.json"), encoding="utf-8") as fh:
        return json.load(fh)


def stamped(world, interval: str):
    t0 = dt.datetime(2020, 1, 1)
    return [((t0 + dt.timedelta(minutes=_STEP[interval] * k)).strftime("%Y-%m-%d %H:%M"), v)
            for k, (_d, v) in enumerate(world)]


def null_phis(interval: str, book, vol_bar: float, seed: int) -> dict:
    import scripts.run_rule_bench as b
    import scripts.run_specifications as rs
    rule = rl.CANDIDATES[FAMILY]
    for fam, r in rl.CANDIDATES.items():
        rs.SINGLE.setdefault(fam, r.fn)
        rs.GRIDS.setdefault(fam, ([dict(g) for g in r.grid], dict(r.candidate)))
    cand = {**rule.candidate, "symbol": "NULL", "interval": interval}
    rows = {f: [] for f in book}
    held = []
    # A 63-day window is 63 * bars-a-day bars: the world must be long enough to hold after it.
    bars = max(b.NULL_BARS, (63 + 200) * rl._BARS_PER_DAY[interval] + rs.WARMUP)
    for w in rb.null_worlds(bars, worlds=b.NULL_WORLDS, seed=seed, vol=vol_bar):
        w = stamped(w, interval)
        mine = rb.positions(rule.fn, w, cand, warmup=rs.WARMUP)
        held.append(sum(mine))
        for f in book:
            p = rs.GRIDS[f][1]
            if f in rl.CANDIDATES:
                p = {**p, "symbol": "NULL", "interval": interval}
            got = rb.phi(mine, rb.positions(rs.SINGLE[f], w, p, warmup=rs.WARMUP))
            if got is not None:
                rows[f].append(got)
    return {"null": {f: statistics.median(v) for f, v in rows.items() if v}, "bars": bars, "held_bars": held}


def overlap(interval: str) -> dict:
    import scripts.run_rule_bench as b
    rec = _record(FAMILY, interval)
    vols = [rec["instruments"][s]["annual_vol"] for s in rec["instruments"]]
    vol_bar = statistics.median(vols) / math.sqrt(_FX_DAYS * rl._BARS_PER_DAY[interval])
    got = null_phis(interval, rec["book"], vol_bar, b.SEEDS[0])
    excess = rb.excess_overlap(rec["median_phi"], got["null"])
    known = {k: v for k, v in excess.items() if v is not None}
    nearest = max(known, key=known.get) if known else None
    return {"interval": interval, "bench_verdict": rec["verdict"], "book": rec["book"],
            "median_phi": rec["median_phi"], "null_phi": {k: round(v, 3) for k, v in got["null"].items()},
            "null_bars": got["bars"], "null_held_bars": got["held_bars"],
            "max_excess_phi": None if nearest is None else round(known[nearest], 3), "nearest": nearest,
            "duplicate": None if nearest is None else known[nearest] >= rb.DUPLICATE_PHI}


def door(fam: str, interval: str, phis: dict) -> dict:
    """`mc_cl577_rule_programme._door_inputs`' reading, on this wave's records. Both rules are theme momentum."""
    from adaptive_apex.research import shape_family_map as sfm
    rec = _record(fam, interval)
    theme = rl.CANDIDATES[fam].theme
    book = [f for f in rec["book"] if f != fam]
    same = [f for f in book if sfm.FAMILY_THEME.get(f) == theme
            or (f in rl.CANDIDATES and rl.CANDIDATES[f].theme == theme)]
    vals = sorted(phis[f] for f in same if phis.get(f) is not None)
    rho = round(max(0.25, vals[len(vals) // 2] if vals else 0.0), 3)
    out = {"family": fam, "cell": f"fx {interval}", "theme": theme, "k_old": len(same),
           "others": len(book) - len(same), "rho_new_old": rho, "seeds": {}}
    import scripts.run_rule_bench as b
    for seed in b.SEEDS:
        got = rb.family_false_pass(k_old=max(len(same), 1), k_new=1, others=len(book) - len(same), rho_old=0.45,
                                   rho_new_old=rho, rho_new_new=0.37, rho_other=0.20, seed=seed, reps=rb.DOOR_REPS)
        out["seeds"][str(seed)] = got
    out["clears"] = all(g["clears"] for g in out["seeds"].values())
    return out


def main(argv=None) -> int:
    write = "--write" in (argv if argv is not None else sys.argv[1:])
    result = {"overlap": {iv: overlap(iv) for iv in ("8h", "4h", "1h")}, "door": []}
    for fam, iv in ADMITS:
        result["door"].append(door(fam, iv, _record(fam, iv)["median_phi"]))
    for iv, o in result["overlap"].items():
        print(f"overlap {FAMILY} fx {iv}: max excess phi {o['max_excess_phi']} ({o['nearest']}), "
              f"duplicate {o['duplicate']}, null held bars {o['null_held_bars']}")
    for d in result["door"]:
        print(f"door {d['family']} {d['cell']}: k_old {d['k_old']}, others {d['others']}, rho {d['rho_new_old']}, "
              f"clears {d['clears']}")
    if write:
        from adaptive_apex.governance import gate_report
        gate_report.write_record(json.dumps(result, indent=1, sort_keys=True, default=str),
                                 os.path.join(OUT, "overlap_abnormal_day_momentum.json"))
    return 0


if __name__ == "__main__":
    sys.exit(main())
