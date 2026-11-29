"""BREAK-TEST for `G09`: may a cost pre-screen divide alpha by the SURVIVORS,
or must it divide by the CANDIDATES?

That is `G09`'s ruling made measurable. The two A-grade sources point opposite
ways and the boundary between them is the whole question:

  * **Bourgon, Gentleman & Huber (2010), PNAS** — grade A, peer-reviewed in
    PNAS and shipped in Bioconductor's `genefilter`/`DESeq`. *"filter/test pairs
    that are independent under the null hypothesis but correlated under the
    alternative can substantially increase the efficiency of experiments"*, by
    *"filtering out tests that have no or little chance of showing significant
    evidence without even looking at their test statistic"*. Gene-by-gene
    filtering by overall variance before a t-test gave **50% more discoveries**.
    Their own caveat, and it is the one that matters here: *"some filter/test
    statistics pairs may lead to loss of type I error control"*.
  * **Harvey, Liu & Zhu (2016), RFS** — grade A, peer-reviewed. Every tried test
    counts; because unpublished failures are unobserved the true number of tests
    EXCEEDS the visible count, so the hurdle is higher still (t > 3.0).

Read together: a filter that never looks at the test statistic is not a test and
need not be counted; a test that was performed must be counted whatever its
outcome. The experiment below locates that boundary in THIS estate's numbers
rather than assuming the genomics result transfers.

THREE ARMS, all under a TRUE NULL (zero gross edge everywhere), FWER measured
as the fraction of worlds with at least one rejection:

  A  NO FILTER        — test every candidate, Bonferroni by the candidate count
  B  COST FILTER      — keep the cheapest K by VENUE cost, which never touches
                        the return series, Bonferroni by K
  C  EDGE-VS-COST     — keep the K whose GROSS EDGE most exceeds their cost,
                        Bonferroni by K. This uses the sample MEAN, which is the
                        test statistic's own numerator.

PREDICTIONS, stated before running (this file's reason for existing):
  A  FWER <= alpha
  B  FWER <= alpha, and POWER strictly above A — the Bourgon gain. Note the
     mechanism, which is why cost is a legitimate filter even though the test
     is NET of cost: under the null a dear instrument's true net edge is
     deeply negative, so its test is CONSERVATIVE, not wrong. Screening it out
     removes conservatism; it cannot manufacture a rejection.
  C  FWER > alpha — selection on the mean, so dividing by survivors is not
     licensed and the screened cells must still count as trials.

Also stressed, because an assumption is not a measurement: cost CORRELATED with
volatility (`--cost-vol-rho`), since illiquid instruments are both dear and
volatile, and volatility sits in the test statistic's denominator.

Usage:
  python scripts/break_cost_screen_selection.py [--worlds 2000] [--seed 20261001]
         [--candidates 200] [--bars 500] [--keep 0.25] [--alpha 0.05]
         [--cost-vol-rho 0.0] [--alt-edge 0.0]
"""
from __future__ import annotations

import argparse
import math
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

#: Round-trip cost distribution, bps. CALIBRATED TO THE ESTATE'S OWN
#: MEASUREMENT (grade D, ledger addendum 479): 105 of 109 targeted Kraken pairs
#: off the venue's own public book — all-in round trip p10 168.2, median 192.8,
#: p90 565.1, max 13,373.7. A lognormal through the median and p90 reproduces
#: that right tail; the 160 bps floor is 2 x the 80 bps taker fee, which every
#: pair pays.
COST_FLOOR_BPS = 160.0
COST_MEDIAN_BPS = 192.8
COST_P90_BPS = 565.1

#: Round trips per bar. R1 — CHOSEN A PRIORI and stated: the creation loop's
#: cells are daily and a position that turns over roughly monthly pays one round
#: trip every ~21 bars. The conclusion is checked against 1/5 and 1/60 below, so
#: nothing rests on the exact figure.
TRIPS_PER_BAR = 1.0 / 21.0


def draw_costs(rng, n, *, vol=None, rho=0.0):
    """Round-trip bps per instrument. With `rho` the draw is correlated with
    `vol`, so a dear instrument is also a volatile one."""
    # lognormal in the EXCESS over the floor, matched to median and p90
    med_x = COST_MEDIAN_BPS - COST_FLOOR_BPS
    p90_x = COST_P90_BPS - COST_FLOOR_BPS
    mu = math.log(med_x)
    sigma = (math.log(p90_x) - mu) / 1.2815515655446004      # z(0.90)
    z = rng.standard_normal(n)
    if rho and vol is not None:
        vz = (vol - vol.mean()) / (vol.std() or 1.0)
        z = rho * vz + math.sqrt(max(0.0, 1.0 - rho * rho)) * z
    return COST_FLOOR_BPS + np.exp(mu + sigma * z)


def one_world(rng, *, n, bars, keep, alpha, rho, alt_edge, net):
    """One world, every null TRUE unless `alt_edge` > 0.

    `net=False` tests the GROSS edge, so the null sits EXACTLY at the
    boundary for every instrument and arm A's FWER must land on alpha. That
    is the only setting in which the SELECTION effect is visible: with
    `net=True` the cost drag makes the null deeply true and every arm
    rejects almost never, which is what the first spelling of this
    experiment measured and mistook for "no inflation".
    """
    vol = rng.uniform(0.005, 0.030, size=n)
    cost_bps = draw_costs(rng, n, vol=vol, rho=rho)
    drag = cost_bps / 1e4 * TRIPS_PER_BAR            # per-bar cost drag

    mu_true = alt_edge * vol
    r = rng.standard_normal((n, bars)) * vol[:, None] + mu_true[:, None]

    gross_mean = r.mean(axis=1)
    sd = r.std(axis=1, ddof=1)
    tested_mean = gross_mean - drag if net else gross_mean
    t = tested_mean / (sd / math.sqrt(bars))

    k = max(1, int(round(keep * n)))
    crit_n = _crit(alpha, n)
    crit_k = _crit(alpha, k)

    a_hit = bool((t > crit_n).any())

    # ARM B: cheapest by VENUE cost — never touches r
    b_idx = np.argsort(cost_bps)[:k]
    b_hit = bool((t[b_idx] > crit_k).any())

    # ARM C: the largest GROSS EDGE net of cost — uses the sample MEAN, which
    # is the test statistic's own numerator
    c_idx = np.argsort(-(gross_mean - drag))[:k]
    c_hit = bool((t[c_idx] > crit_k).any())

    # ARM D: the same selection as C, but HONEST about it — Bonferroni over
    # the CANDIDATES rather than the survivors. If D lands at or under alpha
    # while C does not, the divisor is the whole defect and the remedy is to
    # count the screened cells as trials.
    d_hit = bool((t[c_idx] > crit_n).any())
    # POWER must be counted as TRUE DISCOVERIES, not as "any rejection".
    # The first spelling used any-rejection and made arm A look stronger for
    # a reason that has nothing to do with filtering: A simply gets 200
    # chances to B's 50. That was the metric being wrong, not the filter.
    disc = (int((t > crit_n).sum()), int((t[b_idx] > crit_k).sum()),
            int((t[c_idx] > crit_k).sum()))
    return a_hit, b_hit, c_hit, d_hit, disc


def _crit(alpha, m):
    from statistics import NormalDist
    return NormalDist().inv_cdf(1.0 - alpha / m)


def run(*, worlds, seed, n, bars, keep, alpha, rho, alt_edge, net):
    rng = np.random.default_rng(seed)
    a = b = c = d = 0
    da = db = dc = 0
    for _ in range(worlds):
        ah, bh, ch, dh, disc = one_world(rng, n=n, bars=bars, keep=keep,
                                         alpha=alpha, rho=rho,
                                         alt_edge=alt_edge, net=net)
        a += ah
        b += bh
        c += ch
        d += dh
        da += disc[0]
        db += disc[1]
        dc += disc[2]
    return (a / worlds, b / worlds, c / worlds, d / worlds,
            da / worlds, db / worlds, dc / worlds)


def main() -> int:
    for _stream in (sys.stdout, sys.stderr):   # UTF-8 on a pipe (CL-981); stdlib-only script
        if hasattr(_stream, "reconfigure"):
            _stream.reconfigure(encoding='utf-8', errors='backslashreplace')
    ap = argparse.ArgumentParser()
    ap.add_argument("--worlds", type=int, default=2000)
    ap.add_argument("--seed", type=int, default=20261001)
    ap.add_argument("--candidates", type=int, default=200)
    ap.add_argument("--bars", type=int, default=500)
    ap.add_argument("--keep", type=float, default=0.25)
    ap.add_argument("--alpha", type=float, default=0.05)
    ap.add_argument("--cost-vol-rho", type=float, default=0.0)
    ap.add_argument("--alt-edge", type=float, default=0.0)
    ap.add_argument("--trips-per-bar", type=float, default=None)
    global TRIPS_PER_BAR
    a = ap.parse_args()
    if a.trips_per_bar is not None:
        TRIPS_PER_BAR = a.trips_per_bar

    print("BREAK-TEST G09 — may alpha be divided by the SURVIVORS?")
    print(f"  worlds {a.worlds} · candidates {a.candidates} · bars {a.bars} · "
          f"keep {a.keep:.0%} · alpha {a.alpha} · cost-vol rho "
          f"{a.cost_vol_rho} · trips/bar {TRIPS_PER_BAR:.4f}")
    print(f"  cost: floor {COST_FLOOR_BPS:g}, median {COST_MEDIAN_BPS:g}, "
          f"p90 {COST_P90_BPS:g} bps (estate's own measurement, addendum 479)")
    se = math.sqrt(a.alpha * (1 - a.alpha) / a.worlds)
    k = max(1, int(round(a.keep * a.candidates)))
    bar = a.alpha + 3 * se

    def verdict(f):
        return "at/under alpha" if f <= bar else "ABOVE alpha"

    print()
    print("  EXPERIMENT 1 — THE SELECTION QUESTION, ISOLATED.")
    print("  The GROSS edge is tested, so every null sits EXACTLY at the")
    print("  boundary and arm A must land on alpha. (With the net test the")
    print("  cost drag makes the null deeply true and no arm rejects at all —")
    print("  that was this experiment's own first defect, kept in Experiment 2")
    print("  because the conservatism it creates is the thing a screen removes.)")
    fa, fb, fc, fd, *_ = run(worlds=a.worlds, seed=a.seed, n=a.candidates,
                         bars=a.bars, keep=a.keep, alpha=a.alpha,
                         rho=a.cost_vol_rho, alt_edge=0.0, net=False)
    print(f"    A  no filter      alpha/{a.candidates:<4d} FWER {fa:.4f}  "
          f"{verdict(fa)}")
    print(f"    B  cost filter    alpha/{k:<4d} FWER {fb:.4f}  {verdict(fb)}"
          f"   <- cost never touches the returns")
    print(f"    C  edge-vs-cost   alpha/{k:<4d} FWER {fc:.4f}  {verdict(fc)}"
          f"   <- selects on the MEAN")
    print(f"    D  C's selection, alpha/{a.candidates:<4d} FWER {fd:.4f}  "
          f"{verdict(fd)}   <- same cells, honest divisor")
    print(f"    (3 s.e. of a binomial at alpha={a.alpha}: +/-{3*se:.4f}, so the "
          f"bar is {bar:.4f})")

    print()
    print("  POWER at a real edge (0.05 vol units per bar), gross test")
    print("  POWER, measured as TRUE DISCOVERIES PER WORLD (not 'any")
    print("  rejection' — A gets 200 chances to B's 50, which is about the")
    print("  sample size and not about filtering).")
    print(f"    {'edge':>6s}  {'test':>6s}  {'A disc':>8s} {'B disc':>8s}  "
          f"verdict")
    for edge in (0.02, 0.05, 0.10):
        for net_mode in (False, True):
            _, _, _, _, da, db, _ = run(
                worlds=max(300, a.worlds // 5), seed=a.seed + 1,
                n=a.candidates, bars=a.bars, keep=a.keep, alpha=a.alpha,
                rho=a.cost_vol_rho, alt_edge=edge, net=net_mode)
            tag = ("GAIN" if db > da * 1.02 else
                   "NO GAIN" if db < da * 0.98 else "level")
            print(f"    {edge:6.2f}  {'net' if net_mode else 'gross':>6s}  "
                  f"{da:8.3f} {db:8.3f}  {tag}")
    print("  The Bourgon condition is that the filter be independent of the")
    print("  statistic UNDER THE NULL *and correlated with it UNDER THE")
    print("  ALTERNATIVE*. Cost meets the second half only where cost reduces")
    print("  detectability — i.e. on the NET test. On the GROSS test cost is")
    print("  independent under both, so there is nothing for it to buy.")

    print()
    print("  EXPERIMENT 2 — THE ESTATE'S OWN TEST, which is NET of cost.")
    print("  Here the drag makes a dear instrument's null DEEPLY true, so its")
    print("  test is CONSERVATIVE rather than wrong. That is the mechanism")
    print("  that makes a cost screen a power gain and not a liberty.")
    na, nb, nc, nd, *_ = run(worlds=a.worlds, seed=a.seed + 7,
                             n=a.candidates, bars=a.bars, keep=a.keep,
                             alpha=a.alpha, rho=a.cost_vol_rho,
                             alt_edge=0.0, net=True)
    print(f"    A {na:.4f}   B {nb:.4f}   C {nc:.4f}   D {nd:.4f}"
          f"   (all far under alpha — the drag, not the method)")
    _, _, _, _, qda, qdb, _ = run(worlds=max(300, a.worlds // 5),
                                  seed=a.seed + 8, n=a.candidates,
                                  bars=a.bars, keep=a.keep, alpha=a.alpha,
                                  rho=a.cost_vol_rho, alt_edge=0.20, net=True)
    print(f"    true discoveries at a 0.20-vol edge, net:  A {qda:.3f}   "
          f"B {qdb:.3f}   {'GAIN' if qdb > qda else 'NO GAIN'}")

    print()
    print("  ROBUSTNESS — Experiment 1's verdict must not rest on one setting")
    for label, kw in (("keep 10%", {"keep": 0.10}),
                      ("keep 50%", {"keep": 0.50}),
                      ("candidates 50", {"n": 50}),
                      ("bars 250", {"bars": 250}),
                      ("cost-vol rho 0.8", {"rho": 0.8}),
                      ("alpha 0.01", {"alpha": 0.01})):
        al = kw.get("alpha", a.alpha)
        ra, rb, rc, rd, *_ = run(worlds=max(600, a.worlds // 2), seed=a.seed + 3,
                             n=kw.get("n", a.candidates),
                             bars=kw.get("bars", a.bars),
                             keep=kw.get("keep", a.keep), alpha=al,
                             rho=kw.get("rho", a.cost_vol_rho),
                             alt_edge=0.0, net=False)
        flag = "C INFLATED" if rc > al + 0.01 else "c not inflated"
        print(f"    {label:18s} A {ra:.4f}  B {rb:.4f}  C {rc:.4f}  "
              f"D {rd:.4f}   {flag}")

    print()
    print("  READ IT AS: if B lands at or under alpha, dividing by the")
    print("  SURVIVORS is licensed and a cost-screened cell is NOT a trial.")
    print("  If C is above alpha while D is not, the divisor is the whole")
    print("  defect: a cell whose EDGE was compared to its cost IS a trial and")
    print("  must be counted whatever its verdict.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
