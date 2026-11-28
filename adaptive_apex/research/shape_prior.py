"""The hunt's PRIOR per shape per asset class — addendum 486 as amended by 495.

**THE GAP, NAMED BEFORE THE BUILD (R3).** CL-77 component (2): the prior per
shape per asset class, moved only by calibrated evidence, with a pre-committed
two-way ratchet. The rule is RULED: Hussain confirmed *"486 as amended by 495,
not 486 as written"*, (a)–(f) — **"yes"** (2026-10-07, note under addendum
495). What the estate does in its absence: `hunt_allocation` learns per ARM
(asset class x interval) from passes-per-cell, which reads 0.0 on every crypto
arm (CL-48); `spawn_priors` carries R-CL-30 stamps nothing reads (CL-24); no
quantity anywhere says how much a shape is EXPECTED to pass on an asset class,
or moves that expectation on evidence. The rule existed only inside
`scripts/mc_prior_ratchet.py`.

WHAT THIS MODULE DOES THAT NO CHECK REQUIRES
=============================================
It QUARANTINES a phase whose screen failed its calibration, and refuses to
weigh it, rather than discounting it. A biased screen's passes are not weaker
evidence, they are no evidence: 495 measured the 486 rule reading −0.03 on a
biased coin where this rule holds the prior at 1.00.

THE RULE, item by item (495's text, quoted where it binds)
==========================================================
(a) *"A look is evidence only when the screen that produced it is measured
    against planted nulls ... the calibration is re-measured every phase and a
    failed phase is quarantined, never weighed."* — `PhaseEvidence.calibrated`.
(b) *"vague component 0.1·Beta(1,1) ... the published component's strength
    stated as the mixture's computed Morita effective sample size, never
    asserted as '30'."* — `mixture_posterior`, `morita_ess`.
(c) *"Staleness by a sliding window of ten phases"* — `WINDOW_PHASES`.
(d) the ratchet, lifted line for line from the harness core
    (`mc_prior_ratchet.run_rules`, the arm that measured 1.00 on the biased
    coin): notches {1, ¾, ½, ¼, 0}; z = |window mean − p0| / own SE; DOWN when
    z > (i+1) + band at two consecutive phase ends, UP when z < i − band at
    two, or effective looks < 30, or calibration fails (full prior at once);
    band 0.5 claiming more edge, 0.3 claiming less. Precedence as the harness:
    calibration, thin, down, up.
(e) pooling within asset class only, Morris's unequal-variance form —
    `pool_within_class`.
(f) the prior VALUES per shape from the universe papers — `PUBLISHED_PRIORS`.

TWO INTERPRETATIONS, MARKED PROVISIONAL (engineering's, not the ruling's)
=========================================================================
1. **(f) gives DIRECTIONS, not pass rates.** The translation: AGAINST / ZERO /
   INVERTED → p0 = the screen's own false-pass level (an absent effect passes
   at the level — chosen a priori); SILENT → Beta(1,1); **SUPPORTS → vague,
   with the gap NAMED**, because the pass rate a supported effect earns is the
   screen's POWER at the published effect size, and nothing has measured it.
   R4(c): a declared gap explains the absence of a value, never supplies one.
2. **(e)'s "ρ estimated per cell with an explicit ρ̂ < 0 branch"** is read as
   the intra-cluster correlation of a cell's looks (instruments within a
   phase), feeding a Kish design effect 1 + (n̄−1)ρ̂. ρ̂ < 0 is floored at 0
   (deff 1) and the floor is REPORTED, because a negative ICC estimate from a
   few clusters is noise and a deff below 1 would manufacture evidence.

DETERMINISM
===========
Pure functions of their inputs; no clock, no randomness.
"""

from __future__ import annotations

import math
from dataclasses import dataclass, field
from typing import Dict, Mapping, Optional, Sequence, Tuple

from adaptive_apex.research.screen_core import FALSE_PASS_LEVEL

#: (d) The ordering weight on the published component, by notch index.
NOTCHES = (1.0, 0.75, 0.5, 0.25, 0.0)
#: (d) Band for a move claiming MORE edge than the prior / LESS. Harvey-Liu's
#: asymmetry; a priori, on record in addendum 495.
BAND_MORE, BAND_LESS = 0.5, 0.3
#: (d) Consecutive phase ends a move needs.
CONSECUTIVE = 2
#: (d) Effective looks in the window below which the prior returns a notch.
THIN_LOOKS = 30
#: (c) The sliding window, in phases.
WINDOW_PHASES = 10
#: (b) Schmidli's vague component: weight 0.1 on Beta(1,1).
VAGUE_WEIGHT = 0.1

#: (f) Strength in looks by evidence grade: 30 for A-grade net-of-cost on the
#: estate's own universe type, 10 for gross-only or wrong-universe.
STRENGTH_NET_A, STRENGTH_GROSS = 30.0, 10.0

AGAINST, ZERO, INVERTED, SUPPORTS, SILENT = (
    "AGAINST", "ZERO", "INVERTED", "SUPPORTS", "SILENT")


class PriorMisuse(Exception):
    """The prior was asked for something the rule does not define."""


@dataclass(frozen=True)
class PublishedPrior:
    """One (asset class, shape) prior, with its direction and source."""

    asset_class: str
    shape: str
    direction: str
    strength: float           # pseudo-looks n0; 0 means vague
    source: str
    note: str = ""
    #: A pass rate MEASURED from data, with `measured_basis` naming the data —
    #: the route by which a SUPPORTS cell stops being vague (the screen's power
    #: at the published effect). Never set without its basis.
    measured_p0: Optional[float] = None
    measured_basis: str = ""

    def __post_init__(self):
        if self.measured_p0 is not None:
            if not 0.0 < self.measured_p0 < 1.0:
                raise PriorMisuse(f"measured p0 {self.measured_p0} is not a rate in (0, 1)")
            if not self.measured_basis.strip():
                raise PriorMisuse("a measured p0 without the data it was measured on "
                                  "is a number nobody can check (R1)")

    @property
    def informative(self) -> bool:
        return self.p0 is not None and self.strength > 0

    @property
    def p0(self) -> Optional[float]:
        """The prior pass rate, or None where it is a NAMED gap."""
        if self.measured_p0 is not None:
            return self.measured_p0
        if self.direction in (AGAINST, ZERO, INVERTED):
            return FALSE_PASS_LEVEL
        return None


_SRC_CRYPTO = ("addendum 495 (f): the crypto universe paper (unrefereed 2019 WP, no "
               "costs) — directions only")
_SRC_FX = "addendum 495 (f): Menkhoff et al. on developed-currency momentum — directions only"

#: (f) as ruled. Keys (asset_class, shape). Absent keys are SILENT.
PUBLISHED_PRIORS: Dict[Tuple[str, str], PublishedPrior] = {
    ("crypto", "trend"): PublishedPrior(
        "crypto", "trend", AGAINST, STRENGTH_GROSS, _SRC_CRYPTO,
        "trend >= 8 weeks AGAINST; gross-only source, so 10 looks"),
    ("crypto", "inverse_volatility"): PublishedPrior(
        "crypto", "inverse_volatility", AGAINST, STRENGTH_GROSS, _SRC_CRYPTO,
        "low-vol AGAINST. The same paper's market PREMIUM SUPPORTS; the premium "
        "is a hold, not an inverse-vol tilt, and is not mapped to this shape"),
    ("crypto", "cross_sectional"): PublishedPrior(
        "crypto", "cross_sectional", SUPPORTS, 0.0, _SRC_CRYPTO,
        "1-4 week momentum SUPPORTS only at hundreds of names WITH a short leg; "
        "the mandate has no short leg, so the support does not transfer — vague"),
    ("forex", "trend"): PublishedPrior(
        "forex", "trend", SUPPORTS, 0.0, _SRC_FX,
        "per-instrument trend SUPPORTS gross (10 looks ruled) — pass rate needs "
        "the screen's power at the published effect: UNMEASURED, so vague"),
    ("forex", "ma_cross"): PublishedPrior(
        "forex", "ma_cross", SUPPORTS, 0.0, _SRC_FX,
        "MA-cross SUPPORTS gross (10 looks ruled) — power UNMEASURED, so vague"),
    ("forex", "cross_sectional"): PublishedPrior(
        "forex", "cross_sectional", ZERO, STRENGTH_GROSS, _SRC_FX,
        "cross-sectional momentum ZERO at our breadth and cost (0.79%, t 0.44; "
        "-0.73% after 1992)"),
    ("forex", "inverse_volatility"): PublishedPrior(
        "forex", "inverse_volatility", INVERTED, STRENGTH_GROSS, _SRC_FX,
        "low-vol INVERTED (momentum 8.09% high-IVOL vs 3.97% low)"),
}


def published_prior(asset_class: str, shape: str) -> PublishedPrior:
    """The ruled prior for a cell, SILENT where the papers say nothing."""
    return PUBLISHED_PRIORS.get(
        (asset_class, shape),
        PublishedPrior(asset_class, shape, SILENT, 0.0,
                       "addendum 495 (f): Beta(1,1) where the paper is silent"))


# --------------------------------------------------------------------------
# (b) The robust mixture and its Morita effective sample size.
# --------------------------------------------------------------------------

def _betaln(a: float, b: float) -> float:
    return math.lgamma(a) + math.lgamma(b) - math.lgamma(a + b)


def mixture_posterior(k: float, n: float, p0: float, n0: float,
                      *, eps: float = VAGUE_WEIGHT) -> Tuple[float, float]:
    """Schmidli et al. 2014 robust mixture, Bernoulli looks: (mean, w_inf).

    Prior (1−eps)·Beta(n0·p0, n0·(1−p0)) + eps·Beta(1,1); k passes in n looks.
    Returns the posterior mean and the posterior weight on the informative
    component. Ported from `mc_prior_ratchet.mix_weight` (same formula).
    """
    if not (0.0 < p0 < 1.0) or n0 <= 0:
        raise PriorMisuse("an informative component needs 0 < p0 < 1 and n0 > 0")
    a1, b1 = n0 * p0, n0 * (1 - p0)
    l_inf = _betaln(a1 + k, b1 + n - k) - _betaln(a1, b1)
    l_vag = _betaln(1 + k, 1 + n - k) - _betaln(1, 1)
    top = math.log(1 - eps) + l_inf
    bot = math.log(eps) + l_vag
    mx = max(top, bot)
    w = math.exp(top - mx) / (math.exp(top - mx) + math.exp(bot - mx))
    mean = w * (a1 + k) / (a1 + b1 + n) + (1 - w) * (1 + k) / (2 + n)
    return mean, w


def morita_ess(p0: float, n0: float, *, eps: float = VAGUE_WEIGHT,
               h: float = 1e-4) -> float:
    """The mixture prior's effective sample size, Morita-Thall-Müller style.

    ESS = −(d²/dθ²) log π(θ) at the prior mean, divided by one Bernoulli
    look's Fisher information 1 / (θ(1−θ)). This is the curvature-matching
    definition (Morita, Thall & Müller 2008, Biometrics) evaluated at the
    prior mean without the ε-baseline correction — an approximation, stated.
    For a single Beta(a, b) it returns ≈ a + b − 2 + (curvature terms), so it
    is NOT asserted equal to n0: that is 495 (b)'s point.
    """
    a1, b1 = n0 * p0, n0 * (1 - p0)

    def logpi(t):
        li = math.log(1 - eps) + (a1 - 1) * math.log(t) + (b1 - 1) * math.log(1 - t) - _betaln(a1, b1)
        lv = math.log(eps)
        mx = max(li, lv)
        return mx + math.log(math.exp(li - mx) + math.exp(lv - mx))

    mean = (1 - eps) * p0 + eps * 0.5
    t = min(max(mean, 2 * h), 1 - 2 * h)
    d2 = (logpi(t + h) - 2 * logpi(t) + logpi(t - h)) / (h * h)
    return max(0.0, -d2 * t * (1 - t))


# --------------------------------------------------------------------------
# (e) Pooling within asset class — Morris 1983, unequal variances.
# --------------------------------------------------------------------------

def kish_deff(cluster_sizes: Sequence[int], rho: float) -> Tuple[float, bool]:
    """1 + (n̄ − 1)·ρ, with ρ̂ < 0 FLOORED at 0 and the floor reported."""
    if not cluster_sizes:
        return 1.0, False
    floored = rho < 0
    r = max(0.0, rho)
    nbar = sum(cluster_sizes) / len(cluster_sizes)
    return 1.0 + (nbar - 1.0) * r, floored


def pool_within_class(rates: Mapping[str, Tuple[float, float]]) -> Dict[str, float]:
    """Morris (1983) EB shrinkage of each cell's rate toward its class mean.

    `rates` maps cell -> (k, n_eff) for cells of ONE asset class. Each cell's
    sampling variance V_i = p̄(1−p̄)/n_i (unequal n, never James-Stein's one
    common shrinkage); the between-cell variance A is the method-of-moments
    excess, floored at 0. B_i = V_i / (V_i + A); estimate = B_i·mean + (1−B_i)·rate.
    Refuses mixing classes by construction: the caller passes one class.
    """
    cells = {c: (k, n) for c, (k, n) in rates.items() if n > 0}
    if not cells:
        return {}
    tot_k = sum(k for k, _ in cells.values())
    tot_n = sum(n for _, n in cells.values())
    pbar = tot_k / tot_n
    pv = max(pbar * (1 - pbar), 1e-6)
    r = {c: k / n for c, (k, n) in cells.items()}
    v = {c: pv / n for c, (_, n) in cells.items()}
    m = len(cells)
    if m < 3:
        a_hat = 0.0
    else:
        a_hat = max(0.0, sum((r[c] - pbar) ** 2 - v[c] for c in cells) / (m - 1))
    out = {}
    for c in cells:
        b = v[c] / (v[c] + a_hat) if (v[c] + a_hat) > 0 else 1.0
        out[c] = b * pbar + (1 - b) * r[c]
    return out


# --------------------------------------------------------------------------
# (a), (c), (d) The ratchet over the ten-phase window.
# --------------------------------------------------------------------------

@dataclass(frozen=True)
class PhaseEvidence:
    """One phase's looks for one (asset class, shape) cell."""

    phase: str
    passes: int
    looks: int
    #: (a) Was the screen measured against planted nulls THIS phase and held?
    calibrated: bool
    deff: float = 1.0


@dataclass
class RatchetState:
    """The cell's position on the notch ladder and its streak counters."""

    notch: int = 0
    below: int = 0
    above: int = 0
    moves: int = 0
    history: list = field(default_factory=list)

    @property
    def weight(self) -> float:
        return NOTCHES[self.notch]


@dataclass(frozen=True)
class CellReading:
    """What the rule says about one cell after a phase end."""

    asset_class: str
    shape: str
    phase: str
    p0: Optional[float]
    direction: str
    window_looks_eff: float
    window_passes_eff: float
    data_mean: Optional[float]
    z: Optional[float]
    weight_on_published: float
    estimate: Optional[float]
    mixture_weight: Optional[float]
    morita_ess: Optional[float]
    reason: str


def step_phase(state: RatchetState, window: Sequence[PhaseEvidence], *,
               prior: PublishedPrior, phase_calibrated: bool) -> CellReading:
    """Advance one cell's ratchet at a phase end and read its estimate.

    `window` is the cell's last WINDOW_PHASES phases INCLUDING this one;
    quarantined (uncalibrated) phases are dropped from it, never weighed.
    """
    if len(window) > WINDOW_PHASES:
        raise PriorMisuse(f"window of {len(window)} phases exceeds the ruled {WINDOW_PHASES}")
    used = [e for e in window if e.calibrated]
    kc = sum(e.passes / max(e.deff, 1.0) for e in used)
    nc = sum(e.looks / max(e.deff, 1.0) for e in used)
    phase = window[-1].phase if window else ""
    p0 = prior.p0

    if p0 is None or not prior.informative:
        reason = (f"{prior.direction}: no informative published component "
                  f"({prior.note or prior.source}); the estimate is the data's own")
        dm = (1 + kc) / (2 + nc) if nc > 0 else None
        state.history.append((phase, state.notch, reason))
        return CellReading(prior.asset_class, prior.shape, phase, p0,
                           prior.direction, nc, kc, dm, None, 0.0, dm, None,
                           None, reason)

    data_mean = (1 + kc) / (2 + nc)
    var_own = max(data_mean * (1 - data_mean), 0.01) / max(nc, 1.0)
    z = abs(data_mean - p0) / math.sqrt(var_own)
    i = state.notch
    band = BAND_MORE if data_mean > p0 else BAND_LESS
    down_ok = i < len(NOTCHES) - 1 and z > (i + 1) + band
    up_ok = i > 0 and z < i - band
    state.below = state.below + 1 if down_ok else 0
    state.above = state.above + 1 if up_ok else 0
    new, reason = i, "held"
    if not phase_calibrated:
        new, reason = 0, "calibration FAILED this phase: full prior at once, phase quarantined"
    elif nc < THIN_LOOKS and i > 0:
        new, reason = i - 1, f"thin window ({nc:.1f} effective looks < {THIN_LOOKS}): up one notch"
    elif state.below >= CONSECUTIVE and i < len(NOTCHES) - 1:
        new, reason = i + 1, f"z {z:.2f} > {i + 1}+{band} at {CONSECUTIVE} phase ends: down one notch"
    elif state.above >= CONSECUTIVE and i > 0:
        new, reason = i - 1, f"z {z:.2f} < {i}-{band} at {CONSECUTIVE} phase ends: up one notch"
    if new != i:
        state.moves += 1
        state.below = state.above = 0
    state.notch = new
    w = NOTCHES[new]
    mean_mix, w_mix = mixture_posterior(kc, nc, p0, prior.strength)
    state.history.append((phase, new, reason))
    return CellReading(prior.asset_class, prior.shape, phase, p0,
                       prior.direction, nc, kc, data_mean, z, w,
                       w * p0 + (1 - w) * data_mean, w_mix,
                       morita_ess(p0, prior.strength), reason)
