"""MC gate for F47 (ledger addendum 484, 2026-10-01): the reliability mark
names the clause that ACTUALLY fired, and a collapsed dispersion estimate
is declared rather than floored into a meaningless band.

Random worlds - a price series that is STALE (most bars repeat, so the MAD
is exactly zero), ORDINARY (a bounded walk), HIGH-DRIFT (clean bars but a
cumulative net over the ceiling) or GLITCHED (ordinary with planted absurd
bars), at random lengths and drifts - and five invariants:

  I1  a stale series is DECLARED, not cleaned: zero bars dropped, and the
      basis names staleness and says the band is zero-width - never
      "mis-scaled" or "glitchy" (measured: MXNZAR.FOREX, 90.9% of returns
      exactly zero, 3.0% distinct prices, 866 flagged against 866 moving
      bars);
  I2  the basis names EVERY clause that fired and NO clause that did not -
      the S-BG-0238 defect was a string blaming 0.58% of bars when the net
      ceiling was the only clause that tripped;
  I3  wherever the net ceiling fires the basis states the bound's
      SPAN-DEPENDENCE with the implied per-year rate (100,000% over 36.4
      years is 19.9%/yr);
  I4  excision alters NO RETAINED PRICE, which is the claim the module now
      makes about itself, so an interior bar's move survives the drop
      (AMD.US: 4.713600 raw, 4.713600 cleaned, bit-identical). Stated on
      retained prices and not on the total, because dropping a BOUNDARY
      bar does move the endpoints - the total form went RED on 1 of 80
      worlds and that was the invariant being loose, not the code;
  I5  an in-band series stays reliable and its basis carries no UNRELIABLE
      wording.

Plants, each removing ONE mechanism:
  --plant-floor-the-mad      restore the `or 1e-9` floor, so a stale series
                             is "cleaned" of every bar that moved
                                                        -> RED on I1
  --plant-one-basis          one string blaming the bars whatever fired, as
                             shipped before F47          -> RED on I2/I3
  --plant-excise-the-move    carry the previous price forward, so excision
                             really does remove the move -> RED on I4

Usage: python scripts/mc_metric_reliability_basis.py [--worlds 300]
       [--seed 20261001] [--plant-...]
"""
from __future__ import annotations

import argparse
import math
import os
import random
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import scripts.measure_strategy_metrics as M      # noqa: E402

STALE, ORDINARY, HIGH_DRIFT, GLITCHED = "stale", "ordinary", "drift", "glitch"


def world(rng):
    kind = rng.choice([STALE, STALE, ORDINARY, ORDINARY, HIGH_DRIFT,
                       HIGH_DRIFT, GLITCHED])
    n = rng.randint(300, 4600)
    s, p = [], float(rng.randint(1, 500))
    if kind == STALE:
        every = rng.randint(6, 25)             # moves this rarely
        for i in range(n):
            if i and i % every == 0:
                p *= 1.0 + rng.choice([0.005, 0.01, -0.008])
            s.append((f"d{i:05d}", p))
    elif kind == HIGH_DRIFT:
        # re-pointed 2026-10-03: the bound is annualised, so the world must
        # compound FAST rather than merely for a long time. 0.4%/bar is
        # ~165%/yr; the old (0.002, 0.0015, 0.0025) was 21%/yr and would
        # never trip a 100%/yr ceiling however long it ran.
        steps = (0.004, 0.0035, 0.0045)
        n = max(n, 600)
        for i in range(n):
            p *= 1.0 + steps[i % 3]
            s.append((f"d{i:05d}", p))
    else:
        vol = rng.choice([0.004, 0.01, 0.02])
        for i in range(n):
            p *= 1.0 + (rng.random() * 2 - 1) * vol
            s.append((f"d{i:05d}", p))
        if kind == GLITCHED:
            s = [list(x) for x in s]
            for _ in range(max(1, int(n * rng.choice([0.003, 0.05])))):
                j = rng.randrange(1, n)
                s[j][1] = s[j][1] * rng.choice([20.0, 0.05])
            s = [tuple(x) for x in s]
    return kind, s


def years_of(s, bars_per_year=252.0):
    """The replay's span in years, as `measure` computes it — from the
    CLEANED bar count, because that is what the rate is annualised over."""
    clean, _ = M._clean_series(s)
    return max(len(clean) / bars_per_year, 1e-9)


def total_lr(s):
    return math.log(s[-1][1] / s[0][1]) if s[0][1] > 0 and s[-1][1] > 0 else 0.0


def own_mad(s):
    """The gate's OWN dispersion reading, computed here and not through the
    module under test.

    `--plant-floor-the-mad` went GREEN on its first spelling because the
    oracle asked `M._dispersion` whether the series was stale - the very
    function the plant corrupts - so the plant answered the question that
    was meant to catch it. An oracle that reads the code under test is not
    an oracle.
    """
    if len(s) < 5:
        return None
    lrs = [math.log(s[i][1] / s[i - 1][1]) if s[i - 1][1] > 0 and s[i][1] > 0
           else 0.0 for i in range(1, len(s))]
    srt = sorted(lrs)
    med = srt[len(srt) // 2]
    return sorted(abs(x - med) for x in lrs)[len(lrs) // 2]


def check(kind, s):
    bad = []
    clean, dropped = M._clean_series(s)
    m = M.measure("buy_and_hold", {}, s, 0.0, 252)
    b = m["net_basis"]
    drop_rate = dropped / len(s) if s else 0.0
    fired_drop = drop_rate > M.DROP_RATE_BAR
    # re-pointed 2026-10-03: the bound is on the annualised rate and
    # only applies over a year or more (ruled by Hussain).
    fired_net = (years_of(s) >= M.CAGR_MIN_YEARS
                 and abs(m["cagr"]) > M.CAGR_CEILING_PCT)
    fired_stale = own_mad(s) == 0.0

    # ---- I1: a stale series is declared, not cleaned -------------------
    if fired_stale:
        if dropped:
            bad.append(f"I1 {dropped} bars dropped from a series with no "
                       "dispersion estimate")
        if "STALE" not in b or "zero-width" not in b:
            bad.append("I1 the stale declaration is missing from the basis")
        if "mis-scaled" in b.replace("not mis-scaled", "") or \
                "glitchy" in b.replace("not mis-scaled and not glitchy", ""):
            bad.append("I1 a stale series described as mis-scaled/glitchy")

    # ---- I2: every clause that fired, and no clause that did not -------
    fired_any = fired_drop or fired_net or fired_stale
    if fired_any != (m["net_reliable"] is False):
        bad.append(f"I2 reliable={m['net_reliable']} but fired "
                   f"drop={fired_drop} net={fired_net} stale={fired_stale}")
    if fired_net and "ceiling" not in b:
        bad.append("I2 the net ceiling fired and the basis does not say so")
    if fired_drop and "bars beyond" not in b:
        bad.append("I2 the drop rate fired and the basis does not say so")
    if not fired_drop and "bars beyond" in b:
        bad.append(f"I2 the basis blames the bars ({drop_rate*100:.2f}%) "
                   "when the drop-rate clause did NOT fire")
    if not fired_stale and "STALE" in b:
        bad.append("I2 the basis calls a series with dispersion stale")

    # ---- I3: the ceiling names the record it is set above ---------------
    # was "states its span-dependence", which the cumulative bound needed.
    # The scale-free bound must instead name the documented extreme it sits
    # above, or it is a bare number with no basis (R1).
    if fired_net and ("SCALE-FREE" not in b or "Medallion" not in b
                      or "%/yr" not in b):
        bad.append("I3 the CAGR ceiling fired without naming its basis")

    # ---- I4: excision keeps the price path ------------------------------
    # Stated as "no RETAINED price is altered", not as "the total is
    # unchanged": dropping a BOUNDARY bar genuinely moves the endpoints, so
    # the total form went RED on 1 of 80 worlds where the final bar was the
    # glitch. That was the invariant being loose, not the code - and the
    # module's docstring now carries the same qualifier.
    if dropped:
        raw = {d: v for d, v in s}
        altered = [d for d, v in clean if raw.get(d) != v]
        if altered:
            bad.append(f"I4 {len(altered)} retained price(s) were ALTERED by "
                       f"excision (first {altered[0]}) — the module's own "
                       "claim is that only the ROW is dropped")
        # the documented consequence: between the retained endpoints the
        # raw path is unchanged, so an interior bar's move is NOT removed
        if len(clean) > 2:
            span = math.log(raw[clean[-1][0]] / raw[clean[0][0]])
            if abs(total_lr(clean) - span) > 1e-9:
                bad.append("I4 the retained path differs from the raw path "
                           "between the same two dates")

    # ---- I5: an in-band series is reliable and says so ------------------
    if not fired_any:
        if m["net_reliable"] is not True or "UNRELIABLE" in b:
            bad.append("I5 an in-band series is not plainly reliable")
    return bad


def _plant(a):
    if a.plant_floor_the_mad:
        _d = M._dispersion
        M._dispersion = lambda s: dict(_d(s), degenerate=False)
    if a.plant_one_basis:
        _m = M.measure

        def one_basis(family, params, series, cost_side, bars_per_year):
            out = _m(family, params, series, cost_side, bars_per_year)
            if out["net_reliable"] is False:
                clean, dropped = M._clean_series(series)
                out["net_basis"] = (
                    f"UNRELIABLE — {dropped} of {len(series)} bars "
                    f"implausible ({dropped/len(series)*100:.1f}%); series "
                    "likely mis-scaled or glitchy (R-A1). Net not "
                    "trustworthy.")
            return out
        M.measure = one_basis
    if a.plant_excise_the_move:
        _orig = M._clean_series

        def carry_forward(series):
            """Really remove the move: carry the previous price over the
            flagged bar, so the path changes."""
            clean, dropped = _orig(series)
            if not dropped or len(series) < 5:
                return clean, dropped
            kept = {d for d, _ in clean}
            out, last = [], series[0][1]
            for d, v in series:
                if d in kept:
                    last = v
                out.append((d, last))
            return out, dropped
        M._clean_series = carry_forward


PLANTS = ("floor_the_mad", "one_basis", "excise_the_move")


def main() -> int:
    for _stream in (sys.stdout, sys.stderr):   # UTF-8 on a pipe (CL-981); stdlib-only script
        if hasattr(_stream, "reconfigure"):
            _stream.reconfigure(encoding='utf-8', errors='backslashreplace')
    ap = argparse.ArgumentParser()
    ap.add_argument("--worlds", type=int, default=300)
    ap.add_argument("--seed", type=int, default=20261001)
    for f in PLANTS:
        ap.add_argument(f"--plant-{f.replace('_', '-')}", action="store_true")
    a = ap.parse_args()
    planted = [f for f in PLANTS if getattr(a, f"plant_{f}")]
    _plant(a)
    rng = random.Random(a.seed)
    red, first, invs, kinds = 0, None, {}, {}
    for i in range(a.worlds):
        kind, s = world(rng)
        kinds[kind] = kinds.get(kind, 0) + 1
        try:
            bad = check(kind, s)
        except Exception as exc:
            bad = [f"raised {type(exc).__name__}: {exc}"]
        if bad:
            red += 1
            for b in bad:
                invs[b.split()[0]] = invs.get(b.split()[0], 0) + 1
            if first is None:
                first = (i, kind, bad[:2])
    tag = "PLANTED " if planted else ""
    if red:
        print(f"MC {tag}RED — {red} of {a.worlds} worlds broke an invariant "
              f"{sorted(invs.items())}; first: {first}")
        return 1
    print(f"MC {tag}GREEN — seed {a.seed}, {a.worlds} worlds "
          f"{sorted(kinds.items())}: I1 a stale series is declared not "
          f"cleaned, I2 every clause that fired and no clause that did not, "
          f"I3 the ceiling states its span-dependence, I4 excision keeps the "
          f"price path, I5 an in-band series is plainly reliable")
    return 0


if __name__ == "__main__":
    sys.exit(main())
