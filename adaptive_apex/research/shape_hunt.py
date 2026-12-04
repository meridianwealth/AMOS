"""The HUNT, by shape — one phase planned, run and closed.

**THE GAP, NAMED BEFORE THE BUILD (R3).** CL-77: *"The estate has no HUNT:
edge is found by a fixed sweep that tries every family on every instrument,
and the hunt itself — which SHAPE to look for, where, with what budget, from
what prior, learning what from each look — exists nowhere."* What runs instead
is `scripts/loop_background.py`'s sweep: every (instrument, effect) cell, a
bare mean comparison (CL-22), no per-shape cost gate, no logged p-value, no
phase-end control, and — until CL-113 — a verdict shared across rules.

THE RULINGS THIS MODULE OBEYS (both given 2026-10-07; read before changing)
==========================================================================
* **Budget (CL-77 (a), note under addendum 481):** *"FULL COVERAGE per phase —
  every shape on every instrument that passes the cost gate — rather than a
  fixed count, with every look's p-value logged and BHY over the vector at
  phase end."* — **"yes"**. So the planner has NO budget parameter: m is
  whatever the cost gate admits. Its reversal condition is the ruling's own:
  *"full coverage costs more trials than BHY carries at useful power"* — and
  `PhasePlan.reversal_reading` computes exactly that, every phase.
* **Prior (CL-77 (b), note under addendum 495):** 486 as amended by 495, (a)–(f)
  — `shape_prior`. Under full coverage the prior allocates no looks; it
  ORDERS them and is the learner's state, and every reading is recorded.

ONE LOOK
=========
A look is one RULE's screen of one SHAPE on one instrument-and-bar-size,
registered before it reads (`edge_screen.open_screen`, id carrying the rule
since CL-113) and computed by `screen_core.run_screen`. The budget, prior and
cost gate are per SHAPE (CL-77's rule); the measurement is per RULE, because
two rules of one shape are two position series (CL-113's rule). Every look is
counted in m.

WHAT THIS MODULE DOES THAT NO CHECK REQUIRES
=============================================
**It sizes each phase's calibration to its own m.** BHY's bar for a lone
discovery among m looks is q / (m·c(m)); a calibrated p cannot fall below
1/(draws+1). At screen_core's default 999 draws the floor sits ABOVE the BHY
bar from m ≈ 30, so a phase of the estate's size could discover nothing
however strong an edge was — the ruled control would be silently empty. The
planner raises the draws to `look_ledger.draws_needed(m)`, which keeps every
p-value EXACT (Phipson & Smyth 2010: "(b + 1)/(m + 1)", the estimator whose
"amount of positive bias [is] just enough"), rather than extrapolating a tail
(Knijnenburg et al. 2009) — which Phipson & Smyth warn is dangerous exactly
here: *"the family-wise error rate depends on the relative accuracy of the
p-values, rather than on additive errors."* Where the compute cannot carry
the draws, the plan says so (`compute_bound`), it does not cut the draws.

WHAT IT DOES NOT DO, stated
============================
It does not rank instruments by past passes (that is the coin), and it does
not read regime (the spec: regime is not an input to the screen). It does not
WIRE itself into the live loop — that changes what spawns and is its own act
with its own before-and-after (row L09's open work, the L01/L02 precedent).

DETERMINISM
===========
Every date is a parameter; every seed is derived from (phase seed, trial id)
by a stable hash, never Python's per-process `hash()`.
"""

from __future__ import annotations

import dataclasses
import hashlib
from dataclasses import dataclass, field
from typing import Callable, Dict, Iterable, List, Mapping, Optional, Sequence, Tuple

from adaptive_apex.research import look_ledger as LL
from adaptive_apex.research import screen_core as SC
from adaptive_apex.research.edge_screen import ScreenRecord, open_screen
from adaptive_apex.research.shape_family_map import SHAPE_TO_FAMILY, SpecSilent
from adaptive_apex.research.shape_prior import published_prior

#: Above this many calibration draws per look the plan is COMPUTE-BOUND and
#: says so. R1 — BASIS: **chosen a priori** — 200,000 resamples of a ~3,000-bar
#: dev frame is ~6·10⁸ element operations per look, minutes not hours; above
#: it a phase of hundreds of looks stops being a nightly job. A different cap
#: changes what the plan REPORTS, never the draws it runs.
MAX_DRAWS_PER_LOOK = 200_000

LOOK = "LOOK"
REFUSED_NO_BREAK_EVEN = "REFUSED: no measured break-even for this shape"
REFUSED_OVER_BREAK_EVEN = "REFUSED: cost over the shape's break-even"
REFUSED_NO_SCHEDULE = "REFUSED: no cost schedule registered"
REFUSED_NO_STATISTIC = "REFUSED: SPEC SILENT, no statistic declared for this shape"


class HuntMisuse(Exception):
    """The hunt was asked to plan or close something it must not."""


@dataclass(frozen=True)
class HuntCell:
    """One instrument at one bar size, and the rules it carries per shape."""

    instrument_id: str
    venue_id: str
    account_class: str
    bar_size: str
    asset_class: str
    #: shape -> the rules (sweep effect names) of that shape on this cell.
    rules_by_shape: Mapping[str, Tuple[str, ...]]
    share_price: Optional[float] = None

    @property
    def label(self) -> str:
        return f"{self.instrument_id} {self.bar_size}"


@dataclass(frozen=True)
class PlannedLook:
    cell: HuntCell
    shape: str
    rule: str
    cost: SC.CostVerdict


@dataclass(frozen=True)
class Refusal:
    cell: HuntCell
    shape: str
    reason: str
    detail: str


@dataclass(frozen=True)
class PhasePlan:
    phase: str
    as_of: str
    size_usd: float
    looks: Tuple[PlannedLook, ...]
    refusals: Tuple[Refusal, ...]
    draws: int
    compute_bound: bool
    priors: Tuple = field(default_factory=tuple)
    #: R-CL77-1 O2c (PROVISIONAL): the draws a look's continuation may run
    #: before phase end, `look_ledger.continuation_cap` of the forecast m.
    #: 0 when the phase has no looks. Read only by `run_phase(continuation=True)`.
    cap: int = 0
    forecast_m: int = 0

    @property
    def m(self) -> int:
        return len(self.looks)

    def refusal_counts(self) -> Dict[str, int]:
        out: Dict[str, int] = {}
        for r in self.refusals:
            out[r.reason] = out.get(r.reason, 0) + 1
        return out

    def reversal_reading(self, *, q: float = LL.PHASE_FDR_LEVEL) -> dict:
        """CL-77 (a)'s own reversal condition, measured for this phase."""
        if self.m == 0:
            return {"m": 0, "verdict": "NO LOOKS: the cost gate admitted nothing; "
                                       "full coverage of an empty set is not a hunt"}
        bar = LL.bhy_power_floor(self.m, q=q)
        return {
            "m": self.m, "lone_discovery_p_bar": bar,
            "draws": self.draws, "p_floor": 1.0 / (self.draws + 1),
            "reachable": LL.calibration_can_reach(self.m, self.draws, q=q),
            "compute_bound": self.compute_bound,
            "continuation_cap": self.cap,
            "continuation_reaches": (LL.calibration_can_reach(self.m, self.cap, q=q)
                                     if self.cap else False),
            "verdict": ("BHY can discover a lone edge at these draws"
                        if LL.calibration_can_reach(self.m, self.draws, q=q)
                        else "BHY CANNOT discover a lone edge: the reversal "
                             "condition holds — full coverage costs more than "
                             "BHY carries at these draws")}

    def summary(self) -> str:
        rc = "; ".join(f"{k.split(':', 1)[1].strip()} {v}"
                       for k, v in sorted(self.refusal_counts().items()))
        rv = self.reversal_reading()
        return (f"phase {self.phase} ({self.as_of}, clip ${self.size_usd:,.0f}): "
                f"{self.m} looks; refused — {rc or 'none'}; draws/look "
                f"{self.draws}{' (COMPUTE-BOUND)' if self.compute_bound else ''}; "
                f"{rv['verdict']}")


def plan_phase(cells: Iterable[HuntCell], *, registry, as_of, size_usd: float,
               phase: str, q: float = LL.PHASE_FDR_LEVEL,
               min_draws: int = SC.CALIBRATION_DRAWS,
               last_phase_m: int = 0,
               pro_rata_m: Optional[int] = None) -> PhasePlan:
    """Full coverage: every rule of every shape on every cell its cost gate admits.

    `last_phase_m` and `pro_rata_m` size the continuation cap (R-CL77-1 O2c):
    the cap is `continuation_cap(last_phase_m, pro_rata_m)`, with `pro_rata_m`
    defaulting to this plan's own m. A plan of PART of a phase passes the
    phase's pro-rata m; a look capped short is topped up at `close_phase`.

    `size_usd` is REQUIRED and has no default: the gate's verdict moves with
    the clip (measured 2026-10-07: the fx crosses fail at $1,000 and pass at
    $10,000), so a defaulted size would be a cost decision nobody made.
    """
    if not size_usd or size_usd <= 0:
        raise HuntMisuse("size_usd is required — the cost gate's verdict depends on it")
    looks: List[PlannedLook] = []
    refusals: List[Refusal] = []
    for cell in sorted(cells, key=lambda c: (c.asset_class, c.label)):
        for shape in sorted(cell.rules_by_shape):
            rules = tuple(cell.rules_by_shape[shape])
            if shape not in SHAPE_TO_FAMILY:
                raise HuntMisuse(f"{cell.label}: shape {shape!r} is outside the map")
            try:
                SC.statistic_for(shape)
            except SpecSilent as exc:
                refusals.append(Refusal(cell, shape, REFUSED_NO_STATISTIC, str(exc)[:160]))
                continue
            try:
                verdict = SC.cost_gate(
                    registry, shape=shape, instrument_id=cell.instrument_id,
                    venue_id=cell.venue_id, account_class=cell.account_class,
                    size_usd=size_usd, as_of=as_of, share_price=cell.share_price)
            except SC.CostGateRefused as exc:
                if exc.absent and shape not in SC.SHAPE_BREAK_EVEN_BPS:
                    reason = REFUSED_NO_BREAK_EVEN
                elif exc.absent:
                    reason = REFUSED_NO_SCHEDULE
                else:
                    reason = REFUSED_OVER_BREAK_EVEN
                refusals.append(Refusal(cell, shape, reason, exc.reason or str(exc)[:160]))
                continue
            for rule in rules:
                looks.append(PlannedLook(cell, shape, rule, verdict))
    m = len(looks)
    needed = LL.draws_needed(m, q=q) if m else 0
    draws = max(min_draws, needed)
    compute_bound = draws > MAX_DRAWS_PER_LOOK
    forecast_m = max(int(last_phase_m or 0), int(m if pro_rata_m is None else pro_rata_m))
    cap = (max(min_draws, LL.continuation_cap(last_phase_m, forecast_m, q=q))
           if forecast_m else 0)
    priors = tuple(sorted({(lk.cell.asset_class, lk.shape) for lk in looks}))
    return PhasePlan(phase=phase, as_of=str(as_of), size_usd=float(size_usd),
                     looks=tuple(looks), refusals=tuple(refusals), draws=draws,
                     compute_bound=compute_bound, cap=cap, forecast_m=forecast_m,
                     priors=tuple((ac, sh, published_prior(ac, sh).direction)
                                  for ac, sh in priors))


def look_seed(phase_seed: int, trial_id: str) -> int:
    """A stable per-look seed: (phase seed, trial id) through SHA-256."""
    h = hashlib.sha256(f"{int(phase_seed)}|{trial_id}".encode()).hexdigest()
    return int(h[:15], 16)


@dataclass(frozen=True)
class LookResult:
    trial_id: str
    shape: str
    rule: str
    instrument: str
    p_value: Optional[float]
    summary: str
    refused: Optional[str] = None
    #: R-CL77-1 O2c: the phase-end p and its continuation, when the phase ran
    #: with `continuation=True`. `p_value` stays the 999-draw p the 5% reads.
    phase_p: Optional[float] = None
    phase: Optional[SC.PhaseP] = field(default=None, compare=False)


def run_phase(plan: PhasePlan, *, pool_path, date: str, phase_seed: int,
              frame_for: Callable[[HuntCell, str], SC.DevFrame],
              record_for: Callable[[PlannedLook], ScreenRecord],
              available_marks_for: Callable[[HuntCell], Sequence[str]] = lambda c: (),
              draws: Optional[int] = None,
              continuation: bool = False) -> Tuple[LookResult, ...]:
    """Register, then compute, every planned look. Resolves each trial.

    `continuation=True` (F08 / CL-77, R-CL77-1 O2c, PROVISIONAL): each look
    takes `screen_core.CALIBRATION_DRAWS` draws for its own p, exactly as the
    sweep's screen does, and the SAME stream continues sequentially to
    `plan.cap` for the phase-end p only; `close_phase` tops capped looks up to
    the phase's final m. It does not run fewer draws than the control can use,
    so the compute-bound refusal (which guards the fixed-draws path) does not
    apply to it. The default stays the fixed-draws path until the hunt is wired
    into a loop and R-CL77-1 is ruled.

    `frame_for` and `record_for` are the caller's — the hunt owns no position
    rule and no hypothesis text. A look the core REFUSES (persistence,
    one-sided sample, missing mark) is resolved with the refusal and carries
    no p-value: it was a look, it counts in m, and the phase-end control will
    count it there (`look_ledger`).
    """
    from adaptive_apex.research.trial_registry import resolve

    if continuation:
        if draws is not None:
            raise HuntMisuse(
                "continuation=True fixes the per-look draws at "
                f"{SC.CALIBRATION_DRAWS} (the screen's own p) and continues to "
                "plan.cap; an explicit draws= would mix the two paths")
        if plan.m and plan.cap < SC.CALIBRATION_DRAWS:
            raise HuntMisuse(f"phase {plan.phase}: no continuation cap planned")
    use_draws = SC.CALIBRATION_DRAWS if continuation else int(draws or plan.draws)
    if plan.compute_bound and draws is None and not continuation:
        raise HuntMisuse(
            f"phase {plan.phase} needs {plan.draws} draws per look, above the "
            f"{MAX_DRAWS_PER_LOOK} a priori cap: refused rather than run with "
            "fewer draws than the ruled control can use. Pass draws= explicitly "
            "to run anyway, and the reversal reading will say what that costs.")
    out = []
    for lk in plan.looks:
        rec = record_for(lk)
        if rec.rule != lk.rule or rec.shape != lk.shape:
            raise HuntMisuse(f"record_for returned {rec.shape}/{rec.rule} for "
                             f"planned {lk.shape}/{lk.rule}")
        trial = open_screen(pool_path, rec, date=date)
        try:
            frame = frame_for(lk.cell, lk.rule)
            res = SC.run_screen(instrument=rec.instrument, shape=lk.shape,
                                trial_id=trial.trial_id, frame=frame,
                                seed=look_seed(phase_seed, trial.trial_id),
                                draws=use_draws, cost=lk.cost,
                                available_marks=available_marks_for(lk.cell),
                                phase_cap=plan.cap if continuation else None)
            summary = res.result_summary()
            out.append(LookResult(trial.trial_id, lk.shape, lk.rule, rec.instrument,
                                  res.p_value, summary,
                                  phase_p=res.phase.p_value if res.phase else None,
                                  phase=res.phase))
        except SC.ScreenRefused as exc:
            summary = f"refused: {type(exc).__name__}: {str(exc)[:200]}"
            out.append(LookResult(trial.trial_id, lk.shape, lk.rule, rec.instrument,
                                  None, summary, refused=type(exc).__name__))
        resolve(pool_path, trial.trial_id, result_summary=summary, date=date)
    return tuple(out)


def close_phase(plan: PhasePlan, results: Sequence[LookResult], *,
                q: float = LL.PHASE_FDR_LEVEL) -> LL.PhaseControl:
    """The ruled phase-end control over EVERY planned look of the phase."""
    if len(results) != plan.m:
        raise HuntMisuse(
            f"phase {plan.phase}: {len(results)} results for {plan.m} planned "
            "looks — a phase closed on a subset hides the looks it dropped")
    # R-CL77-1 O2c: a look that ran a continuation enters BHY at its phase p.
    # One still capped below the final m's draws is TOPPED UP from its own
    # snapshot; one that cannot be (snapshot lost) keeps its capped p, still
    # counts in m, and is named in the control's notes. Never dropped.
    target = max(SC.CALIBRATION_DRAWS, LL.draws_needed(len(results), q=q))
    looks, topped, failed = [], 0, []
    for r in results:
        p = r.p_value
        if r.phase is not None:
            ph = r.phase
            if ph.capped and ph.cap < target:
                try:
                    ph = SC.top_up(ph, to_cap=target)
                    topped += 1
                except SC.ScreenRefused as exc:
                    failed.append(f"{r.trial_id} ({str(exc)[:80]})")
            p = ph.p_value
        elif r.phase_p is not None:
            p = r.phase_p
        looks.append(LL.Look(trial_id=r.trial_id, p_value=p, shape=r.shape,
                             instrument=r.instrument, rule=r.rule))
    ctl = LL.phase_end_control(looks, phase=plan.phase, q=q)
    extra = []
    if topped:
        extra.append(f"{topped} capped looks topped up to {target} draws at phase end")
    if failed:
        extra.append(f"{len(failed)} capped looks could not be topped up and enter at "
                     f"their capped p: {'; '.join(failed[:10])}")
    return dataclasses.replace(ctl, notes=ctl.notes + tuple(extra)) if extra else ctl


def shape_pass_counts(results: Sequence[LookResult], plan: PhasePlan, *,
                      level: float = SC.FALSE_PASS_LEVEL) -> Dict[Tuple[str, str], Tuple[int, int]]:
    """(asset class, shape) -> (passes, looks) for the prior's phase evidence.

    A pass is a look whose own calibrated p cleared `level` — the Bernoulli
    the 495 ratchet was measured on. Refused looks are looks with no pass.
    """
    out: Dict[Tuple[str, str], List[int]] = {}
    for lk, r in zip(plan.looks, results):
        key = (lk.cell.asset_class, lk.shape)
        k, n = out.get(key, [0, 0])
        passed = r.p_value is not None and r.p_value <= level
        out[key] = [k + int(passed), n + 1]
    return {k: (v[0], v[1]) for k, v in out.items()}
