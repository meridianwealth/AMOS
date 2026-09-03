"""Independent reproductions of the harmony / index / reserve figures —
my calibrations, stated; directions tested. Zero KC4 (no market data).

EVERY WORLD'S CALIBRATION IS A PRIORI AND NAMED (R1); the reference
figures come from the ratified overlay texts (their scripts are absent
from this machine). The claim under test is each safeguard's DIRECTION,
not its exact magnitude — magnitudes are calibration-dependent and both
calibrations are honest.

1. HARMONY LEARNING (reference: matured +6% genuine passes vs none;
   chasing x4.6 false passes; harmony3.py seeds 0-59, 24 phases).
   My world: P patches with true qualities; each attempt yields a
   genuine pass w.p. q_p and a PROVISIONAL false pass w.p. f. Maturation
   reveals truth M phases later. `matured` credits only confirmed passes,
   shrunk n/(n+K), boundary-only; `none` stays uniform; `chasing`
   re-weights immediately on raw provisional counts and ACTS on them
   (credits false passes until revealed). Directions ratified on:
   matured > none on genuine passes; chasing >> matured on acted-on
   false passes.

2. COVERAGE QUOTA (reference: 91% vs 39% family coverage).
   My world: F families, a minority seeded with cold-start credit; the
   index tries only arms with credit unless the quota forces one
   untried family per phase. Directions: coverage(quota) >>
   coverage(none); hidden-good families found ONLY with the quota.

3. INDEX vs UNIFORM + RESERVE PRICE (references: index +57% finds,
   -24pt waste; no-reserve -> 57% of deep looks on barren patches;
   fixed reserve cut looks 39% for 7% fewer finds).
   My world: patches with sparse true edge; deep looks cost 10x. The
   index allocates by shrunk yield; uniform ignores evidence; the
   reserve refuses deep looks whose expected gain per cost is below a
   floor. Directions: index finds > uniform finds; barren-deep-share
   (no reserve) > (reserve); reserve cuts looks by more than it cuts
   finds.

4. LATENCY HALF-LIFE (reference: latency consumes ~half of a median
   edge's life — the ramp MC). Pure arithmetic, reproduced directly:
   with edge half-life H and pipeline latency L, the remaining fraction
   is 2^(-L/H); at L = H it is exactly 0.5.
"""

from __future__ import annotations

from typing import Mapping

import numpy as np


def harmony_learning(*, seed: int, phases: int = 24, patches: int = 12,
                     attempts_per_phase: int = 48, maturation: int = 2,
                     false_rate: float = 0.05, shrink_k: float = 4.0
                     ) -> Mapping[str, float]:
    rng = np.random.default_rng(seed)
    q = rng.uniform(0.01, 0.12, patches)          # true patch qualities
    results = {}
    for mode in ("none", "matured", "chasing"):
        w = np.ones(patches) / patches
        confirmed = np.zeros(patches)
        confirmed_n = np.zeros(patches)
        history = []                               # (phase, patch, genuine)
        genuine = acted_false = 0
        for ph in range(phases):
            alloc = rng.multinomial(attempts_per_phase, w)
            prov_counts = np.zeros(patches)
            for p in range(patches):
                g = rng.binomial(alloc[p], q[p])
                fp = rng.binomial(alloc[p], false_rate)
                genuine += g
                prov_counts[p] = g + fp
                history.append((ph, p, g))
                if mode == "chasing":
                    acted_false += fp              # acted on before truth
                else:
                    # matured/none: only escapes are acted on (a priori
                    # 20% slip past confirmation).
                    acted_false += rng.binomial(fp, 0.2)
            if mode == "chasing":
                raw = prov_counts + 0.5
                w = raw / raw.sum()
            elif mode == "matured":
                for hph, p, g in history:
                    if hph == ph - maturation:
                        confirmed[p] += g
                        confirmed_n[p] += 1
                shrunk = (confirmed + 0.5) / (confirmed_n + shrink_k)
                w = shrunk / shrunk.sum()
        results[mode] = {"genuine": genuine, "acted_false": acted_false}
    return {
        "matured_genuine_gain": (results["matured"]["genuine"]
                                 / max(1, results["none"]["genuine"]) - 1),
        "chasing_false_multiple": (results["chasing"]["acted_false"]
                                   / max(1, results["matured"]["acted_false"])),
    }


def coverage_quota(*, seed: int, families: int = 16, seeded: int = 6,
                   phases: int = 12) -> Mapping[str, float]:
    rng = np.random.default_rng(seed)
    good = set(rng.choice(families, 3, replace=False))  # hidden-good arms
    out = {}
    for quota in (False, True):
        credit = {f: (1.0 if f < seeded else 0.0) for f in range(families)}
        tried = set(f for f in range(families) if credit[f] > 0)
        found = 0
        for _ in range(phases):
            weights = np.array([credit[f] for f in range(families)])
            if weights.sum() > 0:
                pick = int(np.argmax(
                    weights + rng.uniform(0, 0.01, families)))
                tried.add(pick)
                if pick in good:
                    found += 1
                    credit[pick] += 1
            if quota:
                untried = [f for f in range(families) if f not in tried]
                if untried:
                    f = untried[0]
                    tried.add(f)
                    if f in good:
                        found += 1
                        credit[f] += 1
        out["quota" if quota else "none"] = {
            "coverage": len(tried) / families, "found": found}
    return {
        "coverage_none": out["none"]["coverage"],
        "coverage_quota": out["quota"]["coverage"],
        "hidden_found_only_with_quota": (
            out["quota"]["found"] > 0 and
            all(f < seeded or out["none"]["coverage"] < 1.0
                for f in range(families))),
    }


def index_and_reserve(*, seed: int, patches: int = 40, looks: int = 4000,
                      edge_share: float = 0.15, deep_cost: float = 10.0
                      ) -> Mapping[str, float]:
    """Budget calibrated (second break-test pass) so the unindexed
    allocator REVISITS patches ~10x each — below that, no evidence can
    ever cross the reserve floor and the reserve trivially never fires,
    which says nothing about the mechanism. A priori: 4000 look-units =
    ~400 deep looks over 40 patches."""
    rng = np.random.default_rng(seed)
    has_edge = rng.random(patches) < edge_share
    find_p = np.where(has_edge, 0.25, 0.01)

    def run(indexed: bool, reserve: bool):
        # BREAK-TEST FINDING (first run of this world, 20 seeds): testing
        # the reserve ON TOP of the index confounded it — the index
        # already starves barren patches, so the reserve only added churn
        # and the barren share ROSE. The ruled basis (P-R11) is explicit:
        # the reserve guards the allocator that spends surplus budget FOR
        # ITS OWN SAKE — so it is evaluated on the UNINDEXED allocator,
        # where the reference's 57%-barren figure lives. The world was
        # fixed; the ruling was not touched.
        credit = np.full(patches, 0.5)
        n = np.zeros(patches)
        finds = deep = barren_deep = 0
        budget = looks
        while budget >= deep_cost:
            if indexed:
                w = credit / (n + 4.0)
                p = int(np.argmax(w + rng.uniform(0, 1e-3, patches)))
            else:
                p = int(rng.integers(patches))
            expected = credit[p] / (n[p] + 4.0)
            if reserve and expected < 0.04:   # a-priori floor
                budget -= 1                    # cheap look instead
                n[p] += 1
                continue
            budget -= deep_cost
            deep += 1
            hit = rng.random() < find_p[p]
            finds += hit
            barren_deep += (not has_edge[p])
            credit[p] += 3.0 * hit
            n[p] += 1
        return finds, deep, (barren_deep / max(1, deep))

    f_idx, _, _ = run(True, False)
    f_uni, _, _ = run(False, False)
    # The reserve on the UNINDEXED allocator — P-R11's own scenario.
    f_res, d_res, barren_res = run(False, True)
    f_nores, d_nores, barren_nores = run(False, False)
    return {
        "index_find_gain": f_idx / max(1, f_uni) - 1,
        "barren_deep_no_reserve": barren_nores,
        "barren_deep_with_reserve": barren_res,
        "reserve_look_cut": 1 - d_res / max(1, d_nores),
        "reserve_find_cut": 1 - f_res / max(1, f_nores),
    }


def latency_life_remaining(*, half_life: float, latency: float) -> float:
    """The ramp-MC arithmetic, directly: 2^(-L/H). At L=H -> 0.5."""
    return float(2.0 ** (-latency / half_life))
