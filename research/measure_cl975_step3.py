"""CL-975 four steps, step 3 (session A12): break the REFINED options on the
live stores. READ ONLY. Prints one JSON object.

  R1  Concentration per hunt arm at the newest fit, for three treatment rules
      on one half-arm (cap // 2 slots, eligible cells = instruments seen x families):
        GREEDY   top P(judged) first
        PP       probability-proportional to P(judged), without replacement
                 (expected share by the first-order approximation p_f*n_f / sum)
        SLICE    GREEDY on (1 - f) of the slots, the present order on f (f = 0.2,
                 chosen a priori: the conventional epsilon of epsilon-greedy
                 examples; not a figure from data)
      Reported: the top family's expected share of the slots, and the expected
      number of families getting at least one slot per pass.
  R2  The exact conditional test at the fixed horizon (H1): power to reject at
      alpha 0.05 two-sided for a true lift L in {1.0, 1.25, 1.5, 2, 3}, with the
      looks per arm at 349 days (half split of 840 charged cells a day, step 1
      S4) and the pool rate 1.61e-4 (S4). Exact: sum over the total passes N
      (Poisson), test the treatment's share of N against 1/2 by the binomial.
      Also the expected passes per arm at the horizon.
No clock, no randomness.
"""
from __future__ import annotations

import argparse
import json
import math
from collections import defaultdict
from pathlib import Path

LIVE = Path(r"C:\dev\AdaptiveApex\Adaptive_Apex_OneClick_Prod")
SLICE_F = 0.2          # a priori (see docstring)
ALPHA = 0.05           # a priori, conventional, two-sided
RATE = 1.61e-4         # step 1 S4: 23 FINAL PASS / 143,083 charged cells
PER_DAY = 839.84       # step 1 S4: charged cells per day, 31 days
HORIZON_DAYS = 349     # step 1 S4: the doubling horizon at a half split


def rows(p: Path):
    if not p.exists():
        return
    with p.open(encoding="utf-8") as fh:
        for line in fh:
            line = line.strip()
            if line:
                try:
                    yield json.loads(line)
                except ValueError:
                    continue


def concentration(ps, n_inst, slots):
    """ps: {family: p}; every family has n_inst eligible cells."""
    fam = sorted(ps.items(), key=lambda t: -t[1])
    out = {}
    # GREEDY
    left, got = slots, {}
    for f, _p in fam:
        take = min(left, n_inst)
        if take:
            got[f] = take
        left -= take
    out["greedy"] = {"top_share": got.get(fam[0][0], 0) / slots if slots else None,
                     "families_with_a_slot": len(got)}
    # PP, expected slots per family = slots * p_f*n / sum(p*n), capped at n
    tot = sum(p for _f, p in fam) or 1.0
    exp = {f: min(n_inst, slots * p / tot) for f, p in fam}
    # probability a family gets >= 1 slot: 1 - (1 - share)^slots (with replacement approx)
    out["pp"] = {"top_share": exp[fam[0][0]] / slots if slots else None,
                 "families_expected_with_a_slot": round(sum(
                     1 - (1 - p / tot) ** slots for _f, p in fam), 2)}
    # SLICE
    g_slots = int(round(slots * (1 - SLICE_F)))
    s_slots = slots - g_slots
    top_g = min(g_slots, n_inst)
    out["slice"] = {"top_share": (top_g + s_slots / len(fam)) / slots if slots else None,
                    "slice_slots": s_slots,
                    "reading": "the slice's slots spread over the present order, about evenly across families"}
    return out


def binom_tail_two_sided_reject(N, alpha):
    """Smallest k_hi with P(X >= k_hi | N, 1/2) <= alpha/2, and the matching k_lo."""
    if N == 0:
        return None, None
    logs = [math.lgamma(N + 1) - math.lgamma(k + 1) - math.lgamma(N - k + 1) - N * math.log(2)
            for k in range(N + 1)]
    pmf = [math.exp(x) for x in logs]
    tail, k_hi = 0.0, N + 1
    for k in range(N, -1, -1):
        if tail + pmf[k] > alpha / 2:
            break
        tail += pmf[k]
        k_hi = k
    return N - k_hi, k_hi       # reject if X <= k_lo or X >= k_hi


def power(lift, looks_per_arm, rate, alpha):
    mu_c, mu_t = looks_per_arm * rate, looks_per_arm * rate * lift
    mu = mu_c + mu_t
    q = mu_t / mu
    pw, Nmax = 0.0, int(mu + 12 * math.sqrt(mu) + 20)
    for N in range(0, Nmax + 1):
        pN = math.exp(-mu + N * math.log(mu) - math.lgamma(N + 1)) if mu > 0 else (1.0 if N == 0 else 0.0)
        if pN < 1e-15:
            continue
        k_lo, k_hi = binom_tail_two_sided_reject(N, alpha)
        if k_hi is None:
            continue
        rej = 0.0
        for k in range(N + 1):
            if k <= k_lo or k >= k_hi:
                rej += math.exp(math.lgamma(N + 1) - math.lgamma(k + 1) - math.lgamma(N - k + 1)
                                + (k * math.log(q) if k else 0) + ((N - k) * math.log(1 - q) if N - k else 0))
        pw += pN * rej
    return pw


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--repo", default=str(LIVE))
    ap.add_argument("--since", default="2026-10-30")
    a = ap.parse_args()
    st = Path(a.repo) / "data" / "loop_state"

    newest, syms = {}, defaultdict(set)
    for r in rows(st / "bg_predictions.jsonl"):
        if r.get("kind") != "registered" or str(r.get("run_on") or "")[:10] < a.since:
            continue
        pj = (((r.get("prediction") or {}).get("stage") or {}).get("probs") or {}).get("judged")
        arm = (r.get("asset_class"), r.get("interval"))
        syms[arm].add(r.get("instrument"))
        fit = r.get("fit_seq") or 0
        if pj is None:
            continue
        if arm not in newest or fit > newest[arm][0]:
            newest[arm] = (fit, {})
        if fit == newest[arm][0]:
            newest[arm][1][r.get("effect")] = float(pj)
    cap = {}
    for r in rows(st / "bg_hunt_allocation.jsonl"):
        if r.get("kind") == "sweep_end" and str(r.get("run_on") or "")[:10] >= a.since:
            for k, v in (r.get("run_by_arm") or {}).items():
                cap[k] = max(cap.get(k, 0), int(v or 0))
    r1 = {}
    for (cls, iv), (_fit, ps) in sorted(newest.items(), key=lambda t: str(t[0])):
        arm = f"{cls}@{iv}"
        half = (cap.get(arm) or 0) // 2
        if not ps or not half:
            continue
        r1[arm] = dict(concentration(ps, len(syms[(cls, iv)]), half),
                       families=len(ps), instruments=len(syms[(cls, iv)]), half_cap=half)
    looks = int(HORIZON_DAYS * PER_DAY / 2)
    r2 = {"looks_per_arm": looks, "expected_passes_control": round(looks * RATE, 1),
          "alpha": ALPHA,
          "power_by_true_lift": {str(L): round(power(L, looks, RATE, ALPHA), 3)
                                 for L in (1.0, 1.25, 1.5, 2.0, 3.0)}}
    print(json.dumps({"R1": r1, "R2": r2, "slice_f": SLICE_F}, indent=1))


if __name__ == "__main__":
    main()
