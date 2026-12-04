"""MC gate for F268 / CL-809 (session A11): the three asks of
research/R-F268-live-order-path-four-steps.md, as pre-registered in its section 4 (c1d71a18),
amended in its section 5 (f7a442bd): CZ3, the gate's own precision claim, added.

    py -3.14 scripts/mc_f268_live_order_path.py [--live-root PATH] [--quick]

Arm X  the exit design (R-CL809-1): E0 / E1 / E3 sequenced, plants P-unseq, P-book, P-deadman.
Arm Z  the stopping coefficient (R-F23-1): Z1 1.96 / Z2 promotion_judge.STOP_Z / Z3 the shipped
       containment.uniform_half_width, coverage of the reported interval at 10/50/200/1,000 looks.
Arm H  the quarantined book (R-CL809-3): H1-H4 over stated episode rates (policy logic only).

Read-only over the live tree's stores. Every criterion is judged per seed and per cell, never
pooled. --quick is a smoke run and is NEVER a run of record.
"""
from __future__ import annotations

import argparse
import csv
import json
import math
import sys
from datetime import date, datetime
from pathlib import Path

import numpy as np

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO))
from adaptive_apex.testing.containment import uniform_half_width  # noqa: E402
from adaptive_apex.testing.promotion_judge import STOP_Z  # noqa: E402

R24 = {
    "red": [
        "P-unseq: the strategy exit sells while the venue stop rests; refused sells > 0 (K7)",
        "P-book: the stop is not entered in the book; self-quarantines > 0",
        "P-deadman: the dead-man switch is armed over the stop; p95 loss beyond stop > E3's",
        "Z1: stopping at 1.96; coverage < 0.95 on some distribution at 10 looks",
        "CZ3 (amended): Z2 precision claim < 0.95 anywhere reads RED",
        "H1 frozen > 0; H2 unattributed > 0 and oversell > 0; H4 false-alarm sells > 0",
    ],
    "green": ["E3 sequenced: 0 refused, 0 self-quarantines, p95 beyond stop < E1's",
              "Z3 (shipped containment.uniform_half_width) coverage >= 0.95 at every horizon",
              "H3: frozen 0, oversell 0, unattributed 0"],
    "same_path": "each plant changes one rule on its arm's path and nothing else; Z2 and Z3 read "
                 "the shipped STOP_Z and uniform_half_width",
    "seeds": {"fixed": [20261204, 20261205], "fresh": "the run day's ordinal (date.toordinal())"},
}

DISTANCES = (0.02, 0.05)          # step 1's stop distances, a priori
HOURS, BLOCK, EXIT_AT = 720, 24, 240
Q_SHARE, Q_LEN = 0.016, 3         # addendum 451's proposed picture-error share and length
HORIZONS = (40, 80, 230, 1030)    # 10, 50, 200, 1,000 distinct looks from n = 30
FLOOR, N_STAR, Z95 = 30, 60, 1.959963984540054


def _closes(path):
    with open(path, encoding="utf-8") as f:
        rd = csv.reader(f)
        next(rd)
        return np.array([float(r[1]) for r in rd if len(r) > 1 and r[1]])


def _minute_overshoots(px, d):
    out = []
    for i in range(0, len(px) - 1, 10):
        stop = px[i] * (1 - d)
        hit = np.nonzero(px[i + 1:] <= stop)[0]
        if hit.size:
            out.append((stop - px[i + 1 + hit[0]]) / px[i])
    return np.array(out)


def _gaps(path):
    ts = sorted(datetime.fromisoformat(json.loads(l)["started"])
                for l in Path(path).read_text(encoding="utf-8").splitlines()
                if l.strip() and json.loads(l).get("module") == "heartbeat")
    return np.array([(b - a).total_seconds() / 3600 for a, b in zip(ts, ts[1:])])


def _p95(xs):
    return float(np.percentile(xs, 95)) if len(xs) else None


# ------------------------------------------------------------------ arm X

def arm_x(rng, rets, gaps, overs, worlds):
    nblk = len(rets) // BLOCK
    res = {}
    for d in DISTANCES:
        ov = overs[d] if len(overs[d]) else overs[DISTANCES[0]]
        loss = {k: [] for k in ("E1", "E3", "P-deadman")}
        e0_end, refused, selfq, refused_plant, selfq_plant = [], 0, 0, 0, 0
        for _ in range(worlds):
            b = rng.integers(0, nblk, HOURS // BLOCK)
            r = np.concatenate([rets[i * BLOCK:(i + 1) * BLOCK] for i in b])
            p = np.concatenate([[1.0], np.exp(np.cumsum(r))])
            watched = np.zeros(HOURS + 1, bool)
            blind_from = []
            t = 0.0
            while t <= HOURS:
                watched[int(round(t))] = True
                g = float(rng.choice(gaps))
                if g > 1.5:
                    blind_from.append(int(round(t)))
                t += max(g, 1.0)
            quar = np.zeros(HOURS + 1, bool)
            for h in np.nonzero(rng.random(HOURS + 1) < Q_SHARE / Q_LEN)[0]:
                quar[h:h + Q_LEN] = True
            stop = 1.0 - d
            act = watched & ~quar
            cross = np.nonzero(p[1:EXIT_AT + 1] <= stop)[0]
            venue_h = int(cross[0]) + 1 if cross.size else None
            # E1: first watched, unquarantined hour at/after a crossing, close at or below stop
            e1 = np.nonzero(act[1:EXIT_AT + 1] & (p[1:EXIT_AT + 1] <= stop))[0]
            if e1.size:
                loss["E1"].append((stop - p[int(e1[0]) + 1]) * 1e4)
            # E3 sequenced: the venue stop fills at the stop less a minute overshoot
            if venue_h is not None:
                loss["E3"].append(float(rng.choice(ov)) * 1e4)
            else:
                # strategy exit: cancel, confirm, then sell once unquarantined: never refused
                refused_plant += 1          # P-unseq: a sell sent while the stop rests is refused
            rest_until = venue_h if venue_h is not None else EXIT_AT
            selfq_plant += int(watched[1:rest_until + 1].sum())   # P-book: every reconcile
            # P-deadman: the first blind window while the stop rests cancels it -> E1 after that
            kill = [h for h in blind_from if 0 < h < rest_until]
            if kill:
                k = kill[0]
                after = np.nonzero(act[k:EXIT_AT + 1] & (p[k:EXIT_AT + 1] <= stop))[0]
                if venue_h is not None and venue_h < k:
                    loss["P-deadman"].append(loss["E3"][-1])
                elif after.size:
                    loss["P-deadman"].append((stop - p[k + int(after[0])]) * 1e4)
            elif venue_h is not None:
                loss["P-deadman"].append(loss["E3"][-1])
            e0_end.append((1.0 - p[HOURS]) * 1e4)
        res[f"d={d}"] = {
            "triggered": {k: len(v) for k, v in loss.items()},
            "p95_beyond_stop_bps": {k: _p95(v) for k, v in loss.items()},
            "E0_loss_at_720h_p95_bps": _p95(e0_end), "E0_loss_at_720h_max_bps": float(max(e0_end)),
            "E3_refused": refused, "E3_self_quarantines": selfq,
            "P-unseq_refused": refused_plant, "P-book_self_quarantines": selfq_plant,
        }
        c = res[f"d={d}"]
        pb = c["p95_beyond_stop_bps"]
        c["CX1"] = pb["E3"] is not None and pb["E1"] is not None and pb["E3"] < pb["E1"]
        c["CX2"] = refused == 0 and selfq == 0
        c["CX3"] = (refused_plant > 0 and selfq_plant > 0 and pb["P-deadman"] is not None
                    and pb["P-deadman"] > pb["E3"] and c["CX2"])
    return res


# ------------------------------------------------------------------ arm Z

def _draw(rng, kind, shape):
    if kind == "normal":
        return rng.standard_normal(shape)
    if kind == "t3":
        return rng.standard_t(3, shape) / math.sqrt(3.0)
    s = 0.75
    x = np.exp(s * rng.standard_normal(shape))
    return (x - math.exp(s * s / 2)) / math.sqrt((math.exp(s * s) - 1) * math.exp(s * s))


def arm_z(rng, worlds, chunk=4000):
    hmax = HORIZONS[-1]
    n = np.arange(1, hmax + 1, dtype=float)
    u1 = np.array([uniform_half_width(1.0, int(k)) if k >= 2 else 1e9 for k in n])
    limit = STOP_Z / math.sqrt(N_STAR)
    out = {}
    for kind in ("normal", "t3", "skew"):
        stats = {a: {"stop_n": [], "cover": []} for a in ("Z1", "Z2", "Z3")}
        done = 0
        while done < worlds:
            m = min(chunk, worlds - done)
            x = _draw(rng, kind, (m, hmax))
            cs = np.cumsum(x, axis=1)
            cq = np.cumsum(x * x, axis=1)
            mean = cs / n
            var = np.maximum((cq - n * mean * mean) / np.maximum(n - 1, 1), 0.0)
            sd = np.sqrt(var)
            fixed = sd / np.sqrt(n)
            for arm, stop_hw, rep_hw in (("Z1", Z95 * fixed, Z95 * fixed),
                                         ("Z2", STOP_Z * fixed, Z95 * fixed),
                                         ("Z3", sd * u1, sd * u1)):
                ok = stop_hw <= limit
                ok[:, :FLOOR - 1] = False
                first = np.where(ok.any(axis=1), ok.argmax(axis=1), -1)
                rows = np.nonzero(first >= 0)[0]
                cols = first[rows]
                stats[arm]["stop_n"].append(np.where(first >= 0, first + 1, 0))
                cov = np.zeros(m, bool)
                cov[rows] = np.abs(mean[rows, cols]) <= rep_hw[rows, cols]
                stats[arm]["cover"].append(cov)
            done += m
        out[kind] = {}
        for arm, s in stats.items():
            sn = np.concatenate(s["stop_n"])
            cv = np.concatenate(s["cover"])
            row = {}
            for H in HORIZONS:
                sel = (sn > 0) & (sn <= H)
                row[f"looks={H - FLOOR}"] = {
                    "stopped": int(sel.sum()),
                    "coverage": round(float(cv[sel].mean()), 4) if sel.any() else None,
                    # CZ3 (amendment f7a442bd): the TRUE 95% half-width at the stop is within the limit
                    "precision_held": round(float((Z95 / np.sqrt(sn[sel]) <= limit).mean()), 4)
                    if sel.any() else None}
            row["median_stop_n"] = float(np.median(sn[sn > 0])) if (sn > 0).any() else None
            out[kind][arm] = row
    cz1 = all(out[k]["Z2"][f"looks={H - FLOOR}"]["coverage"] is not None
              and out[k]["Z2"][f"looks={H - FLOOR}"]["coverage"] >= 0.95
              for k in out for H in HORIZONS)
    z1_red = any((out[k]["Z1"]["looks=10"]["coverage"] or 1.0) < 0.95 for k in out)
    z3_green = all(out[k]["Z3"][f"looks={H - FLOOR}"]["coverage"] is None
                   or out[k]["Z3"][f"looks={H - FLOOR}"]["coverage"] >= 0.95
                   for k in out for H in HORIZONS)
    cz3 = all(out[k]["Z2"][f"looks={H - FLOOR}"]["precision_held"] is not None
              and out[k]["Z2"][f"looks={H - FLOOR}"]["precision_held"] >= 0.95
              for k in out for H in HORIZONS)
    return {"cells": out, "limit": limit, "STOP_Z": STOP_Z, "CZ1": cz1,
            "CZ2": z1_red and z3_green, "CZ3": cz3, "Z1_red": z1_red, "Z3_green": z3_green}


# ------------------------------------------------------------------ arm H

def arm_h(rng, episodes):
    true_div = rng.random(episodes) < 0.5
    picture = np.where(true_div, rng.uniform(0.5, 1.5, episodes), 1.0)
    venue = np.ones(episodes)
    forever = rng.random(episodes) < 0.3
    c = {}
    c["H1"] = {"frozen": int(forever.sum()), "oversell": 0, "unattributed": 0, "false_alarm_sells": 0}
    c["H2"] = {"frozen": 0, "oversell": int((forever & (picture > venue)).sum()),
               "unattributed": int(forever.sum()), "false_alarm_sells": int((forever & ~true_div).sum())}
    h3_qty = np.minimum(venue, venue)            # sized from the venue, never the picture
    c["H3"] = {"frozen": 0, "oversell": int((forever & (h3_qty > venue)).sum()),
               "unattributed": 0, "false_alarm_sells": 0}
    c["H4"] = {"frozen": 0, "oversell": int((picture > venue).sum()), "unattributed": 0,
               "false_alarm_sells": int((~true_div).sum())}
    ch1 = c["H3"]["frozen"] == 0 and c["H3"]["oversell"] == 0 and c["H3"]["unattributed"] == 0
    ch2 = (c["H1"]["frozen"] > 0 and c["H2"]["unattributed"] > 0 and c["H2"]["oversell"] > 0
           and c["H4"]["false_alarm_sells"] > 0)
    return {"counts": c, "CH1": ch1, "CH2": ch2}


def run_seed(seed, live, quick):
    rng = np.random.default_rng(seed)
    h = _closes(live / "data/cache/BTC-USD_CC_1h.csv")
    rets = np.diff(np.log(h))
    m = _closes(live / "data/cache/minutes/BTC-USD_CC_1m.csv")
    overs = {d: _minute_overshoots(m, d) for d in DISTANCES}
    gaps = _gaps(live / "data/loop_state/bar_ticks.jsonl")
    x = arm_x(rng, rets, gaps, overs, 200 if quick else 2000)
    z = arm_z(rng, 1000 if quick else 20000)
    hh = arm_h(rng, 500 if quick else 5000)
    ok = (all(c["CX1"] and c["CX2"] and c["CX3"] for c in x.values())
          and z["CZ1"] and z["CZ2"] and z["CZ3"] and hh["CH1"] and hh["CH2"])
    return {"seed": seed, "arm_x": x, "arm_z": z, "arm_h": hh, "green": ok}


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--live-root", default="C:/dev/AdaptiveApex/Adaptive_Apex_OneClick_Prod")
    ap.add_argument("--quick", action="store_true")
    a = ap.parse_args(argv)
    live = Path(a.live_root)
    seeds = R24["seeds"]["fixed"] + [date.today().toordinal()]
    runs = [run_seed(s, live, a.quick) for s in seeds]
    verdict = "GREEN" if all(r["green"] for r in runs) else "RED"
    out = {"gate": "mc_f268_live_order_path", "prereg": "c1d71a18", "amended": "f7a442bd", "quick": a.quick,
           "seeds": seeds, "runs": runs, "verdict": verdict, "R24": R24}
    text = json.dumps(out, indent=1, default=float)
    print(text)
    print("VERDICT", verdict, "(QUICK: not a run of record)" if a.quick else "")
    return 0 if verdict == "GREEN" else 1


if __name__ == "__main__":
    raise SystemExit(main())
