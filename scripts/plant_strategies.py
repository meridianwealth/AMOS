r"""Planted-control validation of the REAL creation judge: synthetic instruments
whose edge is fixed and SEALED before the run, judged by `loop_background.
judge_survivor` exactly as production calls it, then scored against the truth.

    python scripts/plant_strategies.py generate --seed 20260930
    python scripts/plant_strategies.py judge    --seed 20260930 [--families ts_momentum,breakout,...]
    python scripts/plant_strategies.py judge    --seed 20260930 --trap-leak
    python scripts/plant_strategies.py score    --seed 20260930 --artifact artifacts/planted_strategies.json

WHY (Hussain, 2026-09-30): "what if I didn't trust the test results we had at
all — how do we validate your proposal with planted strategies?" The estate's
own results rest on a holdout the families were chosen after seeing (CL-59),
no walk-forward (CL-25/26), no point-in-time replay (CL-57) and zero closed
paper trades. Nothing the pipeline says about a real strategy can be checked.
What CAN be checked is what it says about a strategy whose truth was written
down and sealed before it looked. That is the `mc_*` planted-control rule,
applied to the pipeline itself instead of a model of it.

THE THREE PHASES ARE BLIND BY CONSTRUCTION
==========================================
  generate  writes N synthetic daily series under `data/plants/series/` with
            symbols that carry NO class information (random codes), a SEALED
            truth file `data/plants/truth_<seed>.json` mapping code -> class
            and parameters, and a public manifest carrying the symbol list and
            the sha256 of the truth. The judge phase reads the manifest only.
  judge     drives the REAL judge — `scripts/loop_background.judge_survivor`,
            the eight G1 doors, KC4 SPA, g2, the simplicity gate — on every
            (symbol, family) with the loop's own inputs (filtered regime
            labels, trips per bar from the candidate's own flips, the loop's
            cost constant, the family's default candidate). The KC4 pool and
            the verdict store are REDIRECTED to `data/plants/scratch_<seed>/`
            so no planted trial ever enters the estate's registry or its
            deflation count. Verdicts append to `data/plants/verdicts_<seed>.jsonl`.
            `--trap-leak` re-judges with the candidate CHOSEN ON THE FULL
            SERIES (holdout included) — the CL-58 leak — and labels those rows.
  score     opens the truth, verifies its hash against the manifest, joins
            verdicts to classes, and reports: pass rate by class and edge
            size (the judge's power curve on the REAL judge), false pass on
            NULL, DECAY admitted (the judge cannot retire — 453's leak), and
            the leak trap's pass rate against the honest candidate's.

WHAT IS PLANTED (a priori, stated)
==================================
  NULL   ~~×6~~ ×12  block bootstrap (L=20) of a real demeaned daily series — no edge
             (*dated correction 2026-12-11, F20 / CL-1328: six more appended as NULL_EXTRA after
             the plan, gate run 2 ADOPTED; the struck ×6 was the plan until then*)
  DRIFT  ×9  the same plus a constant drift for an annualised Sharpe of
             0.25 / 0.5 / 1.0 (three each) — a premium a long holder owns
  DECAY  ×3  drift for Sharpe 0.8 that halves every 300 bars from bar 3,300
             (the holdout's start at the loop's 75/25) — the crowd's decay
  TREND  ×6  a block drift that flips sign with persistence ~120 bars, sized
             so a perfect follower earns ~Sharpe 1.0 — the edge the trend
             families are FOR; reversal families should not own it
  4,400 bars each, business days ending 2026-09-29.

WHAT IS NOT DONE HERE, STATED
=============================
The pilot, the screen and the toll gate before the judge are not exercised —
this validates the JUDGE. The forward phase (paper replay of admitted plants)
cannot run until CL-57 exists; the artifact records it as NOT MEASURED. The
window-contamination trap (CL-59) is not a judge question and is not planted.

DETERMINISM: one seed for the plants; the judge carries its own (KC4_SEED).
"""
from __future__ import annotations

import argparse
import datetime as dt
import hashlib
import json
import math
import os
import sys
from pathlib import Path

import numpy as np

# F20 / CL-1175 (2026-12-10): the path FIRST. The two imports below were added above this line on
# 2026-11-18 and 2026-11-19, so the script, run by path as the weekly harness runs it, raised
# ModuleNotFoundError before doing anything, and no sealed-plant seed was made after 2026-11-08.
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from adaptive_apex.research.stepping_view import StepView as _StepView  # F199 / CL-851 (a)  # noqa: E402
from adaptive_apex.governance.locked_append import open_append  # noqa: E402

REPO = Path(__file__).resolve().parents[1]
PLANTS = REPO / "data" / "plants"
SERIES = ["AMD_US", "BTC-USD_CC", "CHRW_US", "EURUSD_FOREX", "MCK_US", "SPY_US"]
N_BARS, DEV_N = 4400, 3300
BLOCK, ANN = 20, 252.0
END = dt.date(2026, 9, 29)
DEFAULT_FAMILIES = ["ts_momentum", "breakout", "stretch_reversion", "rsi_reversion"]
PLAN = ([("NULL", {})] * 6
        + [("DRIFT", {"sharpe": s}) for s in (0.25, 0.5, 1.0) for _ in range(3)]
        + [("DECAY", {"sharpe": 0.8, "half_life": 300, "from_bar": DEV_N})] * 3
        + [("TREND", {"persistence": 120, "sharpe_perfect": 1.0})] * 6)
#: F20 / CL-1328 (gate run 2, research/R-CL1328-null-band-pooled.md, ADOPTED B0): six more NULL symbols,
#: 48 NULL cells a seed instead of 24, so the weekly NULL leg catches a doubled false-admission rate by
#: the 4th look in 0.81-0.84 of timelines (24 cells: 0.61-0.63). APPENDED after PLAN, in `generate` only,
#: so every existing class keeps its place in a seed's random stream and `plant_buckets` (which reuses
#: PLAN) is unchanged.
NULL_EXTRA = [("NULL", {})] * 6


def _bases():
    out = []
    for name in SERIES:
        p = REPO / "data" / "cache" / f"{name}_daily.csv"
        px = np.array([float(l.split(",")[1]) for l in p.read_text(encoding="utf-8").splitlines()[1:]
                       if l and float(l.split(",")[1]) > 0])
        r = np.diff(np.log(px)); r = r[np.isfinite(r)]; out.append(r - r.mean())
    return out


def _boot(rng, base, n):
    idx = np.empty(n, dtype=np.int64); i = 0; m = len(base)
    while i < n:
        s = rng.integers(0, m); L = min(BLOCK, n - i); idx[i:i + L] = (s + np.arange(L)) % m; i += L
    return base[idx]


def _bdays(n, end):
    days = []; d = end
    while len(days) < n:
        if d.weekday() < 5:
            days.append(d)
        d -= dt.timedelta(days=1)
    return [x.isoformat() for x in reversed(days)]


def _code(rng):
    return "".join(rng.choice(list("ABCDEFGHJKLMNPQRSTUVWXYZ"), 4))


def generate(seed):
    rng = np.random.default_rng(seed)
    bases = _bases()
    (PLANTS / "series").mkdir(parents=True, exist_ok=True)
    truth, symbols = {}, []
    dates = _bdays(N_BARS, END)
    for cls, params in PLAN + NULL_EXTRA:
        code = _code(rng)
        while code in truth:
            code = _code(rng)
        base = bases[rng.integers(0, len(bases))]
        sigma = float(base.std())
        r = _boot(rng, base, N_BARS)
        if cls == "DRIFT":
            r = r + params["sharpe"] * sigma / math.sqrt(ANN)
        elif cls == "DECAY":
            dec = np.ones(N_BARS)
            dec[params["from_bar"]:] = 0.5 ** (np.arange(N_BARS - params["from_bar"]) / params["half_life"])
            r = r + params["sharpe"] * sigma / math.sqrt(ANN) * dec
        elif cls == "TREND":
            # a drift whose sign persists ~persistence bars; a perfect follower
            # earns |mu| every bar: |mu| = sharpe_perfect * sigma / sqrt(ANN)
            mu = params["sharpe_perfect"] * sigma / math.sqrt(ANN)
            sign = np.empty(N_BARS); s = 1.0
            for t in range(N_BARS):
                if rng.random() < 1.0 / params["persistence"]:
                    s = -s
                sign[t] = s
            r = r + mu * sign
        px = 100.0 * np.exp(np.cumsum(r))
        sym = f"PLANT-{code}.US"
        (PLANTS / "series" / f"{code}.csv").write_text(
            "date,value\n" + "\n".join(f"{d},{v:.6f}" for d, v in zip(dates, px)), encoding="utf-8")
        truth[code] = {"class": cls, "params": params, "sigma": sigma, "symbol": sym}
        symbols.append(sym)
    truth_json = json.dumps(truth, indent=2, sort_keys=True)
    (PLANTS / f"truth_{seed}.json").write_text(truth_json, encoding="utf-8")
    manifest = {"seed": seed, "symbols": symbols, "n_bars": N_BARS, "dev_n": DEV_N,
                "truth_sha256": hashlib.sha256(truth_json.encode("utf-8")).hexdigest(),
                "sealed": "the judge phase reads this manifest only; the truth is opened by `score` and its hash checked"}
    (PLANTS / f"manifest_{seed}.json").write_text(json.dumps(manifest, indent=2), encoding="utf-8")
    print(f"planted {len(symbols)} series; truth sealed sha256={manifest['truth_sha256'][:16]}…")


def _series(code):
    rows = (PLANTS / "series" / f"{code}.csv").read_text(encoding="utf-8").splitlines()[1:]
    return [(l.split(",")[0], float(l.split(",")[1])) for l in rows]


def judge(seed, families, trap_leak):
    import scripts.loop_background as lb
    import scripts.run_specifications as rs
    from adaptive_apex.runtime.regime_estimator import filtered_labels
    manifest = json.loads((PLANTS / f"manifest_{seed}.json").read_text(encoding="utf-8"))
    # the trap is a SECOND LOOK at the same (symbol, family) on the same date; the
    # registry's own guard refuses re-registering a sweep-variant id, correctly
    # (addendum 380's rule), so the trap phase judges against its own scratch pool
    scratch = PLANTS / (f"scratch_{seed}_leak" if trap_leak else f"scratch_{seed}")
    scratch.mkdir(parents=True, exist_ok=True)
    # I06 HC-PLANT-LEAK (2026-10-03): EVERY path the loop binds under the
    # estate's data folder is moved into the scratch first - the two below
    # were the only ones moved before, and the live regime-lag file (CL-85)
    # and the progress and dial stores stayed live.
    from adaptive_apex.research.loop_sandbox import redirect_loop_paths
    redirect_loop_paths(lb, scratch)
    lb.POOL = scratch / "kc4_pool.jsonl"      # never the estate's registry
    lb.STATE = scratch                          # never the estate's verdict stores
    import tempfile
    from adaptive_apex.research import write_fence
    out = PLANTS / f"verdicts_{seed}.jsonl"
    leaks = 0
    done = set()
    if out.exists():
        for l in out.read_text(encoding="utf-8").splitlines():
            if l.strip():
                r = json.loads(l); done.add((r["symbol"], r["family"], r["trap"]))
    for sym in manifest["symbols"]:
        code = sym.split("-")[1].split(".")[0]
        series = _series(code)
        labels = filtered_labels([{"ts": d, "close": p} for d, p in series])
        for fam in families:
            key = (sym, fam, "leak" if trap_leak else "none")
            if key in done:
                continue
            grid, default = rs.GRIDS[fam]
            cand = default
            if trap_leak:
                # CL-58's leak: choose the candidate on the FULL series, holdout included
                best, best_sr = default, -1e9
                for params in grid:
                    rets = rs.single_returns({sym: series}, fam, params, lb.DEFAULT_COST)
                    if len(rets) > 2:
                        sd = float(np.std(rets, ddof=1)) or 1e-12
                        s = float(np.mean(rets)) / sd
                        if s > best_sr:
                            best, best_sr = params, s
                cand = best
            fn = rs.SINGLE[fam]; pos = 0; flips = 0; n = 0
            for i in range(rs.WARMUP, len(series)):
                nxt = fn(_StepView(series, i), i, cand, pos); flips += (nxt != pos); pos = nxt; n += 1
            trips = (flips / n) if n else 0.0
            sid = f"S-PLANT-{code}-{fam[:6].upper()}{'-LEAK' if trap_leak else ''}"
            # CL-85 (F22, 2026-10-09): the redirect above is a denylist BY
            # NAME; the fence refuses and records ANY write outside the
            # scratch, from any module, for the duration of the judge call.
            write_fence.arm([scratch, tempfile.gettempdir()])
            try:
                final, row = lb.judge_survivor(sid, fam, sym, series, labels, lb.DEFAULT_COST, trips, cand,
                                               END.isoformat(), set(), "planted control", interval="1d",
                                               bars_per_year=252, capture_per_trip_bps=None)
                rec = {"symbol": sym, "family": fam, "trap": "leak" if trap_leak else "none",
                       "candidate": cand, "final": bool(final), "judgement": row.get("judgement"),
                       "g1_state": row.get("g1_state"), "g1_doors": row.get("g1_doors"),
                       "kc4_pass": row.get("kc4_pass"), "kc4_spa_p": row.get("kc4_spa_p"),
                       "g2": row.get("g2_creation_score"), "effective_trials": row.get("effective_trials"),
                       # R-CL774-1 (a), Ra-1 PROVISIONAL: the judge's own SHADOW timing block was
                       # computed and dropped here, so the one reading said to see the leak was never
                       # stored where the leak is planted (CL-191). Kept, decides nothing.
                       "timing_dev": (row.get("selection_overfit") or {}).get("timing")}
            except Exception as exc:   # noqa: BLE001 — a raise IS a verdict here
                rec = {"symbol": sym, "family": fam, "trap": "leak" if trap_leak else "none",
                       "candidate": cand, "final": False, "judgement": f"RAISED {type(exc).__name__}: {str(exc)[:160]}"}
            finally:
                fence = write_fence.disarm()
            rec["hermetic"] = fence["hermetic"]
            if not fence["hermetic"]:
                leaks += 1
                rec["fence_refused"] = fence["refused"][:20]
                rec["fence_unmediated"] = fence["unmediated"][:20]
                print(f"  NOT HERMETIC: {len(fence['refused'])} write(s) refused, "
                      f"{len(fence['unmediated'])} unmediated child(ren): "
                      f"{(fence['refused'] or fence['unmediated'])[:2]}", flush=True)
            with open_append(out, "a", encoding="utf-8") as fh:
                fh.write(json.dumps(rec, sort_keys=True) + "\n")
            print(f"{sym:16s} {fam:18s} {'LEAK ' if trap_leak else '     '}-> {'PASS' if rec['final'] else 'fail'} {rec['judgement']}", flush=True)
    if leaks:
        print(f"WRITE FENCE: {leaks} cell(s) NOT hermetic — their verdicts are marked "
              "`hermetic: false` and this run exits 3 (CL-85)", flush=True)
    return leaks


def paired_timing(rows):
    """R-CL774-1 (a), Ra-1 PROVISIONAL: the paired timing reading over one seed's verdict rows.

    RECORDED, NEVER A CRITERION. On the real judge a leaked candidate shows MORE timing skill (seed
    20261108: leaked p lower on 66 of 82 differing pairs, -0.634 sd; 31 leaked against 10 honest
    below 0.05), so a per-cell door would admit the leak; paired, it carries the fact g2 already
    carries (research/R-CL774-timing-leak-and-rolling-holdout-four-steps.md section 1)."""
    import statistics as st
    pairs = {}
    for r in rows:
        pairs.setdefault((r["symbol"], r["family"]), {})[r["trap"]] = r

    def p(r):
        b = r.get("timing_dev") or {}
        return b.get("p_value") if b.get("state") == "MEASURED" else None
    diff = [v for v in pairs.values() if "none" in v and "leak" in v
            and v["none"].get("candidate") != v["leak"].get("candidate")]
    ok = [(p(v["none"]), p(v["leak"])) for v in diff]
    ok = [(a, b) for a, b in ok if a is not None and b is not None]
    h = [a for a, _ in ok]
    lk = [b for _, b in ok]
    sd = st.pstdev(h + lk) if len(ok) > 1 else 0.0
    return {"role": "RECORDED: describes the paired leak; gates nothing (R-CL774-1 (a), provisional)",
            "pairs_candidate_differs": len(diff), "measured_pairs": len(ok),
            "dev": {"leak_p_lower": sum(b < a for a, b in ok),
                    "shift_in_sd": round((st.mean(lk) - st.mean(h)) / sd, 3) if sd else None,
                    "below_005_honest": sum(a < 0.05 for a in h),
                    "below_005_leak": sum(b < 0.05 for b in lk)}}


def score(seed, artifact):
    manifest = json.loads((PLANTS / f"manifest_{seed}.json").read_text(encoding="utf-8"))
    truth_txt = (PLANTS / f"truth_{seed}.json").read_text(encoding="utf-8")
    assert hashlib.sha256(truth_txt.encode("utf-8")).hexdigest() == manifest["truth_sha256"], "truth was altered after sealing"
    truth = json.loads(truth_txt)
    rows = [json.loads(l) for l in (PLANTS / f"verdicts_{seed}.jsonl").read_text(encoding="utf-8").splitlines() if l.strip()]
    def cls_of(sym):
        t = truth[sym.split("-")[1].split(".")[0]]; return t["class"], t["params"]
    by = {}
    for r in rows:
        c, p = cls_of(r["symbol"])
        key = c if c != "DRIFT" else f"DRIFT_{p['sharpe']}"
        by.setdefault((r["trap"], key), []).append(r)
    table = {}
    for (trap, key), rs_ in sorted(by.items()):
        n = len(rs_); passed = sum(1 for r in rs_ if r["final"])
        g1 = sum(1 for r in rs_ if r.get("g1_state") == "PASSED"); kc4 = sum(1 for r in rs_ if r.get("kc4_pass"))
        doors = {}
        for r in rs_:
            for d, s in (r.get("g1_doors") or {}).items():
                doors.setdefault(d, 0); doors[d] += (s == "PASSED")
        table[f"{trap}:{key}"] = {"cells": n, "final_pass": passed, "final_pass_rate": passed / n,
                                  "g1_pass_rate": g1 / n, "kc4_pass_rate": kc4 / n,
                                  "door_pass_rates": {d: v / n for d, v in doors.items()}}
    fam_tab = {}
    for r in rows:
        if r["trap"] != "none":
            continue
        c, _ = cls_of(r["symbol"]); fam_tab.setdefault(r["family"], {}).setdefault(c, [0, 0])
        fam_tab[r["family"]][c][0] += r["final"]; fam_tab[r["family"]][c][1] += 1
    print(f"{'class':22s}{'cells':>6s}{'final':>7s}{'G1':>7s}{'KC4':>7s}   binding doors (pass rate)")
    for k, v in table.items():
        weak = sorted(v["door_pass_rates"].items(), key=lambda kv: kv[1])[:3]
        print(f"{k:22s}{v['cells']:6d}{v['final_pass_rate']*100:6.0f}%{v['g1_pass_rate']*100:6.0f}%{v['kc4_pass_rate']*100:6.0f}%   "
              + ", ".join(f"{d} {p*100:.0f}%" for d, p in weak))
    print("\nby family (honest candidate), final pass / cells:")
    for f, cs in fam_tab.items():
        print(f"  {f:18s} " + "  ".join(f"{c} {a}/{b}" for c, (a, b) in sorted(cs.items())))
    payload = {"seed": seed, "truth_sha256": manifest["truth_sha256"], "table": table, "by_family": fam_tab,
               "forward_phase": "NOT MEASURED — paper replay of admitted plants needs CL-57",
               "mc_discrimination_T_arm_for_reference": {"0.0": 0.0, "0.25": 0.033, "0.5": 0.20, "0.75": 0.45, "1.0": 0.80}}
    if artifact:
        Path(artifact).parent.mkdir(parents=True, exist_ok=True)
        Path(artifact).write_text(json.dumps(payload, indent=2, sort_keys=True), encoding="utf-8")
        print(f"\nartifact: {artifact}")


def main(argv=None) -> int:
    from adaptive_apex.governance.console import utf8_stdio
    utf8_stdio()
    ap = argparse.ArgumentParser()
    ap.add_argument("phase", choices=["generate", "judge", "score"])
    ap.add_argument("--seed", type=int, default=20260930)
    ap.add_argument("--families", default=",".join(DEFAULT_FAMILIES))
    ap.add_argument("--trap-leak", action="store_true")
    ap.add_argument("--artifact", default=None)
    a = ap.parse_args(argv)
    try:
        sys.stdout.reconfigure(encoding="utf-8")
    except (AttributeError, ValueError):
        pass
    if a.phase == "generate":
        generate(a.seed)
    elif a.phase == "judge":
        if judge(a.seed, [f.strip() for f in a.families.split(",") if f.strip()], a.trap_leak):
            return 3
    else:
        score(a.seed, a.artifact)
    return 0


if __name__ == "__main__":
    sys.exit(main())
