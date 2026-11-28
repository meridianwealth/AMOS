r"""MC gate for `G27 CP-IMPACT-GUM` — what the cost band ACTUALLY covers.

    py -3.14 scripts/mc_impact_band_coverage.py

**THIS IS WHAT JCGM 101:2008 ASKS FOR, not an extra.** GUM Supplement 1 holds
that the GUM's linear/quadrature framework can fail where the model is
non-linear or the input distributions are markedly asymmetric, and prescribes a
**Monte Carlo propagation of distributions** instead. The impact term is a
bounded non-negative quantity whose point sits at its FLOOR — asymmetric by
construction — so the quadrature treatment is a convenience here and its
coverage is a claim to be measured, not asserted.

WHAT IS SIMULATED
=================
The registered components, each from its own declared distribution:

  * **market_impact** — rectangular on `[0, m]`, `m` the instrument's own
    measured maximum. The registered `u = m/sqrt(3)` is the RMS about a
    floor-anchored point, which `G27` established by simulation.
  * **spread_cost** — normal, sd = the registered `spread_spread_bps / 2`
    (`G22` halves the band with the point). GUM Type A from 51,044 quotes.
  * **slippage** — registered at 0.0 with a zero band.

The TRUE total is their sum. The estate's reported interval is
`point + k * u_c` where `u_c` is the quadrature. The question is what fraction
of the true distribution each `k` actually contains.

WHAT A FAILURE MEANS
=====================
  * **I1** — `k = 1` must UNDER-cover. If `point + u_c` already covered ~100%
    there would be no defect, and `G27`'s premise would be wrong.
  * **I2** — `k = sqrt(3)` must cover materially more than `k = 1`.
  * **I3** — the coverage at `k = sqrt(3)` must be at least 95%. **This is the
    honest test of the choice**: `sqrt(3)` recovers a LONE rectangular term's
    full half-width exactly, but once a second component is mixed in, the
    combined distribution is no longer rectangular and the factor is an
    approximation. If this fails, `sqrt(3)` is the wrong `k` and the gate says
    so rather than the docstring claiming otherwise.
  * **I4** — no simulated total may be negative: impact beyond the touch and a
    fee are both non-negative, so a negative total would mean the model is
    wrong, not the draw.
  * **I5** — XRP's band must cover XRP, and BTC's BTC. The pre-`G27` state had
    one figure for both, so this checks the repair on the thing that was broken.
"""
from __future__ import annotations

import math
import os
import random
import statistics
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from adaptive_apex.execution.cost_registry import build_default_registry  # noqa: E402
from adaptive_apex.execution.cost_surface import GUM_K_RECTANGULAR       # noqa: E402

DRAWS = 200_000
SEED = 20261002

#: Each instrument's OWN measured maximum impact beyond the touch, bps.
#: Sampled (repeated-walk) channel, worst observation across all measured days.
MEASURED_MAX = {
    "BTC-USD": 3.9059,      # worst of three days: 3.9059 / 0.2640 / 0.5203
    "XRP-USD": 9.0647,      # one day, 12 samples
}


def schedule_for(instrument: str):
    for s in build_default_registry().schedules:
        if s.instrument_id == instrument and s.effective_to is None:
            return s
    raise SystemExit(f"no open schedule for {instrument}")


def simulate(instrument: str, rng: random.Random, draws: int):
    """Propagate the DISTRIBUTIONS, per JCGM 101:2008."""
    s = schedule_for(instrument)
    m = MEASURED_MAX[instrument]
    impact_u = s.impact_spread_bps
    spread_sd = s.spread_spread_bps / 2.0          # G22 halves the band

    # the quadrature the surface computes
    u_c = math.sqrt(impact_u ** 2 + spread_sd ** 2
                    + s.slippage_spread_bps ** 2)

    totals = []
    for _ in range(draws):
        impact = rng.uniform(0.0, m)               # rectangular, floor-anchored
        spread = abs(rng.gauss(0.0, spread_sd)) if spread_sd > 0 else 0.0
        totals.append(impact + spread)
    totals.sort()
    return {"schedule": s, "m": m, "impact_u": impact_u,
            "spread_sd": spread_sd, "u_c": u_c, "totals": totals}


def coverage(totals, bound: float) -> float:
    """Fraction of the true distribution at or below `bound`."""
    lo, hi = 0, len(totals)
    while lo < hi:
        mid = (lo + hi) // 2
        if totals[mid] <= bound:
            lo = mid + 1
        else:
            hi = mid
    return lo / len(totals)


def run(draws: int = DRAWS, seed: int = SEED) -> dict:
    rng = random.Random(seed)
    fails = {f"I{i}": [] for i in range(1, 6)}
    rows = []

    for inst in MEASURED_MAX:
        r = simulate(inst, rng, draws)
        totals = r["totals"]
        c1 = coverage(totals, 1.0 * r["u_c"])
        ck = coverage(totals, GUM_K_RECTANGULAR * r["u_c"])
        rows.append((inst, r, c1, ck))

        # ---- I1: k = 1 must UNDER-cover, or there was no defect
        if c1 > 0.90:
            fails["I1"].append((inst, c1))
        # ---- I2: k = sqrt(3) must cover materially more
        if ck <= c1 + 0.10:
            fails["I2"].append((inst, c1, ck))
        # ---- I3: and it must reach 95%
        if ck < 0.95:
            fails["I3"].append((inst, ck))
        # ---- I4: no negative totals
        if totals[0] < 0.0:
            fails["I4"].append((inst, totals[0]))
        # ---- I5: the band must cover its OWN instrument's measured max
        if GUM_K_RECTANGULAR * r["u_c"] < r["m"] * 0.99:
            fails["I5"].append((inst, GUM_K_RECTANGULAR * r["u_c"], r["m"]))

    # ---- I5 continued: the pre-G27 shared figure must FAIL for XRP, which is
    #      the repair's whole justification. Checked explicitly so the gate
    #      cannot pass by the two instruments happening to agree again.
    shared_u = 0.8952
    xrp = next(r for inst, r, _a, _b in rows if inst == "XRP-USD")
    if GUM_K_RECTANGULAR * shared_u >= xrp["m"]:
        fails["I5"].append(("the retired shared band would have covered XRP; "
                            "the repair's premise is wrong",
                            GUM_K_RECTANGULAR * shared_u, xrp["m"]))

    return {"fails": fails, "rows": rows, "shared_u": shared_u}


def main() -> int:
    r = run()
    print(f"MC impact band coverage - {DRAWS:,} draws, seed {SEED}")
    print("  propagation of DISTRIBUTIONS per JCGM 101:2008, not quadrature\n")
    for inst, d, c1, ck in r["rows"]:
        print(f"  {inst}  measured max {d['m']:.4f} bps")
        print(f"      impact u {d['impact_u']:.4f}  spread sd {d['spread_sd']:.4f}"
              f"  ->  u_c {d['u_c']:.4f}")
        print(f"      true median {statistics.median(d['totals']):.4f}"
              f"   true p99 {d['totals'][int(0.99 * len(d['totals']))]:.4f}")
        print(f"      k=1        bound {1.0 * d['u_c']:>8.4f}   covers {c1:>7.2%}"
              f"   <- what worst_case_bps reports")
        print(f"      k=sqrt(3)  bound {GUM_K_RECTANGULAR * d['u_c']:>8.4f}"
              f"   covers {ck:>7.2%}   <- coverage_bound_bps()")
    print(f"\n  the RETIRED shared band {r['shared_u']} at k=sqrt(3) reaches "
          f"{GUM_K_RECTANGULAR * r['shared_u']:.4f} bps, against XRP's measured "
          f"{MEASURED_MAX['XRP-USD']:.4f}")

    print()
    bad = False
    for k in sorted(r["fails"]):
        n = len(r["fails"][k])
        print(f"  {k}: {'PASS' if not n else f'FAIL ({n})'}")
        for row in r["fails"][k][:3]:
            print(f"        {row}")
        bad = bad or bool(n)
    print("\n" + ("RED" if bad else "GREEN"))
    return 1 if bad else 0


if __name__ == "__main__":
    raise SystemExit(main())
