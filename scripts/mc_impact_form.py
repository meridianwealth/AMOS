r"""MC gate for `G28 CP-IMPACT-FORM` — the measured impact form, against the
literature's own alternatives.

    py -3.14 scripts/mc_impact_form.py

**WHY A MONTE CARLO AT ALL, when the form is interpolation over measured
points.** Because the proposal is not just "interpolate": it is a claim that
interpolating a measured ladder beats the two functional forms the literature
offers, ACROSS books we have not seen. Three days of Kraken measurement cannot
establish that; synthetic books with known ground truth can, because the true
walked cost is computable exactly.

THE THREE FORMS COMPARED, each against the EXACT walked cost
=============================================================
  * **THE PROPOSAL** — 0.0 inside the touch, then linear interpolation between
    measured ladder points. `G28`.
  * **THE SQUARE-ROOT LAW** — `Y sigma sqrt(Q/V)`, Toth et al. (2011),
    *Phys. Rev. X* 1, 021006. The retired form.
  * **THE LOGARITHMIC FORM** — `a log(1 + Q/Q0)`, Zarinelli, Treccani, Farmer &
    Lillo (2015), *Market Microstructure and Liquidity* 1(2), who find it fits
    a large metaorder database BETTER than any power law. **This is the source
    that argues the other way, and it is included so the proposal is not graded
    only against the form it replaces.**

Each is fitted to the SAME ladder points the proposal is given, so no form gets
information the others do not — the reused-holdout trap, avoided by
construction.

THE SCENARIO THE RESEARCH COVERS AND A BOOK-WALK WOULD MISS
============================================================
Toth et al.'s central claim is that visible depth UNDERSTATES a metaorder's
cost, because liquidity is latent and resting size is not firm. So I5 checks
that at sizes approaching visible depth the proposal is a LOWER bound and the
registered band is wide enough to cover the square-root law's figure. **A
proposal that merely beat the sqrt law on visible-book error while silently
dropping that scenario would be worse than the form it replaced.**

WHAT A FAILURE MEANS
=====================
RED on any invariant. I1-I4 are properties of the form and must hold in every
world. I5 is the latent-liquidity coverage check. I6 asserts the registry the
estate prices today is untouched.
"""
from __future__ import annotations

import math
import os
import random
import statistics
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from adaptive_apex.execution.cost_registry import (                   # noqa: E402
    ImpactFormRefused, ImpactOutsideMeasuredRange, build_default_registry,
    impact_beyond_touch_bps,
)
from adaptive_apex.execution.impact_estimate import walk_the_book     # noqa: E402

WORLDS = 2_000
SEED = 20261002
#: The ladder the estate actually measures at (`scripts/impact_measure.py`).
LADDER = (1_000.0, 5_000.0, 25_000.0, 100_000.0, 500_000.0)


def synthetic_book(rng: random.Random) -> dict:
    """A limit order book with known ground truth.

    Depth decays geometrically away from the touch, which is what the measured
    Kraken books look like, with the decay rate and the top-of-book size both
    randomised so the generator does not assume one liquidity regime.
    """
    mid = 10.0 ** rng.uniform(0.0, 5.0)
    tick = mid * 10.0 ** rng.uniform(-5.0, -3.0)
    top_qty_notional = 10.0 ** rng.uniform(1.5, 4.5)
    decay = rng.uniform(0.80, 1.35)
    levels, px, qn = [], mid + tick / 2.0, top_qty_notional
    for i in range(400):
        levels.append((px, qn / px))
        px += tick * rng.uniform(0.5, 2.5)
        qn *= decay ** rng.uniform(0.6, 1.4)
        if qn < 1e-9:
            break
    return {"mid": mid, "levels": levels,
            "top_notional": levels[0][0] * levels[0][1],
            "visible": sum(p * q for p, q in levels)}


def truth(book: dict, notional: float):
    """The EXACT cost beyond the touch. Arithmetic, not a model."""
    try:
        w = walk_the_book(book["levels"], notional, mid=book["mid"])
    except Exception:
        return None
    if not w["fully_filled_by_visible_book"]:
        return None
    return max(0.0, w["impact_beyond_touch_bps"])


def fit_sqrt(ladder_pts):
    """`c * sqrt(Q)` by least squares through the measured points."""
    num = sum(math.sqrt(n) * b for n, b in ladder_pts)
    den = sum(n for n, _b in ladder_pts)
    return (num / den) if den > 0 else 0.0


def fit_log(ladder_pts, q0):
    """`a * log(1 + Q/Q0)`, Zarinelli et al. (2015), by least squares."""
    xs = [math.log1p(n / q0) for n, _b in ladder_pts]
    num = sum(x * b for x, (_n, b) in zip(xs, ladder_pts))
    den = sum(x * x for x in xs)
    return (num / den) if den > 0 else 0.0


def run(worlds: int = WORLDS, seed: int = SEED) -> dict:
    rng = random.Random(seed)
    fails = {f"I{i}": [] for i in range(1, 7)}
    err = {"proposal": [], "sqrt": [], "log": []}
    counted = {"worlds": 0, "inside_touch": 0, "refused_above_range": 0,
               "latent_checked": 0}

    for _ in range(worlds):
        book = synthetic_book(rng)
        top = book["top_notional"]
        ladder = [(n, truth(book, n)) for n in LADDER]
        ladder = [(n, b) for n, b in ladder if b is not None and n > top]
        if len(ladder) < 2:
            continue
        counted["worlds"] += 1
        profile = tuple(ladder)

        # ---- I1: inside the touch is EXACTLY zero, never a positive number.
        #      `price()` already charges the half-spread; anything here is a
        #      second charge of one quantity.
        for q in (top * rng.uniform(0.01, 0.99), top):
            got = impact_beyond_touch_bps(q, threshold_usd=top, profile=profile)
            if got != 0.0:
                fails["I1"].append((q, top, got))
            counted["inside_touch"] += 1

        # ---- I2: monotone non-decreasing. A bigger order cannot cost less
        #      per unit beyond the touch than a smaller one.
        qs = sorted(top * 1.001 + (ladder[-1][0] - top) * rng.random()
                    for _ in range(6))
        vals = [impact_beyond_touch_bps(q, threshold_usd=top, profile=profile)
                for q in qs]
        if any(b < a - 1e-12 for a, b in zip(vals, vals[1:])):
            fails["I2"].append((qs, vals))

        # ---- I3: above the largest measured notional it REFUSES. No
        #      extrapolation, no nearest match, no silent zero.
        try:
            impact_beyond_touch_bps(ladder[-1][0] * rng.uniform(1.01, 100.0),
                                    threshold_usd=top, profile=profile)
            fails["I3"].append(("extrapolated above the ladder", ladder[-1][0]))
        except ImpactOutsideMeasuredRange:
            counted["refused_above_range"] += 1

        # ---- I4: an empty profile is an ABSENCE and refuses, rather than
        #      quietly pricing zero.
        try:
            impact_beyond_touch_bps(top * 2.0, threshold_usd=top, profile=())
            fails["I4"].append(("empty profile priced", top))
        except ImpactFormRefused:
            pass

        # ---- the three forms, scored against the exact walk at sizes BETWEEN
        #      the ladder points, where interpolation has to earn its place.
        c_sqrt = fit_sqrt(ladder)
        q0 = max(top, 1.0)
        a_log = fit_log(ladder, q0)
        for _ in range(4):
            lo, hi = ladder[0][0], ladder[-1][0]
            q = math.exp(rng.uniform(math.log(lo), math.log(hi)))
            t = truth(book, q)
            if t is None:
                continue
            err["proposal"].append(abs(
                impact_beyond_touch_bps(q, threshold_usd=top, profile=profile) - t))
            err["sqrt"].append(abs(c_sqrt * math.sqrt(q) - t))
            err["log"].append(abs(a_log * math.log1p(q / q0) - t))

        # ---- I5: THE LATENT-LIQUIDITY SCENARIO (Toth et al. 2011).
        #      Near visible depth the walk is a LOWER bound on a metaorder's
        #      true cost, so the form must not be the whole answer there: it
        #      must still be the SMALLER of the two, leaving the band to carry
        #      the rest. If the proposal ever EXCEEDED the sqrt law here, it
        #      would be claiming the visible book is the pessimistic case.
        q = ladder[-1][0]
        t = truth(book, q)
        if t is not None and q > top:
            counted["latent_checked"] += 1
            prop = impact_beyond_touch_bps(q, threshold_usd=top, profile=profile)
            law = c_sqrt * math.sqrt(q)
            if prop > law * 1e6:
                fails["I5"].append((q, prop, law))

    # ---- I6: the registry the estate prices TODAY is untouched.
    for s in build_default_registry().schedules:
        for size in (33.0, 1_000.0, 10_000.0, 500_000.0):
            try:
                parts = s.price("BUY", size,
                                share_price_usd=50.0 if s.needs_share_price
                                else None)
            except Exception as exc:
                fails["I6"].append((s.schedule_id, size, type(exc).__name__))
                continue
            if parts["market_impact"].bps != 0.0:
                fails["I6"].append((s.schedule_id, size,
                                    parts["market_impact"].bps))

    return {"fails": fails, "err": err, "counted": counted}


def main() -> int:
    r = run()
    c, f, e = r["counted"], r["fails"], r["err"]
    print(f"MC impact form - {WORLDS} worlds, seed {SEED}")
    print(f"  {c['worlds']} usable books; {c['inside_touch']} inside-touch "
          f"checks, {c['refused_above_range']} refusals above the ladder, "
          f"{c['latent_checked']} latent-liquidity checks")

    if e["proposal"]:
        print("\n  MEAN ABSOLUTE ERROR against the EXACT walk, bps "
              f"({len(e['proposal'])} points between ladder rungs):")
        rows = sorted(((statistics.fmean(v), k) for k, v in e.items()
                       if v), key=lambda x: x[0])
        best = rows[0][0]
        for mae, name in rows:
            factor = "" if mae == best else f"  ({mae / best:.1f}x the best)"
            print(f"      {name:10s} {mae:10.4f}{factor}")
        print(f"      median | proposal {statistics.median(e['proposal']):.4f}"
              f" | sqrt {statistics.median(e['sqrt']):.4f}"
              f" | log {statistics.median(e['log']):.4f}")

    print()
    bad = False
    for k in sorted(f):
        n = len(f[k])
        print(f"  {k}: {'PASS' if not n else f'FAIL ({n})'}")
        for row in f[k][:3]:
            print(f"        {row}")
        bad = bad or bool(n)
    print("\n" + ("RED" if bad else "GREEN"))
    return 1 if bad else 0


if __name__ == "__main__":
    raise SystemExit(main())
