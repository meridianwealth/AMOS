"""F10 / CL-1080 step 1 -- what the toll gate's development capture becomes on
the held-out window, per replayed strategy, measured on the live stores.

READ-ONLY. The toll gate (`scripts/loop_background.py`, `capture_per_trip <
toll_multiple * cost`) admits a cell when its DEVELOPMENT-span gross capture
per completed round trip (`fold_refit.capture_per_trip`) is at least
`min_capture_toll_multiple` (config/hunt_config.yaml, 1.0, chosen a priori)
times the registry round trip. The judged row records that very figure as
`f28.cost_dial_bps` (`creation_feedback.f28_block(capture_per_trip_bps=...)`,
fed `capture_per_trip * 1e4` at the gate), beside `cost.round_trip_bps`.

Per replayed window (data/trials/pit_replays.jsonl) this script reports:

  x_gate     f28.cost_dial_bps / cost.round_trip_bps   -- the ratio the gate read
  dev_rule   the replayed rule's own capture per trip on its development span,
             the same statistic (selection happens between the gate's cell
             candidate and the judged rule, so the two can differ)
  ho_gate    the same statistic on the held-out window (`posmap.get(i-1)`
             truthy, as the gate counts), over the replayed rule's positions,
             trips = completed round trips over the window (`trade_unit`)
  ho_w       the position-WEIGHTED variant (a station's fractional position
             earns its fraction), reported beside, never mixed
  y          ho_gate * 1e4 / cost.round_trip_bps  -- held-out capture in costs
  and every field of research/measure_r_cl1076.py's `measure` (net, gross,
  fidelity), imported, not copied, so the engine re-run is that script's.

THE WINDOWS ARE SPENT (R-CL695-3 O8d): this is a descriptive reading for
CL-1080's steps 1-3. The confirmatory read is on replays appended after the
step-4 pre-registration's commit. No wall clock is read.

Usage:
    py -3.14 research/measure_cl1080_toll_shrink.py --root LIVE_TREE --out OUT.jsonl
    py -3.14 research/measure_cl1080_toll_shrink.py --summary OUT.jsonl
"""
from __future__ import annotations

import argparse
import json
import math
import pathlib
import sys

HERE = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE / "research"))

from adaptive_apex.data_vendors import market_data as md  # noqa: E402
from adaptive_apex.research import pit_replay as pr  # noqa: E402
from adaptive_apex.research.pilot_test import trade_unit  # noqa: E402
import scripts.run_specifications as rs  # noqa: E402
import measure_r_cl1076 as m76  # noqa: E402


def capture(series, positions, lo, hi, *, weighted):
    """Gross log capture per completed round trip over series bars [lo, hi),
    position held into the bar (the toll gate's statistic when not weighted).
    `positions[k]` is the position at series bar WARMUP + k."""
    w = rs.WARMUP
    gross = 0.0
    for i in range(max(lo, w + 1), hi):
        p = positions[i - 1 - w]
        if not p:
            continue
        lr = math.log(float(series[i][1]) / float(series[i - 1][1]))
        gross += (abs(float(p)) * lr) if weighted else lr
    win = [positions[i - w] for i in range(lo, hi)]
    prior = positions[lo - 1 - w] if lo - 1 - w >= 0 else 0
    tu = trade_unit(win, prior=prior)
    if not tu.completed:
        return None, 0
    return gross / tu.completed, tu.completed


def trip_captures(series, positions, lo, hi):
    """Gross log capture of each COMPLETED round trip (sign leaves flat, then
    returns to flat; `pilot_test.round_trips`' definition) over bars [lo, hi),
    the position held into the bar as the gate counts it. A trip open at `lo`
    is counted from `lo`; one still open at `hi` is not completed and dropped.
    For the confidence-bound option (O6): the per-trip dispersion the flat
    multiple ignores."""
    w = rs.WARMUP
    out, acc, prev = [], 0.0, (positions[lo - 1 - w] if lo - 1 - w >= 0 else 0)
    for i in range(max(lo, w + 1), hi):
        p_held = positions[i - 1 - w]
        if p_held:
            acc += math.log(float(series[i][1]) / float(series[i - 1][1]))
        cur = positions[i - w]
        if bool(prev) and not bool(cur) or (prev and cur and (prev > 0) != (cur > 0)):
            out.append(acc)
            acc = 0.0
        elif not prev:
            acc = 0.0
        prev = cur
    return out


def _ms(v):
    if len(v) < 2:
        return None, None, len(v)
    m = sum(v) / len(v)
    return m, math.sqrt(sum((x - m) ** 2 for x in v) / (len(v) - 1)), len(v)


def positions_only(row, judged, pool):
    """The fast pass: no engine re-run; the trip-level dispersion on the
    development span and the held-out window of the replayed rule."""
    cost = (judged.get("cost") or {}).get("round_trip_bps")
    dial = (judged.get("f28") or {}).get("cost_dial_bps")
    bs = pool.get("instrument_bar_size")
    o = {"strategy_id": row["strategy_id"], "family": row["family"],
         "admissibility": (row.get("admissibility") or {}).get("state"),
         "cost_rt_bps": cost, "cost_dial_bps": dial,
         "x_gate": (dial / cost) if (dial is not None and cost) else None,
         "cell_effective_trials": judged.get("cell_effective_trials"),
         "replay_on": row["replay_on"]}
    if not bs or not cost:
        return dict(o, state="NO-INPUT")
    sym, iv = bs.rsplit(" ", 1)
    o.update(interval=iv, asset_class="crypto" if sym.endswith(".CC") else "equity")
    try:
        series = md.get_bars({"symbol": sym}, interval=iv,
                             fetched_on=str(row["replay_on"])[:10])
    except Exception as exc:  # noqa: BLE001
        return dict(o, state="NOT-SERVED", why=f"{type(exc).__name__}"[:80])
    we, ws = str(row["window_end"]), str(row["window_start"])
    series = [b for b in series if str(b[0]) <= we]
    idx = next((i for i, b in enumerate(series) if str(b[0]) == ws), None)
    if idx is None:
        return dict(o, state="WINDOW-START-NOT-IN-SERIES")
    positions = pr.judged_positions(row["family"], row["candidate"], series)
    dm, dsd, dn = _ms(trip_captures(series, positions, rs.WARMUP, idx))
    hm, hsd, hn = _ms(trip_captures(series, positions, idx, len(series)))
    return dict(o, state="MEASURED", dev_trip_mean_bps=None if dm is None else dm * 1e4,
                dev_trip_sd_bps=None if dsd is None else dsd * 1e4, dev_trip_n=dn,
                ho_trip_mean_bps=None if hm is None else hm * 1e4,
                ho_trip_sd_bps=None if hsd is None else hsd * 1e4, ho_trip_n=hn)


def measure(row, judged, pool):
    base = m76.measure(row, judged, pool)
    cost = (judged.get("cost") or {}).get("round_trip_bps")
    dial = (judged.get("f28") or {}).get("cost_dial_bps")
    base.update(cost_dial_bps=dial,
                x_gate=(dial / cost) if (dial is not None and cost) else None)
    if base.get("state") != "MEASURED":
        return base
    sym, iv = pool["instrument_bar_size"].rsplit(" ", 1)
    series = md.get_bars({"symbol": sym}, interval=iv,
                         fetched_on=str(row["replay_on"])[:10])
    we, ws = str(row["window_end"]), str(row["window_start"])
    series = [b for b in series if str(b[0]) <= we]
    idx = next(i for i, b in enumerate(series) if str(b[0]) == ws)
    positions = pr.judged_positions(row["family"], row["candidate"], series)
    dev_c, dev_t = capture(series, positions, rs.WARMUP, idx, weighted=False)
    ho_c, ho_t = capture(series, positions, idx, len(series), weighted=False)
    ho_w, _ = capture(series, positions, idx, len(series), weighted=True)
    base.update(
        dev_rule_bps=None if dev_c is None else dev_c * 1e4, dev_trips=dev_t,
        ho_gate_bps=None if ho_c is None else ho_c * 1e4, ho_trips=ho_t,
        ho_w_bps=None if ho_w is None else ho_w * 1e4,
        x_rule=None if (dev_c is None or not cost) else dev_c * 1e4 / cost,
        y=None if (ho_c is None or not cost) else ho_c * 1e4 / cost,
        y_w=None if (ho_w is None or not cost) else ho_w * 1e4 / cost)
    return base


def _q(v, p):
    v = sorted(v)
    if not v:
        return None
    k = (len(v) - 1) * p
    lo, hi = math.floor(k), math.ceil(k)
    return v[lo] + (v[hi] - v[lo]) * (k - lo)


def summarise(path, multiples=(1.0, 1.25, 1.5, 2.0, 2.5, 3.0, 4.0, 5.0)):
    rows = [json.loads(l) for l in open(path, encoding="utf-8") if l.strip()]
    ok = [r for r in rows if r.get("state") == "MEASURED"
          and r.get("fidelity_net") is not None and r["fidelity_net"] <= m76.FIDELITY_TOL
          and r.get("x_gate") is not None and r.get("y") is not None]
    out = {"rows": len(rows), "usable": len(ok), "sets": {}}
    for label, sub in (("ALL", ok),
                       ("ADMISSIBLE", [r for r in ok if r["admissibility"] == "ADMISSIBLE"]),
                       ("ADMISSIBLE crypto", [r for r in ok if r["admissibility"] == "ADMISSIBLE"
                                              and r["asset_class"] == "crypto"]),
                       ("ADMISSIBLE equity", [r for r in ok if r["admissibility"] == "ADMISSIBLE"
                                              and r["asset_class"] == "equity"]),
                       ("CONTAMINATED", [r for r in ok if r["admissibility"] != "ADMISSIBLE"])):
        if not sub:
            continue
        s = {"n": len(sub),
             "x_gate_q": [_q([r["x_gate"] for r in sub], p) for p in (.1, .25, .5, .75, .9)],
             "y_q": [_q([r["y"] for r in sub], p) for p in (.1, .25, .5, .75, .9)],
             "ratio_y_over_x_median": _q([r["y"] / r["x_gate"] for r in sub], .5),
             "ratio_y_over_xrule_median": _q([r["y"] / r["x_rule"] for r in sub
                                              if r.get("x_rule")], .5),
             "by_multiple": []}
        for m in multiples:
            kept = [r for r in sub if r["x_gate"] >= m]
            s["by_multiple"].append({
                "m": m, "kept": len(kept), "kept_share": len(kept) / len(sub),
                "y_median": _q([r["y"] for r in kept], .5),
                "y_ge_1": sum(r["y"] >= 1 for r in kept),
                "net_pos": sum((r.get("net") or 0) > 0 for r in kept),
                "net_median": _q([r["net"] for r in kept if r.get("net") is not None], .5)})
        out["sets"][label] = s
    return out


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--root")
    ap.add_argument("--out")
    ap.add_argument("--summary")
    ap.add_argument("--positions-only", action="store_true",
                    help="the fast pass (no engine): trip-level dispersion only")
    a = ap.parse_args(argv)
    if a.summary:
        print(json.dumps(summarise(a.summary), indent=1, default=str))
        return 0
    if not (a.root and a.out):
        ap.error("--root and --out are required unless --summary is given")
    root = pathlib.Path(a.root)
    md.CACHE = root / "data" / "cache"
    for name in ("eod_rows", "eodhd_minutes", "binance_minutes", "_api_key"):
        setattr(md, name, m76._no_fetch)
    replays = m76._rows(root / "data" / "trials" / "pit_replays.jsonl")
    ids = {r["strategy_id"] for r in replays}
    judged = {}
    for name in ("bg_failures.jsonl", "bg_passes.jsonl"):
        for r in m76._rows(root / "data" / "loop_state" / name):
            if r.get("strategy_id") in ids:
                judged[r["strategy_id"]] = r
    pool = {}
    for r in m76._rows(root / "data" / "trials" / "kc4_pool.jsonl"):
        if r.get("strategy_id") in ids and r.get("instrument_bar_size"):
            pool[r["strategy_id"]] = r
    out = []
    for row in replays:
        o = (positions_only if a.positions_only else measure)(
            row, judged.get(row["strategy_id"], {}), pool.get(row["strategy_id"], {}))
        out.append(o)
        print(o["strategy_id"], o["state"], o.get("x_gate"), o.get("y"),
              o.get("dev_trip_n"), flush=True)
    from adaptive_apex.governance.gate_report import write_record
    write_record("".join(json.dumps(o, sort_keys=True, default=str) + "\n"
                         for o in out), a.out)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
