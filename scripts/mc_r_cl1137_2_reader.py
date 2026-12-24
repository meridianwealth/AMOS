"""MC gate for R-CL1137-2 (F283 / CL-1137, addendum 2038, session A2): a reader of the matured paper
credits that steers the fabric's patch attention. Registered in research/R-CL1137-2-credit-reader.md
section 4 (7c64aac0). RX, RD1 and RD0 are written HERE because the cluster is ruling-blocked; on
adoption they move unchanged into the fabric, pinned by a test against this file.

THE CLAIM UNDER TEST. An empirical-Bayes posterior multiplier (RX) tilts attention on pure noise at most
half as much as the router's a-priori shrunk credit (RD1), at our measured count of 5 credits a quarter
and at ten times it, while the evidence it steers on is collected adaptively.

Run:
  py -3.14 scripts/mc_r_cl1137_2_reader.py --fresh YYYYMMDD --out artifacts/R-CL1137-2/gate.json
  py -3.14 scripts/mc_r_cl1137_2_reader.py --fresh 0 --reps 20 --smoke   (crash-only, no record)
"""
from __future__ import annotations

import argparse
import json
import math
import pathlib
import random
import statistics
import sys

HERE = pathlib.Path(__file__).resolve().parents[1]
if str(HERE) not in sys.path:
    sys.path.insert(0, str(HERE))

from adaptive_apex.prospecting.capped_credit import moment_tau2  # noqa: E402

R24 = {
    "red": ["RD1: the router's a-priori shrunk credit as a tilt; (b) requires it to move attention "
            "off uniform under W0 at N 5 by more than 0.05 total variation"],
    "green": ["RX: the EB posterior multiplier; (a) its W0 tilt at most half RD1's at N 5 and 50"],
    "same_path": "capped_credit.moment_tau2 (imported); RX, RD1, RD0 here, to move unchanged on adoption",
    "seeds": {"fixed": [1137, 2038], "fresh": "the run day as YYYYMMDD"},
}

# --- the readers (to move unchanged on adoption) ----------------------------------------------
KAPPA = 0.5
ROUTER_K = 4.0


def _phi(x: float) -> float:
    return 0.5 * (1.0 + math.erf(x / math.sqrt(2.0)))


def pooled_var(credits: dict) -> float | None:
    ss, df = 0.0, 0
    for v in credits.values():
        if len(v) >= 2:
            m = statistics.fmean(v)
            ss += sum((x - m) ** 2 for x in v)
            df += len(v) - 1
    return ss / df if df > 0 else None


def rx_multipliers(credits: dict, patches) -> dict:
    """RX: EB posterior P(mean > 0) per patch, m = 1 + KAPPA (2p - 1); tau^2 truncated at 0."""
    t2 = moment_tau2([v for v in credits.values() if len(v) >= 2])
    t2 = max(0.0, t2) if t2 is not None else 0.0
    s2 = pooled_var(credits)
    allc = [x for v in credits.values() for x in v]
    mu0 = statistics.fmean(allc) if allc else 0.0
    out = {}
    for p in patches:
        v = credits.get(p, [])
        if not v or s2 is None or s2 <= 0.0:
            out[p] = 1.0
            continue
        se2 = s2 / len(v)
        w = t2 / (t2 + se2) if (t2 + se2) > 0 else 0.0
        mean = w * statistics.fmean(v) + (1 - w) * mu0
        sd = math.sqrt(w * se2) if w > 0 else 0.0
        if sd == 0.0:
            prob = 0.5   # no spread beyond noise: every patch sits at the prior
        else:
            prob = _phi(mean / sd)
        out[p] = 1.0 + KAPPA * (2.0 * prob - 1.0)
    return out


def rd1_multipliers(credits: dict, patches) -> dict:
    """RD1: the router's shrunk credit n/(n+K) x mean, over the pooled sd, clipped to [-1, 1]."""
    s2 = pooled_var(credits)
    sd = math.sqrt(s2) if s2 and s2 > 0 else None
    out = {}
    for p in patches:
        v = credits.get(p, [])
        if not v or sd is None:
            out[p] = 1.0
            continue
        z = (len(v) / (len(v) + ROUTER_K)) * statistics.fmean(v) / sd
        out[p] = 1.0 + KAPPA * max(-1.0, min(1.0, z))
    return out


def rd0_multipliers(credits: dict, patches) -> dict:
    return {p: 1.0 for p in patches}


READERS = {"RX": rx_multipliers, "RD1": rd1_multipliers, "RD0": rd0_multipliers}

# --- the world ---------------------------------------------------------------------------------
PATCHES = [f"p{i:02d}" for i in range(18)]
BOUNDARIES = 12
SIGMA = 2.5e-4
NS = (5, 50)
SPECIAL = PATCHES[:3]


def mu_of(world, p):
    if world == "W+" and p in SPECIAL:
        return SIGMA
    if world == "W-" and p in SPECIAL:
        return -SIGMA
    return 0.0


def shares(m):
    tot = sum(m.values())
    return {p: v / tot for p, v in m.items()}


def tv(sh):
    u = 1.0 / len(sh)
    return 0.5 * sum(abs(v - u) for v in sh.values())


def one(rng, world, n, reader):
    credits: dict = {}
    sh = {p: 1.0 / len(PATCHES) for p in PATCHES}
    trace = {}
    for b in range(1, BOUNDARIES + 1):
        ps, ws = list(sh), [sh[p] for p in sh]
        for _ in range(n):
            p = rng.choices(ps, ws)[0]
            credits.setdefault(p, []).append(rng.gauss(mu_of(world, p), SIGMA))
        sh = shares(READERS[reader](credits, PATCHES))
        if b in (4, 8, 12):
            trace[b] = {"special_share": sum(sh[p] for p in SPECIAL), "tv": tv(sh)}
    est = [statistics.fmean(credits[p]) for p in SPECIAL if credits.get(p)]
    trace["special_est_mean"] = statistics.fmean(est) if est else None
    return trace


def run_seed(seed, reps):
    out = {}
    for n in NS:
        for world in ("W0", "W+", "W-"):
            for reader in READERS:
                key = f"N{n}|{world}|{reader}"
                rng = random.Random(f"{seed}|{key}")
                rs = [one(rng, world, n, reader) for _ in range(reps)]
                cell = {f"special_share_b{b}": round(statistics.fmean(r[b]["special_share"] for r in rs), 4)
                        for b in (4, 8, 12)}
                cell["tv_b12"] = round(statistics.fmean(r[12]["tv"] for r in rs), 4)
                ests = [r["special_est_mean"] for r in rs if r["special_est_mean"] is not None]
                cell["special_est_mean"] = statistics.fmean(ests) if ests else None
                cell["special_true_mu"] = mu_of(world, SPECIAL[0])
                out[key] = cell
    return out


def criteria(per):
    a, b = {}, {}
    for s, c in per.items():
        a[s] = {str(n): c[f"N{n}|W0|RX"]["tv_b12"] <= 0.5 * c[f"N{n}|W0|RD1"]["tv_b12"] for n in NS}
        b[s] = c["N5|W0|RD1"]["tv_b12"] > 0.05
    return {"a": a, "a_every_seed": all(all(v.values()) for v in a.values()),
            "b_red_caught": b, "b_every_seed": all(b.values())}


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--fresh", type=int, required=True)
    ap.add_argument("--reps", type=int, default=2000)
    ap.add_argument("--smoke", action="store_true")
    ap.add_argument("--out")
    a = ap.parse_args(argv)
    if a.smoke:
        per = {"0": run_seed(0, a.reps)}
        print(json.dumps({"smoke": True, "cells": len(per["0"])}))
        return 0
    seeds = R24["seeds"]["fixed"] + [a.fresh]
    per = {str(s): run_seed(s, a.reps) for s in seeds}
    crit = criteria(per)
    if not crit["b_every_seed"]:
        outcome = "VOID-RED-NOT-CAUGHT"
    else:
        outcome = "PASS" if crit["a_every_seed"] else "FAIL"
    rec = {"gate": "mc_r_cl1137_2_reader", "outcome": outcome, "criteria": crit, "per_seed": per,
           "r24": R24, "reps": a.reps}
    from adaptive_apex.governance.gate_report import write_record
    write_record(json.dumps(rec, indent=1) + "\n", a.out)
    print(json.dumps({"outcome": outcome, "criteria": crit}, indent=1))
    return 0 if outcome == "PASS" else 1


if __name__ == "__main__":
    raise SystemExit(main())
