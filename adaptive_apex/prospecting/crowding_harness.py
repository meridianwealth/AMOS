"""Planted-world gate for crowding v2 — zero KC4, must pass before
switch-on (ratified instruction, 2026-09-02; addendum 178).

Six worlds, each with a KNOWN truth, each proving one design step
necessary (reference bands from the operator's 60-seed run):

  A sector co-movement, no crowding      -> ~0     (0.00 +- 0.02)
  B sector + planted crowding            -> high   (0.26 +- 0.05)
  C pure noise                           -> ~0     (0.00 +- 0.02)
  D crowding only                        -> high   (0.26 +- 0.05)
  E picks' sector loading jumps, no crowd-> ~0     (0.00 +- 0.02; FIXED
                                            betas fail at 0.24 — step 1)
  F hidden factor on everyone, no crowd  -> ~0     (-0.01 +- 0.04; NO
                                            benchmark fails at 0.34 — step 3)

Raw-return comomentum reads 0.47-0.71 in EVERY world — v1 was blind by
construction; the harness computes that diagnostic too, for the record.

THE GATE: every no-crowding world must sit inside its noise band and both
crowded worlds must read high, else the term stays OFF — the gate record
is simply not written, and the index wiring refuses an absent record.
Fresh seeds per run (H9's lesson): the caller supplies `seed_base`; this
module reads no clock and draws nothing unseeded.

Calibration note (R1): the crowding factor is drawn at sigma_c = 0.6 x
sigma_idio, giving expected selected-set residual correlation
sigma_c^2/(sigma_c^2+sigma_idio^2) = 0.265 — the reference table's 0.26.
The operator's reference sim (/home/claude/crowdsim.py) is absent from
this machine; reproducing the table from the written spec IS the
equivalence check, and the run record says which machine produced it.
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Mapping, Tuple

import numpy as np

from adaptive_apex.prospecting.crowding import (
    BETA_WINDOW,
    COMOMENTUM_WINDOW,
    comomentum,
    mean_pairwise_correlation,
    rolling_residuals,
)

T_WEEKS = 160         #: > BETA_WINDOW + COMOMENTUM_WINDOW + jump margin
N_SELECTED = 15
N_BENCH = 15
SIG_MARKET = 0.02
SIG_SECTOR = 0.015
SIG_IDIO = 0.02
SIG_CROWD = 0.6 * SIG_IDIO   #: calibrated to the 0.26 reference (R1 above)
SIG_HIDDEN = 0.015
JUMP_AT = T_WEEKS - BETA_WINDOW - COMOMENTUM_WINDOW  #: E's loading jump —
#: one full beta window before the measurement window, so ROLLING betas
#: fully adapt while FIXED betas stay wrong.

WORLDS = ("A", "B", "C", "D", "E", "F")
#: (lo, hi) acceptance bands per world — the reference mean +- 3 x its sd.
BANDS = {"A": (-0.06, 0.06), "B": (0.11, 0.41), "C": (-0.06, 0.06),
         "D": (0.11, 0.41), "E": (-0.06, 0.06), "F": (-0.13, 0.11)}


def _world(world: str, rng: np.random.Generator):
    """Returns (returns TxN, factors Tx2). Columns 0..14 selected."""
    n = N_SELECTED + N_BENCH
    m = rng.normal(0, SIG_MARKET, T_WEEKS)
    s = rng.normal(0, SIG_SECTOR, T_WEEKS)
    idio = rng.normal(0, SIG_IDIO, (T_WEEKS, n))
    crowd = rng.normal(0, SIG_CROWD, T_WEEKS)
    hidden = rng.normal(0, SIG_HIDDEN, T_WEEKS)

    beta_m = np.ones(n)
    beta_s = np.zeros(n)
    r = idio.copy()
    if world in ("A", "B", "E", "F"):
        beta_s = np.ones(n)
    r += np.outer(m, beta_m)
    if world == "E":
        # Selected instruments' sector loading doubles at JUMP_AT.
        loading = np.outer(s, beta_s)
        loading[JUMP_AT:, :N_SELECTED] *= 2.0
        r += loading
    else:
        r += np.outer(s, beta_s)
    if world in ("B", "D"):
        r[:, :N_SELECTED] += crowd[:, None]
    if world == "F":
        r += hidden[:, None]  # on EVERYONE, absent from the factor set
    if world in ("C", "D"):
        r -= np.outer(m, beta_m)  # C/D: no market either — pure noise base
    return r, np.column_stack([m, s])


def measure_world(world: str, seed: int) -> Mapping[str, float]:
    """One seed's read of one world: the v2 measure plus the two
    diagnostics that prove steps 1 and 3 necessary."""
    rng = np.random.default_rng(seed)
    returns, factors = _world(world, rng)

    resid = rolling_residuals(returns, factors)
    value, _ = comomentum(resid[:, :N_SELECTED], resid[:, N_SELECTED:])

    # Diagnostic: FIXED betas (one full-sample OLS) — fails world E.
    X = np.column_stack([np.ones(T_WEEKS), factors])
    beta, *_ = np.linalg.lstsq(X, returns, rcond=None)
    fixed_resid = returns - X @ beta
    fixed_value, _ = comomentum(fixed_resid[:, :N_SELECTED],
                                fixed_resid[:, N_SELECTED:])

    # Diagnostic: NO benchmark (selected-set correlation alone) — fails F.
    unbenchmarked = mean_pairwise_correlation(
        resid[-COMOMENTUM_WINDOW:, :N_SELECTED])

    # Diagnostic: raw returns, no residualisation, no benchmark — v1.
    raw = mean_pairwise_correlation(returns[-COMOMENTUM_WINDOW:, :N_SELECTED])

    return {"v2": value, "fixed_beta": fixed_value,
            "no_benchmark": unbenchmarked, "raw_v1": raw}


def run_gate(*, seed_base: int, n_seeds: int, run_on: str,
             out_path=None) -> Mapping:
    """The gate: n_seeds fresh worlds per letter. Writes the gate record
    ONLY on a pass — an absent record keeps the term off, fail-closed."""
    results = {w: [] for w in WORLDS}
    for w in WORLDS:
        for i in range(n_seeds):
            results[w].append(measure_world(w, seed_base + 1000 * ord(w) + i))
    summary = {}
    passed = True
    for w in WORLDS:
        vals = np.array([r["v2"] for r in results[w]])
        mean, sd = float(vals.mean()), float(vals.std())
        lo, hi = BANDS[w]
        ok = lo <= mean <= hi
        passed = passed and ok
        summary[w] = {
            "mean": round(mean, 4), "sd": round(sd, 4),
            "band": [lo, hi], "ok": ok,
            "fixed_beta_mean": round(float(np.mean(
                [r["fixed_beta"] for r in results[w]])), 4),
            "no_benchmark_mean": round(float(np.mean(
                [r["no_benchmark"] for r in results[w]])), 4),
            "raw_v1_mean": round(float(np.mean(
                [r["raw_v1"] for r in results[w]])), 4),
        }
    record = {
        "gate": "crowding-v2 planted worlds",
        "passed": passed,
        "run_on": run_on,
        "seed_base": seed_base, "n_seeds": n_seeds,
        "windows": {"beta": BETA_WINDOW, "comomentum": COMOMENTUM_WINDOW},
        "factor_set": "market + segment (two-factor rolling OLS)",
        "residual_method": "Lewellen-Nagel rolling 52-week OLS, strictly trailing",
        "reference_sim_note": ("/home/claude/crowdsim.py absent from this "
                               "machine; bands reproduced from the ratified "
                               "instruction's table"),
        "worlds": summary,
    }
    if passed and out_path is not None:
        p = Path(out_path)
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(json.dumps(record, indent=2, sort_keys=True),
                     encoding="utf-8")
    return record


def gate_is_open(path) -> Tuple[bool, str]:
    """The switch-on check the index wiring must call: an absent or
    failed record keeps crowding OFF."""
    p = Path(path)
    if not p.exists():
        return False, ("no gate record — the planted worlds have not "
                       "passed on this machine; crowding stays OFF")
    record = json.loads(p.read_text(encoding="utf-8"))
    if not record.get("passed"):
        return False, "gate record exists but did not pass; crowding OFF"
    return True, (f"gate passed {record.get('run_on')} "
                  f"(seeds {record.get('seed_base')}+{record.get('n_seeds')})")
