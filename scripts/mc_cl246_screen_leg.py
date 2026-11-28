"""CL-246 (F76): R2's screen leg MEASURED BEFORE IT IS DECIDED — the table addendum 1006 asks for.

    py -3.14 scripts/mc_cl246_screen_leg.py                     # fixed seeds, writes the artifact
    py -3.14 scripts/mc_cl246_screen_leg.py --seed 7            # a fresh seed
    py -3.14 scripts/mc_cl246_screen_leg.py --plant-variance    # see R24

**WHAT IT IS FOR.** Addendum 1006 (Hussain, 2026-10-30, "yes"): *"measure, then decide"* — a
pre-registered Monte Carlo over planted families, run through the screen as it would run live,
reporting per threshold and per world difficulty the fakes admitted, the real families missed,
the real cells displaced and the move in SPA power, at the scale new families actually arrive;
**both bars are Hussain's, set after he reads the table; no threshold is adopted here.** The
script measures and writes; nothing in the estate reads its output as a setting.

**EVERY INPUT IS READ FROM THE ESTATE, NOT CHOSEN** (R1; each printed with its source):
  arrival rate     config/family_admissions.yaml, entries dated on or after R2 (2026-10-03)
  looks per week   data/loop_state/bg_progress.jsonl, the week before --as-of, median family
  cell universe    the same store, distinct (instrument, interval) per family over 28 days
  budget           data/loop_state/bg_hunt_allocation.jsonl, the newest plan's budget_day,
                   shared equally by the families the hunt ran in the window
  base pool        the same progress window: median distinct families run per instrument
  cell correlation data/cache/*_daily.csv of the window's instruments: median pairwise
                   correlation of daily log returns, 500 newest common days, pairs with >= 250
  planted edge     data/loop_state/bg_passes.jsonl timing passes (not buy_and_hold), one per
                   (family, instrument, interval), z = inverse normal of 1 - kc4_spa_p, a p of 0
                   floored at 1/(KC4_RESAMPLES + 1)

**CHOSEN A PRIORI, each with its reason and each varied where it could move the answer:**
  horizon 13 weeks       the hunt's phase is a quarter (bg_hunt_allocation "phase": "2026-Q4")
  edge share f           0.05 / 0.10 / 0.25 of a real family's cells: unknown, so it is the
                         difficulty axis (the F13 build's own grid, so the figures compare)
  edge size              as passed, and HALF of it: a pass is selected, so its z overstates
                         the edge (winner's curse); the half arm brackets that
  re-ask                 a cell re-asked after the universe is covered reuses 1 - 21/3300 of
                         its data (21-bar floor, R2's 3,300-bar window): z' = sqrt(1-e) z + sqrt(e) n
  rule correlation       0 and 0.5 between rules in one instrument's KC4 pool: unmeasured here
  SPA series             500 bars, 2,000 resamples (KC4 runs 10,000; the size check I5 says
                         whether 2,000 is enough to read the move)
  per-look p             one-sided normal of the look's z (the screen is calibrated by
                         `screen_core.calibrated_p`; the normal stands in for its null)

**THE MARKING POINT AND THE RE-SIT RULE ARE FIXED BEFORE THE RUN** (1006's gap 7):
  single@4        the exam read once, on every look after week 4; refused means refused
  resit@8         as single@4, and a refused family re-sits once at week 8 on all its looks
  weekly          read at the end of every week through week 13, first pass admits — what
                  nothing in the code stops today (`tools/breadth.py admit` can be run any day)

**THE FADE IS RUN AS IT IS** (1006's gap 2): a whole-family fade queues a convention re-read
(`family_convention.choose_due`: "A family reading a whole-family fade goes first") and pauses
nothing (`rule_programme.hunt_holds` reads `rule_library.PAUSED` only). So an admitted fake
keeps its share of the budget to the end of the horizon, here as there.

**THE READINGS, STRICT TO LOOSE.** `literal@a`: any look with p <= a (the ruled reading is
literal@0.05). `bhy@q`: Benjamini-Yekutieli over every look the family has, the shipped
control (`look_ledger.phase_end_control`, checked equal by I2). `bh@q`: plain BH, reported.

INVARIANTS (the measurement is trusted only if these hold):
  I1  CALIBRATION: with no correlation and one mark, literal@0.05 admits nulls at 1 - 0.95^k
      within 3 se, k = the looks read. A simulator whose nulls are not uniform cannot be read.
  I2  SHIPPED PATH: the vectorised BHY admits exactly when `phase_end_control` reports a
      discovery, on 300 planted families of mixed size.
  I3  CORRELATION MATTERS: at the measured cell correlation, literal@0.05 at 20 looks admits
      fewer nulls than at independence by more than 3 se — the F13 I8 lesson (an independent
      twin read GREEN once) carried as a check.
  I4  FAKES COST SPA POWER: the shipped `spa_candidate_test` passes an as-passed real
      candidate less often with 16 null rules added to its pool than with none, PAIRED (the same
      candidates and pools along a curve): at least 5 lost, and lost - gained >= 2 sqrt(lost +
      gained), the sign test on the discordant replicates.
  I5  SPA SIZE: a zero-edge candidate passes at most 0.05 + 2 se at the base pool.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import math
import os
import sys
from collections import defaultdict
from datetime import date, timedelta
from multiprocessing import Pool
from statistics import NormalDist, median

import numpy as np

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if REPO not in sys.path:
    sys.path.insert(0, REPO)

from adaptive_apex.research import hansen_spa as HS  # noqa: E402
from adaptive_apex.research import look_ledger as LL  # noqa: E402

R24 = {
    "red": [
        "--plant-variance: the one-factor mix drops its square roots, so a null look is not unit "
        "normal. I1 RED - a simulator whose null looks do not clear 5% at 5% cannot be read.",
        "--plant-bh-for-bhy: the vectorised control drops BHY's c(m) and runs BH. I2 RED - the "
        "measurement would grade a control the estate does not run.",
        "--plant-independent: the measured cell correlation is ignored. I3 RED - the fake rate "
        "reads as 1 - 0.95^k, the figure 1006's gap 5 says is wrong for correlated cells.",
        "--plant-pool-ignored: admitted fakes never join the KC4 pool. I4 RED - the power cost "
        "1006 asks for is invisible.",
    ],
    "green": ["the base point: I1-I5 on the fixed seeds, the table written"],
    "same_path": ("each plant swaps one part of the simulator or the judge, never the world's "
                  "inputs; I2 and I4 run the shipped look_ledger and hansen_spa"),
    "seeds": {"fixed": [20261113, 20261114], "fresh": "--seed, any value; a repeat reproduces exactly"},
}

AS_OF = "2026-11-13"
R2_RULED = "2026-10-03"
HORIZON_WEEKS = 13
EDGE_SHARES = (0.05, 0.10, 0.25)
EDGE_SCALES = (("as_passed", 1.0), ("half", 0.5))
REASK_E = 21 / 3300
RULE_RHOS = (0.0, 0.5)
SPA_T = 500
SPA_RESAMPLES = 2000
SPA_FAKES = (0, 1, 2, 4, 8, 16)
LITERAL = (0.0001, 0.001, 0.005, 0.05)
FDR_Q = (0.01, 0.05, 0.10, 0.20)
SCHEMES = ("single@4", "resit@8", "weekly")
OUT = os.path.join(REPO, "artifacts", "cl246_screen_leg_2026-11-13")
_N = NormalDist()
PLANT = None


# ---- the estate's own inputs ------------------------------------------------------------------
def _live_root():
    try:
        from adaptive_apex.governance.live_root import live_root
        return str(live_root(REPO))
    except Exception:                                                   # noqa: BLE001
        return REPO


def _rows_back(path, since):
    """Rows of a JSONL store whose 't' (or 'run_on') is on or after `since`, read from the end."""
    out = []
    with open(path, "rb") as fh:
        lines = fh.read().splitlines()
    for raw in reversed(lines):
        if not raw.strip():
            continue
        try:
            r = json.loads(raw)
        except ValueError:
            continue
        d = str(r.get("t") or r.get("run_on") or "")[:10]
        if d and d < since:
            break
        out.append(r)
    return out


def estate_inputs(root, as_of=AS_OF):
    import yaml
    ls = os.path.join(root, "data", "loop_state")
    doc = yaml.safe_load(open(os.path.join(REPO, "config", "family_admissions.yaml"), encoding="utf-8"))
    after = [a for a in doc["admissions"] if str(a["dated"]) >= R2_RULED and str(a["dated"]) <= as_of]
    weeks = (date.fromisoformat(as_of) - date.fromisoformat(R2_RULED)).days / 7
    lam = len(after) / weeks

    end = date.fromisoformat(as_of)
    w_start = str(end - timedelta(days=7))
    u_start = str(end - timedelta(days=28))
    rows = [r for r in _rows_back(os.path.join(ls, "bg_progress.jsonl"), u_start)
            if r.get("family") and str(r.get("t", ""))[:10] < as_of]   # whole days only
    looks_w, cells_u, fams_per_inst, insts = defaultdict(int), defaultdict(set), defaultdict(set), set()
    for r in rows:
        c = str(r.get("cell", "")).split("|")
        if len(c) < 3:
            continue
        cells_u[r["family"]].add((c[0], c[2]))
        if str(r.get("t", ""))[:10] >= w_start:
            looks_w[r["family"]] += 1
            fams_per_inst[c[0]].add(r["family"])
            insts.add(c[0])
    busy = [f for f, n in looks_w.items() if n >= 50]
    looks_per_week = int(median(looks_w[f] for f in busy))
    universe = int(median(len(cells_u[f]) for f in busy))
    base_pool = int(median(len(v) for v in fams_per_inst.values()))
    inst_share = median(len({c[0] for c in cells_u[f]}) for f in busy) / max(1, len(
        {c[0] for f in busy for c in cells_u[f]}))

    plan = [r for r in _rows_back(os.path.join(ls, "bg_hunt_allocation.jsonl"), str(end - timedelta(days=3)))
            if r.get("kind") == "plan" and (r.get("budget_day") or {}).get("budget")
            and str(r.get("run_on", ""))[:10] < as_of]
    budget_day = int(plan[0]["budget_day"]["budget"]) if plan else None

    rho, pairs = cell_rho(root, sorted(insts))

    seen, zs = set(), []
    floor = 1 / (HS.KC4_RESAMPLES + 1)
    for line in open(os.path.join(ls, "bg_passes.jsonl"), encoding="utf-8"):
        if not line.strip():
            continue
        r = json.loads(line)
        if r.get("family") == "buy_and_hold" or not isinstance(r.get("kc4_spa_p"), (int, float)):
            continue
        key = (r["family"], r["instrument"], r.get("interval") or "1d")
        if key in seen:
            continue
        seen.add(key)
        zs.append(_N.inv_cdf(1 - max(floor, min(0.5, float(r["kc4_spa_p"])))))
    return {"as_of": as_of, "arrival_per_week": round(lam, 3), "admitted_since_r2": len(after),
            "looks_per_week": looks_per_week, "universe": universe, "families_measured": len(busy),
            "families_hunted": len(looks_w),
            "budget_day": budget_day, "base_pool": base_pool, "instrument_share": round(inst_share, 4),
            "cell_rho": round(rho, 4), "rho_pairs": pairs, "edge_z": sorted(round(z, 3) for z in zs)}


def cell_rho(root, instruments, newest=500, min_common=250, cap=120):
    cache = os.path.join(root, "data", "cache")
    series, paths = {}, []
    for inst in instruments:
        p = os.path.join(cache, inst.replace(".", "_").replace("-", "") + "_daily.csv")
        if not os.path.exists(p):
            p = os.path.join(cache, inst.replace(".", "_") + "_daily.csv")
        if os.path.exists(p):
            paths.append((inst, p))
    # An even spread over the sorted list, never its first `cap` (which is alphabetical).
    step = max(1, len(paths) / cap)
    paths = [paths[int(i * step)] for i in range(min(cap, len(paths)))]
    for inst, p in paths:
        px = {}
        for line in open(p, encoding="utf-8").read().splitlines()[1:]:
            d, _, v = line.partition(",")
            try:
                if float(v) > 0:
                    px[d] = float(v)
            except ValueError:
                continue
        ds = sorted(px)[-(newest + 1):]
        series[inst] = {ds[i]: math.log(px[ds[i]] / px[ds[i - 1]]) for i in range(1, len(ds))}
    names, rs = sorted(series), []
    for i, a in enumerate(names):
        for b in names[i + 1:]:
            common = sorted(set(series[a]) & set(series[b]))
            if len(common) < min_common:
                continue
            x = np.array([series[a][d] for d in common])
            y = np.array([series[b][d] for d in common])
            if x.std() > 0 and y.std() > 0:
                rs.append(float(np.corrcoef(x, y)[0, 1]))
    return (float(np.median(rs)) if rs else 0.0), len(rs)


# ---- the family simulator ----------------------------------------------------------------------
def family_z(rng, n_fam, inp, rho, f, scale):
    """(n_fam, weeks * looks) look z-scores in arrival order. Fresh cells until the universe is
    covered, then re-asks of the same cells in order. One factor carries the cell correlation."""
    L, U, W = inp["looks_per_week"], inp["universe"], HORIZON_WEEKS
    n_looks = L * W
    fresh = min(U, n_looks)
    common = rng.standard_normal((n_fam, 1))
    idio = rng.standard_normal((n_fam, fresh))
    if PLANT == "variance":
        z = rho * common + (1 - rho) * idio
    else:
        z = math.sqrt(rho) * common + math.sqrt(1 - rho) * idio
    if f > 0:
        edge = rng.random((n_fam, fresh)) < f
        sizes = rng.choice(np.array(inp["edge_z"]) * scale, size=(n_fam, fresh))
        z = z + np.where(edge, sizes, 0.0)
    if n_looks > fresh:
        reps = []
        prev = z
        while sum(r.shape[1] for r in reps) + fresh < n_looks:
            prev = math.sqrt(1 - REASK_E) * prev + math.sqrt(REASK_E) * rng.standard_normal(prev.shape)
            reps.append(prev)
        z = np.concatenate([z] + reps, axis=1)[:, :n_looks]
    return z


def p_of(z):
    from scipy.stats import norm
    return norm.sf(z)


def _cm(m):
    return float(np.sum(1.0 / np.arange(1, m + 1)))


def fdr_pass(p_sorted, q, dependent):
    """Per row of sorted p-vectors: does BH (or BHY) make at least one discovery?"""
    m = p_sorted.shape[1]
    c = _cm(m) if (dependent and PLANT != "bh-for-bhy") else 1.0
    line = np.arange(1, m + 1) * q / (m * c)
    return (p_sorted <= line).any(axis=1)


def admitted_week(p, readings):
    """{reading: {scheme: array of the admit week (0-based) or -1}} for one block of families."""
    L = p.shape[1] // HORIZON_WEEKS
    n = p.shape[0]
    marks = {w: np.sort(p[:, : L * (w + 1)], axis=1) for w in range(HORIZON_WEEKS)}
    passed = {}
    for name, kind, lvl in readings:
        per_w = {}
        for w, ps in marks.items():
            if kind == "literal":
                per_w[w] = ps[:, 0] <= lvl
            else:
                per_w[w] = fdr_pass(ps, lvl, dependent=(kind == "bhy"))
        out = {}
        a = np.where(per_w[3], 3, -1)
        out["single@4"] = a
        out["resit@8"] = np.where(a >= 0, a, np.where(per_w[7], 7, -1))
        wk = np.full(n, -1)
        for w in range(HORIZON_WEEKS - 1, -1, -1):
            wk = np.where(per_w[w], w, wk)
        out["weekly"] = wk
        passed[name] = out
    return passed


def readings():
    return ([(f"literal@{a}", "literal", a) for a in LITERAL]
            + [(f"bhy@{q}", "bhy", q) for q in FDR_Q] + [(f"bh@{q}", "bh", q) for q in FDR_Q])


def run_worlds(seed, inp, n_fam=600):
    rng = np.random.default_rng(seed)
    rho = 0.0 if PLANT == "independent" else inp["cell_rho"]
    rd = readings()
    out = {"null": admitted_week(p_of(family_z(rng, n_fam, inp, rho, 0.0, 1.0)), rd), "real": {}}
    for f in EDGE_SHARES:
        for label, scale in EDGE_SCALES:
            out["real"][f"f{f}_{label}"] = admitted_week(
                p_of(family_z(rng, n_fam, inp, rho, f, scale)), rd)
    return out


# ---- SPA power (the shipped door) --------------------------------------------------------------
def _spa_point(args):
    seed, n_base, n_fake, rule_rho, z_edge, reps, plant = args
    rng = np.random.default_rng(seed)
    hits = []
    for i in range(reps):
        n_pool = n_base - 1 + (0 if plant == "pool-ignored" else n_fake)
        common = rng.standard_normal(SPA_T)
        cand = rng.standard_normal(SPA_T) + z_edge / math.sqrt(SPA_T)
        idio = rng.standard_normal((n_base - 1 + max(SPA_FAKES), SPA_T))
        pool = {f"r{j}": list(math.sqrt(rule_rho) * common + math.sqrt(1 - rule_rho) * idio[j])
                for j in range(max(1, n_pool))}
        r = HS.spa_candidate_test(candidate="c", candidate_returns=list(cand), pool_returns=pool,
                                  block_length=HS.KC4_BLOCK_LENGTH, resamples=SPA_RESAMPLES,
                                  seed=int(rng.integers(1, 2**31)))
        hits.append(bool(r.p_candidate <= HS.KC4_SIGNIFICANCE_LEVEL))
    return hits


def spa_power(seed, inp, reps=150, workers=8):
    z_med = float(np.median(inp["edge_z"]))
    jobs, keys = [], []
    for rr in RULE_RHOS:
        for label, z in (("as_passed", z_med), ("half", z_med / 2), ("zero", 0.0)):
            for k in SPA_FAKES:
                if label == "zero" and k not in (0,):
                    continue
                keys.append((rr, label, k))
                # common random numbers along a curve: every point of one curve draws the same
                # candidates and pools, so a move between points is the fakes, never the seed
                curve_seed = seed + 7919 * (RULE_RHOS.index(rr) * 3 + ("as_passed", "half", "zero").index(label))
                jobs.append((curve_seed, inp["base_pool"], k, rr, z, reps, PLANT))
    with Pool(workers) as pool:
        vals = pool.map(_spa_point, jobs)
    res, paired = defaultdict(dict), {}
    for (rr, label, k), v in zip(keys, vals):
        res[f"rho{rr}_{label}"][k] = round(sum(v) / len(v), 4)
        if rr == 0.0 and label == "as_passed" and k in (0, 16):
            paired[k] = v
    lost = sum(a and not b for a, b in zip(paired[0], paired[16]))
    gained = sum(b and not a for a, b in zip(paired[0], paired[16]))
    return {"z_median": round(z_med, 3), "reps": reps, "curves": dict(res),
            "paired_0_16": {"lost": lost, "gained": gained}}


# ---- the table and the invariants --------------------------------------------------------------
def _rate(a, weeks=None):
    return float(np.mean(a >= 0))


def table(worlds, inp, spa):
    lam, H = inp["arrival_per_week"], HORIZON_WEEKS
    # the day's budget is shared by every family the hunt ran that week (an equal share: the
    # allocator splits by arm, not by family, so equal is the stated reading, not a measurement)
    per_week_cells = (inp["budget_day"] or 0) * 7 / max(1, inp["families_hunted"])
    out = {}
    for name, _k, _l in readings():
        for s in SCHEMES:
            null = worlds["null"][name][s]
            fake = _rate(null)
            weeks_held = float(np.mean(np.where(null >= 0, H - 1 - null, 0)))
            row = {"fake_rate": round(fake, 4),
                   "fakes_per_quarter_per_null_share": round(lam * H * fake, 3),
                   "cells_displaced_per_fake_arrival": round(weeks_held * per_week_cells, 1)}
            for key, d in worlds["real"].items():
                row[f"missed_{key}"] = round(1 - _rate(d[name][s]), 4)
            # SPA power at the fakes one instrument's pool is expected to carry per quarter, at
            # null share 1/2 (stated; the per-arrival figures above are null-share free).
            exp_fakes = lam * H * 0.5 * fake * inp["instrument_share"]
            for curve, pts in spa["curves"].items():
                if curve.endswith("zero"):
                    continue
                ks = sorted(pts)
                row[f"spa_{curve}"] = round(float(np.interp(exp_fakes, ks, [pts[k] for k in ks])), 4)
            row["expected_fakes_per_pool"] = round(exp_fakes, 3)
            out[f"{name}|{s}"] = row
    return out


def invariants(seed, inp, worlds, spa, n_cal=4000):
    rng = np.random.default_rng(seed + 1)
    res = {}
    # I1 — calibration: the simulator's own null looks clear 5% at 5% (marginal, at the measured
    # correlation; the bound takes every family's looks as one draw, the worst design effect), and
    # independent looks admit at 1 - 0.95^k
    znull = family_z(rng, 4000, inp, inp["cell_rho"], 0.0, 1.0)[:, : inp["universe"]]
    per_fam = (p_of(znull) <= 0.05).mean(axis=1)
    marg = float(per_fam.mean())
    ok = abs(marg - 0.05) <= 3 * math.sqrt(0.05 * 0.95 / 4000)
    rows = {"marginal": round(marg, 4)}
    for k in (1, 20, 60):
        z = family_z(rng, n_cal, dict(inp, looks_per_week=k, universe=k), 0.0, 0.0, 1.0)[:, :k]
        rate = float(np.mean((p_of(z) <= 0.05).any(axis=1)))
        want = 1 - 0.95 ** k
        se = math.sqrt(want * (1 - want) / n_cal) or 1 / n_cal
        rows[str(k)] = (round(rate, 4), round(want, 4))
        ok &= abs(rate - want) <= 3 * se + 1e-9
    res["I1"] = {"green": ok, "rate_vs_theory": rows}
    # I2 — vectorised BHY == shipped phase_end_control
    agree = 0
    for i in range(300):
        m = int(rng.integers(1, 400))
        p = np.clip(rng.uniform(size=m) ** float(rng.choice([1, 3, 8])), 1e-12, 1)
        mine = bool(fdr_pass(np.sort(p)[None, :], LL.PHASE_FDR_LEVEL, True)[0])
        looks = [LL.Look(trial_id=f"t{j}", p_value=float(v)) for j, v in enumerate(p)]
        theirs = bool(LL.phase_end_control(looks, phase=f"x{i}").discoveries)
        agree += mine == theirs
    res["I2"] = {"green": agree == 300, "agree": agree, "of": 300, "q": LL.PHASE_FDR_LEVEL}
    # I3 — the measured correlation lowers the literal fake rate at 20 looks
    rho = 0.0 if PLANT == "independent" else inp["cell_rho"]
    n3 = 5 * n_cal
    zc = family_z(rng, n3, dict(inp, looks_per_week=20, universe=20), rho, 0.0, 1.0)[:, :20]
    corr = float(np.mean((p_of(zc) <= 0.05).any(axis=1)))
    ind = 1 - 0.95 ** 20
    se = math.sqrt(ind * (1 - ind) / n3)
    res["I3"] = {"green": ind - corr > 3 * se, "correlated": round(corr, 4), "independent": round(ind, 4),
                 "rho": rho}
    # I4 / I5 — SPA
    # paired (one draw per replicate at 0 and at 16 fakes): the sign test on the discordant pairs
    c, pr = spa["curves"]["rho0.0_as_passed"], spa["paired_0_16"]
    d = pr["lost"] + pr["gained"]
    res["I4"] = {"green": pr["lost"] >= 5 and pr["lost"] - pr["gained"] >= 2 * math.sqrt(max(d, 1)),
                 "power_0": c[0], "power_16": c[16], **pr}
    z0 = spa["curves"]["rho0.0_zero"][0]
    res["I5"] = {"green": z0 <= 0.05 + 2 * math.sqrt(0.05 * 0.95 / spa["reps"]), "size": z0}
    return res


def run(seed, inp, quick=False):
    worlds = run_worlds(seed, inp, n_fam=200 if quick else 600)
    spa = spa_power(seed, inp, reps=60 if quick else 150)
    inv = invariants(seed, inp, worlds, spa)
    return {"seed": seed, "plant": PLANT, "invariants": inv, "spa": spa,
            "table": table(worlds, inp, spa),
            "green": all(v["green"] for v in inv.values())}


PREREG = """# CL-246 — R2's screen leg, measured before it is decided (pre-registration)

Written by scripts/mc_cl246_screen_leg.py BEFORE its first run, from the module's own
docstring and constants; the sha256 of this text is recorded in every result.

Ruling: ledger addendum 1006 (Hussain, 2026-10-30, "yes"). Both bars are Hussain's, set after
he reads the table. NO THRESHOLD IS ADOPTED BY THIS MEASUREMENT.

Fixed before the run: horizon 13 weeks; marking schemes single@4, resit@8, weekly (primary:
weekly, what the code permits today); readings literal@{0.0001,0.001,0.005,0.05},
bhy@{0.01,0.05,0.10,0.20}, bh@ the same; edge shares 0.05/0.10/0.25 at the as-passed and
half edge; rule correlation 0 and 0.5 in the KC4 pool; seeds 20261113 and 20261114.

Materiality: a reading's fake rate or miss rate is reported to 4 places; a difference
between two readings is read only where it exceeds 3 binomial se at 600 families a world
(about 0.06 at a rate of 0.5, 0.02 at 0.05). SPA power is read at 150 replications a point
(se about 0.04); a move under 0.08 is reported as no measurable move.

Invariants I1-I5 as the module states them; any RED means the table is not read.
"""


def main() -> int:
    global PLANT
    ap = argparse.ArgumentParser()
    ap.add_argument("--seed", type=int, action="append")
    ap.add_argument("--as-of", default=AS_OF)
    ap.add_argument("--quick", action="store_true")
    for p in ("variance", "bh-for-bhy", "independent", "pool-ignored"):
        ap.add_argument(f"--plant-{p}", action="store_true")
    a = ap.parse_args()
    for p in ("variance", "bh_for_bhy", "independent", "pool_ignored"):
        if getattr(a, f"plant_{p}"):
            PLANT = p.replace("_", "-")
    from adaptive_apex.governance import gate_report as GR
    pre = os.path.join(OUT, "preregistration.md")
    GR.write_record(PREREG, pre)       # created once; a record saying otherwise is left whole
    pre_sha = hashlib.sha256(open(pre, "rb").read().replace(b"\r\n", b"\n")).hexdigest()
    if pre_sha != hashlib.sha256(PREREG.encode("utf-8")).hexdigest():
        print("REFUSED: the pre-registration on disk differs from the one this script carries")
        return 2
    inp = estate_inputs(_live_root(), a.as_of)
    print("INPUTS (each from the estate):", json.dumps({k: v for k, v in inp.items() if k != "edge_z"}))
    print(f"  edge z from {len(inp['edge_z'])} distinct timing passes: {inp['edge_z']}")
    ok = True
    for s in a.seed or R24["seeds"]["fixed"]:
        res = run(s, inp, quick=a.quick)
        res["inputs"], res["preregistration_sha256"] = inp, pre_sha
        res = json.loads(json.dumps(res, default=str))   # int keys become strings, one form on disk
        for k, v in res["invariants"].items():
            print(f"  seed {s} {k}: {'GREEN' if v['green'] else 'RED'} "
                  f"{ {x: y for x, y in v.items() if x != 'green'} }")
        ok &= res["green"]
        if PLANT is None and not a.quick:
            GR.write_record(json.dumps(res, indent=1, sort_keys=True, default=str),
                            os.path.join(OUT, f"result_seed{s}.json"))
    print(("GREEN" if ok else "RED") + (f" (plant {PLANT})" if PLANT else ""))
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
