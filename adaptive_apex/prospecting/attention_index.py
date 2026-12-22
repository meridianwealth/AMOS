"""The attention index — expected objective gain per unit cost of the NEXT
level of attention, per patch. Grade E until the return router measures it.

**THE GAP, NAMED BEFORE THE BUILD (R3).** Stage 1 ranks the targeting table
by raw volatility, and its every rank_basis says so. Nothing turns evidence
(finds, spend, screening yield, extractability) into the per-patch index the
allocator needs. What the system does in its absence: attention goes to
whatever moved most, which is neither extractable nor cost-aware.

DESIGN CHOICE, TRACED: SW-UCB, NOT THOMPSON SAMPLING
=====================================================
P-R17 allows either. Sliding-window UCB is chosen because it is
DETERMINISTIC: the standing rule forbids unseeded randomness, and a seeded
Thompson sample would still make two same-input recomputes differ by seed
history — an index a reader cannot re-derive from the ledger row. SW-UCB
matches the non-stationary regret lower bound up to a log factor when tuned
to the number of breakpoints (Garivier–Moulines 2011, grade A — P-R14's own
basis), so determinism costs nothing the spec measures. A true Whittle index
is NOT claimed: it needs indexability and a dynamics model, and restless
bandits are PSPACE-hard in general (Papadimitriou–Tsitsiklis 1999, grade A)
— claiming it unmeasured would be grade inflation (P-R17, verbatim).

THE INDEX, TERM BY TERM (every constant carries R1)
====================================================
    index = shrunk_yield_per_cost x extractability x (1 - crowding)^1
            x depletion + exploration_bonus

* **shrunk_yield_per_cost** — discounted find-yield per unit spend inside
  the sliding window, hierarchically shrunk toward the fabric-wide mean by
  precision weight n/(n+K) (P-R15: winner's-curse control across thousands
  of patches, Bailey max-Sharpe logic, grade A). K chosen a priori below.
* **extractability** — four multiplicative factors in [0,1]: long-leg share
  (P-R22, grade A, Stambaugh–Yu–Yuan; Sharia anchorage makes it permanent),
  life remaining after pipeline latency (P-R23, MVT includes travel time,
  grade A), marginal diversification = 1 - downside correlation to the book
  (P-R26, the slot score's own D), capacity vs envelope (P-R27). Neutral
  1.0 priors where unmeasured, DECLARED grade E — neutral, not zero,
  because the terms exist to penalise documented cases, and a zero prior
  would erase the patch on no evidence at all.
* **(1 - crowding)^1** — exponent FIXED at 1 per the P-R13 clarification
  (Hussain, 2026-09-01): a prior declared before data is pre-registration;
  the return router learns the exponent from stage 4. Unmeasured crowding
  is 0.0 with the gap declared by the caller, never a silent default.
* **depletion** — 1/(1 + trials_in_cluster/DEPLETION_SCALE): diminishing
  returns per trial already spent in the patch's cluster (P-R24, foraging
  analogue; designed-in leaving rather than oscillation against our own
  deflation accounting). Scale a priori.
* **exploration_bonus** — c * sqrt(ln(window_looks)/patch_looks), CAPPED
  (P-R15: "the exploration bonus is explicit and bounded"). UCB1 form,
  grade A (Auer–Cesa-Bianchi–Fischer 2002).

FORGETTING (P-R14): gamma and tau are DERIVED from measured rotation
frequency by the Garivier–Moulines formulas, implemented here verbatim from
the spec. With no rotation measured yet (empty ledger), discounting is
deferred — gamma=1, full window — because inventing breakpoints would be a
number with no basis.

MVT LEAVING (P-R3, grade A: Charnov 1976, validated under Bayesian
updating): attention leaves a patch when its marginal find-rate per unit
budget falls to the fabric-wide average — sunk cost never enters.

HYSTERESIS (P-R24): a level move needs the index to clear the cost step by
a margin both ways, so the deflation hurdle rising cannot flip a patch in
and out each tick. Margin a priori.

DETERMINISM: pure functions of supplied evidence. No clock, no randomness.
"""

from __future__ import annotations

import math
from dataclasses import dataclass
from typing import Mapping, Optional, Sequence

#: Shrinkage strength K in n/(n+K) — a priori: a patch needs ~8 looks
#: before its own evidence outweighs the pool. Grade E until measured.
SHRINKAGE_K = 8.0

#: Exploration bonus scale and cap — a priori, bounded per P-R15.
EXPLORATION_C = 0.5
EXPLORATION_CAP = 1.0

#: Depletion scale: trials in-cluster at which marginal yield halves.
#: A priori (P-R24, foraging analogue); grade E until measured.
DEPLETION_SCALE = 24.0

#: Hysteresis margin on level moves — a priori 15% both ways (P-R24).
HYSTERESIS = 0.15

#: The crowding exponent — FIXED at 1 by the P-R13 clarification
#: (Hussain 2026-09-01). Not a tunable; the router learns it from stage 4.
CROWDING_EXPONENT = 1


class AttentionIndexMisuse(Exception):
    pass


#: F321 / CL-1402: what each unmeasured extractability prior COSTS, said where
#: the prior is applied — a declared gap explains the absence of a measurement,
#: never the value 1.0 (R4 clause (c)).
_PRIOR_CONSEQUENCE = {
    "long_leg_share": (": C-O8 UNENFORCED for this patch — a short-leg-only "
                       "effect would score in full"),
    "life_remaining": (": C-O9 unenforced — edge life after pipeline latency "
                       "is not discounted"),
    "diversification": (": C-O10 unenforced — downside correlation to the "
                        "book is not penalised"),
}


def derived_discount(*, breakpoints: Optional[int], horizon: int
                     ) -> Mapping[str, float]:
    """Garivier–Moulines (P-R14, spec formulas verbatim):
    gamma = 1 - sqrt(B/T)/4 ; tau = 2*sqrt(T*ln(T)/B).
    With breakpoints unmeasured (None or 0), forgetting is DEFERRED:
    gamma=1, window=T — inventing breakpoints would be a basis-free number."""
    if horizon <= 1:
        raise AttentionIndexMisuse(f"horizon {horizon} too short to derive from")
    if not breakpoints:
        return {"gamma": 1.0, "window": float(horizon),
                "basis": "no rotation measured yet; discount deferred (R1)"}
    gamma = 1.0 - math.sqrt(breakpoints / horizon) / 4.0
    tau = 2.0 * math.sqrt(horizon * math.log(horizon) / breakpoints)
    return {"gamma": gamma, "window": tau,
            "basis": "Garivier-Moulines from measured breakpoints (grade A)"}


@dataclass(frozen=True)
class PatchEvidence:
    """What the ledger says about one patch, folded by the caller."""
    patch_id: str
    looks: int                #: looks inside the window
    finds: float              #: discounted find-yield inside the window
    spend: float              #: discounted cost inside the window (all types, normalised)
    trials_in_cluster: int    #: KC4-counted trials spent in this patch's cluster
    #: Extractability factors, each in [0,1]; None = unmeasured, neutral 1.0
    #: prior applied and DECLARED in the result basis (grade E).
    long_leg_share: Optional[float] = None
    life_remaining: Optional[float] = None
    diversification: Optional[float] = None
    capacity: Optional[float] = None
    #: Crowding score in [0,1]; None = unmeasured (0.0, gap declared).
    crowding: Optional[float] = None
    #: F183 / CL-718: judged passes and the recut attempts they came from,
    #: for the shadow challenge's comparator d (focus_allocator). None =
    #: UNMEASURED. NOTHING IN THIS INDEX READS THEM: the index's own terms
    #: are CL-729's (F208), unruled, and are not changed here.
    passes: Optional[int] = None
    pass_attempts: Optional[int] = None
    #: F321 / CL-1433: per extractability factor, the producer's own basis
    #: as ``((name, text), ...)``, written into the index basis beside that
    #: factor whether it was measured or stayed on its prior (R1: a measured
    #: factor names what it rests on; a prior names what is missing).
    factor_basis: tuple = ()


@dataclass(frozen=True)
class IndexValue:
    patch_id: str
    value: float
    #: R1 — every applied prior and measured term, named.
    basis: str


def _factor(x: Optional[float], name: str, gaps: list) -> float:
    if x is None:
        gaps.append(f"{name}=1.0 neutral prior (unmeasured, grade E)"
                    + _PRIOR_CONSEQUENCE.get(name, ""))
        return 1.0
    if not (0.0 <= x <= 1.0):
        raise AttentionIndexMisuse(f"{name}={x} outside [0,1]")
    return x


def attention_index(evidence: PatchEvidence, *,
                    pool_yield_per_cost: float,
                    window_looks: int,
                    depletion_scale: Optional[float] = None,
                    depletion_basis: Optional[str] = None) -> IndexValue:
    """The per-patch index. `pool_yield_per_cost` is the fabric-wide mean
    the shrinkage pulls toward; `window_looks` the total looks in the
    sliding window (exploration denominator).

    `depletion_scale` (F208 / CL-729, PROVISIONAL): None reads the module's
    DEPLETION_SCALE (24, a priori) at call time, as every caller did before;
    a caller that passes a scale passes its basis too, and the basis is
    written into the index's own basis (R1)."""
    if evidence.looks < 0 or evidence.spend < 0:
        raise AttentionIndexMisuse(f"{evidence.patch_id}: negative evidence")
    gaps: list = []

    own = (evidence.finds / evidence.spend) if evidence.spend > 0 else 0.0
    w = evidence.looks / (evidence.looks + SHRINKAGE_K)
    shrunk = w * own + (1 - w) * pool_yield_per_cost

    extract = 1.0
    for name in ("long_leg_share", "life_remaining", "diversification",
                 "capacity"):
        extract *= _factor(getattr(evidence, name), name, gaps)
    for name, text in evidence.factor_basis:
        gaps.append(f"{name}: {text}")

    crowding = evidence.crowding
    if crowding is None:
        gaps.append("crowding=0.0 (unmeasured — no penalty claimable, "
                    "gap declared)")
        crowding = 0.0
    if not (0.0 <= crowding < 1.0):
        raise AttentionIndexMisuse(
            f"{evidence.patch_id}: crowding {crowding} outside [0,1)")

    if depletion_scale is None:
        scale, scale_basis = DEPLETION_SCALE, "a priori"
    else:
        if depletion_scale <= 0:
            raise AttentionIndexMisuse(f"depletion_scale {depletion_scale} must be positive")
        if not depletion_basis:
            raise AttentionIndexMisuse("a passed depletion_scale needs its basis (R1)")
        scale, scale_basis = depletion_scale, depletion_basis
    depletion = 1.0 / (1.0 + evidence.trials_in_cluster / scale)

    if evidence.looks > 0 and window_looks > 1:
        bonus = min(EXPLORATION_CAP,
                    EXPLORATION_C * math.sqrt(
                        math.log(window_looks) / evidence.looks))
    else:
        bonus = EXPLORATION_CAP  # an unlooked patch gets the full bonus
        gaps.append("unlooked patch: full exploration bonus")

    # F321 / CL-1402, C-O8 (RULED, Hussain 2026-12-10, Q10): "an effect that
    # rests on the short leg alone scores EXACTLY ZERO" — the exploration bonus
    # included, which the sum below would otherwise add back. Only a MEASURED
    # zero does this; an unmeasured share is None and never reaches here as 0.
    if evidence.long_leg_share == 0.0:
        return IndexValue(
            patch_id=evidence.patch_id, value=0.0,
            basis=("EXACTLY 0: long_leg_share 0.0 measured — the patch's "
                   "effects rest on the short leg alone (C-O8, ruled Q10, a "
                   "hard Sharia rule); exploration bonus not added"
                   + ("; " + "; ".join(gaps) if gaps else "")))
    value = (shrunk * extract * (1.0 - crowding) ** CROWDING_EXPONENT
             * depletion + bonus)
    basis = (f"shrunk yield {shrunk:.4f} (w={w:.2f} toward pool "
             f"{pool_yield_per_cost:.4f}, K={SHRINKAGE_K} a priori) x "
             f"extractability {extract:.3f} x (1-crowding {crowding:.2f})^"
             f"{CROWDING_EXPONENT} (P-R13 clarification) x depletion "
             f"{depletion:.3f} (scale {scale} {scale_basis}) + "
             f"exploration {bonus:.3f} (c={EXPLORATION_C}, cap "
             f"{EXPLORATION_CAP}); SW-UCB form with NO window (forgetting "
             "deferred, gamma 1: the calibrated detector's gamma is recorded "
             "in learner_report.json and fed to nothing, R-CL1408-1 "
             "PROVISIONAL), grade E until routed"
             + ("; " + "; ".join(gaps) if gaps else ""))
    return IndexValue(patch_id=evidence.patch_id, value=value, basis=basis)


def mvt_should_leave(*, patch_marginal_yield_per_cost: float,
                     fabric_average_yield_per_cost: float) -> bool:
    """Charnov's marginal value theorem (P-R3, grade A): leave when the
    patch's marginal rate falls TO the fabric-wide average. Sunk cost is
    not a parameter, by construction."""
    return patch_marginal_yield_per_cost <= fabric_average_yield_per_cost


def level_move(*, index_value: float, cost_step: float,
               current_level: int, step_into: Optional[float] = None) -> int:
    """One level per tick, with hysteresis (P-R24). Returns the new level.
    Climb only if the index clears the cost step by the margin; descend
    only if it falls below the step by the same margin; else hold.

    `step_into` (F327 / CL-1407, R-CL1407-1 PROVISIONAL): the step that
    ADMITTED the current level, which descent is judged against (two
    triggers, entry and exit). None keeps the shipped rule exactly: one step
    for both. Judged against the next level's step, the shipped rule
    reversed 1,887 of 1,939 replayed moves (research/R-CL1407-1, step 1)."""
    if cost_step <= 0:
        raise AttentionIndexMisuse(f"cost_step {cost_step} must be positive")
    down = cost_step if step_into is None else step_into
    if down <= 0:
        raise AttentionIndexMisuse(f"step_into {down} must be positive")
    if index_value > cost_step * (1.0 + HYSTERESIS):
        return current_level + 1
    if index_value < down * (1.0 - HYSTERESIS) and current_level > 0:
        return current_level - 1
    return current_level
