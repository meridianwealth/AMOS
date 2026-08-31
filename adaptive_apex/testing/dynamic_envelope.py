"""The dynamic envelope engine — slots from statistics, ratified
2026-08-31 (ledger addendum 151), amending T-R18's manual counts.

THE FOUR LAYERS, EACH WITH ITS SOURCE (grades per the research
protocol; counter-sources read and shaping the design):

1. **The live ES budget derives from the ruled stop-out, inverted.**
   The largest equity fraction for which seeded trade-order resampling
   (`monte_carlo.path_risk`) keeps the book's 95th-percentile drawdown
   inside the R-CL-16 triple-penance limit — the SAME confidence, the
   SAME calculated limit, no new threshold anywhere.
2. **Sizes: quarter-Kelly × the drawdown multiplier, vol-capped.**
   Kelly fraction from FORWARD evidence only (Kelly 1956; fractional
   practice per MacLean–Thorp–Ziemba 2011, grade A; Samuelson's
   critique, grade A, is why the quarter and the constraint exist);
   scaled by the Grossman–Zhou (1993, A) multiplier
   `max(0, 1 − DD/DD_limit)` so exposure melts as drawdown approaches
   the ruled stop-out and is zero AT it; capped — never raised — by
   the vol target (Moreira–Muir 2017 A, capped-only because Cederburg
   et al. 2020, A, shows the lever-up dies out-of-sample).
3. **Class budgets by Equal Risk Contribution** (Maillard–Roncalli–
   Teïletche 2010, A) over measured class volatilities; a class's slot
   COUNT emerges as how many strategies' marginal ES fits its budget.
4. **The ladder binds:** effective envelope = min(engine, §21 action-
   level ceiling). At Research the ceiling is zero and the engine
   PUBLISHES without allocating; the Micro measurement-budget
   amendment is pending separately and nothing here assumes it.

Kill-switch tiers live in `risk_switches.py`; this module computes and
publishes. Every published envelope is a versioned, logged output —
auditable, reproducible, never a knob.

DETERMINISM: seeded resampling; dates threaded; identical inputs give
identical envelopes.
"""

from __future__ import annotations

import json
import math
import pathlib
from dataclasses import asdict, dataclass
from typing import Mapping, Optional, Sequence

from adaptive_apex.research.drawdown_limit import calculate
from adaptive_apex.research.monte_carlo import path_risk

SEED = 20260831
KELLY_FRACTION = 0.25          # MacLean–Thorp–Ziemba; Samuelson read
MIN_FORWARD_OBS = 30           # the ruled CLT floor, reused not re-chosen


class EnvelopeMisuse(Exception):
    pass


@dataclass(frozen=True)
class StrategySizing:
    strategy_id: str
    slot_class: str
    kelly_fraction: float          # quarter-Kelly, forward evidence
    drawdown_multiplier: float     # Grossman–Zhou, ruled stop-out
    size_fraction: float           # of the class budget, post-caps
    reason: str


@dataclass(frozen=True)
class EnvelopeOutput:
    computed_on: str
    version: str
    budget_fraction: float         # of account equity, ES-derived
    class_budgets: Mapping         # class -> fraction of budget (ERC)
    slots: Mapping                 # class -> emergent count
    sizings: tuple
    ladder_ceiling_fraction: float
    effective_budget_fraction: float
    notes: tuple


def kelly_fraction(returns: Sequence[float]) -> Optional[float]:
    """Quarter-Kelly from forward per-period returns; None below the
    forward floor — a Kelly estimate on a handful of bars is noise
    (Samuelson's point made operational)."""
    n = len(returns)
    if n < MIN_FORWARD_OBS:
        return None
    m = sum(returns) / n
    var = sum((x - m) ** 2 for x in returns) / (n - 1)
    if var <= 0 or m <= 0:
        return 0.0
    return KELLY_FRACTION * (m / var)


def drawdown_multiplier(*, current_drawdown: float,
                        ruled_limit: float) -> float:
    """Grossman–Zhou: exposure melts to zero AT the ruled stop-out."""
    if ruled_limit <= 0:
        raise EnvelopeMisuse("a non-positive stop-out limit cannot "
                             "scale anything")
    return max(0.0, 1.0 - max(0.0, current_drawdown) / ruled_limit)


def es_budget_fraction(book_returns: Sequence[float], *,
                       seed: int = SEED) -> float:
    """Layer 1: invert the ruled stop-out through the seeded resampler.

    Finds, by bisection on the exposure fraction f, the largest f for
    which the p95 resampled drawdown of f-scaled book returns stays
    inside the triple-penance limit computed ON THE SAME returns. Both
    sides use the ruled 95% confidence — no number is new."""
    if len(book_returns) < MIN_FORWARD_OBS:
        return 0.0                 # unmeasured -> the conservative floor
    limit = calculate(list(book_returns),
                      bootstrap_p95=path_risk(
                          list(book_returns), seed=seed).maxdd_p95
                      ).binding_loss
    lo, hi = 0.0, 1.0
    for _ in range(20):
        mid = (lo + hi) / 2
        scaled = [r * mid for r in book_returns]
        p95 = path_risk(scaled, seed=seed).maxdd_p95
        if p95 <= limit:
            lo = mid
        else:
            hi = mid
    return round(lo, 4)


def erc_class_budgets(class_vols: Mapping) -> dict:
    """Equal Risk Contribution across classes: budget share inversely
    proportional to measured volatility (the uncorrelated-ERC closed
    form; the correlation refinement arrives with live cross-class
    telemetry — stated gap, conservative direction: it can only lower
    a correlated class's share)."""
    inv = {c: (1.0 / v if v > 0 else 0.0)
           for c, v in class_vols.items()}
    total = sum(inv.values())
    if total <= 0:
        return {c: 0.0 for c in class_vols}
    return {c: round(x / total, 4) for c, x in inv.items()}


def compute_envelope(out_path, *, computed_on: str,
                     book_returns: Sequence[float],
                     ladder_ceiling_fraction: float,
                     class_vols: Mapping,
                     strategies: Sequence[Mapping],
                     ruled_dd_limit: float,
                     per_strategy_es_fraction: float = 0.02
                     ) -> EnvelopeOutput:
    """The engine: publish the derived envelope for the scheduler.

    `strategies`: dicts with strategy_id, slot_class, forward_returns,
    current_drawdown. `per_strategy_es_fraction` — the marginal-ES
    granularity a single strategy occupies within its class budget —
    is chosen a priori at 2% (a class budget hosts at most 50 names;
    finer needs measured cross-strategy ES, a stated gap) and may only
    be RAISED (fewer slots) without new evidence, never lowered.
    """
    notes = []
    budget = es_budget_fraction(book_returns)
    if budget == 0.0:
        notes.append("book forward history below the floor: budget 0 "
                     "until n >= 30 (unmeasured -> conservative)")
    budgets = erc_class_budgets(class_vols)

    sizings, slots = [], {}
    for c in strategies:
        kf = kelly_fraction(list(c.get("forward_returns", ())))
        if kf is None:
            sizings.append(StrategySizing(
                c["strategy_id"], c["slot_class"], 0.0, 0.0, 0.0,
                "forward evidence below the floor: unsized, keeps "
                "earning at T1"))
            continue
        dm = drawdown_multiplier(
            current_drawdown=float(c.get("current_drawdown", 0.0)),
            ruled_limit=ruled_dd_limit)
        size = min(kf * dm, 1.0)
        sizings.append(StrategySizing(
            c["strategy_id"], c["slot_class"], round(kf, 4),
            round(dm, 4), round(size, 4),
            "quarter-Kelly x Grossman-Zhou, vol-cap downstream"))
        if size > 0:
            slots[c["slot_class"]] = slots.get(c["slot_class"], 0) + 1
    for cls in slots:
        cap = int(budgets.get(cls, 0.0) / per_strategy_es_fraction)
        if slots[cls] > cap:
            notes.append(f"{cls}: {slots[cls]} sized candidates vs "
                         f"budget capacity {cap}; count clamped")
            slots[cls] = cap

    effective = min(budget, ladder_ceiling_fraction)
    if effective < budget:
        notes.append(f"the SS21 ladder binds: engine {budget} clamped "
                     f"to ceiling {ladder_ceiling_fraction} — at "
                     "Research level allocation is zero and this "
                     "output is a RECOMMENDATION")
    out = EnvelopeOutput(
        computed_on=computed_on, version=f"envelope-dyn-{computed_on}",
        budget_fraction=budget, class_budgets=budgets, slots=slots,
        sizings=tuple(sizings),
        ladder_ceiling_fraction=ladder_ceiling_fraction,
        effective_budget_fraction=effective, notes=tuple(notes))
    p = pathlib.Path(out_path)
    p.parent.mkdir(parents=True, exist_ok=True)
    with p.open("a", encoding="utf-8") as fh:
        row = asdict(out)
        row["sizings"] = [asdict(s) for s in out.sizings]
        fh.write(json.dumps(row, ensure_ascii=False) + "\n")
    return out
