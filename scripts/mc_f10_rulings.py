"""Break-test for the two owner rulings that block wave 3 cluster F10-LOOP-COST-INPUT:
CL-14 (the toll gate's bar) and CL-152 (a new ISUS cost schedule from measured fees).

Research only. Reads the estate's records; writes nothing outside
`artifacts/f10_rulings_2026-10-09/`. No holdout is re-read: every real-cell figure comes
from statistics already recorded on judged rows (`f28.cost_dial_bps`, the dev-window gross
capture per round trip) or from `artifacts/cl65_sesoi_2026-10-09/result.json`.

PART A  CL-14, the record: what the toll gate is, what sits downstream of it, and what a
        higher multiple would have done to the 14 distinct passes and the 5,463 judged rows.
PART B  CL-14, planted worlds on the REAL cell configurations (8 registered instruments x 16
        loop families, from the CL-65 v2 table): per world a known gross edge per round trip,
        a dev window, a holdout, and the pipeline as built (toll -> the judge's cost door ->
        the statistical door -> R-ECON-1 at the deployed size). Measured per toll multiple:
        false kills of ECONOMIC edges, false passes of UNECONOMIC ones, compute saved.
PART C  CL-152, the record: the three ISUS "drift" pairs reproduced, then re-read against what
        the venue says it actually priced and against the registry's ratified v3.

Truth classes (R1, primary): R-ECON-1's ratified text (addendum 619) — *"half of any
backtest's profit disappears ... the half that remains must still cover the costs at least
twice over"* — so a TRUE gross edge mu is ECONOMIC when mu >= 2c, with c the all-in round trip
at the size the ratified L = 30% framework deploys (addendum 665). UNECONOMIC is mu < c (it
loses money). Between is MARGINAL (profitable, below the ruled bar).

Modelling choices (E, chosen a priori, stated): per-trip returns Gaussian with sd
sigma_bar x sqrt(h); the tuned candidate is the best of M = 10 on dev (the toll sees the
grid's default candidate, `rs.GRIDS[family][1]`, so it carries no selection); the statistical
door is CL-41's one-sided per-trip t at 1.645 on the holdout, net of the cost the loop charges;
the judge's cost door is `robustness_gate`'s cost_sr <= gross_sr / 3, which on round trips is
capture >= 3c; R-ECON-1 reads the full-backtest gross capture against max(4c, c + 50).

Seed 20261009. Deterministic: two runs must print the same sha1.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import math
import re
import sys
from datetime import date
from pathlib import Path

import numpy as np

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO))
OUT = REPO / "artifacts" / "f10_rulings_2026-10-09"

#: The loop's cost constants (scripts/loop_background.py: CLASS_COST, DEFAULT_COST), read
#: there and pinned here so the artifact says what was simulated.
TODAY_CONST = {"kraken": 160.0, "ibkr_fx": 4.0, "ibkr_equity": 11.02}
#: -1e9 is NO toll at all (every cell reaches the screen) — the reference for what the
#: break-even floor itself costs
K_GRID = (-1e9, 1.0, 1.5, 2.0, 3.0, 4.0)
TRUTH_MULT = (0.0, 0.5, 0.9, 1.5, 2.0, 3.0, 4.0, 6.0, 10.0)
HOLDOUT_YEARS = (1.5, 2.75, 5.5)
M_SELECT = 10
T_DOOR = 1.645


def sha1(p: Path) -> str:
    return hashlib.sha1(p.read_bytes()).hexdigest()[:12]


def jl(p: Path):
    with open(p, encoding="utf-8") as fh:
        for line in fh:
            if line.strip():
                yield json.loads(line)


# ----------------------------------------------------------------------------- PART A
def part_a() -> dict:
    import yaml
    hunt = yaml.safe_load((REPO / "config" / "hunt_config.yaml").read_text(encoding="utf-8"))
    loop_src = (REPO / "scripts" / "loop_background.py").read_text(encoding="utf-8")
    consts = {
        "min_capture_toll_multiple": hunt.get("min_capture_toll_multiple"),
        "CLASS_COST_line": next(l for l in loop_src.splitlines() if l.startswith("CLASS_COST =")),
        "DEFAULT_COST_line": next(l for l in loop_src.splitlines() if l.startswith("DEFAULT_COST =")),
        "judge_cost_door_line": next(l.strip() for l in loop_src.splitlines()
                                     if "ceiling = sr_g / 3.0" in l),
    }

    def toll_cost(inst: str) -> float:
        # approximate: the loop prefers a published cost block where one resolves; the
        # class constant otherwise. Stated as an approximation in the artifact.
        if inst.endswith(".CC") or inst.endswith("-USD"):
            return 160.0
        if inst.endswith(".FOREX"):
            return 4.0
        return 11.02

    # toll refusals by the multiple they missed
    pat = re.compile(r"toll gate: (-?[\d.]+)bps/trip < ([\d.]+)x cost (\d+)bps")
    toll_rows, neg = 0, 0
    for r in jl(REPO / "data" / "loop_state" / "bg_progress.jsonl"):
        m = pat.match(str(r.get("outcome", "")))
        if m:
            toll_rows += 1
            neg += float(m.group(1)) <= 0
    # judged rows: the dev capture each carried, against the toll's constant
    judged, doors = [], {"FAILED": 0, "PASSED": 0, "other": 0}
    for f in ("bg_failures.jsonl", "bg_passes.jsonl"):
        for r in jl(REPO / "data" / "loop_state" / f):
            s = (r.get("g1_doors") or {}).get("cost_speed_limit")
            doors[s if s in doors else "other"] += 1
            cap = (r.get("f28") or {}).get("cost_dial_bps")
            if cap is None:
                continue
            judged.append({"inst": r["instrument"], "fam": r["family"],
                           "iv": r.get("interval"), "cap": float(cap),
                           "mult": float(cap) / toll_cost(r["instrument"]),
                           "final": bool(r.get("final_pass")),
                           "g1": r.get("g1_state")})
    by_k = {}
    for k in K_GRID[1:]:
        below = [j for j in judged if j["mult"] < k]
        by_k[str(k)] = {"judged_rows_removed": len(below),
                        "share_of_judged_with_f28": round(len(below) / len(judged), 4),
                        "final_passes_removed": sum(j["final"] for j in below),
                        "g1_passed_removed": sum(j["g1"] == "PASSED" for j in below)}
    passes = sorted({(j["inst"], j["fam"], str(j["iv"])): j for j in judged if j["final"]}.values(),
                    key=lambda j: j["mult"])
    # the priced passes at their ratified deployed size (CL-65 v2 rejudge)
    cl65 = json.loads((REPO / "artifacts" / "cl65_sesoi_2026-10-09" / "result.json").read_text(encoding="utf-8"))
    priced = []
    for r in cl65["rejudge"]:
        if r.get("all_in_rt_at_size") is None or r.get("capture_bps_dev") is None:
            priced.append({"cell": r.get("cell"), "unpriced": True,
                           "note": "no all-in cost at size or no recorded capture in the CL-65 v2 rejudge"})
            continue
        c = r["all_in_rt_at_size"]
        cap = r["capture_bps_dev"]
        priced.append({"cell": r["cell"], "capture_bps_dev": round(cap, 1),
                       "all_in_rt_at_size": round(c, 2),
                       "multiple_at_size": round(cap / c, 2) if c else None,
                       "r_econ_1_at_size": r["r_econ_1_at_size"],
                       "killed_by_toll_at": [k for k in K_GRID[1:] if cap < k * c]})
    return {"constants": consts, "toll_refusals": toll_rows,
            "toll_refusals_capture_le_0": neg,
            "toll_refusals_capture_le_0_share": round(neg / max(toll_rows, 1), 4),
            "judge_cost_door_outcomes": doors,
            "judged_rows_with_dev_capture": len(judged),
            "judged_multiple_quantiles": {q: round(float(np.quantile([j["mult"] for j in judged], q)), 2)
                                          for q in (0.05, 0.25, 0.5, 0.75)},
            "raise_effect_on_judged_rows": by_k,
            "distinct_passes_dev_multiple_vs_toll_const": [
                {"cell": f"{j['inst']} {j['fam']} {j['iv']}", "capture_bps": round(j["cap"], 1),
                 "multiple": round(j["mult"], 1)} for j in passes],
            "priced_passes_at_deployed_size": priced,
            "approximation": ("toll cost per judged row is the loop's class constant by symbol "
                              "suffix; rows whose cost came from a published venue block (300 "
                              "toll rows in the 2026-10-08 audit) are read at the constant")}


# ----------------------------------------------------------------------------- PART B
def configs():
    d = json.loads((REPO / "artifacts" / "cl65_sesoi_2026-10-09" / "result.json").read_text(encoding="utf-8"))
    sig = d["sigma_bar"]
    out = []
    for r in d["sesoi_table"]:
        sd = sig[r["sym"]] * math.sqrt(r["h"]) * 1e4      # bps per round trip
        out.append({"sym": r["sym"], "fam": r["family"], "cls": r["class"],
                    "N": r["N"], "sd": sd, "c": r["c_all_in"], "c_today": TODAY_CONST[r["class"]]})
    return out


def simulate(cfgs, reps, rng, *, shuffle_truth=False):
    """Returns per-world arrays. Vectorised over reps for each (config, truth, span)."""
    recs = {k: [] for k in ("cls", "mult", "c", "mu", "cap_dev0", "cap_dev_t", "cap_ho", "n_dev", "n_ho", "sd", "c_today")}
    for cf in cfgs:
        for m in TRUTH_MULT:
            for yh in HOLDOUT_YEARS:
                n_ho = max(int(round(cf["N"] * yh)), 0)
                n_dev = max(int(round(cf["N"] * 3 * yh)), 1)
                mu = m * cf["c"]
                se_d = cf["sd"] / math.sqrt(n_dev)
                z = rng.standard_normal((reps, M_SELECT))
                cap0 = mu + z[:, 0] * se_d
                capt = mu + z.max(axis=1) * se_d
                cap_ho = mu + rng.standard_normal(reps) * (cf["sd"] / math.sqrt(max(n_ho, 1)))
                for k, v in (("cls", [cf["cls"]] * reps), ("mult", np.full(reps, m)),
                             ("c", np.full(reps, cf["c"])), ("mu", np.full(reps, mu)),
                             ("cap_dev0", cap0), ("cap_dev_t", capt), ("cap_ho", cap_ho),
                             ("n_dev", np.full(reps, n_dev)), ("n_ho", np.full(reps, n_ho)),
                             ("sd", np.full(reps, cf["sd"])), ("c_today", np.full(reps, cf["c_today"]))):
                    recs[k].append(np.asarray(v))
    W = {k: np.concatenate(v) for k, v in recs.items()}
    if shuffle_truth:
        perm = rng.permutation(len(W["mu"]))
        W["mult_label"] = W["mult"][perm]
    else:
        W["mult_label"] = W["mult"]
    return W


def pipeline(W, k, *, toll_cost, judge_cost, recon, cost_door=True):
    toll = W["cap_dev0"] >= k * toll_cost
    door_c = (W["cap_dev_t"] >= 3.0 * judge_cost) if cost_door else np.ones_like(toll)
    n_ho = W["n_ho"]
    t = (W["cap_ho"] - judge_cost) / (W["sd"] / np.sqrt(np.maximum(n_ho, 1)))
    door_s = (n_ho >= 2) & (t > T_DOOR)
    funded = toll & door_c & door_s
    if recon:
        bt = (W["cap_dev_t"] * W["n_dev"] + W["cap_ho"] * n_ho) / (W["n_dev"] + n_ho)
        funded &= bt >= np.maximum(4 * W["c"], W["c"] + 50.0)
    return toll, funded


def score(W, toll, funded):
    m = W["mult_label"]
    econ, unecon, marg = m >= 2.0, m < 1.0, (m >= 1.0) & (m < 2.0)
    f = lambda mask, x: round(float(x[mask].mean()), 4) if mask.any() else None
    return {"toll_kill_of_economic": f(econ, ~toll), "funded_economic": f(econ, funded),
            "funded_marginal": f(marg, funded), "funded_uneconomic": f(unecon, funded),
            "stopped_at_toll_all": round(float((~toll).mean()), 4),
            "funded_by_truth_multiple": {str(t): f(m == t, funded) for t in TRUTH_MULT}}


#: Two priors over the truth grid, for per-1,000-cell counts (E): UNIFORM over the nine
#: multiples, and NULL60 — 60% of cells carry no edge (addendum 481's planted universe),
#: the other 40% spread evenly over the eight non-zero multiples.
PRIORS = {"uniform": {t: 1 / len(TRUTH_MULT) for t in TRUTH_MULT},
          "null60": {t: (0.6 if t == 0.0 else 0.4 / (len(TRUTH_MULT) - 1)) for t in TRUTH_MULT}}


def per_1000(by_mult: dict, prior: dict) -> dict:
    econ = sum(prior[t] * (by_mult[str(t)] or 0) for t in TRUTH_MULT if t >= 2.0) * 1000
    unec = sum(prior[t] * (by_mult[str(t)] or 0) for t in TRUTH_MULT if t < 1.0) * 1000
    marg = sum(prior[t] * (by_mult[str(t)] or 0) for t in TRUTH_MULT if 1.0 <= t < 2.0) * 1000
    return {"economic_funded": round(econ, 2), "marginal_funded": round(marg, 2),
            "uneconomic_funded": round(unec, 2),
            "false_discovery_share": round(unec / (econ + marg + unec), 4) if (econ + marg + unec) else None}


PIPES = {
    # what runs today: every cost the loop reads is its class constant; R-ECON-1 at the
    # deployed size is ratified (665) and not wired (owed register row)
    "today": dict(toll="today", judge="today", recon=False, cost_door=True),
    # the ruled end state: cost input fixed (CL-06/CL-17, G09/G20) and R-ECON-1 at size wired
    "ruled": dict(toll="size", judge="size", recon=True, cost_door=True),
    # the cost input fixed, R-ECON-1 not yet wired
    "cost_fixed_no_recon": dict(toll="size", judge="size", recon=False, cost_door=True),
    # PLANT: a bare pipeline where the toll is the ONLY cost guard (no cost door, no R-ECON-1)
    # — the harness must SEE a benefit from raising k when one exists
    "PLANT_bare": dict(toll="size", judge="size_zero", recon=False, cost_door=False),
}


def part_b(reps: int, seed: int) -> dict:
    rng = np.random.default_rng(seed)
    cfgs = configs()
    W = simulate(cfgs, reps, rng)
    out = {"n_worlds": int(len(W["mu"])), "configs": len(cfgs), "reps": reps, "pipelines": {}}
    for name, p in PIPES.items():
        tc = W["c_today"] if p["toll"] == "today" else W["c"]
        jc = {"today": W["c_today"], "size": W["c"], "size_zero": W["c"]}[p["judge"]]
        res = {}
        for k in K_GRID:
            toll, funded = pipeline(W, k, toll_cost=tc, judge_cost=jc, recon=p["recon"],
                                    cost_door=p["cost_door"])
            s = score(W, toll, funded)
            byc = {}
            for cls in ("ibkr_equity", "ibkr_fx", "kraken"):
                mask = W["cls"] == cls
                sub = {kk: v[mask] for kk, v in W.items()}
                byc[cls] = score(sub, toll[mask], funded[mask])
            s["by_class"] = byc
            res[str(k)] = s
        base = res["1.0"]
        for k in K_GRID:
            r = res[str(k)]
            r["per_1000_cells"] = {}
            for pn, pr in PRIORS.items():
                now, b0 = per_1000(r["funded_by_truth_multiple"], pr), per_1000(base["funded_by_truth_multiple"], pr)
                lost = b0["economic_funded"] - now["economic_funded"]
                stopped = b0["uneconomic_funded"] - now["uneconomic_funded"]
                r["per_1000_cells"][pn] = {**now, "economic_lost_vs_k1": round(lost, 2),
                                           "uneconomic_stopped_vs_k1": round(stopped, 2),
                                           "economic_lost_per_uneconomic_stopped":
                                               round(lost / stopped, 2) if stopped > 0 else None}
            r["economic_lost_vs_k1"] = (round(1 - r["funded_economic"] / base["funded_economic"], 4)
                                        if base["funded_economic"] else None)
            r["uneconomic_stopped_vs_k1"] = (round(1 - r["funded_uneconomic"] / base["funded_uneconomic"], 4)
                                             if base["funded_uneconomic"] else None)
        out["pipelines"][name] = res
    # plants
    P = {}
    toll, funded = pipeline(W, 1e9, toll_cost=W["c"], judge_cost=W["c"], recon=True)
    P["kill_all_toll_kills_every_economic_edge"] = score(W, toll, funded)["toll_kill_of_economic"] == 1.0
    Ws = simulate(cfgs, max(reps // 4, 50), np.random.default_rng(seed + 1), shuffle_truth=True)
    toll, funded = pipeline(Ws, 1.0, toll_cost=Ws["c"], judge_cost=Ws["c"], recon=True)
    s = score(Ws, toll, funded)
    P["shuffled_truth_discrimination"] = round(s["funded_economic"] - s["funded_uneconomic"], 4)
    P["shuffled_truth_RED"] = abs(P["shuffled_truth_discrimination"]) < 0.02
    bare = out["pipelines"]["PLANT_bare"]
    P["bare_pipeline_raise_to_2_stops_uneconomic"] = bare["2.0"]["uneconomic_stopped_vs_k1"]
    P["bare_pipeline_benefit_SEEN"] = (bare["2.0"]["uneconomic_stopped_vs_k1"] or 0) > 0.2
    out["plants"] = P
    return out


# ----------------------------------------------------------------------------- PART C
def part_c() -> dict:
    from adaptive_apex.execution.cost_registry import build_default_registry, VERSION_STEPS
    from adaptive_apex.execution.venue_fee_measure import drift_vs_registry, latest_measurements
    from adaptive_apex.execution.venue_fee_measure import HEALTH_DATA_DIR as HD
    reg = build_default_registry()
    lm = [r for r in latest_measurements(str(REPO / HD) if not Path(HD).is_absolute() else HD)
          if r.get("instrument") == "ISUS"]
    today_drift = [v for v in drift_vs_registry(lm, on="2026-10-09", registry=reg)
                   if v.get("status") != "UNMEASURED"]

    def comm_bps(size, as_of, known_by=None):
        est = reg.resolve(instrument_id="ISUS", venue_id="ibkr", account_class="retail_spot",
                          side="BUY", size_usd=size, as_of_timestamp=as_of, known_by=known_by)
        return est.commission.bps, f"{est.schedule_id}@{est.schedule_version}"

    amt = re.compile(r"^\s*([0-9][0-9,]*\.?[0-9]*)\s+([A-Z]{3})")
    band = re.compile(r"([0-9.]+)\s*\.\.\.\s*([0-9.]+)\s+([A-Z]{3})")
    rows = []
    for r in _rows(REPO / "data" / "health" / "ibkr_cost_previews.jsonl"):
        if r.get("symbol") != "ISUS" or r.get("commission_bps") is None:
            continue
        resp = r.get("raw_response") or {}
        a = amt.match(str((resp.get("amount") or {}).get("amount") or ""))
        b = band.search(str((resp.get("amount") or {}).get("commission") or ""))
        ordered, ccy = (float(a.group(1).replace(",", "")), a.group(2)) if a else (None, None)
        lo, hi = (float(b.group(1)), float(b.group(2))) if b else (None, None)
        day = date.fromisoformat(r["run_on"])
        as_rep, sched_rep = comm_bps(float(r["notional_usd"]), day)
        v3_ord, sched_v3 = comm_bps(ordered, day, known_by=date(2026, 10, 9)) if ordered else (None, None)
        rows.append({
            "run_on": r["run_on"], "requested_notional": r["notional_usd"],
            "has_Y08_ordered_amount_field": "ordered_amount" in r,
            "venue_priced": f"{ordered} {ccy}", "venue_commission_band": [lo, hi, b.group(3) if b else None],
            "recorded_commission_bps": r["commission_bps"],
            "registry_as_drift_reads_it": {"bps": round(as_rep, 3), "schedule": sched_rep,
                                           "at_size": r["notional_usd"], "known_by": r["run_on"]},
            "true_commission_bps_vs_what_was_priced": {"lo": round(lo / ordered * 1e4, 2),
                                                      "hi": round(hi / ordered * 1e4, 2)} if ordered else None,
            "registry_v3_at_what_was_priced": ({"bps": round(v3_ord, 2), "schedule": sched_v3,
                                               "gbp": round(v3_ord / 1e4 * ordered, 4),
                                               "inside_venue_band": lo - 0.005 <= v3_ord / 1e4 * ordered <= hi + 0.005}
                                              if ordered else None),
            "ratio_recorded_vs_true_lo": round(r["commission_bps"] / (lo / ordered * 1e4), 4) if ordered else None,
        })
    # 574's eight points against the CURRENT registry
    lad = []
    for r in _rows(REPO / "artifacts" / "ibkr_tier_2026-10-05" / "isus_ladder_buy.jsonl"):
        b = band.search(str(((r.get("response") or {}).get("amount") or {}).get("commission") or ""))
        if not b:
            continue
        n = float(r["notional_gbp"])
        v3, sc = comm_bps(n, date(2026, 10, 9))
        g = v3 / 1e4 * n
        lad.append({"gbp": n, "band": [float(b.group(1)), float(b.group(2))], "v3_gbp": round(g, 4),
                    "inside": float(b.group(1)) - 0.005 <= g <= float(b.group(2)) + 0.005, "schedule": sc})
    # what the ISUS cost is at plausible deployed sizes, v2 vs v3 (all-in round trip)
    def rt(size, as_of, known_by=None):
        tot = 0.0
        for side in ("BUY", "SELL_TO_CLOSE"):
            e = reg.resolve(instrument_id="ISUS", venue_id="ibkr", account_class="retail_spot",
                            side=side, size_usd=size, as_of_timestamp=as_of, known_by=known_by)
            tot += sum(getattr(e, c).bps for c in ("commission", "spread_cost", "slippage",
                                                   "market_impact", "transaction_tax",
                                                   "fx_conversion", "custody_platform"))
        return round(tot, 2)
    sizes = {str(s): {"v2_(as_of_2026-10-01,known_then)": rt(s, date(2026, 10, 1)),
                      "v3_(as_of_2026-10-09)": rt(s, date(2026, 10, 9)),
                      "restated_(as_of_2026-10-01,known_2026-10-09)": rt(s, date(2026, 10, 1), date(2026, 10, 9))}
             for s in (500, 1000, 2000, 5000, 10000)}
    steps = [s.__dict__ if hasattr(s, "__dict__") else s._asdict() for s in VERSION_STEPS
             if s.instrument_id == "ISUS"]
    return {"drift_as_the_nightly_reads_it": today_drift, "preview_rows": rows,
            "ladder_574_against_registry_today": lad,
            "ladder_all_inside": all(x["inside"] for x in lad),
            "isus_round_trip_bps_by_size": sizes,
            "version_steps": [{k: str(v) for k, v in s.items()} for s in steps]}


def _rows(p: Path):
    return list(jl(p)) if p.exists() else []


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--seed", type=int, default=20261009)
    ap.add_argument("--reps", type=int, default=400)
    a = ap.parse_args()
    OUT.mkdir(parents=True, exist_ok=True)
    inputs = ["config/hunt_config.yaml", "scripts/loop_background.py",
              "artifacts/cl65_sesoi_2026-10-09/result.json", "data/health/ibkr_cost_previews.jsonl",
              "artifacts/ibkr_tier_2026-10-05/isus_ladder_buy.jsonl",
              "adaptive_apex/execution/cost_registry.py", "adaptive_apex/execution/venue_fee_measure.py"]
    res = {"seed": a.seed, "inputs_sha1": {p: sha1(REPO / p) for p in inputs},
           "A_cl14_record": part_a(), "B_cl14_mc": part_b(a.reps, a.seed), "C_cl152": part_c()}
    blob = json.dumps(res, indent=1, sort_keys=True, default=str)
    (OUT / "result.json").write_text(blob, encoding="utf-8")
    print("sha1", hashlib.sha1(blob.encode()).hexdigest()[:12])
    B = res["B_cl14_mc"]
    for name, r in B["pipelines"].items():
        print(f"\n[{name}]  k: toll-kill(econ) funded(econ) funded(marg) funded(unecon) lost-vs-k1 unecon-stopped-vs-k1 stopped-at-toll")
        for k in K_GRID:
            s = r[str(k)]
            print(f"  {k:>4}: {s['toll_kill_of_economic']:.3f} {s['funded_economic']:.3f} "
                  f"{s['funded_marginal']:.3f} {s['funded_uneconomic']:.4f} {s['economic_lost_vs_k1']} "
                  f"{s['uneconomic_stopped_vs_k1']} {s['stopped_at_toll_all']:.3f} | "
                  + " | ".join(f"{pn}: econ {v['economic_funded']} unecon {v['uneconomic_funded']} "
                               f"FDR {v['false_discovery_share']} lost/stopped {v['economic_lost_per_uneconomic_stopped']}"
                               for pn, v in s["per_1000_cells"].items()))
        for cls in ("ibkr_equity", "ibkr_fx", "kraken"):
            print(f"    {cls}: " + "  ".join(f"k{k}: kill {r[str(k)]['by_class'][cls]['toll_kill_of_economic']} "
                                            f"econ {r[str(k)]['by_class'][cls]['funded_economic']} "
                                            f"unecon {r[str(k)]['by_class'][cls]['funded_uneconomic']}"
                                            for k in (1.0, 2.0, 4.0)))
    print("\nplants", json.dumps(B["plants"]))
    print("A", json.dumps({k: res["A_cl14_record"][k] for k in ("toll_refusals", "toll_refusals_capture_le_0_share", "judge_cost_door_outcomes", "judged_multiple_quantiles")}))
    print("A raise", json.dumps(res["A_cl14_record"]["raise_effect_on_judged_rows"]))
    print("A passes", json.dumps(res["A_cl14_record"]["distinct_passes_dev_multiple_vs_toll_const"]))
    print("A priced", json.dumps(res["A_cl14_record"]["priced_passes_at_deployed_size"]))
    C = res["C_cl152"]
    print("C drift", json.dumps([(v.get("measured_bps"), v.get("registered_bps"), v.get("schedule"), v.get("notional_usd")) for v in C["drift_as_the_nightly_reads_it"]]))
    for r in C["preview_rows"]:
        print("C row", json.dumps(r))
    print("C ladder all inside:", C["ladder_all_inside"], len(C["ladder_574_against_registry_today"]))
    print("C sizes", json.dumps(C["isus_round_trip_bps_by_size"]))


if __name__ == "__main__":
    main()
