"""CL-880 (F230), own-measurement leg: what a forward follow of the judged
creation cells can SEE on our stores today. READ-ONLY.

    py -3.14 research/measure_cl880_forward_outcomes.py [--live PATH] [--out PATH] [--limit N]

Reads the live tree's judged-row stores (`data/loop_state/bg_failures.jsonl`,
`bg_passes.jsonl`) and its daily series cache (`data/cache/*_daily.csv`, read
as files, never fetched). Writes one JSON record where `--out` says (default:
printed only). Writes nothing under the live tree.

WHAT IT MEASURES. For each DAILY cell (family, instrument, interval), on its
VERDICT OF RECORD (the first judged row, CL-140 (a)):
  * the candidate, re-derived by the intake's own function
    (`averaged_position.derived_params`), walked by the judge's own position
    function (`pit_replay.judged_positions`) over the series as cached today;
  * the FORWARD window: bars strictly after the row's last consumed bar;
  * the net return on those bars, decided at the prior close and charged the
    row's own cost per side on each position change.
It then reports the forward depth, how much a single cell's forward Sharpe can
say at that depth, and the pooled forward return by verdict and by door, with
a date-clustered standard error (the cells share dates and instruments, so a
per-cell standard error would be far too small).

WHAT IT IS NOT. Not the shipped paper engine (`pit_replay.replay_window`): the
return convention here is the simple one above, enough to size the depth and
the noise. The build must use the shipped engine. Not a verdict on any cell.
"""
from __future__ import annotations

import argparse
import collections
import csv
import json
import math
import pathlib
import statistics
import sys

HERE = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE / "scripts"))

STORES = ("data/loop_state/bg_failures.jsonl", "data/loop_state/bg_passes.jsonl")
DOORS = ("sample_sufficiency", "parameter_plateau", "regime_lag", "cost_speed_limit",
         "kc1_risk_gate", "kc2_return_floor", "kc3_fragility")


def rows_of(path):
    out = []
    with open(path, encoding="utf-8", errors="replace") as fh:
        for ln in fh:
            ln = ln.strip().strip("\x00")
            if not ln:
                continue
            try:
                out.append(json.loads(ln))
            except ValueError:
                continue
    return out


def daily_series(live: pathlib.Path, symbol: str):
    safe = symbol.replace("/", "-").replace(".", "_")
    p = live / "data" / "cache" / f"{safe}_daily.csv"
    if not p.is_file():
        return None
    out = []
    with open(p, encoding="utf-8", errors="replace", newline="") as fh:
        rd = csv.reader(fh)
        next(rd, None)
        for r in rd:
            try:
                out.append((r[0], float(r[1])))
            except (ValueError, IndexError):
                continue
    return out


def sharpe(xs):
    if len(xs) < 2:
        return None
    sd = statistics.stdev(xs)
    return (statistics.fmean(xs) / sd) if sd > 0 else None


def clustered(by_date):
    """Mean of the per-date cross-sectional means, and its t over dates."""
    means = [statistics.fmean(v) for _, v in sorted(by_date.items()) if v]
    if len(means) < 3:
        return {"dates": len(means), "mean_bps": None, "t": None}
    m, sd = statistics.fmean(means), statistics.stdev(means)
    return {"dates": len(means), "mean_bps": round(m * 1e4, 3),
            "t": round(m / (sd / math.sqrt(len(means))), 3) if sd > 0 else None}


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--live", default=None)
    ap.add_argument("--out", default=None)
    ap.add_argument("--limit", type=int, default=0)
    a = ap.parse_args(argv)
    if a.live:
        live = pathlib.Path(a.live)
    else:
        from adaptive_apex.governance.live_root import live_root
        live = pathlib.Path(live_root())

    import scripts.run_specifications as rs
    from adaptive_apex.research.pit_replay import judged_positions
    from adaptive_apex.testing.averaged_position import derived_params

    judged = []
    for s in STORES:
        judged.extend(rows_of(live / s))
    counts = {"judged_rows": len(judged)}
    daily = [r for r in judged if r.get("interval", "1d") in ("1d", None)]
    counts["daily_rows"] = len(daily)
    first = {}
    for r in sorted(daily, key=lambda r: str(r.get("run_on"))):
        first.setdefault((r.get("family"), r.get("instrument")), r)
    cells = list(first.items())
    counts["daily_cells"] = len(cells)
    if a.limit:
        cells = cells[: a.limit]

    cache = {}
    skipped = collections.Counter()
    out_cells = []
    pooled = collections.defaultdict(lambda: collections.defaultdict(list))
    for (family, sym), row in cells:
        if sym not in cache:
            cache[sym] = daily_series(live, sym)
        series = cache[sym]
        if not series:
            skipped["no cached daily series"] += 1
            continue
        if family not in rs.SINGLE and family != "buy_and_hold":
            skipped["family not in SINGLE"] += 1
            continue
        last = ((row.get("data") or {}).get("consumed") or {}).get("last") \
            or str(row.get("run_on"))[:10]
        try:
            params = derived_params({"family": family, "instrument": sym, "interval": "1d",
                                     "judged_object": row.get("judged_object")},
                                    on=str(row.get("run_on"))[:10])
            if family == "buy_and_hold":
                pos = [1.0] * (len(series) - rs.WARMUP)
            else:
                pos = judged_positions(family, params, series)
        except Exception as exc:                                    # noqa: BLE001
            skipped[f"walk failed: {type(exc).__name__}"] += 1
            continue
        cost_side = float((row.get("cost") or {}).get("round_trip_bps") or 0.0) / 2e4
        rets, dates, changes = [], [], 0
        for k in range(len(pos) - 1):
            i = rs.WARMUP + k
            if series[i][0] < last:
                continue                       # earn only from bars after the last consumed bar
            p0, p1 = series[i][1], series[i + 1][1]
            if p0 <= 0 or p1 <= 0:
                continue
            prev = pos[k - 1] if k else 0.0
            ch = abs(pos[k] - prev)
            changes += ch > 0
            rets.append(pos[k] * math.log(p1 / p0) - cost_side * ch)
            dates.append(series[i + 1][0])
        final = bool(row.get("final_pass"))
        sh = sharpe(rets)
        n = len(rets)
        lower = (sh - 1.96 / math.sqrt(n)) if (sh is not None and n) else None
        out_cells.append({
            "family": family, "instrument": sym, "run_on": str(row.get("run_on"))[:10],
            "data_last": last, "final_pass": final, "g1_state": row.get("g1_state"),
            "forward_bars": n, "forward_changes": changes,
            "in_market_share": (sum(1 for k in range(len(pos) - 1)
                                    if series[rs.WARMUP + k][0] >= last and pos[k] != 0)
                                / n) if n else None,
            "forward_sharpe_bar": sh, "lower95_bar": lower,
            "candidate_from": "judged_object" if row.get("judged_object") else "derived (no judged_object on the row)",
            "cost_side": cost_side,
        })
        groups = ["final:" + ("PASSED" if final else "REJECTED")]
        for d in DOORS:
            st = (row.get("g1_doors") or {}).get(d)
            if st:
                groups.append(f"{d}:{'PASSED' if st == 'PASSED' else 'REFUSED'}")
        for g in groups:
            for dt, x in zip(dates, rets):
                pooled[g][dt].append(x)

    fb = sorted(c["forward_bars"] for c in out_cells)

    def q(p):
        return fb[min(len(fb) - 1, int(p * len(fb)))] if fb else None

    rej = [c for c in out_cells if not c["final_pass"]]
    act = [c for c in rej if c["forward_bars"] >= 20 and c["forward_sharpe_bar"] is not None]
    summary = {
        "counts": counts,
        "cells_walked": len(out_cells),
        "skipped": dict(skipped),
        "candidate_from": dict(collections.Counter(c["candidate_from"] for c in out_cells)),
        "forward_bars": {"min": q(0), "p25": q(0.25), "median": q(0.5), "p75": q(0.75),
                         "p90": q(0.9), "max": q(0.9999)},
        "cells_with_forward_bars_ge": {str(k): sum(1 for x in fb if x >= k)
                                       for k in (1, 20, 60, 126, 252)},
        "rejected_cells": len(rej),
        "rejected_cells_ge20_with_variance": len(act),
        "rejected_flat_all_forward": sum(1 for c in rej if c["forward_bars"] >= 20
                                         and (c["in_market_share"] or 0) == 0),
        "annualised_se_of_one_cell_sharpe_at_median_depth":
            round(math.sqrt(252.0 / q(0.5)), 2) if q(0.5) else None,
        "rejected_lower95_above_zero": sum(1 for c in act if c["lower95_bar"] > 0),
        "rejected_point_sharpe_above_zero": sum(1 for c in act if c["forward_sharpe_bar"] > 0),
        "passed_cells": sum(1 for c in out_cells if c["final_pass"]),
        "pooled_forward_net_return_per_bar": {g: clustered(v) for g, v in sorted(pooled.items())},
        "by_run_month": dict(sorted(collections.Counter(c["run_on"][:7] for c in out_cells).items())),
    }
    print(json.dumps(summary, indent=1))
    if a.out:
        from adaptive_apex.governance.gate_report import write_record
        write_record(json.dumps({"summary": summary, "cells": out_cells}, indent=0), a.out)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
