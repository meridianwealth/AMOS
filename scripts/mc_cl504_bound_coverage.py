"""MC gate for `F128` / `CL-504` (R-CL504-1, ledger addendum 1044): does the
one-sided 99% Roll-15m UPPER BOUND that the four-plus-one registrations charge
as their spread point actually BOUND the true spread on worlds calibrated to
each name's own 15-minute series?

THE QUESTION THE RULING LEAVES TO MEASUREMENT
=============================================
R-CL504-1 registers MCK.US, PSO.US, ABBN.SW, DPLM.LSE (and 009150.KO once its
sell-side tax is representable) "at their one-sided 99% Roll-15m upper bounds
on F12's footing". F12 (addendum 772) used the bound on SPY and gold and called
it conservative because the TRUE spread is far below it there. That is an
argument from the size of the true spread. It is not a measurement of the
bound's own claim, and nothing in the estate measured that claim: the existing
gate `scripts/mc_roll_identification.py` tests the IDENTIFIED point and its
delta band on fx-calibrated worlds, never the bound on equity-calibrated ones.

Two reasons the bound could fail, both from the literature the bound rests on:

  (a) Roll (1984)'s identifying assumption is a random-walk efficient price.
      Under positive serial dependence phi, the efficient autocovariance
      phi * sigma^2 is ADDED to gamma1, and the bound
      2 sqrt(z se - gamma1_hat) shrinks with it. Worked through under the
      normal approximation, coverage is Phi(z - phi sigma^2 / se), INDEPENDENT
      of the true spread: momentum, not the spread's size, is the threat.
  (b) `roll_identification`'s se is sd(x)/sqrt(n), the iid form. Volatility
      clustering correlates neighbouring cross-products, and an understated
      se makes even the phi = 0 coverage fall below 99%.

PRE-REGISTERED (fixed before the first run, 2026-11-04, session prod-e0)
=========================================================================
Worlds per name: the name's own bars per day, intraday 15m sd, overnight sd and
close count over 2025-11-03..2026-11-03 (measured, `CALIB` below); log-vol AR(1)
0.92 / 0.18 with Poisson jumps 0.005 x 6 (the estate's calibrated generator in
`mc_roll_identification.py`); efficient intraday return AR(1) phi; observed
close = mid x (1 +/- S/2).

Planted full spread S in {2, 5, 10, B} bps, B the name's own live bound.
phi in {-0.05, 0.00, +0.02, +0.05, +0.10}.

  I1  THE BOUND'S OWN CLAIM: at phi = 0, coverage P(bound >= S) >= 0.97 for
      every name and every S (nominal 0.99; 0.02 of slack for the iid se).
  I2  REALISTIC MOMENTUM: at phi = +0.02, coverage >= 0.90 for every name
      and S.
  phi +0.05 and +0.10 are REPORTED, never gated: beyond the band the estate's
  own calibration calls realistic for 15-minute returns.

DECISION RULE, fixed with the invariants: I1 and I2 GREEN -> register at the
bound as ruled. I1 RED -> the bound does not meet its own claim; the
registrations still proceed (the ruling is fixed and the evidence of
direction is external), but each row's stated gaps carry the measured
coverage, and the finding goes to the fault door. I2 RED -> the same, with the
momentum coverage named.

THE CANDIDATE ARM, MEASURED AND NOT ADOPTED HERE
================================================
`intraday-only`: the same bound computed from cross-products whose two returns
both fall inside one session, dropping every product that touches an overnight
return. An equity's overnight move is 5-6x its 15m sd (measured), so those
products dominate var(x) and widen se. The arm's coverage and median width
are reported beside the registry's arm. Adopting it would be a new number in
T2's decision path that differs from F12's ruled footing, so the most it can
be here is a recommendation for a ruling.

DATED NOTE 2026-11-04, after the first run; nothing above was changed. I2 read
RED at 0.893, inside the +/-0.024 noise of 150 reps. The pre-registration carried
no materiality test, so it stands RED as written. "Beyond the band the estate's
own calibration calls realistic" was read from the fx worlds; these names' own
within-session 15m autocorrelations do not exclude +0.02 (research note section
4), so +0.02 is a live case and the row states the size of the miss.

PRE-REGISTRATION AMENDMENT 1, 2026-11-04, fixed BEFORE the run it governs. The
floors, the worlds, the cells and the decision rule are unchanged. Only the
PRECISION of the two gated phis moves, from 150 reps a cell to 1,000. Why: at 150
reps a cell's noise is +/-0.024, and I2 asks every one of 20 cells to clear 0.90,
so a true coverage near 0.93 fails by chance alone. The worked approximation on
each name's live se puts coverage at +0.02 between 0.958 and 0.98, against 0.893
measured. A clause that cannot separate those is not measuring. phi -0.05, +0.05
and +0.10 stay at 150 and stay report-only. If I2 is RED at 1,000, the finding is
real, and it goes to Hussain as an accepted-RED ruling; the floor does not move.
The 150-rep RED is kept on the record in the research note.

Usage: py -3.14 scripts/mc_cl504_bound_coverage.py [--reps 1000] [--seed N]
       [--record] [--plant-z-small | --plant-momentum-realistic]
"""
from __future__ import annotations

import argparse
import json
import math
import os
import sys
from statistics import NormalDist

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from adaptive_apex.execution import spread_estimate as SE  # noqa: E402

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(REPO, "artifacts", "cl504_bound_coverage")

#: DERIVED FROM DATA: each name's own 15-minute closes, 2025-11-03..2026-11-03
#: (end exclusive), measured 2026-11-04 by session prod-e0 from data/cache
#: (n closes, trading days, intraday and overnight log-return sd in bps), and
#: its live bound from `spread_estimate.roll_upper_bound_bps` on the same window.
CALIB = {
    "MCK.US":    dict(n=6582, days=251, sd_intra=27.09, sd_over=134.66, bound=18.93),
    "PSO.US":    dict(n=6491, days=251, sd_intra=19.45, sd_over=134.64, bound=18.86),
    "ABBN.SW":   dict(n=8399, days=250, sd_intra=23.89, sd_over=145.37, bound=12.22),
    "009150.KO": dict(n=5881, days=243, sd_intra=83.71, sd_over=449.17, bound=52.99),
    "DPLM.LSE":  dict(n=8397, days=253, sd_intra=24.63, sd_over=133.73, bound=23.28),
}
PHI_V, SIG_V, LAM, JMULT = 0.92, 0.18, 0.005, 6.0   # mc_roll_identification's
PHIS = (-0.05, 0.0, 0.02, 0.05, 0.10)
FIXED_SEEDS = (20261104,)
I1_MIN, I2_MIN = 0.97, 0.90
#: The gated phis take `--reps`; the report-only ones stay at the first run's 150.
GATED_PHIS = (0.0, 0.02)
REPORT_REPS = 150
Z = SE.ROLL_UPPER_BOUND_Z


def _world(rng, c, s_frac, phi, z_override=None):
    """(closes, overnight flags per return). SV + jumps intraday, AR(1) phi on
    the efficient intraday return, an overnight return at each day boundary."""
    n, days = c["n"], c["days"]
    per_day = n / days
    sd_i, sd_o = c["sd_intra"] * 1e-4, c["sd_over"] * 1e-4
    # log-vol stationary sd = SIG_V / sqrt(1 - PHI_V^2); centre so E[v^2] = sd_i^2
    lv_sd = SIG_V / math.sqrt(1 - PHI_V ** 2)
    mu = math.log(sd_i) - lv_sd ** 2
    lv = np.empty(n)
    lv[0] = mu
    eps = rng.normal(0.0, SIG_V, n)
    for t in range(1, n):
        lv[t] = mu + PHI_V * (lv[t - 1] - mu) + eps[t]
    v = np.exp(lv)
    e = rng.normal(0.0, 1.0, n) * v
    jumps = rng.random(n) < LAM
    e[jumps] += rng.normal(0.0, 1.0, int(jumps.sum())) * v[jumps] * JMULT
    over = np.zeros(n, dtype=bool)
    idx = (np.arange(1, days) * per_day).astype(int)
    idx = idx[idx < n]
    over[idx] = True
    r = np.empty(n)
    prev = 0.0
    for t in range(n):
        if over[t]:
            r[t] = rng.normal(0.0, sd_o)
            prev = 0.0                 # momentum does not carry over the close
        else:
            prev = phi * prev + e[t]
            r[t] = prev
    mid = 100.0 * np.exp(np.cumsum(r))
    sign = np.where(rng.random(n) < 0.5, 1.0, -1.0)
    closes = mid * (1.0 + sign * s_frac / 2.0)
    # return k is closes[k+1]/closes[k]; it is overnight when bar k+1 opens a day
    return closes.tolist(), over[1:]


def _bound_intraday_only(closes, over_ret, z):
    lp = np.log(np.asarray(closes))
    d = np.diff(lp)
    keep_d = ~over_ret
    m = d[keep_d].mean()
    pair_ok = keep_d[:-1] & keep_d[1:]
    x = ((d[:-1] - m) * (d[1:] - m))[pair_ok]
    g1 = x.mean()
    se = x.std(ddof=1) / math.sqrt(len(x))
    return 2e4 * math.sqrt(max(0.0, z * se - g1))


def run(seeds, reps, plant=None):
    z = 0.5 if plant == "z-small" else Z
    rows = []
    for seed in seeds:
        rng = np.random.default_rng(seed)
        for name, c in CALIB.items():
            for s_bps in (2.0, 5.0, 10.0, c["bound"]):
                for phi in PHIS:
                    cov_reg = cov_intra = 0
                    w_reg, w_intra = [], []
                    cell = (reps if phi in GATED_PHIS or plant == "momentum-realistic"
                            else min(reps, REPORT_REPS))
                    for _ in range(cell):
                        closes, over = _world(rng, c, s_bps * 1e-4, phi)
                        b = SE.roll_upper_bound_bps(closes, z=z).bound_bps
                        bi = _bound_intraday_only(closes, over, z)
                        cov_reg += b >= s_bps
                        cov_intra += bi >= s_bps
                        w_reg.append(b)
                        w_intra.append(bi)
                    rows.append(dict(
                        seed=seed, name=name, s_bps=round(s_bps, 2), phi=phi, reps=cell,
                        cover_registry=cov_reg / cell, cover_intraday=cov_intra / cell,
                        median_bound_registry=round(float(np.median(w_reg)), 2),
                        median_bound_intraday=round(float(np.median(w_intra)), 2)))
    def _ok(phi, floor):
        sel = [r for r in rows if abs(r["phi"] - phi) < 1e-12]
        return all(r["cover_registry"] >= floor for r in sel), \
            min(r["cover_registry"] for r in sel)
    gate_phi2 = 0.10 if plant == "momentum-realistic" else 0.02
    i1, i1_min = _ok(0.0, I1_MIN)
    i2, i2_min = _ok(gate_phi2, I2_MIN)
    # analytic reference: Phi(z - phi sigma^2 / se) with se taken from the
    # simulated registry bound's own scale is not available per row; report
    # the empirical table only.
    return dict(
        gate="mc_cl504_bound_coverage", z=z, seeds=list(seeds), reps=reps,
        preregistered=dict(I1=f"phi 0 coverage >= {I1_MIN}", I2=f"phi +0.02 coverage >= {I2_MIN}"),
        invariants=dict(I1=i1, I2=i2),
        minima=dict(I1=i1_min, I2=i2_min),
        rows=rows)


PLANTS = ("z-small", "momentum-realistic")


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--reps", type=int, default=1000)
    ap.add_argument("--seed", type=int, default=None)
    ap.add_argument("--record", action="store_true")
    for p in PLANTS:
        ap.add_argument(f"--plant-{p}", action="store_true")
    a = ap.parse_args(argv)
    plant = next((p for p in PLANTS if getattr(a, "plant_" + p.replace("-", "_"))), None)
    seeds = list(FIXED_SEEDS) + ([a.seed] if a.seed is not None else [])
    res = run(seeds, a.reps, plant)
    for r in res["rows"]:
        print(f"{r['name']:10s} S {r['s_bps']:6.2f} phi {r['phi']:+.2f}  "
              f"cover reg {r['cover_registry']:.3f} intra {r['cover_intraday']:.3f}  "
              f"median reg {r['median_bound_registry']:6.2f} intra {r['median_bound_intraday']:6.2f}")
    inv = res["invariants"]
    if plant is None:
        green = all(inv.values())
        print(f"VERDICT {'GREEN' if green else 'RED'} (I1 {'ok' if inv['I1'] else 'FAIL'} "
              f"min {res['minima']['I1']:.3f}; I2 {'ok' if inv['I2'] else 'FAIL'} "
              f"min {res['minima']['I2']:.3f}; {len(seeds)} seed(s) x {a.reps} reps)")
        if a.record:
            from adaptive_apex.governance.gate_report import write_record
            tag = "_".join(str(s) for s in seeds)
            out = write_record(json.dumps(res, indent=1, sort_keys=True) + "\n",
                               os.path.join(OUT, f"gate_seeds_{tag}_reps_{a.reps}.json"))
            print(f"record: {out}")
        return 0 if green else 1
    target = {"z-small": "I1", "momentum-realistic": "I2"}[plant]
    fired = not inv[target]
    print(f"PLANT {plant}: {'RED' if fired else 'NOT FIRED'} on {target}")
    return 0 if fired else 1


if __name__ == "__main__":
    sys.exit(main())
