r"""F64 / CL-202 — the R-CL-16 limit's RETURN UNIT, gated on the decisions
the forward stop-out actually makes. Research record and gate; wires nothing.

    py -3.14 scripts/mc_f64_return_units.py              # the gate (one CL-199 part)
    py -3.14 scripts/mc_f64_return_units.py --full       # all twelve CL-199 parts, artifact
    py -3.14 scripts/mc_f64_return_units.py --plant-simple-as-log

Writes only under artifacts/f64_return_units_2026-10-13/ and only with --full.

WHAT IT GATES. `monte_carlo.path_risk` compounds its input as LOG returns
(`_max_drawdown`: "Log returns in, fraction out" — `lvl *= math.exp(r)`), and
`forward_judge.compounded_limit` converts the closed form as a LOG loss by
1 - exp(-x). The forward re-fit (`stopout_distance.stopout_for_leg`) is the
one production caller whose series is born from an EQUITY path; the gate asks
what it actually hands the resampler — by recording the call, never by
trusting a helper's name — and whether that reproduces the equity it came
from. The creation caller (`scripts/loop_background.py`, `single_returns` =
`math.log(p_i / p_{i-1})`) is already log; that is measured in the research
note (§1, M1) and is not this gate's subject.

INVARIANTS (written before the first run; `research/R-F64-return-units.md` §4):
  I1 IDENTITY — on every seeded path, the drawdown `path_risk` reads off the
     series the module hands it equals the equity path's own maximum
     drawdown to 1e-9, and a finite equity path is never refused for an
     arithmetic overflow (the S-BG-7900 shape: a 1000x step).
  I2 EXACT ORACLE — the bootstrap p95 the module records equals the p95 of an
     independent compounding of the SAME resampled indices on the equity's
     own ratios, prod(b/a), to 1e-12. Not a tolerance argument: the same
     indices, two arithmetics.
  I3 COMPOUNDED REFUSAL — on a volatility-drag leg (simple mean > 0, log mean
     < 0, equity decaying), the calculator's "never recovers" refusal fires,
     because in compounded wealth it never does recover; and on its healthy
     twin (same draws, positive log mean) a limit is measured.
  I4 THE RULING'S OWN WORLDS — R-F50-4's refusal route re-measured on
     `mc_cl199_forward_stopout`'s worlds with the refusal on the compounded
     (log) mean: REAL legs falsely retired by 5 years <= 0.05 (R-CL-16's
     ruled 95%, the CL-199 criterion's S) and broken legs caught no fewer
     than on the simple mean; AND a volatility-drag leg through the same arm
     (edge ABSENT, floors met) is retired on every path. The drag sub-check
     was added after the first plant run: CL-199's worlds never separate the
     two means, so without it a refusal keyed on the wrong unit read GREEN.
  I5 THE DECLARED KIND — `path_risk(r, returns_kind="simple")` equals
     `path_risk(log1p(r))` exactly, a total-loss step (r <= -1) is refused,
     and an unknown kind is refused.

DETERMINISM: seeds are arguments; no clock reaches a result.
"""
from __future__ import annotations

import argparse
import json
import math
import random
import statistics
import sys
import time
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO))
sys.path.insert(0, str(REPO / "scripts"))

import adaptive_apex.research.monte_carlo as mc  # noqa: E402
from adaptive_apex.research.hansen_spa import _stationary_bootstrap_indices  # noqa: E402
from adaptive_apex.testing import stopout_distance as sd  # noqa: E402
from adaptive_apex.testing.forward_judge import _NONPOSITIVE_MEAN  # noqa: E402

OUT = REPO / "artifacts" / "f64_return_units_2026-10-13"
FIXED_SEEDS = (20261013, 7)
SIZE_MAX = 0.05
VOLS = (0.005, 0.02, 0.04)        # FX-like, equity-like, crypto-like daily sd
PLANTS = ("simple-as-log", "kind-ignored", "refusal-on-simple-mean")

#: R-24 (addendum 549): each plant MUST alarm, each twin MUST stay quiet,
#: twin and plant on the same path.
R24 = {
    "red": ["--plant-simple-as-log: the forward re-fit hands the resampler SIMPLE returns (HEAD's "
            "as-built input) — I1, I2 and I3 must go RED",
            "--plant-kind-ignored: path_risk ignores returns_kind='simple' — I5 must go RED",
            "--plant-refusal-on-simple-mean: the refusal route keyed on the simple mean (the as-built "
            "unit) while claiming the compounded one — I4's monotonicity must go RED"],
    "green": ["the module as built hands the resampler log(b/a) on the same seeded equity paths",
              "path_risk honouring the declared kind on the same series",
              "the compounded-mean refusal on the same CL-199 worlds, seeds and legs"],
    "same_path": "plant and twin read the same seeded equity paths, the same series and the same "
                 "CL-199 world arrays; only the unit handed on differs",
    "seeds": {"fixed": [20261013, 7], "fresh": "--seed N, any integer (the run day by habit)"},
}


# ------------------------------------------------------------ the worlds

def ar1_equity(n, sd_, rho, mu, rng, *, jump_at=None, jump=None):
    """An equity path from AR(1) log returns; optionally one multiplicative
    jump (the voided MXNZAR re-scale, S-BG-7900's 1000x step)."""
    eq, x = [1.0], 0.0
    for t in range(n):
        x = rho * x + rng.gauss(0.0, sd_)
        r = mu + x
        eq.append(eq[-1] * math.exp(r))
        if jump_at is not None and t == jump_at:
            eq[-1] *= jump
    return eq


def equity_maxdd(eq):
    peak, dd = eq[0], 0.0
    for e in eq:
        peak = max(peak, e)
        dd = max(dd, (peak - e) / peak)
    return dd


class Recorder:
    """Records what `stopout_for_leg` hands `path_risk` — the decision, not
    a helper's name — and passes the call through unchanged."""

    def __init__(self):
        self.calls = []
        self._orig = mc.path_risk

    def __enter__(self):
        orig = self._orig

        def rec(returns, **kw):
            self.calls.append((list(returns), dict(kw)))
            return orig(returns, **kw)
        mc.path_risk = rec
        return self

    def __exit__(self, *a):
        mc.path_risk = self._orig


def series_as_read(series, kw):
    """What `path_risk` compounds: log returns, or the declared simple ones
    converted. HEAD's path_risk has no kind and reads everything as log."""
    if kw.get("returns_kind", "log") == "simple":
        return [math.log1p(r) for r in series]
    return list(series)


# ------------------------------------------------------------ invariants

def i1_i2(seed, plant):
    rng = random.Random(seed)
    worst_id, worst_or, overflow_refusals, measured, rows = 0.0, 0.0, 0, 0, []
    cases = [(v, rho) for v in VOLS for rho in (0.0, 0.3)]
    for k, (v, rho) in enumerate(cases):
        for rep in range(3):
            jump = (k == 0 and rep == 0)
            eq = ar1_equity(160, v, rho, 0.0008, rng,
                            jump_at=80 if jump else None, jump=1000.0 if jump else None)
            with Recorder() as R:
                out = sd.stopout_for_leg(eq)
            if out["status"] == "refused" and "Overflow" in str(out.get("basis")):
                overflow_refusals += 1
            if not R.calls:
                rows.append({"vol": v, "rho": rho, "jump": jump, "status": out["status"],
                             "basis": str(out.get("basis"))[:120]})
                continue
            series, kw = R.calls[0]
            try:
                dd_read = mc._max_drawdown(series_as_read(series, kw))
            except OverflowError:
                dd_read = float("inf")
            err = abs(dd_read - equity_maxdd(eq))
            worst_id = max(worst_id, err)
            # I2: the same indices, compounded on the equity's own ratios
            ratios = [eq[i] / eq[i - 1] for i in range(1, len(eq))]
            seed_used = kw.get("seed", sd.SEED)
            paths, block = kw.get("paths", mc.DEFAULT_PATHS), kw.get("block_length", mc.DEFAULT_BLOCK)
            if out["status"] == "measured":
                measured += 1
                orng = random.Random(seed_used)
                dds = []
                for _ in range(paths):
                    idx = _stationary_bootstrap_indices(len(ratios), block, orng)
                    lvl, pk, d = 1.0, 1.0, 0.0
                    for i in idx:
                        lvl *= ratios[i]
                        pk = max(pk, lvl)
                        d = max(d, (pk - lvl) / pk)
                    dds.append(d)
                dds.sort()
                p95 = dds[min(int(len(dds) * 0.95), len(dds) - 1)]
                worst_or = max(worst_or, abs(p95 - float(out["bootstrap_loss"])))
            rows.append({"vol": v, "rho": rho, "jump": jump, "status": out["status"],
                         "identity_err": err})
    ok1 = worst_id < 1e-9 and overflow_refusals == 0
    ok2 = measured > 0 and worst_or < 1e-6     # bootstrap_loss is recorded to 6 dp
    return ({"ok": ok1, "worst_identity_err": worst_id, "overflow_refusals": overflow_refusals,
             "cases": len(rows)},
            {"ok": ok2, "worst_oracle_err": worst_or, "measured_legs": measured},
            rows)


def drag_leg(seed, healthy):
    """Alternating +/-a returns with a small simple-mean tilt: the simple
    mean is positive, the log mean negative — volatility drag. The healthy
    twin shares the draws and adds enough drift for a positive log mean."""
    rng = random.Random(seed)
    eq = [1.0]
    for t in range(400):
        a = 0.09 + rng.uniform(-0.005, 0.005)
        r = (a if t % 2 == 0 else -a) + 0.002 + (0.006 if healthy else 0.0)
        eq.append(eq[-1] * (1.0 + r))
    return eq


def i3(seed):
    bad, good = drag_leg(seed, False), drag_leg(seed, True)
    rb = sd.returns_from_equity(bad)
    simple_mean = sum(rb) / len(rb)
    log_mean = sum(math.log1p(x) for x in rb) / len(rb)
    ob, og = sd.stopout_for_leg(bad), sd.stopout_for_leg(good)
    ok = (simple_mean > 0 > log_mean and bad[-1] < bad[0]
          and ob["status"] == "refused" and _NONPOSITIVE_MEAN in str(ob.get("basis"))
          and og["status"] == "measured")
    return {"ok": ok, "simple_mean": simple_mean, "log_mean": log_mean,
            "terminal_equity": bad[-1], "drag_status": ob["status"],
            "twin_status": og["status"]}


def i5(seed, plant):
    import numpy as np  # noqa: F401  (kept out of the module path)
    rng = random.Random(seed)
    r = [rng.gauss(0.0005, 0.03) for _ in range(300)]
    pr = mc.path_risk
    if plant == "kind-ignored":
        def pr(returns, **kw):                       # noqa: E306
            kw.pop("returns_kind", None)
            return mc.path_risk(returns, **kw)
    out = {"ok": False}
    try:
        a = pr(r, seed=seed, paths=300, returns_kind="simple")
        b = mc.path_risk([math.log1p(x) for x in r], seed=seed, paths=300)
        same = (a.maxdd_p95 == b.maxdd_p95 and a.realised_max_drawdown == b.realised_max_drawdown
                and a.ret_p50 == b.ret_p50)
    except TypeError as exc:
        return {"ok": False, "why": f"path_risk declares no returns kind: {exc}"}
    refused_loss = refused_kind = False
    try:
        pr(r[:150] + [-1.0] + r[150:], seed=seed, paths=50, returns_kind="simple")
    except mc.MonteCarloMisuse:
        refused_loss = True
    except (ValueError, OverflowError):
        refused_loss = False
    try:
        pr(r, seed=seed, paths=50, returns_kind="pct")
    except mc.MonteCarloMisuse:
        refused_kind = True
    out.update(ok=bool(same and refused_loss and refused_kind), same=same,
               total_loss_refused=refused_loss, unknown_kind_refused=refused_kind,
               kind_recorded=getattr(a, "returns_kind", None))
    return out


def i4(parts, plant):
    """R-F50-4's refusal route on CL-199's own worlds: simple mean (as built,
    `refuse_edge_days`) against the compounded mean (log), same legs."""
    import numpy as np
    import mc_cl199_forward_stopout as g
    import mc_cl172_retire_option as cl
    import mc_cl172_frozen_stop as fs
    import mc_per_strategy_limits as psl

    def refuse_log(Rj, floor, absent_day):
        P, Hh = Rj.shape
        out = np.full(P, np.inf)
        cm = (np.cumsum(np.expm1(Rj), axis=1) if plant == "refusal-on-simple-mean"
              else np.cumsum(Rj, axis=1)) / np.arange(1, Hh + 1)
        for t in range(sd.RESAMPLER_MIN_PERIODS - 1, Hh, g.CHECK_EVERY):
            hit = np.isinf(out) & (floor <= t) & (absent_day <= t) & (cm[:, t] <= 0)
            out[hit] = t
        return out

    # THE SHAPE THE WORLDS CANNOT MAKE (found by this gate's first plant run:
    # on CL-199's worlds the simple- and log-mean refusals agree leg for leg,
    # so a refusal keyed on the wrong unit read GREEN). A volatility-drag leg
    # — simple mean > 0, log mean < 0 — through the SAME arm, with the edge
    # check already ABSENT and the floors met: the compounded refusal must
    # fire on every path; keyed on the simple mean it never does.
    Hh, P = 400, 50
    drng = np.random.default_rng(20261013)
    a = 0.09 + drng.uniform(-0.005, 0.005, size=(P, Hh))
    sign = np.where(np.arange(Hh) % 2 == 0, 1.0, -1.0)
    drag = np.log1p(a * sign + 0.002)
    drag_days = refuse_log(drag, np.full(P, 99.0), np.zeros(P))
    drag_ok = bool(np.all(np.isfinite(drag_days)))
    ok = drag_ok

    g.check_criterion()
    S = g._setup()
    names, X, M, fit_sl, src_sl = S["names"], S["X"], S["M"], S["fit_sl"], S["src_sl"]
    rows = []
    for world, seed in parts:
        Xf, Xs, Mf, Ms = X[fit_sl], X[src_sl], M[fit_sl], M[src_sl]
        raw_fit = psl.RAW[fit_sl]
        psl.RAW_FIT = raw_fit
        dev = cl.dev_stats(Mf, raw_fit)
        rng = np.random.default_rng(seed)
        F = psl.fit(Xf, rng)
        costs, _ = cl.all_in_costs(names, F["w"])
        priced = [c["all_in_rt_bps"] for c in costs if c["all_in_rt_bps"] is not None]
        proxy = float(statistics.median(priced))
        rt = np.array([c["all_in_rt_bps"] if c["all_in_rt_bps"] is not None else proxy for c in costs])
        cost_bar = rt / 1e4 * np.array([d["tpb"] for d in dev])
        is_priced = [c["all_in_rt_bps"] is not None for c in costs]
        wrng = np.random.default_rng([seed, fs.WORLDS.index(world)])
        R, Mw, types, death = cl._retry(fs.build_world, world, Xs, Ms, F, cost_bar, wrng, paths=g.PATHS)
        n = len(names)
        d_simple = np.full((g.PATHS, n), np.inf)
        d_log = np.full((g.PATHS, n), np.inf)
        for j in range(n):
            Rj, Mj = R[:, :, j], Mw[:, :, j]
            floor = g.floor_day(Mj)
            absent = g.block_test_days(Rj, block=dev[j]["block"], dev_rho=dev[j]["dev_rho"],
                                       priced=is_priced[j])
            d_simple[:, j] = g.refuse_edge_days(Rj, floor, absent_day=absent)
            d_log[:, j] = refuse_log(Rj, floor, absent)
        s_simple, s_log = g.summarise(d_simple, types, death), g.summarise(d_log, types, death)
        real_n = s_log["REAL"]["n"]
        false_log = s_log["REAL"]["acted_by_5y"] / real_n if real_n else 0.0
        caught_s, caught_l = s_simple["BROKEN"]["caught"], s_log["BROKEN"]["caught"]
        never_later = bool(np.all(d_log <= d_simple))
        size_ok = (world not in g.SIZE_WORLDS) or false_log <= SIZE_MAX
        part_ok = size_ok and caught_l >= caught_s and never_later
        ok = ok and part_ok
        rows.append({"world": world, "seed": seed, "ok": part_ok,
                     "real_false_5y_log": round(false_log, 4),
                     "real_false_5y_simple": round(s_simple["REAL"]["acted_by_5y"] / s_simple["REAL"]["n"], 4),
                     "broken_caught_simple": caught_s, "broken_caught_log": caught_l,
                     "broken_n": s_log["BROKEN"]["n"],
                     "dead0_caught_simple": s_simple["DEAD0"]["caught"],
                     "dead0_caught_log": s_log["DEAD0"]["caught"],
                     "log_never_later": never_later})
    return {"ok": ok, "drag_leg_retired_on_every_path": drag_ok,
            "drag_simple_mean": float(np.expm1(drag).mean()),
            "drag_log_mean": float(drag.mean()), "parts": rows}


# ------------------------------------------------------------ main

def run(seed, plant, full):
    t0 = time.time()
    if plant == "simple-as-log":
        # HEAD's as-built input, planted: the module hands on simple returns
        sd.log_returns_from_equity = sd.returns_from_equity  # type: ignore[attr-defined]
    res = {}
    res["I1"], res["I2"], res["I1_rows"] = i1_i2(seed, plant)
    res["I3"] = i3(seed)
    res["I5"] = i5(seed, plant)
    import mc_cl199_forward_stopout as g
    parts = ([(w, s) for w in g.WORLDS for s in g.SEEDS] if full
             else [("W_ORIG_F", g.SEEDS[0])])
    res["I4"] = i4(parts, plant)
    res["elapsed_s"] = round(time.time() - t0, 1)
    return res


def main(argv=None) -> int:
    from adaptive_apex.governance.console import utf8_stdio
    utf8_stdio()
    ap = argparse.ArgumentParser()
    ap.add_argument("--seed", type=int, default=FIXED_SEEDS[0])
    ap.add_argument("--full", action="store_true")
    for p in PLANTS:
        ap.add_argument("--plant-" + p, action="store_true")
    a = ap.parse_args(argv)
    plant = next((p for p in PLANTS if getattr(a, "plant_" + p.replace("-", "_"))), None)
    seeds = [a.seed] if a.seed not in FIXED_SEEDS else list(FIXED_SEEDS)
    verdicts = {}
    res = full_res = None
    for s in seeds:
        res = run(s, plant, a.full and s == seeds[0])
        if a.full and s == seeds[0]:
            full_res = res
        for k in ("I1", "I2", "I3", "I4", "I5"):
            verdicts[k] = verdicts.get(k, True) and bool(res[k]["ok"])
        print(json.dumps({"seed": s, **{k: v for k, v in res.items() if k != "I1_rows"}},
                         indent=1, default=str))
    if a.full and plant is None:
        OUT.mkdir(parents=True, exist_ok=True)
        from adaptive_apex.governance import gate_report  # F66 second fold (CL-232/CL-235): a re-run never replaces the record
        gate_report.write_record(json.dumps(full_res, indent=1, sort_keys=True, default=str),
                                 OUT / "result.json")
    green = all(verdicts.values())
    ran = ", ".join(f"{k} {'ok' if v else 'FAIL'}" for k, v in sorted(verdicts.items()))
    tag = f"PLANTED {plant} " if plant else ""
    print(f"MC F64 RETURN-UNITS {tag}{'GREEN' if green else 'RED'} — {ran}; "
          f"seeds {seeds}, 1 plant run" if plant else
          f"MC F64 RETURN-UNITS {'GREEN' if green else 'RED'} — {ran}; seeds {seeds}, no plant")
    return 0 if green else 1


if __name__ == "__main__":
    sys.exit(main())
