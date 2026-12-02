"""R-CL964-1 gate: the fee-counted time in force of a live sub-day Kraken order, on a FRESH window.

F153 / CL-964 (session A8, 2026-12-02). Pre-registered in
`research/R-CL964-1-kraken-tif-fresh-window.md` section 4 (commit 1c5aeb93) BEFORE this file existed.

It re-runs R-CL803-2's leg 1 (`scripts/mc_cl803_2_tif_fees.py`, imported UNCHANGED as M, with
`scripts/mc_cl521_tif.py` as G) on ONE real world, F: Binance BTCUSDT 1-minute closes from
2026-11-01 00:00 to 2026-12-01 00:00 UTC, fetched ONCE into a frozen copy under
`artifacts/mc_cl964_1_tif_fresh_window/minutes/` (`--fetch`), never into the live store.

ONE constant of M is rebound at run time: `M.ALPHA = 0.05 / 6` (the three arms scored a second
time on real data: six scorings). Nothing else of M or G is changed.

ARMS: ioc (baseline); ptt_1, ptt_5, ptt_15 (post at the touch for T minutes, then cancel and cross).
RUNGS, q, RULES, REPS: M's. WORLDS: F (deciding); S-twin, S-mom, S-rev and S-run per (T, rung), built
as M.gate builds them, at F's minute volatility.

DECIDING (fixed by the pre-registration):
  PASS for T  HOLDS on F, both rules, rung (80,40), q = 0.5, on EVERY seed; plants G1-G6 on every seed
  FAIL        no T passes and every plant passes
  VOID        any plant fails
PLANTS: G1-G4 M's own (zero-fee reproduction, must win, must lose, fee omission caught);
  G5 F holds >= 1,000 decisions under EACH rule (R2's defect); G6 the file scored is the file fetched
  (sha256) and spans 2026-11-01 00:01 .. 2026-12-01 00:00.

The gate measures only: the 2026-11-11 ruling (IOC) stands whatever it reads.
No clock is read. Determinism: numpy Generators seeded from (seed, cell).
"""
from __future__ import annotations

import argparse
import datetime as dt
import hashlib
import json
import sys
from pathlib import Path

import numpy as np

REPO = Path(__file__).resolve().parents[1]
for _p in (REPO, REPO / "scripts"):
    if str(_p) not in sys.path:
        sys.path.insert(0, str(_p))

import mc_cl521_tif as G                                     # noqa: E402  (imported unchanged)
import mc_cl803_2_tif_fees as M                              # noqa: E402  (imported unchanged)

M.ALPHA = 0.05 / 6                                           # six scorings (pre-registration section 4)

R24 = {
    "red": [
        "G4 fee-omission twin (M's): every candidate fill charged the maker fee; on S-run at (80,40) it must "
        "read better than the honest candidate with a CI excluding 0, for every T.",
        "G3 must-lose world S-run (M's): at (80,40) every T must read WORSE than IOC.",
        "G5 decision floor: F under 1,000 decisions for either rule makes the run VOID (R2 held 0).",
    ],
    "green": [
        "G1 (M's): at (0,0) with q = 0, IOC's rows equal mc_cl521_tif.simulate's rows exactly on every world.",
        "G2 (M's): on S-rev at (80,40), q = 0, T = 5 BEATS IOC.",
        "G6: the window scored is the window fetched (sha256), 2026-11-01 00:01 .. 2026-12-01 00:00.",
    ],
    "same_path": ("Every arm, plant and twin is scored by M.fills() and M.Cell on the same world, rule, "
                  "picks and latency draws; a twin changes only the fee charged."),
    "seeds": {"fixed": [803, 1065, 80302], "fresh": [96412]},
}

PREREG = "1c5aeb93"
SYM = "BTC-USD.CC"
START = dt.datetime(2026, 11, 1, tzinfo=dt.timezone.utc)
END = dt.datetime(2026, 12, 1, tzinfo=dt.timezone.utc)
FIRST, LAST = "2026-11-01 00:01", "2026-12-01 00:00"
FLOOR = 1000
OUT = REPO / "artifacts" / "mc_cl964_1_tif_fresh_window"
MIN_DIR = OUT / "minutes"


def window_file() -> Path:
    from adaptive_apex.series import minute_bars as mb
    return mb.path_for(SYM, MIN_DIR)


def sha256(p: Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest()


def fetch(fetched_on: str) -> dict:
    """The ONE fetch the pre-registration allows: refuses if the frozen file already exists."""
    from adaptive_apex.series import minute_bars as mb
    p = window_file()
    if p.exists():
        raise SystemExit(f"REFUSED: {p} exists; the window is fetched once")
    MIN_DIR.mkdir(parents=True, exist_ok=True)
    got = mb.fetch_window(SYM, START, END, fetched_on=fetched_on, cache_dir=MIN_DIR)
    got.update(file=str(p.relative_to(REPO)).replace("\\", "/"), sha256=sha256(p),
               coverage=mb.coverage(mb.read(SYM, MIN_DIR)))
    return got


def load_f():
    from adaptive_apex.series import minute_bars as mb
    rows = mb.read(SYM, MIN_DIR)
    ts = np.array([t.timestamp() for t, _ in rows])
    px = np.array([float(v) for _, v in rows])
    return ts, px, mb.coverage(rows)


def gate(seed, f):
    out = {"seed": seed, "worlds": {}}
    ts1, mid1 = f
    sig = float(np.std(np.diff(np.log(mid1))[np.diff(ts1) == 60]))
    worlds = {"F": f}
    rng = np.random.default_rng([seed, 1])
    for name, kind in (("S-twin", "walk"), ("S-mom", "momentum"), ("S-rev", "revert")):
        worlds[name] = G.synth(rng, M.VENUE, 60, sig, kind, 80000.0)
    g1 = True
    for name, (ts, mid) in worlds.items():
        out["worlds"][name], ok = M.run_world(seed, name, ts, mid)
        g1 &= ok
    for T in M.TS:
        for taker, maker in M.RUNGS:
            drift = 2 * (taker - maker) / T
            ts, mid = M.synth_run(np.random.default_rng([seed, 2, T, int(taker)]), sig, drift)
            name = f"S-run|T={T}|{taker:g}/{maker:g}"
            out["worlds"][name], ok = M.run_world(seed, name, ts, mid, rungs=((taker, maker),),
                                                  ts_list=(T,))
            g1 &= ok
    W = out["worlds"]
    g2 = W["S-rev"]["reversal"]["5"]["0.0"]["80/40"]["C1"] == "BEATS"
    g3 = {T: W[f"S-run|T={T}|80/40"]["momentum"][str(T)]["0.0"]["80/40"]["C1"] for T in M.TS}
    g4 = {T: W[f"S-run|T={T}|80/40"]["momentum"][str(T)]["G4_twin_minus_honest_bps"] for T in M.TS}
    dec = {rule: W["F"][rule]["decisions"] for rule in M.RULES}
    out["plants"] = {"G1": g1, "G2": g2, "G3": all(v == "WORSE" for v in g3.values()),
                     "G3_by_T": g3, "G4": all(v["hi"] < 0 for v in g4.values()), "G4_by_T": g4,
                     "G5": all(n >= FLOOR for n in dec.values()), "G5_decisions": dec}
    out["plants"]["all"] = all(out["plants"][k] for k in ("G1", "G2", "G3", "G4", "G5"))
    (tk, mk), q = M.DECIDING
    key = f"{tk:g}/{mk:g}"
    out["deciding"] = {}
    for T in M.TS:
        cells = {}
        for rule in M.RULES:
            w = W["F"][rule]
            cells[f"F|{rule}"] = ("NO DECISIONS" if w.get("NO_DECISIONS")
                                  else w[str(T)][str(q)][key]["HOLDS"])
        out["deciding"][str(T)] = {"cells": cells, "holds": all(v is True for v in cells.values())}
    return out


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--fetch", metavar="FETCHED_ON", help="fetch the window ONCE (a UTC date) and stop")
    ap.add_argument("--sha256", help="the sha256 printed at fetch (G6)")
    ap.add_argument("--seed", type=int, action="append", help="default: 803, 1065, 80302, 96412")
    ap.add_argument("--record", help="a NEW record under artifacts/ (gate_report.write_record)")
    a = ap.parse_args(argv)
    if a.fetch:
        print(json.dumps(fetch(a.fetch), sort_keys=True))
        return 0
    if not a.sha256:
        raise SystemExit("REFUSED: --sha256 (the fetch's digest) is required to score (G6)")
    seeds = a.seed or (R24["seeds"]["fixed"] + R24["seeds"]["fresh"])
    p = window_file()
    digest = sha256(p)
    ts, px, cov = load_f()
    g6 = digest == a.sha256 and tuple(cov or ()) == (FIRST, LAST)
    days = sorted({int(t // 86400) for t in ts})
    report = {"pre_registration": PREREG, "alpha": M.ALPHA, "ci_level": 1 - M.ALPHA, "reps": M.REPS,
              "h_bps": M.H_BPS, "queue": M.QUEUE, "floor": FLOOR,
              "F": {"file": str(p.relative_to(REPO)).replace("\\", "/"), "sha256": digest,
                    "minutes": int(len(ts)), "coverage": cov, "utc_days": len(days)},
              "G6": g6, "seeds": {}}
    for s in seeds:
        report["seeds"][str(s)] = gate(s, (ts, px))
    plants = g6 and all(report["seeds"][str(s)]["plants"]["all"] for s in seeds)
    verdict = {}
    for T in M.TS:
        holds = all(report["seeds"][str(s)]["deciding"][str(T)]["holds"] for s in seeds)
        verdict[str(T)] = "VOID" if not plants else ("PASS" if holds else "FAIL")
    report["plants_all_seeds"] = plants
    report["verdict"] = verdict
    report["leg1"] = ("VOID" if not plants else
                      "PASS" if any(v == "PASS" for v in verdict.values()) else "FAIL")
    text = json.dumps(report, indent=1, sort_keys=True, default=float)
    from adaptive_apex.governance.gate_report import write_record, write_report
    path = write_record(text, a.record) if a.record else write_report(report, "mc_cl964_1_tif_fresh_window.json")
    print(json.dumps({"F": report["F"], "G6": g6,
                      "plants": {s: {k: v for k, v in report["seeds"][s]["plants"].items()
                                     if k in ("G1", "G2", "G3", "G4", "G5", "G5_decisions")}
                                 for s in report["seeds"]},
                      "verdict": verdict, "leg1": report["leg1"]}, indent=1, default=float))
    print(f"report: {path}")
    return 0 if plants else 1


if __name__ == "__main__":
    raise SystemExit(main())
