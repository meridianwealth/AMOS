r"""A TWO-WAY RATCHET on the breadth TARGET (R5 of addendum 533) — the target is a stated number (eight effective
bets, a priori) that must move only on evidence, in either direction, and never on noise.

    python scripts/mc_breadth_target_ratchet.py [--reps 300] [--artifact artifacts/mc_breadth_target_ratchet.json]

WHY (Hussain, 2026-10-03): the breadth target had no leg under it; "apply where necessary" — the ratchet is the
device the thread already ratified for a quantity that is measured with noise and must not chase it (495).

THE RULE. Each yearly phase the estate measures the book's effective rank on the sample correlation of its
admitted strategies (R2's bar applied: a family is in the book only if it passed the screen and raised the rank
by >= 0.5). The TARGET steps +1 when the measured rank has exceeded (target - 1) for two consecutive phases
(the estate has shown it can reach the bets it aimed for, so it aims one higher); it steps -1 when two
consecutive phases bring NO admission while the rank sits more than one bet below the target (an aspiration
with no evidence behind it is noise); it never moves within a phase; the step is one bet.

WORLDS (eight phases). REACH-7: seven reachable themes, two variants each, within-theme correlation 0.7,
across 0.3 — one new theme becomes findable a year (the hunt finds it with probability 0.6 a year); the true
ceiling is near seven to eight effective bets. REACH-4: only four themes exist — the ceiling is near five.
STALL: four themes and the hunt finds nothing after year two. Rules compared: the ratchet; a FIXED target of
eight; the measured rank itself as the target (chases noise). Score: the target's mean absolute distance from
the world's ceiling at the end; moves; the number of phases the target sat above a ceiling the estate could
not reach (an aspiration no evidence supports).

PLANT (must go RED): admissions UNSCREENED — noise strategies admitted on the rank rise alone — must drive the
measured rank and the ratcheted target above the world's true-edge ceiling (the ratchet is only as good as
R2's conjunct); with the screen the same world must not.
DETERMINISM: one seed.
"""
from __future__ import annotations

import argparse
import json
import math
import sys
from pathlib import Path

import numpy as np

ANN = 252.0
T = 3300


def eff_rank(C):
    vals = np.maximum(np.linalg.eigvalsh(C), 1e-12); p = vals / vals.sum()
    return float(math.exp(-(p * np.log(p)).sum()))


def book_corr(themes, per=2, rho_in=0.7, rho_out=0.3, noise=0):
    n = themes * per + noise; C = np.full((n, n), rho_out)
    for j in range(themes):
        C[j * per:(j + 1) * per, j * per:(j + 1) * per] = rho_in
    if noise:
        C[themes * per:, :] = 0.0; C[:, themes * per:] = 0.0
    np.fill_diagonal(C, 1.0); return C


def measured_rank(rng, C):
    L = np.linalg.cholesky(C); z = rng.standard_t(5, (T, len(C))) / math.sqrt(5 / 3)
    return eff_rank(np.corrcoef((z @ L.T).T))


def run_world(rng, kind, rule, screened=True, phases=8, p_find=0.6):
    themes = 3; noise = 0; target = 8.0; above = below_stall = 0; moves = 0; aspir = 0
    reach = {"REACH-7": 7, "REACH-4": 4, "STALL": 4}[kind]
    for t in range(phases):
        found = (rng.random() < p_find) and themes < reach and not (kind == "STALL" and t >= 2)
        if found:
            themes += 1
        if not screened and rng.random() < 0.7:
            noise += 1                       # an unscreened admission: a diversifying strategy with no edge
        C = book_corr(themes, noise=noise); r = measured_rank(rng, C)
        ceiling = eff_rank(book_corr(reach))
        if rule == "ratchet":
            above = above + 1 if r > target - 1 else 0
            below_stall = below_stall + 1 if (not found and r < target - 1) else 0
            if above >= 2:
                target += 1; moves += 1; above = 0
            elif below_stall >= 2:
                target -= 1; moves += 1; below_stall = 0
        elif rule == "measured":
            target = r
        if target > ceiling + 1:
            aspir += 1
    return abs(target - ceiling), moves, aspir, target, ceiling


def main(argv=None) -> int:
    for _stream in (sys.stdout, sys.stderr):   # UTF-8 on a pipe (CL-981); stdlib-only script
        if hasattr(_stream, "reconfigure"):
            _stream.reconfigure(encoding='utf-8', errors='backslashreplace')
    ap = argparse.ArgumentParser()
    ap.add_argument("--reps", type=int, default=300)
    ap.add_argument("--seed", type=int, default=20261003)
    ap.add_argument("--artifact", default=None)
    a = ap.parse_args(argv)
    try:
        sys.stdout.reconfigure(encoding="utf-8")
    except (AttributeError, ValueError):
        pass
    rng = np.random.default_rng(a.seed); out = {}
    print(f"THE BREADTH-TARGET RATCHET — eight yearly phases, {a.reps} reps; distance of the final target from the world's ceiling")
    print(f"{'world':9s}{'rule':10s}{'|target-ceiling|':>17s}{'moves':>7s}{'phases above reach':>20s}{'final target':>14s}{'ceiling':>9s}")
    for kind in ("REACH-7", "REACH-4", "STALL"):
        for rule in ("ratchet", "fixed8", "measured"):
            d = []; m = []; asp = []; tg = []; ce = []
            for _ in range(a.reps):
                x = run_world(rng, kind, rule); d.append(x[0]); m.append(x[1]); asp.append(x[2]); tg.append(x[3]); ce.append(x[4])
            out[f"{kind}|{rule}"] = {"dist": float(np.mean(d)), "moves": float(np.mean(m)), "phases_above_reach": float(np.mean(asp)), "final_target": float(np.mean(tg)), "ceiling": float(np.mean(ce))}
            v = out[f"{kind}|{rule}"]
            print(f"{kind:9s}{rule:10s}{v['dist']:17.2f}{v['moves']:7.2f}{v['phases_above_reach']:20.2f}{v['final_target']:14.2f}{v['ceiling']:9.2f}")
    # plant: unscreened admissions
    tg_s = []; tg_u = []
    for _ in range(a.reps):
        tg_s.append(run_world(rng, "REACH-4", "ratchet", screened=True)[3]); tg_u.append(run_world(rng, "REACH-4", "ratchet", screened=False)[3])
    ceiling4 = eff_rank(book_corr(4))
    red = np.mean(tg_u) > ceiling4 + 1 and np.mean(tg_s) <= ceiling4 + 1
    print(f"\nPLANT unscreened admissions (REACH-4, ceiling {ceiling4:.2f}): ratcheted target {np.mean(tg_s):.2f} screened vs {np.mean(tg_u):.2f} unscreened -> " + ("RED (noise drives the target past the reachable ceiling; R2's conjunct is load-bearing)" if red else "GREEN: FIX THE HARNESS"))
    payload = {"seed": a.seed, "reps": a.reps, "results": out, "plant_unscreened": {"screened": float(np.mean(tg_s)), "unscreened": float(np.mean(tg_u)), "ceiling": ceiling4, "result": "RED" if red else "GREEN"}}
    if a.artifact:
        Path(a.artifact).parent.mkdir(parents=True, exist_ok=True)
        Path(a.artifact).write_text(json.dumps(payload, indent=2, sort_keys=True), encoding="utf-8")
        print(f"\nartifact: {a.artifact}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
