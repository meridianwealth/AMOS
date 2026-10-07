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

#: Status vocabulary — every output carries exactly one.
UNSIZED_BELOW_FLOOR = "UNSIZED_BELOW_FLOOR"
NO_EVIDENCE = "NO_EVIDENCE"
NON_POSITIVE = "NON_POSITIVE"
SIZED = "SIZED"

PROVENANCE = ("shrink = t^2/(1+t^2) (Baker & McHale 2013, frequentist "
              "out-of-sample growth; derived form in evidence_sizing.py); "
              "ruled fraction 0.25 (MacLean-Thorp-Ziemba, Samuelson) "
              "stacked per Rising & Wyner 2012; 2x-Kelly bound (MacLean-"
              "Thorp-Ziemba); 30-observation floor ruled (addendum 99)")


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


def evidence_sizing(returns: Sequence[float], *,
                    floor: int = MIN_FORWARD_OBS,
                    exposure_now: Optional[str] = None) -> EvidenceSizing:
    """The sizing record for one forward series. Never raises on data
    (a partial or flat series is a STATUS, not a crash); raises only on
    a caller's misuse of the floor.

    `exposure_now` (`L12 CR-FORWARD-EXPOSURE`, 2026-10-07, fault CL-63): the
    strategy's latest `forward_exposure` status. Without it a below-floor
    record said "keeps earning at T1" of a strategy whose engine had
    stopped — the count reads the same either way. With it the record
    says whether evidence is accruing, and under a fault says so in the
    basis. It never changes a size: sizing is the evidence's, not the
    engine's."""
    out = _evidence_sizing(returns, floor=floor)
    if exposure_now is None:
        return out
    from dataclasses import replace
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


def _evidence_sizing(returns: Sequence[float], *,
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
