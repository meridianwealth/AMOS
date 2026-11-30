"""R-CL880-1, step 3 of the four steps: the survivors re-broken on our stores (session A9, 2026-11-30).

    py -3.14 -W ignore research/measure_rcl880_1_step3.py --live C:/dev/AdaptiveApex/Adaptive_Apex_OneClick_Prod \
        --as-of 2026-11-29 --record-in <the step-1 record> [--walk-sample 20] [--seed 20261130]

READ-ONLY on the live tree (the same stores step 1 reads; never a fetch). It reads the forward record step 1
wrote (`research/measure_rcl880_1_options.py --record-out`), whose sha256 it prints, and writes its summary to
`artifacts/rcl880_1_options/step3_<as-of>[_seed<k>].json` through `gate_report.write_record`.

  A5  the minimum detectable separation of the built reading (A2) at its own dates: the standard error is
      recovered from the reading as |mean| / |t|, and MDS = (1.96 + 0.84) x se (80% power, Cohen 1988).
  A6  the cell as the unit: each walked cell's mean forward return a bar, refused minus passed, with a
      standard error clustered by verdict date (CR1, Cameron and Miller 2015); cells of 20+ returns only.
  A7  how many walked cells sit near each door's threshold: |value - threshold| / |threshold| <= 0.10 and
      <= 0.25, by side; the reading cannot run where these are a handful.
  B5  the short walk: for a seeded sample of walked cells, follow() on the series truncated to start K bars
      before the cell's last consumed bar (K in 250, 500, 1000, 2000), against the full walk; the forward
      returns must be EQUAL (max absolute difference reported), and the time of each.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import math
import pathlib
import random
import sys
import time

REPO = pathlib.Path(__file__).resolve().parents[1]
if str(REPO) not in sys.path:
    sys.path.insert(0, str(REPO))

from adaptive_apex.health import forward_separation as FS  # noqa: E402
from adaptive_apex.health import gate_measurement as GM  # noqa: E402

R24 = 20261130                 # seed, chosen a priori (the step's date)
FLOOR = GM.MEASUREMENT_FLOOR   # 20, H45's ruled floor
Z80 = 1.96 + 0.84              # two-sided 95% and 80% power (Cohen 1988)
WINDOWS = (250, 500, 1000, 2000)   # chosen a priori: spans one to eight trading years


def _mean(xs):
    return sum(xs) / len(xs)


def a5(record_sep):
    out = {}
    for g, s in record_sep.items():
        t, m = s.get("t"), s.get("mean_diff_per_bar")
        if s.get("state") != "MEASURED" or not t or m is None:
            out[g] = {"state": s.get("state"), "dates": s.get("dates")}
            continue
        se = abs(m) / abs(t)
        out[g] = {"state": "MEASURED", "dates": s["dates"], "mean_bps": m * 1e4, "se_bps": se * 1e4,
                  "mds_bps": Z80 * se * 1e4,
                  "dates_for_observed_at_80pct": math.ceil(s["dates"] * (Z80 * se / abs(m)) ** 2)}
    return out


def a6(cells, gate):
    side = {True: [], False: []}
    for c in cells:
        p = (c.get("passed") or {}).get(gate)
        xs = [x for _, x in (c.get("forward") or []) if x is not None and math.isfinite(x)]
        if p is None or len(xs) < FLOOR:
            continue
        side[bool(p)].append((str(c.get("verdict_on")), _mean(xs)))
    nr, npass = len(side[False]), len(side[True])
    if nr < FLOOR or npass < FLOOR:
        return {"state": "UNMEASURED", "refused_cells": nr, "passed_cells": npass}
    # difference of means as an OLS of the cell mean on a refused indicator; CR1 errors by verdict date
    ys = [(1.0, y) for _, y in side[False]] + [(0.0, y) for _, y in side[True]]
    ds = [d for d, _ in side[False]] + [d for d, _ in side[True]]
    n = len(ys)
    xbar = sum(x for x, _ in ys) / n
    ybar = sum(y for _, y in ys) / n
    sxx = sum((x - xbar) ** 2 for x, _ in ys)
    b = sum((x - xbar) * (y - ybar) for x, y in ys) / sxx
    a = ybar - b * xbar
    clus = {}
    for (x, y), d in zip(ys, ds):
        clus[d] = clus.get(d, 0.0) + (x - xbar) * (y - a - b * x)
    G = len(clus)
    v = sum(s * s for s in clus.values()) / (sxx * sxx)
    v *= (G / (G - 1)) * ((n - 1) / (n - 2)) if G > 1 else float("nan")
    se = math.sqrt(v) if v > 0 else float("nan")
    return {"state": "MEASURED", "refused_cells": nr, "passed_cells": npass, "clusters": G,
            "diff_bps": b * 1e4, "se_bps": se * 1e4, "t": b / se if se else None,
            "mds_bps": Z80 * se * 1e4}


def a7(cells, verdicts):
    by = {(str(v.get("strategy_id")), str(v.get("instrument"))): v for v in verdicts}
    out = {}
    for c in cells:
        if len([1 for _, x in (c.get("forward") or []) if x is not None]) < FLOOR:
            continue
        v = by.get((str(c.get("strategy_id")), str(c.get("instrument"))))
        for g, dv in ((v or {}).get("g1_door_values") or {}).items():
            val, thr = dv.get("value"), dv.get("threshold")
            o = out.setdefault(g, {"with_value": 0, "near10": {"refused": 0, "passed": 0},
                                   "near25": {"refused": 0, "passed": 0}})
            if val is None or thr is None or not thr:
                continue
            o["with_value"] += 1
            rel = abs(float(val) - float(thr)) / abs(float(thr))
            side = "passed" if dv.get("state") == "PASSED" else "refused"
            if rel <= 0.10:
                o["near10"][side] += 1
            if rel <= 0.25:
                o["near25"][side] += 1
    return out


def b5(root, verdicts, cells, as_of, k, seed):
    walked = {(str(c.get("strategy_id")), str(c.get("instrument"))) for c in cells
              if len(c.get("forward") or []) >= 5}
    pool = [v for v in verdicts if (str(v.get("strategy_id")), str(v.get("instrument"))) in walked]
    pool.sort(key=lambda v: (str(v.get("strategy_id")), str(v.get("instrument"))))
    sample = random.Random(seed).sample(pool, min(k, len(pool)))
    rows, cache = [], {}
    for v in sample:
        sym = str(v.get("instrument"))
        if sym not in cache:
            cache[sym] = FS.cached_daily(root, sym, as_of)
        ser = cache[sym]
        t0 = time.perf_counter()
        full = FS.follow(v, ser)
        tf = time.perf_counter() - t0
        last = ((v.get("data") or {}).get("consumed") or {}).get("last") or str(v.get("run_on"))[:10]
        idx = max(i for i, b in enumerate(ser) if b[0] <= last)
        f_full = dict((d, x) for d, x in full.get("forward") or [])
        row = {"family": v.get("family"), "instrument": sym, "bars": len(ser), "full_s": round(tf, 2),
               "full_n": len(f_full), "windows": {}}
        for w in WINDOWS:
            start = max(0, idx - w)
            t0 = time.perf_counter()
            short = FS.follow(v, ser[start:])
            ts = time.perf_counter() - t0
            f_s = dict((d, x) for d, x in short.get("forward") or [])
            common = sorted(set(f_full) & set(f_s))
            diff = max((abs(f_full[d] - f_s[d]) for d in common), default=None)
            row["windows"][str(w)] = {"seconds": round(ts, 3), "n": len(f_s), "common": len(common),
                                      "max_abs_diff": diff,
                                      "equal": bool(common) and len(f_s) == len(f_full) and diff is not None
                                      and diff <= 1e-12,
                                      "reason": short.get("reason")}
        rows.append(row)
    summ = {}
    for w in WINDOWS:
        ws = [r["windows"][str(w)] for r in rows]
        summ[str(w)] = {"equal": sum(1 for x in ws if x["equal"]), "of": len(ws),
                        "mean_seconds": round(_mean([x["seconds"] for x in ws]), 3) if ws else None}
    return {"sample": len(rows), "mean_full_seconds": round(_mean([r["full_s"] for r in rows]), 2) if rows else None,
            "by_window": summ, "cells": rows}


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--live", required=True)
    ap.add_argument("--as-of", required=True)
    ap.add_argument("--record-in", required=True)
    ap.add_argument("--walk-sample", type=int, default=20)
    ap.add_argument("--seed", type=int, default=R24)
    a = ap.parse_args(argv)
    root = pathlib.Path(a.live)
    body = pathlib.Path(a.record_in).read_text(encoding="utf-8")
    rec = json.loads(body)
    cells = rec["cells"]
    rows = []
    for s in FS.STORES:
        rows.extend(FS._rows(root / s))
    verdicts = FS.verdicts_of_record(rows)
    sep = {g: FS.separation(cells, g) for g in FS.LIVE_GATES}
    summary = {
        "question": "R-CL880-1", "step": 3, "as_of": a.as_of, "seed": a.seed,
        "record_sha256": hashlib.sha256(body.encode("utf-8")).hexdigest(),
        "A5": a5(sep),
        "A6": {g: a6(cells, g) for g in FS.LIVE_GATES},
        "A7": a7(cells, verdicts),
        "B5": b5(root, verdicts, cells, a.as_of, a.walk_sample, a.seed),
    }
    tag = "" if a.seed == R24 else f"_seed{a.seed}"
    out = REPO / "artifacts" / "rcl880_1_options" / f"step3_{a.as_of}{tag}.json"
    from adaptive_apex.governance.gate_report import write_record
    write_record(json.dumps(summary, indent=1, sort_keys=True) + "\n", out)
    print(json.dumps({k: summary[k] for k in ("A5", "A6", "A7")}, indent=1))
    print(json.dumps({k: v for k, v in summary["B5"].items() if k != "cells"}, indent=1))
    print(out)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
