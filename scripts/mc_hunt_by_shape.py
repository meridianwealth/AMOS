"""MC gate for F08 `HUNT-BY-SHAPE` (fault rows CL-21, CL-34, CL-77, CL-113).

Five invariants, each on a stated world, each with the plant that must turn it
RED and the twin that must stay GREEN (R-24). The verdict line names how many
plants actually RAN — a gate once claimed "GREEN with every plant RED" with
zero plants run.

I1  CL-113, ON REAL DATA. For cached daily series (every k-th by name, blind to
    results), every effect of the loop's 16 is screened with the loop's OWN
    position code (`rs.SINGLE[family]` over `rs.GRIDS[family][1]`) and its own
    bare on/off comparison on the dev span. Under the OLD shape-keyed id, every
    effect after the first of its shape READ the first effect's verdict. The
    measurement: how often that inherited verdict DISAGREES with the verdict
    the effect's own positions give. GREEN twin: the rule-keyed id (each
    effect served its own) disagrees 0 times by construction — asserted, not
    assumed. RED plant `--plant-shape-keyed-probe`: the old key, which must
    show a non-zero disagreement for the defect to be real.
    Limit, stated: the loop filters dev dates through regime `labels`; this
    measurement uses every date, so its dev span is a superset.

I2  THE BHY FLOOR. A phase of m looks, m−1 exact-discrete null p-values and
    ONE edge at the calibration floor b = 0. GREEN: draws sized by
    `look_ledger.draws_needed(m)` discover it. RED plant
    `--plant-fixed-999-draws`: screen_core's default 999 draws cannot, at the
    m the estate's own cost gate admits.

I3  THE PROPOSAL AGAINST THE ALTERNATIVES, under the dependence the research
    names. Looks' statistics z ~ N(mu, 1) with a fraction pi1 of true edges;
    calibrated p = (b+1)/(D+1), b ~ Binomial(D, 1−Phi(z)) (Phipson & Smyth's
    exact estimator). Worlds: independent; positively correlated (a common
    factor, rho 0.5 — PRDS); NEGATIVELY paired (rho −0.8, the trend-against-
    stretch pair on one instrument — not PRDS). Rules: per-look 5% (the
    estate today), BHY at 999 draws, BH at sized draws, BHY at sized draws
    (the build). Reported: realised FDR and power. GREEN: the build's FDR ≤ q
    (+3 SE) in every world. RED plant `--plant-per-look-control`: per-look 5%
    in place of BHY breaches q on the null-heavy world.

I4  THE HUNT ON THE REAL REGISTRY UNIVERSE. `shape_hunt.plan_phase` over every
    registered (instrument, venue, class) key, the loop's five bar sizes, the
    loop's own effect-to-shape map, at $1,000 and $10,000 clips. Reported: m,
    every refusal by reason, the sized draws and the reversal reading. GREEN:
    every refusal is NAMED (no cell vanishes). RED plant
    `--plant-drop-refusals`: a planner that silently drops refused cells
    leaves cells unaccounted.

I5  THE TWO COST OWNERS. CL-77 component (3) names the REGISTRY; the live loop
    prices from the fabric's published cost blocks (G09). Reported: how many
    of the loop's cached daily instruments each owner would admit per shape.
    A reading, not a verdict: the disagreement is the finding (R4 (a)).

Usage:
    py -3.14 scripts/mc_hunt_by_shape.py              # the gate, fixed seed
    py -3.14 scripts/mc_hunt_by_shape.py --all-plants
    py -3.14 scripts/mc_hunt_by_shape.py --seed <run day>
"""

from __future__ import annotations

import argparse
import json
import math
import os
import sys
from collections import Counter, defaultdict
from datetime import date
from pathlib import Path

import numpy as np

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO))

R24 = {
    "red": ["--plant-shape-keyed-probe: the old SCREEN id without the rule serves the first effect's verdict to every effect of its shape -> I1 disagreement > 0 (plant seen)",
            "--plant-fixed-999-draws: screen_core's default draws at the estate's m cannot reach a lone BHY discovery -> I2 RED (plant seen)",
            "--plant-per-look-control: per-look 5% in place of phase-end BHY breaches the FDR level on the null-heavy world -> I3 RED (plant seen)",
            "--plant-drop-refusals: a planner that drops refused cells leaves cells unaccounted -> I4 RED (plant seen)"],
    "green": ["the unplanted run: rule-keyed ids disagree 0 times with each rule's own verdict; sized draws discover the lone edge; BHY at sized draws holds FDR <= q in every dependence world; every refused cell is named; exit 0"],
    "same_path": "each plant changes ONE line of the same path its twin runs: the id key, the draw count, the control, the refusal accounting",
    "seeds": {"fixed": [20261007], "fresh": "--seed <run day> on demand"},
}

OUT = REPO / "artifacts" / "mc_hunt_by_shape.json"
CACHE = REPO / "data" / "cache"
BAR_SIZES = ("1d", "1h", "15m", "1wk", "4h")


def _load_loop():
    import importlib.util
    spec = importlib.util.spec_from_file_location("lb_gate", REPO / "scripts" / "loop_background.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def _effect_shapes(lb):
    from adaptive_apex.research import known_knowns
    out = {}
    for eff, fam in lb.EFFECTS:
        if eff == "faber_sma":
            shape = "ma_cross"
        elif eff in lb.KU_HYPS:
            shape = lb.KU_HYPS[eff][0]
        else:
            shape = known_knowns.by_name(eff).shape
        out[eff] = (fam, shape)
    return out


def _read_series(path):
    rows = []
    with open(path, encoding="utf-8") as fh:
        next(fh, None)
        for line in fh:
            parts = line.strip().split(",")
            if len(parts) < 2:
                continue
            try:
                v = float(parts[1])
            except ValueError:
                continue
            if v > 0:
                rows.append((parts[0][:10], v))
    return rows


# ------------------------------------------------------------------ I1
def _i1_series_verdicts(lb, *, every_k, max_series=None):
    """F118 / CL-1023 (session A7, research/R-CL1023-hunt-by-shape-growth.md): each sampled series' verdict per
    effect, computed ONCE. The twin and the plant read the same verdicts; only their keying differs. Returns
    (series sampled, [verdict map per USED series])."""
    import scripts.run_specifications as rs
    from adaptive_apex.research.holdout import boundary_for_dated
    shapes = _effect_shapes(lb)
    files = sorted(p for p in CACHE.glob("*_daily.csv"))[::every_k]
    if max_series:
        files = files[:max_series]
    per_series = []
    for f in files:
        series = _read_series(f)
        if len(series) < rs.WARMUP + 400:
            continue
        verdict = {}
        for eff, (fam, shape) in shapes.items():
            cand = rs.GRIDS[fam][1]; fn = rs.SINGLE[fam]
            pos, posmap = 0, {}
            for i in range(rs.WARMUP, len(series)):
                pos = fn(series, i, cand, pos); posmap[i] = pos
            dated = [(series[i][0], 0.0) for i in range(rs.WARMUP, len(series))]
            dev_n = boundary_for_dated(dated).index
            on_r, off_r = [], []
            for k in range(1, dev_n):
                i = rs.WARMUP + k
                r = math.log(series[i][1] / series[i - 1][1])
                (on_r if posmap.get(i - 1) else off_r).append(r)
            if len(on_r) < 2 or len(off_r) < 2:
                verdict[eff] = False
            else:
                verdict[eff] = (sum(on_r) / len(on_r)) > (sum(off_r) / len(off_r))
        per_series.append(verdict)
    return len(files), per_series


def _i1_reading(lb, sampled, per_series, *, every_k, plant_shape_keyed):
    """One reading of I1 from the shared verdicts: rule-keyed (the twin) or shape-keyed (the plant)."""
    shapes = _effect_shapes(lb)
    disagree = 0; inherited = 0; cells = 0; per_shape = Counter(); per_shape_n = Counter()
    for verdict in per_series:
        # the loop's iteration order: the first effect of a shape screens; later ones probe
        first_of = {}
        for eff, _ in lb.EFFECTS:
            cells += 1
            shape = shapes[eff][1]
            key = shape if plant_shape_keyed else (shape, eff)
            if key in first_of:
                inherited += 1
                served = verdict[first_of[key]]
                per_shape_n[shape] += 1
                if served != verdict[eff]:
                    disagree += 1; per_shape[shape] += 1
            else:
                first_of[key] = eff
    return {"series_used": len(per_series), "series_sampled": sampled, "every_k": every_k,
            "cells": cells, "inherited": inherited, "disagree": disagree,
            "disagree_share_of_inherited": (disagree / inherited) if inherited else 0.0,
            "per_shape_disagree": dict(per_shape), "per_shape_inherited": dict(per_shape_n),
            "plant_shape_keyed": plant_shape_keyed}


def i1_inherited_verdicts(lb, *, every_k, plant_shape_keyed=False, max_series=None):
    sampled, per_series = _i1_series_verdicts(lb, every_k=every_k, max_series=max_series)
    return _i1_reading(lb, sampled, per_series, every_k=every_k, plant_shape_keyed=plant_shape_keyed)


def i1_both(lb, *, every_k, max_series=None):
    """CL-1023: (twin, plant) from ONE pass over the series. Field for field what two separate
    `i1_inherited_verdicts` calls return; the plant's own act, the shape keying, still runs apart."""
    sampled, per_series = _i1_series_verdicts(lb, every_k=every_k, max_series=max_series)
    return (_i1_reading(lb, sampled, per_series, every_k=every_k, plant_shape_keyed=False),
            _i1_reading(lb, sampled, per_series, every_k=every_k, plant_shape_keyed=True))


# ------------------------------------------------------------------ I2
def i2_floor(m, *, fixed_draws=None):
    from adaptive_apex.research import look_ledger as LL
    draws = fixed_draws or max(999, LL.draws_needed(m))
    rng = np.random.default_rng(20261007)
    b = rng.integers(0, draws + 1, size=m - 1)
    p = [(int(x) + 1) / (draws + 1) for x in b] + [1.0 / (draws + 1)]
    looks = [LL.Look(trial_id=f"L{i}", p_value=v) for i, v in enumerate(p)]
    ctl = LL.phase_end_control(looks, phase="I2")
    return {"m": m, "draws": draws, "edge_discovered": f"L{m - 1}" in ctl.discoveries,
            "threshold_for_one": LL.bhy_power_floor(m), "p_floor": 1.0 / (draws + 1)}


# ------------------------------------------------------------------ I3
def _phi_sf(z):
    return 0.5 * math.erfc(z / math.sqrt(2))


def i3_procedures(seed, *, m=90, reps=400, pi1=0.05, mu=4.0, plant_per_look=False):
    from adaptive_apex.research import look_ledger as LL
    sized = max(999, LL.draws_needed(m))
    worlds = {"independent": 0.0, "positive_common_factor": 0.5, "negative_pairs": -0.8}
    rules = {"per_look_5pct": (999, None), "bhy_999": (999, "bhy"),
             "bh_sized": (sized, "bh"), "bhy_sized": (sized, "bhy")}
    out = {}
    for wname, rho in worlds.items():
        res = {r: {"fdp": [], "power": []} for r in rules}
        rng = np.random.default_rng([seed, list(worlds).index(wname)])
        for _ in range(reps):
            n1 = max(1, int(round(pi1 * m)))
            truth = np.zeros(m, bool); truth[rng.choice(m, n1, replace=False)] = True
            if rho > 0:
                f = rng.standard_normal(); z = math.sqrt(rho) * f + math.sqrt(1 - rho) * rng.standard_normal(m)
            elif rho < 0:
                z = np.empty(m); a = rng.standard_normal((m + 1) // 2); e = rng.standard_normal((m + 1) // 2)
                z[0::2] = a[: len(z[0::2])]
                z[1::2] = (rho * a + math.sqrt(1 - rho * rho) * e)[: len(z[1::2])]
            else:
                z = rng.standard_normal(m)
            z = z + mu * truth
            tail = np.array([_phi_sf(v) for v in z])
            for rname, (D, proc) in rules.items():
                b = rng.binomial(D, np.clip(tail, 0, 1))
                p = (b + 1) / (D + 1)
                if proc is None:
                    rej = set(np.nonzero(p <= 0.05)[0].tolist())
                else:
                    c = LL.harmonic(m) if proc == "bhy" else 1.0
                    idx, _ = LL.step_up(p.tolist(), q=LL.PHASE_FDR_LEVEL, c=c)
                    rej = set(idx)
                if plant_per_look and rname == "bhy_sized":
                    rej = set(np.nonzero(p <= 0.05)[0].tolist())
                R = len(rej); V = sum(1 for i in rej if not truth[i])
                res[rname]["fdp"].append(V / R if R else 0.0)
                res[rname]["power"].append(sum(1 for i in rej if truth[i]) / n1)
        out[wname] = {r: {"fdr": float(np.mean(v["fdp"])),
                          "fdr_se": float(np.std(v["fdp"]) / math.sqrt(reps)),
                          "power": float(np.mean(v["power"]))} for r, v in res.items()}
    return {"m": m, "reps": reps, "pi1": pi1, "mu": mu, "sized_draws": sized, "worlds": out,
            "plant_per_look": plant_per_look}


# ------------------------------------------------------------------ I4
def i4_registry_phase(lb, *, plant_drop=False):
    from adaptive_apex.execution.cost_registry import build_default_registry
    from adaptive_apex.research import shape_hunt as SH
    reg = build_default_registry()
    shapes = _effect_shapes(lb)
    rules_by_shape = defaultdict(list)
    for eff, (_, shape) in shapes.items():
        rules_by_shape[shape].append(eff)
    keys = sorted({(s.instrument_id, s.venue, s.account_class, getattr(s, "asset_class", "") or "")
                   for s in reg.schedules})
    cells = [SH.HuntCell(ins, ven, ac, iv, asset or "unclassed",
                         {k: tuple(v) for k, v in rules_by_shape.items()}, share_price=100.0)
             for ins, ven, ac, asset in keys for iv in BAR_SIZES]
    out = {}
    for clip in (1000.0, 10000.0):
        plan = SH.plan_phase(cells, registry=reg, as_of=date(2026, 10, 7), size_usd=clip,
                             phase=f"registry-{int(clip)}")
        refusals = plan.refusals[:-5] if plant_drop else plan.refusals
        accounted = len({(lk.cell.label, lk.shape) for lk in plan.looks}) + len(refusals)
        expected = sum(len(c.rules_by_shape) for c in cells)
        out[str(int(clip))] = {"m": plan.m, "draws": plan.draws, "compute_bound": plan.compute_bound,
                               "refusals": plan.refusal_counts(), "summary": plan.summary(),
                               "reversal": plan.reversal_reading(),
                               "cell_shapes_expected": expected, "cell_shapes_accounted": accounted,
                               "looks_by_shape": dict(Counter(lk.shape for lk in plan.looks))}
    return {"registry_keys": len(keys), "bar_sizes": list(BAR_SIZES), "clips": out,
            "plant_drop": plant_drop}


# ------------------------------------------------------------------ I5
def i5_two_cost_owners(lb):
    from adaptive_apex.research.screen_core import SHAPE_BREAK_EVEN_BPS
    blocks = {}
    try:
        blocks = lb.cost_blocks_for("2026-10-07") or {}
    except Exception as exc:          # a reading: the loader's failure is reported
        return {"error": f"{type(exc).__name__}: {exc}"}
    by_shape = {}
    rts = [float(b["round_trip"]) * (1e4 if float(b["round_trip"]) < 1 else 1)
           for b in blocks.values() if b.get("round_trip") is not None]
    for shape, be in SHAPE_BREAK_EVEN_BPS.items():
        by_shape[shape] = sum(1 for x in rts if x <= be)
    return {"fabric_blocks": len(blocks), "fabric_blocks_with_round_trip": len(rts),
            "fabric_round_trip_bps_min": min(rts) if rts else None,
            "fabric_round_trip_bps_median": float(np.median(rts)) if rts else None,
            "fabric_admitted_by_shape": by_shape,
            "note": ("round_trip read as a fraction when < 1 and converted to bps — the loop "
                     "compares `capture_per_trip < toll_multiple * cost` with cost a fraction")}


def main(argv=None) -> int:
    for _stream in (sys.stdout, sys.stderr):   # UTF-8 on a pipe (CL-981); stdlib-only script
        if hasattr(_stream, "reconfigure"):
            _stream.reconfigure(encoding='utf-8', errors='backslashreplace')
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--seed", type=int, default=R24["seeds"]["fixed"][0])
    ap.add_argument("--every-k", type=int, default=12)
    ap.add_argument("--all-plants", action="store_true")
    ap.add_argument("--plant-shape-keyed-probe", action="store_true")
    ap.add_argument("--plant-fixed-999-draws", action="store_true")
    ap.add_argument("--plant-per-look-control", action="store_true")
    ap.add_argument("--plant-drop-refusals", action="store_true")
    a = ap.parse_args(argv)
    lb = _load_loop()
    rep = {"seed": a.seed, "R24": R24}

    i1, i1_plant = i1_both(lb, every_k=a.every_k)   # CL-1023: one pass, both readings
    rep["I1"] = {"rule_keyed": i1, "shape_keyed_PLANT": i1_plant,
                 "green": i1["disagree"] == 0 and i1["inherited"] == 0,
                 "plant_red": i1_plant["disagree"] > 0}

    i4 = i4_registry_phase(lb)
    m_real = max(v["m"] for v in i4["clips"].values())
    rep["I2"] = {"sized": i2_floor(m_real), "fixed_999_PLANT": i2_floor(m_real, fixed_draws=999)}
    rep["I2"]["green"] = rep["I2"]["sized"]["edge_discovered"]
    rep["I2"]["plant_red"] = not rep["I2"]["fixed_999_PLANT"]["edge_discovered"]

    i3 = i3_procedures(a.seed, m=max(m_real, 18))
    i3n = i3_procedures(a.seed, m=max(m_real, 18), pi1=0.01, mu=3.0)
    i3p = i3_procedures(a.seed, m=max(m_real, 18), pi1=0.01, mu=3.0, plant_per_look=True)
    q = 0.05
    def holds(r):
        return all(w["bhy_sized"]["fdr"] <= q + 3 * w["bhy_sized"]["fdr_se"] for w in r["worlds"].values())
    rep["I3"] = {"pi1_0.05_mu4": i3, "pi1_0.01_mu3": i3n, "per_look_PLANT": i3p,
                 "green": holds(i3) and holds(i3n), "plant_red": not holds(i3p)}

    i4p = i4_registry_phase(lb, plant_drop=True)
    rep["I4"] = {"run": i4, "drop_refusals_PLANT": i4p,
                 "green": all(v["cell_shapes_accounted"] == v["cell_shapes_expected"]
                              for v in i4["clips"].values()),
                 "plant_red": any(v["cell_shapes_accounted"] != v["cell_shapes_expected"]
                                  for v in i4p["clips"].values())}
    rep["I5"] = i5_two_cost_owners(lb)

    greens = [rep[k]["green"] for k in ("I1", "I2", "I3", "I4")]
    plants = [rep[k]["plant_red"] for k in ("I1", "I2", "I3", "I4")]
    verdict = ("GREEN" if all(greens) and all(plants) else "RED")
    rep["verdict"] = (f"{verdict}: {sum(greens)} of 4 invariants GREEN; "
                      f"{sum(plants)} of 4 plants RAN and went RED")
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(rep, indent=1, default=str), encoding="utf-8")
    print(rep["verdict"])
    print(f"I1 real data: {i1_plant['series_used']} series; shape-keyed probe served "
          f"{i1_plant['inherited']} inherited verdicts, {i1_plant['disagree']} "
          f"({i1_plant['disagree_share_of_inherited']:.1%}) disagree with the rule's own")
    for clip, v in i4["clips"].items():
        print(f"I4 ${clip}: {v['summary']}")
    print(f"I2 m={m_real}: sized {rep['I2']['sized']['draws']} draws discovers="
          f"{rep['I2']['sized']['edge_discovered']}; 999 draws discovers="
          f"{rep['I2']['fixed_999_PLANT']['edge_discovered']}")
    for w, rr in i3["worlds"].items():
        print(f"I3 {w}: " + "; ".join(f"{k} FDR {v['fdr']:.3f} pow {v['power']:.2f}" for k, v in rr.items()))
    print(f"I5 {rep['I5']}")
    return 0 if verdict == "GREEN" else 1


if __name__ == "__main__":
    raise SystemExit(main())
