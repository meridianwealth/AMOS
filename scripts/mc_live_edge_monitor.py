r"""An ESTATE-LEVEL live-edge monitor: pooled daily P&L of every live strategy, one anytime-valid test of
"the book is beating zero net of costs" — the one live check with power, because 510 measured that a single
strategy's P&L cannot show a dead edge inside two years (7% at 500 bars).

    python scripts/mc_live_edge_monitor.py [--reps 400] [--artifact artifacts/mc_live_edge_monitor.json]

WHY (Hussain, 2026-10-03): "what else do we need to cover for edge screening, hunting, making sure our edges
are well supported and doing statistical analysis of edge?" — the fault-log review found no row for a pooled,
anytime-valid, estate-level reading of live edge; this measures whether one would have power.

RESEARCH (A). Waudby-Smith & Ramdas 2024 (betting confidence sequences, predictable plug-in bets, valid under
optional stopping); Ramdas et al. 2023 with the three conditions of 489 (bet fixed before the outcome, a declared
filtration, no grid-hacking); Harvey & Liu 2018 (pooling across the cross-section is where the precision is);
Meucci 2009 / CL-18 (the book's EFFECTIVE bets are ~4 of 16: pooling N correlated strategies does not buy sqrt(N)).

WORLD. N live strategies, daily P&L each at annual Sharpe s_i with a one-factor correlation rho across them
(0.0 and 0.3; CL-18 measured the book at effective breadth ~4 of 16, which rho 0.3 at N 16 reproduces); the
pooled series is the equal-weight mean; the monitor is the one-sided e-process against H0: mean <= 0, flag at
E >= 20 (alpha 0.05); horizon 500 bars (two years). Worlds: NULL (every s_i 0), WEAK (every s_i 0.3), MIXED
(half 0.5, half 0 — the honest book), DEAD (s_i 0.5 for 250 bars then 0 — the decay the single-strategy
monitor could not see; the pooled series tests the REVERSE null, mean >= half the dev mean, flag = decay).
SCORE: false-alarm rate on NULL; power and median bars to flag on WEAK and MIXED; decay flag rate on DEAD.
PLANT: rho 1.0 (one strategy copied N times) must read as N = 1 — pooling buys nothing when the bets are one.
"""
from __future__ import annotations

import argparse
import json
import math
import sys
from pathlib import Path

import numpy as np

ANN = 252.0


def e_process(x, mu0, sigma, alpha=0.05, cap=0.5, direction=+1):
    """direction +1: bet that the mean exceeds mu0 (edge); -1: bet that it is below (decay)."""
    E = 1.0
    for t, xi in enumerate(x, 1):
        lam = min(math.sqrt(2 * math.log(1 / alpha) / (t * math.log(1 + t))) / sigma, cap / sigma)
        E *= max(1e-12, 1 + lam * direction * (xi - mu0))
        if E >= 1 / alpha:
            return t
    return None


def book(rng, n, sharpes, rho, horizon, sigma=0.01):
    z = rng.standard_t(5, (horizon, n)) / math.sqrt(5 / 3); f = rng.standard_t(5, horizon) / math.sqrt(5 / 3)
    e = math.sqrt(rho) * f[:, None] + math.sqrt(1 - rho) * z
    return (e * sigma + np.asarray(sharpes) * sigma / math.sqrt(ANN)).mean(1)


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--reps", type=int, default=400)
    ap.add_argument("--seed", type=int, default=20261003)
    ap.add_argument("--artifact", default=None)
    a = ap.parse_args(argv)
    try:
        sys.stdout.reconfigure(encoding="utf-8")
    except (AttributeError, ValueError):
        pass
    rng = np.random.default_rng(a.seed); H = 500; out = {}
    print(f"ESTATE-LEVEL live-edge monitor — e-process on the pooled daily P&L, flag at 20:1, {H} bars, {a.reps} reps")
    print(f"{'world':8s}{'rho':>5s}{'N':>4s}{'flag rate':>11s}{'median bars':>13s}")
    for rho in (0.0, 0.3, 1.0):
        for n in (1, 5, 14, 30, 60):
            for wname in ("NULL", "WEAK", "MIXED", "DEAD"):
                flags = []
                for _ in range(a.reps):
                    if wname == "NULL":
                        s = np.zeros(n); x = book(rng, n, s, rho, H); d = +1; mu0 = 0.0
                    elif wname == "WEAK":
                        s = np.full(n, 0.3); x = book(rng, n, s, rho, H); d = +1; mu0 = 0.0
                    elif wname == "MIXED":
                        s = np.where(np.arange(n) % 2 == 0, 0.5, 0.0); x = book(rng, n, s, rho, H); d = +1; mu0 = 0.0
                    else:
                        s = np.full(n, 0.5); x1 = book(rng, n, s, rho, 250); x2 = book(rng, n, np.zeros(n), rho, H - 250)
                        x = np.concatenate([x1, x2]); d = -1; mu0 = 0.5 * 0.5 * 0.01 / math.sqrt(ANN)   # H0: mean >= half the dev mean
                    sigma_pool = float(np.std(x[:60])) if len(x) > 60 else 0.01
                    flags.append(e_process(x, mu0, sigma_pool, direction=d))
                fl = [f for f in flags if f is not None]
                out[f"{wname}|rho{rho}|N{n}"] = {"flag_rate": len(fl) / a.reps, "median_bars": float(np.median(fl)) if fl else None}
                print(f"{wname:8s}{rho:5.1f}{n:4d}{len(fl)/a.reps*100:10.1f}%{(np.median(fl) if fl else float('nan')):13.0f}")
    plant = abs(out["WEAK|rho1.0|N30"]["flag_rate"] - out["WEAK|rho1.0|N1"]["flag_rate"]) < 0.1
    print("\nPLANT rho 1 (one strategy copied N times) reads as N = 1 -> " + ("RED" if plant else "GREEN: FIX THE HARNESS"))
    payload = {"seed": a.seed, "reps": a.reps, "results": out, "plant_rho1": "RED" if plant else "GREEN"}
    if a.artifact:
        Path(a.artifact).parent.mkdir(parents=True, exist_ok=True)
        Path(a.artifact).write_text(json.dumps(payload, indent=2, sort_keys=True), encoding="utf-8")
        print(f"\nartifact: {a.artifact}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
