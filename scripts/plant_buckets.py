r"""Planted-control validation at BOTH levels the fabric hands creation: single
instruments (cells) AND fabric-style buckets of instruments that behave alike.

    python scripts/plant_buckets.py generate --seed 20261001
    python scripts/plant_buckets.py judge    --seed 20261001 --level A      (96 cells, resumable)
    python scripts/plant_buckets.py judge    --seed 20261001 --level B      (96 cells, resumable)
    python scripts/plant_buckets.py evaluate --seed 20261001 [--plant-bucket-leak]
    python scripts/plant_buckets.py score    --seed 20261001 --artifact artifacts/planted_buckets.json

WHY (Hussain, 2026-10-01): "why are we only looking at single instruments when
our fabric also passes buckets? ... creation may forget but what about yourself?
... it has to be at a bucket and single instrument level right?" Addendum 454's
plants were single-instrument because the judge judges cells. The fabric hands
creation BUCKETS (P-R33: instruments with identical decisive presence profiles
across families, "behave alike for the hunt"), and creation forgets the bucket
on arrival (CL-45 pooled fit never run, CL-46 the seam folds family x instrument
away, CL-35 breadth unmeasured). My own plants, `mc_discrimination` and
`mc_edge_hunting` repeated the omission — instruments drawn independently —
which overstates effective bets and hides what pooling would find. This replant
seals truth at BOTH levels and requires the nulls to agree across them.

PLANT DESIGN (a priori, every number stated)
============================================
Level A — 24 single instruments, exactly 454's plan (NULL x6; DRIFT 0.25/0.5/1.0
          x3 each; DECAY x3; TREND x6), regenerated under THIS seed so both levels
          are born in one sealed act.
Level B — 8 buckets x 6 members = 48 instruments. Members share a common factor:
            r_m = sigma_m * ( sqrt(rho) * F + sqrt(1-rho) * e_m ),   rho = 0.3
          F and e_m are block bootstraps (L=20) of real demeaned daily series, each
          scaled to unit sigma (never re-centred), so corr(r_m, r_k) = rho in expectation. rho=0.3 is
          the cross-instrument value `mc_discrimination` / `mc_edge_hunting` used —
          a priori; the estate has measured within-family 0.73 and nothing across
          instruments. With equal sigmas the equal-weight basket's vol is
          sigma * sqrt(rho + (1-rho)/6) = 0.645 sigma, so a per-member drift of
          Sharpe s becomes a basket Sharpe of s / 0.645 = 1.55 s.
  B-NULL    x2  correlated noise, no edge — must FAIL at both levels
  B-PREMIUM x2  every member drift Sharpe 0.40 (cell power ~20%: CL-65) — the
                basket carries ~0.62 and should be seen by the hold route
  B-TREND   x2  ONE shared sign-persistent drift (persistence 120 bars, |mu| sized
                so a perfect follower earns Sharpe 1.0 per member) — a follower on
                the basket sees Sharpe ~1.55 at perfect following, a cell ~1.0
  B-MIXED   x1  3 members drift 0.6, 3 members null — the bucket may pass and the
                attribution must say WHICH half carries it
  B-ONE     x1  5 members null, 1 member drift Sharpe 1.5 — a bucket verdict that
                calls this a bucket-wide edge is averaging one instrument's edge
                into a pass; CONCENTRATION must flag it
Truth is sealed per instrument AND per bucket (one sha256 in the manifest). The
judge and evaluate phases read symbols and bucket MEMBERSHIP only, never class.

WHAT RUNS
=========
  judge     the REAL `loop_background.judge_survivor` on every (instrument,
            family): level A x 4 families, level B members x 2 families
            (ts_momentum, breakout). KC4 pool and verdict stores redirected to
            `data/plants/scratch_<seed>_<level>/` — the estate's registry is
            never touched (hash checked by `score`). Resumable by done-keys.
  evaluate  the estate has NO bucket judge, so the bucket statistics are the hold
            route's own two statistical doors applied to the BASKET, stated as
            stand-ins: PSR >= 0.95 at threshold 0 AND MinTRL <= holdout n (the
            doors the BH-* candidates face; drawdown, cost and SPA are NOT
            applied here — stated). Four bucket statistics per bucket:
              hold      equal-weight basket of members' buy-and-hold holdout returns
              timing    basket of members' returns under the family DEFAULT candidate
              pooled    the candidate chosen on the POOLED DEV basket (dev only —
                        legitimate, CL-45's experiment), then the basket holdout
              attribution  per-member holdout Sharpe and share of the basket's
                        holdout mean; CONCENTRATION = largest member share
              alpha     basket timing return regressed on basket buy-and-hold
                        (holdout): alpha t-stat — the factor-adjusted figure the
                        narrowed KC1 row asks for
            Holdout split and label filter are the judge's own (0.75 by count of
            labelled bars; members intersected on date).
  score     opens the truth, verifies the hash, joins cell verdicts and bucket
            evaluations to classes, and prints both levels side by side with the
            cross-level check: every B-NULL must fail at both levels; B-ONE must
            read concentrated; the leak plant must raise the bucket pass rate.

HARNESS PLANTS (must go RED)
============================
  --plant-bucket-leak full     the pooled candidate chosen on dev + holdout (CL-58's
                               leak as first written). FOUND MILD on the first run:
                               8/16 passes both ways, because the dev window is 75%
                               of the series and the grids hold 4 and 9 candidates.
  --plant-bucket-leak holdout  the leak at full strength: candidate chosen on the
                               scored window alone. The pooled pass rate and mean
                               holdout Sharpe must rise above the honest run's.
  B-ONE / B-ONE-STRONG are the plants for attribution: a bucket statistic that
  PASSES must be flagged CONCENTRATED by leave-one-out (the basket without its
  largest contributor fails), and no passing premium/trend bucket may be. The
  share and abs concentration readings are kept as readings only — at 1,100
  holdout bars both are noise-dominated (B-ONE abs 0.49, a null 0.58; stated).
  B-NULL at bucket level must pass <= 1 of 2 per statistic, else the statistic is
  averaging noise (two buckets is the floor the budget allows; stated).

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

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import scripts.plant_strategies as ps  # noqa: E402  — generators and constants, imported not copied
from adaptive_apex.research.stepping_view import StepView as _StepView  # F199 / CL-851 (a)  # noqa: E402
from adaptive_apex.governance.locked_append import open_append

REPO = ps.REPO
PLANTS = ps.PLANTS
N_BARS, DEV_N, BLOCK, ANN, END = ps.N_BARS, ps.DEV_N, ps.BLOCK, ps.ANN, ps.END
RHO = 0.3
MEMBERS = 6
FAMILIES = {"A": list(ps.DEFAULT_FAMILIES), "B": ["ts_momentum", "breakout"]}
BUCKET_PLAN = ([("B-NULL", {})] * 2
               + [("B-PREMIUM", {"sharpe": 0.40})] * 2
               + [("B-TREND", {"persistence": 120, "sharpe_perfect": 1.0})] * 2
               + [("B-MIXED", {"sharpe": 0.6, "n_with_edge": 3})]
               + [("B-ONE", {"sharpe": 1.5, "n_with_edge": 1})]
               # appended 2026-10-01 AFTER the first evaluation, at the END of the plan so
               # the first 72 series are byte-identical (same rng draws in the same order;
               # verified by hashing the series directory before and after): at 1.5 the
               # B-ONE basket never reached a pass (hold PSR 0.72, expected ~0.79 a priori),
               # so the averaging-one-edge-into-a-pass mechanism was never exercised. 3.0
               # sizes the basket at 3.0/6/0.645 = 0.78 Sharpe, PSR ~0.95 at 1,100 bars.
               + [("B-ONE-STRONG", {"sharpe": 3.0, "n_with_edge": 1})])
PSR_BAR = 0.95


# ---------------------------------------------------------------- generate
def _std_boot(rng, base, n):
    """Unit-scale bootstrap of a demeaned REAL series. Scaled by the base's own
    sigma, NOT re-centred on the sample: re-centring would hand every null a
    full-series mean of exactly zero, an easier null than any real series."""
    return ps._boot(rng, base, n) / (float(base.std()) or 1e-12)


def generate(seed):
    rng = np.random.default_rng(seed)
    bases = ps._bases()
    (PLANTS / "series").mkdir(parents=True, exist_ok=True)
    dates = ps._bdays(N_BARS, END)
    truth = {"instruments": {}, "buckets": {}}
    symbols_a, buckets = [], {}

    def fresh_code():
        c = ps._code(rng)
        while c in truth["instruments"]:
            c = ps._code(rng)
        return c

    def write(code, r, cls, params, sigma, bucket=None, level="A"):
        px = 100.0 * np.exp(np.cumsum(r))
        sym = f"PLANT-{code}.US"
        (PLANTS / "series" / f"{code}.csv").write_text(
            "date,value\n" + "\n".join(f"{d},{v:.6f}" for d, v in zip(dates, px)), encoding="utf-8")
        truth["instruments"][code] = {"class": cls, "params": params, "sigma": sigma,
                                      "symbol": sym, "level": level, "bucket": bucket}
        return sym

    # Level A — 454's plan, regenerated under this seed (same generator code)
    for cls, params in ps.PLAN:
        code = fresh_code()
        base = bases[rng.integers(0, len(bases))]
        sigma = float(base.std())
        r = ps._boot(rng, base, N_BARS)
        if cls == "DRIFT":
            r = r + params["sharpe"] * sigma / math.sqrt(ANN)
        elif cls == "DECAY":
            dec = np.ones(N_BARS)
            dec[params["from_bar"]:] = 0.5 ** (np.arange(N_BARS - params["from_bar"]) / params["half_life"])
            r = r + params["sharpe"] * sigma / math.sqrt(ANN) * dec
        elif cls == "TREND":
            mu = params["sharpe_perfect"] * sigma / math.sqrt(ANN)
            sign = np.empty(N_BARS); s = 1.0
            for t in range(N_BARS):
                if rng.random() < 1.0 / params["persistence"]:
                    s = -s
                sign[t] = s
            r = r + mu * sign
        symbols_a.append(write(code, r, cls, params, sigma))

    # Level B — buckets with a common factor
    for b_idx, (cls, params) in enumerate(BUCKET_PLAN):
        bucket_id = f"BKT-{b_idx + 1:02d}"
        F = _std_boot(rng, bases[rng.integers(0, len(bases))], N_BARS)
        shared_sign = None
        if cls == "B-TREND":
            shared_sign = np.empty(N_BARS); s = 1.0
            for t in range(N_BARS):
                if rng.random() < 1.0 / params["persistence"]:
                    s = -s
                shared_sign[t] = s
        with_edge = set()
        if cls in ("B-MIXED", "B-ONE", "B-ONE-STRONG"):
            with_edge = set(rng.choice(MEMBERS, params["n_with_edge"], replace=False).tolist())
        members = []
        for m in range(MEMBERS):
            code = fresh_code()
            base = bases[rng.integers(0, len(bases))]
            sigma = float(base.std())
            e = _std_boot(rng, base, N_BARS)
            r = sigma * (math.sqrt(RHO) * F + math.sqrt(1.0 - RHO) * e)
            mcls, mparams = "NULL", {}
            if cls == "B-PREMIUM":
                r = r + params["sharpe"] * sigma / math.sqrt(ANN); mcls, mparams = "DRIFT", {"sharpe": params["sharpe"]}
            elif cls == "B-TREND":
                mu = params["sharpe_perfect"] * sigma / math.sqrt(ANN)
                r = r + mu * shared_sign; mcls, mparams = "TREND", dict(params, shared=True)
            elif cls in ("B-MIXED", "B-ONE", "B-ONE-STRONG") and m in with_edge:
                r = r + params["sharpe"] * sigma / math.sqrt(ANN); mcls, mparams = "DRIFT", {"sharpe": params["sharpe"]}
            members.append(write(code, r, mcls, mparams, sigma, bucket=bucket_id, level="B"))
        truth["buckets"][bucket_id] = {"class": cls, "params": params, "members": members,
                                       "members_with_edge": sorted(members[i] for i in with_edge) if with_edge else
                                       (members if cls in ("B-PREMIUM", "B-TREND") else []),
                                       "rho": RHO}
        buckets[bucket_id] = members

    truth_json = json.dumps(truth, indent=2, sort_keys=True)
    (PLANTS / f"bucket_truth_{seed}.json").write_text(truth_json, encoding="utf-8")
    manifest = {"seed": seed, "level_A_symbols": symbols_a, "buckets": buckets,
                "n_bars": N_BARS, "dev_n": DEV_N, "rho": RHO,
                "truth_sha256": hashlib.sha256(truth_json.encode("utf-8")).hexdigest(),
                "sealed": "judge/evaluate read this manifest only (symbols and membership, never class); "
                          "the truth is opened by `score` and its hash checked"}
    (PLANTS / f"bucket_manifest_{seed}.json").write_text(json.dumps(manifest, indent=2), encoding="utf-8")
    n_b = sum(len(v) for v in buckets.values())
    print(f"planted level A {len(symbols_a)} series + level B {len(buckets)} buckets x {MEMBERS} = {n_b} series; "
          f"truth sealed sha256={manifest['truth_sha256'][:16]}…")


# ---------------------------------------------------------------- judge
def _manifest(seed):
    return json.loads((PLANTS / f"bucket_manifest_{seed}.json").read_text(encoding="utf-8"))


def _code_of(sym):
    return sym.split("-")[1].split(".")[0]


def judge(seed, level, families):
    import scripts.loop_background as lb
    import scripts.run_specifications as rs
    from adaptive_apex.runtime.regime_estimator import filtered_labels
    man = _manifest(seed)
    symbols = man["level_A_symbols"] if level == "A" else [s for ms in man["buckets"].values() for s in ms]
    scratch = PLANTS / f"scratch_{seed}_{level}"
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
    out = PLANTS / f"bucket_verdicts_{seed}_{level}.jsonl"
    leaks = 0
    done = set()
    if out.exists():
        for l in out.read_text(encoding="utf-8").splitlines():
            if l.strip():
                r = json.loads(l); done.add((r["symbol"], r["family"]))
    for sym in symbols:
        code = _code_of(sym)
        series = ps._series(code)
        labels = None
        for fam in families:
            if (sym, fam) in done:
                continue
            if labels is None:
                labels = filtered_labels([{"ts": d, "close": p} for d, p in series])
            _, cand = rs.GRIDS[fam]
            fn = rs.SINGLE[fam]; pos = 0; flips = 0; n = 0
            for i in range(rs.WARMUP, len(series)):
                nxt = fn(_StepView(series, i), i, cand, pos); flips += (nxt != pos); pos = nxt; n += 1
            trips = (flips / n) if n else 0.0
            sid = f"S-PLANT{level}-{code}-{fam[:6].upper()}"
            # CL-85 (F22, 2026-10-09): refuse and record any write outside
            # the scratch, from any module, for the duration of the judge call.
            write_fence.arm([scratch, tempfile.gettempdir()])
            try:
                final, row = lb.judge_survivor(sid, fam, sym, series, labels, lb.DEFAULT_COST, trips, cand,
                                               END.isoformat(), set(), "planted control (bucket replant)",
                                               interval="1d", bars_per_year=252, capture_per_trip_bps=None)
                rec = {"symbol": sym, "family": fam, "level": level, "candidate": cand, "final": bool(final),
                       "judgement": row.get("judgement"), "g1_state": row.get("g1_state"),
                       "g1_doors": row.get("g1_doors"), "kc4_pass": row.get("kc4_pass"),
                       "kc4_spa_p": row.get("kc4_spa_p"), "g2": row.get("g2_creation_score"),
                       "effective_trials": row.get("effective_trials")}
            except Exception as exc:   # noqa: BLE001 — a raise IS a verdict here
                rec = {"symbol": sym, "family": fam, "level": level, "candidate": cand, "final": False,
                       "judgement": f"RAISED {type(exc).__name__}: {str(exc)[:160]}"}
            finally:
                fence = write_fence.disarm()
            rec["hermetic"] = fence["hermetic"]
            if not fence["hermetic"]:
                leaks += 1
                rec["fence_refused"] = fence["refused"][:20]
                rec["fence_unmediated"] = fence["unmediated"][:20]
                print(f"  NOT HERMETIC: {(fence['refused'] or fence['unmediated'])[:2]}", flush=True)
            with open_append(out, "a", encoding="utf-8") as fh:
                fh.write(json.dumps(rec, sort_keys=True) + "\n")
            print(f"[{level}] {sym:16s} {fam:14s} -> {'PASS' if rec['final'] else 'fail'} {rec['judgement']}", flush=True)
    print(f"[{level}] judge phase complete: {len(symbols) * len(families)} cells on record", flush=True)
    if leaks:
        print(f"[{level}] WRITE FENCE: {leaks} cell(s) NOT hermetic (CL-85)", flush=True)
    return leaks


# ---------------------------------------------------------------- evaluate
def _labelled_dated(rs, lb, sym, series, labels, fam, params, cost):
    """The judge's own alignment: returns from WARMUP, kept only on labelled bars."""
    net = rs.single_returns({sym: series}, fam, params, cost)
    dated = [(series[i][0], net[i - rs.WARMUP]) for i in range(rs.WARMUP, len(series))]
    return [(d, r) for d, r in dated if d in labels]


def _hold_dated(rs, series, labels):
    dated = [(series[i][0], math.log(series[i][1] / series[i - 1][1])) for i in range(rs.WARMUP, len(series))]
    return [(d, r) for d, r in dated if d in labels]


def _basket(member_dated):
    """Equal-weight basket on the intersection of dates, in date order."""
    maps = [dict(d) for d in member_dated]
    common = sorted(set.intersection(*(set(m) for m in maps)))
    return [(d, sum(m[d] for m in maps) / len(maps)) for d in common]


def _doors(lb, held):
    """The hold route's two statistical doors on a holdout: PSR>=0.95 at 0 and MinTRL<=n."""
    from adaptive_apex.research.deflated_sharpe import minimum_track_record_length, probabilistic_sharpe
    n = len(held)
    sr = lb.sharpe(held)
    sk, ku = lb.moments(held)
    try:
        psr = probabilistic_sharpe(sharpe=sr, threshold=0.0, observations=n, skewness=sk, kurtosis=ku)
    except Exception as exc:   # noqa: BLE001
        psr = None
    if sr <= 0:
        mintrl = float("inf")
    else:
        try:
            mintrl = minimum_track_record_length(sharpe=sr, threshold=0.0, skewness=sk, kurtosis=ku)
        except Exception:   # noqa: BLE001
            mintrl = float("inf")
    passed = (psr is not None and psr >= PSR_BAR) and (mintrl <= n)
    return {"n": n, "sharpe_ann": sr * math.sqrt(ANN), "psr": psr,
            "mintrl": None if math.isinf(mintrl) else mintrl, "pass": bool(passed)}


def _loo(lb, member_dated, dev_n):
    """Leave-one-out: the basket's holdout doors WITHOUT the member that contributed
    the largest holdout mean. A bucket that passes and whose LOO basket fails is
    CONCENTRATED — one instrument's edge averaged into a bucket-wide pass. Bounded,
    decision-relevant, and only meaningful where the full basket passes."""
    maps = [dict(d) for d in member_dated]
    common = sorted(set.intersection(*(set(m) for m in maps)))[dev_n:]
    means = [sum(m[d] for d in common) / len(common) for m in maps]
    drop = max(range(len(maps)), key=lambda i: means[i])
    rest = [m for i, m in enumerate(maps) if i != drop]
    held = [sum(m[d] for m in rest) / len(rest) for d in common]
    out = _doors(lb, held); out["dropped_member_index"] = drop
    return out


def _concentration(member_means):
    """Two readings of how much of a basket one member carries.
    share:  largest member contribution / basket mean — the natural share, but
            UNBOUNDED when the basket mean is near zero (stated; it printed 9.25).
    abs:    largest positive contribution / sum of |contributions| — bounded in
            [0, 1]; 1/6 = 0.167 when six members carry equally. The a-priori flag
            is abs > 0.5: one member carrying more than every other combined."""
    vals = list(member_means.values())
    tot = sum(vals); tot_abs = sum(abs(v) for v in vals)
    top = max(vals) if vals else 0.0
    return {"share": (top / tot) if tot > 0 else None,
            "abs": (max(top, 0.0) / tot_abs) if tot_abs > 0 else None}


def _alpha_t(y, x):
    """OLS y = a + b x; returns (alpha_ann, t_alpha, beta)."""
    y = np.asarray(y); x = np.asarray(x); n = len(y)
    X = np.column_stack([np.ones(n), x])
    beta, *_ = np.linalg.lstsq(X, y, rcond=None)
    resid = y - X @ beta
    s2 = float(resid @ resid) / max(n - 2, 1)
    cov = s2 * np.linalg.inv(X.T @ X)
    se_a = math.sqrt(max(cov[0, 0], 1e-30))
    return float(beta[0]) * ANN, float(beta[0] / se_a), float(beta[1])


def evaluate(seed, plant_leak):
    """plant_leak: None (honest: candidate on the pooled DEV only), "full" (CL-58's
    leak as first written: chosen on dev + holdout — mild, because the dev window is
    75% of the series and the grids hold 4 and 9 candidates) or "holdout" (the leak
    at full strength: chosen on the scored window alone)."""
    import scripts.loop_background as lb
    import scripts.run_specifications as rs
    from adaptive_apex.runtime.regime_estimator import filtered_labels
    man = _manifest(seed)
    cost = lb.DEFAULT_COST
    results = {}
    for bucket_id, members in man["buckets"].items():
        series = {s: ps._series(_code_of(s)) for s in members}
        labels = {s: filtered_labels([{"ts": d, "close": p} for d, p in series[s]]) for s in members}
        hold = _basket([_hold_dated(rs, series[s], labels[s]) for s in members])
        dev_n = int(len(hold) * 0.75)
        hold_held = [r for _, r in hold[dev_n:]]
        hold_members = [_hold_dated(rs, series[s], labels[s]) for s in members]
        res = {"members": members, "n_basket_bars": len(hold), "dev_n": dev_n,
               "hold": _doors(lb, hold_held), "timing": {}, "pooled": {}, "attribution": {}, "alpha": {}, "loo": {}}
        res["loo"]["hold"] = _loo(lb, hold_members, dev_n)
        res["hold"]["concentrated"] = bool(res["hold"]["pass"] and not res["loo"]["hold"]["pass"])
        # per-member hold attribution
        member_hold = {s: dict(_hold_dated(rs, series[s], labels[s])) for s in members}
        held_dates = [d for d, _ in hold[dev_n:]]
        shares = {}
        basket_mean = float(np.mean(hold_held)) if hold_held else 0.0
        for s in members:
            v = [member_hold[s][d] for d in held_dates]
            shares[s] = {"sharpe_ann": lb.sharpe(v) * math.sqrt(ANN),
                         "share_of_basket_mean": (float(np.mean(v)) / len(members)) / basket_mean if basket_mean else None}
        conc = _concentration({s: float(np.mean([member_hold[s][d] for d in held_dates])) for s in members})
        res["attribution"]["hold"] = {"members": shares, "concentration": conc["share"], "concentration_abs": conc["abs"]}
        for fam in FAMILIES["B"]:
            grid, default = rs.GRIDS[fam]
            # timing under the family default
            tim_members = [_labelled_dated(rs, lb, s, series[s], labels[s], fam, default, cost) for s in members]
            tim = _basket(tim_members)
            tim_held = [r for _, r in tim[dev_n:]]
            res["timing"][fam] = _doors(lb, tim_held)
            res["loo"][f"timing:{fam}"] = _loo(lb, tim_members, dev_n)
            res["timing"][fam]["concentrated"] = bool(res["timing"][fam]["pass"] and not res["loo"][f"timing:{fam}"]["pass"])
            # pooled fit: candidate chosen on the POOLED DEV basket (or full series under the plant)
            best, best_sr, scored = default, -1e9, {}
            for params in grid:
                b = _basket([_labelled_dated(rs, lb, s, series[s], labels[s], fam, params, cost) for s in members])
                window = [r for _, r in (b if plant_leak == "full" else b[dev_n:] if plant_leak == "holdout" else b[:dev_n])]
                sr = lb.sharpe(window)
                scored[json.dumps(params, sort_keys=True)] = sr
                if sr > best_sr:
                    best, best_sr = params, sr
            pb_members = [_labelled_dated(rs, lb, s, series[s], labels[s], fam, best, cost) for s in members]
            pb = _basket(pb_members)
            pb_held = [r for _, r in pb[dev_n:]]
            d = _doors(lb, pb_held)
            res["loo"][f"pooled:{fam}"] = _loo(lb, pb_members, dev_n)
            d["concentrated"] = bool(d["pass"] and not res["loo"][f"pooled:{fam}"]["pass"]); d["candidate"] = best; d["chosen_on"] = {None: "pooled dev only", "full": "FULL SERIES (LEAK PLANT, mild)", "holdout": "HOLDOUT ONLY (LEAK PLANT, strongest)"}[plant_leak]
            res["pooled"][fam] = d
            # attribution of the pooled basket's holdout to members
            mem = {s: dict(_labelled_dated(rs, lb, s, series[s], labels[s], fam, best, cost)) for s in members}
            pdates = [dd for dd, _ in pb[dev_n:]]
            pmean = float(np.mean(pb_held)) if pb_held else 0.0
            msh = {}
            for s in members:
                v = [mem[s][dd] for dd in pdates]
                msh[s] = {"sharpe_ann": lb.sharpe(v) * math.sqrt(ANN),
                          "share_of_basket_mean": (float(np.mean(v)) / len(members)) / pmean if pmean else None}
            conc = _concentration({s: float(np.mean([mem[s][dd] for dd in pdates])) for s in members})
            res["attribution"][fam] = {"members": msh, "concentration": conc["share"], "concentration_abs": conc["abs"]}
            # alpha of the pooled timing basket on the hold basket, holdout only
            hmap = dict(hold)
            y = [r for dd, r in pb[dev_n:] if dd in hmap]; x = [hmap[dd] for dd, _ in pb[dev_n:] if dd in hmap]
            if len(y) > 10:
                a, t, b_ = _alpha_t(y, x)
                res["alpha"][fam] = {"alpha_ann": a, "t_alpha": t, "beta": b_, "n": len(y)}
        results[bucket_id] = res
        print(f"{bucket_id}: hold SR {res['hold']['sharpe_ann']:+.2f} PSR {res['hold']['psr'] or 0:.2f} {'PASS' if res['hold']['pass'] else 'fail'} | "
              + " | ".join(f"{f} default {res['timing'][f]['sharpe_ann']:+.2f}{'P' if res['timing'][f]['pass'] else 'f'} "
                           f"pooled {res['pooled'][f]['sharpe_ann']:+.2f}{'P' if res['pooled'][f]['pass'] else 'f'} "
                           f"conc {res['attribution'][f]['concentration_abs'] if res['attribution'][f]['concentration_abs'] is None else round(res['attribution'][f]['concentration_abs'], 2)}"
                           for f in FAMILIES["B"])
              + f" | hold LOO {'PASS' if res['loo']['hold']['pass'] else 'fail'}{' CONCENTRATED' if res['hold']['concentrated'] else ''}",
              flush=True)
    tag = {None: "honest", "full": "leak_full", "holdout": "leak_holdout"}[plant_leak]
    out = PLANTS / f"bucket_eval_{seed}_{tag}.json"
    out.write_text(json.dumps({"seed": seed, "plant_leak": plant_leak or "none", "psr_bar": PSR_BAR,
                               "doors": "PSR>=0.95 at 0 AND MinTRL<=n on the basket holdout (hold route stand-ins; drawdown, cost, SPA not applied)",
                               "buckets": results}, indent=2, sort_keys=True), encoding="utf-8")
    print(f"wrote {out}")


# ---------------------------------------------------------------- score
def score(seed, artifact):
    man = _manifest(seed)
    truth_txt = (PLANTS / f"bucket_truth_{seed}.json").read_text(encoding="utf-8")
    assert hashlib.sha256(truth_txt.encode("utf-8")).hexdigest() == man["truth_sha256"], "truth was altered after sealing"
    truth = json.loads(truth_txt)
    inst, bk = truth["instruments"], truth["buckets"]

    def cls_key(sym):
        t = inst[_code_of(sym)]
        return t["class"] if t["class"] != "DRIFT" else f"DRIFT_{t['params']['sharpe']}"

    out = {"seed": seed, "truth_sha256": man["truth_sha256"], "levels": {}}
    # ---- cell level, both levels
    for level in ("A", "B"):
        p = PLANTS / f"bucket_verdicts_{seed}_{level}.jsonl"
        rows = [json.loads(l) for l in p.read_text(encoding="utf-8").splitlines() if l.strip()] if p.exists() else []
        by = {}
        for r in rows:
            key = cls_key(r["symbol"]) if level == "A" else bk[inst[_code_of(r["symbol"])]["bucket"]]["class"]
            by.setdefault(key, []).append(r)
        table = {}
        for key, rs_ in sorted(by.items()):
            n = len(rs_); passed = sum(r["final"] for r in rs_)
            doors = {}
            for r in rs_:
                for d, s in (r.get("g1_doors") or {}).items():
                    doors[d] = doors.get(d, 0) + (s == "PASSED")
            table[key] = {"cells": n, "final_pass": passed, "final_pass_rate": passed / n if n else None,
                          "kc4_pass_rate": sum(bool(r.get("kc4_pass")) for r in rs_) / n if n else None,
                          "raised": sum(str(r.get("judgement", "")).startswith("RAISED") for r in rs_),
                          "door_pass_rates": {d: v / n for d, v in doors.items()}}
        out["levels"][level] = {"cells_on_record": len(rows), "by_class": table}
    # ---- bucket level
    evals = {}
    for tag in ("honest", "leak_full", "leak_holdout"):
        p = PLANTS / f"bucket_eval_{seed}_{tag}.json"
        if p.exists():
            evals[tag] = json.loads(p.read_text(encoding="utf-8"))["buckets"]
    cell_rows_b = {}
    p = PLANTS / f"bucket_verdicts_{seed}_B.jsonl"
    if p.exists():
        for l in p.read_text(encoding="utf-8").splitlines():
            if l.strip():
                r = json.loads(l); cell_rows_b.setdefault(inst[_code_of(r["symbol"])]["bucket"], []).append(r)
    bucket_table = {}
    for bid, bt in bk.items():
        h = evals.get("honest", {}).get(bid)
        cells = cell_rows_b.get(bid, [])
        row = {"class": bt["class"], "members_with_edge": len(bt["members_with_edge"]),
               "cell_pass": f"{sum(r['final'] for r in cells)}/{len(cells)}",
               "cell_kc4_pass": f"{sum(bool(r.get('kc4_pass')) for r in cells)}/{len(cells)}"}
        if h:
            row["hold"] = {k: h["hold"][k] for k in ("sharpe_ann", "psr", "mintrl", "pass", "n")}
            row["timing_default"] = {f: {"sharpe_ann": h["timing"][f]["sharpe_ann"], "pass": h["timing"][f]["pass"]} for f in FAMILIES["B"]}
            row["pooled_honest"] = {f: {"sharpe_ann": h["pooled"][f]["sharpe_ann"], "pass": h["pooled"][f]["pass"],
                                        "candidate": h["pooled"][f]["candidate"]} for f in FAMILIES["B"]}
            row["concentrated"] = {"hold": h["hold"]["concentrated"],
                                   **{f"timing:{f}": h["timing"][f]["concentrated"] for f in FAMILIES["B"]},
                                   **{f"pooled:{f}": h["pooled"][f]["concentrated"] for f in FAMILIES["B"]}}
            row["loo_pass"] = {k: v["pass"] for k, v in h["loo"].items()}
            row["concentration"] = {"hold": h["attribution"]["hold"]["concentration_abs"],
                                    **{f: h["attribution"][f]["concentration_abs"] for f in FAMILIES["B"]}}
            row["concentration_share_unbounded"] = {"hold": h["attribution"]["hold"]["concentration"],
                                                    **{f: h["attribution"][f]["concentration"] for f in FAMILIES["B"]}}
            # attribution check: do the members the truth says carry the edge carry the basket?
            edge = set(bt["members_with_edge"])
            if edge and len(edge) < MEMBERS:
                sh = h["attribution"]["hold"]["members"]
                edge_share = sum(sh[s]["share_of_basket_mean"] or 0 for s in edge)
                row["hold_share_carried_by_true_edge_members"] = edge_share
            row["alpha_t"] = {f: h["alpha"].get(f, {}).get("t_alpha") for f in FAMILIES["B"]}
        for tag in ("leak_full", "leak_holdout"):
            lk = evals.get(tag, {}).get(bid)
            if lk:
                row[f"pooled_{tag}"] = {f: {"sharpe_ann": lk["pooled"][f]["sharpe_ann"], "pass": lk["pooled"][f]["pass"]} for f in FAMILIES["B"]}
        bucket_table[bid] = row
    out["buckets"] = bucket_table

    # ---- cross-level checks and plants
    checks = {}
    nulls = [b for b, t in bk.items() if t["class"] == "B-NULL"]
    null_cell_pass = sum(r["final"] for b in nulls for r in cell_rows_b.get(b, []))
    null_bucket_pass = {}
    if "honest" in evals:
        for stat in ("hold", *[f"timing:{f}" for f in FAMILIES["B"]], *[f"pooled:{f}" for f in FAMILIES["B"]]):
            k = 0
            for b in nulls:
                e = evals["honest"][b]
                k += (e["hold"]["pass"] if stat == "hold" else
                      e["timing"][stat.split(":")[1]]["pass"] if stat.startswith("timing") else
                      e["pooled"][stat.split(":")[1]]["pass"])
            null_bucket_pass[stat] = f"{k}/{len(nulls)}"
    checks["B-NULL fails at BOTH levels"] = {"cell_passes": null_cell_pass, "bucket_passes": null_bucket_pass,
                                             "ok": null_cell_pass == 0 and all(v.startswith("0/") for v in null_bucket_pass.values())}
    if "honest" in evals:
        def stats(e):
            return {"hold": e["hold"], **{f"timing:{f}": e["timing"][f] for f in FAMILIES["B"]}, **{f"pooled:{f}": e["pooled"][f] for f in FAMILIES["B"]}}
        for cls in ("B-ONE", "B-ONE-STRONG"):
            for b, t in bk.items():
                if t["class"] != cls or b not in evals["honest"]:
                    continue
                st = stats(evals["honest"][b])
                passing = {k: v["pass"] for k, v in st.items() if v["pass"]}
                flagged = {k: v["concentrated"] for k, v in st.items() if v["pass"]}
                checks[f"{cls} ({b}): every bucket statistic that PASSES is flagged CONCENTRATED by leave-one-out"] = {
                    "passing": list(passing), "flagged": flagged,
                    "ok": (all(flagged.values()) if flagged else None),
                    "note": "None = the basket never passed at this planted size, so the mechanism was not exercised"}
        wide = {}
        for b, t in bk.items():
            if t["class"] in ("B-PREMIUM", "B-TREND") and b in evals["honest"]:
                for k, v in stats(evals["honest"][b]).items():
                    if v["pass"]:
                        wide[f"{b}:{k}"] = v["concentrated"]
        checks["bucket-wide edges that PASS are NOT flagged (LOO still passes)"] = {"flagged": {k: v for k, v in wide.items() if v}, "passing": len(wide),
                                                                                    "ok": not any(wide.values())}
    def rate(ev):
        k = n = 0
        for b in bk:
            if b in ev:
                for f in FAMILIES["B"]:
                    n += 1; k += ev[b]["pooled"][f]["pass"]
        return k / n if n else None
    def mean_sr(ev):
        v = [ev[b]["pooled"][f]["sharpe_ann"] for b in bk if b in ev for f in FAMILIES["B"]]
        return sum(v) / len(v) if v else None
    for tag, label in (("leak_full", "mild: dev+holdout"), ("leak_holdout", "strongest: holdout only")):
        if "honest" in evals and tag in evals:
            hr, lr = rate(evals["honest"]), rate(evals[tag])
            checks[f"leak plant ({label}): pooled pass rate and mean holdout Sharpe rise when the candidate sees the holdout"] = {
                "honest_pass_rate": hr, "leak_pass_rate": lr, "honest_mean_sr": mean_sr(evals["honest"]), "leak_mean_sr": mean_sr(evals[tag]),
                "ok": lr > hr}
    # the bucket sees what the cells cannot?
    seen = {}
    for b, t in bk.items():
        if t["class"] in ("B-PREMIUM", "B-TREND", "B-MIXED") and "honest" in evals:
            e = evals["honest"][b]; cells = cell_rows_b.get(b, [])
            seen[b] = {"class": t["class"], "cells": f"{sum(r['final'] for r in cells)}/{len(cells)}",
                       "hold": e["hold"]["pass"], "timing": {f: e["timing"][f]["pass"] for f in FAMILIES["B"]},
                       "pooled": {f: e["pooled"][f]["pass"] for f in FAMILIES["B"]}}
    checks["edge buckets: cells vs bucket"] = seen
    out["checks"] = checks
    out["stand_ins"] = ("the estate has no bucket judge; bucket doors are the hold route's PSR>=0.95 and MinTRL<=n on the "
                        "equal-weight basket holdout — drawdown, cost, SPA, g2 NOT applied; cell verdicts are the REAL judge")

    # ---- print
    for level in ("A", "B"):
        print(f"\nLEVEL {level} — the REAL judge, per cell ({out['levels'][level]['cells_on_record']} on record)")
        print(f"{'class':12s}{'cells':>6s}{'final':>7s}{'KC4':>7s}{'raised':>7s}   weakest doors")
        for k, v in out["levels"][level]["by_class"].items():
            weak = sorted(v["door_pass_rates"].items(), key=lambda kv: kv[1])[:3]
            print(f"{k:12s}{v['cells']:6d}{(v['final_pass_rate'] or 0)*100:6.0f}%{(v['kc4_pass_rate'] or 0)*100:6.0f}%{v['raised']:7d}   "
                  + ", ".join(f"{d} {p*100:.0f}%" for d, p in weak))
    print("\nBUCKET level — hold-route doors on the basket (stand-ins), honest")
    print(f"{'bucket':8s}{'class':11s}{'cells':>7s}  {'hold SR':>8s}{'PSR':>6s}{'pass':>5s}  "
          + "  ".join(f"{f[:6]} dflt/pooled" for f in FAMILIES["B"]) + "  conc(hold)  alpha_t")
    for bid, r in bucket_table.items():
        if "hold" not in r:
            print(f"{bid:8s}{r['class']:11s}{r['cell_pass']:>7s}  (no evaluation on record)"); continue
        print(f"{bid:8s}{r['class']:11s}{r['cell_pass']:>7s}  {r['hold']['sharpe_ann']:+8.2f}{(r['hold']['psr'] or 0):6.2f}{'PASS' if r['hold']['pass'] else 'fail':>5s}  "
              + "  ".join(f"{r['timing_default'][f]['sharpe_ann']:+.2f}{'P' if r['timing_default'][f]['pass'] else 'f'}/"
                          f"{r['pooled_honest'][f]['sharpe_ann']:+.2f}{'P' if r['pooled_honest'][f]['pass'] else 'f'}" + " " * 4 for f in FAMILIES["B"])
              + f"  {r['concentration']['hold'] if r['concentration']['hold'] is None else round(r['concentration']['hold'], 2)!s:>9}  "
              + "/".join(f"{(r['alpha_t'][f] or 0):+.1f}" for f in FAMILIES["B"]))
    print("\nCHECKS")
    for k, v in checks.items():
        print(f"  {k}: {json.dumps(v, default=str)[:300]}")
    if artifact:
        Path(artifact).parent.mkdir(parents=True, exist_ok=True)
        Path(artifact).write_text(json.dumps(out, indent=2, sort_keys=True, default=str), encoding="utf-8")
        print(f"\nartifact: {artifact}")


def main(argv=None) -> int:
    from adaptive_apex.governance.console import utf8_stdio
    utf8_stdio()
    ap = argparse.ArgumentParser()
    ap.add_argument("phase", choices=["generate", "judge", "evaluate", "score"])
    ap.add_argument("--seed", type=int, default=20261001)
    ap.add_argument("--level", choices=["A", "B"], default="A")
    ap.add_argument("--families", default=None)
    ap.add_argument("--plant-bucket-leak", choices=["full", "holdout"], default=None)
    ap.add_argument("--artifact", default=None)
    a = ap.parse_args(argv)
    try:
        sys.stdout.reconfigure(encoding="utf-8")
    except (AttributeError, ValueError):
        pass
    if a.phase == "generate":
        generate(a.seed)
    elif a.phase == "judge":
        fams = [f.strip() for f in a.families.split(",") if f.strip()] if a.families else FAMILIES[a.level]
        if judge(a.seed, a.level, fams):
            return 3                    # CL-85: a non-hermetic cell is on record
    elif a.phase == "evaluate":
        evaluate(a.seed, a.plant_bucket_leak)
    else:
        score(a.seed, a.artifact)
    return 0


if __name__ == "__main__":
    sys.exit(main())
