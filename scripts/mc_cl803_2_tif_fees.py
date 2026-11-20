"""F206 / R-CL803-2, leg 1: the fee-counted time-in-force gate, as pre-registered at d8f39c18.

The pre-registration is section 105 of `research/R-CL803-2-kraken-tif-with-fees.md`, committed before
this file. The gate MEASURES; nothing is built on time in force, and the 2026-11-11 ruling (IOC) stands
whatever it reads.

    py -3.14 scripts/mc_cl803_2_tif_fees.py                    # seeds 803, 1065, 80302
    py -3.14 scripts/mc_cl803_2_tif_fees.py --record artifacts/mc_cl803_2_tif_fees/run1.json

`scripts/mc_cl521_tif.py` is imported UNCHANGED: the loader, the decisions, the resting-fill rule and the
day-block resampling. The fee and post-then-take arithmetic is step 1's
(`research/measure_cl803_2_tif_fees.py`, `simulate_fees`), moved here unchanged in meaning with two
changes of form: the fills are simulated ONCE per world, rule, T and q, and the fee is applied per rung
from the legs that rested (fills do not depend on the fee); and the latency arm below is added.

ARMS: ioc (baseline); ptt_1, ptt_5, ptt_15 (post at the touch for T minutes, then cancel and cross).
RUNGS (taker, maker bps/side): (80,40), (60,30) cost_registry.py; (38,22), (30,15) Kraken's spot table;
(0,0) the plant. The fourth rung is NOT run (its figures were not read in step 2).
WORLDS: R1, the BTC-USD 1-minute week `mc_cl521_tif.load_real` reads; R2, the 2026-10-01 recorded window
(live data/health/maker_fill_windows.jsonl), its book mids at each minute close; S-twin, S-mom, S-rev,
`mc_cl521_tif.synth` walk, momentum and revert, 60 days, on the BTC venue ("utc_day") at R1's minute sd;
S-run, the momentum world plus a drift of 2 x (taker - maker) / T bps a minute in the signal's direction.
LATENCY: a post whose level the NEXT minute's touch has crossed is gone on arrival with probability q
(0, 0.5, 1; one uniform draw per leg, shared across q, so the gone sets nest); it crosses at that
minute's touch and pays the taker fee.

Readings of the pre-registration, made here BEFORE any run and stated so they can be checked:
  h            0.5 bps, mc_cl521_tif's a priori BTC half-spread (the pre-registration names none).
  queue        "through", mc_cl521_tif's primary, pre-registered rule (the pre-registration names none).
  C4           on NET round-trip returns (actual minus the fee), since the gate counts every fee; the
               gross figure is reported beside it and does not decide. Its CI uses the same 2,000
               resamples and the same 1 - 0.05/3 level as C1.
  G2           the reversal rule (mc_cl521_tif's G3 case); G3 and G4 the momentum rule (the drift is in
               its signal's direction), q = 0, every T.
  PASS for T   HOLDS on R1 AND R2, both rules, rung (80,40), q = 0.5, at EVERY seed; plants G1-G4 at
               every seed.
  R2           the window is 721 s; a decision needs 75 minutes (a 15-minute look-back and H = 4 bars),
               so R2 has NO decisions and none of its cells can HOLD. That is printed, not hidden: under
               the pre-registered rule leg 1 cannot pass for any T. The R1-only reading is printed
               beside it and DOES NOT DECIDE.
No clock is read. Determinism: numpy Generators seeded from (seed, cell).
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
import math
import sys
import zlib
from pathlib import Path

import numpy as np

REPO = Path(__file__).resolve().parents[1]
for _p in (REPO, REPO / "scripts"):
    if str(_p) not in sys.path:
        sys.path.insert(0, str(_p))

import mc_cl521_tif as G                                     # noqa: E402  (imported unchanged)

R24 = {
    "red": [
        "G4 fee-omission twin: every candidate fill charged the maker fee (the taker leg forgotten); on "
        "S-run at (80,40) it must read better than the honest candidate with a CI excluding 0, for every T.",
        "G3 must-lose world S-run (drift 2 x (taker - maker) / T a minute in the signal's direction): at "
        "(80,40) every T must read WORSE than IOC, CI above 0.",
    ],
    "green": [
        "G1: at (0,0) with q = 0, IOC's rows equal mc_cl521_tif.simulate's rows exactly on every world.",
        "G2: on S-rev at (80,40), q = 0, T = 5 BEATS IOC (the simulation is not biased against resting).",
    ],
    "same_path": ("Every arm, plant and twin is scored by the same fills() and cell() on the same world, "
                  "rule, picks and latency draws; a twin changes only the fee charged."),
    "seeds": {"fixed": [803, 1065], "fresh": [80302]},
}

SYM = "BTC-USD.CC"
VENUE = "utc_day"
H_BPS = 0.5
QUEUE = "through"
TS = (1, 5, 15)
QS = (0.0, 0.5, 1.0)
RUNGS = ((80.0, 40.0), (60.0, 30.0), (38.0, 22.0), (30.0, 15.0), (0.0, 0.0))
RULES = ("reversal", "momentum")
REPS = 2000
ALPHA = 0.05 / 3
DECIDING = ((80.0, 40.0), 0.5)
WINDOW = Path("C:/dev/AdaptiveApex/Adaptive_Apex_OneClick_Prod/data/health/maker_fill_windows.jsonl")


# ---- worlds ------------------------------------------------------------------------------------------
def load_r2():
    """The 2026-10-01 window's book mid at each whole minute inside it (closes keyed like R1)."""
    from adaptive_apex.runtime.durable_replace import read_shared_text
    rows = [json.loads(x) for x in read_shared_text(WINDOW).splitlines() if x.strip()]
    rec = rows[0]
    snaps = [s for s in rec["book_snapshots"] if s.get("bids") and s.get("asks")]
    sts = np.array([float(s["ts"]) for s in snaps])
    mids = np.array([(s["bids"][0][0] + s["asks"][0][0]) / 2.0 for s in snaps], float)
    t0 = math.ceil(rec["collected_from"] / 60.0) * 60.0
    ts = np.arange(t0, rec["collected_to"] + 1e-9, 60.0)
    idx = np.searchsorted(sts, ts, side="right") - 1
    keep = idx >= 0
    return ts[keep], mids[idx[keep]], {"collected_from": rec["collected_from"],
                                       "collected_to": rec["collected_to"], "seconds":
                                       rec["collected_to"] - rec["collected_from"]}


def synth_run(rng, sigma, drift_bps, days=60, p0=80000.0):
    """mc_cl521_tif.synth's momentum world plus `drift_bps` a minute in the signal's direction."""
    start = dt.datetime(2025, 1, 6, tzinfo=dt.timezone.utc).timestamp()
    ts = start + 60.0 * np.arange(1, days * 1440 + 1)
    n = len(ts)
    eps = rng.standard_normal(n) * sigma
    d = drift_bps / 1e4
    r = np.empty(n)
    for i in range(n):
        lb = r[max(0, i - 15):i].sum() if i else 0.0
        r[i] = eps[i] + (0.35 * sigma + d) * math.copysign(1.0, lb) if lb else eps[i]
    x = np.cumsum(r)
    # One constant rescale, so a 60-day drift of up to 80 bps a minute cannot overflow exp. The gate
    # reads only price RATIOS, which a constant factor leaves unchanged. The development run on seed 7
    # gave NaN prices at T = 1 without it. p0 is kept for the call's shape and is not used.
    return ts, np.exp(x - (x.max() + x.min()) / 2.0)


# ---- fills (fee-free), once per world, rule, arm, q --------------------------------------------------
def fills(ts, mid, rule, option, q, u_entry=None, u_exit=None):
    """Rows of (day, ideal, actual, rested legs, gross shortfall bps) for one arm. The fee is applied
    later per rung: a rested leg pays maker, a crossed one taker (step 1's simulate_fees)."""
    h = H_BPS / 1e4
    trad = np.ones(len(ts), bool)                         # the BTC venue trades every minute
    ptt = float(option.split("_")[1]) * 60.0 if option.startswith("ptt_") else None
    out = []

    def take_at(until_t):
        return min(int(np.searchsorted(ts, until_t, side="right")), len(ts) - 1)

    def post(send, side, u):
        """(index, price, rested) for one post-then-take leg, with the latency arm."""
        L = mid[send] * (1 - side * h)
        if send + 1 < len(ts) and q > 0 and u < q:
            nxt = mid[send + 1]
            gone = nxt * (1 + h) <= L if side > 0 else nxt * (1 - h) >= L
            if gone:
                return send + 1, nxt * (1 + side * h), 0
        f = G.rest_fill(ts, mid, VENUE, send, side, h, ts[send] + ptt, QUEUE, trad)
        if f is None:
            k = take_at(ts[send] + ptt)
            return k, mid[k] * (1 + side * h), 0
        return f[0], f[1], 1

    for n, (i, e, s) in enumerate(G.decisions(ts, mid, VENUE, rule)):
        ideal = s * math.log(mid[e] / mid[i])
        send = i + 1
        if option == "ioc":
            ein, epx, r_in = send, mid[send] * (1 + s * h), 0
        else:
            ein, epx, r_in = post(send, s, u_entry[n])
        xsend = min(max(e + 1, ein + 1), len(ts) - 1)
        if option == "ioc":
            xpx, r_out = mid[xsend] * (1 - s * h), 0
        else:
            _xk, xpx, r_out = post(xsend, -s, u_exit[n])
        actual = s * math.log(xpx / epx)
        out.append((int(ts[i] // 86400), ideal, actual, r_in + r_out))
    return out


# ---- statistics ----------------------------------------------------------------------------------
def _ci(v, point):
    v = np.asarray(v, float)
    v = v[~np.isnan(v)]
    lo, hi = np.percentile(v, [100 * ALPHA / 2, 100 * (1 - ALPHA / 2)]) if len(v) else (np.nan, np.nan)
    return {"point": float(point), "lo": float(lo), "hi": float(hi)}


class Cell:
    """One arm against IOC on the same decisions, days and picks."""

    def __init__(self, rows_c, rows_i, picks):
        self.days = sorted({r[0] for r in rows_i})
        ix = {d: k for k, d in enumerate(self.days)}
        self.dix = np.array([ix[r[0]] for r in rows_i], int)
        assert [r[0] for r in rows_c] == [r[0] for r in rows_i]
        self.gc = np.array([(r[1] - r[2]) * 1e4 for r in rows_c])
        self.gi = np.array([(r[1] - r[2]) * 1e4 for r in rows_i])
        self.ac = np.array([r[2] * 1e4 for r in rows_c])
        self.ai = np.array([r[2] * 1e4 for r in rows_i])
        self.rc = np.array([r[3] for r in rows_c], float)
        self.picks = picks
        nd = len(self.days)
        self.count = np.bincount(self.dix, minlength=nd).astype(float)
        self.members = [np.flatnonzero(self.dix == k) for k in range(nd)]

    def _daysum(self, x):
        return np.bincount(self.dix, weights=x, minlength=len(self.days))

    def c1(self, fee_c, fee_i):
        """Mean (candidate - IOC) shortfall after fees, bps, with its CI."""
        d = self._daysum((self.gc + fee_c) - (self.gi + fee_i))
        point = d.sum() / self.count.sum()
        boot = d[self.picks].sum(1) / self.count[self.picks].sum(1)
        return _ci(boot, point)

    def fee_twin(self, fee_twin, fee_honest):
        """(twin - honest candidate) after fees on the SAME fills: only the fee differs. The second
        development run on seed 7 compared the twin with IOC's gross shortfall, which is wrong."""
        d = self._daysum((self.gc + fee_twin) - (self.gc + fee_honest))
        point = d.sum() / self.count.sum()
        boot = d[self.picks].sum(1) / self.count[self.picks].sum(1)
        return _ci(boot, point)

    def c4(self, net_c, net_i):
        def q01(x):
            return float(np.percentile(x, 1)) if len(x) >= 20 else float("nan")
        point = q01(net_c) - q01(net_i)
        vals = []
        for p in self.picks:
            idx = np.concatenate([self.members[k] for k in p])
            vals.append(q01(net_c[idx]) - q01(net_i[idx]))
        return _ci(vals, point)


def fee_c(cell, taker, maker, twin=False):
    if twin:
        return np.full(len(cell.rc), 2 * maker)
    return cell.rc * maker + (2 - cell.rc) * taker


def judge(cell, taker, maker, with_c4=True):
    fc = fee_c(cell, taker, maker)
    fi = np.full(len(cell.gi), 2 * taker)
    d = cell.c1(fc, fi)
    beats = d["hi"] < 0
    out = {"n": int(len(cell.gi)), "days": len(cell.days), "rested_leg_share":
           round(float(cell.rc.mean() / 2), 4), "C1_minus_ioc_bps": d,
           "C1": "BEATS" if beats else ("WORSE" if d["lo"] > 0 else "TIE")}
    if with_c4:
        c4n = cell.c4(cell.ac - fc, cell.ai - fi)
        c4g = cell.c4(cell.ac, cell.ai)
        s = -d["point"]
        out["C4_net_minus_ioc_bps"] = c4n
        out["C4_gross_minus_ioc_bps_not_deciding"] = c4g
        out["C4_not_worse"] = bool(beats and c4n["lo"] > -s)
        out["HOLDS"] = bool(beats and out["C4_not_worse"])
    return out


# ---- the gate ------------------------------------------------------------------------------------
def _rng(seed, *key):
    return np.random.default_rng([seed, zlib.crc32("|".join(map(str, key)).encode())])


def run_world(seed, name, ts, mid, rungs=RUNGS, ts_list=TS):
    """Every cell of one world: {rule: {T: {q: {rung: judgement}}}}, plus the G1 check."""
    res, g1 = {}, True
    for rule in RULES:
        ioc = fills(ts, mid, rule, "ioc", 0.0)
        theirs = G.simulate(ts, mid, VENUE, rule, H_BPS, "ioc", QUEUE)
        g1 &= len(ioc) == len(theirs) and all(
            abs((r[1] - r[2]) * 1e4 - t["sf"]) < 1e-9 for r, t in zip(ioc, theirs))
        res[rule] = {"decisions": len(ioc)}
        if not ioc:
            res[rule]["NO_DECISIONS"] = True
            continue
        n = len(ioc)
        days = sorted({r[0] for r in ioc})
        picks = _rng(seed, name, rule, "picks").integers(0, len(days), (REPS, len(days)))
        for T in ts_list:
            u = _rng(seed, name, rule, T, "latency").random((2, n))
            for q in QS:
                rows = fills(ts, mid, rule, f"ptt_{T}", q, u[0], u[1])
                cell = Cell(rows, ioc, picks)
                for taker, maker in rungs:
                    res[rule].setdefault(str(T), {}).setdefault(str(q), {})[f"{taker:g}/{maker:g}"] = \
                        judge(cell, taker, maker)
                if name.startswith("S-run") and q == 0.0 and rule == "momentum":
                    tw = cell.fee_twin(fee_c(cell, 80.0, 40.0, twin=True), fee_c(cell, 80.0, 40.0))
                    res[rule][str(T)]["G4_twin_minus_honest_bps"] = tw
    return res, g1


def gate(seed, r1, r2):
    out = {"seed": seed, "worlds": {}}
    ts1, mid1 = r1
    sig = float(np.std(np.diff(np.log(mid1))[np.diff(ts1) == 60]))
    worlds = {"R1": r1, "R2": r2[:2]}
    rng = np.random.default_rng([seed, 1])
    for name, kind in (("S-twin", "walk"), ("S-mom", "momentum"), ("S-rev", "revert")):
        worlds[name] = G.synth(rng, VENUE, 60, sig, kind, 80000.0)
    g1 = True
    for name, (ts, mid) in worlds.items():
        out["worlds"][name], ok = run_world(seed, name, ts, mid)
        g1 &= ok
    for T in TS:
        for taker, maker in RUNGS:
            drift = 2 * (taker - maker) / T
            ts, mid = synth_run(np.random.default_rng([seed, 2, T, int(taker)]), sig, drift)
            name = f"S-run|T={T}|{taker:g}/{maker:g}"
            out["worlds"][name], ok = run_world(seed, name, ts, mid, rungs=((taker, maker),),
                                                ts_list=(T,))
            g1 &= ok
    W = out["worlds"]
    g2 = W["S-rev"]["reversal"]["5"]["0.0"]["80/40"]["C1"] == "BEATS"
    g3 = {T: W[f"S-run|T={T}|80/40"]["momentum"][str(T)]["0.0"]["80/40"]["C1"] for T in TS}
    g4 = {T: W[f"S-run|T={T}|80/40"]["momentum"][str(T)]["G4_twin_minus_honest_bps"] for T in TS}
    out["plants"] = {"G1": g1, "G2": g2, "G3": all(v == "WORSE" for v in g3.values()),
                     "G3_by_T": g3, "G4": all(v["hi"] < 0 for v in g4.values()), "G4_by_T": g4}
    out["plants"]["all"] = all(out["plants"][k] for k in ("G1", "G2", "G3", "G4"))
    (tk, mk), q = DECIDING
    key = f"{tk:g}/{mk:g}"
    out["deciding"] = {}
    for T in TS:
        cells = {}
        for wname in ("R1", "R2"):
            for rule in RULES:
                w = W[wname][rule]
                cells[f"{wname}|{rule}"] = ("NO DECISIONS" if w.get("NO_DECISIONS")
                                            else w[str(T)][str(q)][key]["HOLDS"])
        out["deciding"][str(T)] = {
            "cells": cells,
            "holds_pre_registered": all(v is True for v in cells.values()),
            "holds_R1_only_NOT_DECIDING": all(v is True for k, v in cells.items() if k.startswith("R1")),
        }
    return out


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--seed", type=int, action="append", help="default: 803, 1065, 80302")
    ap.add_argument("--record", help="a NEW record under artifacts/ (gate_report.write_record)")
    a = ap.parse_args(argv)
    seeds = a.seed or (R24["seeds"]["fixed"] + R24["seeds"]["fresh"])
    r1 = G.load_real(SYM)
    r2t, r2m, r2meta = load_r2()
    days1 = sorted({int(t // 86400) for t in r1[0]})
    report = {"pre_registration": "d8f39c18", "h_bps": H_BPS, "queue": QUEUE, "reps": REPS,
              "ci_level": 1 - ALPHA, "R1": {"minutes": int(len(r1[0])), "utc_days": days1,
                                             "first": str(dt.date.fromordinal(719163 + days1[0])),
                                             "last": str(dt.date.fromordinal(719163 + days1[-1]))},
              "R2": {"minutes": int(len(r2t)), **r2meta}, "seeds": {}}
    for s in seeds:
        report["seeds"][str(s)] = gate(s, r1, (r2t, r2m, r2meta))
    verdict = {}
    for T in TS:
        plants = all(report["seeds"][str(s)]["plants"]["all"] for s in seeds)
        holds = all(report["seeds"][str(s)]["deciding"][str(T)]["holds_pre_registered"] for s in seeds)
        r1o = all(report["seeds"][str(s)]["deciding"][str(T)]["holds_R1_only_NOT_DECIDING"] for s in seeds)
        verdict[str(T)] = {"LEG1": "PASS" if (plants and holds) else "FAIL",
                           "R1_only_NOT_DECIDING": "HOLDS" if r1o else "does not hold"}
    report["plants_all_seeds"] = all(report["seeds"][str(s)]["plants"]["all"] for s in seeds)
    report["verdict"] = verdict
    text = json.dumps(report, indent=1, sort_keys=True, default=float)
    from adaptive_apex.governance.gate_report import write_record, write_report
    path = write_record(text, a.record) if a.record else write_report(report, "mc_cl803_2_tif_fees.json")
    print(json.dumps({"R1": report["R1"]["first"] + " .. " + report["R1"]["last"],
                      "R2_minutes": report["R2"]["minutes"],
                      "plants": {s: {k: v for k, v in report["seeds"][s]["plants"].items()
                                     if k in ("G1", "G2", "G3", "G4")} for s in report["seeds"]},
                      "verdict": verdict}, indent=1))
    print(f"report: {path}")
    return 0 if report["plants_all_seeds"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
