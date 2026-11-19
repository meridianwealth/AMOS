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
publishes.

**WIRING NOTE (found by the GBP-1,000 design sim, addendum 154):**
`book_returns` must be the FORWARD-EVIDENCE book — the T1 paper/twin
returns at T-R8's weight until live returns exist, then the blend. A
caller feeding only LIVE returns deadlocks at zero forever: no budget →
no live returns → no budget. Paper earns evidence precisely so sizing
can start. Every published envelope is a versioned, logged output —
auditable, reproducible, never a knob.

DETERMINISM: seeded resampling; dates threaded; identical inputs give
identical envelopes.

Dated note, 2026-09-19 (build order line 13, item 11): layer 2's
per-strategy size is now the EVIDENCE-SHRUNK quarter-Kelly
(`testing/evidence_sizing.py`) — 0.25 x t^2/(1+t^2) x Kelly over the
INFORMATIVE forward observations (Baker & McHale 2013) x the Grossman-
Zhou multiplier — so capital scales continuously with accumulated
evidence instead of stepping at the count. `kelly_fraction` itself is
unchanged (the sims read it) and is the flat step the MC gate compared
against; every StrategySizing carries its shrink, t^2, informative
count and the 2x-Kelly bound. PROVISIONAL until the ruling on the
growth trade (addendum 322).
"""

from __future__ import annotations

import json
import math
import pathlib
from dataclasses import asdict, dataclass
from typing import Mapping, Optional, Sequence

from adaptive_apex.research.drawdown_limit import calculate
from adaptive_apex.research.monte_carlo import path_risk
from adaptive_apex.governance.locked_append import open_append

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
    shrink: float = 1.0            # item 11: t^2/(1+t^2), 1.0 = no shrink
    t_squared: float = 0.0
    n_informative: int = 0
    bound: str = ""                # the 2x-Kelly bound, in words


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
    (Samuelson's point made operational).

    Dated note, 2026-09-19 (item 11): this is the FLAT step — the count
    floor on `len(returns)` is fooled by a twin's flat steps (419 steps,
    7 trades read as n = 419) and the fraction ignores how well the edge
    is measured. `compute_envelope` and `budget_estimator` now size via
    `evidence_sizing.evidence_sizing`; this function stays for the sims
    and as the comparison the MC gate measured against."""
    n = len(returns)
    if n < MIN_FORWARD_OBS:
        return None
    m = sum(returns) / n
    var = sum((x - m) ** 2 for x in returns) / (n - 1)
    if var <= 0 or m <= 0:
        return 0.0
    # capped at 1.0: a noisy mean over a tiny variance can spit out
    # Kelly multiples that no sizing model claims to know (found in the
    # zero-edge break-test); the cap is an a-priori sanity bound, and
    # real inputs are judge-passed (MinTRL-gated) upstream besides.
    return min(1.0, KELLY_FRACTION * (m / var))


def drawdown_multiplier(*, current_drawdown: float,
                        ruled_limit: float) -> float:
    """Grossman–Zhou: exposure melts to zero AT the ruled stop-out."""
    if ruled_limit <= 0:
        raise EnvelopeMisuse("a non-positive stop-out limit cannot "
                             "scale anything")
    return max(0.0, 1.0 - max(0.0, current_drawdown) / ruled_limit)


def es_budget_fraction(book_returns: Sequence[float], *,
                       seed: int = SEED) -> float:
    """Layer 1, twice-repaired by its own break session (addendum 153).

    Attempt 1 inverted the triple-penance limit and was VACUOUS (the
    limit is worse-of on the same distribution — unreachable by
    construction). Attempt 2 bisected on prob_ruin over the observed
    window and failed two ways: a short window understates lifetime
    ruin, and a negative-drift book could slip through on a lucky
    sample. The standing form is the conservative closed inversion:

        f = min(1, ruin_floor / p99_maxDD(book))

    — size the book so that even its 99th-percentile resampled drawdown
    (the estate's own, seeded, more extreme than the ruled 95th —
    conservative by choice) cannot breach `path_risk`'s stated 30%
    ruin floor. Monotone in risk: a wilder book earns a smaller
    fraction; a calm book may earn 1.0 and that is a REAL verdict —
    the §21 ladder still clamps whatever this returns. Hard zeros,
    checked directly: observed mean <= 0 (no lucky-sample lottery),
    history below the ruled 30-observation floor, or the triple-penance
    machinery refusing."""
    if len(book_returns) < MIN_FORWARD_OBS:
        return 0.0                 # unmeasured -> the conservative floor
    if sum(book_returns) <= 0:
        return 0.0     # a non-positive book funds nothing, directly
    from adaptive_apex.research.drawdown_limit import DrawdownLimitMisuse
    from adaptive_apex.research.monte_carlo import MonteCarloMisuse
    try:
        risk = path_risk(list(book_returns), seed=seed)
        calculate(list(book_returns), bootstrap_p95=risk.maxdd_p95)
    except (DrawdownLimitMisuse, MonteCarloMisuse):
        # EITHER ruled machine refusing IS the answer: the drawdown
        # limit's "never", or the resampler's too-few-periods floor
        # (found by the GBP-1,000 sim at exactly n=30 — the resampler's
        # own floor is stricter than the Kelly floor, and its refusal
        # zeroes the budget rather than crashing the engine).
        return 0.0
    if risk.maxdd_p99 <= 0:
        return 0.0
    return round(min(1.0, risk.ruin_threshold / risk.maxdd_p99), 4)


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


def scheduler_envelope(output: EnvelopeOutput,
                       class_caps: Mapping) -> tuple:
    """The wiring act that followed the Micro ruling (addendum 160):
    derive the SCHEDULER'S envelope mapping from a published engine
    output, in place of hand-counted YAML slots.

    Returns ({slot_class: {"slots": n}}, version). Counts are the
    engine's EMERGENT slots clamped by the YAML's hard per-class caps
    and zeroed entirely while the effective (ladder-clamped) budget is
    zero — a Research-level ceiling still allocates nothing, and an
    unsigned class's cap of 0 in the YAML holds regardless of what the
    engine computed (R-CL-21 is not this function's to waive, but a
    zero cap enforces it structurally).
    """
    if output.effective_budget_fraction <= 0.0:
        return ({cls: {"slots": 0} for cls in class_caps},
                output.version + "+zero-effective")
    out = {}
    for cls, cap in class_caps.items():
        engine_n = int(output.slots.get(cls, 0))
        out[cls] = {"slots": min(engine_n, int(cap))}
    return out, output.version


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

    # item 11 (line 13): lazy import — evidence_sizing reads this
    # module's ruled constants, so the dependency runs one way at load.
    from adaptive_apex.testing.evidence_sizing import (
        NON_POSITIVE, RULED_BASIS, SIZED, evidence_sizing)
    sizings, slots = [], {}
    for c in strategies:
        es = evidence_sizing(list(c.get("forward_returns", ())))
        if es.status not in (SIZED, NON_POSITIVE):
            sizings.append(StrategySizing(
                c["strategy_id"], c["slot_class"], 0.0, 0.0, 0.0,
                "forward evidence below the floor: unsized, keeps "
                f"earning at T1 ({es.n_informative} informative of "
                f"{es.n} steps)", round(es.shrink, 4),
                round(es.t_squared, 4), es.n_informative,
                es.bound_statement))
            continue
        dm = drawdown_multiplier(
            current_drawdown=float(c.get("current_drawdown", 0.0)),
            ruled_limit=ruled_dd_limit)
        size = min(es.sized_fraction * dm, 1.0)
        sizings.append(StrategySizing(
            c["strategy_id"], c["slot_class"], round(es.sized_fraction, 4),
            round(dm, 4), round(size, 4),
            ("evidence is against (non-positive measured edge): size 0"
             if es.status == NON_POSITIVE else
             "quarter-Kelly x evidence shrink x Grossman-Zhou, vol-cap "
             "downstream; " + RULED_BASIS),
            round(es.shrink, 4), round(es.t_squared, 4), es.n_informative,
            es.bound_statement))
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
    with open_append(p, "a", encoding="utf-8") as fh:
        row = asdict(out)
        row["sizings"] = [asdict(s) for s in out.sizings]
        fh.write(json.dumps(row, ensure_ascii=False) + "\n")
    return out
