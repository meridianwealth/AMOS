r"""Break test for `research/strategy_risk_fit.py` — the drawdown door, transformed.

    python scripts/mc_strategy_risk_fit.py            # planted worlds + plants
    python scripts/mc_strategy_risk_fit.py --real     # + the census on real judged cells

THE QUESTION. Does the per-strategy measurement say what the theory says the
ruled ladder does to each kind of strategy — and does it say it on real data?

PLANTED WORLDS (a priori, stated): 1,500-bar development series, daily, edge
annual Sharpe ~0.6 (mu 0.0004, sigma 0.01):
  IID       random walk with drift — Kaminski & Lo Prop. 1: premium <= 0
  MOMENTUM  AR(1) rho +0.35 — premium > 0, proportional to persistence
  MEANREV   AR(1) rho -0.35 — premium more negative than IID
  CRASH     two-state Markov: normal (mu>0) and a persistent crash state
            (mu -0.004, mean stay 40 bars, ~8% of time) — losses persist,
            the case drawdown control exists for: premium > 0, DD saved

INVARIANTS (twins must hold, plants must break):
  S   size: on IID the verdict reads ADDS in at most 5% of worlds
  P   ~~direction: mean premium CRASH > 0 and MOMENTUM > 0 > MEANREV, and
      MEANREV < IID~~ — REFUTED on its first run (2026-10-09) and replaced, not
      loosened: the ladder's premium was NEGATIVE on CRASH and ~0 on MOMENTUM.
      A Kaminski-Lo stop with re-entry run through the SAME harness (the
      positive control below) reads +0.0126 on MOMENTUM and -0.0227 on IID —
      the paper's two signs — so the harness measures correctly and the
      negative premium is the RULED LADDER's, a finding. The control also
      reads negative on CRASH: that world's 40-bar crashes whipsaw a 10-bar
      stop, so "premium > 0 under crashes" was a mis-specified expectation,
      not a harness failure. Politis-White blocks were tried (they select
      <= 17 here) and changed nothing. P is now two claims the theory makes:
  P   ordering: the ladder's premium rises with persistence,
      MEANREV < IID < MOMENTUM (Kaminski & Lo: "directly proportional to the
      magnitude of return persistence")
  V   validity: the positive control (a 10-bar 3% stop with re-entry) reads
      premium < 0 on IID and > 0 on MOMENTUM through this harness
  D   the ladder SAVES drawdown on CRASH: managed p95 < unmanaged p95 in
      >= 90% of worlds
  G   `gates` is False on every record
PLANTS:
  --plant-iid-resampler   block length 1 (an iid shuffle) on the same worlds:
                          the persistence is destroyed, so P must fail on
                          MOMENTUM/CRASH (Bailey & Lopez de Prado's warning)
  --plant-lookahead       the ladder reads bar t's own drawdown before
                          trading it: hindsight, so S must fail on IID
  --plant-gates           a record that gates: G must fail
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
import math
import random
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO))

from adaptive_apex.research import strategy_risk_fit as srf  # noqa: E402
from adaptive_apex.research.drawdown_limit import calculate  # noqa: E402
from adaptive_apex.research.monte_carlo import path_risk     # noqa: E402

R24 = {
    "red": [
        "--plant-iid-resampler: block length 1 erases loss persistence; the premium's direction on MOMENTUM/CRASH must fail (P RED)",
        "--plant-lookahead: the ladder reads the bar it trades; IID premium reads ADDS above size (S RED)",
        "--plant-gates: a record with gates True (G RED)",
    ],
    "green": [
        "the shipped measure on the same planted worlds: size, direction, drawdown saved and gates all hold",
    ],
    "same_path": "each plant is the shipped measure with exactly one property reversed, on the same seeded worlds",
    "seeds": {"fixed": [20261009, 20261010], "fresh": "the run day"},
}
ARTIFACT = REPO / "artifacts" / "mc_strategy_risk_fit.json"
WORLDS = 60
N_DEV = 1500


def world(kind: str, rng: random.Random) -> list:
    mu, s = 0.0004, 0.01
    if kind == "CRASH":
        out, crash = [], False
        for _ in range(N_DEV):
            crash = (rng.random() < 1 / 40) != crash if crash else rng.random() < 1 / 460
            out.append(rng.gauss(-0.004 if crash else mu + 0.0004, s))
        return out
    rho = {"IID": 0.0, "MOMENTUM": 0.35, "MEANREV": -0.35}[kind]
    e, out = 0.0, []
    for _ in range(N_DEV):
        e = rho * e + rng.gauss(0, s) * math.sqrt(1 - rho * rho)
        out.append(mu + e)
    return out


def _lookahead_manage(returns, *, limit):
    """PLANT: the multiplier for bar t computed AFTER seeing bar t."""
    from adaptive_apex.testing.risk_switches import evaluate_risk_tier
    lvl, peak, out, stopped = 1.0, 1.0, [], False
    for r in returns:
        if stopped:
            out.append(0.0); continue
        t_lvl = lvl * math.exp(r); t_peak = max(peak, t_lvl)
        dd = (t_peak - t_lvl) / t_peak
        mult = evaluate_risk_tier(book_drawdown=dd, ruled_dd_limit=limit,
                                  es_used_fraction=0.0).multiplier
        g = mult * r
        out.append(g); lvl *= math.exp(g); peak = max(peak, lvl)
        stopped = mult == 0.0
    return out, stopped, False


def _kl_control(returns, *, limit):
    """POSITIVE CONTROL: Kaminski & Lo's 0/1 stop with re-entry — out when the
    trailing 10-bar cumulative return falls below -3%, back in when it turns
    positive. Parameters a priori; it exists to prove the harness can SEE a
    positive stopping premium where the theory says one exists."""
    out, win, inn = [], [], True
    for r in returns:
        out.append(r if inn else 0.0)
        win = (win + [r])[-10:]
        c = sum(win)
        if inn and c < -0.03:
            inn = False
        elif not inn and c > 0:
            inn = True
    return out, False, False


def run(seed: int, plant: str = "") -> dict:
    rng = random.Random(seed)
    orig = srf.manage
    if plant == "lookahead":
        srf.manage = _lookahead_manage
    try:
        res = {}
        for kind in ("IID", "MOMENTUM", "MEANREV", "CRASH"):
            rows = []
            for w in range(WORLDS):
                dev = world(kind, rng)
                try:
                    lim = calculate(dev, bootstrap_p95=path_risk(
                        dev, seed=seed + w, paths=400).maxdd_p95).binding_loss
                except Exception as exc:                  # noqa: BLE001
                    rows.append({"raised": type(exc).__name__}); continue
                block = 1.0 if plant == "iid" else srf.DEFAULT_BLOCK
                f = srf.measure(dev, limit=lim, horizon=252,
                                periods_per_year=252, seed=seed * 7 + w,
                                paths=200, block_length=block)
                rec = f.as_record()
                if plant == "gates":
                    rec["gates"] = True
                rows.append(rec)
            ok = [r for r in rows if "raised" not in r]
            res[kind] = {
                "worlds": len(rows), "raised": len(rows) - len(ok),
                "adds": sum(r["verdict"] == "ADDS" for r in ok) / len(ok),
                "costs": sum(r["verdict"] == "COSTS" for r in ok) / len(ok),
                "mean_premium": sum(r["stopping_premium"] for r in ok) / len(ok),
                "dd_saved_share": sum(r["maxdd_p95_managed"] < r["maxdd_p95_unmanaged"] for r in ok) / len(ok),
                "mean_stop_out_rate": sum(r["stop_out_rate"] for r in ok) / len(ok),
                "mean_persistence": sum(r["loss_persistence"] or 0 for r in ok) / len(ok),
                "gates_ever": any(r["gates"] for r in ok),
            }
        # V: the positive control through the SAME harness and worlds' seeds
        if plant != "lookahead":
            srf.manage = _kl_control
            crng = random.Random(seed + 1)
            res["_control"] = {}
            for kind in ("IID", "MOMENTUM"):
                prem = []
                for w in range(WORLDS // 2):
                    dev = world(kind, crng)
                    try:
                        lim = calculate(dev, bootstrap_p95=path_risk(
                            dev, seed=seed + w, paths=300).maxdd_p95).binding_loss
                    except Exception:                     # noqa: BLE001
                        continue
                    prem.append(srf.measure(
                        dev, limit=lim, horizon=252, periods_per_year=252,
                        seed=seed * 5 + w, paths=150,
                        block_length=1.0 if plant == "iid" else srf.DEFAULT_BLOCK).stopping_premium)
                res["_control"][kind] = sum(prem) / len(prem)
        return res
    finally:
        srf.manage = orig


def judge(res: dict) -> dict:
    S = res["IID"]["adds"] <= 0.05
    P = (res["MEANREV"]["mean_premium"] < res["IID"]["mean_premium"]
         < res["MOMENTUM"]["mean_premium"])
    ctl = res.get("_control", {})
    V = bool(ctl) and ctl["IID"] < 0 < ctl["MOMENTUM"]
    D = res["CRASH"]["dd_saved_share"] >= 0.90
    G = not any(v["gates_ever"] for k, v in res.items() if not k.startswith("_"))
    return {"S": S, "P": P, "V": V, "D": D, "G": G,
            "green": S and P and V and D and G}


def census(limit_cells: int = 60) -> dict:
    """The measurement on REAL judged daily cells: each family's DEFAULT
    candidate at the loop's default cost on the cell's first 75% — an
    approximation of the judged dev stream (rows do not carry the candidate),
    stated."""
    import scripts.run_specifications as rs
    import scripts.loop_background as lb
    cells, passed = {}, set()
    for f, is_pass in (("bg_passes.jsonl", True), ("bg_failures.jsonl", False)):
        for line in (REPO / "data" / "loop_state" / f).read_text(encoding="utf-8").splitlines():
            try:
                r = json.loads(line)
            except ValueError:
                continue
            if r.get("interval") != "1d":
                continue
            key = (r.get("instrument"), r.get("family"))
            cells.setdefault(key, False)
            if is_pass:
                cells[key] = True
    keys = sorted(cells)
    random.Random(20261009).shuffle(keys)
    keys = sorted(k for k in keys if cells[k]) + [k for k in keys if not cells[k]][:limit_cells]
    out = []
    for inst, fam in keys:
        p = REPO / "data" / "cache" / f"{inst.replace('.', '_')}_daily.csv"
        if not p.exists() or fam not in rs.GRIDS:
            continue
        ser = []
        for line in p.read_text(encoding="utf-8").splitlines()[1:]:
            parts = line.split(",")
            if len(parts) >= 2 and parts[1] and float(parts[1]) > 0:
                ser.append((parts[0], float(parts[1])))
        if len(ser) < 800:
            continue
        try:
            net = rs.single_returns({inst: ser}, fam, rs.GRIDS[fam][1], lb.DEFAULT_COST)
            dev = [x for x in net[: int(len(net) * 0.75)]]
            lim = calculate(dev, bootstrap_p95=path_risk(dev, seed=11, paths=400).maxdd_p95).binding_loss
            rec = srf.shadow_record(dev, limit=lim, horizon=252, periods_per_year=252, seed=13)
        except Exception as exc:                          # noqa: BLE001
            rec = {"verdict": "UNMEASURED", "reason": f"{type(exc).__name__}: {str(exc)[:120]}"}
        out.append({"cell": f"{inst} {fam}", "passed": cells[(inst, fam)],
                    **{k: rec.get(k) for k in ("verdict", "stopping_premium", "premium_lo", "premium_hi",
                                               "stop_out_rate", "maxdd_p95_unmanaged", "maxdd_p95_managed",
                                               "loss_persistence", "limit", "reason")}})
    tally = {}
    for grp in ("passed", "failed"):
        rows = [r for r in out if r["passed"] == (grp == "passed")]
        tally[grp] = {"cells": len(rows),
                      **{v: sum(r["verdict"] == v for r in rows) for v in ("ADDS", "NEUTRAL", "COSTS", "UNMEASURED")},
                      "stop_out_rate_mean": (sum(r["stop_out_rate"] or 0 for r in rows if r["stop_out_rate"] is not None)
                                             / max(1, sum(r["stop_out_rate"] is not None for r in rows)))}
    return {"tally": tally, "cells": out}


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--real", action="store_true")
    ap.add_argument("--fresh", action="store_true")
    ap.add_argument("--no-write", action="store_true")
    a = ap.parse_args(argv)
    seeds = list(R24["seeds"]["fixed"])
    if a.fresh:
        seeds.append(int(dt.date.today().strftime("%Y%m%d")) + 3)
    out, all_ok, plants = {"seeds": seeds, "runs": {}}, True, 0
    for s in seeds:
        twin = run(s); jt = judge(twin)
        print(f"twin@{s}: {jt} control {twin.get('_control')} " + "; ".join(f"{k} prem {v['mean_premium']:+.4f} adds {v['adds']:.2f} costs {v['costs']:.2f} ddsaved {v['dd_saved_share']:.2f} stop {v['mean_stop_out_rate']:.3f}" for k, v in twin.items() if not k.startswith("_")))
        all_ok &= jt["green"]
        pres = {}
        for p in ("iid", "lookahead", "gates"):
            r = run(s, p); jp = judge(r); plants += 1
            all_ok &= not jp["green"]
            pres[p] = {"judge": jp, "res": r}
            print(f"  plant {p}@{s}: {'RED' if not jp['green'] else 'GREEN(!)'} {jp}")
        out["runs"][str(s)] = {"twin": twin, "twin_judge": jt, "plants": pres}
    if a.real:
        out["census"] = census()
        print("census:", out["census"]["tally"])
    out["verdict"] = f"{'GREEN' if all_ok and plants else 'RED'}: {plants} plants run"
    print(out["verdict"])
    if not a.no_write:
        ARTIFACT.write_text(json.dumps(out, indent=1, sort_keys=True), encoding="utf-8")
    return 0 if all_ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
