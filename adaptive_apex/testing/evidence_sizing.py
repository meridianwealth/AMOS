"""Size by evidence, not by count — build order line 13 (item 11,
addendum 293), built 2026-09-19 under the never-blocked ruling.

THE GAP, NAMED (R3). `dynamic_envelope.kelly_fraction` returns
quarter-Kelly from the plug-in mean over variance the moment a forward
series clears the ruled 30-observation floor, and nothing at all below
it: capital STEPS from zero to the full ruled fraction at one count,
and above the count the bet ignores how well the edge is measured. A
strategy at n = 31 with a t-statistic of 0.4 is sized exactly like one
at n = 400 with a t-statistic of 4. What the system does in its
absence: the operator reads the count as conviction.

THE MECHANISM. The bet is shrunk by the ESTIMATOR'S OWN UNCERTAINTY:

    shrink = t^2 / (1 + t^2),   t^2 = n * mean^2 / variance

the coefficient Baker & McHale (2013, Decision Analysis 10(3), "Optimal
Betting Under Parameter Uncertainty: Improving the Kelly Criterion")
derive for a bet of the form k * Kelly(estimate) when k is chosen to
maximise the FREQUENTIST expected out-of-sample growth over the
sampling distribution of the estimate. DERIVATION, for the record and
re-checkable by hand (grade D — derived here; the primary PDF is
paywalled, the coefficient's form is confirmed against a secondary
restatement, SR^2/(SR^2+1) with SR = edge / uncertainty-of-edge):
with per-period growth G(f) = f*mu - f^2*sigma^2/2 and the plug-in
f_hat = k*mu_hat/sigma^2, mu_hat ~ N(mu, sigma^2/n),
E[G(f_hat)] = k*mu^2/sigma^2 - k^2*(mu^2 + sigma^2/n)/(2*sigma^2),
maximised at k* = mu^2 / (mu^2 + sigma^2/n) = t^2/(1+t^2). The plug-in
t_hat^2 is used for t^2 (its upward bias, E[t_hat^2] = t^2 + 1, makes
this the LESS conservative of the two forms; the bias-corrected
1 - 1/t_hat^2 is the other — the MC gate, scripts/mc_size_by_
evidence.py arm B, chose between them on pre-registered criteria).

WHY THIS AND NOT A BAYESIAN POSTERIOR: Chu, Wu & Swartz (2018, J.
Quant. Anal. Sports 14(1), read in full) show that under the Kelly
growth-ratio loss with a Beta prior the Bayes estimator is the Kelly
formula AT THE POSTERIOR MEAN — expected-growth maximisation over a
symmetric posterior produces NO shrinkage of its own; shrinkage
arrives only from a prior that pulls toward no-edge or from the
frequentist out-of-sample criterion (Baker & McHale 2016's argument).
Their minimax estimator is f = 0 — too conservative to be a rule. So
the shrinkage here is the frequentist one, applied to the ruled
fraction: Rising & Wyner (2012) show fractional Kelly IS full Kelly on
shrunken estimates, so the ruled 0.25 (Samuelson / MacLean-Thorp-
Ziemba, a risk preference) and the evidence shrink (a statistical
correction) STACK — the first is not re-chosen here, the second is
what the count floor could not express.

WHAT IT DOES THAT THE CHECK DOES NOT REQUIRE:
  * The evidence is computed on the INFORMATIVE observations — the
    non-zero returns. A twin's equity path is FLAT on every step without
    a position (the live store, 2026-09-19: 419 steps, 7 non-zero
    returns); the old count floor read 419 and returned the CAPPED
    quarter-Kelly of 1.0 on seven trades. The ruled floor's own unit is
    trades / fills (addendum 99's MIN_TRADES; T-R3's n >= 30 FILLS), so
    it is applied to the informative count, which is the faithful
    reading of the ruled figure, not a change to it. The MC gate's
    first run (arm C) measured the alternative — moments over the
    padded series — inflating t^2 by ~m/(m-1) at m = 7 (18% of worlds
    outside a 0.05 tolerance on the shrink); on informative
    observations the padding cannot move any figure, exactly. The
    growth-optimal fraction is the per-informative-period Kelly (flat
    periods contribute nothing to growth at any size), so this is also
    the right estimand. A held position with a return of exactly 0.0
    is dropped with the flat steps — a measure-zero event in floats,
    stated. Both counts ride on every record.
  * The 2x-Kelly bound rides on EVERY output (MacLean-Thorp-Ziemba: at
    twice the Kelly fraction the growth rate is zero — the point past
    which more capital earns less than cash), as the estimated bound,
    the bet's multiple of full Kelly, and the TRUE edge at which this
    bet would be 2x Kelly, beside the edge's lower confidence bound.
  * A non-positive measured edge is sized ZERO with its evidence shown
    (t^2 of a negative edge is evidence AGAINST, never a bet).
  * A flat series (variance 0) is NO EVIDENCE, never an infinite t.
  * The ruled 30-observation floor STANDS (addendum 99, reused not
    re-chosen; T-R3's n >= 30 is a ruled figure and R3 forbids moving
    a check to fit a build). Below it the output says what the shrink
    WOULD read, so the ruling on whether the shrink supersedes the
    count is made on evidence — a loose end named in addendum 322.

Dated note, 2026-11-13 (F122 / CL-466, session A8): RULED by Hussain,
"yes", option (1), as R-CL466-1 in ledger addendum 1008 (2026-10-30).
The measured growth trade is item 11's intent, so SHRINK1 stands as
built, and the shrink does NOT supersede the 30-observation floor: a
series below it stays UNSIZED_BELOW_FLOOR and its WOULD-read is a
record, never a size. `RULED_BASIS` below replaces the PROVISIONAL
label on every sized basis. The below-floor record's own words ("recorded
for the ruling on whether the shrink supersedes the count") are left as
they stand: `tests/test_f101_sizer_fixed_fee.py` holds the record field
for field against the pre-F101 source, and the ruling now answers the
question that record was kept for; `scripts/mc_size_by_evidence.py`'s RED is
accepted on the same ruling (`governance/accepted_reds.py`).

DETERMINISM: pure functions of the supplied series; no clock, no I/O.
"""

from __future__ import annotations

import math
from dataclasses import asdict, dataclass
from typing import Optional, Sequence

from adaptive_apex.testing.dynamic_envelope import (
    EnvelopeMisuse, KELLY_FRACTION, MIN_FORWARD_OBS)

#: MacLean-Thorp-Ziemba: growth is zero at TWICE the Kelly fraction —
#: the hard bound stated on every output (item 11's text, verbatim).
TWO_KELLY_MULTIPLE = 2.0

#: The cap `kelly_fraction` already applies to quarter-Kelly (1.0),
#: expressed on full Kelly: 1.0 / 0.25 = 4.0. Reused, not re-chosen.
FULL_KELLY_CAP = 1.0 / KELLY_FRACTION

#: Two-sided 95% for the edge's lower confidence bound — T-R3's alpha
#: 0.05, carried verbatim (not a new threshold; it gates nothing here,
#: it is REPORTED beside the 2x-Kelly edge so a reader can compare).
Z_95 = 1.959963984540054

#: ARCH-06 §43 G6-2's PRE-REGISTERED window, in forward bars (one return per
#: bar date, `forward_exposure.bar_path`). F178 / CL-704, RULED by Hussain,
#: ledger addendum 1198 ("1 ratified"): 1,260 daily bars, chosen a priori as
#: the five-year horizon CL-520 and CL-666 were measured on. The G6-2 bound is
#: taken ONCE, over the first G62_WINDOW_BARS bars of the forward series;
#: re-asking a fixed-sample bound as n grows confirmed 37 to 40% of no-edge
#: holders within 60 months against 2.5%
#: (research/R-CL666-reentrant-time-limit.md sections 6 and 7).
G62_WINDOW_BARS = 1260

#: Status vocabulary — every output carries exactly one.
UNSIZED_BELOW_FLOOR = "UNSIZED_BELOW_FLOOR"
NO_EVIDENCE = "NO_EVIDENCE"
NON_POSITIVE = "NON_POSITIVE"
SIZED = "SIZED"
#: F284 / CL-1135 (R-CL1135-1, RULED by Hussain, ledger addendum 1834, "yes"): a TIMING route whose
#: exposure-matched intercept over its own instrument held is not positive, or cannot be measured, is sized
#: ZERO. Its mean may be positive: that is the instrument's drift at the timer's exposure, which the HOLD
#: route carries (addendum 533 R4), not timing.
NO_TIMING_EDGE = "NO_TIMING_EDGE"

PROVENANCE = ("shrink = t^2/(1+t^2) (Baker & McHale 2013, frequentist "
              "out-of-sample growth; derived form in evidence_sizing.py); "
              "ruled fraction 0.25 (MacLean-Thorp-Ziemba, Samuelson) "
              "stacked per Rising & Wyner 2012; 2x-Kelly bound (MacLean-"
              "Thorp-Ziemba); 30-observation floor ruled (addendum 99)")

#: Item 11's standing, cited on every sized basis in place of the old
#: PROVISIONAL label (R-CL466-1, ledger addendum 1008).
RULED_BASIS = ("RULED (R-CL466-1, ledger addendum 1008): the shrink's "
               "measured growth trade is item 11's intent, and the "
               "30-observation floor stands beneath it")


@dataclass(frozen=True)
class EvidenceSizing:
    status: str
    n: int
    n_informative: int             # non-zero returns: a flat step is no evidence
    mean: float
    variance: float                # sample variance over the informative obs
    t_squared: float               # n_informative * mean^2 / variance
    shrink: float                  # t^2 / (1 + t^2)
    full_kelly: float              # mean / variance, capped at FULL_KELLY_CAP
    ruled_fraction: float          # KELLY_FRACTION, reused
    sized_fraction: float          # ruled * shrink * full_kelly, capped at 1
    kelly_multiple: float          # sized / full_kelly (= ruled * shrink)
    two_kelly_bound: float         # 2 * full_kelly: growth zero here
    edge_at_two_kelly: float       # the TRUE mean at which sized IS 2x Kelly
    edge_lower_95: float           # mean - z * sqrt(variance / n_informative)
    basis: str
    #: L12 (2026-10-07, CL-63): whether evidence is ARRIVING. UNRECORDED
    #: when the caller supplied no exposure; ACCRUING when the engine sees
    #: the market (or no bar is due yet); "NOT ACCRUING (<status>)" under
    #: an engine fault — a shortfall below the floor is then a stopped
    #: engine, not evidence on its way.
    accrual: str = "UNRECORDED"
    #: F101 / CL-346 (RULED by Hussain, addendum 837, "yees"): the deployed
    #: size's per-fill FIXED fee netted from the returns before any statistic,
    #: so the sizer reads the cost T2's restatement charges each paper fill.
    #: `netted_total` is the sum netted (a fraction of equity), and
    #: `netted_steps` the steps it landed on. With no series both are 0
    #: and the basis says none was supplied, never that the fee is nil.
    netted_total: float = 0.0
    netted_steps: int = 0
    netted_basis: str = "no fixed-fee series supplied"
    #: F178 / CL-704 (RULED, ledger addendum 1198): §43 G6-2's bound, taken
    #: ONCE over the first `g62_window_bars` forward bars and never again.
    #: None while the window is open, or when the window measured no edge
    #: (status NO_EVIDENCE or below the floor inside it); `g62_basis` says
    #: which. `edge_lower_95` above is the rolling figure, still reported,
    #: and gates nothing.
    g62_window_bars: int = G62_WINDOW_BARS
    g62_lower_95: Optional[float] = None
    g62_basis: str = "window not evaluated"

    def as_record(self) -> dict:
        return asdict(self)

    @property
    def bound_statement(self) -> str:
        """The hard bound, in words, for every consumer's output."""
        if self.status != SIZED:
            return (f"2x-Kelly bound: no bet ({self.status}); "
                    f"full Kelly est. {self.full_kelly:.4f}")
        return (f"2x-Kelly bound {self.two_kelly_bound:.4f} of equity "
                f"(growth zero there, MacLean-Thorp-Ziemba); this bet is "
                f"{self.kelly_multiple:.3f}x full Kelly; it would be 2x "
                f"Kelly only if the TRUE per-period edge were "
                f"{self.edge_at_two_kelly:.6f} against a measured "
                f"{self.mean:.6f} (lower 95% bound {self.edge_lower_95:.6f})")


def _moments(returns: Sequence[float]) -> tuple:
    n = len(returns)
    m = sum(returns) / n
    var = sum((x - m) ** 2 for x in returns) / (n - 1) if n > 1 else 0.0
    return n, m, var


def shrink_factor(t_squared: float) -> float:
    """Baker & McHale's coefficient on the plug-in evidence: 0 at no
    evidence, -> 1 as the edge's t-statistic grows without bound.
    Monotone, bounded, order-free — the MC gate pins all three."""
    if t_squared < 0 or math.isnan(t_squared):
        raise EnvelopeMisuse("t^2 must be a non-negative number")
    if math.isinf(t_squared):
        return 1.0
    return t_squared / (1.0 + t_squared)


def net_of_fixed_fees(returns: Sequence[float],
                      fixed_fees: Sequence[float]) -> list:
    """`returns` with each step's fixed fee subtracted (F101 / CL-346).

    FIRST ORDER ONLY (F101 / CL-1039): a fill's charge multiplies equity, so
    subtracting its fee from the step misses the exact path by g x fee on an
    exit held over a bar that moved g, and fee^2 on an entry (up to 4.80 bps
    a step at the live flats of 2026-12-04). A caller holding the fills
    replays the fee instead (`paper_rate.restated_bar_path`'s
    `flat_per_side`, then `evidence_sizing(..., fees_in_path=True)`), as T2
    does.

    Each fee is a non-negative fraction of equity charged on that step (the
    deployed size's flat per side, times the fills on the step's bar). Refuses
    a series of another length, or a negative or non-finite fee: a fee that
    pays the strategy is not a fee, and a fee that cannot be placed on a step
    cannot be netted honestly."""
    rets, fees = list(returns), list(fixed_fees)
    if len(fees) != len(rets):
        raise EnvelopeMisuse(
            f"fixed_fees has {len(fees)} steps against {len(rets)} returns: "
            "each fee must sit on the step its fill is on")
    out = []
    for r, f in zip(rets, fees):
        f = float(f)
        if not math.isfinite(f) or f < 0.0:
            raise EnvelopeMisuse(f"a fixed fee must be a finite non-negative "
                                 f"fraction, got {f!r}")
        out.append(float(r) - f)
    return out


def fixed_fee_series(bar_dates: Sequence[str], fill_dates: Sequence[str], *,
                     flat_per_side: float, n_legs: int = 1) -> list:
    """One fee per RETURN step of a bar path (F101 / CL-346).

    `bar_dates` are the path's bars (the returns are bar i -> i+1, so step i
    is dated `bar_dates[i + 1]`); `fill_dates` are the paper fills' bar dates
    over EVERY leg of the strategy, one entry per fill. Step i carries
    `flat_per_side` (a fraction) for each fill on its date, divided by
    `n_legs`: the strategy's path is the equal-weight mean of its legs
    (R-CL-26), so a leg's fee moves the aggregate by 1/n of it. A fill whose
    date is not a bar of the path (before the window, or on a bar the path
    lacks) is not placed — the path did not see it, and neither may the fee.
    `flat_per_side` is the flat part of what `framework_deployment.restate`
    adds to each fill: `dial_at_deployed.flat_round_trip_bps / 2 / 1e4`."""
    if n_legs < 1:
        raise EnvelopeMisuse("a strategy has at least one leg")
    if not math.isfinite(flat_per_side) or flat_per_side < 0.0:
        raise EnvelopeMisuse(f"flat_per_side must be finite and >= 0, got "
                             f"{flat_per_side!r}")
    count: dict = {}
    for d in fill_dates:
        count[str(d)[:10]] = count.get(str(d)[:10], 0) + 1
    dates = [str(d)[:10] for d in bar_dates]
    return [flat_per_side * count.get(d, 0) / n_legs for d in dates[1:]]


def evidence_sizing(returns: Sequence[float], *,
                    floor: int = MIN_FORWARD_OBS,
                    exposure_now: Optional[str] = None,
                    fixed_fees: Optional[Sequence[float]] = None,
                    fees_in_path: bool = False,
                    benchmark_returns: Optional[Sequence[float]] = None,
                    timing_route: bool = False
                    ) -> EvidenceSizing:
    """The sizing record for one forward series. Never raises on data
    (a partial or flat series is a STATUS, not a crash); raises only on
    a caller's misuse of the floor.

    `exposure_now` (`L12 CR-FORWARD-EXPOSURE`, 2026-10-07, fault CL-63): the
    strategy's latest `forward_exposure` status. Without it a below-floor
    record said "keeps earning at T1" of a strategy whose engine had
    stopped — the count reads the same either way. With it the record
    says whether evidence is accruing, and under a fault says so in the
    basis. It never changes a size: sizing is the evidence's, not the
    engine's.

    `fixed_fees` (F101 / CL-346, RULED addendum 837): one non-negative fee
    per return step, the deployed size's per-fill FIXED fee times the fills
    on that step. Every statistic — mean, variance, t^2, the shrink, the
    status — is computed on the returns NET of it, so an edge that is
    positive before the fee and negative after is NON_POSITIVE and sized
    zero, exactly as T2's restatement charges the same fee to each paper
    fill (`framework_deployment.restate`). Omitted, the record is what it
    was before the ruling, field for field.

    `fees_in_path` (F101 / CL-1039): the returns ALREADY carry the fee,
    replayed into each fill's charge (`paper_rate.restated_bar_path`'s
    `flat_per_side`), which is exact where subtracting it is first order
    only. The fee series is then checked and RECORDED, never subtracted a
    second time; every statistic is the returns' own.

    `benchmark_returns` and `timing_route` (F284 / CL-1135, R-CL1135-1, RULED by Hussain, ledger addendum
    1834): `benchmark_returns` is the strategy's own instrument HELD, one return per step of `returns` (the
    equal-weight mean over legs for a multi-leg strategy, R-CL-26), on the series the strategy is priced on.
    On a TIMING route (`timing_route=True`, any route but the HOLD route) a SIZED record is re-read against it
    (`_against_the_hold`): sized ZERO as NO_TIMING_EDGE when the exposure-matched intercept is not positive,
    otherwise the Kelly numerator is the
    intercept per informative step, never above today's fraction (Kelly against cash, the unbet capital's
    return here, is the ceiling: Thorp 2006 sec. 7.1). Not on a timing route, the benchmark is RECORDED and
    sizes nothing: the HOLD route's edge is its premium (addendum 533 R4). A timing route with NO benchmark
    (the instrument's series is not cached over every step) keeps today's record and says in its basis that the
    timing edge is UNMEASURED: the decision the ruling asks for cannot be taken without the series, and today's
    ruled sizing is what stands until it can. Neither given: today's record, field for field. The intercept is
    stated in the basis; the record gains no field (the pre-build field-for-field pins stand)."""
    from dataclasses import replace
    if fees_in_path and fixed_fees is None:
        raise EnvelopeMisuse("fees_in_path names a fee series the path carries: "
                             "pass that series as fixed_fees, to be recorded")
    if benchmark_returns is not None and len(list(benchmark_returns)) != len(list(returns)):
        raise EnvelopeMisuse(
            f"benchmark_returns has {len(list(benchmark_returns))} steps against {len(list(returns))} returns: "
            "the benchmark must be the instrument held over the SAME steps")
    sized_on = [float(x) for x in returns]
    if fixed_fees is None:
        out = _evidence_sizing(returns, floor=floor)
    elif fees_in_path:
        fees = [float(f) for f in fixed_fees]
        net_of_fixed_fees(returns, fees)          # the same refusals; result unused
        out = _evidence_sizing(returns, floor=floor)
        total, steps = sum(fees), sum(1 for f in fees if f > 0.0)
        note = (f"the deployed size's fixed fee is IN the path: {total * 1e4:.4f} "
                f"bps over {steps} fill step(s), replayed into each fill's charge, "
                "not subtracted again (F101 / CL-1039; netting RULED addendum 837)")
        out = replace(out, netted_total=total, netted_steps=steps,
                      netted_basis=note, basis=note + "; " + out.basis)
    else:
        fees = [float(f) for f in fixed_fees]
        sized_on = net_of_fixed_fees(returns, fees)
        out = _evidence_sizing(sized_on, floor=floor)
        total, steps = sum(fees), sum(1 for f in fees if f > 0.0)
        note = (f"NET of the deployed size's fixed fee: {total * 1e4:.4f} bps "
                f"netted over {steps} fill step(s) before sizing (F101 / "
                "CL-346, RULED addendum 837)")
        out = replace(out, netted_total=total, netted_steps=steps,
                      netted_basis=note, basis=note + "; " + out.basis)
    out = _against_the_hold(out, sized_on, benchmark_returns, timing_route)
    if exposure_now is None:
        return out
    from adaptive_apex.testing.forward_exposure import (
        FAULTS, VOCABULARY)
    if exposure_now not in VOCABULARY:
        raise EnvelopeMisuse(f"{exposure_now!r} is not an exposure status")
    if exposure_now in FAULTS:
        return replace(out, accrual=f"NOT ACCRUING ({exposure_now})",
                       basis=(f"NOT ACCRUING: the engine is {exposure_now}, so "
                              "a shortfall below the floor is a stopped engine, "
                              "not evidence still arriving (CL-63); "
                              + out.basis))
    return replace(out, accrual="ACCRUING")


def _against_the_hold(out: EvidenceSizing, rets: Sequence[float],
                      benchmark: Optional[Sequence[float]], timing_route: bool) -> EvidenceSizing:
    """R-CL1135-1's E3X-K on one record (F284 / CL-1135, RULED addendum 1834; research
    research/R-CL1135-1-edge-against-zero.md sections 6 and 10, gate scripts/mc_cl1135_edge_benchmark_3.py)."""
    from dataclasses import replace
    if not timing_route or out.status != SIZED:
        return out
    if benchmark is None:
        return replace(out, basis=(
            "timing edge UNMEASURED: no instrument-held series over these steps, so the record stands as "
            "sized against cash (R-CL1135-1, addendum 1834); " + out.basis))
    b = [float(x) for x in benchmark]
    n = len(rets)
    xbar = out.n_informative / out.n if out.n else 0.0
    mb = sum(b) / n
    ax = sum(rets) / n - xbar * mb
    word = (f"exposure-matched intercept {ax:.6f} a step = mean {sum(rets) / n:.6f} - exposure {xbar:.3f} x "
            f"instrument mean {mb:.6f}")
    if ax <= 0.0:
        return replace(out, status=NO_TIMING_EDGE, sized_fraction=0.0, kelly_multiple=0.0,
                       edge_at_two_kelly=0.0,
                       basis=(f"NO TIMING EDGE: {word}, not positive: the mean is the instrument's drift at "
                              "this exposure, which the HOLD route carries; sized ZERO (R-CL1135-1, addendum "
                              "1834); " + out.basis))
    full_ax = min((ax / xbar) / out.variance, FULL_KELLY_CAP)
    sized = min(out.sized_fraction, min(1.0, KELLY_FRACTION * out.shrink * full_ax))
    capped = sized >= out.sized_fraction
    multiple = sized / out.full_kelly if out.full_kelly > 0 else 0.0
    return replace(out, sized_fraction=sized, kelly_multiple=multiple,
                   edge_at_two_kelly=sized * out.variance / TWO_KELLY_MULTIPLE,
                   basis=(f"sized {sized:.4f} on the timing intercept: {KELLY_FRACTION} x shrink "
                          f"{out.shrink:.3f} x min({ax / xbar:.6f} / {out.variance:.6f}, cap)"
                          + (" [at today's fraction: Kelly against cash is the ceiling]" if capped else "")
                          + f"; {word} (R-CL1135-1, addendum 1834); " + out.basis))


def benchmark_over_bars(bar_dates: Sequence[str], closes_by_leg) -> Optional[list]:
    """One instrument-held return per step of a bar path (F284 / CL-1135): step i is bar i -> i+1, the
    equal-weight mean over legs (R-CL-26) of each leg's close ratio. `closes_by_leg` maps a leg to {date:
    close} read from the series the strategy is priced on. None when any leg lacks a close on any bar: a
    benchmark with a hole is UNMEASURED, never filled.

    F03 / CL-1506 (session A8, research/R-CL1506-mxnzar-unit-step.md): None also when any leg's step is a
    UNIT STEP, |log(c1/c0)| above the estate's one seam line (`research/data_defects.seam_indices`, read, never
    restated). A step across a vendor's change of unit (MXNZAR.FOREX's daily cache, x1000 at 2025-05-02) is not
    a return of the instrument held, so it is a hole in the measurement, not a value: this was the one reader of
    a cached daily close no defect reading reached (creation parks the series on `splice_seam`; the held book
    drops it under CL-308)."""
    from adaptive_apex.research.data_defects import seam_indices
    dates = [str(d)[:10] for d in bar_dates]
    legs = list(closes_by_leg.values())
    if not legs or len(dates) < 2:
        return None
    out = []
    for d0, d1 in zip(dates, dates[1:]):
        rs = []
        for cl in legs:
            c0, c1 = cl.get(d0), cl.get(d1)
            if c0 is None or c1 is None or not c0 > 0 or not math.isfinite(c1):
                return None
            if seam_indices([float(c0), float(c1)]):            # CL-1506: a unit step is not a return
                return None
            rs.append(float(c1) / float(c0) - 1.0)
        out.append(sum(rs) / len(rs))
    return out


def _evidence_sizing(returns: Sequence[float], *,
                     floor: int = MIN_FORWARD_OBS) -> EvidenceSizing:
    """The rolling record over every return, carrying §43 G6-2's single
    look over the pre-registered window (F178 / CL-704). The window is
    counted in BARS, flat ones included: it closes on the
    G62_WINDOW_BARS-th forward bar whatever the strategy traded."""
    from dataclasses import replace
    rets = [float(x) for x in returns]
    out = _rolling_evidence(rets, floor=floor)
    w = G62_WINDOW_BARS
    if len(rets) < w:
        return replace(out, g62_basis=(
            f"G6-2 window open: {len(rets)} of {w} pre-registered bars "
            "(ARCH-06 §43; CL-704, ledger addendum 1198)"))
    win = _rolling_evidence(rets[:w], floor=floor)
    if win.status in (NO_EVIDENCE, UNSIZED_BELOW_FLOOR):
        return replace(out, g62_basis=(
            f"G6-2 window closed at {w} bars with status {win.status} "
            f"({win.n_informative} informative): no bound to take"))
    return replace(out, g62_lower_95=win.edge_lower_95, g62_basis=(
        f"G6-2 taken once over the first {w} bars: lower 95% bound "
        f"{win.edge_lower_95:.6f} on {win.n_informative} informative "
        "(ARCH-06 §43; CL-704, ledger addendum 1198)"))


def _rolling_evidence(returns: Sequence[float], *,
                      floor: int = MIN_FORWARD_OBS) -> EvidenceSizing:
    if floor < 2:
        raise EnvelopeMisuse("a floor below 2 cannot estimate a variance")
    rets = [float(x) for x in returns]
    n = len(rets)
    inf = [x for x in rets if x != 0.0]
    n_inf = len(inf)
    if n == 0:
        return EvidenceSizing(NO_EVIDENCE, 0, 0, 0.0, 0.0, 0.0, 0.0, 0.0,
                              KELLY_FRACTION, 0.0, 0.0, 0.0, 0.0, 0.0,
                              "no forward observations: nothing to size; "
                              + PROVENANCE)
    if n_inf < 2:
        m = inf[0] if inf else 0.0
        return EvidenceSizing(
            NO_EVIDENCE, n, n_inf, m, 0.0, 0.0, 0.0, 0.0, KELLY_FRACTION,
            0.0, 0.0, 0.0, 0.0, m,
            (f"no evidence: {n} steps, {n_inf} informative — a flat path "
             "measures neither edge nor risk (t^2 undefined, read as 0, "
             "never infinite); " + PROVENANCE))
    _, m, var = _moments(inf)
    if var <= 0.0:
        return EvidenceSizing(
            NO_EVIDENCE, n, n_inf, m, var, 0.0, 0.0, 0.0, KELLY_FRACTION,
            0.0, 0.0, 0.0, 0.0, m,
            (f"no evidence: {n} steps, {n_inf} informative, variance 0 — "
             "a constant return measures no risk (t^2 undefined, read as "
             "0, never infinite); " + PROVENANCE))
    se = math.sqrt(var / n_inf)
    t2 = n_inf * m * m / var
    k = shrink_factor(t2)
    full = min(m / var, FULL_KELLY_CAP) if m > 0 else m / var
    lower = m - Z_95 * se
    if n_inf < floor:
        would = min(1.0, KELLY_FRACTION * k * max(full, 0.0))
        return EvidenceSizing(
            UNSIZED_BELOW_FLOOR, n, n_inf, m, var, t2, k, max(full, 0.0),
            KELLY_FRACTION, 0.0, 0.0, TWO_KELLY_MULTIPLE * max(full, 0.0),
            0.0, lower,
            (f"below the ruled {floor}-observation floor ({n_inf} "
             f"informative of {n} steps): unsized, keeps earning at T1; the "
             f"evidence shrink already reads {k:.3f} on t^2={t2:.2f}, so "
             f"the shrunk bet WOULD be {would:.4f} — recorded for the "
             "ruling on whether the shrink supersedes the count; "
             + PROVENANCE))
    if m <= 0.0:
        return EvidenceSizing(
            NON_POSITIVE, n, n_inf, m, var, t2, k, 0.0, KELLY_FRACTION,
            0.0, 0.0, 0.0, 0.0, lower,
            (f"non-positive measured edge {m:.6f} on {n_inf} informative "
             f"of {n} steps, t^2={t2:.2f}: sized ZERO — the evidence is "
             "against, not for; " + PROVENANCE))
    sized = min(1.0, KELLY_FRACTION * k * full)
    multiple = sized / full if full > 0 else 0.0
    edge_2x = sized * var / TWO_KELLY_MULTIPLE
    out = EvidenceSizing(
        SIZED, n, n_inf, m, var, t2, k, full, KELLY_FRACTION, sized,
        multiple, TWO_KELLY_MULTIPLE * full, edge_2x, lower,
        (f"sized {sized:.4f} = {KELLY_FRACTION} (ruled) x shrink {k:.3f} "
         f"(t^2={t2:.2f} on {n_inf} informative of {n} steps) x full Kelly "
         f"{full:.4f}" + (" [capped]" if full >= FULL_KELLY_CAP else "")
         + "; " + PROVENANCE))
    assert_within_two_kelly(out.sized_fraction, out.full_kelly)
    return out


def assert_within_two_kelly(fraction: float, full_kelly: float) -> None:
    """The hard bound as a guard: a caller that levers a sized fraction
    past twice the estimated Kelly (a vol-target lever, a hand-typed
    multiplier) is refused, not silently published."""
    if full_kelly > 0 and fraction > TWO_KELLY_MULTIPLE * full_kelly + 1e-12:
        raise EnvelopeMisuse(
            f"fraction {fraction:.4f} exceeds the 2x-Kelly bound "
            f"{TWO_KELLY_MULTIPLE * full_kelly:.4f} — growth is zero "
            "there (MacLean-Thorp-Ziemba); nothing publishes past it")


def shrunk_kelly_fraction(returns: Sequence[float]) -> Optional[float]:
    """Drop-in beside `dynamic_envelope.kelly_fraction`: the same None
    below the ruled floor, otherwise the evidence-shrunk quarter-Kelly
    (0.0 for a non-positive or flat series, as before)."""
    es = evidence_sizing(returns)
    if es.status == UNSIZED_BELOW_FLOOR:
        return None
    if es.status == NO_EVIDENCE and es.n_informative < MIN_FORWARD_OBS:
        return None
    return es.sized_fraction


def one_line(records: Sequence[dict]) -> str:
    """The nightly's line: how many strategies are sized by evidence,
    the shrink range among them, and how many wait below the floor."""
    if not records:
        return "no sizing records"
    by = {}
    for r in records:
        by.setdefault(r.get("status", "?"), []).append(r)
    parts = [f"{len(v)} {k}" for k, v in sorted(by.items())]
    sized = by.get(SIZED, [])
    if sized:
        ks = sorted(r["shrink"] for r in sized)
        parts.append(f"shrink {ks[0]:.2f}..{ks[-1]:.2f} on t^2 "
                     f"{min(r['t_squared'] for r in sized):.1f}.."
                     f"{max(r['t_squared'] for r in sized):.1f}; every bet "
                     f"<= {max(r['kelly_multiple'] for r in sized):.3f}x "
                     "full Kelly (bound 2x)")
    return "; ".join(parts)
