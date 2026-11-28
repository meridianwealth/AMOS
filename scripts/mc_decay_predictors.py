r"""The estate's own DECAY: can a cell's own dev window predict its holdout shortfall (Falck-Rej-Thesmar's
overfitting predictors, transposed to a single-instrument rule), and how many forward bars does an
anytime-valid monitor need to call a decay?

    python scripts/mc_decay_predictors.py plants  [--store data/plants/decay_predictors.jsonl]   (leg A, sealed plants)
    python scripts/mc_decay_predictors.py real                                                   (leg B, the 14 real passes)
    python scripts/mc_decay_predictors.py monitor [--reps 500]                                   (leg C, the e-process)
    python scripts/mc_decay_predictors.py score   [--artifact artifacts/mc_decay_predictors.json]

WHY (Hussain, 2026-10-02, item 3 of the edge scope note): "the estate's own decay rate is unmeasured —
the hunt (481) assumed decay a priori; Falck-Rej-Thesmar's stability predictors and Wang-Ramdas's
terminal-wealth e-value were handed over in 489 and nothing computes them."

THE RESEARCH (A unless marked). Falck, Rej & Thesmar 2021/2022 (arXiv 2105.01380; Quant. Finance): post-
publication Sharpe drops 43% (McLean-Pontiff 2016: 58%); the in-sample t-stat "is only a weak predictor
of performance decay"; the predictors that work are OVERFITTING measures — log quantile span (the
spread of in-sample Sharpe across the construction grid, their eq. 10), deviation from the best grid
point, complexity dummies, minus months in sample, log subset std (drop a random 10% of the pool 100
times, the std of the Sharpe), and diff SR with dropped data (drop the top 0.1% most impactful
observations — Broderick et al. 2020 — and recompute); publication date alone explains 30% of the
variance, the overfitting set another 15%; arbitrage variables marginal. McLean & Pontiff 2016 JF (A).
Waudby-Smith & Ramdas 2024 JRSS-B (A): betting e-processes with predictable plug-in bets, anytime-valid
at level alpha; Ramdas et al. 2023 (A; 489): valid under optional stopping with the three conditions
attached in 489. Wang & Ramdas 2022 (A; 489): a strategy's terminal wealth as an e-value.

TRANSPOSITION, stated. FRT's predictors are cross-sectional (quantiles of stocks); a single-instrument
rule has a parameter GRID instead of quantiles, DAYS instead of stocks: log grid span = ln(std of the
dev Sharpe across the family's own grid / |dev Sharpe at the default|); deviation from best = the best
grid Sharpe minus the default's; subset std = std of the dev Sharpe over 30 draws that drop a random
10% of dev days; drop-top = the dev Sharpe minus the Sharpe with the top 0.1% of daily contributions
removed; t_IS = Sharpe x sqrt(years); trades = position flips in dev. OUTCOME = the holdout Sharpe
and the SHORTFALL (dev minus holdout). Cells with a dev Sharpe under 0.3 are excluded, FRT's own filter.

LEG A — the sealed plants (454: 24 singles x 4 families; 459: 48 bucket members x 2 families), truth
opened only at score: genuine (DRIFT, TREND, B-PREMIUM, B-TREND, members with edge) vs spurious (NULL,
B-NULL, members without edge) vs DECAY (genuine in dev, decays in the holdout). The question: among
cells that LOOK good in dev, do the predictors tell the spurious and decaying from the genuine?
LEG B — the estate's 14 real pass cells (CL-57's list): dev = first 75% of the cached series, holdout =
the reserved last 25%; the same predictors; a READING at n 14, never a test.
LEG C — the monitor: a one-sided betting e-process against H0 "the forward mean is at least half the
dev mean" on daily strategy returns; false alarms within 500 forward bars on an INTACT edge, and bars
to a flag at E >= 20 (alpha 0.05) when the edge dies at once or with a 100-bar half-life, at dev
Sharpe 1.0 and 0.5. This is the number of forward bars the estate needs before "decayed" is a finding.

PLANT (leg A): --plant shuffle-truth — labels shuffled at score: every AUC must fall to ~0.5.
DETERMINISM: one seed; nothing reads the clock. Resumable per-cell store.

CL-136 (2026-10-08, cluster F39-SHUFFLE-PLANT-BAR): the PLANT line above was judged on ONE shuffle against a
fixed 0.12 bar on the largest of seven AUCs, which a CORRECT harness clears 30.4-30.7% of the time (10,000
shuffles, both stores) — so neither verdict was evidence, and addendum 510's "0.05 beyond what a shuffle
produces" was read off that one draw. The verdict is now `shuffle_truth_control`: 2,000 permutations drawn
by the plant, each scored by the real `score_plants`, the AUCs tested against the closed-form Mann-Whitney
null (`adaptive_apex/research/shuffle_control.py`); the true AUCs' p-values are reported only when the
harness passes. The legacy single shuffle (rng 3) is still printed, as a reading. Dev Sharpe and its t give
IDENTICAL AUCs on the plants (n_dev is constant), so the family is six predictors, not seven. Gate:
`scripts/mc_cl136_shuffle_plant.py`; note: research/R-CL136-shuffle-plant-bar.md.

CL-134 (2026-10-08, cluster F37-SALTED-HASH-SEEDS): the DETERMINISM line above was FALSE for leg A
until this date. Each cell's generator was seeded `[seed, hash(sym) % 10**6, len(fam)]`; Python salts
`hash()` of a str per interpreter, so `subset_std` (the only predictor that draws) changed on every
fresh run: measured over 8 interpreters, its AUC read 0.517-0.635 and its Spearman against shortfall
changed SIGN (-0.105 to +0.117), every other predictor byte-identical. `len(fam)` also keyed a cell by
the LENGTH of its family's name. A cell's stream is now `cell_seed_entropy`: the cell's NAME as an
integer, then the root seed (numpy's own recipe: deterministic, unique ids before the root seed). Store
rows record `seed` and `seed_scheme`, and a resume refuses a store drawn under another seed or scheme,
because the cache is keyed by cell and would otherwise mix two draws silently. The 2026-10-02 store
and artifacts are kept as the record of addendum 510; the re-run is `--store` default below.
"""
from __future__ import annotations

import argparse
import json
import math
import os
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import scripts.plant_strategies as ps  # noqa: E402
import scripts.run_specifications as rs  # noqa: E402
import scripts.loop_background as lb  # noqa: E402

REPO = Path(__file__).resolve().parents[1]
ANN = 252.0
REAL_CELLS = [("AMD.US", "breakout"), ("AMD.US", "ma_cross"), ("CHFSGD.FOREX", "stretch_reversion"),
              ("CHFZAR.FOREX", "stretch_reversion"), ("MXNZAR.FOREX", "stretch_reversion"), ("MXNZAR.FOREX", "stoch_rsi"),
              ("ABBN.SW", "ma_cross"), ("009150.KO", "breakout"), ("AIQUY.US", "divergence"), ("ATEYY.US", "macd"),
              ("CHRW.US", "rsi_reversion"), ("DPLM.LSE", "ma_crossover"), ("MCK.US", "stoch_rsi"), ("PSO.US", "stretch_reversion")]
PREDICTORS = ("sr_is", "t_is", "log_span", "dev_best", "subset_std", "drop_top", "trades")


def sharpe(x):
    x = np.asarray(x, float)
    return float(x.mean() / x.std() * math.sqrt(ANN)) if len(x) > 20 and x.std() > 0 else 0.0


def strategy_returns(series, fam, params, cost):
    return np.array(rs.single_returns({"X": series}, fam, params, cost), float)


def cell_predictors(series, fam, dev_n, cost, rng):
    grid, default = rs.GRIDS[fam]
    full = strategy_returns(series, fam, default, cost)
    k = dev_n - rs.WARMUP
    dev, hold = full[:k], full[k:]
    sr_is = sharpe(dev); sr_oos = sharpe(hold)
    srs = [sharpe(strategy_returns(series[:dev_n], fam, g, cost)) for g in grid]
    log_span = math.log(max(float(np.std(srs)), 1e-6) / max(abs(sr_is), 0.05))
    dev_best = float(max(srs) - sr_is)
    sub = []
    for _ in range(30):
        keep = rng.random(len(dev)) >= 0.10
        sub.append(sharpe(dev[keep]))
    subset_std = float(np.std(sub))
    n_drop = max(1, int(round(0.001 * len(dev))))
    order = np.argsort(dev)[::-1]; mask = np.ones(len(dev), bool); mask[order[:n_drop]] = False
    drop_top = float(sr_is - sharpe(dev[mask]))
    pos_flips = int((np.diff((dev != 0).astype(int)) != 0).sum())
    t_is = sr_is * math.sqrt(len(dev) / ANN)
    return {"sr_is": sr_is, "sr_oos": sr_oos, "shortfall": sr_is - sr_oos, "t_is": t_is, "log_span": log_span,
            "dev_best": dev_best, "subset_std": subset_std, "drop_top": drop_top, "trades": pos_flips,
            "n_dev": int(len(dev)), "n_hold": int(len(hold))}


# ---------------------------------------------------------------- leg A
def plant_cells():
    cells = []
    for sym in json.loads((ps.PLANTS / "manifest_20260930.json").read_text(encoding="utf-8"))["symbols"]:
        code = sym.split("-")[1].split(".")[0]
        for fam in ps.DEFAULT_FAMILIES:
            cells.append(("A", sym, code, fam))
    man = json.loads((ps.PLANTS / "bucket_manifest_20261001.json").read_text(encoding="utf-8"))
    for bkt, members in man["buckets"].items():
        for sym in members:
            code = sym.split("-")[1].split(".")[0]
            for fam in ("ts_momentum", "breakout"):
                cells.append(("B", sym, code, fam))
    return cells


#: CL-134: how a cell's generator is seeded. Recorded on every store row so a resume can refuse a
#: store drawn any other way; bump it if `cell_seed_entropy` ever changes.
SEED_SCHEME = "cl134-cell-name"
CELL_SEP = "|"


def cell_seed_entropy(sym, fam, seed):
    """The entropy for one cell's generator: the cell's name `{sym}|{fam}` as an integer, then the root
    seed. Deterministic in every interpreter (no `hash()`), and injective BY CONSTRUCTION: UTF-8 is
    injective, a name never starts with a NUL byte so `int.from_bytes` keeps every byte, and a field
    holding the separator is refused. numpy's recipe, varying id before the root seed (CL-134)."""
    for part in (sym, fam):
        if not part or CELL_SEP in part or part.startswith("\x00"):
            raise ValueError(f"cell field {part!r} cannot name a cell (empty, a NUL lead or {CELL_SEP!r})")
    return [int.from_bytes(f"{sym}{CELL_SEP}{fam}".encode("utf-8"), "big"), int(seed)]


def read_store(store, seed):
    """The cached rows, refusing a store drawn under another seed or seed scheme: the cache is keyed by
    cell, so resuming it under a different draw would silently mix two (CL-134)."""
    rows = []
    if store.exists():
        for line in store.read_text(encoding="utf-8").splitlines():
            if line.strip():
                rows.append(json.loads(line))
    foreign = [(x["symbol"], x["family"]) for x in rows
               if x.get("seed_scheme") != SEED_SCHEME or x.get("seed") != int(seed)]
    if foreign:
        raise SystemExit(f"REFUSED: {store} holds {len(foreign)} rows not drawn under seed {seed} and scheme "
                         f"{SEED_SCHEME!r} (first {foreign[0]}); a resume would mix two draws. Use a fresh --store.")
    return rows


def run_plants(store, seed):
    rows = read_store(store, seed)
    done = {(x["symbol"], x["family"]) for x in rows}
    for level, sym, code, fam in plant_cells():
        if (sym, fam) in done:
            continue
        rng = np.random.default_rng(cell_seed_entropy(sym, fam, seed))
        series = ps._series(code)
        x = cell_predictors(series, fam, ps.DEV_N, lb.DEFAULT_COST, rng)
        x.update({"level": level, "symbol": sym, "code": code, "family": fam,
                  "seed": int(seed), "seed_scheme": SEED_SCHEME}); rows.append(x)
        store.parent.mkdir(parents=True, exist_ok=True)
        with store.open("a", encoding="utf-8") as fh:
            fh.write(json.dumps(x) + "\n")
        print(f"  {sym:16s} {fam:18s} dev {x['sr_is']:+5.2f} hold {x['sr_oos']:+5.2f} span {x['log_span']:+5.2f} best+{x['dev_best']:4.2f} sub {x['subset_std']:.2f} drop {x['drop_top']:.2f}", flush=True)
    return rows


def truth_labels():
    t = json.loads((ps.PLANTS / "truth_20260930.json").read_text(encoding="utf-8"))
    lab = {}
    for code, v in t.items():
        lab[v["symbol"]] = {"NULL": "spurious", "DRIFT": "genuine", "TREND": "genuine", "DECAY": "decay"}[v["class"]]
    bt = json.loads((ps.PLANTS / "bucket_truth_20261001.json").read_text(encoding="utf-8"))
    for bkt, v in bt["buckets"].items():
        for sym in v["members"]:
            lab[sym] = "genuine" if sym in v["members_with_edge"] else "spurious"
    return lab


def auc(score, label):
    score = np.asarray(score, float); label = np.asarray(label, bool)
    pos = score[label]; neg = score[~label]
    if len(pos) == 0 or len(neg) == 0:
        return None
    return float((pos[:, None] > neg[None, :]).mean() + 0.5 * (pos[:, None] == neg[None, :]).mean())


def score_plants(rows, plant, perm=None):
    """`perm` (CL-136): a permutation of the rows' indices drawn by the CALLER; row i is scored with the
    label of row perm[i]. Without one, `shuffle-truth` draws the single legacy shuffle (rng 3), kept so
    the recorded artifacts of addenda 510 and 636 reproduce; it is a reading, never a verdict."""
    from scipy.stats import spearmanr
    lab = truth_labels(); rng = np.random.default_rng(3)
    R = [dict(x, label=lab.get(x["symbol"], "?")) for x in rows]
    if perm is not None:
        labels0 = [x["label"] for x in R]
        for x, j in zip(R, perm):
            x["label"] = labels0[int(j)]
    elif plant == "shuffle-truth":
        labels = [x["label"] for x in R]; rng.shuffle(labels)
        for x, l in zip(R, labels):
            x["label"] = l
    good = [x for x in R if x["sr_is"] > 0.3]
    out = {"n_cells": len(R), "n_dev_sharpe_over_0_3": len(good),
           "by_label_all": {}, "by_label_good": {}, "spearman_vs_shortfall": {}, "auc_spurious_or_decay_vs_genuine": {}}
    for l in ("genuine", "spurious", "decay"):
        S = [x for x in R if x["label"] == l]; G = [x for x in good if x["label"] == l]
        out["by_label_all"][l] = {"n": len(S), "mean_dev_sr": float(np.mean([x["sr_is"] for x in S])) if S else None,
                                  "mean_hold_sr": float(np.mean([x["sr_oos"] for x in S])) if S else None}
        out["by_label_good"][l] = {"n": len(G), "mean_shortfall": float(np.mean([x["shortfall"] for x in G])) if G else None,
                                   "mean_hold_sr": float(np.mean([x["sr_oos"] for x in G])) if G else None}
    bad = np.array([x["label"] != "genuine" for x in good])
    for pr in PREDICTORS:
        v = np.array([x[pr] for x in good], float)
        if len(good) > 5:
            rho = spearmanr(v, [x["shortfall"] for x in good]).correlation
            out["spearman_vs_shortfall"][pr] = float(rho) if not np.isnan(rho) else None
            out["auc_spurious_or_decay_vs_genuine"][pr] = auc(v, bad)
    # the combined reading: an OLS of shortfall on the standardised predictors (R2, in-sample, a reading)
    if len(good) > 10:
        X = np.column_stack([np.array([x[pr] for x in good], float) for pr in PREDICTORS])
        X = (X - X.mean(0)) / (X.std(0) + 1e-12); X = np.column_stack([np.ones(len(good)), X])
        y = np.array([x["shortfall"] for x in good])
        b, *_ = np.linalg.lstsq(X, y, rcond=None); yhat = X @ b
        out["ols_r2_shortfall_on_predictors"] = float(1 - ((y - yhat) ** 2).sum() / ((y - y.mean()) ** 2).sum())
    return out


def shuffle_truth_control(rows, seed, shuffles=None):
    """THE PLANT (CL-136): `shuffles` label permutations drawn HERE, each scored by the real `score_plants`,
    the harness's AUCs judged against the closed-form permutation null (`shuffle_control.null_conformance`).
    Then, only if the harness passes, the TRUE AUCs' permutation p-values — symbols permuted within plant
    level among symbols with a good cell, raw and standardised max-T — the reading addendum 510 took from
    one shuffle."""
    from adaptive_apex.research import shuffle_control as sc
    k = sc.DEFAULT_SHUFFLES if shuffles is None else int(shuffles)
    lab = truth_labels()
    bad0 = np.array([lab.get(x["symbol"], "?") != "genuine" for x in rows])
    good = np.array([x["sr_is"] > 0.3 for x in rows]); gidx = np.where(good)[0]
    values = {pr: [rows[i][pr] for i in gidx] for pr in PREDICTORS}
    rng = np.random.default_rng([int(seed), 136])

    def through_harness(perms):
        aucs = {pr: [] for pr in PREDICTORS}; reported = []
        for perm in perms:
            res = score_plants(rows, "shuffle-truth", perm=perm)
            for pr in PREDICTORS:
                aucs[pr].append(res["auc_spurious_or_decay_vs_genuine"].get(pr))
            g = res["by_label_good"]; reported.append(g["spurious"]["n"] + g["decay"]["n"])
        return aucs, reported

    perms = [rng.permutation(len(rows)) for _ in range(k)]
    n_pos = [int(bad0[p][gidx].sum()) for p in perms]
    aucs, reported = through_harness(perms)
    control = sc.null_conformance(aucs, n_pos, values, expected_n_pos=reported)
    out = {"control": control, "plant_result": control["verdict"]}
    if control["verdict"] != "RED":
        out["true_auc_pvalues"] = "WITHHELD: the harness failed its own control, so its null is not evidence"
        return out
    # The inferential null. A truth label belongs to a SYMBOL and a symbol carries up to four good cells, so
    # the exchangeable unit is the symbol (Hemerik & Goeman 2018: the permutations must form a group that
    # respects the null's exchangeability); and the two plant levels have different base rates, so symbols
    # are permuted WITHIN level. Only symbols with a good cell take part: the question is about the cells
    # that look good, and whether a cell looks good depends on its truth.
    by_level = {}
    for i in gidx:
        by_level.setdefault(rows[i]["level"], {}).setdefault(rows[i]["symbol"], []).append(int(i))
    within, w_pos = [], []
    for _ in range(k):
        p = np.arange(len(rows))
        for lvl in sorted(by_level):
            syms = sorted(by_level[lvl]); tgt = [syms[j] for j in rng.permutation(len(syms))]
            for s, t in zip(syms, tgt):
                p[by_level[lvl][s]] = by_level[lvl][t][0]      # any row of the target symbol carries its label
        within.append(p); w_pos.append(int(bad0[p][gidx].sum()))
    null_w, _ = through_harness(within)
    true = score_plants(rows, None)["auc_spurious_or_decay_vs_genuine"]
    n_true = int(bad0[gidx].sum())
    sd_true = {pr: sc.mw_null_sd(values[pr], n_true) for pr in PREDICTORS}
    sd_null = {pr: [sc.mw_null_sd(values[pr], n) for n in w_pos] for pr in PREDICTORS}
    pv = sc.max_t_pvalues({pr: true[pr] for pr in PREDICTORS}, null_w, true_sd=sd_true, null_sd=sd_null)
    pv["unit"] = "symbol, within plant level, among symbols with a good cell"
    pv["symbols"] = {lvl: len(v) for lvl, v in sorted(by_level.items())}
    out["true_auc_pvalues"] = pv
    return out


# ---------------------------------------------------------------- leg B
def cache_series(inst):
    p = REPO / "data" / "cache" / f"{inst.replace('.', '_')}_daily.csv"
    rows = p.read_text(encoding="utf-8").splitlines()[1:]
    return [(l.split(",")[0], float(l.split(",")[1])) for l in rows if l and float(l.split(",")[1]) > 0]


def run_real():
    rng = np.random.default_rng(1); out = []
    for inst, fam in REAL_CELLS:
        if fam not in rs.SINGLE or fam not in rs.GRIDS:
            out.append({"instrument": inst, "family": fam, "skipped": "no single rule or grid"}); continue
        series = cache_series(inst); n = len(series); dev_n = int(n * 0.75)
        cls = "crypto" if inst.endswith(".CC") else ("fx" if inst.endswith(".FOREX") else "equity")
        cost = lb.CLASS_COST.get(cls, lb.DEFAULT_COST) if hasattr(lb, "CLASS_COST") else lb.DEFAULT_COST
        x = cell_predictors(series, fam, dev_n, cost, rng); x.update({"instrument": inst, "family": fam, "n_bars": n}); out.append(x)
        print(f"  {inst:14s} {fam:18s} dev {x['sr_is']:+5.2f} hold {x['sr_oos']:+5.2f} shortfall {x['shortfall']:+5.2f}  span {x['log_span']:+5.2f} best+{x['dev_best']:4.2f} sub {x['subset_std']:.2f} drop {x['drop_top']:.2f} trades {x['trades']}", flush=True)
    return out


# ---------------------------------------------------------------- leg C
def e_process_days(x, mu0, sigma, alpha=0.05, cap=0.5):
    """One-sided betting e-process against H0: mean >= mu0 (Waudby-Smith & Ramdas, predictable plug-in bet);
    returns the first index at which E >= 1/alpha, or None."""
    E = 1.0
    for t, xi in enumerate(x, 1):
        lam = min(math.sqrt(2 * math.log(1 / alpha) / (t * math.log(1 + t))) / sigma, cap / sigma)
        E *= max(1e-12, 1 + lam * (mu0 - xi))
        if E >= 1 / alpha:
            return t
    return None


def run_monitor(reps, seed):
    rng = np.random.default_rng(seed); sigma = 0.01; horizon = 500; out = {}
    for sr in (1.0, 0.5):
        mu = sr * sigma / math.sqrt(ANN); mu0 = 0.5 * mu
        for kind in ("intact", "dies_at_once", "half_life_100"):
            flags = []
            for _ in range(reps):
                e = rng.standard_t(5, horizon) / math.sqrt(5 / 3) * sigma
                if kind == "intact":
                    m = np.full(horizon, mu)
                elif kind == "dies_at_once":
                    m = np.zeros(horizon)
                else:
                    m = mu * 0.5 ** (np.arange(horizon) / 100.0)
                flags.append(e_process_days(e + m, mu0, sigma))
            fl = [f for f in flags if f is not None]
            out[f"sr{sr}_{kind}"] = {"flag_rate_500": len(fl) / reps, "median_days_to_flag": float(np.median(fl)) if fl else None,
                                     "p75_days_to_flag": float(np.percentile(fl, 75)) if fl else None}
            print(f"  dev SR {sr:3.1f} {kind:14s} flagged within 500 bars {len(fl)/reps*100:5.1f}%  median bars {out[f'sr{sr}_{kind}']['median_days_to_flag']}", flush=True)
    return out


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("cmd", choices=["plants", "real", "monitor", "score"])
    ap.add_argument("--seed", type=int, default=20261002)
    ap.add_argument("--reps", type=int, default=500)
    # CL-134: the 2026-10-02 store (addendum 510's record) was drawn under the salted seed and is kept;
    # the default is the re-run under `cell_seed_entropy`, which `read_store` will not mix with it.
    ap.add_argument("--store", default="data/plants/decay_predictors_cl134_20261008.jsonl")
    ap.add_argument("--plant", choices=["shuffle-truth"], default=None)
    ap.add_argument("--shuffles", type=int, default=None, help="CL-136: label permutations for the plant's control")
    ap.add_argument("--artifact", default=None)
    a = ap.parse_args(argv)
    try:
        sys.stdout.reconfigure(encoding="utf-8")
    except (AttributeError, ValueError):
        pass
    store = Path(a.store)
    if a.cmd == "plants":
        run_plants(store, a.seed); return 0
    if a.cmd == "real":
        rows = run_real()
        if a.artifact:
            Path(a.artifact).write_text(json.dumps({"real_cells": rows}, indent=2), encoding="utf-8")
        return 0
    if a.cmd == "monitor":
        res = run_monitor(a.reps, a.seed)
        if a.artifact:
            Path(a.artifact).write_text(json.dumps({"monitor": res, "reps": a.reps}, indent=2), encoding="utf-8")
        return 0
    rows = [json.loads(l) for l in store.read_text(encoding="utf-8").splitlines()]
    res = score_plants(rows, a.plant)
    print(json.dumps(res, indent=2))
    if a.plant == "shuffle-truth":
        # CL-136: the one legacy shuffle above is printed as a READING. Its old verdict (largest |AUC - 0.5|
        # against 0.12) failed a correct harness 30.4-30.7% of the time; the verdict is now the control's.
        aucs = [v for v in res["auc_spurious_or_decay_vs_genuine"].values() if v is not None]
        worst = max(abs(v - 0.5) for v in aucs) if aucs else 0.0
        res["legacy_single_shuffle_largest_dev"] = worst
        ctl = shuffle_truth_control(rows, a.seed, a.shuffles)
        c = ctl["control"]
        print(f"\nlegacy single shuffle (a reading, not a verdict): largest |AUC - 0.5| {worst:.3f}")
        for g, v in c["groups"].items():
            print(f"  {g:22s} mean AUC {v['mean_auc']:.4f}  mean z {v['mean_z']:+.3f} (|t| {v['t_mean']:.2f})  "
                  f"var z {v['var_z']:.3f} (|t| {v['t_var']:.2f})" + ("  <- FLAG" if v["flag"] else ""))
        for pr_, v in c["pairs"].items():
            if v["flag"]:
                print(f"  JOINT {pr_}: r {v['r']:+.3f} vs midrank r {v['expected_r']:+.3f}  <- FLAG")
        print(f"PLANT shuffle-truth: {c['shuffles']} shuffles through the real score path, {c['tests']} tests at "
              f"family-wise {c['alpha_fw']} (|t| > {c['critical_z']:.2f}), count mismatches {c['count_mismatch']} -> "
              + ("RED (the harness scores a shuffle as the null requires)" if c["verdict"] == "RED" else "GREEN: FIX THE HARNESS"))
        pv = ctl["true_auc_pvalues"]
        if isinstance(pv, dict):
            print(f"TRUE AUCs, permuted by {pv['unit']} {pv['symbols']} ({pv['draws']} draws; standardised max-T, "
                  f"95% of the null max {pv['null_q95_of_max']:.2f}):")
            for pr, v in pv["predictors"].items():
                print(f"  {pr:11s} AUC {v['auc']:.3f}  p raw {v['p_raw']:.3f}  p max-T {v['p_max_t']:.3f}")
        else:
            print(pv)
        res["shuffle_control"] = c; res["true_auc_pvalues"] = pv
        res["plant_result"] = ctl["plant_result"]
    if a.artifact:
        Path(a.artifact).parent.mkdir(parents=True, exist_ok=True)
        Path(a.artifact).write_text(json.dumps({"seed": a.seed, "plant": a.plant, "plants": res}, indent=2, sort_keys=True), encoding="utf-8")
    return 0


if __name__ == "__main__":
    sys.exit(main())
