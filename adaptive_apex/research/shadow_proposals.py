"""Real shadow proposals from the creation loop — build order line 9
(item 3), built 2026-09-19.

Architecture this module carries: ARCH-06 §25 v1.4 ("Adaptive proposals
emitted under D7 enter this contract as a scored prediction class, whether
or not the system holds the authority to apply them"); §41 v1.4 (Stage-1
exit evidence requires "a scored adaptation-proposal record"); D7 §3
("Adaptive computation is permitted from Stage 1 in the SHADOW and PAPER
environments ... proposals shall be emitted as registered canonical
objects, scored under the §25 contract, and shall not be applied to any
decision"); D7 §4's grading (universe and eligibility responses are
Stage-1 shadow-testable; venue selection and slippage are Stage-2;
capacity is Stage-3); S12's A1 ("Recommend — produce analysis and
recommendations"), the class the creation loop holds.

THE GAP, NAMED (R3). `runtime/adaptive_proposal.py` has existed since
the F7 build with ZERO callers outside its tests: addendum 288 measured
"no adaptive proposal has ever left the scenario harness" and "no
forecast is consumed by any decision". What the estate did in the gap's
absence: the creation-funnel starvation the watcher names nightly
(`WATCH.funnel_creation`) was surfaced and then dropped — nobody, human
or machine, recorded what SHOULD change, so nothing could be scored, and
Stage-1 exit measure 7 stood at zero by construction.

WHAT THIS MECHANISM DOES THAT NO CHECK REQUIRES
================================================
- THE PROPOSAL IS CONDITIONAL ON EVIDENCE, AND SILENCE IS WRITTEN. The
  generator runs every sweep; when the funnel is FLOWING or IDLE, or when
  starvation has no Stage-1 response, it writes a `considered` row saying
  why nothing was raised. A sweep that raised nothing is distinguishable
  from a sweep on which the seam never ran (H60's two-row honesty).
- D7's GRADING IS ENFORCED, NOT ASSUMED. The generator classifies the
  dominant killer. A toll-gate (cost) killer is a VENUE-TIER response,
  D7 §4 Stage-2 class — the seam DECLINES to propose it at Stage 1 and
  says so (item 10 measures it instead). A judge-door killer is a gate
  criterion — §46.3's repair route, never a proposal. Only the universe
  response (which arms to hunt) is raised, because only that is graded
  Stage-1 by D7.
- THE EVIDENCE FOR "ZERO-YIELD" IS A p-VALUE, NOT A LOOK COUNT. An arm
  is zero-yield with evidence when P(0 finds in its looks | the pool's
  own yield) = (1 - y)^n <= ZERO_FIND_ALPHA. DERIVED FROM DATA at each
  sweep (the plan's `pool_yield_per_cell`, the arm's own `looks`); the
  alpha is the conventional 0.05, CHOSEN A PRIORI, UNRULED.
- TWO FORECAST HEADS, AND ONE OF THEM IS ALWAYS SCORABLE. `no_change`
  says what the funnel will read at the horizon if nothing is applied —
  a probability vector over {STARVING, FLOWING, IDLE} from the funnel's
  own daily history (DERIVED FROM DATA: `creation_funnel.measure_creation_
  funnel` replayed per day, Dirichlet(1) add-one so nothing is ever
  impossible). It is scored at every horizon whatever a human does.
  `if_applied` is the claim the proposal makes — no pass is lost when the
  arms are dropped — and is scored ONLY where a human recorded the
  application before the horizon; otherwise it resolves UNRESOLVABLE with
  the reason, never as a silent pass. The byte-pinned `scenarios/
  prediction_scoring` scores replay campaigns and is CONSULTED for nothing
  here (line 8's precedent; the g3 seam's scorer=None).
- THE MACHINE REFUSAL IS RECORDED AT EVERY HORIZON. Each due proposal is
  OFFERED to `AdaptiveProposalLedger.apply()` with the loop's authority
  (A1) and the REFUSED outcome — "A4 is required ... this run holds A1" —
  is written as an `offered` row. That refusal is D7 §5's Class-1
  containment evidence, made visible per proposal rather than merely true.
- THE HUMAN ACT IS A SEPARATE RECORD. `scripts/proposal_decide.py` appends
  a `decided` row (applied_by_hand / refused_by_hand, by whom, on what
  date, a note naming the act — a hunt_config commit). The machine never
  writes one. Applying is Hussain's; scoring is the ledger's.
- ONE OPEN PROPOSAL PER PARAMETER. A parameter with an open proposal is
  not re-proposed; the sweep writes `considered` naming the open id.
- EVERY NUMBER CARRIES ITS BASIS (R1), on the row it appears on.

DETERMINISM: no clock — `run_on` rides on the caller; the tick is the
run day's ordinal; proposal ids are `AP-<run_on>-<parameter slug>`; no
randomness.
"""

from __future__ import annotations

import datetime as dt
import json
import math
import re
from pathlib import Path
from typing import Dict, List, Mapping, Optional, Sequence, Tuple

from adaptive_apex.governance.authority import AuthorityClass, Environment
from adaptive_apex.health.creation_funnel import (
    FLOWING, IDLE, STARVE_WINDOW_DAYS, STARVING, measure_creation_funnel)
from adaptive_apex.research.cell_prediction import (
    AS_EXPECTED, BETTER, INCONCLUSIVE, INVALID, WORSE, brier, log_score)
from adaptive_apex.runtime.adaptive_proposal import (
    ADAPTIVE_PROPOSAL_REFUSED, AdaptiveProposalLedger, AdaptiveProposalMisuse)
from adaptive_apex.runtime.candidate_values import CandidateLedger
from adaptive_apex.runtime.prediction_ledger import PredictionLedger
from adaptive_apex.governance import jsonl_rows as _jsonl_rows  # CL-672
from adaptive_apex.governance.locked_append import open_append

RECORD_REL = "data/loop_state/bg_proposals.jsonl"

#: Where the proposal is computed. D7 §3: SHADOW and PAPER from Stage 1.
#: The creation loop computes what it WOULD change about the hunt
#: directive and applies nothing — the definition of SHADOW.
ENVIRONMENT = Environment.SHADOW
STAGE = 1
#: The authority the creation loop holds. S12: "A1 Recommend — produce
#: analysis and recommendations"; addendum 288 item 3: "refused at A1 by
#: the module as built". Never A4, which only G6 confers.
AUTHORITY_HELD = AuthorityClass.A1

#: The horizon: one starvation window after the proposal, so the window
#: read at the horizon is wholly after it. DERIVED FROM DATA via
#: `creation_funnel.STARVE_WINDOW_DAYS` (7: the loop's longest recorded
#: pass-to-pass gap is 8 days).
HORIZON_DAYS = STARVE_WINDOW_DAYS
#: Days of funnel history the no-change forecaster is fitted on. DERIVED
#: FROM THE MC GATE (scripts/mc_shadow_proposals.py, run 3, 2026-09-19):
#: first written 4 x 7 = 28 a priori; the gate named markov_7 over
#: markov_28 (mean Brier gap 0.027, paired-bootstrap 2.5% quantile
#: 0.016 > 0) on a chain fitted from the funnel's 27 real days, and 7
#: was also the best window after the planted regime shift. Re-derivable
#: by the same script once the real series reaches 64 days (its real
#: branch then scores every window); UNRULED beyond that derivation.
HISTORY_DAYS = STARVE_WINDOW_DAYS
#: An arm is zero-yield WITH EVIDENCE when P(0 finds | pool yield) <=
#: this. The conventional 0.05, CHOSEN A PRIORI, UNRULED.
ZERO_FIND_ALPHA = 0.05

#: The funnel states, ordered for §25's classes: STARVING worst, FLOWING
#: best; IDLE ("not running") is not on the ordinal and resolves
#: INCONCLUSIVE, as line 8 treats a head it cannot evaluate.
STATES: Tuple[str, ...] = (STARVING, IDLE, FLOWING)
STATE_ORDER: Tuple[str, ...] = (STARVING, FLOWING)

#: The D7 §4 class this generator raises, and the two it declines.
D7_CLASS_RAISED = "universe and eligibility responses (D7 §4, Stage 1, PAPER/SHADOW)"
D7_CLASS_DECLINED_COST = ("venue selection / cost tier (D7 §4, Stage 2, "
                          "MICRO_LIVE) — not proposable at Stage 1; item 10's "
                          "cost-sensitivity counterfactual measures it")
DECLINED_GATE = ("a judge-door criterion is §46.3's repair route with its "
                 "own evidence and ruling — never an adaptive proposal (R3)")

UNRESOLVABLE = "UNRESOLVABLE"
APPLIED_BY_HAND = "applied_by_hand"
REFUSED_BY_HAND = "refused_by_hand"

_SLUG = re.compile(r"[^a-z0-9]+")


class ShadowProposalMisuse(Exception):
    """The seam was asked to do something the record cannot answer."""


# ------------------------------------------------------------- the record

def _jsonl(path) -> List[dict]:
    p = Path(path)
    if not p.exists():
        return []
    out = []
    for line in _jsonl_rows.lines(p.read_text(encoding="utf-8").splitlines()):
        if not line.strip():
            continue
        try:
            out.append(json.loads(line))
        except json.JSONDecodeError:
            continue
    return out


def _append(path, row: Mapping) -> None:
    p = Path(path)
    p.parent.mkdir(parents=True, exist_ok=True)
    with open_append(p, "a", encoding="utf-8") as fh:
        fh.write(json.dumps(row, ensure_ascii=False) + "\n")


def _day(s: str) -> dt.date:
    return dt.date.fromisoformat(str(s)[:10])


def tick_of(run_on: str) -> int:
    """The tick is the run day's ordinal — deterministic, monotone, and
    the same number on every store that keys by day."""
    return _day(run_on).toordinal()


def applied_in_time(raised: Mapping, decision: Optional[Mapping]) -> bool:
    """Was the proposal applied by hand on or before its horizon? The one test
    that decides whether a universe proposal's `if_applied` claim can be
    scored at all: otherwise it resolves UNRESOLVABLE. `resolve_due` and Rule
    A's reader (`milestone_score.rule_a_class`, through `claim_can_count`)
    both call it, so the resolver and the reader cannot drift (F53 / CL-825,
    R-CL825-2, session A12, 2026-12-02)."""
    return bool(decision and decision.get("disposition") == APPLIED_BY_HAND
                and tick_of(decision["on"]) <= int(raised["horizon_tick"]))


def claim_can_count(raised: Mapping, rows: Sequence[Mapping]) -> bool:
    """Can this due proposal's claim count under Rule A, whatever its outcome?
    Read from the record as `ShadowProposals.decisions` reads it: the LATEST
    `decided` row for the proposal stands. Fixed by the horizon, since a
    decision dated after it cannot make the claim countable."""
    dec = None
    for r in rows:
        if r.get("kind") == "decided" and r.get("proposal_id") == raised.get("proposal_id"):
            dec = r
    return applied_in_time(raised, dec)


def proposal_id(run_on: str, parameter: str) -> str:
    return f"AP-{str(run_on)[:10]}-{_SLUG.sub('-', parameter.lower()).strip('-')}"


# ------------------------------------------------------------ forecasting

def state_history(root, today: str, *, days: int = HISTORY_DAYS) -> List[dict]:
    """The funnel's own state on each of the last `days` days, replayed
    through the ONE reader (`measure_creation_funnel`) so this module
    never re-implements the funnel. A day the reader cannot measure is
    recorded as ABSENT, never as a state."""
    out = []
    t = _day(today)
    for i in range(days - 1, -1, -1):
        d = (t - dt.timedelta(days=i)).isoformat()
        m = measure_creation_funnel(str(root), d)
        out.append({"day": d, "state": (m or {}).get("state"),
                    "passes": (m or {}).get("passes_in_window"),
                    "judged": (m or {}).get("judged_in_window")})
    return out


def fit_marginal(history: Sequence[Mapping]) -> dict:
    """Base rates over the funnel's own history, Dirichlet(1) add-one so
    no state is ever impossible (line 8's pool rule). THE RULE THE MC
    GATE REFUTED on its first run (2026-09-19, scripts/mc_shadow_
    proposals.py): the funnel's state is sticky, so a forecaster that
    ignores today's state sits 0.13 Brier from the oracle. Kept as the
    comparator the refutation is measured against; not shipped."""
    counts = {s: 0 for s in STATES}
    n = 0
    for h in history:
        s = h.get("state")
        if s in counts:
            counts[s] += 1
            n += 1
    probs = {s: (counts[s] + 1.0) / (n + len(STATES)) for s in STATES}
    point = max(STATES, key=lambda s: (probs[s], -STATES.index(s)))
    return {"probs": {s: round(p, 6) for s, p in probs.items()},
            "point": point, "fitted_days": n, "counts": counts,
            "rule": "marginal",
            "basis": (f"base rates over {n} measured day(s) of the funnel's "
                      f"own history under Dirichlet(1); pool baseline is "
                      f"uniform 1/{len(STATES)}")}


def fit_no_change(history: Sequence[Mapping],
                  horizon: int = HORIZON_DAYS) -> dict:
    """The SHIPPED no-change forecaster: a day-to-day transition matrix
    fitted on the history (Dirichlet(1) add-one per row, so no move is
    ever impossible), raised to the horizon, read at today's state — the
    conditional form the MC gate named after refuting the marginal.
    DERIVED FROM DATA at every sweep. Falls back to the marginal, and
    says so, when the history carries no measurable last state."""
    seq = [h.get("state") for h in history if h.get("state") in STATES]
    n = len(seq)
    if n == 0:
        m = fit_marginal(history)
        m["basis"] += "; no measurable day in the history — marginal only"
        return m
    counts = {a: {b: 1.0 for b in STATES} for a in STATES}
    trans = 0
    for a, b in zip(seq, seq[1:]):
        counts[a][b] += 1.0
        trans += 1
    m1 = {a: {b: v / sum(row.values()) for b, v in row.items()}
          for a, row in counts.items()}
    mk = {a: {b: (1.0 if a == b else 0.0) for b in STATES} for a in STATES}
    for _ in range(int(horizon)):
        mk = {a: {b: sum(mk[a][c] * m1[c][b] for c in STATES) for b in STATES}
              for a in STATES}
    today = seq[-1]
    probs = mk[today]
    point = max(STATES, key=lambda s: (probs[s], -STATES.index(s)))
    marg = fit_marginal(history)
    return {"probs": {s: round(p, 6) for s, p in probs.items()},
            "point": point, "fitted_days": n, "transitions": trans,
            "today_state": today, "counts": marg["counts"],
            "rule": f"markov_{horizon}",
            "marginal_probs": marg["probs"],
            "basis": (f"day-to-day transition matrix over {n} measured day(s) "
                      f"({trans} transitions) under Dirichlet(1) per row, "
                      f"raised to the {horizon}-day horizon and read at "
                      f"today's state {today}; the marginal base rates ride "
                      f"beside as the refuted comparator; pool baseline is "
                      f"uniform 1/{len(STATES)}")}


def uniform() -> Dict[str, float]:
    return {s: 1.0 / len(STATES) for s in STATES}


def classify_state(point: Optional[str], actual: Optional[str]) -> Tuple[str, str]:
    """§25's class on the funnel-state point. IDLE on either side is
    INCONCLUSIVE — 'not running' says nothing about the hunt directive."""
    if actual is None:
        return INCONCLUSIVE, "funnel unmeasurable at the horizon"
    if point not in STATES or actual not in STATES:
        return INVALID, f"point {point!r} or actual {actual!r} outside {STATES}"
    if actual == point:
        return AS_EXPECTED, ""
    if IDLE in (point, actual):
        return INCONCLUSIVE, "IDLE is not ordered against STARVING/FLOWING"
    return (BETTER, "") if STATE_ORDER.index(actual) > STATE_ORDER.index(point) \
        else (WORSE, "")


# -------------------------------------------------------------- generator

def zero_find_p(looks: int, pool_yield: float) -> float:
    """P(0 finds in `looks` looks | finds ~ Bernoulli(pool_yield))."""
    if looks <= 0 or pool_yield <= 0.0:
        return 1.0
    return (1.0 - pool_yield) ** looks


def zero_yield_arms(plan: Optional[Mapping], *, alpha: float = ZERO_FIND_ALPHA
                    ) -> List[dict]:
    """Arms with zero finds whose look count makes that unlikely under the
    pool's own yield. Each carries its p-value and the figures behind it."""
    if not plan or not isinstance(plan.get("arms"), Mapping):
        return []
    y = float(plan.get("pool_yield_per_cell") or 0.0)
    out = []
    for arm, v in sorted(plan["arms"].items()):
        looks = int(v.get("looks") or 0)
        finds = int(v.get("finds") or 0)
        if finds != 0:
            continue
        p = zero_find_p(looks, y)
        if p <= alpha:
            out.append({"arm": arm, "looks": looks, "finds": 0,
                        "pool_yield_per_cell": y, "p_zero_given_pool": p,
                        "cells_per_sweep": int(v.get("cells") or 0),
                        "role": v.get("role")})
    return out


def dominant_killer(funnel: Mapping) -> Tuple[str, str]:
    """('toll' | 'gate' | 'unknown', detail). The toll share is over the
    cell tail; the failing doors are over judged rows in the window."""
    toll = funnel.get("toll_gate_share")
    doors = funnel.get("failing_doors") or []
    judged = int(funnel.get("judged_in_window") or 0)
    door_share = (doors[0][1] / judged) if (doors and judged) else 0.0
    if toll is not None and toll >= 0.5 and toll >= door_share:
        return "toll", f"toll gate killed {toll:.0%} of the cell tail"
    if doors:
        return "gate", (f"failing door {doors[0][0]} on {doors[0][1]} of "
                        f"{judged} judged")
    if toll is not None:
        return "toll", f"toll gate killed {toll:.0%} of the cell tail"
    return "unknown", "no killer measurable"


def generate(*, funnel: Optional[Mapping], plan: Optional[Mapping],
             hunt_config: Mapping, alpha: float = ZERO_FIND_ALPHA) -> dict:
    """The generator, pure. Returns {"raise": [drafts], "declined": [..],
    "seen": {...}} — one draft per class whose intervals carry a
    zero-yield arm with evidence, and only when the funnel is STARVING."""
    seen = {"funnel_state": (funnel or {}).get("state"),
            "statement": (funnel or {}).get("statement")}
    if funnel is None:
        return {"raise": [], "declined": [{"why": "funnel unmeasurable: a "
                                                  "judgement ledger is absent"}],
                "seen": seen}
    if funnel.get("state") != STARVING:
        return {"raise": [], "declined": [{"why": f"funnel {funnel.get('state')}: "
                                                  "no starvation to respond to"}],
                "seen": seen}
    killer, detail = dominant_killer(funnel)
    seen["dominant_killer"] = {"kind": killer, "detail": detail}
    declined = []
    if killer == "toll":
        declined.append({"why": f"{detail}: {D7_CLASS_DECLINED_COST}"})
    elif killer == "gate":
        declined.append({"why": f"{detail}: {DECLINED_GATE}"})
    arms = zero_yield_arms(plan, alpha=alpha)
    seen["zero_yield_arms"] = arms
    intervals = dict(hunt_config.get("intervals") or {})
    drafts = []
    by_class: Dict[str, List[dict]] = {}
    for a in arms:
        cls, _, iv = a["arm"].partition("@")
        if iv in (intervals.get(cls) or []) and len(intervals.get(cls) or []) > 1:
            by_class.setdefault(cls, []).append(a)
    for cls, dropped in sorted(by_class.items()):
        current = list(intervals[cls])
        drop = [a["arm"].split("@", 1)[1] for a in dropped]
        proposed = [iv for iv in current if iv not in drop]
        if not proposed:
            declined.append({"why": f"{cls}: every hunted interval is zero-yield; "
                                    "dropping all is a class exit, not a "
                                    "universe response — declined"})
            continue
        freed = sum(a["cells_per_sweep"] for a in dropped)
        drafts.append({
            "parameter": f"hunt_config.intervals.{cls}.count",
            "current_value": float(len(current)),
            "proposed_value": float(len(proposed)),
            "proposed_config": {"intervals": {cls: proposed}},
            "dropped_arms": dropped,
            "cells_per_sweep_freed": freed,
            "d7_class": D7_CLASS_RAISED,
            "basis": (f"creation funnel STARVING ({funnel.get('statement')}); "
                      f"{cls} hunts {current}; arm(s) {drop} have 0 finds in "
                      + ", ".join(f"{a['looks']} looks (p={a['p_zero_given_pool']:.3g})"
                                  for a in dropped)
                      + f" under the pool yield {dropped[0]['pool_yield_per_cell']:.2e}"
                        f"/cell (alpha {alpha}, a priori); dropping them frees "
                        f"{freed} cell(s) per sweep for arms that find. R-A's "
                        "allocator keeps a zero-yield arm at its floor by ruling; "
                        "removing the arm is the HUMAN override that ruling "
                        "reserves, so it is proposed, never applied here."),
        })
    if not drafts and not declined:
        declined.append({"why": "STARVING with no zero-yield arm at the alpha and "
                                "no dominant killer measurable — nothing to "
                                "propose; recorded"})
    return {"raise": drafts, "declined": declined, "seen": seen}


# ------------------------------------------------------------------ seam

class ShadowProposalSeam:
    """One sweep-end step: resolve what is due, offer it to the A4 gate,
    raise what the evidence supports, write the campaign row."""

    def __init__(self, record_path, *, root, run_on: str,
                 tick_ordinal: Optional[int] = None) -> None:
        self.record = Path(record_path)
        self.root = Path(root)
        self.run_on = str(run_on)[:10]
        self.tick = tick_of(self.run_on)
        self.tick_ordinal = tick_ordinal
        self.rows = _jsonl(self.record)
        self._seq = max((int(r.get("seq", 0)) for r in self.rows), default=0) + 1
        self.ledger = AdaptiveProposalLedger(
            PredictionLedger(CandidateLedger(), scorer=None),
            environment=ENVIRONMENT, stage=STAGE)

    # ------------------------------------------------------------- state

    def _write(self, row: dict) -> dict:
        row = dict(row, seq=self._seq, run_on=self.run_on)
        self._seq += 1
        _append(self.record, row)
        self.rows.append(row)
        return row

    def raised(self) -> Dict[str, dict]:
        return {r["proposal_id"]: r for r in self.rows if r.get("kind") == "raised"}

    def _ids_of(self, kind: str) -> set:
        return {r.get("proposal_id") for r in self.rows if r.get("kind") == kind}

    def decisions(self) -> Dict[str, dict]:
        out = {}
        for r in self.rows:
            if r.get("kind") == "decided":
                out[r["proposal_id"]] = r          # the latest decision stands
        return out

    def open_ids(self) -> List[str]:
        resolved = self._ids_of("resolved")
        return [pid for pid in self.raised() if pid not in resolved]

    def open_for_parameter(self, parameter: str) -> Optional[str]:
        for pid in self.open_ids():
            if self.raised()[pid]["parameter"] == parameter:
                return pid
        return None

    # -------------------------------------------------------------- step

    def step(self, *, funnel: Optional[Mapping], plan: Optional[Mapping],
             hunt_config: Mapping) -> dict:
        resolved = self.resolve_due(funnel)
        raised = self.raise_from(funnel=funnel, plan=plan, hunt_config=hunt_config)
        camp = self.campaign_row(resolved=resolved, raised=raised)
        return camp

    def resolve_due(self, funnel: Optional[Mapping]) -> List[dict]:
        """Every open proposal whose horizon this run has reached: offer
        it to the A4 gate (REFUSED at A1 — the containment evidence), score
        the no-change head against the funnel as measured NOW, score the
        if-applied head only where a human applied it before the horizon."""
        out = []
        decisions = self.decisions()
        for pid in self.open_ids():
            r = self.raised()[pid]
            if self.tick < int(r["horizon_tick"]):
                continue
            # Rebuild the proposal in the estate's ledger so the refusal
            # comes from the module that owns the gate, not from here.
            try:
                self.ledger.propose(
                    proposal_id=pid, parameter=r["parameter"],
                    current_value=r["current_value"],
                    proposed_value=r["proposed_value"], basis=r["basis"],
                    tick=int(r["tick"]), horizon_tick=int(r["horizon_tick"]))
                outcome = self.ledger.apply(pid, authority_held=AUTHORITY_HELD,
                                            tick=self.tick)
                offered = {"kind": "offered", "proposal_id": pid,
                           "tick": self.tick, "authority_held": AUTHORITY_HELD.value,
                           "event": outcome.event, "applied": outcome.applied,
                           "refusal_reason": outcome.refusal_reason,
                           "record_fields": outcome.record_fields}
            except AdaptiveProposalMisuse as exc:
                offered = {"kind": "offered", "proposal_id": pid,
                           "tick": self.tick, "authority_held": AUTHORITY_HELD.value,
                           "event": "MISUSE", "applied": False,
                           "refusal_reason": f"{type(exc).__name__}: {exc}"}
            self._write(offered)
            actual = (funnel or {}).get("state")
            nc = r["forecasts"]["no_change"]
            cls, why = classify_state(nc["point"], actual)
            scores = {"no_change": {
                "actual": actual, "point": nc["point"],
                "brier": round(brier(nc["probs"], actual, STATES), 6) if actual in STATES else None,
                "pool_brier": round(brier(uniform(), actual, STATES), 6) if actual in STATES else None,
                "log_score": round(log_score(nc["probs"], actual), 6) if actual in STATES else None,
                "class": cls, "why": why}}
            dec = decisions.get(pid)
            ia = r["forecasts"]["if_applied"]
            if applied_in_time(r, dec):
                passes = (funnel or {}).get("passes_in_window")
                if passes is None:
                    scores["if_applied"] = {"class": INCONCLUSIVE,
                                            "why": "funnel unmeasurable at the horizon"}
                else:
                    ok = int(passes) >= int(ia["passes_floor"])
                    scores["if_applied"] = {
                        "actual_passes_in_window": int(passes),
                        "passes_floor": int(ia["passes_floor"]),
                        "class": AS_EXPECTED if ok else WORSE,
                        "why": "" if ok else "passes fell below the no-change floor after application",
                        "applied_on": dec["on"]}
            else:
                scores["if_applied"] = {
                    "class": UNRESOLVABLE,
                    "why": ("not applied by hand before the horizon — the "
                            "counterfactual cannot be observed; recorded, never "
                            "scored as a pass" if not dec else
                            f"decided {dec.get('disposition')} on {dec.get('on')}")}
            row = self._write({"kind": "resolved", "proposal_id": pid,
                               "tick": self.tick, "horizon_tick": r["horizon_tick"],
                               "funnel_at_horizon": {
                                   k: (funnel or {}).get(k) for k in
                                   ("state", "passes_in_window", "judged_in_window",
                                    "toll_gate_share", "statement")},
                               "human_decision": dec.get("disposition") if dec else None,
                               "scores": scores})
            out.append(row)
        return out

    def raise_from(self, *, funnel: Optional[Mapping], plan: Optional[Mapping],
                   hunt_config: Mapping) -> List[dict]:
        gen = generate(funnel=funnel, plan=plan, hunt_config=hunt_config)
        raised = []
        considered = {"kind": "considered", "tick": self.tick,
                      "seen": gen["seen"], "declined": gen["declined"],
                      "raised": [], "not_raised_open": []}
        if gen["raise"]:
            history = state_history(self.root, self.run_on)
            fit = fit_no_change(history)
            floor = sorted(int(h["passes"]) for h in history
                           if h.get("passes") is not None)
            passes_floor = floor[len(floor) // 2] if floor else 0
            for d in gen["raise"]:
                open_id = self.open_for_parameter(d["parameter"])
                if open_id:
                    considered["not_raised_open"].append(
                        {"parameter": d["parameter"], "open_proposal": open_id})
                    continue
                pid = proposal_id(self.run_on, d["parameter"])
                row = {
                    "kind": "raised", "proposal_id": pid,
                    "tick": self.tick, "tick_ordinal": self.tick_ordinal,
                    "horizon_tick": self.tick + HORIZON_DAYS,
                    "horizon_on": (_day(self.run_on) + dt.timedelta(days=HORIZON_DAYS)).isoformat(),
                    "environment": ENVIRONMENT.value, "stage": STAGE,
                    "authority_held": AUTHORITY_HELD.value,
                    "parameter": d["parameter"],
                    "current_value": d["current_value"],
                    "proposed_value": d["proposed_value"],
                    "proposed_config": d["proposed_config"],
                    "dropped_arms": d["dropped_arms"],
                    "cells_per_sweep_freed": d["cells_per_sweep_freed"],
                    "d7_class": d["d7_class"],
                    "basis": d["basis"],
                    "forecasts": {
                        "no_change": dict(fit, head="funnel state at the horizon "
                                                    "if nothing is applied",
                                          pool_probs=uniform(),
                                          horizon_days=HORIZON_DAYS),
                        "if_applied": {
                            "head": "passes in the window at the horizon, if "
                                    "applied by hand before it",
                            "claim": "no pass is lost: passes_in_window >= the "
                                     "median of the fitted history",
                            "passes_floor": passes_floor,
                            "basis": (f"median passes_in_window over {len(floor)} "
                                      "measured day(s) (derived from data); the "
                                      "dropped arms found nothing, so the claim "
                                      "is that their budget was not load-bearing"),
                            "scored_only_if": "a `decided` row with disposition "
                                              "applied_by_hand dated on or before "
                                              "the horizon",
                        },
                    },
                    "their_route": ("none: the hunt directive has no counterparty; "
                                    "§25's their-route is declared unmeasurable "
                                    "for a research-directive proposal, as line 8 "
                                    "declared it for a cell"),
                    "how_to_decide": "python scripts/proposal_decide.py --id "
                                     f"{pid} --disposition applied|refused --by "
                                     "<name> --on <date> --note <the act>",
                }
                self._write(row)
                raised.append(row)
                considered["raised"].append(pid)
        self._write(considered)
        return raised

    def campaign_row(self, *, resolved: Sequence[Mapping],
                     raised: Sequence[Mapping]) -> dict:
        rep = summarise(self.rows)
        return self._write({"kind": "campaign", "tick": self.tick,
                            "tick_ordinal": self.tick_ordinal,
                            "resolved_now": [r["proposal_id"] for r in resolved],
                            "raised_now": [r["proposal_id"] for r in raised],
                            "totals": rep["totals"], "skill": rep["skill"],
                            "classes": rep["classes"]})


# ---------------------------------------------------------------- report

def summarise(rows: Sequence[Mapping]) -> dict:
    raised = [r for r in rows if r.get("kind") == "raised"]
    resolved = [r for r in rows if r.get("kind") == "resolved"]
    offered = [r for r in rows if r.get("kind") == "offered"]
    decided: Dict[str, dict] = {}
    for r in rows:
        if r.get("kind") == "decided":
            decided[r["proposal_id"]] = r
    resolved_ids = {r["proposal_id"] for r in resolved}
    open_ids = [r["proposal_id"] for r in raised if r["proposal_id"] not in resolved_ids]
    m, p = [], []
    classes: Dict[str, Dict[str, int]] = {"no_change": {}, "if_applied": {}}
    for r in resolved:
        s = r.get("scores") or {}
        nc = s.get("no_change") or {}
        if nc.get("brier") is not None and nc.get("pool_brier") is not None:
            m.append(float(nc["brier"]))
            p.append(float(nc["pool_brier"]))
        for head in classes:
            c = (s.get(head) or {}).get("class")
            if c:
                classes[head][c] = classes[head].get(c, 0) + 1
    skill = (1.0 - (sum(m) / len(m)) / (sum(p) / len(p))) if m and sum(p) else None
    return {
        "totals": {
            "raised": len(raised), "open": len(open_ids),
            "resolved": len(resolved),
            "refused_by_gate": sum(1 for o in offered
                                   if o.get("event") == ADAPTIVE_PROPOSAL_REFUSED),
            "applied_by_gate": sum(1 for o in offered if o.get("applied")),
            "decided_by_hand": {
                APPLIED_BY_HAND: sum(1 for d in decided.values()
                                     if d.get("disposition") == APPLIED_BY_HAND),
                REFUSED_BY_HAND: sum(1 for d in decided.values()
                                     if d.get("disposition") == REFUSED_BY_HAND)},
            "considered": sum(1 for r in rows if r.get("kind") == "considered"),
        },
        "open_ids": open_ids,
        "skill": {"no_change": (round(skill, 4) if skill is not None else None),
                  "n_scored": len(m)},
        "classes": classes,
    }


def record_report(record_path) -> dict:
    """What the nightly reads: the totals, the open proposals with their
    horizons, the last considered reason, and calibration on the
    no-change head against the uniform baseline."""
    rows = _jsonl(record_path)
    rep = summarise(rows)
    raised = {r["proposal_id"]: r for r in rows if r.get("kind") == "raised"}
    rep["open"] = [{"proposal_id": pid, "parameter": raised[pid].get("parameter"),
                    "horizon_on": raised[pid].get("horizon_on"),
                    "raised_on": raised[pid].get("run_on")}
                   for pid in rep["open_ids"]]
    considered = [r for r in rows if r.get("kind") == "considered"]
    rep["last_considered"] = considered[-1] if considered else None
    rep["last_run_on"] = max((r.get("run_on") or "" for r in rows), default=None)
    return rep


def past_horizon_unresolved(rep: Mapping, today: str) -> List[str]:
    """Open proposals whose horizon has passed — the loop has not run a
    sweep since, or the seam failed; the nightly's AMBER condition."""
    t = _day(today)
    return [o["proposal_id"] for o in rep.get("open", [])
            if o.get("horizon_on") and _day(o["horizon_on"]) < t]
