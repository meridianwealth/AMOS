"""What a result could have detected — the bound that travels with it.

**THE GAP THIS CLOSES (2026-08-19).** Every result object in the estate is a
point estimate with no uncertainty. `StrategyTesterReport.summary()`,
`EquityCurveResult` and `KillCriteriaResult` each carry a raw count —
`closed_trades`, `n_eval_bars`, `n_bars` — and nothing else: no standard error,
no interval, no t-statistic. The nearest thing to a power statement anywhere was
`equity_curve_tester.py`'s bare literal warning below 252 eval bars, with no
effect size and no alpha attached.

**Speed does not come from a shorter window.** The window cannot be shortened —
`years_to_evidence` is a fact about the arithmetic, not a policy. It comes from
a result arriving with its own bound attached, so a run that could never have
detected the edge it was looking for says so at the moment it reports.

PORTED RESEARCH-SIDE, AND THAT IS A STANDING RULING
-----------------------------------------------------
`runtime/universe.py:4-8` ported only the volatility-ratio half of the Meridian
reference's `stage0/universe_measurement.py` and ruled the rest out of the
runtime explicitly: *"The rest of that module (effective breadth,
years-to-evidence) belongs to the research-side correlation-breadth question
Milestone 0 already answered (open-items #4), not to a per-decision runtime
measure."* That ruling stands, so this lives under `research/` and no decision
path imports it.

THE TWO CONVENTIONS, AND WHY THE STRICTER ONE IS RULED
--------------------------------------------------------
Ruled by Hussain, 2026-08-19: **FIX4's TWO-SIDED BONFERRONI quantile**, not
M00's one-sided 1.645. On 8.79 years the two give minimum detectable Sharpe
0.661 against 0.555, and at k_eff=5 the Bonferroni convention gives ~0.87. The
stricter bar is ruled *because the design tests many candidates* — a one-sided
threshold chosen once and applied to a sweep is the shape multiple-testing
correction exists to prevent.

**A NUMBER WITHOUT ITS CONVENTION IS THE AMBIGUITY THIS CLOSES**, so every
figure this module produces is emitted beside the name of the convention that
produced it. `Detectability.convention` is not decoration.

COUNTING UNITS, ALSO RULED
----------------------------
**Hypotheses are NOMINAL.** S023's 45-point sizing sweep counts 45, not 1 —
FIX4's own fallback, *"conservative and wrong in the safe direction"*. Nothing
here estimates a correlation-deflated `k_eff`; the nominal count is what is
carried.

**Observations are CLOSED TRADES, not calendar bars.** FIX4's power table is
denominated in trades (155 for 80% power at per-trade Sharpe 0.20), and a
strategy in the market 10% of the time should not get credit for the 90% it sat
out.

WHAT THIS MODULE DELIBERATELY DOES NOT DO
-------------------------------------------
**No deflation function.** `kill_criteria.py:128-133` refuses to deflate and
says why — Bonferroni, a deflated Sharpe ratio and a raised KC1 multiple *"all
'survive deflation' and give different verdicts on the same margin"*, and no
method is pre-registered. That refusal is pinned by
`tests/test_kill_criteria_kc4_kc5.py` and is correct. **KC4's formula is an
OPEN RULING.** Applying a Bonferroni t-quantile to a *detectability floor* is
not the same act as deflating a *test statistic*, and this module does the
first only.

**No bridge from t-statistics to KC1.** FIX4 §3 deflates a t-statistic while
KC1 — the live pass/fail metric — is return-per-maxDD. No bridge exists in §6,
in FIX4, or in the vault. `scripts/s023_kill_criteria.py:59-65` states this and
declines to invent one; so does this. **`Detectability` is therefore adjacent
evidence, never a verdict**, which is §46.9's own wording: reported *"adjacent
to the evaluation count and never in place of it"*.

**Effective breadth is 1.00 today, forced by n=1.** So `s_min` is computed
against a breadth the estate cannot currently improve, and the bound it reports
is the one a single-instrument universe is stuck with — not a property of the
strategy.
"""
from __future__ import annotations

import math
from dataclasses import dataclass

#: M00's convention: the one-sided 95% normal quantile. Kept because M00's
#: recorded table is expressed in it and the cross-check reproduces that table.
T_CRIT_ONE_SIDED_95 = 1.645

#: The two-sided 95% normal quantile, k=1. FIX4's convention, and the ruled one.
T_CRIT_TWO_SIDED_95 = 1.959963984540054

ONE_SIDED = "one-sided 95% (M00 convention, t=1.645)"
TWO_SIDED_BONFERRONI = "two-sided 95% Bonferroni (FIX4 convention)"

#: Forced by n=1. Not a measurement of this strategy — a property of the
#: universe, recorded so a reader does not mistake the floor for a verdict.
EFFECTIVE_BREADTH_TODAY = 1.00


def two_sided_bonferroni_t(hypotheses: int, alpha: float = 0.05) -> float:
    """The two-sided quantile at `alpha / hypotheses`.

    `hypotheses` is the NOMINAL count, per the ruling. No correlation
    deflation is attempted: an effective count is a different quantity and
    estimating one here would be inventing a statistic.
    """
    if hypotheses < 1:
        raise ValueError(f"hypotheses={hypotheses}; a test count below 1 is "
                         "not a count")
    return _normal_quantile(1.0 - (alpha / hypotheses) / 2.0)


def years_to_evidence(single_sharpe: float, eff_breadth: float,
                      t_crit: float = T_CRIT_ONE_SIDED_95) -> float:
    """Years for the lower confidence bound on Sharpe to clear zero.

    Ported from `meridian-reference/stage0/universe_measurement.py:73-79`,
    unchanged in substance — `sqrt` and `max` come from the standard library
    here rather than numpy, because this takes scalars and importing numpy for
    a square root would be the only reason this module needed it.
    """
    portfolio_sharpe = single_sharpe * math.sqrt(max(eff_breadth, 1e-9))
    if portfolio_sharpe <= 0:
        return float("inf")
    return float((t_crit / portfolio_sharpe) ** 2)


def minimum_detectable_sharpe(span: float, eff_breadth: float,
                              t_crit: float = T_CRIT_ONE_SIDED_95) -> float:
    """**THE INVERSE.** `S_min = t_crit / sqrt(eff_breadth × span)`.

    Algebraically the inverse of `years_to_evidence`, and
    `tests/test_detectability.py` checks the round trip rather than asserting
    it. `span` is in the SAME UNITS the caller measured — years for a calendar
    result, closed trades where the ruling makes trades the observation unit.
    The unit travels on `Detectability.span_units`, because the number alone
    cannot say which it is.
    """
    if span <= 0 or eff_breadth <= 0:
        return float("inf")
    return float(t_crit / math.sqrt(eff_breadth * span))


#: §18's bar: *"Where detection_power is below 0.80 the hypothesis may be
#: registered only as exploratory."* Not a default chosen here — the section's.
POWER_BAR = 0.80

#: z for 80% power. One place, so the constant cannot drift between callers.
Z_POWER_80 = 0.8416212335729143


def power_scaling_factor(power: float = POWER_BAR) -> float:
    """How much larger than `s_min` the `power`-line effect size is.

    **`s_min` IS NOT A POWER FIGURE, AND THAT IS THE POINT.** It is
    `t_crit / sqrt(n)` — the effect exactly at the critical value — so a
    strategy whose true edge equals `s_min` is detected barely more often than
    a coin toss. Measured: **62.4%**, and invariantly so, because it is a fixed
    relation between the two-sided quantile and the one-sided critical value
    with no `n` in it.

    §18 asks for **0.80**, which is larger by a constant **1.2686**.

    The relation, written out because a reader should not have to reconstruct
    it: an effect `d` is detected with power `1-β` when

        d · sqrt(n)  =  z_alpha + z_beta

    so the 0.80-line effect is `(z_alpha + z_beta) / sqrt(n)` against `s_min`'s
    `z_two_sided / sqrt(n)`. The ratio is free of `n`, which is why one
    constant serves every sample size.

    **CROSS-CHECKED AGAINST FIX4'S OWN PUBLISHED FIGURE**, not against this
    module: `n = ((z_alpha + z_beta)/0.20)^2 = 154.56 → 155 trades for 80%
    power at per-trade Sharpe 0.20`. `tests/test_power_gate.py` asserts it.
    """
    if not 0.0 < power < 1.0:
        raise ValueError(f"power={power} is not a probability strictly "
                         "between 0 and 1")
    z_beta = _normal_quantile(power)
    return (T_CRIT_ONE_SIDED_95 + z_beta) / T_CRIT_TWO_SIDED_95


def minimum_detectable_sharpe_at_power(events: int, *, hypotheses: int = 1,
                                       power: float = POWER_BAR,
                                       eff_breadth: float =
                                       EFFECTIVE_BREADTH_TODAY) -> float:
    """The edge a run of `events` could detect `power` of the time.

    **THE QUANTITY THE GATE ASKS FOR — and it is NOT power proper.** Power
    needs a registered effect size per hypothesis and nothing in this estate
    registers one (§18's `detection_power` has zero occurrences in code). This
    answers the same governance question from data the estate actually has:
    *how large would the edge have to be for this run to have found it?*

    Two dials, both on, and they are separate:
      * **Bonferroni** prices HOW MANY TIMES you looked. Direction-blind.
      * **Two-sided** is what lets the gate see the bad direction as well as
        the good — which refusing an underpowered RETIREMENT requires. A
        one-sided test cannot judge a retirement at all.
    """
    base = minimum_detectable_sharpe(
        float(events), eff_breadth, two_sided_bonferroni_t(hypotheses))
    return base * power_scaling_factor(power)


@dataclass(frozen=True)
class Detectability:
    """What a run of this size could have detected. **Never a verdict.**"""

    #: CLOSED TRADES where the result has them, per the ruling.
    events: int
    span: float
    span_units: str
    eff_breadth: float
    #: The NAMED convention. A figure without it is unreadable.
    convention: str
    #: Nominal, never correlation-deflated.
    hypotheses: int
    #: At k=1 — what one pre-registered test could have found.
    s_min_single: float
    #: At the nominal hypothesis count — what this sweep could have found.
    s_min_at_k: float

    def lines(self) -> list[str]:
        """Rendered for printing BESIDE a verdict, never in place of one.

        **ASCII ONLY.** `EquityCurveResult.format_report` is asserted
        ASCII-clean by `test_format_report_ascii_only`, and these lines are
        rendered into it — so no em-dash, however much the prose elsewhere in
        this module uses one.
        """
        return [
            "DETECTABILITY (adjacent evidence, not a verdict):",
            f"  Events:            {self.events} ({self.span_units})",
            f"  Effective breadth: {self.eff_breadth:.2f}"
            + ("  [forced by n=1 - not improvable today]"
               if self.eff_breadth <= 1.0 else ""),
            f"  Convention:        {self.convention}",
            f"  Hypotheses:        {self.hypotheses} (nominal, not deflated)",
            f"  Min detectable S:  {self.s_min_single:.3f} at k=1",
            f"  Min detectable S:  {self.s_min_at_k:.3f} at k={self.hypotheses}",
        ]


def detectability(events: int, *, hypotheses: int = 1,
                  eff_breadth: float = EFFECTIVE_BREADTH_TODAY,
                  span_units: str = "closed trades") -> Detectability:
    """The block a result carries. `events` is the observation count.

    A run with **zero** events reports `inf` rather than raising: a strategy
    that never traded is a real outcome, and the honest bound on it is that no
    edge of any size could have been detected.
    """
    t_at_k = two_sided_bonferroni_t(hypotheses)
    return Detectability(
        events=events,
        span=float(events),
        span_units=span_units,
        eff_breadth=eff_breadth,
        convention=TWO_SIDED_BONFERRONI,
        hypotheses=hypotheses,
        s_min_single=minimum_detectable_sharpe(
            float(events), eff_breadth, T_CRIT_TWO_SIDED_95),
        s_min_at_k=minimum_detectable_sharpe(
            float(events), eff_breadth, t_at_k),
    )


def _normal_quantile(p: float) -> float:
    """Inverse standard normal CDF.

    `statistics.NormalDist` is standard library and exact enough; written as a
    named helper so the one place a quantile is produced is greppable.
    """
    from statistics import NormalDist

    return float(NormalDist().inv_cdf(p))
