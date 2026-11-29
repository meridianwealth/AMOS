r"""An ESTATE-LEVEL live-edge monitor: pooled daily P&L of every live strategy, one anytime-valid test of
"the book is beating zero net of costs" — the one live check with power, because 510 measured that a single
strategy's P&L cannot show a dead edge inside two years (7% at 500 bars).

    python scripts/mc_live_edge_monitor.py                    # calibrate, invariants, power table
    python scripts/mc_live_edge_monitor.py --all-plants       # + every plant must read RED
    python scripts/mc_live_edge_monitor.py --twice            # run twice, diff the artifacts
    python scripts/mc_live_edge_monitor.py --plant-asserted-rho | --plant-pr-matched | --plant-cl18-scope

WHY (Hussain, 2026-10-03): "what else do we need to cover for edge screening, hunting, making sure our edges
are well supported and doing statistical analysis of edge?" — the fault-log review found no row for a pooled,
anytime-valid, estate-level reading of live edge; this measures whether one would have power.

RESEARCH (A). Waudby-Smith & Ramdas 2024 (betting confidence sequences, predictable plug-in bets, valid under
optional stopping); Ramdas et al. 2023 with the three conditions of 489 (bet fixed before the outcome, a declared
filtration, no grid-hacking); Harvey & Liu 2018 (pooling across the cross-section is where the precision is);
Meucci 2009 / CL-18 (pooling N correlated strategies does not buy sqrt(N)). Calibration: Sargent 2005 (WSC,
A — operational validity holds *"over the domain of the model's intended applicability"*); Longin & Solnik 2001
and Forbes & Rigobon 2002 (A, the opposing pair on crisis correlation). `research/R-F42-sim-calibration.md`.

THE CORRELATION IS MEASURED, NOT ASSERTED (F42, CL-139, 2026-10-08)
===================================================================
*Retracted, kept visible:* this file used to run its book at ~~rho 0.3 "(CL-18 measured the book at effective
breadth ~4 of 16, which rho 0.3 at N 16 reproduces)"~~. That was wrong three ways, each measured: (1) rho 0.3
at N 16 gives PR 6.81, not ~4 (the F24 fold, addendum 640); (2) CL-18 measures 16 families on ONE instrument,
not this book, which spans instruments — wrong SCOPE; (3) a pooled series' variance depends on the correlation
matrix only through its MEAN PAIRWISE correlation, (1+(N-1)rho_bar)/N, an exact identity — so a PR-matched
rho is the wrong STATISTIC however well it matches PR. The row's own remedy (0.386-0.445) inherited (2) and (3).

Now `calibrate` measures the LIVE book — every strategy T2 reports HOLDING_AT_T1, replayed at its FROZEN params
net of its class cost by `research/held_book.py`'s own functions — and the worlds run at its measured rho_bar.
`research/sim_calibration.py` owns the statistic, the block-bootstrap band and the claim check. The table also
runs at the band's top and at the bear-regime reading (SPY below its own 200-day mean: exogenous to the book,
never the book's own volatility), so the conclusion is shown against the opposing literature's case, and at the
two retracted values, LABELLED as counterfactuals, so the reader sees whether the old error moved a verdict.

WORLD. N live strategies, daily P&L each at annual Sharpe s_i with a one-factor correlation rho across them; the
pooled series is the equal-weight mean; the monitor is the one-sided e-process against H0: mean <= 0, flag at
E >= 20 (alpha 0.05); horizon 500 bars (two years). Worlds: NULL (every s_i 0), WEAK (every s_i 0.3), MIXED
(half 0.5, half 0 — the honest book), DEAD (s_i 0.5 for 250 bars then 0; the pooled series tests the REVERSE
null, mean >= half the dev mean, flag = decay). SCORE: false-alarm rate on NULL; power on WEAK and MIXED; decay
flag rate on DEAD.

INVARIANTS (every one must hold for GREEN)
  I1 THE CALIBRATION IS DERIVED. The rho the worlds run at is the measured rho_bar, and `check_claim` reads it
     AGREE — in the simulation's statistic, about the book it simulates, inside the measured band.
  I2 OPERATIONAL VALIDITY. The generator, run at that rho with N and T equal to the book's, REALISES a mean
     pairwise correlation inside the measured band — the model's output compared with the system's.
  I3 THE STATISTIC IS THE RIGHT ONE. On the real book's rows, Var(mean of standardised streams) equals
     (1+(N-1)rho_bar)/N to 1e-9 — the identity that makes rho_bar the pool's statistic, checked on our data.
  I4 rho 1.0 (one strategy copied N times) reads as N = 1 — pooling buys nothing when the bets are one.
  I5 NULL FALSE ALARM at the measured rho and the book's N is at most 0.05 + 2 binomial se.
  I6 BLOCK ROBUSTNESS. rho_bar lies inside the band at bootstrap blocks 5, 21 and 63 — nothing rests on 21.

PLANTS (each must read RED; the verdict names how many RAN)
  --plant-asserted-rho  the retracted claim as it stood — 0.3, stated in breadth, about CL-18's families.
  --plant-pr-matched    the book's own PR-equivalent rho, relabelled as the pool statistic (scope right,
                        statistic substituted — the shape the row's remedy would have shipped).
  --plant-cl18-scope    a calibration measured on CL-18's scope (AMD's 16 families) offered for this book.
  --plant-generator-loading  the generator loads its factor on rho, not sqrt(rho): I2 must see it.
  The two VALUE-carrying plants (asserted, cl18-scope) must ALSO fire when the wrong value is falsely
  labelled as the book's own statistic and scope — the way the original error travelled — so a plant can
  never pass on a string comparison alone.

LIMITS, STATED. The streams are the full-history REPLAY of each strategy's frozen rule, not forward P&L: the
paper window is weeks long and every forward pair would be unmeasured (the same reason `held_book.py` gives).
A member the replay cannot produce is listed by name, never silently dropped; where `t0_parity`'s declared
series proxy can produce it, a labelled SENSITIVITY calibration includes it and the table sweeps the larger
reading. (On 2026-10-08 that member is BH-ISUS-001 — `held_book` never consults `t0_parity`'s declaration;
logged as fault CL-147, not fixed here.) Linear correlation only — tail co-movement is `research/tail_correlation.py`'s question.

R1 — BASES: rho_bar, its band and the regime split are derived from data (the cached series and the tester's
own stores, named in the artifact with the window); N, the Sharpe worlds, the horizon and alpha are as before,
chosen a priori and unchanged; BLOCK and DRAWS are `sim_calibration`'s, chosen a priori and stated there.
DETERMINISM: one seed threaded through the bootstrap and every world; no clock; nothing seeded from a string
hash. The calibration is deterministic PER CACHE STATE — the artifact records the window, so a re-run on a
grown cache differs visibly, which is the point (CL-60).
"""
from __future__ import annotations

import argparse
import json
import math
import os
import subprocess
import sys
from pathlib import Path

import numpy as np

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO))

from adaptive_apex.research import sim_calibration as sc  # noqa: E402

ANN = 252.0
SEED = 20261003
HORIZON = 500
ARTIFACT = "artifacts/mc_live_edge_monitor_f42.json"
LABEL = "T1-held book"

R24 = {
    "red": [
        "--plant-asserted-rho: the retracted calibration as it stood (0.3, stated in PR breadth, about CL-18's "
        "one-instrument families) must read OUT_OF_SCOPE and the gate RED",
        "--plant-pr-matched: the book's own PR-equivalent rho relabelled as the pool statistic must read "
        "DISAGREE (above the measured band) and the gate RED",
        "--plant-cl18-scope: a rho_bar measured on AMD's 16 families offered for the live book must read "
        "OUT_OF_SCOPE and the gate RED",
        "--plant-generator-loading: a generator loading the factor on rho instead of sqrt(rho) must realise a "
        "mean pairwise correlation outside the measured band (I2's plant) and the gate RED",
    ],
    "green": [
        "the derived calibration: rho_bar of the T1-held book reads AGREE, the generator realises it inside "
        "the band, the pool identity holds to 1e-9, and the NULL false alarm is within 0.05 + 2 se",
    ],
    "same_path": "every plant and the twin go through the same check_claim over the same measured "
                 "BookCalibration; only the claim handed in differs",
    # a LITERAL, not SEED: tools/r24_conformance.py reads this by ast.literal_eval (a name reads as malformed)
    "seeds": {"fixed": [20261003], "fresh": "--seed <the run day as YYYYMMDD, passed by the caller>"},
}

#: The retracted claim, exactly as this file and addendum 530 stated it.
RETRACTED = dict(constant="rho", value=0.3, statistic="participation_ratio_equicorrelation",
                 scope="CL-18: 16 effect families on one instrument",
                 cites="pre-F42 docstring of this file; ledger addendum 530 (CL-18's dated note)")


# ---- the monitor and its world (arithmetic unchanged from the pre-F42 gate) ----------------------------------
def e_process(x, mu0, sigma, alpha=0.05, cap=0.5, direction=+1):
    """direction +1: bet that the mean exceeds mu0 (edge); -1: bet that it is below (decay)."""
    E = 1.0
    for t, xi in enumerate(x, 1):
        lam = min(math.sqrt(2 * math.log(1 / alpha) / (t * math.log(1 + t))) / sigma, cap / sigma)
        E *= max(1e-12, 1 + lam * direction * (xi - mu0))
        if E >= 1 / alpha:
            return t
    return None


def streams(rng, n, sharpes, rho, horizon, sigma=0.01):
    """(horizon, n) per-strategy daily P&L: one t5 factor at loading sqrt(rho). Draw order is the pre-F42
    `book`'s exactly (idiosyncratic first, factor second), so `book` is unchanged by the split."""
    z = rng.standard_t(5, (horizon, n)) / math.sqrt(5 / 3); f = rng.standard_t(5, horizon) / math.sqrt(5 / 3)
    e = math.sqrt(rho) * f[:, None] + math.sqrt(1 - rho) * z
    return e * sigma + np.asarray(sharpes) * sigma / math.sqrt(ANN)


def book(rng, n, sharpes, rho, horizon, sigma=0.01):
    return streams(rng, n, sharpes, rho, horizon, sigma).mean(1)


def flag_rates(rng, n, rho, reps):
    out = {}
    for wname in ("NULL", "WEAK", "MIXED", "DEAD"):
        flags = []
        for _ in range(reps):
            if wname == "NULL":
                s = np.zeros(n); x = book(rng, n, s, rho, HORIZON); d = +1; mu0 = 0.0
            elif wname == "WEAK":
                s = np.full(n, 0.3); x = book(rng, n, s, rho, HORIZON); d = +1; mu0 = 0.0
            elif wname == "MIXED":
                s = np.where(np.arange(n) % 2 == 0, 0.5, 0.0); x = book(rng, n, s, rho, HORIZON); d = +1; mu0 = 0.0
            else:
                s = np.full(n, 0.5); x1 = book(rng, n, s, rho, 250); x2 = book(rng, n, np.zeros(n), rho, HORIZON - 250)
                x = np.concatenate([x1, x2]); d = -1; mu0 = 0.5 * 0.5 * 0.01 / math.sqrt(ANN)
            sigma_pool = float(np.std(x[:60])) if len(x) > 60 else 0.01
            flags.append(e_process(x, mu0, sigma_pool, direction=d))
        fl = [f for f in flags if f is not None]
        out[wname] = {"flag_rate": len(fl) / reps, "median_bars": float(np.median(fl)) if fl else None}
    return out


# ---- the measurement ---------------------------------------------------------------------------------------
def _jsonl(rel):
    p = REPO / rel
    if not p.exists():
        return []
    return [json.loads(l) for l in p.read_text(encoding="utf-8").splitlines() if l.strip()]


def live_book(proxy: bool):
    """({strategy_id: {date: net return}}, {excluded id: reason}) for every strategy T2 reports HOLDING_AT_T1,
    replayed by held_book's own functions at weight 1 (the monitor pools all of them; held_book's g4 weighting
    by running score is g4's question, not this one). `proxy` lets t0_parity's DECLARED series proxy stand in
    for an instrument held_book cannot find — a sensitivity, never the calibration of record."""
    from adaptive_apex.research import held_book as hb
    from adaptive_apex.testing.asset_access import SIDE_COST_BY_CLASS, asset_class_of
    from adaptive_apex.testing.t0_parity import research_symbol

    t2 = json.loads((REPO / "data/tester/t2_status.json").read_text(encoding="utf-8"))["status"]
    live = {sid for sid, v in t2.items() if v.get("state") == "HOLDING_AT_T1"}
    registry = [r for r in _jsonl("data/tester/registry.jsonl") if r["strategy_id"] in live]
    cache = REPO / "data" / "cache"

    def series_of(inst):
        symbol, declared = research_symbol(inst)          # F47 / CL-186
        if proxy and declared:
            return hb.load_adjusted_series(symbol, cache)
        return hb.load_adjusted_series(inst, cache)

    members, excluded = hb.held_book_members(
        registry, _jsonl("data/tester/t0_frozen.jsonl"), {r["strategy_id"]: (1.0, "") for r in registry},
        series_of=series_of, cost_of=lambda i: SIDE_COST_BY_CLASS.get(asset_class_of(i) or ""))
    missing = sorted(live - {r["strategy_id"] for r in registry})
    for sid in missing:
        excluded[sid] = "HOLDING_AT_T1 but absent from data/tester/registry.jsonl"
    return {sid: rets for sid, rets, _w in members}, excluded


def spy_bear_regime():
    """{date: SPY below the mean of its own previous 200 closes} — exogenous to the book, past prices only."""
    from adaptive_apex.research import held_book as hb
    s = hb.load_adjusted_series("SPY.US", REPO / "data" / "cache")
    out, run = {}, 0.0
    for i, (d, px) in enumerate(s):
        if i >= 200:
            out[d] = px < run / 200.0
            run -= s[i - 200][1]
        run += px
    return out


def calibrate(seed, proxy=False):
    st, excluded = live_book(proxy)
    regime = spy_bear_regime()
    cal = sc.measure_book(LABEL + (" + t0_parity proxy" if proxy else ""), st, seed=seed, regime=regime,
                          regime_source="SPY.US adjusted close below the mean of its previous 200 closes")
    return cal, excluded, st


def cl18_scope_calibration(seed):
    """CL-18's scope — AMD's 16 EFFECT families at their grid candidates, gross — measured with the SAME
    statistic. Used only to plant the scope error; never a calibration of this book."""
    import scripts.run_specifications as rs
    from scripts.loop_background import EFFECTS
    from adaptive_apex.research import held_book as hb
    s = hb.load_adjusted_series("AMD.US", REPO / "data" / "cache")
    st = {}
    for _family, rule in EFFECTS:
        _g, cand = rs.GRIDS[rule]
        try:
            r = rs.single_returns({"AMD_US": s}, rule, cand, 0.0)
        except Exception:                                          # noqa: BLE001 — a refused family is skipped
            continue
        st[rule] = {s[rs.WARMUP + k][0]: v for k, v in enumerate(r)}
    return sc.measure_book("CL-18 AMD families", st, seed=seed)


# ---- the gate ----------------------------------------------------------------------------------------------
def invariants(cal, rows, seed, reps):
    rng = np.random.default_rng(seed)
    out = {}
    v = sc.check_claim(sc.derived_claim(cal), cal)
    out["I1_derived"] = {"ok": v.state == sc.AGREE, "detail": v.as_dict()}
    sim = streams(rng, cal.n_streams, np.zeros(cal.n_streams), cal.mean_rho, cal.n_bars)
    realised = sc.realised_mean_rho(sim.T)
    out["I2_operational"] = {"ok": cal.band_low <= realised <= cal.band_high,
                             "detail": {"realised": round(realised, 4),
                                        "band": [round(cal.band_low, 4), round(cal.band_high, 4)]}}
    res = sc.pool_identity_residual(rows)
    out["I3_pool_identity"] = {"ok": res < 1e-9, "detail": {"residual": res}}
    one = flag_rates(rng, 1, 1.0, reps)["WEAK"]["flag_rate"]
    many = flag_rates(rng, 30, 1.0, reps)["WEAK"]["flag_rate"]
    out["I4_rho1_reads_N1"] = {"ok": abs(many - one) < 0.1, "detail": {"N1": one, "N30": many}}
    far = flag_rates(rng, cal.n_streams, cal.mean_rho, reps)["NULL"]["flag_rate"]
    bar = 0.05 + 2 * math.sqrt(0.05 * 0.95 / reps)
    out["I5_null_false_alarm"] = {"ok": far <= bar, "detail": {"rate": far, "bar": round(bar, 4)}}
    return out


def _relabelled(value, cal, cites):
    """The SAME wrong value, falsely labelled as the book's own statistic and scope — the way the original
    error travelled (~~"which rho 0.3 at N 16 reproduces"~~, retracted). A plant that fires only on the label is a string
    comparison; each value-carrying plant must ALSO fire here, on the number alone."""
    return sc.check_claim(sc.CalibrationClaim(constant="rho", value=value, statistic=sc.STATISTIC,
                                              scope=cal.label, cites=cites), cal)


def _both(honest, relabelled):
    """RED only when the honest claim AND its false relabelling both fail to AGREE."""
    d = honest.as_dict()
    d["relabelled"] = relabelled.as_dict()
    if honest.state == sc.AGREE or relabelled.state == sc.AGREE:
        d["state"] = sc.AGREE
        d["reason"] = f"{d['reason']} | relabelled: {relabelled.state} — the check sees only the label"
    else:
        d["reason"] = f"{d['reason']} | relabelled as the book: {relabelled.state}, {relabelled.reason}"
    return d


def plants(cal, seed):
    """Each plant hands check_claim a wrong claim about the SAME measured book. Returns {name: verdict}."""
    out = {}
    honest = sc.check_claim(sc.CalibrationClaim(**RETRACTED), cal)
    out["--plant-asserted-rho"] = _both(honest, _relabelled(RETRACTED["value"], cal, "the retracted 0.3"))
    if cal.pr_equivalent_rho is not None:
        out["--plant-pr-matched"] = sc.check_claim(sc.CalibrationClaim(
            constant="rho", value=cal.pr_equivalent_rho, statistic=sc.STATISTIC, scope=cal.label,
            cites="the book's PR, restated as an equicorrelation"), cal).as_dict()
    cl = cl18_scope_calibration(seed)
    honest = sc.check_claim(sc.CalibrationClaim(
        constant="rho", value=cl.mean_rho, statistic=sc.STATISTIC, scope=cl.label,
        cites=f"measure_book({cl.label!r}) {cl.start}..{cl.end}"), cal)
    out["--plant-cl18-scope"] = _both(honest, _relabelled(cl.mean_rho, cal, "CL-18's rho_bar, relabelled"))
    out["--plant-cl18-scope"]["cl18_scope_measured"] = cl.as_dict()
    # I2's plant: a generator that loads the factor on rho instead of sqrt(rho) realises ~rho^2
    rng = np.random.default_rng(seed)
    z = rng.standard_t(5, (cal.n_bars, cal.n_streams)); f = rng.standard_t(5, cal.n_bars)
    bad = cal.mean_rho * f[:, None] + math.sqrt(1 - cal.mean_rho) * z
    realised = sc.realised_mean_rho(bad.T)
    inside = cal.band_low <= realised <= cal.band_high
    out["--plant-generator-loading"] = {
        "state": sc.AGREE if inside else sc.DISAGREE, "realised": round(realised, 4),
        "reason": (f"the mis-loaded generator realises {realised:.4f}, "
                   f"{'INSIDE' if inside else 'outside'} the band [{cal.band_low:.4f}, {cal.band_high:.4f}]")}
    return out


def block_sensitivity(rows, seed):
    """The band at BLOCK 5 / 21 / 63 (sim_calibration's docstring promises it): nothing may rest on 21."""
    out = {}
    for b in (5, sc.BLOCK, 63):
        lo, hi = sc.block_bootstrap_band(rows, seed=seed, block=b)
        out[str(b)] = [round(lo, 4), round(hi, 4)]
    return out


def power_table(cal, sens, seed, reps):
    rng = np.random.default_rng(seed + 1)
    nb = cal.n_streams
    stress = max(cal.stress_rho, sens.stress_rho if sens is not None else 0.0)
    rows = [("measured rho_bar", cal.mean_rho, (1, 5, nb, 14, 30, 60)),
            ("stress (band top / bear regime / sensitivity)", stress, (1, 5, nb, 14, 30, 60)),
            ("control: independent", 0.0, (1, nb, 60)),
            ("COUNTERFACTUAL: the retracted 0.3", 0.3, (nb, 60)),
            ("COUNTERFACTUAL: CL-18's PR-matched 0.414", 0.414, (nb, 60))]
    table = []
    for label, rho, ns in rows:
        for n in ns:
            fr = flag_rates(rng, n, rho, reps)
            table.append({"row": label, "rho": round(rho, 4), "N": n,
                          **{w: fr[w]["flag_rate"] for w in fr},
                          "effective_pool_size": round(sc.effective_pool_size(rho, n), 2)})
    return table


def run(seed, reps, which_plants, with_table=True):
    cal, excluded, st = calibrate(seed)
    names, _dates, rows = sc.align_by_date(st)
    sens = None
    if excluded:
        try:
            sens, _ex2, _st2 = calibrate(seed, proxy=True)
        except sc.CalibrationMisuse:
            sens = None
    inv = invariants(cal, rows, seed, reps)
    blocks = block_sensitivity(rows, seed)
    inv["I6_block_robust"] = {"ok": all(lo <= cal.mean_rho <= hi for lo, hi in blocks.values()),
                              "detail": {"rho_bar": round(cal.mean_rho, 4), "bands_by_block": blocks}}
    pl = plants(cal, seed) if which_plants else {}
    pl = {k: v for k, v in pl.items() if k in which_plants}
    payload = {"seed": seed, "reps": reps, "calibration": cal.as_dict(), "excluded": excluded,
               "sensitivity": None if sens is None else sens.as_dict(),
               "retracted_claim": RETRACTED, "invariants": inv, "plants": pl}
    if with_table:
        payload["power"] = power_table(cal, sens, seed, reps)
    return payload


def verdict(payload, all_mode):
    """--all-plants: GREEN iff the clean run is GREEN AND every plant that ran read RED (the count named).
    A single --plant-X: the plant's claim is what the run is calibrated by, so the gate itself goes RED."""
    inv_ok = all(v["ok"] for v in payload["invariants"].values())
    ran = payload["plants"]
    red = {k: v["state"] != sc.AGREE for k, v in ran.items()}
    if not inv_ok:
        bad = [k for k, v in payload["invariants"].items() if not v["ok"]]
        return False, f"RED — invariant(s) failed: {bad}"
    if ran and not all_mode:
        fired = [f"{k} -> {ran[k]['state']}" for k, v in red.items() if v]
        if fired:
            return False, f"RED — plant fired: {fired}"
        return True, f"GREEN — FIX THE HARNESS: the plant(s) {list(ran)} read AGREE"
    if all_mode and not all(red.values()):
        return False, f"RED — a plant read AGREE, the harness cannot see it: {[k for k, v in red.items() if not v]}"
    return True, (f"GREEN — {len(payload['invariants'])} invariants hold; {sum(red.values())} of {len(ran)} plants "
                  f"ran and read RED" if ran else f"GREEN — {len(payload['invariants'])} invariants hold; "
                  f"0 plants ran (pass --all-plants to run them)")


def show(payload):
    c = payload["calibration"]
    print(f"CALIBRATION ({c['label']}): N {c['n_streams']}, {c['n_bars']} common bars {c['start']}..{c['end']}")
    print(f"  rho_bar {c['mean_rho']}  band {c['band']}  effective pool {c['effective_pool_size']} of {c['n_streams']}"
          f"  | PR {c['participation_ratio']}  ENB {c['effective_number_of_bets']}  (R-F24-1: beside, not instead)")
    print(f"  PR-equivalent rho {c['pr_equivalent_rho_RESTATEMENT_NOT_A_CALIBRATION']} — a restatement, not the pool statistic")
    if c["regime"]:
        r = c["regime"]
        print(f"  bear regime ({r['in_bars']} bars) rho {r['in_rho']}  vs outside ({r['out_bars']}) rho {r['out_rho']}")
    for sid, why in sorted(payload["excluded"].items()):
        print(f"  EXCLUDED {sid}: {why}")
    if payload["sensitivity"]:
        s = payload["sensitivity"]
        print(f"  SENSITIVITY ({s['label']}): N {s['n_streams']} rho_bar {s['mean_rho']} band {s['band']}")
    for k, v in payload["invariants"].items():
        print(f"{'OK ' if v['ok'] else 'BAD'} {k}: {v['detail']}")
    for k, v in payload["plants"].items():
        print(f"PLANT {k}: {v['state']} — {v['reason']}")
    if "power" in payload:
        print(f"\n{'row':48s}{'rho':>7s}{'N':>4s}{'NULL':>7s}{'WEAK':>7s}{'MIXED':>7s}{'DEAD':>7s}{'eff N':>7s}")
        for r in payload["power"]:
            print(f"{r['row']:48s}{r['rho']:7.3f}{r['N']:4d}{r['NULL']*100:6.1f}%{r['WEAK']*100:6.1f}%"
                  f"{r['MIXED']*100:6.1f}%{r['DEAD']*100:6.1f}%{r['effective_pool_size']:7.2f}")


ALL_PLANTS = ("--plant-asserted-rho", "--plant-pr-matched", "--plant-cl18-scope", "--plant-generator-loading")


def main(argv=None) -> int:
    from adaptive_apex.governance.console import utf8_stdio
    utf8_stdio()
    ap = argparse.ArgumentParser()
    ap.add_argument("--reps", type=int, default=400)
    ap.add_argument("--seed", type=int, default=SEED)
    ap.add_argument("--artifact", default=ARTIFACT)
    ap.add_argument("--no-table", action="store_true", help="calibration, invariants and plants only")
    ap.add_argument("--all-plants", action="store_true")
    ap.add_argument("--twice", action="store_true", help="run twice in fresh processes and diff the artifacts")
    for p in ALL_PLANTS:
        ap.add_argument(p, action="store_true")
    a = ap.parse_args(argv)
    try:
        sys.stdout.reconfigure(encoding="utf-8")
    except (AttributeError, ValueError):
        pass
    if a.twice:
        outs = []
        for k in (1, 2):
            path = f"{a.artifact}.twice{k}"
            cmd = [sys.executable, os.path.abspath(__file__), "--seed", str(a.seed), "--reps", str(a.reps),
                   "--artifact", path, "--all-plants"] + (["--no-table"] if a.no_table else [])
            subprocess.run(cmd, check=True, cwd=str(REPO), stdout=subprocess.DEVNULL)
            outs.append((REPO / path).read_text(encoding="utf-8"))
            (REPO / path).unlink()
        same = outs[0] == outs[1]
        print("TWICE: artifacts byte-identical" if same else "TWICE: RED — the two runs differ")
        return 0 if same else 1
    which = ALL_PLANTS if a.all_plants else tuple(p for p in ALL_PLANTS if getattr(a, p[2:].replace("-", "_")))
    payload = run(a.seed, a.reps, which, with_table=not a.no_table)
    ok, msg = verdict(payload, a.all_plants)
    payload["verdict"] = msg
    show(payload)
    print("\n" + msg)
    if a.artifact:
        Path(REPO / a.artifact).parent.mkdir(parents=True, exist_ok=True)
        (REPO / a.artifact).write_text(json.dumps(payload, indent=2, sort_keys=True, default=str), encoding="utf-8")
        print(f"artifact: {a.artifact}")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
