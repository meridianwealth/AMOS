"""The forward stage's standing judge — what acts on a PASSED strategy after
the creation judge may no longer touch it (fault CL-150, cluster F50,
`CR-FORWARD-JUDGE`).

**THE GAP, NAMED BEFORE THE BUILD (R3).** From 2026-10-08 a cell whose
verdict of record is PASSED is never re-judged on held-out data — *"its later
life is the forward stage's monitoring"* (CL-140 (b), addendum 643). The
ruled forward route was already written down: T-R7 (*"demote on one alarm,
promote only on the full gate"*), T-R11 (*"it does NOT re-verify edge"*) and
T-R14 (*"when the running score falls with NO F28 dial crossed, the edge lab
re-checks fresh data for the edge itself ... edge absent -> genuine decay ->
retire"*) of the ratified testing-loop spec v3 — confirmed as governing by
Hussain on 2026-10-08 (addendum 651, *"taking your recommendation"*).
`promotion_judge.judge_promotion` implements those verdicts and NOTHING
CALLED IT: the T2 station (`scripts/t2_live_run.py`, run every tester cycle
by `scripts/loop_tester.py`) imports only the T1 -> T2 gate, and the decay
monitor files lessons that no consumer turns into a state change. What the
system did in the gap's absence: a pass was permanent in practice.

WHAT THIS MODULE DOES THAT NO CHECK REQUIRES
============================================
It ASSEMBLES the judge's inputs from the stores that actually hold them and
says, per strategy, which inputs exist — so a verdict of `hold` can never be
read as "judged and healthy" when it means "could not be asked":

* **T-R7, the dial channels.** A dial is crossed when the decay monitor's
  router (R-CL-12, `research/forward_feedback.attribute`) filed a REAL lesson
  whose cause is `"<dial> crossed"`. The dial CUSUMs `judge_promotion` also
  reads are **not computable at T1** and are passed as EMPTY with that
  reason on the record — paper charges the declared cost by construction, so
  the shortfall channel measures the ruler (`t2_live_run._paper_fills_bps`'s
  own words), execution delay is the simulator's constant, and no live
  regime-lag telemetry exists (`testing/forward_intake.py`). Empty is
  "unmeasured", never "in control".
* **R-CL-16, the stop-out.** `testing/stopout_distance.stopout_for_leg` over
  the strategy's paper equity path, ONE point per bar
  (`testing/forward_exposure.bar_path`). Only a `measured` limit with
  negative room is a breach; `unmeasured` and `refused` never are.
* **T-R14, the discriminator.** Asked only when the router routed the
  strategy to decay with no dial crossed (`ROUTE_DECAY`) AND the strategy has
  an F28 profile. The edge check is INJECTED (`edge_check`), and its
  three-valued answer is respected: only `ABSENT` reaches
  `discriminate_decay(edge_present=False)`. **`UNDECIDED` is never absent**
  — that conflation would retire on missing data, the exact failure the
  router itself refuses (`ForwardFeedbackRefused`).
* **T-R11.** No returns-only signal places a verdict. The running score's
  fall is a TRIGGER for T-R14's question, never an answer to it.

A strategy whose creation pass row carries no `f28` block (every pass before
2026-09-18) has no dials: T-R7 and T-R14 cannot be asked of it and the record
says so. The dials are NOT rebuilt: the spec's documentation contract reads
*"everything ... is written HERE, at decision time — reconstruction after the
fact is not a record"*. The stop-out channel needs no profile and still runs.

THE STAGE RECORD
================
`data/tester/stage_events.jsonl`, append-only, one row per state change —
`demote`, `retire`, `reinstate` — keyed so a cause acts ONCE (a dial crossed
for ten days files ten lessons and demotes once). The folded stage defaults
to `T1`: every admitted strategy runs T0 + T1 permanently (T-R15).
Promotion T1 -> T2 stays the T2 station's gate and is never placed here, so
there is one writer per decision.

Self-resolved readings (addendum 477's delegation; PROVISIONAL until
Hussain's confirm), each stated where it acts:

* `R-F50-1` RE-ENTRY. A T1 -> T0 demotion is lifted only when the lesson that
  caused it is CLOSED by `decay_monitor.resolve_lesson` (implemented, or
  declined with a reason), and the T2 gate's evidence clock restarts at the
  reinstatement day. Basis: T-R7 *"promote only on the full gate"*; T0's own
  exit (*"judged passed in a batch"*) is already held by the verdict of
  record, which addenda 642/643 forbid re-judging — so the one unmet
  condition is the cause itself.
* `R-F50-2` EFFECT. Demotion and retirement act at the T2 station (it
  refuses the strategy and names the event); T1 paper keeps stepping as an
  observation. Basis: T-R15 (*"all passed strategies run T0+T1
  permanently"*), T-R2 (the permanent twin), and addendum 643's measurement
  that *"no policy separates a lucky pass from a real one inside three
  years"* — the observation is what would ever show a retirement wrong, and
  at T1 it costs no capital. A retired strategy is never reinstated: it may
  return *"only as a new spawn (R-CL-20)"*.

DETERMINISM: no clock (the cycle day is a parameter), no randomness; the
stop-out resampler is seeded by its own module.
"""

from __future__ import annotations

import json
import re
from dataclasses import dataclass, field
from pathlib import Path
from typing import Callable, Dict, List, Mapping, Optional, Sequence, Tuple

from adaptive_apex.research.forward_feedback import ROUTE_DECAY
from adaptive_apex.testing.promotion_judge import (
    PrecisionResult, Verdict, discriminate_decay, judge_promotion)

JUDGE_VERSION = "forward_judge v1 (F50, 2026-10-08)"

#: The stage every admitted strategy holds until an event moves it (T-R15).
DEFAULT_STAGE = "T1"

#: The router's causal dials, by the cause string `attribute` writes.
_DIAL_CAUSE = re.compile(r"^(cost|delay|parameter|regime_lag) crossed$")

#: The two router causes that send a strategy to T-R14's question —
#: `attribute` routes both to ROUTE_DECAY, and T-R14 (a later, more specific
#: ruling than the failure_attribution table's "retire") inserts the edge
#: check between that route and any retirement.
DECAY_CAUSES = frozenset({"none crossed, score fell",
                          "drawdown outside envelope, no dial crossed"})

#: The dial-CUSUM threshold. T-R5 revised ratifies *"h calibrated
#: numerically to a chosen in-control run length"* and CHOOSES NONE; that
#: number decides how often a healthy strategy is demoted on noise, so it is
#: the sitting's, never this module's (the CL-150 diagnosis note,
#: `research/R-CL150-forward-demote-retire-wiring.md`, classified it so, and
#: this build agrees). The CUSUM leg is therefore NOT WIRED: h is infinite,
#: no channel can cross it, and every verdict row says why. The dial-CROSSED
#: leg of T-R7 needs no new number — its thresholds are each strategy's own
#: F28 dials, recorded at creation.
CUSUM_H = float("inf")
CUSUM_UNRULED = ("no in-control run length is ruled (T-R5 revised chooses "
                 "none): the dial-CUSUM leg of T-R7 is not wired, h = inf")

#: The three answers T-R14's edge check may give. Only ABSENT retires.
EDGE_PRESENT, EDGE_ABSENT, EDGE_UNDECIDED = "PRESENT", "ABSENT", "UNDECIDED"

CUSUM_NOT_COMPUTABLE_AT_T1 = (
    "dial CUSUMs not computable at T1: paper charges the declared cost by "
    "construction (the shortfall channel measures the ruler), execution delay "
    "is the simulator's, and no live regime-lag telemetry exists — empty is "
    "unmeasured, never in control; the channels become measurable at T2's "
    "first real fills")


class ForwardJudgeMisuse(Exception):
    """The judge was handed something it must not act on."""


# ------------------------------------------------------------ the record

@dataclass(frozen=True)
class StageState:
    stage: str = DEFAULT_STAGE
    retired: bool = False
    since: Optional[str] = None           # day of the last event
    open_cause: Optional[str] = None      # the lesson id holding a demotion
    evidence_since: Optional[str] = None  # R-F50-1: T2's clock restart


def fold_stages(events: Sequence[Mapping]) -> Dict[str, StageState]:
    """The stage record folded forward, in file order (append-only)."""
    out: Dict[str, StageState] = {}
    for e in events:
        sid = e["strategy_id"]
        cur = out.get(sid, StageState())
        kind = e["event"]
        if cur.retired:
            continue                       # retirement is terminal (R-CL-20)
        if kind == "retire":
            out[sid] = StageState(stage="retired", retired=True, since=e["on"],
                                  open_cause=e.get("cause_ref"),
                                  evidence_since=cur.evidence_since)
        elif kind == "demote":
            out[sid] = StageState(stage=e["stage_after"], since=e["on"],
                                  open_cause=e.get("cause_ref"),
                                  evidence_since=cur.evidence_since)
        elif kind == "reinstate":
            out[sid] = StageState(stage=e["stage_after"], since=e["on"],
                                  open_cause=None, evidence_since=e["on"])
        else:
            raise ForwardJudgeMisuse(f"unknown stage event {kind!r}")
    return out


def event_id(kind: str, strategy_id: str, cause_ref: str) -> str:
    """One cause acts once: the id is the act, the strategy and the cause."""
    return f"{kind}|{strategy_id}|{cause_ref}"


# ------------------------------------------------------------- the inputs

@dataclass(frozen=True)
class StrategyEvidence:
    """Everything the stores say about one strategy this cycle."""
    strategy_id: str
    has_profile: bool
    open_lessons: Tuple[Mapping, ...]          # REAL, routed by this strategy
    equity_path: Tuple[float, ...]             # one point per bar
    stopout: Optional[Mapping] = None          # stopout_for_leg's record
    edge: Optional[Mapping] = None             # the injected edge check


def _dial_lessons(lessons: Sequence[Mapping]) -> List[Mapping]:
    return [l for l in lessons if _DIAL_CAUSE.match(str(l.get("cause", "")))]


def _decay_lessons(lessons: Sequence[Mapping]) -> List[Mapping]:
    return [l for l in lessons if str(l.get("cause", "")) in DECAY_CAUSES]


@dataclass(frozen=True)
class Judgement:
    strategy_id: str
    verdict: Verdict
    asked: Mapping                 # which ruled questions could be asked
    events: Tuple[Mapping, ...] = field(default_factory=tuple)

    def as_record(self) -> dict:
        v = self.verdict
        return {"strategy_id": self.strategy_id, "verdict": v.verdict,
                "stage_after": v.stage_after,
                "channels_fired": list(v.channels_fired),
                "reason": v.reason, "amber": list(v.amber),
                "asked": dict(self.asked),
                "events": [e["event_id"] for e in self.events]}


def judge_one(ev: StrategyEvidence, state: StageState, *, on: str,
              closed_lessons: frozenset = frozenset()) -> Judgement:
    """One strategy, its own record, the ruled verdicts. Pure."""
    sid = ev.strategy_id
    h = CUSUM_H
    asked = {"cusum": CUSUM_NOT_COMPUTABLE_AT_T1 + "; " + CUSUM_UNRULED}
    hold_precision = PrecisionResult(
        False, 0, float("inf"), float("nan"),
        "promotion is the T2 station's gate (t2_promotion_gate), never this "
        "judge's — one writer per decision")

    if state.retired:
        v = Verdict("retire", "retired", (), "retired on "
                    f"{state.since} ({state.open_cause}); terminal — returns "
                    "only as a new spawn (R-CL-20)")
        return Judgement(sid, v, {"retired": True})

    # R-CL-16 — needs no profile.
    so = ev.stopout or {}
    breached = (so.get("status") == "measured"
                and isinstance(so.get("room"), (int, float))
                and so["room"] < 0)
    asked["stopout"] = (f"{so.get('status', 'absent')}: "
                        f"{str(so.get('basis', 'no equity path'))[:160]}")

    dials_crossed: List[str] = []
    decay_route = None
    dial_lessons: List[Mapping] = []
    if not ev.has_profile:
        asked["t_r7"] = asked["t_r14"] = (
            "NOT ASKABLE: no F28 profile on the creation pass row (passes "
            "before 2026-09-18 recorded doors as PASSED/FAILED only); the "
            "spec forbids rebuilding a decision-time record after the fact")
    else:
        dial_lessons = _dial_lessons(ev.open_lessons)
        dials_crossed = sorted({_DIAL_CAUSE.match(l["cause"]).group(1)
                                for l in dial_lessons})
        asked["t_r7"] = (f"{len(dial_lessons)} open dial lesson(s)"
                         if dial_lessons else "no dial crossed on the record")
        decay = _decay_lessons(ev.open_lessons)
        if not decay or dial_lessons:
            asked["t_r14"] = ("not triggered: " + (
                "a dial is crossed, so T-R7 governs" if dial_lessons else
                "the router has not routed this strategy to decay"))
        else:
            edge = ev.edge or {"state": EDGE_UNDECIDED,
                               "basis": "no edge check supplied"}
            state_e = edge.get("state")
            if state_e not in (EDGE_PRESENT, EDGE_ABSENT, EDGE_UNDECIDED):
                raise ForwardJudgeMisuse(
                    f"{sid}: edge check answered {state_e!r}; only PRESENT, "
                    "ABSENT and UNDECIDED are answers")
            asked["t_r14"] = (f"triggered by {decay[-1]['lesson_id']} "
                              f"({decay[-1]['cause']}); edge check "
                              f"{state_e}: {str(edge.get('basis'))[:200]}")
            if state_e == EDGE_ABSENT:
                decay_route = dict(discriminate_decay(
                    edge_present=False, capture=None, prior_capture=None))
                decay_route["cause_ref"] = decay[-1]["lesson_id"]
            elif state_e == EDGE_PRESENT:
                decay_route = dict(discriminate_decay(
                    edge_present=True, capture=None, prior_capture=None))
            # UNDECIDED: no route — never passed on as absent.

    stage = state.stage if state.stage in ("T0", "T1", "T2", "T3") else "T1"
    v = judge_promotion(stage=stage, dial_cusums={}, h=h,
                        dials_crossed=dials_crossed,
                        stopout_breached=breached,
                        precision=hold_precision, full_gate_met=False,
                        returns_cusum=None, decay_route=decay_route)

    events: List[Mapping] = []
    if v.verdict == "retire":
        cause = ("stopout|" + str(so.get("limit"))) if breached else \
            str((decay_route or {}).get("cause_ref"))
        events.append(_event("retire", sid, on, stage, "retired", cause, v))
    elif v.verdict == "demote":
        first = dial_lessons[0]["lesson_id"]
        if state.open_cause is None and stage != "T0":
            events.append(_event("demote", sid, on, stage, v.stage_after,
                                 first, v))
        else:
            v = Verdict("hold", stage, v.channels_fired,
                        f"already demoted to {stage} on {state.since} "
                        f"({state.open_cause}); a further alarm does not "
                        "re-demote below T0", v.amber)
    elif state.stage == "T0" and state.open_cause is not None:
        if state.open_cause in closed_lessons and not dials_crossed:
            v = Verdict("hold", "T1", (),
                        f"R-F50-1: the demoting lesson {state.open_cause} is "
                        "closed and no dial is crossed — reinstated to T1; "
                        "the T2 evidence clock restarts today", v.amber)
            events.append(_event("reinstate", sid, on, "T0", "T1",
                                 state.open_cause, v))
        else:
            v = Verdict("hold", "T0", v.channels_fired,
                        f"demoted on {state.since}; held at T0 until "
                        f"{state.open_cause} is closed (R-F50-1)", v.amber)
    return Judgement(sid, v, asked, tuple(events))


def _event(kind, sid, on, before, after, cause, v: Verdict) -> dict:
    return {"event_id": event_id(kind, sid, str(cause)), "event": kind,
            "strategy_id": sid, "on": on, "stage_before": before,
            "stage_after": after, "cause_ref": str(cause),
            "channels_fired": list(v.channels_fired), "reason": v.reason,
            "judge": JUDGE_VERSION}


# --------------------------------------------------------- the stores

def _jsonl(path) -> List[dict]:
    p = Path(path)
    if not p.exists():
        return []
    out = []
    for line in p.read_text(encoding="utf-8").splitlines():
        if line.strip():
            try:
                out.append(json.loads(line))
            except ValueError:
                continue
    return out


def _lessons_by_strategy(lessons_rows: Sequence[Mapping],
                         resolution_rows: Sequence[Mapping] = ()
                         ) -> Tuple[Dict[str, List[Mapping]], frozenset]:
    """Open REAL lessons per strategy, and the set of closed lesson ids.

    A lesson closes in EITHER of two stores, and both are live: a
    `RESOLUTION` row appended to the lessons ledger by
    `decay_monitor.resolve_lesson` (an accountable act, implemented or
    declined with a reason), or a row in `data/forward/lesson_resolutions.
    jsonl` written by `testing/lesson_resolution.py` when the cause's own rule
    holds on a later record. Reading one and not the other would hold a
    demotion open on a lesson the estate has closed."""
    folded = _fold_lessons_rows(lessons_rows) if lessons_rows else {}
    closed = {str(r["lesson_id"]) for r in resolution_rows
              if r.get("lesson_id")}
    by: Dict[str, List[Mapping]] = {}
    for lid, row in folded.items():
        if row.get("resolved") or lid in closed:
            closed.add(lid)
            continue
        if row.get("kind") != "REAL":
            continue          # a placeholder exercises the pipe, never a verdict
        by.setdefault(str(row.get("strategy_id")), []).append(row)
    return by, frozenset(closed)


def _append_jsonl(path, row: Mapping) -> None:
    p = Path(path)
    p.parent.mkdir(parents=True, exist_ok=True)
    with p.open("a", encoding="utf-8") as fh:
        fh.write(json.dumps(row, ensure_ascii=False) + "\n")


def _fold_lessons_rows(rows: Sequence[Mapping]) -> Dict[str, dict]:
    """`decay_monitor._fold_lessons` over rows already read (same rule)."""
    folded: Dict[str, dict] = {}
    for row in rows:
        if row.get("event") == "RESOLUTION":
            base = folded.get(row.get("lesson_id"))
            if base is not None:
                base.update(resolved=True, resolution=row.get("resolution"))
        elif "lesson_id" in row:
            folded[row["lesson_id"]] = dict(row)
    return folded


def run_cycle(repo, *, on: str,
              edge_check: Optional[Callable[[Mapping], Mapping]] = None,
              events_path=None, verdicts_path=None,
              write: bool = True) -> dict:
    """One judge pass over the tester registry; appends new stage events.

    `edge_check(registry_row) -> {"state", "basis", ...}` is T-R14's fresh
    data question; None means it is not wired and every T-R14 trigger reads
    UNDECIDED with that reason. Idempotent by event id."""
    from adaptive_apex.testing.forward_exposure import bar_path
    from adaptive_apex.testing.forward_intake import profiles_from_passes
    from adaptive_apex.testing.stopout_distance import stopout_memo

    repo = Path(repo)
    events_path = Path(events_path or repo / "data" / "tester" /
                       "stage_events.jsonl")
    registry = _jsonl(repo / "data" / "tester" / "registry.jsonl")
    passes = _jsonl(repo / "data" / "loop_state" / "bg_passes.jsonl")
    profiles, _ = profiles_from_passes(passes)
    lessons, closed = _lessons_by_strategy(
        _jsonl(repo / "data" / "forward" / "lessons.jsonl"),
        _jsonl(repo / "data" / "forward" / "lesson_resolutions.jsonl"))
    t1_rows = _jsonl(repo / "data" / "tester" / "t1_state.jsonl")
    existing = _jsonl(events_path)
    seen = {e["event_id"] for e in existing}
    states = fold_stages(existing)

    out = {"on": on, "judge": JUDGE_VERSION, "strategies": {},
           "events_written": [], "counts": {}}
    new_events: List[Mapping] = []
    for row in registry:
        sid = row["strategy_id"]
        path = tuple(e for _, e in bar_path(t1_rows, sid))
        own = tuple(lessons.get(sid, ()))
        triggered = any(str(l.get("cause")) in DECAY_CAUSES for l in own)
        edge = None
        if triggered and sid in profiles:
            if edge_check is None:
                edge = {"state": EDGE_UNDECIDED,
                        "basis": "T-R14's edge check is not wired"}
            else:
                try:
                    edge = dict(edge_check(row))
                except Exception as exc:          # noqa: BLE001
                    edge = {"state": EDGE_UNDECIDED,
                            "basis": f"edge check raised "
                                     f"{type(exc).__name__}: {exc}"[:200]}
        ev = StrategyEvidence(
            strategy_id=sid, has_profile=sid in profiles, open_lessons=own,
            equity_path=path,
            stopout=stopout_memo(sid, list(path)) if path else None,
            edge=edge)
        j = judge_one(ev, states.get(sid, StageState()), on=on,
                      closed_lessons=closed)
        rec = j.as_record()
        if edge is not None:
            rec["edge_check"] = edge
        out["strategies"][sid] = rec
        for e in j.events:
            if e["event_id"] not in seen:
                new_events.append(e)
                seen.add(e["event_id"])
    if write and new_events:
        events_path.parent.mkdir(parents=True, exist_ok=True)
        with events_path.open("a", encoding="utf-8") as fh:
            for e in new_events:
                fh.write(json.dumps(e, ensure_ascii=False) + "\n")
    out["events_written"] = [e["event_id"] for e in new_events]
    # CL-162: decay is learned from CONFIRMED decay. A T-R14 retirement files
    # the router's decay lesson (`prospecting.boundary_learning` counts it);
    # a falling score alone no longer does (`decay_monitor.ROUTE_T_R14`).
    if write:
        lessons_path = repo / "data" / "forward" / "lessons.jsonl"
        for e in new_events:
            if e["event"] == "retire" and \
                    "running_score_floor" in e["channels_fired"]:
                _append_jsonl(lessons_path, {
                    "lesson_id": f"RETIRED-{e['event_id']}", "kind": "REAL",
                    "date": on, "source": f"forward_judge:{e['event_id']}",
                    "strategy_id": e["strategy_id"],
                    "cause": "T-R14: fresh-data edge check reads ABSENT",
                    "statement": (f"[REAL] {e['strategy_id']}: retired under "
                                  f"T-R14 ({e['cause_ref']}) -> required "
                                  f"response: {ROUTE_DECAY}"),
                    "response_route": ROUTE_DECAY, "resolved": False})
    out["verdicts_written"] = (write_verdicts(
        verdicts_path or repo / "data" / "tester" / "telemetry.jsonl",
        out["strategies"], states, on=on,
        acted={e["strategy_id"]: e["event_id"] for e in new_events})
        if write else 0)
    tally: Dict[str, int] = {}
    for r in out["strategies"].values():
        tally[r["verdict"]] = tally.get(r["verdict"], 0) + 1
    out["counts"] = tally
    out["not_askable"] = sorted(
        sid for sid, r in out["strategies"].items()
        if str(r["asked"].get("t_r7", "")).startswith("NOT ASKABLE"))
    return out


THRESHOLDS_IN_FORCE = {
    "t_r7_dials": "each strategy's own F28 dials, recorded at creation "
                  "(router R-CL-12: first dial crossed names the cause)",
    "t_r7_cusum": CUSUM_UNRULED,
    "stopout": "R-CL-16 limit via stopout_distance (measured only above the "
               "ruled 30-informative-observation floor)",
    "t_r14": "forward_edge_check: anytime-valid upper bound below the "
             "registered-cost SESOI -> ABSENT; alpha 0.05 one-sided",
    "judge": JUDGE_VERSION,
}


def write_verdicts(path, records: Mapping[str, Mapping],
                   states: Mapping[str, StageState], *, on: str,
                   acted: Optional[Mapping[str, str]] = None) -> int:
    """Correction 2's verdict ledger (`telemetry_store.write_verdict`): the
    day's FIRST cycle writes one row per strategy — `hold` included, because
    a calibration loop that sees only the verdicts that fired has no
    denominator (the CL-150 diagnosis note's R3 test, adopted) — and a later
    cycle of the same day writes again ONLY for a strategy that ACTED in it.

    `acted` maps a strategy to the id of the NEW stage event this cycle
    wrote for it. ~~one row per strategy per DATA DAY; a strategy that
    already holds a verdict row for `on` is skipped~~ — struck 2026-10-09,
    CL-169: that rule lost every demotion or retirement decided after the
    day's first hourly cycle (the act moved the stage record and never
    reached the ledger). Now an act whose verdict differs from the day's
    last row appends a row carrying `supersedes` (its predecessor's verdict
    and batch id, and why), batch id `FJ-<day>-<event id>`, so the raw
    ledger keeps both decisions and the last row per strategy-day is the
    day's verdict. **A hold never supersedes**: the cycle after an act reads
    `hold` (already demoted) and must not overwrite the act — the break
    test's case, planted in `scripts/mc_f50_forward_judge.py`. An identical
    re-verdict appends nothing, so the hourly cycle never stacks rows.

    `states` are the PRE-CYCLE stages, so a row carries the stage the
    decision was taken AT; a strategy already retired before this cycle
    writes nothing further (terminal)."""
    from adaptive_apex.testing.telemetry_store import read_shape, write_verdict
    acted = dict(acted or {})
    last: Dict[Tuple[str, str], Mapping] = {}
    for r in read_shape(path, "verdict"):
        last[(str(r.get("strategy_id")), str(r.get("decided_on")))] = r
    n = 0
    for sid, rec in records.items():
        st = states.get(sid, StageState())
        if st.retired:
            continue
        prev = last.get((sid, on))
        supersedes = None
        batch_id = f"FJ-{on}"
        if prev is not None:
            if sid not in acted or prev.get("verdict") == rec["verdict"]:
                continue
            supersedes = {
                "previous_verdict": prev.get("verdict"),
                "previous_batch_id": prev.get("batch_id"),
                "why": (f"stage event {acted[sid]} was decided after this "
                        f"day's {prev.get('verdict')} row was written; the "
                        f"act is the day's verdict (CL-169)")}
            batch_id = f"FJ-{on}-{acted[sid]}"
        stage = st.stage if st.stage in ("T0", "T1", "T2", "T3") else "T1"
        write_verdict(path, strategy_id=sid, decided_on=on, stage=stage,
                      verdict=rec["verdict"],
                      channels_fired=rec["channels_fired"],
                      evidence={"asked": rec["asked"],
                                "edge_check": rec.get("edge_check")},
                      thresholds_in_force=THRESHOLDS_IN_FORCE,
                      batch_id=batch_id, reason=rec["reason"],
                      supersedes=supersedes)
        n += 1
    return n


def stage_of(repo, strategy_id: str, *, events_path=None) -> StageState:
    """The T2 station's read: the folded stage for one strategy."""
    repo = Path(repo)
    p = events_path or repo / "data" / "tester" / "stage_events.jsonl"
    return fold_stages(_jsonl(p)).get(strategy_id, StageState())
