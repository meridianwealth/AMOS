"""F04's provisional readings, break-tested after the fold (addendum 694's dated note).

Hussain asked whether R-F04-1..7 were researched AND break-tested before they
were applied. Four were not: R-F04-2 (the six new shapes), R-F04-3 (their
themes), R-F04-5 (the cap governs re-asks) and R-F04-7 (no grid is a search
space), and the VRP threshold inside R-F04-6. This gate is that test, run
exactly as `artifacts/f04_provisional_2026-10-13/preregistration.md` (sha1 in
`prereg_sha1.txt`) fixed it before any number was read.

  B1  shapes and themes on REAL positions: each new family's phi with the
      theme anchors on its own scoped instruments, and the trailing-return
      sign at each entry. A family given its own theme must not be a
      disguised momentum or reversal variant (phi >= 0.50) — that would let
      it escape the cap.
  B2  the cap on re-asks against the first-pass-only reading (simulation,
      addendum 642's FAILED-is-final included).
  B3  the VRP threshold on the REAL regressor with SYNTHETIC outcomes, so no
      forward return of a hunted instrument is read.
  B4  every reader of `GRIDS[...]` classified by its own code; no production
      path may select over a grid.
  B5  determinism: two runs, one digest.

Usage: py -3.14 scripts/mc_f04_provisional.py [--seed N] [--plant NAME] [--write]
"""

from __future__ import annotations

import argparse
import ast
import hashlib
import json
import math
import os
import random
import sys

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, REPO)
sys.path.insert(0, os.path.join(REPO, "scripts"))
os.chdir(REPO)

import numpy as np                                            # noqa: E402
import yaml                                                   # noqa: E402

import loop_background as lb                                  # noqa: E402
from adaptive_apex.research import family_scope as fs         # noqa: E402
from adaptive_apex.research import screening_stage as ss      # noqa: E402
from adaptive_apex.research import shape_family_map as sfm    # noqa: E402
from adaptive_apex.research import theme_variants as tv       # noqa: E402

rs = lb.rs

R24 = {
    "red": [
        "--plant disguised: a 'liquidity' family that is ts_momentum's positions must ESCAPE THE CAP (B1)",
        "--plant shipped_first_pass_only: the shipped cap read as first-pass-only disagrees with D-B2 (B2)",
        "--plant shipped_tercile: a shipped tercile threshold disagrees with D-B3 (B3)",
        "--plant argmax_in_loop: a production reader that selects over a grid breaks B4",
    ],
    "green": ["B1-B5 on the same series, simulations and source tree"],
    "same_path": ("each plant swaps one input of the decision it targets for its "
                  "defective twin; the measurement code is shared"),
    "seeds": {"fixed": [20261013, 43], "fresh": "the run day's ordinal"},
}

OUT = os.path.join(REPO, "artifacts", "f04_provisional_2026-10-13")
ANCHORS = {"momentum": ("ts_momentum", "breakout", "ma_cross"),
           "short_term_reversal": ("stretch_reversion", "rsi_reversion"),
           "seasonality": ("seasonality",)}
NEW = ("aux_trend", "lead_lag", "aux_extreme", "volume_spike", "vrp_timing",
       "low_vol_rank")
PER_FAMILY = 15                  # instruments sampled per family, a priori


def _positions(series, fam, params):
    fn = rs.SINGLE[fam]
    pos, out = 0, []
    for i in range(rs.WARMUP, len(series)):
        pos = fn(series, i, params, pos)
        out.append(1 if pos else 0)
    return out


def _phi(a, b):
    n = len(a)
    if n < 50:
        return None
    ma, mb = sum(a) / n, sum(b) / n
    va = sum((x - ma) ** 2 for x in a)
    vb = sum((y - mb) ** 2 for y in b)
    if va <= 0 or vb <= 0:
        return None
    return sum((x - ma) * (y - mb) for x, y in zip(a, b)) / math.sqrt(va * vb)


def _binom_two_sided_p(k, n):
    """Exact two-sided binomial p at 1/2, by summing the smaller tail."""
    if n == 0:
        return 1.0
    pk = [math.comb(n, j) / 2 ** n for j in range(n + 1)]
    lo = sum(pk[:k + 1])
    hi = sum(pk[k:])
    return min(1.0, 2 * min(lo, hi))


def _scope_ctx():
    u = yaml.safe_load(open("config/instrument_universe.yaml", encoding="utf-8"))
    peers = fs.pass_equities(u, ss.read_register(ss.REGISTER))
    ctx = fs.ScopeContext(root=REPO, pass_equities=peers, aux=rs.load_aux(),
                          vix=fs.live_vix(REPO))
    fs.register_sweep_series(rs, ctx)
    return u, ctx


# ------------------------------------------------------------------ B1
def b1_themes(plant):
    u, ctx = _scope_ctx()
    syms = sorted({s["symbol"] for v in u.values() for s in v})
    last = {"aux_trend": ctx.feed_last["hash-rate"],
            "aux_extreme": ctx.feed_last["trin"],
            "vrp_timing": ctx.feed_last["vix"]}
    fams = list(NEW) + (["disguised"] if plant == "disguised" else [])
    out, ok = {}, True
    for fam in fams:
        rule = "ts_momentum" if fam == "disguised" else fam
        theme = "liquidity" if fam == "disguised" else sfm.FAMILY_THEME[fam]
        scoped = []
        for sym in syms:
            sc = ctx.decide(rule if fam != "disguised" else "volume_spike",
                            sym, "1d", "2026-08-20")
            if sc.applies or (sc.stale_feed and fam != "disguised"):
                scoped.append((sym, sc.params or {}))
        scoped = scoped[:PER_FAMILY]
        phis = {th: [] for th in ANCHORS}
        up = down = 0
        used = 0
        for sym, params in scoped:
            s = fs.read_closes(os.path.join(REPO, "data", "cache",
                                            f"{fs._stem(sym)}_daily.csv"))
            if fam in last:
                s = [x for x in s if x[0] <= last[fam]]
            if len(s) < rs.WARMUP + 504:
                continue
            if rule == "volume_spike":
                rs.register_aux(f"vol.{sym}", ctx.volume(sym))
            cand = {**rs.GRIDS[rule][1], **params}
            if rule == "volume_spike":
                cand["ticker"] = sym
            if rule == "low_vol_rank":
                cand["ticker"] = sym
            p_new = _positions(s, rule, cand)
            if sum(p_new) == 0:
                continue
            used += 1
            for th, anchors in ANCHORS.items():
                vals = [_phi(p_new, _positions(s, a, rs.GRIDS[a][1]))
                        for a in anchors]
                vals = [v for v in vals if v is not None]
                if vals:
                    phis[th].append(sum(vals) / len(vals))
            for j in range(1, len(p_new)):
                if p_new[j] == 1 and p_new[j - 1] == 0:
                    i = rs.WARMUP + j
                    if i >= 20:
                        r = math.log(s[i][1] / s[i - 20][1])
                        up += r > 0
                        down += r < 0
        mean = {th: (sum(v) / len(v) if v else None) for th, v in phis.items()}
        se = {th: (float(np.std(v, ddof=1) / math.sqrt(len(v)))
                   if len(v) > 1 else None) for th, v in phis.items()}
        best = max((th for th in mean if mean[th] is not None),
                   key=lambda th: mean[th], default=None)
        if best is None:
            verdict = "NO DATA"
        elif all((m or 0) < 0.10 for m in mean.values()):
            verdict = "DISTINCT"
        elif theme in ANCHORS and best == theme:
            verdict = "CONFIRMED"
        elif theme in ANCHORS and mean[best] - (mean[theme] or 0) > 2 * (se[best] or 0):
            verdict = "REASSIGN"
        elif theme not in ANCHORS and max(mean.get("momentum") or 0,
                                          mean.get("short_term_reversal") or 0) >= 0.50:
            verdict = "ESCAPES THE CAP"
        elif theme not in ANCHORS:
            verdict = "DISTINCT ENOUGH (own theme, below 0.50)"
        else:
            verdict = "NOT CONTRADICTED"
        bias = sfm.SHAPE_BIAS[sfm.FAMILY_SHAPE[rule]] if fam != "disguised" else "continuation"
        n = up + down
        p = _binom_two_sided_p(up, n)
        if bias not in (sfm.CONTINUATION, sfm.REVERSION):
            bv = f"RECORD ONLY ({bias})"
        elif p >= 0.05:
            bv = "UNDETERMINED"
        else:
            rose = up > down
            bv = "CONFIRMED" if rose == (bias == sfm.CONTINUATION) else "CONTRADICTED"
        out[fam] = {"theme": theme, "instruments": used,
                    "mean_phi": {k: (round(v, 3) if v is not None else None) for k, v in mean.items()},
                    "se": {k: (round(v, 3) if v is not None else None) for k, v in se.items()},
                    "theme_verdict": verdict, "shape_bias": bias,
                    "entries_after_rise": up, "entries_after_fall": down,
                    "bias_p": round(p, 4), "bias_verdict": bv}
        ok &= verdict not in ("REASSIGN", "ESCAPES THE CAP") and bv != "CONTRADICTED"
    return ok, out


# ------------------------------------------------------------------ B2
def _zcrit(k):
    a = 1 - 0.95 ** (1 / k)
    lo, hi = 0.0, 10.0
    for _ in range(80):
        m = (lo + hi) / 2
        if 0.5 * math.erfc(m / math.sqrt(2)) > a:
            lo = m
        else:
            hi = m
    return lo


def b2_reask(seed, plant):
    K, R, RHO, U, SHIFT, REPS = 8, 6, 0.45, 0.30, 2.5, 2000
    rng = np.random.default_rng(seed)

    def run(policy, edge, live=False):
        looked = np.arange(2) if policy == "A" else np.arange(K)
        # the pre-registered world: a Sidak bar at the k spawned. The LIVE
        # judge applies none across a theme's variants (g2 gates nothing
        # since addendum 621; KC4's model set is the family's own grid), so
        # its per-look door is the same whatever k is: one-sided 5%.
        z = 1.6449 if live else _zcrit(len(looked))
        fw = pw = 0
        for _ in range(REPS):
            e_var = rng.integers(K) if edge else -1
            failed = np.zeros(K, dtype=bool)
            any_false = hit = False
            for _r in range(R):
                f = rng.standard_normal()
                stat = math.sqrt(RHO) * f + math.sqrt(1 - RHO) * rng.standard_normal(K)
                if edge:
                    stat[e_var] += SHIFT
                judged = rng.random(K) < U
                for v in looked:
                    if failed[v] or not judged[v]:
                        continue
                    if stat[v] > z:
                        if v == e_var:
                            hit = True
                        else:
                            any_false = True
                    else:
                        failed[v] = True
            fw += any_false
            pw += hit
        return fw / REPS, pw / REPS

    def se(p):
        return math.sqrt(max(p * (1 - p), 1e-12) / REPS)

    def decide(live):
        res = {}
        for pol in ("A", "B"):
            fwer, _ = run(pol, False, live)
            fwe1, pow1 = run(pol, True, live)
            res[pol] = {"fwer_null": round(fwer, 4),
                        "power_one_edge": round(pow1, 4),
                        "false_pass_with_edge": round(fwe1, 4)}
        a, b = res["A"], res["B"]
        fwer_gap = b["fwer_null"] - a["fwer_null"]
        pow_gap = b["power_one_edge"] - a["power_one_edge"]
        a_stays = (fwer_gap > 2 * se(a["fwer_null"])) or (pow_gap < fwer_gap)
        return {"policies": res, "fwer_cost_of_B": round(fwer_gap, 4),
                "power_gain_of_B": round(pow_gap, 4),
                "adopted": "A" if a_stays else "B"}
    prereg = decide(live=False)
    live = decide(live=True)
    shipped = "B" if plant == "shipped_first_pass_only" else "A"
    out = {"world": {"k": K, "reasks": R, "rho": RHO, "judged_share": U,
                     "edge_shift": SHIFT, "reps": REPS},
           "preregistered_world_sidak_at_k": prereg,
           "live_judge_world_fixed_door": live,
           "world_correction": ("the pre-registered world assumed a bar that "
                                "rises with the variants spawned; no live gate "
                                "does (addendum 621: g2 gates nothing; KC4's "
                                "SPA model set is the family's own grid). The "
                                "SAME decision rule is applied in the live "
                                "judge's world and both are reported"),
           "adopted": live["adopted"], "shipped": shipped}
    return live["adopted"] == shipped, out


# ------------------------------------------------------------------ B3
def b3_vrp(seed, plant):
    s = fs.read_closes(os.path.join(REPO, "data", "cache", "SPUS_US_daily.csv"))
    vix = fs.live_vix(REPO)
    rs.register_aux("vix", vix)
    p = dict(rs.GRIDS["vrp_timing"][1])
    rs._VRP_CACHE.clear()
    path = rs._vrp_path(s, p)
    idx = [i for i, v in enumerate(path) if v is not None]
    i0 = idx[0]
    v = np.array([path[i] for i in range(i0, len(s))], dtype=float)
    n = len(v)
    zsig = (v - v.mean()) / v.std()
    ret = np.array([math.log(s[i][1] / s[i - 1][1]) for i in range(i0, len(s))])
    resid = ret - ret.mean()
    sig = resid.std()
    # variance of the 63-day sum of the signal, for the R^2 calibration
    cs = np.concatenate([[0.0], np.cumsum(zsig)])
    sums = cs[63:] - cs[:-63]
    vz = sums.var()
    look, hold = p["look"], p["hold"]

    def positions(rule):
        pos, left, out = 0, 0, np.zeros(n, dtype=np.int8)
        for t in range(n):
            if left > 0:
                left -= 1
                out[t] = 1 if left > 0 else 0
                continue
            if t < look:
                continue
            hist = v[t - look:t]
            thr = {"zero": 0.0, "median": float(np.median(hist)),
                   "tercile": float(np.quantile(hist, 2 / 3))}[rule]
            if v[t] > thr:
                left = hold
                out[t] = 1
        return out

    pos = {r: positions(r) for r in ("zero", "median", "tercile")}
    # consistency: the 'median' re-implementation IS the shipped rule
    # bar b sits at index b - WARMUP in the rule's list and b - i0 here
    rule_pos = _positions(s, "vrp_timing", p)
    pairs = [(rule_pos[b - rs.WARMUP], int(pos["median"][b - i0]))
             for b in range(max(rs.WARMUP, i0), len(s))]
    agree = (sum(x == y for x, y in pairs) / len(pairs)) if pairs else 0.0
    rng = np.random.default_rng(seed)
    REPS = 400
    res = {}
    for r2 in (0.0, 0.02, 0.07):
        b = math.sqrt(r2 * 63 * sig ** 2 / ((1 - r2) * vz)) if r2 > 0 else 0.0
        rate = {r: 0 for r in pos}
        for _ in range(REPS):
            # stationary block bootstrap of residuals, mean block 21
            e = np.empty(n)
            t = 0
            while t < n:
                start = rng.integers(n)
                L = 1 + rng.geometric(1 / 21)
                for j in range(L):
                    if t >= n:
                        break
                    e[t] = resid[(start + j) % n]
                    t += 1
            y = np.empty(n)
            y[0] = e[0]
            y[1:] = b * zsig[:-1] + e[1:]          # VRP_t predicts r_{t+1}
            for rname, ps in pos.items():
                held = ps[:-1].astype(bool)
                on, off = y[1:][held], y[1:][~held]
                if len(on) < 20 or len(off) < 20:
                    continue
                d = on.mean() - off.mean()
                sd = math.sqrt(on.var(ddof=1) / len(on) + off.var(ddof=1) / len(off))
                rate[rname] += d / sd > 1.645
        res[str(r2)] = {k: round(c / REPS, 4) for k, c in rate.items()}

    def se(q):
        return math.sqrt(max(q * (1 - q), 1e-12) / REPS)
    adopted = "median"
    for alt in ("zero", "tercile"):
        better = all(res[r][alt] - res[r]["median"] > 2 * se(res[r]["median"])
                     for r in ("0.02", "0.07"))
        null_ok = res["0.0"][alt] <= 0.05 + 2 * se(0.05)
        if better and null_ok:
            adopted = alt
    shipped = "tercile" if plant == "shipped_tercile" else "median"
    out = {"rates": res, "in_market_share": {k: round(float(v.mean()), 3) for k, v in pos.items()},
           "shipped_rule_agreement": round(agree, 4), "adopted": adopted,
           "shipped": shipped, "bars": n}
    return adopted == shipped and agree > 0.99, out


# ------------------------------------------------------------------ B4
PRODUCTION = ("scripts/loop_background.py", "scripts/run_specifications.py",
              "scripts/library_backtest.py", "scripts/t0_parity_run.py",
              "scripts/t1_paper_run.py", "scripts/t2_live_run.py",
              "scripts/loop_tester.py", "scripts/run_presample_rejudge.py",
              "scripts/counterfactual_cost_rejudge.py")


def _grid_names(fn) -> set:
    """Names bound from a GRIDS read inside one function: `grid, cand =
    rs.GRIDS[f]`, `grid_list, ... = GRIDS[f]`, `grid = {...GRIDS[...]...}`."""
    names = set()
    for n in ast.walk(fn):
        if isinstance(n, ast.Assign) and "GRIDS" in ast.unparse(n.value):
            for tgt in n.targets:
                for leaf in ast.walk(tgt):
                    if isinstance(leaf, ast.Name):
                        names.add(leaf.id)
    return names


def _selects(fn) -> bool:
    """SELECTION by STRUCTURE, never by words: a `for` over a grid (a GRIDS
    expression or a name bound from one) whose body assigns the loop target
    to another name under an `if` comparison -- the running-best argmax --
    or a max()/sorted(key=) call over such an iterable. A first draft matched
    on the words "best" and "max(" and read the creation loop's cost
    `best_case_bps` as a selection; that is why this reads the tree."""
    gnames = _grid_names(fn)

    def is_grid(expr):
        s = ast.unparse(expr)
        return "GRIDS" in s or any(isinstance(x, ast.Name) and x.id in gnames
                                   for x in ast.walk(expr))
    for n in ast.walk(fn):
        if isinstance(n, ast.For) and is_grid(n.iter):
            tgt = {x.id for x in ast.walk(n.target) if isinstance(x, ast.Name)}
            for m in ast.walk(n):
                if isinstance(m, ast.If) and isinstance(m.test, ast.Compare):
                    for asg in ast.walk(m):
                        if isinstance(asg, ast.Assign) and any(
                                isinstance(x, ast.Name) and x.id in tgt
                                for x in ast.walk(asg.value)):
                            return True
        if isinstance(n, ast.Call) and isinstance(n.func, ast.Name) and                 n.func.id in ("max", "min", "sorted") and n.args and is_grid(n.args[0])                 and any(k.arg == "key" for k in n.keywords):
            return True
    return False


def _classify(src: str):
    """Per function reading GRIDS: CANDIDATE, COMPARISON or SELECTION."""
    out = {}
    for node in ast.walk(ast.parse(src)):
        if not isinstance(node, ast.FunctionDef):
            continue
        body = ast.get_source_segment(src, node) or ""
        if "GRIDS" not in body:
            continue
        if _selects(node):
            kind = "SELECTION"
        elif _grid_names(node) - {"_", "cand", "candidate", "default",
                                  "fam_candidate"}:
            kind = "COMPARISON"
        else:
            kind = "CANDIDATE"
        out[node.name] = kind
    return out


def b4_grids(plant):
    found, prod_select = {}, []
    roots = ("adaptive_apex", "scripts", "tools")
    for root in roots:
        for dp, _dn, files in os.walk(root):
            for f in files:
                if not f.endswith(".py") or f.startswith("mc_"):
                    continue
                path = os.path.join(dp, f).replace("\\", "/")
                try:
                    src = open(path, encoding="utf-8").read()
                except OSError:
                    continue
                if "GRIDS" not in src:
                    continue
                cls = _classify(src)
                if not cls:
                    continue
                found[path] = cls
                if path in PRODUCTION:
                    prod_select += [f"{path}::{fn}" for fn, k in cls.items()
                                    if k == "SELECTION"]
    if plant == "argmax_in_loop":
        fake = ("def pick(rs, fam, score):\n    best, best_sr = None, -1e9\n"
                "    for g in rs.GRIDS[fam][0]:\n        if score(g) > best_sr:\n"
                "            best, best_sr = g, score(g)\n    return best\n")
        if any(k == "SELECTION" for k in _classify(fake).values()):
            prod_select.append("scripts/loop_background.py::pick (PLANTED)")
    research_select = sorted(f"{p}::{fn}" for p, c in found.items()
                             for fn, k in c.items()
                             if k == "SELECTION" and p not in PRODUCTION)
    out = {"readers": len(found), "production_selection": prod_select,
           "research_selection": research_select,
           "production_readers": {p: found[p] for p in PRODUCTION if p in found}}
    return not prod_select, out


def run(seed, plant):
    ok, res = {}, {}
    ok["B1"], res["B1"] = b1_themes(plant)
    ok["B2"], res["B2"] = b2_reask(seed, plant)
    ok["B3"], res["B3"] = b3_vrp(seed, plant)
    ok["B4"], res["B4"] = b4_grids(plant)
    with open(os.path.join(OUT, "prereg_sha1.txt"), encoding="utf-8") as fh:
        res["prereg_sha1"] = fh.read().strip()
    return ok, res


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--seed", type=int, default=R24["seeds"]["fixed"][0])
    ap.add_argument("--plant", default=None)
    ap.add_argument("--write", action="store_true")
    a = ap.parse_args(argv)
    ok, res = run(a.seed, a.plant)
    blob = json.dumps(res, sort_keys=True, default=str)
    ok2, res2 = run(a.seed, a.plant)
    ok["B5"] = blob == json.dumps(res2, sort_keys=True, default=str)
    digest = hashlib.sha1(blob.encode()).hexdigest()[:12]
    for k in sorted(ok):
        print(f"  {k}: {'OK' if ok[k] else 'FAIL'}")
    verdict = "GREEN" if all(ok.values()) else "RED"
    print(f"VERDICT {verdict} ({sum(ok.values())} of {len(ok)} invariants; "
          f"plant={a.plant}; seed={a.seed}; digest {digest})")
    if a.write and a.plant is None:
        from adaptive_apex.governance import gate_report  # F66 second fold (CL-232/CL-235): a re-run never replaces the record
        gate_report.write_record(json.dumps({"verdict": verdict, "ok": ok, "digest": digest,
                                             "result": res}, indent=1, sort_keys=True, default=str),
                                 os.path.join(OUT, f"result_seed{a.seed}.json"))
    return 0 if verdict == "GREEN" else 1


if __name__ == "__main__":
    sys.exit(main())
