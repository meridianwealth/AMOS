"""An empirical-Bayes reading of a judged batch: what the control discards, and each row's evidence
shrunk toward its family's. NEVER DECIDING, AND WIRED NOWHERE (CL-1306, F301; session A6, 2026-12-24).

**ITS GATE IS RED — READ THIS FIRST.** The registered gate `scripts/mc_cl1306_eb_reading.py`
(pre-registration d8f43153, run `research/data/R-CL1305/gate2_run.txt`) failed BOTH green criteria:
(a) under no real edge, the missed-edge estimate reads about 2 to 4 rows where there are none (the
min(1, .) floor on pi0 and the max(0, .) floor on the missed count leave only upward noise); (b) the
normal-normal EB calls land on true nulls in about 13% to 100% of calls, because a point mass of
nulls is not a normal prior. By the pre-registration, a breached GREEN criterion is the finding and
the reading is not wired: `batch_control`'s week record does not carry it
(`tests/test_cl1306_eb_evaluation.py` pins that). This module is the SEAM (S5) a variant is built
in, against a new pre-registration; until one passes, no number from it is evidence.

THE GAP, NAMED BEFORE THE BUILD (R3). Every selection statistic in the estate is frequentist and
per-candidate: KC4's SPA, the cross-rule door, the weekly BHY at q 0.05 (`batch_control`, ruled
f5c169cc). BHY bounds the false discoveries and says nothing about the misses, so a week that
promotes 0 of 43 judged rows reads the same as a week with nothing to find. Measured on the live
stores 2026-12-24: week 2026-W51 promoted 0 of 43 while its door_p values read a Storey pi0 of 0.42,
about 25 non-null rows (`research/R-CL1305-stepdown-and-eb.md` section 4). The full-text contrary
literature says the corrections miss real edges (Jensen, Kelly & Pedersen 2023 p.37; Harvey & Liu
2020 p.25).

THE MECHANISM, two readings:
* `missed_reading` — Storey's pi0 at `PI0_LAMBDA`, the estimated non-null count m(1 - pi0), the
  estimated true discoveries R - min(R, pi0 m t) at the control's threshold t, and the estimated
  MISSED edges, the difference. A week under `MIN_M` rows is UNMEASURED, never a number.
* `eb_shrink` — a normal-normal empirical Bayes per family on the z scale (z = Phi^-1(1 - p), unit
  sampling variance): the family mean as prior mean, tau^2 by moments (sample variance minus 1,
  floored at 0), each row's posterior mean, sd and P(theta > 0). The posterior variance carries the
  prior mean's own uncertainty (1/n of the family), so a family of one is not made certain.

WHAT IT DOES NOT DO. It moves no decision: BHY decides the week, and whether a missed-edge reading
should move q re-opens f5c169cc (R-CL1306-1, PROVISIONAL, record only, routed to amos-assistant).
Its linear shrinkage is NOT Harvey & Liu's (2015) nonlinear haircut, which the full text says
penalises marginal rules most; the EB calls are therefore gated on planted worlds
(`scripts/mc_cl1306_eb_reading.py`) and carried as a reading.

CALIBRATION, R4 clause (c). door_p's tail error was measured only at alpha 2e-5 to 1e-2
(R-CL1346-1); pi0 reads the BODY, p > 0.5, where no measurement exists. The reading says so on
every record; the absence of a measurement places no bound on the error.

DETERMINISM: pure functions of their inputs, no clock, no randomness.
"""

from __future__ import annotations

import math
from statistics import NormalDist
from typing import Mapping, Optional, Sequence

#: R1 — CHOSEN A PRIORI: the midpoint of (0, 1), where a null p is uniform and a non-null p with a
#: z mean of 2 or more falls in under 3% of draws. Its bias on planted worlds is measured by
#: `scripts/mc_cl1306_eb_reading.py` criterion (a); the literature source for it (Storey 2002) is
#: NOT USED, not read in full this session.
PI0_LAMBDA = 0.5
#: R1 — CHOSEN A PRIORI: below 20 rows, (1 - lambda) m is under 10 expected null p's above lambda
#: and one row moves pi0 by 0.1 or more; the week reads UNMEASURED.
MIN_M = 20
#: R1 — CHOSEN A PRIORI: an EB "call" is a posterior P(theta > 0) of at least 0.95, the one-sided
#: mirror of the door's 5%. Its false-call share is measured by the gate's criterion (b).
CALL_LEVEL = 0.95

#: The registered gate's verdict on these readings (research/R-CL1305-stepdown-and-eb.md section 10).
GATE_STATE = "RED"

READ = "READ"
UNMEASURED = "UNMEASURED"
RULING = "R-CL1306-1"
CALIBRATION_NOTE = ("door_p's calibration is measured only at alpha 2e-5 to 1e-2 (R-CL1346-1); pi0 "
                    "reads p > lambda, where it is UNMEASURED: no bound on the error is implied "
                    "(R4 clause (c))")

_N = NormalDist()


class EBMisuse(Exception):
    pass


def missed_reading(pvalues: Sequence[Optional[float]], *, discoveries: int, threshold: float,
                   lam: float) -> dict:
    """The missed-edge estimate of one batch. A row without a p enters at 1, BHY's own rule.
    `lam` is required, R-KILL-2's rule: a default is a ruling taken by the signature."""
    if not 0.0 < lam < 1.0:
        raise EBMisuse(f"lambda={lam} is not in (0, 1)")
    if discoveries < 0 or not threshold >= 0.0:
        raise EBMisuse("discoveries and threshold must be non-negative")
    m = len(pvalues)
    unscored = sum(1 for p in pvalues if p is None)
    out = {"state": UNMEASURED, "m": m, "unscored": unscored, "lambda": lam,
           "discoveries": int(discoveries), "threshold": threshold, "pi0": None,
           "non_null_est": None, "true_discoveries_est": None, "missed_est": None,
           "decides": False, "calibration": CALIBRATION_NOTE,
           "ruling": f"{RULING} (PROVISIONAL, record only)"}
    if m < MIN_M:
        out["reason"] = f"{m} rows, under MIN_M {MIN_M}: pi0 is not resolvable"
        return out
    ps = [1.0 if p is None else float(p) for p in pvalues]
    pi0 = min(1.0, sum(1 for p in ps if p > lam) / ((1.0 - lam) * m))
    non_null = m * (1.0 - pi0)
    false_disc = min(float(discoveries), pi0 * m * threshold)
    true_disc = discoveries - false_disc
    out.update(state=READ, pi0=pi0, non_null_est=non_null, true_discoveries_est=true_disc,
               missed_est=max(0.0, non_null - true_disc))
    return out


def z_of(p: float) -> float:
    """One-sided p to z, clipped so p of 0 or 1 reads a finite z."""
    return _N.inv_cdf(1.0 - min(1.0 - 1e-12, max(1e-12, float(p))))


def eb_shrink(z: Sequence[float], groups: Sequence[str]) -> list:
    """Normal-normal EB per group on the z scale (unit sampling variance). One dict per input, in
    order: group, z, prior_mean, tau2, shrink (the weight on the prior mean), posterior_mean,
    posterior_sd, p_positive."""
    if len(z) != len(groups):
        raise EBMisuse("z and groups differ in length")
    by: dict = {}
    for v, g in zip(z, groups):
        by.setdefault(g, []).append(float(v))
    prior = {}
    for g, vs in by.items():
        n = len(vs)
        mean = sum(vs) / n
        var = sum((v - mean) ** 2 for v in vs) / (n - 1) if n > 1 else 0.0
        prior[g] = (mean, max(0.0, var - 1.0), n)
    out = []
    for v, g in zip(z, groups):
        mean, tau2, n = prior[g]
        b = 1.0 / (1.0 + tau2)
        post = b * mean + (1.0 - b) * float(v)
        var = (1.0 - b) + b * b / n
        sd = math.sqrt(var)
        out.append({"group": g, "z": float(v), "prior_mean": mean, "tau2": tau2, "shrink": b,
                    "posterior_mean": post, "posterior_sd": sd,
                    "p_positive": _N.cdf(post / sd)})
    return out


def week_reading(rows: Sequence[Mapping], *, discoveries: Sequence[str], threshold: float) -> dict:
    """The week record's `eb_reading`: `rows` carry batch_id, door_p and family; `discoveries` are
    BHY's. Calls the control refused are named, so a reader can follow them forward."""
    ps = [r.get("door_p") for r in rows]
    miss = missed_reading(ps, discoveries=len(discoveries), threshold=threshold, lam=PI0_LAMBDA)
    scored = [r for r in rows if r.get("door_p") is not None]
    shr = eb_shrink([z_of(r["door_p"]) for r in scored],
                    [str(r.get("family") or "unknown") for r in scored]) if scored else []
    disc = set(discoveries)
    calls = [r["batch_id"] for r, s in zip(scored, shr) if s["p_positive"] >= CALL_LEVEL]
    fams = {}
    for s in shr:
        fams.setdefault(s["group"], {"n": 0, "prior_mean": s["prior_mean"], "tau2": s["tau2"]})
        fams[s["group"]]["n"] += 1
    return {"missed": miss, "families": fams, "call_level": CALL_LEVEL,
            "calls": len(calls), "calls_refused": [c for c in calls if c not in disc],
            "decides": False, "ruling": f"{RULING} (PROVISIONAL, record only)",
            "method": "Storey pi0 at lambda 0.5; normal-normal EB per family on z = Phi^-1(1 - door_p)"}
