"""F268 / CL-809 step 1 measurements on the live tree's stores (session A11).

Read-only. Run:  py -3.14 research/measure_f268_exit_options.py [LIVE_ROOT]
LIVE_ROOT defaults to C:/dev/AdaptiveApex/Adaptive_Apex_OneClick_Prod.

M1  our own watch cadence: gaps between the bar loop's hourly heartbeats
    (data/loop_state/bar_ticks.jsonl) -- the blind time of a client-side stop.
M2  overshoot past a stop at distance d on the hourly BTC-USD series
    (data/cache/BTC-USD_CC_1h.csv, CryptoCompare aggregate closes, NOT Kraken
    trades): a client stop read once an hour fills at the first close past the
    stop; the overshoot is how far past it that close is.
M3  the same on the 1-minute series (data/cache/minutes/BTC-USD_CC_1m.csv,
    5 days only): a venue stop's fill is bounded by about one minute's move.
M4  adverse excursion over a blind window of the longest measured gap.
M5  the T2 station: fills per strategy against the 30 floor, and live orders.
"""
from __future__ import annotations

import csv
import json
import sys
from datetime import datetime
from pathlib import Path

ROOT = Path(sys.argv[1] if len(sys.argv) > 1 else
            "C:/dev/AdaptiveApex/Adaptive_Apex_OneClick_Prod")
#: stop distances, chosen a priori: 2%, 5%, 10% span a tight trend stop to a
#: catastrophe stop; none is proposed as a figure here.
DISTANCES = (0.02, 0.05, 0.10)


def _q(xs, p):
    xs = sorted(xs)
    if not xs:
        return None
    k = min(len(xs) - 1, max(0, int(round(p * (len(xs) - 1)))))
    return xs[k]


def m1_heartbeat():
    rows = [json.loads(l) for l in (ROOT / "data/loop_state/bar_ticks.jsonl")
            .read_text(encoding="utf-8").splitlines() if l.strip()]
    ts = sorted(datetime.fromisoformat(r["started"]) for r in rows
                if r.get("module") == "heartbeat")
    gaps = [(b - a).total_seconds() / 3600 for a, b in zip(ts, ts[1:])]
    span = (ts[-1] - ts[0]).total_seconds() / 3600
    blind = sum(g - 1.0 for g in gaps if g > 1.5)
    return {"heartbeats": len(ts), "first": ts[0].isoformat(),
            "last": ts[-1].isoformat(), "span_h": round(span, 1),
            "gaps_over_1.5h": sum(1 for g in gaps if g > 1.5),
            "longest_gap_h": round(max(gaps), 2),
            "p95_gap_h": round(_q(gaps, 0.95), 2),
            "blind_hours_beyond_cadence": round(blind, 1),
            "blind_share_of_span": round(blind / span, 4)}


def _series(path):
    with open(path, encoding="utf-8") as f:
        rd = csv.reader(f)
        next(rd)
        return [float(r[1]) for r in rd if len(r) > 1 and r[1]]


def overshoot(px, d, step=1):
    """Enter at every `step`-th bar, stop at entry*(1-d); the first close at
    or below the stop fills there. Overshoot = (stop - fill) / entry."""
    out = []
    n = len(px)
    for i in range(0, n - 1, step):
        stop = px[i] * (1 - d)
        for j in range(i + 1, min(n, i + 24 * 90)):
            if px[j] <= stop:
                out.append((stop - px[j]) / px[i])
                break
    return out


def m2_m3():
    h = _series(ROOT / "data/cache/BTC-USD_CC_1h.csv")
    m = _series(ROOT / "data/cache/minutes/BTC-USD_CC_1m.csv")
    res = {"hourly_bars": len(h), "minute_bars": len(m)}
    for d in DISTANCES:
        oh = overshoot(h, d, step=24)
        om = overshoot(m, d, step=10)
        res[f"d={d}"] = {
            "hourly_triggers": len(oh),
            "hourly_overshoot_p50_bps": round(1e4 * _q(oh, .5), 1) if oh else None,
            "hourly_overshoot_p95_bps": round(1e4 * _q(oh, .95), 1) if oh else None,
            "hourly_overshoot_p99_bps": round(1e4 * _q(oh, .99), 1) if oh else None,
            "hourly_overshoot_max_bps": round(1e4 * max(oh), 1) if oh else None,
            "minute_triggers": len(om),
            "minute_overshoot_p95_bps": round(1e4 * _q(om, .95), 1) if om else None,
            "minute_overshoot_max_bps": round(1e4 * max(om), 1) if om else None,
        }
    return res, h


def m4_blind(h, gap_h):
    L = max(1, int(round(gap_h)))
    worst = []
    for i in range(0, len(h) - L, 6):
        lo = min(h[i + 1:i + 1 + L])
        worst.append((h[i] - lo) / h[i])
    return {"window_h": L, "windows": len(worst),
            "adverse_p50_bps": round(1e4 * _q(worst, .5), 1),
            "adverse_p99_bps": round(1e4 * _q(worst, .99), 1),
            "adverse_max_bps": round(1e4 * max(worst), 1)}


def m5_t2():
    d = json.loads((ROOT / "data/tester/t2_status.json").read_text(encoding="utf-8"))
    rows = list(d["status"].values())
    n = sorted((r.get("n_fills") or 0 for r in rows), reverse=True)
    states = {}
    for r in rows:
        states[r.get("state")] = states.get(r.get("state"), 0) + 1
    return {"as_of": d["as_of"], "strategies": len(rows), "states": states,
            "n_fills_top": n[:5], "floor": 30,
            "live_orders_store_exists": (ROOT / "data/tester/live_orders.jsonl").exists(),
            "livebot_decisions_last_mtime": datetime.fromtimestamp(
                (ROOT / "artifacts/live/decisions.jsonl").stat().st_mtime).isoformat()}


if __name__ == "__main__":
    out = {"m1_heartbeat": m1_heartbeat()}
    mm, h = m2_m3()
    out["m2_m3_overshoot"] = mm
    out["m4_blind_window"] = m4_blind(h, out["m1_heartbeat"]["longest_gap_h"])
    out["m5_t2"] = m5_t2()
    print(json.dumps(out, indent=1))
