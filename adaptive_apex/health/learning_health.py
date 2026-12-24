"""H32 learning health + H33 recurrence escalation. Build step 14 — last
by dependency, not importance: both consume history the earlier steps
produce.

H32: nine learners, five questions each — improving, disciplined, not
overfitting, not frozen, forgets correctly. Nothing before this said PER
LEARNER whether it learns well (spec basis: monitored by four checkers
indirectly).

H33: findings counted by class on a control chart; a class recurring past
its limit escalates from 'fix this instance' to 'fix the process', with
the process root named. The first template (the unified change template as
a pre-commit refusal) shipped at step 3; this module is the chart and the
escalation rule for every OTHER recurring class.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Dict, List, Optional, Sequence, Tuple

from .ledger import CheckReceipt
from adaptive_apex.governance import jsonl_rows as _jsonl_rows  # CL-672

#: The nine learners, verbatim from the spec.
LEARNERS = (
    "fabric attention index & router credits",
    "bucket parameters (P-R33 thresholds)",
    "tier budget (R-CL-14)",
    "edge map regime weights",
    "family conventions",
    "tester channel authority",
    "allocator slot-score weights",
    "owner calibration (Train)",
    "goal contract versions",
)


@dataclass(frozen=True)
class LearnerObservation:
    """One boundary's worth of evidence about one learner."""
    learner: str
    run_on: str
    vindication_trend_up: Optional[bool]    #: vs no-learning counterfactual; None = unmeasured.
    updates_off_boundary: int               #: Any > 0 is chasing.
    planted_live_gap_widening: Optional[bool]  #: None = unmeasured.
    phases_unchanged_with_evidence: int     #: 2+ with evidence pending = frozen.
    forgetting_inside_band: Optional[bool]  #: None = unmeasured.
    #: H58 (v9, 2026-09-09, amend-forward with default): can this
    #: learner's promoted updates be reversed? None = unmeasured;
    #: False is a finding in itself, not merely a bad grade.
    revocable: Optional[bool] = None


def learner_receipts(obs: LearnerObservation) -> List[CheckReceipt]:
    """The five questions, one receipt each. Unmeasured -> SKIPPED (honest),
    never GREEN. Discipline is the nightly check; the rest are boundary."""
    if obs.learner not in LEARNERS:
        raise ValueError(f"unknown learner {obs.learner!r} — the nine are "
                         "enumerated; an unlisted learner is a finding")
    rs: List[CheckReceipt] = []

    def r(q, outcome, detail):
        rs.append(CheckReceipt(
            run_on=obs.run_on, checker="DOUBLE_LOOP", component_no=50,
            component_label="Harness itself",
            question_id=f"H32.{obs.learner.split()[0]}.{q}",
            outcome=outcome, seed=None,
            inputs_note=f"learner={obs.learner}", detail=detail))

    # disciplined: every update at a boundary from matured inputs; any
    # other update = chasing, RED (the raw verdict; ladder gates estate).
    if obs.updates_off_boundary > 0:
        r("disciplined", "RED",
          f"{obs.updates_off_boundary} update(s) off-boundary = chasing")
    else:
        r("disciplined", "GREEN", "all updates at boundaries")

    if obs.vindication_trend_up is None:
        r("improving", "SKIPPED", "counterfactual unmeasured")
    else:
        r("improving", "GREEN" if obs.vindication_trend_up else "AMBER",
          "trend vs no-learning counterfactual "
          + ("up" if obs.vindication_trend_up else "not up"))

    if obs.planted_live_gap_widening is None:
        r("not_overfitting", "SKIPPED", "planted/live gap unmeasured")
    elif obs.planted_live_gap_widening:
        r("not_overfitting", "AMBER",
          "planted-world score and live agreement diverging = learned the "
          "test (AMBER now, RED if it persists)")
    else:
        r("not_overfitting", "GREEN", "planted and live move together")

    if obs.phases_unchanged_with_evidence >= 2:
        r("not_frozen", "AMBER",
          f"unchanged {obs.phases_unchanged_with_evidence} phases with "
          "evidence pending = frozen")
    else:
        r("not_frozen", "GREEN", "weights move when evidence crosses")

    if obs.forgetting_inside_band is None:
        r("forgets_correctly", "SKIPPED", "rotation band unmeasured")
    else:
        r("forgets_correctly",
          "GREEN" if obs.forgetting_inside_band else "AMBER",
          "forgetting rate vs measured input rotation")

    # REVOCABLE column (H58, v9 step 27): a learner whose updates cannot
    # be reversed is a finding in itself — AMBER here, and the caller
    # raises the H58 finding line beside it.
    if obs.revocable is None:
        r("revocable", "SKIPPED", "revocation path unmeasured")
    else:
        r("revocable", "GREEN" if obs.revocable else "AMBER",
          "promoted updates reversible per H58"
          if obs.revocable else
          "updates CANNOT be reversed — irrevocable learning is a "
          "finding in itself (H58)")
    return rs


def lesson_word(receipts: Sequence[CheckReceipt]) -> str:
    """One word per learner for the Crew page, minimum across questions."""
    if any(r.outcome == "RED" for r in receipts):
        return "failing"
    if any(r.outcome == "AMBER" for r in receipts):
        return "watch"
    if all(r.outcome == "SKIPPED" for r in receipts):
        return "not graded"
    return "fine"


# --------------------------------------------------------------------------
# H33: recurrence escalation.
# --------------------------------------------------------------------------

#: Recurrence limit per finding class per window before escalation.
#: CHOSEN A PRIORI as 3 in a 4-week window: one is an incident, two is a
#: coincidence under watch, three is a pattern — and 3 matches the storm
#: budget's weekly scale so neither mechanism starves the other.
#: Provisional; the control chart re-rules it from measured class rates.
RECURRENCE_LIMIT = 3


@dataclass(frozen=True)
class Escalation:
    finding_class: str
    count: int
    process_root: str
    proposed_fix: str


#: Known process roots, from the spec's other_examples — the escalation
#: NAMES the root; adoption of the fix is a separate act (gap register).
PROCESS_ROOTS = {
    "stale_locator": ("matrix regeneration not bound to the commit hook",
                      "bind traceability-matrix regeneration to the commit "
                      "hook (fix class C)"),
    "chasing_update": ("boundary check outside the learner's write path",
                       "move the boundary check into the learner's write "
                       "path (fix class C)"),
    "false_alarm": ("suite recall decayed",
                    "quarantine the suite and re-measure its mutation "
                    "recall (fix class R)"),
    "code_ahead_of_spec": ("acts not carrying spec+tests+record together",
                           "widen the unified change template's enforced "
                           "scope (fix class G — ruling required)"),
    # Escalated 2026-09-08 after the 4th occurrence (kc4 event pairs,
    # telemetry shapes, published: hashes, bucket version-as-name):
    "schema_assumed_not_sampled": (
        "analyzers meeting real stores for the first time in production",
        "every log-derived analyzer runs against the LIVE repo inside "
        "the suite (first-contact test, fix class C — applied same day)"),
}


#: the ruled information-increment floor (hunt_config.reask_min_new_bars,
#: ruled 2026-09-07) — read from its owner; this value stands only when the
#: config cannot be read, and the receipt names the floor it used
REASK_FLOOR_RULED = 21


def _reask_floor(root: str) -> int:
    import os as _os
    p = _os.path.join(root, "config", "hunt_config.yaml")
    try:
        import yaml as _yaml
        v = (_yaml.safe_load(open(p, encoding="utf-8")) or {}).get("reask_min_new_bars")
        return int(v) if v is not None else REASK_FLOOR_RULED
    except (OSError, ValueError, TypeError):
        return REASK_FLOOR_RULED


def _max_new_bars(cell: str, since: str, on: str):
    """The MOST bars a cell's interval can have produced between two dates —
    a round-the-clock market, an upper bound — so "fewer than the floor"
    holds for every venue. None for an interval it cannot read."""
    import datetime as _dt
    import re as _re
    m = _re.search(r"(\d+)\s*([mhdw])$", cell.strip())
    if not m:
        return None
    n, u = int(m.group(1)), m.group(2)
    minutes = n * {"m": 1, "h": 60, "d": 1440, "w": 10080}[u]
    try:
        days = (_dt.date.fromisoformat(on) - _dt.date.fromisoformat(since)).days
    except ValueError:
        return None
    return days * 1440 / minutes


#: F02 / CL-1140: the trailing windows over which `H32.creation.improving` asks
#: whether the focus arms' NEW finds fell below what their own earlier rate
#: predicts. A doubling ladder of two, four and eight weeks, chosen a priori as
#: scales (one is too short to see a stall at today's find rate, one too long to
#: see a recent one). Disclosed: the live plan ledger was measured at all three
#: before this was written (2026-12-21: 14d p=0.56, 28d p=0.18, 56d p=3.9e-6).
IMPROVING_WINDOWS_DAYS = (14, 28, 56)
#: F283 / CL-1656 (session A2, 2026-12-24): the reason both H32 "improving" receipts give when they
#: would have read GREEN. No arm of creation runs without the learner, so no pass of either check is
#: evidence that learning helps (R-CL1652-1's gate: grading focus against its own residual reads WORKS
#: in 0.125 to 0.245 of worlds where learning cannot help). GREEN returns only with a no-learning
#: control's verdict (CL-1652).
UNMEASURED_IMPROVING = ("UNMEASURED - waiting on: a no-learning control (CL-1652, "
                        "research/R-CL1652-1-learning-efficacy.md); no arm runs without the learner")
#: One-sided lower control limit: the Shewhart three-sigma tail (0.00135),
#: chosen a priori, Bonferroni-divided over the windows actually measured.
IMPROVING_ALPHA = 0.00135


def _poisson_cdf(k: int, mean: float) -> float:
    """P(X <= k) for X ~ Poisson(mean), summed in log space."""
    import math
    if mean <= 0:
        return 1.0
    total, term = 0.0, math.exp(-mean)
    for i in range(k + 1):
        if i:
            term *= mean / i
        total += term
    return min(total, 1.0)


def _improving_trend(plans, newest, focus):
    """(outcome, detail) for H32.creation.improving (F02 / CL-1140).

    The spec asks that the vindication metric trend up against its no-learning
    counterfactual on a control chart. The shadow slice cannot be that
    counterfactual here: it is chosen by the same yields it is compared with,
    so focus beats it whenever any find exists, and the check read GREEN on all
    430 plan rows while the focus find rate halved. This asks instead whether
    the focus arms' finds in each trailing window fell below the lower control
    limit of their own earlier rate, a test a stall CAN fail. AMBER names the
    worst window. A window whose counters went backwards is named, never graded.
    """
    import datetime as _dt

    def on(p):
        try:
            return _dt.date.fromisoformat(str(p.get("run_on"))[:10])
        except ValueError:
            return None

    def counts(p):
        arms = p.get("arms") or {}
        looks = sum(int((arms.get(a) or {}).get("looks") or 0) for a in focus)
        finds = sum(int((arms.get(a) or {}).get("finds") or 0) for a in focus)
        return looks, finds

    d_new = on(newest)
    l1, f1 = counts(newest)
    measured, backwards = [], []
    for w in IMPROVING_WINDOWS_DAYS:
        older = [p for p in plans if d_new and on(p) and on(p) <= d_new - _dt.timedelta(days=w)]
        if not older:
            continue
        base = older[-1]
        l0, f0 = counts(base)
        if l0 <= 0 or f0 <= 0:
            continue
        dl, df = l1 - l0, f1 - f0
        if dl < 0 or df < 0:
            backwards.append(f"{w}d (from plan {base.get('run_on')})")
            continue
        if dl == 0:
            continue
        expected = f0 / l0 * dl
        measured.append((_poisson_cdf(df, expected), w, df, expected, dl, base.get("run_on")))
    if not measured:
        why = ("UNMEASURED - waiting on: a plan row at least 14 days older than the newest "
               "with finds on the focus arms")
        if backwards:
            why += "; the focus look or find counter went backwards over " + ", ".join(backwards)
        return "SKIPPED", why
    limit = IMPROVING_ALPHA / len(measured)
    worst = min(measured)
    p, w, df, expected, dl, base_on = worst
    line = "; ".join(f"{m[1]}d {m[2]} find(s) in {m[4]} looks against {m[3]:.1f} expected (p={m[0]:.2g})"
                     for m in sorted(measured, key=lambda m: m[1]))
    if p < limit:
        return "AMBER", (f"the focus arms' find rate fell below the lower control limit of its own "
                         f"earlier rate over {w} days (since plan {base_on}: {df} find(s) in {dl} looks "
                         f"against {expected:.1f} expected, p={p:.2g} < {limit:.2g}); {line}")
    return "GREEN", (f"the focus arms' new finds sit within the lower control limit of their own "
                     f"earlier rate at every window (limit {limit:.2g}): {line}")


def analyze_creation_learning(run_on: str, root: str = ".",
                              ) -> Tuple[List[CheckReceipt], Dict[str, object]]:
    """H32 for the creation loop, MEASURED from its own logs (built
    2026-09-07 on operator instruction; first measurements the same day):

    * forgets_correctly — exact-spec re-ask rate: registrations whose
      (family, cell, basis) triple already exists are redundant questions
      the loop forgot it asked (the addendum-141 defect class, measured
      continuously instead of caught once). Redundant re-asks also
      inflate the trial count the deflation hurdle reads, so they tax
      every GENUINE candidate.
    * not_frozen — exploration: first-seen cells per day. A loop grinding
      known cells at full budget while new-cell discovery sits at zero is
      frozen in the practical sense whatever its weights do.
    * improving — pass yield against effort: zero passes across the
      window with a static family mix means allocation is not redirecting
      on failure evidence.
    * disciplined (2026-09-19, charter C3) - MEASURED from the hunt
      allocation plans (data/loop_state/bg_hunt_allocation.jsonl): the
      R-CL-14 tier split is the creation loop's learned parameter; a
      change between consecutive plan rows INSIDE one phase is an
      off-boundary update = chasing, RED with the count. Focus, budget
      and class mix are measured throughput re-derived each tick by
      design and are not graded.
    * improving (2026-09-19, charter C3) - MEASURED from the newest plan
      row: finds per look on the FOCUS arms against the SHADOW arms
      (P-R5's pre-registered slice is the no-learning counterfactual the
      spec names). Zero finds on both sides is UNMEASURED, named with
      the looks counted - never a grade.
    * not_overfitting - UNMEASURED, named: waiting on a planted-world
      score series beside the resolved-cell series.
    """
    import json as _json
    import os as _os
    from collections import Counter as _Counter

    regs = []
    path = _os.path.join(root, "data/trials/kc4_pool.jsonl")
    if _os.path.exists(path):
        from adaptive_apex.governance import jsonl_rows as _jr
        for r in _jr.rows(path):
            if str(r.get("event", "")).startswith("REGISTERED"):
                regs.append(r)
    receipts: List[CheckReceipt] = []
    stats: Dict[str, object] = {}
    if not regs:
        return receipts, stats

    # WINDOWED to the last 7 recorded days so the verdict tracks CURRENT
    # behaviour — an all-history share would stay red forever after a
    # fix, which is a grudge, not a measurement (2026-09-07 refinement,
    # same day the reask_min_new_bars floor was ruled into hunt config).
    all_days = sorted({str(r.get("date", ""))[:10] for r in regs
                       if r.get("date")})
    window = set(all_days[-7:])
    wregs = [r for r in regs if str(r.get("date", ""))[:10] in window]
    # I58 / CL-109 (2026-10-06; research/R-I58-forgets-correctly.md). A
    # FORGOTTEN re-ask is the SAME question asked again on a LATER day before
    # the ruled floor of new bars could exist — `needs_reask` in the loop's
    # own words. The first form keyed on (family, cell, basis[:200]) and
    # never applied the floor it cites: respawns (a new window under a new
    # id, a counted trial by R-CL-22 — the marker sits past character 200),
    # sibling effects sharing one shape's screen on the same day, and pilots
    # past the floor were all counted (1,127 of 7,590 on 2026-10-06; the
    # blind read found about five plausible). Now: the WHOLE question
    # (trial type, family, cell, the full basis), a LATER day, and a gap in
    # which even the most bars the interval can produce stay under the
    # floor — so a flag is a re-ask that cannot have been a new question.
    floor = _reask_floor(root)
    spec = _Counter((r.get("family"), r.get("instrument_bar_size"),
                     str(r.get("basis"))[:200])
                    for r in wregs if r.get("family"))
    seen_on: Dict[tuple, List[str]] = {}
    redundant = 0
    blind = 0
    for r in sorted(regs, key=lambda r: str(r.get("date", ""))):
        if not r.get("family"):
            continue
        d = str(r.get("date", ""))[:10]
        k = (r.get("trial_type"), r.get("family"), r.get("instrument_bar_size"),
             str(r.get("basis")))
        prior = [p for p in seen_on.get(k, []) if p < d]
        if d in window:
            if d in str(r.get("basis")):
                blind += 1                 # a basis carrying its own date can never repeat
            elif prior:
                most = _max_new_bars(str(r.get("instrument_bar_size", "")), max(prior), d)
                if most is not None and most < floor:
                    redundant += 1
        seen_on.setdefault(k, []).append(d)
    share = (redundant / len(wregs)) if wregs else 0.0
    stats["redundant_reasks"] = redundant
    stats["reask_share"] = round(share, 3)
    stats["reask_floor"] = floor
    stats["reask_unreadable"] = blind
    receipts.append(CheckReceipt(
        run_on=run_on, checker="DOUBLE_LOOP", component_no=23,
        component_label="Trial registry",
        question_id="H32.creation.forgets_correctly",
        outcome="RED" if share > 0.05 else "GREEN", seed=None,
        inputs_note=(f"window={sorted(window)[:1]}..{sorted(window)[-1:]} "
                     f"registrations={len(wregs)} specs={len(spec)}"),
        detail=(f"{redundant} forgotten re-asks in the last {len(window)} "
                f"recorded days ({share:.0%}): the same whole question "
                f"asked again on a later day before {floor} new bars "
                "(hunt_config.reask_min_new_bars, ruled 2026-09-07) could "
                "exist. Same-day repeats (siblings of one shape) and "
                "re-asks past the floor are new questions, not forgetting. "
                f"{blind} registration(s) carry their own date in the basis "
                "and cannot be read for a repeat (UNMEASURED, not zero). "
                "Threshold 5% a priori.")))

    first_seen: Dict[tuple, str] = {}
    for r in sorted(regs, key=lambda r: str(r.get("date", ""))):
        c = (r.get("family"), r.get("instrument_bar_size"))
        if all(c) and c not in first_seen:
            first_seen[c] = str(r.get("date", ""))[:10]
    days = sorted({str(r.get("date", ""))[:10] for r in regs
                   if r.get("date")})[-4:]
    new_recent = sum(1 for d in first_seen.values() if d in days)
    total_recent = sum(1 for r in regs if str(r.get("date", ""))[:10] in days)
    stats["new_cells_last4d"] = new_recent
    stats["registrations_last4d"] = total_recent
    rate = (new_recent / total_recent) if total_recent else None
    # Freeze floor 1% — derived from this pool's own healthy days
    # (2026-08-28..09-01: 143-248 new cells on 1,300-6,100 registrations,
    # 4-11%), set two orders below them. Grade D, dataset named;
    # provisional. The first binary version (new==0) passed a 1-in-6,757
    # day as "still exploring" — corrected the same run.
    frozen = rate is not None and rate < 0.01
    stats["exploration_rate"] = round(rate, 5) if rate is not None else None
    receipts.append(CheckReceipt(
        run_on=run_on, checker="DOUBLE_LOOP", component_no=20,
        component_label="Edge screen",
        question_id="H32.creation.not_frozen",
        outcome="AMBER" if frozen else "GREEN", seed=None,
        inputs_note=f"window_days={days}",
        detail=(f"exploration: {new_recent} first-seen cells against "
                f"{total_recent} registrations over the last {len(days)} "
                f"recorded days ({(rate or 0):.2%} vs 4-11% on the pool's "
                "own healthy days; freeze floor 1%) — "
                + ("re-grinding known cells at full budget: frozen in "
                   "practice" if frozen else "new cells still opening"))))
    # --- the three questions this analyzer left SILENT until 2026-09-19
    # (charter C3, research/R-C3-learner-cards.md): named or measured,
    # never absent - the discipline the fabric and tester analyzers
    # already follow.
    plans = []
    ppath = _os.path.join(root, "data/loop_state/bg_hunt_allocation.jsonl")
    if _os.path.exists(ppath):
        with open(ppath, encoding="utf-8") as fh:
            for line in _jsonl_rows.lines(fh):
                if line.strip():
                    try:
                        p = _json.loads(line)
                    except _json.JSONDecodeError:
                        continue
                    if isinstance(p, dict) and p.get("kind") == "plan":
                        plans.append(p)

    def cr(q, outcome, detail, note, component=(23, "Trial registry")):
        receipts.append(CheckReceipt(
            run_on=run_on, checker="DOUBLE_LOOP", component_no=component[0],
            component_label=component[1],
            question_id=f"H32.creation.{q}", outcome=outcome, seed=None,
            inputs_note=note, detail=detail))

    if not plans:
        cr("disciplined", "SKIPPED",
           "UNMEASURED - waiting on: hunt allocation plan rows "
           "(data/loop_state/bg_hunt_allocation.jsonl absent or empty)",
           "named")
        cr("improving", "SKIPPED",
           "UNMEASURED - waiting on: hunt allocation plan rows carrying "
           "focus and shadow arms (bg_hunt_allocation.jsonl absent or "
           "empty)", "named", (20, "Edge screen"))
    else:
        off = []
        for prev, cur in zip(plans, plans[1:]):
            if (prev.get("phase") == cur.get("phase")
                    and prev.get("tier_split") != cur.get("tier_split")):
                off.append(f"{cur.get('run_on')}#{cur.get('tick_ordinal')}")
        stats["tier_split_off_boundary_updates"] = len(off)
        phases = sorted({str(p.get("phase")) for p in plans})
        cr("disciplined", "RED" if off else "GREEN",
           (f"{len(off)} off-boundary update(s) of the R-CL-14 tier split "
            f"inside a phase (first at plan {off[0]}) = chasing" if off else
            f"the R-CL-14 tier split held inside its phase across "
            f"{len(plans)} plan rows (phases {phases}); a split may change "
            "only at a phase boundary (rule: spec H32 disciplined)"),
           f"plans={len(plans)} phases={phases}")
        newest = plans[-1]
        arms = newest.get("arms") or {}
        focus = [a for a in (newest.get("focus") or []) if a in arms]
        shadow = [a for a in ((newest.get("shadow") or {}).get("arms")
                              or []) if a in arms]

        def _yield(names):
            looks = sum(int((arms[a] or {}).get("looks") or 0)
                        for a in names)
            finds = sum(int((arms[a] or {}).get("finds") or 0)
                        for a in names)
            return looks, finds, (finds / looks if looks else None)
        fl, ff, fy = _yield(focus)
        sl, sf, sy = _yield(shadow)
        stats["focus_finds"], stats["shadow_finds"] = ff, sf
        if ff + sf == 0 or fy is None or sy is None:
            cr("improving", "SKIPPED",
               "UNMEASURED - waiting on: a find on either arm (0 finds over "
               f"{fl} looks on {len(focus)} focus arm(s) and {sl} looks on "
               f"{len(shadow)} shadow arm(s); plan {newest.get('run_on')})",
               f"plan_run_on={newest.get('run_on')}", (20, "Edge screen"))
        else:
            outcome, detail = _improving_trend(plans, newest, focus)
            if outcome == "GREEN":
                # F283 / CL-1656 (session A2): the self-control can catch a stall (AMBER) and
                # cannot show learning, so its pass is UNMEASURED, never GREEN, until a
                # no-learning control runs (CL-1652, research/R-CL1652-1-learning-efficacy.md).
                outcome = "SKIPPED"
                detail = (UNMEASURED_IMPROVING + "; the stall check found no stall: " + detail)
            cr("improving", outcome,
               detail + f". Recorded, not graded: focus {fy:.5f} ({ff}/{fl}) "
               f"vs shadow {sy:.5f} ({sf}/{sl}) finds per look - circular by "
               "construction, since the plan puts an arm in the shadow set "
               "exactly when its yield is at or below the pool's (CL-1140)",
               f"plan_run_on={newest.get('run_on')}", (20, "Edge screen"))
    cr("not_overfitting", "SKIPPED",
       "UNMEASURED - waiting on: a planted-world score series beside the "
       "resolved-cell series (bg_predictions.jsonl carries the live side "
       "only; the MC gate is run by hand, not stored per boundary)",
       "named", (20, "Edge screen"))
    return receipts, stats


#: F183 / CL-718: the marker a challenge row decided by comparator d carries
#: (focus_allocator writes it; ledger note 13089836).
D_ERA_MARKER = "comparator d"


def shadow_eras(rows) -> Dict[str, object]:
    """Split the fabric ledger's shadow rows at the first challenge decided
    by comparator d (F183 / CL-718). Returns {"a": (challenges, promotions),
    "d": (challenges, promotions) or None, "since": the first d row's
    occurred_at or None}. File order is the record's order; a promotion is
    in the era of the rows before it."""
    a = [0, 0]
    d = None
    since = None
    for x in rows:
        ev = x.get("event")
        if ev == "SHADOW_CHALLENGE":
            if d is None and D_ERA_MARKER in str(x.get("findings") or ""):
                d, since = [0, 0], x.get("occurred_at")
            (d if d is not None else a)[0] += 1
        elif ev == "SHADOW_PROMOTION":
            (d if d is not None else a)[1] += 1
    return {"a": tuple(a), "d": tuple(d) if d is not None else None,
            "since": since}


#: The fabric's own progress store: one row a cycle, carrying either
#: `presence_records` (the refresh wrote the map) or `presence_refresh_error`.
FABRIC_PROGRESS = "data/prospecting/loop_progress.jsonl"


def presence_refresh_receipt(run_on: str, root: str = ".") -> CheckReceipt:
    """H32.fabric.presence_fresh (F10 / CL-1155, 2026-12-10): did the fabric's
    LAST presence refresh write the map? `scripts/loop_fabric.py` catches the
    refresh's exception and writes it on the cycle's row as
    `presence_refresh_error`, which no monitor read (audit R16, W08.02: 874
    of 2,425 rows carried it), so three outages ran for days to weeks with
    the presence map frozen (CL-459, CL-839, CL-1155). RED when the newest
    cycle that tried a refresh failed, naming how many cycles in a row and
    since which day; GREEN when it wrote; SKIPPED when no cycle tried."""
    import json as _json
    import os as _os
    path = _os.path.join(root, FABRIC_PROGRESS)
    tried = []
    if _os.path.exists(path):
        with open(path, encoding="utf-8") as fh:
            for line in _jsonl_rows.lines(fh):
                try:
                    row = _json.loads(line)
                except _json.JSONDecodeError:
                    continue
                if not isinstance(row, dict):
                    continue
                if "presence_refresh_error" in row:
                    tried.append((False, row))
                elif "presence_records" in row:
                    tried.append((True, row))

    def rc(outcome, detail, note):
        return CheckReceipt(
            run_on=run_on, checker="DOUBLE_LOOP", component_no=8,
            component_label="Attention index",
            question_id="H32.fabric.presence_fresh", outcome=outcome,
            seed=None, inputs_note=note, detail=detail)

    if not tried:
        return rc("SKIPPED", "UNMEASURED — waiting on: a fabric cycle that "
                  "tried a presence refresh", FABRIC_PROGRESS)
    run = 0
    for ok, _ in reversed(tried):
        if ok:
            break
        run += 1
    if run == 0:
        return rc("GREEN", f"the last presence refresh wrote the map "
                  f"(cycle of {tried[-1][1].get('cycle_on')})",
                  f"{FABRIC_PROGRESS} cycles={len(tried)}")
    first = tried[-run][1]
    return rc("RED", f"the presence refresh FAILED on the last {run} "
              f"cycle(s), since the cycle of {first.get('cycle_on')}: the "
              "presence map is frozen and the fabric's odds and targeting "
              "stop learning from creation's outcomes; newest error: "
              f"{tried[-1][1].get('presence_refresh_error')}"[:600],
              f"{FABRIC_PROGRESS} cycles={len(tried)}")


def analyze_fabric_learning(run_on: str, root: str = ".",
                            ) -> Tuple[List[CheckReceipt], Dict[str, object]]:
    """H32 for the fabric's learners (attention index & router credits;
    bucket parameters), measured from the fabric ledger's own events —
    wired 2026-09-08 on operator instruction, same discipline as the
    creation analyzer: measured or NAMED-unmeasured, never defaulted.

    * IMPROVING — *(dated correction 2026-12-24, F283 / CL-1656, session A2: the
      next sentence is wrong. Since focus became MVT-chosen the shadow is the arms
      at or below the pool average, the residual of the index's own choice, so it
      is no counterfactual (research/R-CL1652-1-learning-efficacy.md step 1). A
      win now reads SKIPPED, UNMEASURED with that reason; a loss stays AMBER.)*
      ~~the shadow mechanism IS the no-learning counterfactual
      the spec demands:~~ SHADOW_CHALLENGE pits a random/shadow allocation
      against the learned index; a SHADOW_PROMOTION means the learned
      index LOST. Incumbent win share is the vindication measurement.
      Floor: the index should beat its shadow more than half the time —
      a learner losing to random is not learning (a priori; the same
      >0.5 logic as M-R2's precision floor, nothing new chosen).
    * NOT_FROZEN — INDEX_VALUE motion: values identical across the last
      three recorded days (the estate's three-count) = frozen.
    * DISCIPLINED — at most one FOCUS_DECISION per patch per tick (the
      ledger's own tick suffixes), and bucket membership recut versions
      accrue no faster than boundaries (bucket_cut_v1's own version).
    * NOT_OVERFITTING / FORGETS_CORRECTLY — unmeasured until matured
      find outcomes and a measured rotation series exist; NAMED.
    """
    import json as _json
    import os as _os
    from collections import Counter as _Counter, defaultdict as _dd

    receipts: List[CheckReceipt] = []
    stats: Dict[str, object] = {}
    receipts.append(presence_refresh_receipt(run_on, root))
    path = _os.path.join(root, "data/prospecting/fabric_ledger.jsonl")
    if not _os.path.exists(path):
        return receipts, stats
    rows = []
    with open(path, encoding="utf-8") as fh:
        for line in _jsonl_rows.lines(fh):
            if line.strip():
                try:
                    rows.append(_json.loads(line))
                except _json.JSONDecodeError:
                    continue

    def r(q, outcome, detail, note):
        receipts.append(CheckReceipt(
            run_on=run_on, checker="DOUBLE_LOOP", component_no=8,
            component_label="Attention index",
            question_id=f"H32.fabric.{q}", outcome=outcome, seed=None,
            inputs_note=note, detail=detail))

    # improving: incumbent vs shadow.
    challenges = [x for x in rows if x.get("event") == "SHADOW_CHALLENGE"]
    promotions = [x for x in rows if x.get("event") == "SHADOW_PROMOTION"]
    if not challenges:
        r("improving", "SKIPPED", "UNMEASURED — waiting on: shadow "
          "challenges (the no-learning counterfactual has not run)",
          "fabric_ledger")
    else:
        # F183 / CL-718: from the first challenge decided by comparator d,
        # "the index lost" means a different quantity, so the verdict reads
        # the d era alone and the (a) era is reported beside it, never
        # pooled with it.
        era = shadow_eras(rows)
        if era["d"] is None:
            ch_n, pr_n, tail = len(challenges), len(promotions), ""
        else:
            ch_n, pr_n = era["d"]
            a_ch, a_pr = era["a"]
            a_win = (1.0 - a_pr / a_ch) if a_ch else None
            tail = ("; comparator d since " + str(era["since"])
                    + "; (a) era before it: "
                    + (f"{a_win:.0%} of {a_ch} ({a_pr} promotions)"
                       if a_win is not None else "no challenge"))
        win = 1.0 - pr_n / ch_n
        stats["shadow_challenges"] = ch_n
        stats["incumbent_win_share"] = round(win, 3)
        # F283 / CL-1656 (session A2): beating the residual of its own MVT choice is not
        # evidence of learning, so a win reads UNMEASURED, never GREEN; losing (AMBER) stays.
        r("improving", "SKIPPED" if win > 0.5 else "AMBER",
          (UNMEASURED_IMPROVING + "; the shadow is the arms at or below the pool average "
           "(hunt_allocation.focus_and_shadow), so beating it is not a control: "
           if win > 0.5 else "")
          + f"learned index beat its shadow in {win:.0%} of "
          f"{ch_n} challenges ({pr_n} promotions)" + tail
          + ("" if win > 0.5 else " — losing to a shadow more often than "
             "not is not learning"),
          f"challenges={ch_n}")

    # not_frozen: index motion across the last three recorded days.
    by_day: Dict[str, list] = _dd(list)
    for x in rows:
        if x.get("event") == "INDEX_VALUE" and x.get("occurred_at"):
            by_day[str(x["occurred_at"])[:10]].append(
                round(float(x.get("expected_value") or 0.0), 6))
    days = sorted(by_day)[-3:]
    if len(days) < 3:
        r("not_frozen", "SKIPPED", "UNMEASURED — fewer than three "
          "recorded index days", f"days={len(days)}")
    else:
        sigs = {tuple(sorted(by_day[d])) for d in days}
        frozen = len(sigs) == 1
        r("not_frozen", "AMBER" if frozen else "GREEN",
          ("index values IDENTICAL across the last three days — the "
           "learner is not moving on new evidence" if frozen else
           f"index values moved across {days[0]}..{days[-1]}"),
          f"days={days}")

    # disciplined: one focus decision per patch per tick + bucket recuts.
    per_tick: Dict[tuple, int] = {}
    for x in rows:
        if x.get("event") == "FOCUS_DECISION":
            eid = str(x.get("entry_id", ""))
            tick = eid.split("-focus-")[0]
            patch = eid.split("-focus-")[-1]
            per_tick[(patch, tick)] = per_tick.get((patch, tick), 0) + 1
    doubled = [k for k, n in per_tick.items() if n > 1]
    cut = None
    cut_path = _os.path.join(root, "data/prospecting/bucket_cut_v1.json")
    if _os.path.exists(cut_path):
        with open(cut_path, encoding="utf-8") as fh:
            cut = _json.load(fh)
    problems = []
    if doubled:
        problems.append(f"{len(doubled)} patch-ticks with more than one "
                        "focus decision")
    if cut is not None:
        # The real store's version is a NAME ("ebkt-v1", found on first
        # live run 2026-09-08 when int() broke on it): count the numeric
        # tail when one exists; a non-numeric single version is one cut.
        import re as _re
        m = _re.search(r"(\d+)$", str(cut.get("version", "1")))
        if m and int(m.group(1)) > 2:
            problems.append(f"bucket cut at version "
                            f"{cut.get('version')} — recuts accruing "
                            "faster than boundaries is chasing (one "
                            "phase has run)")
    r("disciplined", "GREEN" if not problems else "RED",
      "; ".join(problems) or
      "one focus decision per patch per tick; bucket membership recut "
      "only at its boundary",
      f"focus_ticks={len(per_tick)} cut_version="
      f"{cut.get('version') if cut else None}")

    r("not_overfitting", "SKIPPED", "UNMEASURED — waiting on: matured "
      "find outcomes vs the fabricsim planted reference", "named")
    r("forgets_correctly", "SKIPPED", "UNMEASURED — waiting on: measured "
      "input-rotation series (P-R14 derivation)", "named")
    return receipts, stats


def analyze_tester_learning(run_on: str, root: str = ".",
                            ) -> Tuple[List[CheckReceipt], Dict[str, object]]:
    """H32 for the tester's learner (channel authority), from the verdict
    surfaces. With zero matured verdicts the honest verdicts are:
    DISCIPLINED measurable now (no authority may have moved — any
    promotion/demotion in t2_status with matured N = 0 everywhere would
    be an off-evidence move, RED); the rest NAMED-unmeasured until
    verdicts mature."""
    import json as _json
    import os as _os
    import re as _re

    receipts: List[CheckReceipt] = []
    stats: Dict[str, object] = {}
    path = _os.path.join(root, "data/tester/t2_status.json")
    if not _os.path.exists(path):
        return receipts, stats
    with open(path, encoding="utf-8") as fh:
        t2 = _json.load(fh)

    def r(q, outcome, detail, note):
        receipts.append(CheckReceipt(
            run_on=run_on, checker="DOUBLE_LOOP", component_no=41,
            component_label="Promotion judge",
            question_id=f"H32.tester.{q}", outcome=outcome, seed=None,
            inputs_note=note, detail=detail))

    states = {sid: st.get("state") for sid, st in
              (t2.get("status") or {}).items()}
    ns = []
    for st in (t2.get("status") or {}).values():
        m = _re.search(r"n=(\d+)", str(st.get("why", "")))
        if m:
            ns.append(int(m.group(1)))
    max_n = max(ns) if ns else 0
    moved = [sid for sid, s in states.items()
             if s in ("PROMOTED", "LIVE", "RAMPING", "DEMOTED")]
    stats["max_matured_n"] = max_n
    stats["authority_moves"] = len(moved)
    if moved and max_n < 20:
        r("disciplined", "RED",
          f"authority MOVED ({moved}) while every candidate's n sits "
          f"below the matured floor (max n={max_n} < 20) — movement "
          "without matured evidence is chasing (M-R2/M-R3)",
          f"moves={moved}")
    else:
        r("disciplined", "GREEN",
          f"no authority movement without matured evidence "
          f"(moves={len(moved)}, max n={max_n} vs floor 20/30)",
          f"states={sorted(set(states.values()))}")

    for q, waiting in (("improving", "matured verdict outcomes (M-R1 "
                        "horizons not yet reached)"),
                       ("not_overfitting", "planted-vs-matured channel "
                        "agreement series"),
                       ("not_frozen", "a matured update rule crossing "
                        "(nothing has matured to move on)"),
                       ("forgets_correctly", "channel authority history "
                        "across phases")):
        r(q, "SKIPPED", f"UNMEASURED — waiting on: {waiting}", "named")
    return receipts, stats


def escalate(class_counts: Dict[str, int],
             limit: int = RECURRENCE_LIMIT) -> List[Escalation]:
    """Classes past the limit escalate from instance to process, with the
    process root NAMED. An unknown class escalates with root 'unmapped' —
    visible, so the map grows rather than the class hiding."""
    out = []
    for cls, n in sorted(class_counts.items()):
        if n >= limit:
            root, fix = PROCESS_ROOTS.get(
                cls, ("unmapped process root — name it before fixing",
                      "map the class to a process root first"))
            out.append(Escalation(cls, n, root, fix))
    return out


# --------------------------------------------------------------------------
# H41 (v8, build step 19): escalation levels 3 and 4.
# --------------------------------------------------------------------------

#: The four-level ladder (H41's ruled text over v2.1 ss40-41):
#: L1 first occurrence -> local fix; L2 recurrence -> systemic analysis
#: (the escalate() above — H33, process fix); L3 repeated recurrence ->
#: ARCHITECTURAL analysis (a CAPABILITY review opens: the component may be
#: insufficient, misplaced, overloaded, poorly interfaced — G7/G9/G10);
#: L4 persistent recurrence -> META-CAPABILITY analysis (does the estate
#: lack the capability to fix this class at all — G12).
#:
#: THRESHOLDS ARE UNMEASURED BY RULING (H41: "proposed from the H33
#: control charts once they hold enough history"). These are DECLARED
#: PRIORS, marked, chosen a priori as multiples of the existing
#: RECURRENCE_LIMIT so the ladder nests (3 / 6 / 12 in the window) —
#: every emission below carries the provisional label until the charts
#: re-rule them.
L2_LIMIT = RECURRENCE_LIMIT          # 3 — existing H33, unchanged
L3_LIMIT_PROVISIONAL = 2 * RECURRENCE_LIMIT    # 6, prior
L4_LIMIT_PROVISIONAL = 4 * RECURRENCE_LIMIT    # 12, prior

#: v2.1 s44 as ruled in H41: rising remediation load in ONE component
#: triggers L3 directly, regardless of class counts. Prior: strictly more
#: open work orders than the WIP cap of 8 concentrated on one component
#: means the agent queue cannot drain it — marked provisional.
REMEDIATION_LOAD_L3_PRIOR = 8


@dataclass(frozen=True)
class LevelEscalation:
    finding_class: str
    level: int                   #: 2, 3, or 4.
    count: int
    analysis: str                #: What opens at this level.
    gap_classes: Tuple[str, ...]  #: The G-classes the review considers.
    provisional_note: str


def escalate_multilevel(class_counts: Dict[str, int],
                        component_open_orders: Optional[Dict[int, int]] = None,
                        ) -> List[LevelEscalation]:
    """H41: each class escalates to the HIGHEST level its count clears —
    one entry per class (the levels nest; emitting all three would triple
    the same evidence). L2 keeps H33's process-fix semantics via
    ``escalate()``; this function adds the architectural levels above it.
    ``component_open_orders`` (component_no -> open work orders) feeds the
    s44 remediation-load trigger, which opens L3 for the component
    regardless of class counts."""
    note = ("thresholds PROVISIONAL (H41: unmeasured until the H33 charts "
            f"hold enough history; priors L3={L3_LIMIT_PROVISIONAL} "
            f"L4={L4_LIMIT_PROVISIONAL} in the window)")
    out: List[LevelEscalation] = []
    for cls, n in sorted(class_counts.items()):
        if n >= L4_LIMIT_PROVISIONAL:
            out.append(LevelEscalation(
                cls, 4, n,
                "META-CAPABILITY analysis: does the estate lack the "
                "capability to fix this class at all",
                ("G12",), note))
        elif n >= L3_LIMIT_PROVISIONAL:
            out.append(LevelEscalation(
                cls, 3, n,
                "ARCHITECTURAL analysis: the component may be "
                "insufficient, misplaced, overloaded, or poorly "
                "interfaced — a CAPABILITY-checker review is opened",
                ("G7", "G9", "G10"), note))
        elif n >= L2_LIMIT:
            out.append(LevelEscalation(
                cls, 2, n,
                "systemic analysis (H33): process fix, root named",
                (), note))
    for comp, load in sorted((component_open_orders or {}).items()):
        if load > REMEDIATION_LOAD_L3_PRIOR:
            out.append(LevelEscalation(
                f"component:{comp}", 3, load,
                "ARCHITECTURAL analysis: rising remediation load "
                "concentrated on one component (s44 trigger) — the "
                "component, not the finding classes, is the subject",
                ("G7", "G9", "G10"),
                f"load trigger PROVISIONAL (prior: > "
                f"{REMEDIATION_LOAD_L3_PRIOR} open orders, the WIP cap)"))
    return out


def escalation_receipts(run_on: str,
                        escalations: Sequence[LevelEscalation],
                        ) -> List[CheckReceipt]:
    """L3/L4 emissions ride the CAPABILITY lens (the review they open is
    that checker's); L2 stays on DOUBLE_LOOP where H33 has always lived.
    Nothing here freezes — a review is a work order."""
    out = []
    for esc in escalations:
        checker = "CAPABILITY" if esc.level >= 3 else "DOUBLE_LOOP"
        out.append(CheckReceipt(
            run_on=run_on, checker=checker, component_no=50,
            component_label="Harness itself",
            question_id=f"H41.L{esc.level}.{esc.finding_class[:40]}",
            outcome="AMBER", seed=None,
            inputs_note=f"count={esc.count}; {esc.provisional_note}",
            detail=(f"L{esc.level}: {esc.finding_class} at {esc.count} — "
                    f"{esc.analysis}"
                    + (f" (classes {', '.join(esc.gap_classes)})"
                       if esc.gap_classes else ""))))
    return out
