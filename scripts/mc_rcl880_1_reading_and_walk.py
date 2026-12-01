"""R-CL880-1 step 4 gate: does A5's minimum detectable separation mean what it says, and does B5's short
walk equal the full walk family by family? (session A9, 2026-11-30; pre-registered in
research/R-CL880-1-forward-reading-ask.md section 4, committed with this script BEFORE its first run.)

    py -3.14 -W ignore scripts/mc_rcl880_1_reading_and_walk.py plants [--seed N]
    py -3.14 -W ignore scripts/mc_rcl880_1_reading_and_walk.py live --live <live root> --as-of 2026-11-29 \
        --record-in <the step-1 record>

plants (synthetic, no store read):
  K1  the census catches a window that changes positions: the SHIPPED forward_separation.follow on a seeded
      synthetic series, with the engine's position function replaced by a PATH-DEPENDENT one (long when the
      close is above the series' FIRST close) must read WINDOW_DIFFERS at 500 bars (RED plant); the twin, a
      bounded lookback (long when the close is above the close 20 bars back), must read EQUAL (green).
  K2  A5's figure is calibrated: synthetic records read through the SHIPPED forward_separation.separation;
      at a true separation of 0 the share of runs reading a separation is at most 0.08; at a true
      separation equal to the median MDS (2.8 x se) of the null runs, the share detected is 0.70 to 0.90.
live (read-only on the live tree, the step-1 record):
  K3  per family, every walked cell's 500-bar walk equals the record's full walk; a cell that differs is
      re-walked full on today's cache, and is WINDOW_DIFFERS only if the full walk still differs from the
      short one (else SERIES_MOVED, which is no fault of the window).
  K4  the short-walk census's time, projected to all 3,393 judged cells (x 3,393 / walked).

Round 3 (note section 8, pre-registration 00a0cd23): this file committed ALONE after that commit and before
any round-3 run; `plants --round 3` runs K1b and K2 together, `live --round 3` writes live_round3_<as-of>.

Round 4 (F230 / CL-1016, note section 9, pre-registered before this edit was committed and before any
round-4 run): rounds 1-3 ran in a worktree, where the rules' aux reads resolved against the HOSTING tree's
frozen artifacts/*_raw.csv (last rows 2026-08-24/25), not the --live root's data/aux. Every leg now reads
aux through `t0_parity.bound_aux(<live root>)` (the live leg) or `t0_parity.hermetic_aux` (the plants,
a synthetic price family that reads none). `live --round 4 --record-out <corrected record>` re-walks ONLY
the aux-fed cells (family_scope.AUX_FED_FAMILIES) on live aux and writes live_round4_<as-of>:
  K5  per aux-fed family, the full walk on live aux against the 500-bar walk on live aux (K3's rule:
      WINDOW_DIFFERS 0 and NO_ROW 0 to adopt), and AUX_MOVED, the cells whose full walk on live aux
      differs from the record's (the size of the defect); the corrected record (aux cells' forwards
      replaced) is written to --record-out, for step 1's options to be re-read with
      research/measure_rcl880_1_options.py --record-in.
"""
from __future__ import annotations

import argparse
import json
import math
import pathlib
import random
import statistics
import sys
import time

REPO = pathlib.Path(__file__).resolve().parents[1]
if str(REPO) not in sys.path:
    sys.path.insert(0, str(REPO))

from adaptive_apex.health import forward_separation as FS  # noqa: E402

R24 = 20261111              # the estate's fixed seed (R24); the fresh seed is passed with --seed
FRESH = 20261202            # chosen a priori, used by nothing before this gate
WINDOW = 500                # step 3's recommendation (section 3.5)
SERIES_BARS = 3000
Z80 = 1.96 + 0.84
NULL_RUNS = 400
DATES, CELLS_A_SIDE, SIGMA = 30, 25, 0.02    # a synthetic record: chosen a priori, near today's MEASURED shape
JUDGED_TOTAL = 3393                          # step 1's cells_total


# ------------------------------------------------------------------ the census (shared by K1 and K3)

def compare(full_fwd, short_fwd, tol=1e-12):
    f, s = dict((d, x) for d, x in full_fwd or []), dict((d, x) for d, x in short_fwd or [])
    if not f and not s:
        return "BOTH_EMPTY"
    if set(f) != set(s):
        return "DIFFERS"
    return "EQUAL" if max(abs(f[d] - s[d]) for d in f) <= tol else "DIFFERS"


def short_walk(row, series, window=WINDOW):
    last = ((row.get("data") or {}).get("consumed") or {}).get("last") or str(row.get("run_on"))[:10]
    idx = max(i for i, b in enumerate(series) if b[0] <= last)
    return FS.follow(row, series[max(0, idx - window):])


# ------------------------------------------------------------------ K1

def _synthetic_series(rng, n=SERIES_BARS):
    import datetime as dt
    d0, px, out = dt.date(2010, 1, 4), 100.0, []
    k = 0
    while len(out) < n:
        day = d0 + dt.timedelta(days=k)
        k += 1
        if day.weekday() >= 5:
            continue
        px *= math.exp(rng.gauss(0.0002, 0.012))
        out.append((day.isoformat(), px))
    return out


def k1(seed):
    import scripts.run_specifications as rs
    from adaptive_apex.research import pit_replay as PR
    from adaptive_apex.testing import averaged_position as AP
    rng = random.Random(seed)
    series = _synthetic_series(rng)
    last_i = SERIES_BARS - 40
    row = {"strategy_id": "SYN-PLANT", "family": "rsi2_trend", "instrument": "SYN", "interval": "1d",
           "run_on": series[last_i][0], "data": {"consumed": {"last": series[last_i][0]}},
           "cost": {"round_trip_bps": 20.0}, "judged_object": None, "g1_doors": {}, "g1_state": "FAILED"}

    def path_dependent(family, params, ser):
        return [1.0 if ser[i][1] > ser[0][1] else 0.0 for i in range(rs.WARMUP, len(ser))]

    def bounded(family, params, ser):
        return [1.0 if ser[i][1] > ser[i - 20][1] else 0.0 for i in range(rs.WARMUP, len(ser))]

    # 2026-11-30 correction (note section 4, dated): the first run stubbed AP.derived_params to {}, and the
    # engine read params["entry"] and raised on both walks (KeyError), so K1 never compared anything. The
    # real derived_params is used now; it reads no store for a synthetic instrument. No bar moved.
    orig_pos, orig_dp = PR.judged_positions, AP.derived_params
    out = {}
    try:
        for name, fn in (("plant_path_dependent", path_dependent), ("twin_bounded_lookback", bounded)):
            PR.judged_positions = fn
            full = FS.follow(row, series)
            short = short_walk(row, series)
            out[name] = {"verdict": compare(full.get("forward"), short.get("forward")),
                         "full_n": len(full.get("forward") or []), "short_n": len(short.get("forward") or []),
                         "reason": full.get("reason") or short.get("reason")}
    finally:
        PR.judged_positions, AP.derived_params = orig_pos, orig_dp
    ok = (out["plant_path_dependent"]["verdict"] == "DIFFERS"
          and out["twin_bounded_lookback"]["verdict"] == "EQUAL")
    return {"seed": seed, "cases": out, "pass": ok}


def k1b(seed):
    """ROUND 2 (note section 6, pre-registered before this ran): the fault planted in the layer the walk
    reads. replay_window takes its equity from the paper engine (`PR.step_paper`), not from `positions`
    (round 1's inert plant). Here the engine itself is replaced: a path-dependent engine (long when the
    close is above the FIRST close of the series it is handed) must read DIFFERS; a bounded-lookback engine
    (long when above the close 20 bars back) must read EQUAL. The plant also verifies its own fault
    occurred: the two walks' positions must differ on at least one forward bar, else it reads PLANT_INERT."""
    from adaptive_apex.research import pit_replay as PR
    rng = random.Random(seed)
    series = _synthetic_series(rng)
    last_i = SERIES_BARS - 40
    row = {"strategy_id": "SYN-PLANT", "family": "rsi2_trend", "instrument": "SYN", "interval": "1d",
           "run_on": series[last_i][0], "data": {"consumed": {"last": series[last_i][0]}},
           "cost": {"round_trip_bps": 20.0}, "judged_object": None, "g1_doors": {}, "g1_state": "FAILED"}

    def engine(rule):
        def step(state, tele, *, strategy_id, family, instrument, params, series, cost_side, start_after):
            # 2026-11-30 correction (note section 6, dated): replay_window reads r["trades"] as well as
            # r["equity_points"]; the first round-2 run omitted it (KeyError: 'trades'). No bar moved.
            pts, eq, pos_prev, trades = [], 1.0, 0.0, []
            for i in range(1, len(series)):
                d = series[i][0]
                pos = 1.0 if rule(series, i - 1) else 0.0          # causal: decided on the prior close
                if d <= start_after:
                    pos_prev = pos
                    continue
                if not pts:
                    pts.append({"date": series[i - 1][0], "equity": eq})
                eq *= 1.0 + pos * (series[i][1] / series[i - 1][1] - 1.0) - abs(pos - pos_prev) * cost_side
                if pos != pos_prev:
                    trades.append({"date": d, "position": pos})
                pos_prev = pos
                pts.append({"date": d, "equity": eq, "position": pos})
            return {"equity_points": pts, "trades": trades}
        return step

    rules = {"plant_path_dependent": lambda s, i: s[i][1] > s[0][1],
             "twin_bounded_lookback": lambda s, i: i >= 20 and s[i][1] > s[i - 20][1]}
    orig, orig_avg = PR.step_paper, PR.step_paper_averaged
    out = {}
    try:
        for name, rule in rules.items():
            PR.step_paper = PR.step_paper_averaged = engine(rule)   # a station takes the averaged engine
            full = FS.follow(row, series)
            short = short_walk(row, series)
            idx = last_i
            start = max(0, idx - WINDOW)
            sub = series[start:]
            pos_full = [rule(series, i) for i in range(idx, len(series) - 1)]
            pos_short = [rule(sub, i - start) for i in range(idx, len(series) - 1)]
            occurred = sum(1 for a, b in zip(pos_full, pos_short) if a != b)
            v = compare(full.get("forward"), short.get("forward"))
            out[name] = {"verdict": v, "positions_differ_on": occurred,
                         "full_n": len(full.get("forward") or []), "short_n": len(short.get("forward") or []),
                         "reason": full.get("reason") or short.get("reason")}
    finally:
        PR.step_paper, PR.step_paper_averaged = orig, orig_avg
    p, t = out["plant_path_dependent"], out["twin_bounded_lookback"]
    if p["positions_differ_on"] == 0:
        p["verdict"] = "PLANT_INERT"
    ok = p["verdict"] == "DIFFERS" and t["verdict"] == "EQUAL" and t["full_n"] > 0
    return {"seed": seed, "round": 2, "cases": out, "pass": ok}


# ------------------------------------------------------------------ K2

def _record(rng, delta):
    dates = [f"2026-01-{i + 1:02d}" for i in range(DATES)]
    cells = []
    for side, mu in ((False, delta), (True, 0.0)):        # False = refused, carrying the true separation
        for _ in range(CELLS_A_SIDE):
            cells.append({"passed": {"g": side}, "forward": [[d, rng.gauss(mu, SIGMA)] for d in dates]})
    return cells


def k2(seed):
    rng = random.Random(seed)
    null = [FS.separation(_record(rng, 0.0), "g", floor=20) for _ in range(NULL_RUNS)]
    false = sum(1 for s in null if s["state"] == "MEASURED" and s["reading"] != "no separation at the 95% level")
    ses = [abs(s["mean_diff_per_bar"]) / abs(s["t"]) for s in null if s.get("t")]
    mds = Z80 * statistics.median(ses)
    alt = [FS.separation(_record(rng, mds), "g", floor=20) for _ in range(NULL_RUNS)]
    hit = sum(1 for s in alt if s["state"] == "MEASURED" and s["reading"].startswith("REFUSED cells did BETTER"))
    fr, dr = false / NULL_RUNS, hit / NULL_RUNS
    return {"seed": seed, "null_false_rate": fr, "mds": mds, "detection_at_mds": dr,
            "pass": fr <= 0.08 and 0.70 <= dr <= 0.90}


# ------------------------------------------------------------------ K3 / K4

def live(root, as_of, record_in):
    from adaptive_apex.testing import t0_parity as T0
    with T0.bound_aux(root):            # CL-1016: the rules read root's aux, not this tree's frozen copies
        return _live(root, as_of, record_in)


def live_aux(root, as_of, record_in, record_out):
    """Round 4 (K5, note section 9): the aux-fed cells only, re-walked on the live root's aux."""
    from adaptive_apex.research import family_scope as fsc
    from adaptive_apex.testing import t0_parity as T0
    rec = json.loads(pathlib.Path(record_in).read_text(encoding="utf-8"))
    rows = []
    for s in FS.STORES:
        rows.extend(FS._rows(root / s))
    by = {(str(v.get("strategy_id")), str(v.get("instrument"))): v for v in FS.verdicts_of_record(rows)}
    cache, fam, secs, cells = {}, {}, 0.0, []
    import scripts.run_specifications as rs
    with T0.bound_aux(root) as bound:
        aux_paths = [str(p) for p in rs._aux_paths()]
        for c in rec["cells"]:
            if c.get("family") not in fsc.AUX_FED_FAMILIES:
                cells.append(c)
                continue
            f = fam.setdefault(str(c.get("family")), {"cells": 0, "walked_live": 0, "EQUAL": 0,
                                                      "WINDOW_DIFFERS": 0, "NO_ROW": 0, "AUX_MOVED": 0,
                                                      "EMPTY_ON_LIVE": 0})
            f["cells"] += 1
            v = by.get((str(c.get("strategy_id")), str(c.get("instrument"))))
            if v is None:
                f["NO_ROW"] += 1
                cells.append(c)
                continue
            sym = str(v.get("instrument"))
            if sym not in cache:
                cache[sym] = FS.cached_daily(root, sym, as_of)
            full = FS.follow(v, cache[sym])
            t0 = time.perf_counter()
            short = short_walk(v, cache[sym])
            secs += time.perf_counter() - t0
            cells.append(full)
            # round 5 (note section 12): a cell empty on both records did not move (section 11's over-count)
            if compare(c.get("forward"), full.get("forward")) not in ("EQUAL", "BOTH_EMPTY"):
                f["AUX_MOVED"] += 1
            if not full.get("forward"):
                f["EMPTY_ON_LIVE"] += 1
                continue
            f["walked_live"] += 1
            f["EQUAL" if compare(full.get("forward"), short.get("forward")) == "EQUAL"
              else "WINDOW_DIFFERS"] += 1
    corrected = dict(rec, cells=cells, corrected_by="CL-1016 round 4: aux-fed cells re-walked on " + bound)
    from adaptive_apex.governance.gate_report import write_record
    write_record(json.dumps(corrected, sort_keys=True) + "\n", pathlib.Path(record_out))
    adopt = sorted(k for k, f in fam.items()
                   if f["WINDOW_DIFFERS"] == 0 and f["NO_ROW"] == 0 and f["walked_live"] > 0)
    return {"aux_root": bound, "aux_paths": aux_paths, "families": fam,
            "aux_families_adopting_window": adopt, "short_walk_seconds": round(secs, 1),
            "record_out": str(record_out)}


def _live(root, as_of, record_in):
    rec = json.loads(pathlib.Path(record_in).read_text(encoding="utf-8"))
    rows = []
    for s in FS.STORES:
        rows.extend(FS._rows(root / s))
    by = {(str(v.get("strategy_id")), str(v.get("instrument"))): v for v in FS.verdicts_of_record(rows)}
    cache, fam, secs, walked = {}, {}, 0.0, 0
    for c in rec["cells"]:
        if not c.get("forward"):
            continue
        walked += 1
        v = by.get((str(c.get("strategy_id")), str(c.get("instrument"))))
        f = fam.setdefault(str(c.get("family")), {"cells": 0, "EQUAL": 0, "SERIES_MOVED": 0,
                                                  "WINDOW_DIFFERS": 0, "NO_ROW": 0})
        f["cells"] += 1
        if v is None:
            f["NO_ROW"] += 1
            continue
        sym = str(v.get("instrument"))
        if sym not in cache:
            cache[sym] = FS.cached_daily(root, sym, as_of)
        t0 = time.perf_counter()
        short = short_walk(v, cache[sym])
        secs += time.perf_counter() - t0
        if compare(c["forward"], short.get("forward")) == "EQUAL":
            f["EQUAL"] += 1
            continue
        full_now = FS.follow(v, cache[sym])
        if compare(full_now.get("forward"), short.get("forward")) == "EQUAL":
            f["SERIES_MOVED"] += 1
        else:
            f["WINDOW_DIFFERS"] += 1
    adopt = sorted(k for k, f in fam.items() if f["WINDOW_DIFFERS"] == 0 and f["NO_ROW"] == 0)
    projected = secs * JUDGED_TOTAL / walked if walked else None
    return {"walked": walked, "families": fam, "families_adopting_window": adopt,
            "families_total": len(fam), "short_walk_seconds": round(secs, 1),
            "projected_seconds_all_judged": round(projected, 1) if projected else None,
            "K3_prediction_met": len(adopt) >= 18,
            "K4_under_20_min": projected is not None and projected <= 1200,
            "K4_under_slack_36_min": projected is not None and projected <= 2160}


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("mode", choices=("plants", "live"))
    ap.add_argument("--seed", type=int, default=R24)
    ap.add_argument("--round", type=int, choices=(1, 2, 3, 4, 5), default=3)
    ap.add_argument("--live", default=None)
    ap.add_argument("--as-of", default=None)
    ap.add_argument("--record-in", default=None)
    ap.add_argument("--record-out", default=None, help="round 4: where the corrected record is written")
    a = ap.parse_args(argv)
    from adaptive_apex.governance.gate_report import write_record
    from adaptive_apex.testing import t0_parity as T0
    outdir = REPO / "artifacts" / "mc_rcl880_1"
    if a.mode == "live" and a.round in (4, 5):    # round 5 (note section 12): round 4, gate committed alone
        if not a.record_out:
            ap.error("--record-out is required for rounds 4 and 5")
        res = {"gate": "mc_rcl880_1_reading_and_walk", "mode": "live", "round": a.round, "as_of": a.as_of,
               **live_aux(pathlib.Path(a.live), a.as_of, a.record_in, a.record_out)}
        return _write(res, outdir / f"live_round{a.round}_{a.as_of}.json", write_record)
    if a.mode == "plants":
        with T0.hermetic_aux():     # CL-1016: synthetic price family; no aux read, beside any tree
            return _plants(a, outdir, write_record)
    return _live_main(a, outdir, write_record)


def _plants(a, outdir, write_record):
    if a.round == 1:
        res = {"gate": "mc_rcl880_1_reading_and_walk", "mode": "plants", "seed": a.seed,
               "K1": k1(a.seed), "K2": k2(a.seed)}
        res["pass"] = res["K1"]["pass"] and res["K2"]["pass"]
        out = outdir / f"plants_seed{a.seed}.json"
    elif a.round == 3:                      # round 3 (note section 8, prereg 00a0cd23): K1b and K2 together
        res = {"gate": "mc_rcl880_1_reading_and_walk", "mode": "plants", "round": 3, "seed": a.seed,
               "K1b": k1b(a.seed), "K2": k2(a.seed)}
        res["pass"] = res["K1b"]["pass"] and res["K2"]["pass"]
        out = outdir / f"plants_round3_seed{a.seed}.json"
    else:                                   # round 2: K1b only; K2 stands as read in round 1
        res = {"gate": "mc_rcl880_1_reading_and_walk", "mode": "plants", "round": 2, "seed": a.seed,
               "K1b": k1b(a.seed)}
        res["pass"] = res["K1b"]["pass"]
        out = outdir / f"plants_round2_seed{a.seed}.json"
    return _write(res, out, write_record)


def _live_main(a, outdir, write_record):
    res = {"gate": "mc_rcl880_1_reading_and_walk", "mode": "live", "as_of": a.as_of,
           **live(pathlib.Path(a.live), a.as_of, a.record_in)}
    out = outdir / (f"live_round3_{a.as_of}.json" if a.round == 3 else f"live_{a.as_of}.json")
    return _write(res, out, write_record)


def _write(res, out, write_record):
    write_record(json.dumps(res, indent=1, sort_keys=True) + "\n", out)
    print(json.dumps(res, indent=1)[:4000])
    print(out)
    return 0 if res.get("pass", True) else 1


if __name__ == "__main__":
    raise SystemExit(main())
