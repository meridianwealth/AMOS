"""The promotion judge — promote · hold · demote · retire, against a
strategy's OWN pre-registered dials, never its peers.

THE DESIGN THE MONTE CARLOS FORCED (spec v3, T-R5 revised, T-R7, T-R11,
T-R14 — each verbatim in the ratified document):

* **CUSUM watches the DIAL CHANNELS only** — shortfall-vs-dial,
  execution delay, regime lag. On returns, CUSUM is an AMBER
  INVESTIGATOR: this module can flag a returns drift and structurally
  CANNOT demote or retire on it (the design MC measured a returns-CUSUM
  false-killing 35% of genuine strategies while catching 21% of decays
  at a 41-week median delay).
* **h is calibrated numerically to a chosen in-control run length**
  via Siegmund's ARL approximation (Siegmund 1985, *Sequential
  Analysis* — grade A, the standard closed form), solved by bisection:
  no hand-picked alarm threshold anywhere.
* **T-R3/T-R12 precision:** a stage gate needs the 95% CI half-width of
  mean shortfall ≤ 25% of the F28 cost dial with n ≥ 30 — poolable
  across strategies of the same family on the same venue, because cost
  per trade is a venue/family property, not a strategy property.
* **T-R7 asymmetry:** demote on ONE alarm, immediately; promote only on
  the full gate. **T-R11:** edge is never re-verified forward.
* **T-R14:** a falling score with NO dial crossed goes to the
  discriminator — edge present but capture fallen → the family
  convention re-validation route (a WASTED edge); edge absent → retire
  (a DEAD edge, fade rate to g5 priors). Capture ratio = gross return
  over detected episodes / perfect extraction on the same episodes
  (Clarke–de Silva–Thorley transfer-coefficient logic, grade A).

Every verdict is written by the CALLER to the telemetry verdict ledger
(channels fired, evidence, thresholds in force) — this module decides
and returns; it holds no pen of its own.

DETERMINISM: pure arithmetic; no clock, no randomness.
"""

from __future__ import annotations

import math
from dataclasses import dataclass, field
from typing import Mapping, Optional, Sequence, Tuple

DIAL_CHANNELS = ("shortfall_vs_dial", "execution_delay", "regime_lag")
STAGE_DOWN = {"T3": "T2", "T2": "T1", "T1": "T0", "T0": "T0"}


class JudgeMisuse(Exception):
    pass


# ---------------------------------------------------------------- CUSUM

def calibrate_h(*, target_arl: float, k: float = 0.5) -> float:
    """Alarm threshold h for a one-sided standardised CUSUM with
    reference value k, from the chosen in-control average run length.

    Siegmund's approximation: ARL0 ≈ (exp(2kb) − 2kb − 1) / (2k²) with
    b = h + 1.166 (the standard continuity correction). Solved by
    bisection — monotone in h, so the root is unique.
    """
    if target_arl <= 1:
        raise JudgeMisuse("an in-control run length must exceed one "
                          "observation")

    def arl(h):
        b = h + 1.166
        return (math.exp(2 * k * b) - 2 * k * b - 1) / (2 * k * k)

    lo, hi = 0.01, 50.0
    for _ in range(200):
        mid = (lo + hi) / 2
        if arl(mid) < target_arl:
            lo = mid
        else:
            hi = mid
    return round((lo + hi) / 2, 4)


def cusum_statistic(values: Sequence[float], *, k: float = 0.5) -> float:
    """One-sided upper CUSUM of standardised deviations: S_t =
    max(0, S_{t-1} + x_t − k). The caller standardises."""
    s = 0.0
    for x in values:
        s = max(0.0, s + x - k)
    return s


# --------------------------------------------------------- T-R3 precision

@dataclass(frozen=True)
class PrecisionResult:
    met: bool
    n: int
    half_width: float
    limit: float
    reason: str
    #: F277 / CL-1086 (R-CL1086-1, K7): which constraint decided (d), recorded and never
    #: deciding. "floor": the sample's stopping width is inside the limit already at T-R3's
    #: n = 30, so the floor, not the width, binds; "width": it is not, so the width binds.
    #: None below the floor. research/R-CL1086-d-gate-calibration.md.
    regime: Optional[str] = None
    #: F277 / CL-1086 (R-CL1086-2, K6): the width (d) stopped on: "plug-in" (the normal mixture
    #: with the sample variance plugged in) where no range is declared, else "PrPl-EB [lo, hi]"
    #: (`testing/eb_width.py`). None below the floor.
    stop_basis: Optional[str] = None
    #: F68 / CL-1102 (session A2, 2026-12-21): the UNITS of `limit` against the sample, recorded and
    #: never deciding. ~~(d)'s limit is 25% of the dial read as the ROUND TRIP (the ruled words, spec v3
    #: T1_exit_up) while its sample is PER-FILL shortfalls and condition (c) halves the same dial
    #: (`containment.contain_cost`). Whether the words mean the per-fill dial is section 51's question
    #: (R-CL1102-1), never this build's.~~ *(struck 2026-12-22, R-CL1102-1 RULED D1 by Hussain, "yes",
    #: ledger addendum 1845:)* (d)'s limit is 25% of the PER-FILL dial, the unit its sample is in and
    #: the unit condition (c) reads (`containment.contain_cost`): 0.125 x the round-trip
    #: `cost_dial_bps`. The spec's words are unchanged. None where no gate computed it.
    units: Optional[str] = None


def shortfall_ci_gate(shortfalls_bps: Sequence[float], *,
                      cost_dial_bps: float,
                      shortfall_range_bps: Optional[Tuple[float, float]] = None
                      ) -> PrecisionResult:
    """T-R3: 95% CI half-width of mean shortfall ≤ 25% of the cost dial,
    read in the PER-FILL unit of its sample (R-CL1102-1 RULED D1, ledger addendum 1845: the limit
    is 0.125 x the round-trip `cost_dial_bps`; the spec's words are unchanged),

    Named for what it measures (a CI half-width on shortfall), NOT
    "precision": §46.7's sentinel forbids detector precision/recall
    FIGURES package-wide, and this gate — a measurement-uncertainty
    bound, a different concept entirely — stays clear of that guard's
    vocabulary rather than weakening it.

    n ≥ 30. Pool observations per family+venue BEFORE calling (T-R12) —
    pooling is the caller's assembly, the arithmetic is one place.

    F277 / CL-1086 (R-CL1086-2, K6, RULED addendum 1654; numbers PROVISIONAL,
    research/R-CL1086-2-eb-width-build.md): with `shortfall_range_bps` = (lo, hi), the venue's
    declared per-fill range (`eb_width.declared_ranges`), (d) stops on the predictable plug-in
    empirical-Bernstein width over the sample scaled by that range, and a sample holding a value
    outside it is REFUSED by name. Without it, the plug-in stop below is unchanged."""
    n = len(shortfalls_bps)
    # ~~`limit = 0.25 * cost_dial_bps`~~ (struck 2026-12-22, F68 / CL-1102, R-CL1102-1 RULED D1 by
    # Hussain, "yes", ledger addendum 1845; research/R-CL1102-1-d-limit-units.md): 25% of the
    # PER-FILL dial, half the round-trip `cost_dial_bps`, so T-R3's ruled 4x ruler-to-line ratio holds
    # against condition (c)'s per-fill line. Stated cost: about 1.6 to 2.6 times the fills to stop.
    # T-R8's `exchange_rate_from_measurement` reads this same gate and so the same limit.
    limit = 0.25 * (cost_dial_bps / 2.0)
    if cost_dial_bps <= 0:
        raise JudgeMisuse("a non-positive cost dial cannot bound a ruler")
    # F68 / CL-1102: both units on the record. ~~the decision below is unchanged~~ (struck
    # 2026-12-22, addendum 1845: D1 moves the limit above, and so the decision).
    from dataclasses import replace as _replace
    units = (f"limit {limit:.3f}bps = 25% of the PER-FILL dial {cost_dial_bps / 2:.3f}bps "
             f"(the round-trip cost dial {cost_dial_bps:.3f}bps halved); the sample is per-fill "
             f"shortfalls, and condition (c) reads the same per-fill dial "
             f"(containment.contain_cost). R-CL1102-1 RULED D1, ledger addendum 1845 "
             f"(F68 / CL-1102)")
    _tag = "; limit = 25% of the per-fill dial (CL-1102, D1)"
    if shortfall_range_bps is not None and not (
            float(shortfall_range_bps[1]) > float(shortfall_range_bps[0])):
        raise JudgeMisuse(f"declared shortfall range {tuple(shortfall_range_bps)} is empty")
    if n < 30:
        return PrecisionResult(False, n, float("inf"), limit,
                               f"n={n} below the 30 floor (T-R3)", units=units)
    m = sum(shortfalls_bps) / n
    var = sum((x - m) ** 2 for x in shortfalls_bps) / (n - 1)
    hw = 1.96 * math.sqrt(var / n)
    # F23 (CL-68, 2026-10-07): the gate is MET on the stopping half-width,
    # REPORTED at 95%. ~~`stop_hw = STOP_Z * math.sqrt(var / n)`~~ (struck
    # 2026-12-04, R-F23-1 RULED by Hussain, "switch condition accepted (d)",
    # F268, session A11): the gate STOPS on the anytime-valid half-width
    # `containment.uniform_half_width`, the same interval condition (c)
    # reads. STOP_Z covered the mean at only 0.78-0.94 on skewed shortfalls
    # (research/R-F268-live-order-path-four-steps.md section 6.2).
    from adaptive_apex.testing.containment import FLOOR_N, uniform_half_width
    stop_hw = uniform_half_width(var, n)
    # F277 / CL-1086 (R-CL1086-1, K7; research/R-CL1086-d-gate-calibration.md): the
    # stop above is unchanged. Two things are recorded beside it, deciding nothing.
    # (1) The REGIME: on every measured instrument the 30 floor, not the width, decides
    # (step 1, M5; gate 8ab4ff01, C1), and there the width is idle. (2) The claim the
    # width carries: it is the normal mixture with the sample variance plugged in, Howard
    # et al.'s (2021) "Naive SN", which "does not guarantee coverage" on asymmetric,
    # heavy-tailed data (p. 18). On BTC's spread shape it covered 0.559-0.562 at the
    # floor (C3). ~~"anytime-valid (containment.uniform_half_width)"~~ overstated that.
    regime = "floor" if uniform_half_width(var, FLOOR_N) <= limit else "width"
    if shortfall_range_bps is not None:
        _r = _eb_reading(list(shortfalls_bps), hw, limit,
                         (float(shortfall_range_bps[0]), float(shortfall_range_bps[1])))
        return _replace(_r, reason=_r.reason + _tag, units=units)
    return PrecisionResult(stop_hw <= limit, n, hw, limit,
                           f"half-width {hw:.3f}bps vs limit "
                           f"{limit:.3f}bps at n={n} (stopping half-width "
                           f"{stop_hw:.3f}bps, regime {regime}: the normal-mixture "
                           f"boundary with the sample variance plugged in "
                           f"(containment.uniform_half_width), not a coverage "
                           f"guarantee on skewed fills, R-CL1086-1; re-read "
                           f"every cycle){_tag}", regime=regime, stop_basis="plug-in",
                           units=units)


def _eb_reading(xs: list, hw: float, limit: float,
                rng: Tuple[float, float]) -> PrecisionResult:
    """(d) on a declared range (R-CL1086-2): refuse a value outside it, else stop on PrPl-EB.
    The regime is read from the same width over the first FLOOR_N values."""
    from adaptive_apex.testing.containment import FLOOR_N
    from adaptive_apex.testing.eb_width import BASIS, out_of_range, prpl_eb
    n = len(xs)
    lo, hi = rng
    basis = f"PrPl-EB [{lo:.3f}, {hi:.3f}]"
    bad = out_of_range(xs, lo, hi)
    if bad:
        return PrecisionResult(False, n, hw, limit,
                               f"{len(bad)} fill(s) outside the declared range "
                               f"[{lo:.3f}, {hi:.3f}]bps (first {bad[0]:.3f}bps): the "
                               f"empirical-Bernstein width's premise does not hold, so (d) is "
                               f"refused, never clipped (R-CL1086-2, X1)",
                               regime=None, stop_basis=basis)
    _, stop_hw = prpl_eb(xs, lo, hi)
    _, floor_hw = prpl_eb(xs[:FLOOR_N], lo, hi)
    regime = "floor" if floor_hw <= limit else "width"
    return PrecisionResult(stop_hw <= limit, n, hw, limit,
                           f"half-width {hw:.3f}bps vs limit {limit:.3f}bps at n={n} "
                           f"(stopping half-width {stop_hw:.3f}bps, regime {regime}: {BASIS}; "
                           f"range [{lo:.3f}, {hi:.3f}]bps; re-read every cycle)",
                           regime=regime, stop_basis=basis)


#: THE STOPPING COEFFICIENT (F23, CL-68; self-resolved ruling `R-F23-1`,
#: provisional until Hussain's confirm). The tester re-reads this gate every
#: hourly cycle and acts the FIRST time it passes — a stopping rule on the
#: half-width, not a one-off interval. Such a rule "will lead to a bias in
#: coverage even if all of the assumptions supporting the procedure are
#: true ... it is optimal to increase the confidence coefficient used in the
#: stopping rule" (Singham & Schruben, INFORMS J. Computing 2012, grade A;
#: same finding WSC 2009). MEASURED on this rule (`scripts/mc_f23_testing_
#: engine.py`, arena CL-68): stopping at z = 1.96 certified the 95% claim
#: before the data supported it in 52–77% of worlds, and the certified
#: claim held 90.9% of the time under skewed slippage; stopping at
#: z = 2.576 (the 99% coefficient) brought the claim to >= 0.97 on normal,
#: t3 and skewed shortfalls at 1.45–1.72x the fills, where the anytime-valid
#: width (`testing/containment.py`) needed 2.1–2.4x. The 95% CLAIM (T-R3's
#: wording) is unchanged and is what is reported; only the coefficient the
#: gate STOPS on moved. 22.8% (CL-68's own figure) does NOT transfer to
#: this gate — that measured significance-stopping (addendum 496's
#: correction holds; Johari et al. 2022 is about stopping on p < alpha).
#: *Dated note 2026-12-04 (R-F23-1 RULED, Hussain, "switch condition accepted
#: (d)"; F268, session A11):* `shortfall_ci_gate` no longer stops on this. It
#: stops on `containment.uniform_half_width`. The constant stays, as the
#: record of what (d) stopped on until then; the gates that import it
#: (`scripts/mc_f268_live_order_path.py` and others) read it as that history.
STOP_Z = 2.5758293035489004


# ------------------------------------------------------- T-R14 capture

def capture_ratio(strategy_episode_return: float,
                  perfect_episode_return: float) -> Optional[float]:
    """Gross return over detected episodes / perfect extraction on the
    same episodes. None where perfect extraction is non-positive —
    a ratio against nothing is not a measurement."""
    if perfect_episode_return <= 0:
        return None
    return strategy_episode_return / perfect_episode_return


def discriminate_decay(*, edge_present: bool,
                       capture: Optional[float],
                       prior_capture: Optional[float]) -> dict:
    """T-R14's fork, exactly: score fell, no dial crossed — which fix?"""
    if not edge_present:
        return {"route": "retire_dead_edge",
                "reason": "fresh-data re-check finds no edge: genuine "
                          "decay; fade rate to g5 priors; returns only "
                          "as a new spawn (R-CL-20)"}
    if capture is not None and prior_capture is not None \
            and capture < prior_capture:
        return {"route": "revalidate_convention",
                "reason": f"edge present but capture fell "
                          f"({prior_capture:.2f} -> {capture:.2f}): a "
                          "WASTED edge — the family convention "
                          "re-validation route, never a recipe edit"}
    return {"route": "hold_investigate",
            "reason": "edge present and capture not fallen: the score "
                      "move is unexplained — amber, keep measuring"}


# ------------------------------------------------------------ the judge

@dataclass(frozen=True)
class Verdict:
    verdict: str                 # promote | hold | demote | retire
    stage_after: str
    channels_fired: tuple
    reason: str
    amber: tuple = field(default_factory=tuple)


def judge_promotion(*, stage: str,
                    dial_cusums: Mapping,        # channel -> statistic
                    h: float,
                    dials_crossed: Sequence[str],
                    stopout_breached: bool,
                    precision: PrecisionResult,
                    full_gate_met: bool,
                    returns_cusum: Optional[float] = None,
                    decay_route: Optional[Mapping] = None) -> Verdict:
    """One strategy, its own dials, four verdicts, fixed priority.

    Priority is the ruled asymmetry: retire > demote > promote > hold.
    A returns-CUSUM value may add an AMBER flag and can never place a
    verdict — pinned by the absence of any branch that reads it for one.
    """
    unknown = set(dial_cusums) - set(DIAL_CHANNELS)
    if unknown:
        raise JudgeMisuse(
            f"channels {sorted(unknown)} are not dial channels. CUSUM "
            "monitors the HIGH-SIGNAL channels only (T-R5 revised); "
            "anything else is an amber investigation, not a monitor.")
    amber = []
    if returns_cusum is not None and returns_cusum > h:
        amber.append(f"returns-CUSUM {returns_cusum:.2f} > h {h:.2f} — "
                     "amber investigation only, never a trigger (T-R5)")

    if stopout_breached:
        return Verdict("retire", "retired", ("stopout",),
                       "stop-out quantile breached (R-CL-16) — the one "
                       "returns-side event that retires", tuple(amber))
    if decay_route is not None and \
            decay_route.get("route") == "retire_dead_edge":
        return Verdict("retire", "retired", ("running_score_floor",),
                       str(decay_route["reason"]), tuple(amber))

    fired = tuple(ch for ch, s in dial_cusums.items() if s > h) + \
        tuple(f"dial:{d}" for d in dials_crossed)
    if fired:
        return Verdict("demote", STAGE_DOWN[stage], fired,
                       "one alarm demotes, immediately (T-R7 "
                       "demote-fast); attribution route fires per F28",
                       tuple(amber))
    if full_gate_met and precision.met:
        up = {"T0": "T1", "T1": "T2", "T2": "T3", "T3": "T3"}[stage]
        return Verdict("promote", up, (),
                       f"full gate met at {stage}; {precision.reason}",
                       tuple(amber))
    return Verdict("hold", stage, (),
                   ("precision not yet at T-R3: " + precision.reason
                    if not precision.met else
                    "gate not fully met — stay, keep measuring"),
                   tuple(amber))


# ------------------------------------------- T1 -> T2 gate (2026-09-03)
# The operator's resolved task 1 (addendum 183): T-R3 as ruled, no new
# rule. Four conditions, every one measured-cost or parity — T-R11
# forbids any returns-based criterion, and none appears below.

@dataclass(frozen=True)
class T2GateResult:
    passed: bool
    conditions: Mapping
    reason: str
    #: Item 12 (build order line 14, 2026-09-19): the containment record
    #: behind condition (c) when the caller supplied its own fills; None
    #: on the legacy point-test path.
    containment: Optional[Mapping] = None
    #: F277 / CL-1086 (R-CL1086-2): the width condition (d) stopped on ("plug-in" or
    #: "PrPl-EB [lo, hi]"), None below the floor.
    d_stop_basis: Optional[str] = None
    #: F03 / CL-1171 (R-CL1171-1 O4r, RULED addendum 1863): condition (b)'s
    #: reading, NOT CHECKED, with its unit and the family-plan departure as
    #: information (`trade_count_reading`). It is never in `conditions`.
    b_trade_count: Optional[Mapping] = None


def trade_count_reading(paper_trade_count: int, *,
                        plan: Optional[Mapping] = None) -> dict:
    """Condition (b) as RULED (F03 / CL-1171, R-CL1171-1 option O4r, Hussain
    "ys for ruling 3", ledger addendum 1863): **NOT CHECKED, never MET, and it
    gates nothing** until a spec's own in-sample fill rate is stored (then
    O2's two-sample exact Poisson test, a later row). Until this, (b) was
    `1 <= count <= 10 ** 6` and read MET for every strategy with one fill.

    The UNIT is fills (legs): a round trip is two, a buy-and-hold one.
    `plan`, where the caller has it, is the family plan's rate and the paper
    span: {"N_rt_per_yr": float, "years": float, "source": str}. It is
    reported as INFORMATION, read by no gate: the expected fills (2 x N x
    years), the ratio and the exact one-sample Poisson tails. Why it is not a
    gate: at 0.2-5 expected fills a Poisson test detects only multi-fold
    departures (Krishnamoorthy & Thomson 2004), and under clustered fills a
    99% family-plan band refused 8.7-10.1% of strategies trading as planned
    (gate scripts/mc_cl1171_b_not_checked.py, results da04ad34). Research:
    research/R-CL1171-1-trade-range-four-steps.md."""
    import math
    n = int(paper_trade_count)
    out = {"reading": "NOT CHECKED", "unit": "fills (legs: a round trip is 2)",
           "count": n, "gates": False,
           "why": ("no spec in-sample fill rate is stored; the family plan is "
                   "information only (R-CL1171-1 O4r, addendum 1863)")}
    try:
        N = float((plan or {}).get("N_rt_per_yr"))
        yrs = float((plan or {}).get("years"))
    except (TypeError, ValueError):
        out["plan"] = None
        return out
    if not (N > 0 and yrs > 0):
        out["plan"] = None
        return out
    lam = 2.0 * N * yrs

    def cdf(k):
        if k < 0:
            return 0.0
        s, t = 0.0, math.exp(-lam)
        for i in range(k + 1):
            s += t
            t *= lam / (i + 1)
        return min(s, 1.0)
    out["plan"] = {"N_rt_per_yr": round(N, 4), "years": round(yrs, 4),
                   "source": str((plan or {}).get("source") or ""),
                   "expected_fills": round(lam, 3),
                   "ratio": round(n / lam, 3),
                   "p_at_most": round(cdf(n), 6),
                   "p_at_least": round(1.0 - cdf(n - 1), 6)}
    return out


def t2_promotion_gate(*, parity_streak_unbroken: bool,
                      paper_trade_count: int,
                      expected_trade_range: Optional[Sequence] = None,
                      paper_shortfall_mean_bps: Optional[float] = None,
                      cost_dial_bps: float,
                      pooled_shortfalls_bps: Sequence,
                      own_shortfalls_bps: Optional[Sequence] = None,
                      live_route_absent_reason: Optional[str] = None,
                      own_flat_round_trip_bps: Optional[float] = None,
                      own_sample_source: Optional[str] = None,
                      measured_delay_absent_reason: Optional[str] = None,
                      measured_spread_absent_reason: Optional[str] = None,
                      horizon_wait_reason: Optional[str] = None,
                      first_tradable_wait_reason: Optional[str] = None,
                      shortfall_range_bps: Optional[Tuple[float, float]] = None,
                      trade_count_plan: Optional[Mapping] = None
                      ) -> T2GateResult:
    """(a) T0 parity streak unbroken through T1; (b) ~~paper trade count
    within the spec's expected range~~ *(F03 / CL-1171, RULED O4r, addendum
    1863: NOT CHECKED and in no condition until a spec's in-sample fill rate
    is stored; `trade_count_reading` carries it on the result, and
    `expected_trade_range` is accepted and not read)*; (c) the strategy's paper shortfall
    is CONTAINED in the F28 cost dial — `abs(mean) + hw <= dial` with an
    anytime-valid half-width (item 12, `testing/containment.py`,
    PROVISIONAL under the 2026-09-19 ruling until real dispersion exists
    and the gate is ruled) when the caller supplies `own_shortfalls_bps`;
    the former point test `abs(mean) <= dial` where it does not, named
    as such on the result; (d) T-R3/T-R12 CI gate on the pooled family x
    venue shortfalls. Pool BEFORE calling, per shortfall_ci_gate's own
    contract. No returns anywhere (T-R11).

    **(e) A LIVE EXECUTION ROUTE MUST EXIST.** `G26 CP-FX-VENUE`, Hussain's
    disposition of 2026-10-01: CHFSGD.FOREX and MXNZAR.FOREX are RESEARCH-ONLY —
    they have no IBKR contract in any ordering and a synthetic would cost about
    USD 16,000 a trade against a GBP 1,000 pilot ceiling. Before this, the four
    criteria asked about parity, counts, containment and precision and **none
    asked whether the instrument could be traded at all**, so such a strategy
    could clear every one and promote to live money.

    `live_route_absent_reason` is the caller's lookup
    (`execution.live_route.live_route_absent_reason`) and it REFUSES the gate when
    set, carrying the reason onto the result. It defaults to `None` so existing
    callers are unchanged — and `None` means no RECORDED absence, never a verified
    presence.

    **(f) A MEASURED DELAY, where the verdict stood on the bound.** R-CL517-2
    (ledger addendum 1057, Hussain): a strategy judged under the venue's
    DECLARED delay bound may enter T0 and T1 paper and may NOT be promoted
    toward T2 or live while its venue's delay is unmeasured.
    `measured_delay_absent_reason` is the caller's lookup
    (`research/fill_convention.delay_wait_reason`); set, it REFUSES the gate,
    the reason reading WAITS ON A MEASURED DELAY. None leaves (f) met, and
    every existing caller unchanged.

    **(h) A MEASURED SPREAD.** F03 / CL-814, addendum 665, *"proposal 1 is
    ratified"*: *"Any instrument with a strategy that passes or nearly passes
    needs a measured spread before promotion; until then it waits."*
    `measured_spread_absent_reason` is the caller's lookup
    (`execution.quote_coverage.spread_wait_reason`); set, it REFUSES the gate,
    the reason reading WAITS ON A MEASURED SPREAD. None leaves (h) met and every
    existing caller unchanged (None: the caller asked and found a measurement,
    or did not ask; the T2 runner is the caller that asks). Written above (g)
    only so (g)'s lines stay as CL-815 landed them.

    **(g) THE DECLARED-HORIZON RULE, at bar sizes of an hour or less.** CL-815,
    ledger addendum 665 (ratified 2026-10-09): such a cell waits on faster
    execution while its venue's delay is not proven under 15 minutes, and on
    finer data where it is FAST and the cell's horizon is under the hour.
    `horizon_wait_reason` is the caller's lookup
    (`research/fill_convention.horizon_wait_reason`); set, it REFUSES the gate.
    It is not (f): (f) lifts once the delay is MEASURED, (g) only once it is
    measured fast enough. None leaves (g) met.

    **(i) A LEGACY PASS RE-CHECKED AT ITS FIRST TRADABLE PRICE.** F03 /
    CL-814, R-CL814-1 RULED (A) (ledger note fbdf37fe): a single-rule pass
    judged at the decision close before R-CL476-1 is re-checked once, hold-
    only, at the worst executable convention, and WAITS ON FINER DATA while
    that re-check is owed or computed a fail (addendum 665: never passed on
    bars, never refused for it). `first_tradable_wait_reason` is the caller's
    lookup (`research/convention_recheck.wait_reason`); set, it REFUSES the
    gate. None leaves (i) met and every existing caller unchanged."""
    # F03 / CL-1171 (O4r, addendum 1863): (b) is read, recorded and never gated.
    b_reading = trade_count_reading(paper_trade_count, plan=trade_count_plan)
    # F277 / CL-1086 (R-CL1086-2): the venue's declared range, when the caller supplies it,
    # puts (d) on the empirical-Bernstein width (`shortfall_ci_gate`'s docstring); None keeps the
    # plug-in stop and every existing caller unchanged.
    ci = shortfall_ci_gate(list(pooled_shortfalls_bps),
                           cost_dial_bps=cost_dial_bps,
                           shortfall_range_bps=shortfall_range_bps)
    conditions = {
        "a_parity_streak_unbroken": bool(parity_streak_unbroken),
    }
    containment = None
    if own_shortfalls_bps is not None:
        # F68 / CL-208 (2026-10-13, R-F68-1 PROVISIONAL): the fills are PER
        # FILL (one-way) and `cost_dial_bps` is the ROUND TRIP; `contain` was
        # called with the two as if one unit, so a cost up to 2x the model
        # read contained. `contain_cost` names both units and the margin.
        # (d) below is unchanged: its "25% of the dial" with n counted in
        # fills is the testing spec's own words (T1_exit_up). *(Dated note,
        # 2026-12-22, F68 / CL-1102: (d) now reads those words in the per-fill
        # unit, R-CL1102-1 RULED D1, addendum 1845; see `shortfall_ci_gate`.)*
        from adaptive_apex.testing.containment import contain_cost
        # CL-225 (2026-10-14): the flat split and the fills' source only
        # feed the record's two-sided `fidelity` reading; (c) never reads it.
        c = contain_cost(list(own_shortfalls_bps), round_trip_dial_bps=cost_dial_bps,
                         flat_round_trip_bps=own_flat_round_trip_bps,
                         sample_source=own_sample_source)
        containment = c.as_record()
        conditions["c_shortfall_contained_in_dial"] = bool(c.contained)
        c_note = c.reason
    else:
        conditions["c_shortfall_mean_inside_dial"] = bool(
            paper_shortfall_mean_bps is not None
            and abs(paper_shortfall_mean_bps) <= cost_dial_bps)
        c_note = ("(c) is the legacy point test: the caller supplied no own "
                  "fills, so containment could not be asked")
    conditions["d_ci_gate"] = ci.met
    # (e) `G26`: research-only instruments may never be promoted to live.
    conditions["e_live_route_exists"] = live_route_absent_reason is None
    # (f) R-CL517-2: a verdict priced on the declared delay bound waits on
    # the venue's measured delay before T2.
    conditions["f_measured_delay_if_bound"] = measured_delay_absent_reason is None
    # (h) CL-814, addendum 665 proposal 1: a measured spread before promotion.
    conditions["h_measured_spread"] = measured_spread_absent_reason is None
    # (g) CL-815: addendum 665's declared-horizon rule, read from the verdict.
    conditions["g_declared_horizon_rule"] = horizon_wait_reason is None
    # (i) CL-814, R-CL814-1: a legacy pass re-checked at its first tradable price.
    conditions["i_first_tradable_recheck"] = first_tradable_wait_reason is None
    passed = all(conditions.values())
    failing = [k for k, v in conditions.items() if not v]
    return T2GateResult(
        passed=passed, conditions=conditions,
        reason=(("T2 gate met on measured costs and parity alone (T-R3, "
                 "T-R11, T-R12)" if passed else
                 f"holding at T1: {', '.join(failing)}; {ci.reason}")
                + f"; {c_note}"
                + (f"; NO LIVE ROUTE: {live_route_absent_reason}"
                   if live_route_absent_reason else "")
                + (f"; {measured_delay_absent_reason}"
                   if measured_delay_absent_reason else "")
                + (f"; {measured_spread_absent_reason}"
                   if measured_spread_absent_reason else "")
                + (f"; {horizon_wait_reason}" if horizon_wait_reason else "")
                + (f"; {first_tradable_wait_reason}"
                   if first_tradable_wait_reason else "")
                + f"; (b) NOT CHECKED: {paper_trade_count} fill(s), gates nothing (CL-1171)"),
        containment=containment, d_stop_basis=ci.stop_basis,
        b_trade_count=b_reading)


def exchange_rate_from_measurement(*, paper_shortfalls_bps: Sequence,
                                   live_shortfalls_bps: Sequence,
                                   cost_dial_bps: float,
                                   family: str, venue: str,
                                   measured_on: str) -> Mapping:
    """T-R8 (resolved task 3, addendum 183): the measured paper/live
    shortfall ratio replaces the provisional 0.5 exchange rate the FIRST
    time T-R3 precision is met on a family x venue — both sides must
    clear the CI gate, and the record carries its provenance."""
    paper_ci = shortfall_ci_gate(list(paper_shortfalls_bps),
                                 cost_dial_bps=cost_dial_bps)
    live_ci = shortfall_ci_gate(list(live_shortfalls_bps),
                                cost_dial_bps=cost_dial_bps)
    if not (paper_ci.met and live_ci.met):
        return {"replaced": False, "rate": 0.5,
                "basis": ("provisional 0.5 stands (T-R8): paper CI "
                          f"{paper_ci.reason}; live CI {live_ci.reason}")}
    paper_mean = sum(paper_shortfalls_bps) / len(paper_shortfalls_bps)
    live_mean = sum(live_shortfalls_bps) / len(live_shortfalls_bps)
    if live_mean <= 0:
        raise JudgeMisuse("a non-positive live shortfall mean cannot "
                          "denominate an exchange rate")
    rate = paper_mean / live_mean
    return {"replaced": True, "rate": rate,
            "family": family, "venue": venue, "measured_on": measured_on,
            "basis": (f"measured paper/live = {paper_mean:.2f}/"
                      f"{live_mean:.2f}bps at n={paper_ci.n}/{live_ci.n}, "
                      "both sides clearing T-R3 precision; replaces the "
                      "provisional 0.5 (T-R8), provenance this record")}
