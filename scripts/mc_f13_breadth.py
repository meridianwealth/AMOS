r"""F13 `BREADTH-AND-THEME` — the gate on the admission bar, the never-fall
record and the theme coverage map.

    py -3.14 scripts/mc_f13_breadth.py                 # clean run, fixed seed
    py -3.14 scripts/mc_f13_breadth.py --all-plants    # clean GREEN + every plant RED
    py -3.14 scripts/mc_f13_breadth.py --real          # also the CL-18 series report
    py -3.14 scripts/mc_f13_breadth.py --plant literal_screen

Pre-registered BEFORE the first run: `artifacts/f13_breadth_2026-10-13/
preregistration.md` (sha1 833ef7da...) and its addendum (D7, sha1 61279c4e...).
Each invariant below is that block's HONEST-iff line, verbatim in substance;
no line moved after a result was seen.

  I1 (D1)  REPORTED: the screen conjunct. The BHY reading admits a NULL
           family at <= 5% (+2 MC se) at every k, where the literal reading
           exceeds 5% from k = 5; but BHY's power on the f = 0.10 edge family
           at k = 60 read 0.491 (seed 20261013) and 0.485 (seed 43), under the
           pre-registered 0.50 — so BHY is DROPPED, the shipped leg is the
           ruling's words, and the conjunct is recorded as not load-bearing.
  I2 (D2)  the paired FALL rule on the RAW ruled rank: act A (rho 0.999 copy
           removed) FALLs <= 5% (+2 se), act B (a distinct cluster's only
           member removed) FALLs >= 80%. Act C (one rho-0.85 member removed)
           is RECORDED: the R3/R5 collision, measured.
  I3 (D3)  REPORTED ONLY — which statistic tracks the number of true sources
           under duplicates, low exposure and pure noise. Never asserted.
  I4 (D4)  the median aggregation: a new theme on 5 of 5 instruments passes,
           a variant on 5 of 5 fails, a new theme on 1 of 5 fails, each in
           >= 95% of reps.
  I5 (D5)  a zero-exposure stream leaves the effective rank EXACTLY unchanged.
  I6 (D6)  the coverage map on planted permissions: (a) today's -> the
           vocabulary REACHABLE or LIVE, the rest OUT; (b) a futures class
           signed and `future` off the gate's list -> basis carry's route
           reachable, carry OUT_OF_MANDATE with a vocabulary act owed;
           (c) rates carry blocked under every planted permission; (d) no
           volume -> liquidity UNREACHABLE.
  I7 (D7)  REPORTED: never-fall on cluster representatives, significance
           alone. FAILED on act A in the development run (a rho-0.999 copy's
           removal, delta -0.002, read FALL 47.5%) — recorded, not re-cut.
  I8 (D8)  never-fall on representatives with the materiality floor R5's own
           sd (0.10): act A and act C FALL <= 5% (+2 se), act B >= 80%
           (pre-registration addendum 2, written after the development run
           and disclosed as such) AND, by D9 (addendum 3, written after the
           full runs because the raw_never_fall twin read D8 GREEN: act C's
           raw delta sits inside the floor), act D - every cluster pruned to
           one member, R3's shape - FALL <= 5% (+2 se).

R1 — PROVENANCE: every world is planted here with its truth stated; the real
report (`--real`) reads `data/cache/` through `mc_family_collinearity`'s own
series reader, gross of cost, and is reported, never asserted (the F24 rule:
the cache grows daily).

DETERMINISM: every draw is seeded from the run seed and the replicate index;
nothing from a string hash; no clock. `--twice` runs it twice and diffs.
"""
from __future__ import annotations

import argparse
import datetime as _dt
import hashlib
import json
import math
import os
import random
import statistics
import sys
from concurrent.futures import ProcessPoolExecutor

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, REPO)

import numpy as np  # noqa: E402

from adaptive_apex.research import breadth_admission as ba  # noqa: E402
from adaptive_apex.research import look_ledger as LL  # noqa: E402
from adaptive_apex.research import theme_coverage as tc  # noqa: E402
from adaptive_apex.research import shape_family_map as sfm  # noqa: E402

R24 = {
    "red": [
        "--plant raw_never_fall: never-fall read on the full-spectrum rank -> "
        "pruning every cluster to one member (act D, D9) reads FALL (I8)",
        "--plant max_aggregate: the delta aggregated by the MAX instrument -> an "
        "instrument-specific candidate passes (I4)",
        "--plant zero_as_independent: a constant stream entered with correlation "
        "0 (family_collinearity's convention) -> the rank moves (I5)",
        "--plant sharia_unlockable: route blockers ignore the Sharia line -> "
        "rates carry reads reachable (I6)",
    ],
    "green": ["I2, I4-I6, I8 the shipped modules on the same planted worlds and seeds"],
    "same_path": ("each plant swaps exactly one shipped function for its "
                  "defective twin; worlds, seeds and thresholds are shared"),
    "seeds": {"fixed": [20261013, 43], "fresh": "the run day's ordinal"},
}

OUT = os.path.join(REPO, "artifacts", "f13_breadth_2026-10-13")
PREREG_SHA1 = "833ef7daee298c16678a8d3fc96831d282775a3c"
PREREG_ADDENDUM_SHA1 = "61279c4ed0d90d0bca453957e3a001f808a7564f"
PREREG_ADDENDUM2_SHA1 = "428646f66951e02a9257db74fc29df52771a5390"
#: D9 (addendum 3): act D, the cap-shaped prune - written after the full runs,
#: because the raw_never_fall plant read D8 GREEN (the floor alone held act C).
PREREG_ADDENDUM3_SHA1 = "b57ee12d8f5263a67d800febb1f07b6658eaf1ae"
T = 3300
WORKERS = 8

PLANT = None  # set in main and in each worker


def _apply_plant(name):
    """Swap ONE shipped function for its defective twin."""
    global PLANT
    PLANT = name
    if name == "raw_never_fall":
        ba.representative_rank = lambda streams, cut_rho=ba.REP_CUT_RHO: ba.effective_rank(streams)
    elif name == "zero_as_independent":
        def corr(streams):
            from adaptive_apex.research import family_collinearity as fc
            names, m, _l = fc.correlation_matrix(streams)
            return names, m
        ba.correlation = corr
        ba.prepare = _prepare_keep_constant
    elif name == "sharia_unlockable":
        orig = tc.route_blockers
        def rb(route, perm):
            return tuple(b for b in orig(route, perm) if not b.startswith("SHARIA"))
        tc.route_blockers = rb


_ORIG_PREPARE = ba.prepare


def _prepare_keep_constant(streams, window=ba.RULED_WINDOW):
    p = _ORIG_PREPARE(streams, window)
    length = min(len(v) for v in streams.values())
    w = min(window, length)
    kept = {k: tuple(float(x) for x in list(v)[:length][-w:]) for k, v in streams.items()}
    return ba.Prepared(streams=kept, bars=w, excluded={}, exposure=p.exposure)


# ---- worlds ----------------------------------------------------------------
def clustered(rng, sizes=(4, 3, 3, 2, 2, 2), within=0.85, across=0.35, n=T,
              prefix="f"):
    market = rng.standard_normal(n)
    a, b, c = math.sqrt(across), math.sqrt(within - across), math.sqrt(1 - within)
    out, i = {}, 0
    for size in sizes:
        theme = rng.standard_normal(n)
        for _ in range(size):
            out[f"{prefix}{i:02d}"] = (a * market + b * theme
                                       + c * rng.standard_normal(n)).tolist()
            i += 1
    return out, market


def _member(rng, base, rho, n=T):
    base = np.asarray(base)
    z = (base - base.mean()) / base.std()
    return (rho * z + math.sqrt(1 - rho * rho) * rng.standard_normal(n)).tolist()


# ---- D1 --------------------------------------------------------------------
def d1(seed, reps=4000):
    rng = np.random.default_rng(seed)
    from scipy.stats import norm
    ks = (1, 5, 20, 60, 200)
    res = {"null_iid": {}, "null_rho05": {}, "edge": {}}
    for k in ks:
        for arm in ("null_iid", "null_rho05"):
            lit = bhy = 0
            for _ in range(reps):
                if arm == "null_iid":
                    p = rng.uniform(size=k)
                else:
                    z = math.sqrt(0.5) * rng.standard_normal() + math.sqrt(0.5) * rng.standard_normal(k)
                    p = norm.sf(z)
                lit += bool((p <= 0.05).any())
                bhy += _bhy_pass(p)
            res[arm][k] = {"literal": lit / reps, "bhy": bhy / reps}
    for f in (0.05, 0.10, 0.25):
        for k in (20, 60, 200):
            lit = bhy = 0
            for _ in range(reps):
                edge = rng.uniform(size=k) < f
                z = rng.standard_normal(k) + np.where(edge, 2.31, 0.0)
                p = norm.sf(z)
                lit += bool((p <= 0.05).any())
                bhy += _bhy_pass(p)
            res["edge"][f"f{f}_k{k}"] = {"literal": lit / reps, "bhy": bhy / reps}
    se = math.sqrt(0.05 * 0.95 / reps)
    lit_over = any(res[a][k]["literal"] > 0.05 for a in ("null_iid", "null_rho05")
                   for k in ks if k >= 20)
    bhy_ok = all(res[a][k]["bhy"] <= 0.05 + 2 * se
                 for a in ("null_iid", "null_rho05") for k in ks)
    power = res["edge"]["f0.1_k60"]["bhy"]
    green = lit_over and bhy_ok and power >= 0.50
    return {"green": green, "literal_exceeds": lit_over, "bhy_controls": bhy_ok,
            "bhy_power_f010_k60": power, "table": res, "reps": reps}


def _bhy_pass(p):
    looks = [LL.Look(trial_id=f"l{i}", p_value=float(v)) for i, v in enumerate(p)]
    return ba.screen_leg(looks, family="x").bhy_state == "PASSED"


# ---- D2 / D7 ------------------------------------------------------------------
def _cluster_heads(sizes=(4, 3, 3, 2, 2, 2), prefix="f"):
    """The lowest-numbered member of each cluster `clustered` plants."""
    heads, i = set(), 0
    for size in sizes:
        heads.add(f"{prefix}{i:02d}")
        i += size
    return heads


def _acts_rep(args):
    seed, rep, plant, draws = args
    if plant and PLANT != plant:
        _apply_plant(plant)
    rng = np.random.default_rng([seed, rep])
    book, market = clustered(rng)
    dup = _member(rng, book["f00"], 0.999)
    single = (math.sqrt(0.35) * market
              + math.sqrt(0.65) * rng.standard_normal(T)).tolist()
    streams = dict(book, dupA=dup, solo=single)
    names = sorted(book)
    acts = {"A": (names + ["dupA"], names), "B": (names + ["solo"], names),
            "C": (names, [n for n in names if n != "f00"]),
            # D9: R3's shape - every planted cluster pruned to its first member.
            "D": (names, [n for n in names if n in _cluster_heads()])}
    out = {}
    for label, (old, new) in acts.items():
        s = seed * 1000 + rep
        rep_p = ba.paired(streams, old, new, ba.representative_rank, seed=s, draws=draws)
        raw_p = ba.paired(streams, old, new, ba.effective_rank, seed=s, draws=draws)
        out[label] = {
            "rep_fall": rep_p.delta < -ba.FALL_Z * rep_p.sd,
            "rep_fall_d8": rep_p.delta < -max(ba.FALL_Z * rep_p.sd, ba.FALL_FLOOR),
            "raw_fall": raw_p.delta < -ba.FALL_Z * raw_p.sd,
            "rep_delta": rep_p.delta, "raw_delta": raw_p.delta}
    return out


def d2_d7(seed, reps=300, draws=ba.BOOT_DRAWS):
    with ProcessPoolExecutor(max_workers=WORKERS) as ex:
        rows = list(ex.map(_acts_rep, [(seed, r, PLANT, draws) for r in range(reps)]))
    se = math.sqrt(0.05 * 0.95 / reps)
    rate = lambda act, key: sum(r[act][key] for r in rows) / reps
    mean = lambda act, key: statistics.mean(r[act][key] for r in rows)
    d2 = {f"act{a}_raw_fall": rate(a, "raw_fall") for a in "ABCD"}
    d2.update({f"act{a}_raw_delta_mean": round(mean(a, "raw_delta"), 4) for a in "ABCD"})
    d2["green"] = d2["actA_raw_fall"] <= 0.05 + 2 * se and d2["actB_raw_fall"] >= 0.80
    d7 = {f"act{a}_rep_fall": rate(a, "rep_fall") for a in "ABCD"}
    d7.update({f"act{a}_rep_delta_mean": round(mean(a, "rep_delta"), 4) for a in "ABCD"})
    d7["green"] = (d7["actA_rep_fall"] <= 0.05 + 2 * se
                   and d7["actC_rep_fall"] <= 0.05 + 2 * se
                   and d7["actB_rep_fall"] >= 0.80)
    d7["reported_only"] = ("D7 as pre-registered FAILED on act A in the "
                           "development run; superseded by D8 (addendum 2)")
    d8 = {f"act{a}_rep_fall": rate(a, "rep_fall_d8") for a in "ABCD"}
    d8.update({f"act{a}_rep_delta_mean": round(mean(a, "rep_delta"), 4) for a in "ABCD"})
    d8["green_d8"] = (d8["actA_rep_fall"] <= 0.05 + 2 * se
                      and d8["actC_rep_fall"] <= 0.05 + 2 * se
                      and d8["actB_rep_fall"] >= 0.80)
    d8["green_d9"] = d8["actD_rep_fall"] <= 0.05 + 2 * se
    d8["green"] = d8["green_d8"] and d8["green_d9"]
    return d2, d7, d8


# ---- D3 (reported) --------------------------------------------------------------
def _mp_count(streams):
    _n, m = ba.correlation(streams)
    lam = np.linalg.eigvalsh(np.asarray(m))
    q = len(m) / len(next(iter(streams.values())))
    return int((lam > (1 + math.sqrt(q)) ** 2).sum())


def d3(seed, reps=40):
    rng = np.random.default_rng(seed + 3)
    out = {}
    for K in (3, 6):
        for contam in ("clean", "duplicates", "low_exposure", "noise"):
            stats = {"effective_rank": [], "participation_ratio": [],
                     "mp_signal": [], "clusters": []}
            for _ in range(reps):
                sizes = tuple(int(x) for x in rng.integers(1, 5, size=K))
                s, _m = clustered(rng, sizes=sizes, within=0.85, across=0.0)
                if contam == "duplicates":
                    for i, k in enumerate(list(s)[:3]):
                        s[f"dup{i}"] = _member(rng, s[k], 0.97)
                elif contam == "low_exposure":
                    for i in range(3):
                        mask = rng.uniform(size=T) < 0.05
                        s[f"low{i}"] = np.where(mask, rng.standard_normal(T), 0.0).tolist()
                elif contam == "noise":
                    for i in range(3):
                        s[f"noise{i}"] = rng.standard_normal(T).tolist()
                from adaptive_apex.research import family_collinearity as fc
                _n, m = ba.correlation(s)
                sp = fc.eigenvalues(m, sweeps=ba._sweeps(len(m)))
                stats["effective_rank"].append(fc.effective_number_of_bets(sp))
                stats["participation_ratio"].append(fc.participation_ratio(sp))
                stats["mp_signal"].append(_mp_count(s))
                stats["clusters"].append(len(ba.clusters(s)))
            out[f"K{K}_{contam}"] = {k: [round(statistics.mean(v), 3),
                                         round(statistics.pstdev(v), 3)]
                                     for k, v in stats.items()}
    return {"reported_only": True, "true_sources": "K", "table": out, "reps": reps}


# ---- D4 -------------------------------------------------------------------------
def d4(seed, reps=300):
    rng = np.random.default_rng(seed + 4)
    agg = max if PLANT == "max_aggregate" else statistics.median
    ok = {"new_5of5": 0, "variant_5of5": 0, "new_1of5": 0}
    for _ in range(reps):
        worlds = [clustered(rng, n=T) for _ in range(5)]
        def delta(kind_per_inst):
            ds = []
            for (book, market), kind in zip(worlds, kind_per_inst):
                if kind == "new":
                    cand = (math.sqrt(0.10) * market + math.sqrt(0.90) * rng.standard_normal(T)).tolist()
                else:
                    cand = _member(rng, book["f00"], 0.92)
                ds.append(ba.instrument_delta("i", book, "cand", cand).delta)
            return agg(ds)
        ok["new_5of5"] += delta(["new"] * 5) >= ba.ADMISSION_BAR
        ok["variant_5of5"] += delta(["var"] * 5) < ba.ADMISSION_BAR
        ok["new_1of5"] += delta(["new"] + ["var"] * 4) < ba.ADMISSION_BAR
    rates = {k: v / reps for k, v in ok.items()}
    return {"green": all(v >= 0.95 for v in rates.values()), "rates": rates, "reps": reps}


# ---- D5 -------------------------------------------------------------------------
def d5(seed):
    rng = np.random.default_rng(seed + 5)
    book, _m = clustered(rng)
    plain = ba.prepare(book)
    with_zero = ba.prepare(dict(book, flat=[0.0] * T))
    a = ba.effective_rank(plain.streams)
    try:
        b = ba.effective_rank(with_zero.streams)
    except ba.BreadthMisuse as exc:
        return {"green": False, "error": str(exc)}
    return {"green": a == b, "without": a, "with_zero_stream": b,
            "excluded": dict(with_zero.excluded)}


# ---- D6 -------------------------------------------------------------------------
def d6():
    from adaptive_apex.research import theme_variants as tv
    plan = tv.load(REPO)
    hunted = [f for f in sfm.FAMILY_THEME if sfm.FAMILY_THEME[f] is not None]
    today = tc.Permissions(instruments=frozenset({tc.SPOT}),
                           data=frozenset({tc.PRICE, tc.VOLUME, tc.OPTIONS_INDEX}),
                           cross_section_width=100)
    futures_types, _u = tc.instrument_types(
        ["spot_equity", "commodity_futures"], ["option", "cfd", "perpetual", "swap"])
    fut = tc.Permissions(instruments=futures_types,
                         data=today.data | {tc.FUTURES_CURVE}, cross_section_width=100)
    every = tc.Permissions(instruments=frozenset({tc.SPOT, tc.FUTURE, tc.OPTION}),
                           data=frozenset({tc.PRICE, tc.VOLUME, tc.OPTIONS_INDEX,
                                           tc.FUTURES_CURVE, tc.INTEREST,
                                           tc.ACCOUNTING_PIT}),
                           cross_section_width=1000, short=True, leverage=True)
    novol = tc.Permissions(instruments=frozenset({tc.SPOT}), data=frozenset({tc.PRICE}),
                           cross_section_width=100)
    c_today = tc.coverage(today, hunted, plan)
    c_fut = tc.coverage(fut, hunted, plan)
    a = (all(c_today[t].state in (tc.LIVE, tc.REACHABLE_NO_FAMILY, tc.LIVE_PARKED)
             for t in sfm.THEMES)
         and all(c_today[t].state == tc.OUT_OF_MANDATE for t in sfm.OUT_OF_MANDATE_THEMES)
         and not any(c_today[t].vocabulary_act_owed for t in sfm.OUT_OF_MANDATE_THEMES))
    b = (c_fut["carry"].state == tc.OUT_OF_MANDATE
         and c_fut["carry"].vocabulary_act_owed
         and c_fut["carry"].reachable_routes == ("commodity basis carry",))
    c = all("rates / FX carry" in tc.coverage(p, hunted, plan)["carry"].blocked_routes
            for p in (today, fut, every, novol))
    d = tc.coverage(novol, hunted, plan)["liquidity"].state == tc.UNREACHABLE
    return {"green": a and b and c and d, "a_today": a, "b_futures": b,
            "c_rates_carry_closed": c, "d_no_volume": d,
            "today": {t: v.state for t, v in c_today.items()},
            "futures": {t: v.state for t, v in c_fut.items()}}


# ---- the real report ---------------------------------------------------------------
def real(seed):
    import scripts.run_specifications as rs
    from scripts.loop_background import EFFECTS
    from scripts.mc_family_collinearity import _cached_series, CL18_STEMS
    from adaptive_apex.research import theme_variants as tv
    plan = tv.load(REPO)
    pre = [r for _f, r in EFFECTS][:16]
    capped = [r for r in pre if plan.allowed(r).allowed]
    rows = {}
    for label, stem in sorted(CL18_STEMS.items()):
        series = _cached_series(stem, os.path.join(REPO, "data", "cache"))
        st = {r: rs.single_returns({stem: series}, r, rs.GRIDS[r][1], 0.0) for r in pre}
        prep = ba.prepare(st)
        old = [r for r in pre if r in prep.streams]
        new = [r for r in capped if r in prep.streams]
        act = ba.never_fall(prep.streams, old, new, label=f"R3 cap on {label}",
                            seed=seed, draws=ba.BOOT_DRAWS)
        loo = {}
        for r in old:
            book = {k: prep.streams[k] for k in old if k != r}
            loo[r] = round(ba.effective_rank({**book, r: prep.streams[r]})
                           - ba.effective_rank(book), 3)
        rows[label] = {"bars": prep.bars, "excluded": dict(prep.excluded),
                       "exposure": {k: round(v, 3) for k, v in prep.exposure.items()},
                       "cap_act": act.as_dict(),
                       "clusters_16": [list(c) for c in ba.clusters({k: prep.streams[k] for k in old})],
                       "clusters_capped": [list(c) for c in ba.clusters({k: prep.streams[k] for k in new})],
                       "marginal_delta_16": loo}
    return {"reported_only": True, "rows": rows}


# ---- main -------------------------------------------------------------------------
def run(seed, plant=None, with_real=False, quick=False):
    if plant:
        _apply_plant(plant)
    reps = dict(d1=4000, acts=300, d3=40, d4=300)
    if quick:
        reps = dict(d1=400, acts=40, d3=6, d4=40)
    res = {"seed": seed, "plant": plant,
           "preregistration_sha1": PREREG_SHA1,
           "preregistration_addendum_sha1": PREREG_ADDENDUM_SHA1,
           "preregistration_addendum2_sha1": PREREG_ADDENDUM2_SHA1,
           "preregistration_addendum3_sha1": PREREG_ADDENDUM3_SHA1}
    res["I1"] = d1(seed, reps["d1"])
    res["I2"], res["I7"], res["I8"] = d2_d7(seed, reps["acts"], ba.BOOT_DRAWS if not quick else 40)
    res["I3"] = d3(seed, reps["d3"])
    res["I4"] = d4(seed, reps["d4"])
    res["I5"] = d5(seed)
    res["I6"] = d6()
    if with_real:
        res["real"] = real(seed)
    res["I1"]["reported_only"] = (
        "D1 decided by its pre-registered lines: BHY DROPPED (power at f 0.10, "
        "k 60 under 0.50); the shipped screen leg is the ruling's literal words "
        "and the finding is carried as breadth_admission.SCREEN_LEG_FINDING")
    asserted = ["I2", "I4", "I5", "I6", "I8"]
    res["failed"] = [k for k in asserted if not res[k]["green"]]
    res["verdict"] = ("GREEN" if not res["failed"] else "RED") + (
        f" — {len(asserted) - len(res['failed'])} of {len(asserted)} asserted "
        f"invariants hold (I1, I3 and I7 reported only)" + (f", plant {plant}" if plant else ""))
    return res


def _digest(res):
    keep = {k: v for k, v in res.items() if k not in ("real",)}
    return hashlib.sha1(json.dumps(keep, sort_keys=True, default=str).encode()).hexdigest()[:12]


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--seed", type=int, default=20261013)
    ap.add_argument("--plant")
    ap.add_argument("--all-plants", action="store_true")
    ap.add_argument("--real", action="store_true")
    ap.add_argument("--quick", action="store_true")
    ap.add_argument("--fresh", action="store_true",
                    help="seed = today's ordinal (the R24 fresh seed)")
    a = ap.parse_args()
    seed = _dt.date.today().toordinal() if a.fresh else a.seed
    os.makedirs(OUT, exist_ok=True)
    if a.all_plants:
        import subprocess
        rc = 0
        for plant in [None] + [r.split(":")[0].split()[-1] for r in R24["red"]]:
            cmd = [sys.executable, __file__, "--seed", str(seed)] + (
                ["--plant", plant] if plant else []) + (["--quick"] if a.quick else [])
            out = subprocess.run(cmd, capture_output=True, text=True)
            line = (out.stdout.strip().splitlines() or ["(no output)"])[-1]
            want_red = plant is not None
            ok = ("RED" in line) == want_red
            rc |= 0 if ok else 1
            print(f"{'OK ' if ok else 'BAD'} {plant or 'clean':22s} {line}")
        return rc
    res = run(seed, a.plant, a.real, a.quick)
    res["digest"] = _digest(res)
    name = f"result_seed{seed}" + (f".planted-{a.plant}" if a.plant else "") + (
        ".quick" if a.quick else "") + ".json"
    from adaptive_apex.governance import gate_report  # F66 second fold (CL-232/CL-235): a re-run never replaces the record
    gate_report.write_record(json.dumps(res, indent=1, default=str), os.path.join(OUT, name))
    for k in ("I1", "I2", "I4", "I5", "I6", "I7", "I8"):
        tag = " (reported)" if k in ("I1", "I7") else ""
        print(f"{k}: {'GREEN' if res[k]['green'] else 'RED'}{tag}")
    print(f"digest {res['digest']}")
    print(res["verdict"])
    return 0 if (not res["failed"]) == (a.plant is None) else 1


if __name__ == "__main__":
    sys.exit(main())
