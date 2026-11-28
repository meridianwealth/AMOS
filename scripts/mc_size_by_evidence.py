"""MC V-gate / BREAK-TEST for size-by-evidence (build order line 13,
item 11). Seed 20260916. Tests the SHIPPED arithmetic
(adaptive_apex.testing.evidence_sizing) — one implementation.

ARMS, PRE-REGISTERED (written before the first run):
  A. BAKER & McHALE REPLICATED AT FULL-KELLY SCALE. Gaussian per-period
     returns, true per-period SR in SR_GRID, n in N_GRID, N_WORLDS
     seeded worlds a cell. Realised out-of-sample growth
     G(f) = f*mu - f^2*sigma^2/2 at the TRUE parameters, for the raw
     plug-in full Kelly vs the shrunk full Kelly (shrink_factor on the
     plug-in t^2). GREEN iff the shrunk mean growth >= the raw mean
     growth in EVERY cell, and the relative gain is largest at the
     lowest true t^2 (the paper's claim: shrinkage pays where the
     estimate is weakest).
  B. AT THE RULED QUARTER SCALE, THREE POLICIES above the 30 floor:
     STEP (0.25 x plug-in Kelly), SHRINK1 (0.25 x t^2/(1+t^2) x Kelly —
     the shipped form), SHRINK2 (0.25 x max(0, 1 - 1/t^2) x Kelly, the
     bias-corrected form). Per cell: mean realised growth, P(bet > true
     full Kelly), P(bet > 2x true full Kelly), and the mean capital
     placed on a ZERO-EDGE strategy (mu = 0). PRE-REGISTERED
     EXPECTATION, stated so the result cannot be read generously: at
     quarter scale the step's mean growth EXCEEDS the shrunk policies'
     whenever true t^2 > 1/3 (derivative of k*mu^2 - k^2(mu^2+s^2)/2 at
     k = 0.25 is positive there) — shrinkage at quarter scale buys
     over-bet protection and continuity, and PAYS growth for it where
     the edge is already visible. GREEN iff (i) SHRINK1's P(bet > 2x
     true Kelly) <= STEP's in every cell, (ii) SHRINK1's mean zero-edge
     capital <= NULL_CAPITAL_RATIO of STEP's, (iii) in cells with true
     t^2 < 1/3 SHRINK1's mean growth >= STEP's. Form choice: SHRINK2 is
     preferred only if it dominates SHRINK1 on (i) AND growth in every
     cell; otherwise SHRINK1 ships.
  C. ZERO-PADDING INVARIANCE — the live store's shape (2026-09-19: 419
     equity steps, 7 non-zero). M_INF informative returns embedded in
     N_PAD flat steps: shrink and sized fraction EXACTLY equal between
     the padded and the informative series (the module computes on
     informative observations after the first run's finding: padded
     moments inflated t^2 by ~m/(m-1), 18% of worlds outside 0.05), and
     the ruled floor reads the informative count, never N_PAD. The old
     count-floor path's fooled rate is measured beside it.
  D. CONTINUITY. Over n = 30..300 the expected sized fraction's largest
     one-step change under SHRINK1 must be <= CONT_RATIO of the step
     policy's jump at n = 30 (from 0 to 0.25 x Kelly).
  E. THE BOUND, BY CONSTRUCTION AND IN TRUTH. Every shipped output has
     sized <= 2 x estimated full Kelly (assert_within_two_kelly never
     raises on a shipped record — a raise is RED), and the per-cell
     P(sized > 2 x TRUE full Kelly) is reported for SHRINK1 and STEP;
     GREEN iff SHRINK1's maximum over cells <= STEP's.
GREEN iff A-E hold. Exit 1 on RED. Artifact: artifacts/mc_size_by_
evidence.json.

RESULT ON THE RECORD, 2026-09-19 (three runs; the criteria above were
NOT moved after any of them — addendum 322 has the per-cell tables):
  run 1 (SIGMA 0.01): the shipped cap bound in every cell — harness
    defect; arm C at 82% found the padded-moment inflation — module
    defect, fixed (informative observations).
  run 2 (SIGMA 0.04): (i) and E vacuous (2x true Kelly above the cap
    everywhere) — grid extended with SR 0.01, no threshold moved.
  run 3 (final): A RED in 6 of 25 cells, all true t^2 >= 1.8, the
    plug-in shrink costing 2.0-4.5% of the attainable optimum there and
    GAINING up to 10.8x the optimum where t^2 < 0.1 (relative gain
    largest at the lowest t^2, as the paper claims); B(i) GREEN in every
    cell (at SR 0.01, n=30: STEP over-bets 2x TRUE Kelly 36.2% of the
    time with negative expected growth; SHRINK1 18.8%); B(ii) the
    zero-edge capital is 0.48-0.55 of STEP's against the a-priori 0.5
    bar — missed at n >= 60; B(iii) REFUTED: the zero-clip on a negative
    plug-in Kelly already protects STEP's growth in low-t^2 worlds, so
    the expectation was an analytic error of mine; SHRINK2 does not
    dominate — SHRINK1 ships; C exact (old count floor fooled 100%, new
    0%); D GREEN (largest step change above the floor 0.038 vs the
    step's 0.46 jump); E GREEN. VERDICT: RED on the pre-registration.
    The mechanism is wired PROVISIONAL with the measured trade on the
    record — the ruling is whether that trade (growth paid where the
    edge is already clear, over-betting halved where it is marginal) is
    item 11's intent. Not a gate to be re-run green.

Dated note, 2026-11-13 (F122 / CL-466, session A8): RULED by Hussain,
"yes", option (1), as R-CL466-1 in ledger addendum 1008 (2026-10-30). The
measured trade IS item 11's intent and the 30-observation floor stands
beneath the shrink. This gate's RED is ACCEPTED on that ruling: arms A
and B (ii)/(iii) measure the price of the ruled trade, and the release
gate and the hand-off close read it through `adaptive_apex/governance/
accepted_reds.py` (CL-474). The result above stays as measured. Run it
pointed away from `artifacts/mc_size_by_evidence.json`: it rewrites that
record in place (the LIMIT carried in addendum 1008).
"""
from __future__ import annotations

import json
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from adaptive_apex.testing import evidence_sizing as ev            # noqa: E402
from adaptive_apex.testing.dynamic_envelope import KELLY_FRACTION  # noqa: E402

SEED = 20260916
N_WORLDS = 4000
#: Per-INFORMATIVE-observation (trade-level) SR and dispersion — the
#: live store's shape (S-BG-0238: 7 trades, ~3.4% dispersion each), so
#: the true full Kelly (SR / SIGMA = 0.75 .. 3.75) sits INSIDE the
#: shipped cap of 4. The first run used SIGMA 0.01 (true Kelly 3..20):
#: the cap bound in every cell and the arms compared two under-bets —
#: a harness defect, recorded in addendum 322, not an arithmetic one.
#: 0.01 added after the second run: with true Kelly >= 0.75 and the
#: bet capped at 1.0, 2x true Kelly (>= 1.5) could never be exceeded and
#: criterion (i) and arm E were VACUOUS — a check that cannot fail. A
#: marginal edge (SR 0.01: true Kelly 0.25, 2x = 0.5) is the regime
#: where over-betting is possible at quarter scale. No threshold moved.
SR_GRID = (0.01, 0.03, 0.06, 0.10, 0.15)
N_GRID = (30, 60, 120, 250, 500)
SIGMA = 0.04
NULL_CAPITAL_RATIO = 0.5
M_INF, N_PAD = 7, 419
CONT_RATIO = 0.10
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def _growth(f: np.ndarray, mu: float, sigma: float) -> np.ndarray:
    return f * mu - 0.5 * f * f * sigma * sigma


def _cell(rng: np.random.Generator, sr: float, n: int, w: int) -> dict:
    mu = sr * SIGMA
    x = rng.normal(mu, SIGMA, size=(w, n))
    m = x.mean(axis=1)
    v = x.var(axis=1, ddof=1)
    t2 = n * m * m / v
    k1 = t2 / (1.0 + t2)
    k2 = np.clip(1.0 - 1.0 / np.where(t2 > 0, t2, np.inf), 0.0, 1.0)
    full_hat = np.clip(m / v, 0.0, ev.FULL_KELLY_CAP)   # the shipped cap
    full_true = mu / (SIGMA * SIGMA)
    return {"mu": mu, "full_true": full_true, "t2_true": n * sr * sr,
            "m": m, "v": v, "t2": t2, "k1": k1, "k2": k2, "full_hat": full_hat}


def arm_a(rng: np.random.Generator) -> dict:
    """The paper's own setting is UNCAPPED (raw = m/v); the gate is on
    that replication. The shipped cap's effect is reported beside it."""
    cells, ok = [], True
    for sr in SR_GRID:
        for n in N_GRID:
            c = _cell(rng, sr, n, N_WORLDS)
            raw_u = np.maximum(c["m"] / c["v"], 0.0)
            raw = _growth(raw_u, c["mu"], SIGMA).mean()
            shr = _growth(c["k1"] * raw_u, c["mu"], SIGMA).mean()
            raw_c = _growth(c["full_hat"], c["mu"], SIGMA).mean()
            shr_c = _growth(c["k1"] * c["full_hat"], c["mu"], SIGMA).mean()
            opt = _growth(np.full(N_WORLDS, c["full_true"]), c["mu"], SIGMA).mean()
            cells.append({"sr": sr, "n": n, "t2_true": c["t2_true"],
                          "raw": float(raw), "shrunk": float(shr),
                          "raw_capped": float(raw_c), "shrunk_capped": float(shr_c),
                          "optimum": float(opt),
                          "gain": float(shr - raw),
                          "gain_rel_to_optimum": float((shr - raw) / opt) if opt else None})
            ok &= shr >= raw
    # the RELATIVE gain (vs the attainable optimum) must be largest at
    # the lowest true t^2 — the paper's claim, scale-free
    lo = min(cells, key=lambda r: r["t2_true"])
    ok &= lo["gain_rel_to_optimum"] == max(r["gain_rel_to_optimum"] for r in cells)
    return {"ok": bool(ok), "cells": cells}


def arm_b_e(rng: np.random.Generator) -> dict:
    cells, ok_over2, ok_lowt, dom2 = [], True, True, True
    for sr in SR_GRID:
        for n in N_GRID:
            c = _cell(rng, sr, n, N_WORLDS)
            pol = {"STEP": KELLY_FRACTION * c["full_hat"],
                   "SHRINK1": KELLY_FRACTION * c["k1"] * c["full_hat"],
                   "SHRINK2": KELLY_FRACTION * c["k2"] * c["full_hat"]}
            row = {"sr": sr, "n": n, "t2_true": c["t2_true"]}
            for name, f in pol.items():
                f = np.minimum(f, 1.0)
                row[name] = {
                    "growth": float(_growth(f, c["mu"], SIGMA).mean()),
                    "p_over_full": float((f > c["full_true"]).mean()),
                    "p_over_2x": float((f > 2.0 * c["full_true"]).mean()),
                    "mean_bet": float(f.mean())}
            ok_over2 &= row["SHRINK1"]["p_over_2x"] <= row["STEP"]["p_over_2x"]
            if c["t2_true"] < 1.0 / 3.0:
                ok_lowt &= row["SHRINK1"]["growth"] >= row["STEP"]["growth"]
            dom2 &= (row["SHRINK2"]["p_over_2x"] <= row["SHRINK1"]["p_over_2x"]
                     and row["SHRINK2"]["growth"] >= row["SHRINK1"]["growth"])
            cells.append(row)
    # zero-edge capital: mu = 0 worlds at every n
    null = []
    ok_null = True
    for n in N_GRID:
        x = rng.normal(0.0, SIGMA, size=(N_WORLDS, n))
        m, v = x.mean(axis=1), x.var(axis=1, ddof=1)
        t2 = n * m * m / v
        full = np.clip(m / v, 0.0, ev.FULL_KELLY_CAP)
        step = (KELLY_FRACTION * full).mean()
        shr = (KELLY_FRACTION * t2 / (1 + t2) * full).mean()
        null.append({"n": n, "STEP": float(step), "SHRINK1": float(shr),
                     "ratio": float(shr / step) if step > 0 else None})
        ok_null &= shr <= NULL_CAPITAL_RATIO * step
    any_lowt = any(r["t2_true"] < 1.0 / 3.0 for r in cells)
    max_over2 = {p: max(r[p]["p_over_2x"] for r in cells)
                 for p in ("STEP", "SHRINK1", "SHRINK2")}
    ok_e = max_over2["SHRINK1"] <= max_over2["STEP"]
    return {"ok": bool(ok_over2 and ok_lowt and ok_null and ok_e),
            "ok_over_2x_every_cell": bool(ok_over2),
            "ok_low_t2_growth": bool(ok_lowt), "low_t2_cells_exist": any_lowt,
            "ok_null_capital": bool(ok_null),
            "shrink2_dominates": bool(dom2), "ships": "SHRINK2" if dom2 else "SHRINK1",
            "max_p_over_2x": max_over2, "ok_bound_E": bool(ok_e),
            "cells": cells, "null_edge": null}


def arm_c(rng: np.random.Generator) -> dict:
    """After the first run's finding the module computes on informative
    observations, so the pin is EXACT equality (a tolerance would hide a
    regression to padded moments); the old count-floor path
    (`kelly_fraction`) is measured beside it for the record."""
    from adaptive_apex.testing.dynamic_envelope import kelly_fraction
    hits_k, hits_f, old_fooled, new_fooled = 0, 0, 0, 0
    w = N_WORLDS // 4
    for _ in range(w):
        inf = rng.normal(0.004, 0.02, size=M_INF).tolist()
        padded = inf + [0.0] * (N_PAD - M_INF)
        a = ev.evidence_sizing(inf, floor=2)
        b = ev.evidence_sizing(padded, floor=2)
        hits_k += a.shrink == b.shrink
        hits_f += a.sized_fraction == b.sized_fraction
        # the old path: a number on the padded series, None on the seven
        old_fooled += (kelly_fraction(padded) is not None and kelly_fraction(inf) is None)
        new_fooled += (ev.evidence_sizing(padded).status != ev.UNSIZED_BELOW_FLOOR)
    return {"ok": bool(hits_k == w and hits_f == w and new_fooled == 0),
            "shrink_exact_rate": hits_k / w, "fraction_exact_rate": hits_f / w,
            "old_count_floor_fooled_rate": old_fooled / w,
            "new_floor_fooled_rate": new_fooled / w,
            "m_informative": M_INF, "n_padded": N_PAD}


def arm_d(rng: np.random.Generator) -> dict:
    sr = 0.06
    mu = sr * SIGMA
    w = 1000
    exp_step, exp_shr = [], []
    for n in range(29, 301):
        x = rng.normal(mu, SIGMA, size=(w, n))
        m, v = x.mean(axis=1), x.var(axis=1, ddof=1)
        t2 = n * m * m / v
        full = np.clip(m / v, 0.0, ev.FULL_KELLY_CAP)
        step = 0.0 if n < 30 else float((KELLY_FRACTION * full).mean())
        shr = 0.0 if n < 30 else float((KELLY_FRACTION * t2 / (1 + t2) * full).mean())
        exp_step.append(step)
        exp_shr.append(shr)
    step_jump = exp_step[1] - exp_step[0]                 # 29 -> 30
    shr_jump_at_floor = exp_shr[1] - exp_shr[0]
    shr_max_after = max(abs(b - a) for a, b in zip(exp_shr[1:], exp_shr[2:]))
    # the shrunk ramp's own jump at the floor is what the floor still
    # costs — reported, not gated (the floor is ruled); the gate is on
    # the ramp ABOVE the floor.
    return {"ok": bool(shr_max_after <= CONT_RATIO * step_jump),
            "step_jump_at_30": step_jump, "shrink_jump_at_30": shr_jump_at_floor,
            "shrink_max_step_change_above_30": shr_max_after,
            "shrink_over_step_at_30": shr_jump_at_floor / step_jump if step_jump else None,
            "expected_size_at": {str(n): (exp_step[n - 29], exp_shr[n - 29])
                                 for n in (30, 60, 120, 250, 300)}}


def arm_e_construction(rng: np.random.Generator) -> dict:
    raised = 0
    for _ in range(2000):
        n = int(rng.integers(30, 400))
        x = rng.normal(rng.uniform(-0.002, 0.004), rng.uniform(0.001, 0.05), size=n)
        try:
            r = ev.evidence_sizing(x.tolist())
            ev.assert_within_two_kelly(r.sized_fraction, r.full_kelly)
        except Exception:      # noqa: BLE001 — any raise on a shipped record is RED
            raised += 1
    return {"ok": raised == 0, "raised": raised}


def main() -> int:
    rng = np.random.default_rng(SEED)
    rep = {"seed": SEED, "worlds": N_WORLDS, "sr_grid": SR_GRID, "n_grid": N_GRID}
    rep["A"] = arm_a(rng)
    rep["BE"] = arm_b_e(rng)
    rep["C"] = arm_c(rng)
    rep["D"] = arm_d(rng)
    rep["E_construction"] = arm_e_construction(rng)
    rep["verdict"] = "GREEN" if all(rep[a]["ok"] for a in
                                    ("A", "BE", "C", "D", "E_construction")) else "RED"
    out = os.path.join(ROOT, "artifacts", "mc_size_by_evidence.json")
    with open(out, "w", encoding="utf-8") as fh:
        json.dump(rep, fh, indent=1, default=float)
    slim = {k: ({kk: vv for kk, vv in v.items() if kk != "cells"}
                if isinstance(v, dict) else v) for k, v in rep.items()}
    print(json.dumps(slim, indent=1, default=float))
    return 0 if rep["verdict"] == "GREEN" else 1


if __name__ == "__main__":
    sys.exit(main())
