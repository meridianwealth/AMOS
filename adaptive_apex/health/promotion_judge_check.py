"""Component 41, "Promotion judge" — the four lenses re-pointed at the JUDGE'S
OWN RECORD (fault CL-163, cluster F20-HEALTH-ESTATE).

THE GAP, NAMED BEFORE THE BUILD (R3). Component 41's four questions (v10
master, components.41) ask about the promotion judge — *"Four verdicts by
construction cases? Demote on one alarm; promote on full gate only? ... Never
ranks peers"*, *"Verdicts issued when evidence crosses lines (same day,
measurement lane)?"*, *"Every verdict in the ledger with thresholds in
force?"*, *"Verdict vindication (once matured)"* — and runbook 13 routes
*"Verdict ledger empty at boundary"* to Q41. Every one of the four was wired
to `data/tester/t2_status.json`, the T1 -> T2 promotion GATE's outcomes
(`monitors.WIRINGS[41]` was a copy of component 39's row). Measured
2026-10-09 on the harness ledger: `Q41.C1` GREEN on 47 of 47 nights, `Q41.G1`
47 of 47, while the judge had no caller for the first 45 of them; `Q41.P1`
went AMBER 19 times on an XmR chart of the GATE's holding count, raised under
the judge's name. What the estate did in the gap's absence: it reported the
gate's population as "N verdicts", so a judge that never ran and a judge that
works read the same.

WHAT THIS MODULE READS — three records the judge's own code says must agree:

* the VERDICT LEDGER — `shape == "verdict"` rows of `data/tester/
  telemetry.jsonl`, written by `forward_judge.write_verdicts` through
  `telemetry_store.write_verdict`, one per strategy per data day, hold
  included. Read by STREAMING the whole file: the shared `_telemetry` reader
  keeps the first 20,000 rows and the store held 20,504 on 2026-10-09 with
  every verdict row in the tail.
* the STAGE RECORD — `data/tester/stage_events.jsonl` (demote / retire /
  reinstate), the judge's acts. Absent means no act yet (T-R15: every
  admitted strategy holds T1).
* the T2 STATUS — `data/tester/t2_status.json`, where R-F50-2 says a demotion
  or retirement ACTS (the station refuses the strategy).

WHAT EACH LENS ASKS, AND WHICH CLAUSES CAN FAIL. The writer already REFUSES
an unknown verdict, a demote or retire with no channel fired, and a row
without evidence or thresholds (`telemetry_store.write_verdict`). A clause
the writer enforces is GREEN by construction through that writer — CL-163's
own defect — so each such clause is labelled WRITE-ENFORCED in the detail and
none of them carries a lens alone. The clauses that can fail through the real
writer are named CROSS-RECORD:

* CORRECT (`Q41.C1`). (i) KNOWN-ANSWER construction cases run through
  `promotion_judge.judge_promotion`, the expected verdict written from the
  RULED text (T-R7 *"demote on one alarm, promote only on the full gate"*,
  the judge's ruled priority retire > demote > promote > hold, T-R5's
  returns-CUSUM that may never place a verdict) — an oracle independent of
  the code under test, never a second copy of its logic (Knight & Leveson
  1986: independently written versions fail together). (ii) Properties of
  the verdict trace: the forward judge never promotes (promotion is the T2
  gate's — one writer per decision), a fired alarm is held only on a
  strategy already demoted, retirement is terminal, one row per strategy per
  day. (iii) CROSS-RECORD agreement: every act on the stage record has the
  matching verdict on the ledger for that day and the reverse, and every act
  dated before the T2 status's day is reflected there (and the T2 status
  claims no demotion the stage record does not hold).
* ALIVE (`Q41.A1`). The judge ran on the tester loop's newest cycle without
  error and wrote that day's verdicts; the newest verdict day is at most
  `ALIVE_MAX_AGE_DAYS` behind the run; every registered strategy is covered
  on that day; and every OPEN dial lesson on the record was SEEN by that
  day's verdict — read independently of the judge's own lesson fold.
* GROUNDED (`Q41.G1`). Every verdict row carries its strategy, day, stage,
  verdict, reason, evidence, thresholds in force and batch id
  (WRITE-ENFORCED; the spec asks it, so it is asked).
* PRODUCTIVE (`Q41.P1`). Verdict vindication needs a matured non-hold
  verdict and a vindication record; neither exists, so it WAITS with both
  named — never the gate's holding count under the judge's name.

What this does that the check does not require (R3): CL-163 asks only that
the component stop grading another population. This also proves each clause
CAN fail (`scripts/mc_cl163_promotion_judge_check.py` plants every one on
the real writer), and it reads the one cross-record defect the writer does
have: a demotion decided after the day's first hourly cycle is acted on the
stage record and never reaches the verdict ledger (reproduced 2026-10-09;
logged through the fault door, not fixed here).

DETERMINISM: pure reads; the run day is a parameter; no clock, no randomness.
"""

from __future__ import annotations

import inspect
import json
import os
import re
from dataclasses import dataclass
from datetime import date
from typing import Callable, Dict, Iterable, List, Mapping, Optional, \
    Sequence, Tuple
from adaptive_apex.governance import jsonl_rows as _jsonl_rows  # CL-672

GREEN, AMBER, RED, SKIPPED = "GREEN", "AMBER", "RED", "SKIPPED"

TELEMETRY = "data/tester/telemetry.jsonl"
STAGE_EVENTS = "data/tester/stage_events.jsonl"
T2_STATUS = "data/tester/t2_status.json"
PROGRESS = "data/tester/loop_progress.jsonl"
REGISTRY = "data/tester/registry.jsonl"
LESSONS = "data/forward/lessons.jsonl"
RESOLUTIONS = "data/forward/lesson_resolutions.jsonl"

#: The ruled verdicts (`promotion_judge.Verdict`, `telemetry_store.VERDICTS`).
VERDICTS = frozenset({"promote", "hold", "demote", "retire"})

#: Every state `scripts/t2_live_run.py` can write. DERIVED from that file's
#: literals and pinned by `tests/test_cl163_promotion_judge_check.py`, so a
#: new state there fails a test before it reads as "unknown" here.
T2_STATES = frozenset({"REFUSED", "LIVE_ORDER_SUBMITTED", "RETIRED",
                       "DEMOTED", "HOLDING_AT_T1", "READY_AWAITING_LIVE_FLAG",
                       # CL-395 (2026-10-26): a ruled-void id, refused by name
                       "VOID"})

#: The forward judge's own name on every row it writes
#: (`forward_judge.JUDGE_VERSION`, carried as `thresholds_in_force.judge`).
FORWARD_JUDGE = "forward_judge"

#: The channels a retirement may name (`promotion_judge.judge_promotion`:
#: the stop-out, or the T-R14 dead-edge route).
RETIRE_CHANNELS = frozenset({"stopout", "running_score_floor"})

#: ALIVE's staleness bound, in calendar days between the run and the newest
#: verdict day. Chosen a priori from the writer's own contract — one row per
#: strategy per data day, written on the first hourly cycle of the day
#: (`forward_judge.write_verdicts`) — so a nightly run that lands before the
#: day's first cycle sees yesterday's rows (age 1) and nothing healthy is
#: ever older.
ALIVE_MAX_AGE_DAYS = 1

#: GROUNDED's fields (`telemetry_store.write_verdict`'s row; the spec's
#: "with thresholds in force"). `channels_fired` is NOT here: a hold fires
#: nothing, so an empty list is a truth, not a gap.
GROUNDED_FIELDS = ("strategy_id", "decided_on", "stage", "verdict", "reason",
                   "evidence", "thresholds_in_force", "batch_id")

#: The router's dial causes, spelled from `research/forward_feedback`'s
#: vocabulary and read here INDEPENDENTLY of the judge's own fold, so a
#: judge that stopped seeing them cannot blind this check the same way.
_DIAL_CAUSE = re.compile(r"^(cost|delay|parameter|regime_lag) crossed$")
_NO_DIAL_SEEN = "no dial crossed on the record"


@dataclass(frozen=True)
class Finding:
    clause: str          # the clause id, e.g. "X1"
    severity: str        # RED | AMBER
    text: str


def _worst(findings: Sequence[Finding]) -> str:
    if any(f.severity == RED for f in findings):
        return RED
    return AMBER if findings else GREEN


def _day(s) -> Optional[date]:
    try:
        return date.fromisoformat(str(s)[:10])
    except ValueError:
        return None


# ------------------------------------------------------------- the reads

def stream_jsonl(path: str, keep: Callable[[dict], bool] = lambda r: True
                 ) -> Optional[List[dict]]:
    """Every row of a jsonl store, uncapped; None when the file is absent.
    A torn line is skipped, as every reader in the estate does."""
    if not os.path.exists(path):
        return None
    out: List[dict] = []
    with open(path, encoding="utf-8") as fh:
        for line in _jsonl_rows.lines(fh):
            line = line.strip()
            if not line:
                continue
            try:
                row = json.loads(line)
            except ValueError:
                continue
            if isinstance(row, dict) and keep(row):
                out.append(row)
    return out


@dataclass(frozen=True)
class Records:
    """The judge's three records and the evidence the alive lens reads."""
    verdicts: Optional[List[dict]]
    events: List[dict]
    t2: Optional[dict]
    progress: List[dict]
    registry: List[dict]
    lessons: List[dict]
    resolutions: List[dict]


def load(root: str) -> Records:
    j = lambda rel: os.path.join(root, rel)          # noqa: E731
    t2 = None
    if os.path.exists(j(T2_STATUS)):
        try:
            with open(j(T2_STATUS), encoding="utf-8") as fh:
                t2 = json.load(fh)
        except ValueError:
            t2 = None
    return Records(
        verdicts=stream_jsonl(j(TELEMETRY),
                              lambda r: r.get("shape") == "verdict"),
        events=stream_jsonl(j(STAGE_EVENTS)) or [],
        t2=t2,
        progress=stream_jsonl(j(PROGRESS)) or [],
        registry=stream_jsonl(j(REGISTRY)) or [],
        lessons=stream_jsonl(j(LESSONS)) or [],
        resolutions=stream_jsonl(j(RESOLUTIONS)) or [])


# ------------------------------------------- CORRECT (i): known answers

def construction_cases(judge: Optional[Callable] = None) -> List[Finding]:
    """The spec's "four verdicts by construction cases", each expected answer
    written from the RULED text — never computed by the code under test.
    `judge` is injectable so the gate can plant a broken one."""
    from adaptive_apex.testing import promotion_judge as pj
    judge = judge or pj.judge_promotion
    met = pj.PrecisionResult(True, 30, 1.0, 2.0, "met")
    unmet = pj.PrecisionResult(False, 4, float("inf"), 2.0, "below floor")
    ch = pj.DIAL_CHANNELS[0]
    base = dict(stage="T1", dial_cusums={}, h=4.0, dials_crossed=[],
                stopout_breached=False, precision=unmet, full_gate_met=False,
                returns_cusum=None, decay_route=None)
    cases: List[Tuple[str, dict, str, Optional[str]]] = [
        ("one crossed dial demotes (T-R7)", {"dials_crossed": ["cost"]},
         "demote", "T0"),
        ("one CUSUM alarm demotes (T-R7)", {"dial_cusums": {ch: 5.0}},
         "demote", "T0"),
        ("a CUSUM under h places nothing", {"dial_cusums": {ch: 3.0}},
         "hold", "T1"),
        ("the full gate promotes (T-R7)", {"full_gate_met": True,
                                           "precision": met}, "promote", "T2"),
        ("no promotion without precision", {"full_gate_met": True},
         "hold", "T1"),
        ("no promotion without the full gate", {"precision": met},
         "hold", "T1"),
        ("demote outranks promote", {"full_gate_met": True, "precision": met,
                                     "dials_crossed": ["cost"]},
         "demote", "T0"),
        ("the stop-out retires and outranks demote (R-CL-16)",
         {"stopout_breached": True, "dials_crossed": ["cost"]},
         "retire", "retired"),
        ("a dead edge retires (T-R14)",
         {"decay_route": {"route": "retire_dead_edge", "reason": "absent"}},
         "retire", "retired"),
        ("a returns-CUSUM alarm never places a verdict (T-R5)",
         {"returns_cusum": 99.0}, "hold", "T1"),
    ]
    out: List[Finding] = []
    for name, over, want, stage_after in cases:
        try:
            v = judge(**{**base, **over})
            got = (getattr(v, "verdict", None), getattr(v, "stage_after", None))
        except Exception as exc:                      # noqa: BLE001
            got = (f"raised {type(exc).__name__}", None)
        if got != (want, stage_after):
            out.append(Finding("K", RED, f"construction case '{name}': "
                               f"expected {want}->{stage_after}, judge "
                               f"answered {got[0]}->{got[1]}"))
    # "Never ranks peers": structural — the judge takes one strategy's
    # inputs, so there is nothing to rank by. Stated as structure, not proof.
    try:
        params = set(inspect.signature(judge).parameters)
    except (TypeError, ValueError):
        params = set()
    peers = sorted(p for p in params
                   if re.search(r"peer|rank|cohort|others|universe", p))
    if peers:
        out.append(Finding("K", RED, f"the judge takes peer inputs {peers}: "
                           "a verdict could rank one strategy against others"))
    return out


N_CONSTRUCTION_CASES = 10


# ---------------------------------------- CORRECT (ii): the verdict trace

def _is_forward(row: Mapping) -> bool:
    tif = row.get("thresholds_in_force") or {}
    return isinstance(tif, Mapping) and \
        str(tif.get("judge", "")).startswith(FORWARD_JUDGE)


def trace_findings(verdicts: Sequence[Mapping]) -> List[Finding]:
    out: List[Finding] = []
    seen: Dict[Tuple[str, str], int] = {}
    demoted: set = set()
    retired_on: Dict[str, str] = {}
    last: Dict[Tuple[str, str], object] = {}
    for r in sorted(verdicts, key=lambda r: str(r.get("decided_on"))):
        sid, on, v = str(r.get("strategy_id")), str(r.get("decided_on")), \
            r.get("verdict")
        ch = list(r.get("channels_fired") or [])
        # A later same-day row that names the verdict it replaces, and
        # differs from it, is a supersession (CL-169's writer contract) and
        # not a second count; anything else on an already-seen day is.
        sup = r.get("supersedes")
        replaces = isinstance(sup, Mapping) and (sid, on) in last \
            and sup.get("previous_verdict") == last[(sid, on)] \
            and v != last[(sid, on)]
        if not replaces:
            seen[(sid, on)] = seen.get((sid, on), 0) + 1
        last[(sid, on)] = v
        if sid in retired_on and on > retired_on[sid]:
            out.append(Finding("T4", AMBER, f"{sid} has a verdict on {on} "
                               f"after retiring on {retired_on[sid]} — "
                               "retirement is terminal (R-CL-20)"))
        if v not in VERDICTS:
            out.append(Finding("T1", RED, f"{sid} {on}: verdict {v!r} is not "
                               "one of the four ruled verdicts "
                               "[WRITE-ENFORCED]"))
            continue
        if v == "promote" and _is_forward(r):
            out.append(Finding("T2", RED, f"{sid} {on}: the forward judge "
                               "PROMOTED — promotion is the T2 gate's, one "
                               "writer per decision"))
        if v == "demote" and not ch:
            out.append(Finding("T3", RED, f"{sid} {on}: demote with no "
                               "channel fired [WRITE-ENFORCED]"))
        if v == "retire" and not (set(ch) & RETIRE_CHANNELS):
            out.append(Finding("T3", RED, f"{sid} {on}: retire naming "
                               f"{ch or 'no channel'}, not a stop-out or a "
                               "dead edge"))
        if v == "hold" and ch and sid not in demoted \
                and r.get("stage") != "T0":
            out.append(Finding("T5", RED, f"{sid} {on}: alarm {ch} fired "
                               "and the verdict was hold on a strategy never "
                               "demoted — T-R7 demotes on one alarm"))
        if v == "demote":
            demoted.add(sid)
        if v == "retire":
            retired_on.setdefault(sid, on)
    dup = sorted(k for k, n in seen.items() if n > 1)
    if dup:
        out.append(Finding("T6", AMBER, f"{len(dup)} strategy-day(s) carry "
                           f"more than one un-superseded verdict (first "
                           f"{dup[0][0]} "
                           f"{dup[0][1]}) — every count on the ledger is "
                           "inflated"))
    return out


# ------------------------------------- CORRECT (iii): the records agree

_ACT_VERDICT = {"demote": "demote", "retire": "retire", "reinstate": "hold"}


def _fold(events: Iterable[Mapping], before: Optional[str] = None
          ) -> Dict[str, str]:
    """sid -> "retired" | stage, from the stage record, acts dated strictly
    before `before` when given. Independent of `forward_judge.fold_stages`."""
    out: Dict[str, str] = {}
    for e in events:
        if before is not None and str(e.get("on")) >= before:
            continue
        sid = str(e.get("strategy_id"))
        if out.get(sid) == "retired":
            continue
        out[sid] = "retired" if e.get("event") == "retire" else \
            str(e.get("stage_after"))
    return out


def cross_record_findings(verdicts: Sequence[Mapping],
                          events: Sequence[Mapping],
                          t2: Optional[Mapping]) -> List[Finding]:
    out: List[Finding] = []
    # Each strategy-day's verdicts in ledger order: under CL-169's writer
    # contract a later ACT on the same day appends a superseding row, so two
    # acts in one day (demote then retire) leave two rows, and each act is
    # matched against the day's whole chain, never only its last row.
    by_day: Dict[Tuple[str, str], List] = {}
    for r in verdicts:
        by_day.setdefault((str(r.get("strategy_id")),
                           str(r.get("decided_on"))), []).append(
            r.get("verdict"))
    acts = {(str(e.get("strategy_id")), str(e.get("on")), e.get("event"))
            for e in events}
    # X1: every act on the stage record is on the verdict ledger that day.
    for sid, on, kind in sorted(acts):
        want = _ACT_VERDICT.get(kind)
        chain = by_day.get((sid, on), [])
        if want is None:
            out.append(Finding("X1", RED, f"stage record act {kind!r} for "
                               f"{sid} on {on} is not demote, retire or "
                               "reinstate"))
        elif want not in chain:
            out.append(Finding("X1", RED, f"{sid} was {kind}d on {on} on the "
                               f"stage record; the verdict ledger records "
                               f"{'/'.join(map(str, chain)) or 'nothing'} "
                               "that day — the act is not in the ledger"))
    # X1, the folded day: readers fold a strategy-day last-row-wins, so the
    # chain's LAST row must be the verdict of the day's LAST act (stage
    # record order). Without it a later row could supersede the act's own
    # row and the folded view would read hold on a demote day.
    last_act: Dict[Tuple[str, str], str] = {}
    for e in events:
        want = _ACT_VERDICT.get(e.get("event"))
        if want is not None:
            last_act[(str(e.get("strategy_id")), str(e.get("on")))] = want
    for (sid, on), want in sorted(last_act.items()):
        chain = by_day.get((sid, on), [])
        if chain and want in chain and chain[-1] != want:
            out.append(Finding("X1", RED, f"{sid} {on}: the day's last act "
                               f"is a {want} and the ledger's last row that "
                               f"day is {chain[-1]} — the folded day says "
                               f"{chain[-1]} on a {want} day"))
    # X2: every demote/retire on the ledger acted on the stage record.
    acted = {(s, o, k) for s, o, k in acts}
    for (sid, on), chain in sorted(by_day.items()):
        for v in dict.fromkeys(chain):
            if v in ("demote", "retire") and (sid, on, v) not in acted:
                out.append(Finding("X2", RED, f"{sid} {on}: the ledger "
                                   f"records {v} and the stage record holds "
                                   f"no {v} that day — a decision that did "
                                   "not act"))
    if t2 is None:
        return out
    status = t2.get("status") or {}
    as_of = str(t2.get("as_of") or "")
    unknown = sorted({str(r.get("state")) for r in status.values()
                      if isinstance(r, Mapping)} - T2_STATES)
    if unknown:
        out.append(Finding("X4", AMBER, f"T2 status carries state(s) "
                           f"{unknown} its writer cannot write — the records "
                           "cannot be reconciled"))
    # X3: the stage record's acts are acted at the station (R-F50-2), and
    # the station claims no demotion the record lacks. The station runs
    # BEFORE the judge in each hourly cycle, so a status written on day D
    # saw the record before D plus any of D's earlier cycles: it must agree
    # with ONE of the two cuts — before D, or through D. Requiring the
    # before-cut alone false-alarmed on a demotion reinstated in D's first
    # cycle, and the through-cut alone on a reinstatement the station had
    # not yet seen (both found by the gate's healthy worlds, 2026-10-09).
    before = _fold(events, before=as_of) if as_of else {}
    through = _fold([e for e in events if str(e.get("on")) <= as_of]) \
        if as_of else _fold(events)

    def acted(st):            # the station's own mapping, t2_live_run
        return "RETIRED" if st == "retired" else \
            ("DEMOTED" if st == "T0" else None)

    def agrees(st, got):
        want = acted(st)
        return got == want if want else got not in ("DEMOTED", "RETIRED")

    for sid in sorted(set(before) | set(through) | set(status)):
        row = status.get(sid)
        got = row.get("state") if isinstance(row, Mapping) else None
        b, t = before.get(sid), through.get(sid)
        if row is None and not (acted(b) or acted(t)):
            continue
        if not (agrees(b, got) or agrees(t, got)):
            out.append(Finding("X3", RED, f"{sid}: the stage record holds "
                               f"{b or 'no act'} before {as_of} and "
                               f"{t or 'no act'} through it; T2 status reads "
                               f"{got} — the station and the judge disagree"))
    return out


# ------------------------------------------------------------ the lenses

def correct(rec: Records, *, judge: Optional[Callable] = None
            ) -> Tuple[str, str, str]:
    k = construction_cases(judge)
    if rec.verdicts is None:
        # F20 / CL-1657 (2026-12-24, session A11): a SKIPPED names its input,
        # in the words the file's other three skips use, so the suite's
        # no-unnamed-skip contract and any reader of the receipt see a
        # wait, not a silent skip. The construction-case result is kept.
        f = list(k)
        detail = (f"{N_CONSTRUCTION_CASES} construction cases: "
                  f"{'all agree with the ruled table' if not k else f'{len(k)} disagree'}"
                  f"; UNMEASURED — waiting on: verdict ledger ({TELEMETRY} "
                  "absent), so the trace and the records cannot be read")
        out = RED if k else SKIPPED
        return out, (detail if not k else _say(f, detail)), "store=absent"
    t = trace_findings(rec.verdicts)
    x = cross_record_findings(rec.verdicts, rec.events, rec.t2)
    f = k + t + x
    counts: Dict[str, int] = {}
    for r in rec.verdicts:
        counts[str(r.get("verdict"))] = counts.get(str(r.get("verdict")), 0) + 1
    n_sup = sum(1 for r in rec.verdicts if isinstance(r.get("supersedes"),
                                                      Mapping))
    summary = (f"{len(rec.verdicts)} judge verdict rows "
               f"({', '.join(f'{n} {v}' for v, n in sorted(counts.items())) or 'none'}"
               f"{f'; {n_sup} supersede an earlier same-day row' if n_sup else ''}), "
               f"{len(rec.events)} stage acts, T2 status as of "
               f"{(rec.t2 or {}).get('as_of', 'absent')}; "
               f"{N_CONSTRUCTION_CASES} construction cases")
    if not f:
        return GREEN, (summary + ": every case agrees with the ruled table, "
                       "the trace keeps T-R7, and the three records agree"), \
            _inputs(rec)
    return _worst(f), _say(f, summary), _inputs(rec)


def _say(findings: Sequence[Finding], summary: str) -> str:
    first = "; ".join(f"[{f.clause}] {f.text}" for f in findings[:3])
    more = f" (+{len(findings) - 3} more)" if len(findings) > 3 else ""
    return f"{len(findings)} finding(s): {first}{more} || {summary}"


def _inputs(rec: Records) -> str:
    return (f"verdicts={len(rec.verdicts or [])} store={TELEMETRY} "
            f"(shape=verdict, streamed uncapped); events={len(rec.events)}; "
            f"t2_as_of={(rec.t2 or {}).get('as_of')}")


def _judge_cycles(progress: Sequence[Mapping]) -> List[Tuple[str, Mapping]]:
    """(cycle day, the judge's record) for every progress row that ran it."""
    out = []
    for row in progress:
        for v in row.values():
            if isinstance(v, Mapping) and ("judge" in v or "judge_error" in v):
                out.append((str(row.get("cycle_on")), v))
                break
    return out


def _open_dial_lessons(lessons: Sequence[Mapping],
                       resolutions: Sequence[Mapping]) -> List[Mapping]:
    closed = {str(r.get("lesson_id")) for r in resolutions}
    folded: Dict[str, dict] = {}
    for r in lessons:
        lid = r.get("lesson_id")
        if r.get("event") == "RESOLUTION":
            closed.add(str(lid))
        elif lid is not None:
            folded[str(lid)] = dict(r)
    return [r for lid, r in folded.items()
            if lid not in closed and not r.get("resolved")
            and r.get("kind") == "REAL"
            and _DIAL_CAUSE.match(str(r.get("cause", "")))]


def alive_findings(rec: Records, run_on: str) -> Tuple[List[Finding], dict]:
    facts: dict = {}
    out: List[Finding] = []
    cycles = _judge_cycles(rec.progress)
    verdicts = rec.verdicts or []
    days = sorted({str(r.get("decided_on")) for r in verdicts})
    d_v = days[-1] if days else None
    facts.update(newest_verdict_day=d_v, judge_cycles=len(cycles))
    if cycles:
        d_c, last = max(cycles, key=lambda c: c[0])
        facts["newest_cycle_day"] = d_c
        same_day = [c for c in cycles if c[0] == d_c]
        err = same_day[-1][1].get("judge_error")
        if err:
            out.append(Finding("A1", AMBER, f"the judge raised in the "
                               f"newest tester cycle ({d_c}): {err}"))
        elif d_v is None or d_v < d_c:
            out.append(Finding("A2", AMBER, f"the judge ran on {d_c} and the "
                               f"ledger's newest verdict day is "
                               f"{d_v or 'none'}"))
    if d_v is not None:
        a, b = _day(run_on), _day(d_v)
        if a and b and (a - b).days > ALIVE_MAX_AGE_DAYS:
            out.append(Finding("A3", AMBER, f"newest verdict day {d_v} is "
                               f"{(a - b).days} days behind the run "
                               f"(bound {ALIVE_MAX_AGE_DAYS}, the writer's "
                               "daily contract)"))
        retired_before = {str(e.get("strategy_id")) for e in rec.events
                          if e.get("event") == "retire"
                          and str(e.get("on")) < d_v}
        due = {str(r.get("strategy_id")) for r in rec.registry
               if str(r.get("verified_on", "")) <= d_v} - retired_before
        on_day = {str(r.get("strategy_id")): r for r in verdicts
                  if str(r.get("decided_on")) == d_v}
        missing = sorted(due - set(on_day))
        facts.update(due=len(due), covered=len(due) - len(missing))
        if missing:
            out.append(Finding("A4", AMBER, f"{len(missing)} of {len(due)} "
                               f"registered strategies have no verdict on "
                               f"{d_v} (first {missing[0]})"))
        # STRICTLY before d_v: a lesson dated d_v itself may be filed after
        # that day's verdict row was written (one row a day, on the first
        # hourly cycle) — that case is the stage record's act missing from
        # the ledger, which X1 reads; reading it here too would double-count
        # one cause and, worse, alarm on a healthy late filing with no act.
        dials = [l for l in _open_dial_lessons(rec.lessons, rec.resolutions)
                 if str(l.get("date") or l.get("filed_on") or "") < d_v
                 and str(l.get("strategy_id")) not in retired_before]
        facts["open_dial_lessons"] = len(dials)
        for l in dials:
            sid = str(l.get("strategy_id"))
            row = on_day.get(sid)
            asked = str(((row or {}).get("evidence") or {})
                        .get("asked", {}).get("t_r7", "")) if row else ""
            if row is not None and asked == _NO_DIAL_SEEN:
                out.append(Finding("A5", AMBER, f"{sid}: dial lesson "
                                   f"{l.get('lesson_id')} ({l.get('cause')}) "
                                   f"is open and the {d_v} verdict says "
                                   f"'{_NO_DIAL_SEEN}' — evidence crossed a "
                                   "line the judge did not see"))
    return out, facts


def alive(rec: Records, run_on: str) -> Tuple[str, str, str]:
    if not rec.verdicts and not _judge_cycles(rec.progress):
        return SKIPPED, ("UNMEASURED — waiting on: verdict ledger (no verdict "
                         "row and no tester cycle that ran the judge)"), ""
    f, facts = alive_findings(rec, run_on)
    summary = (f"newest verdict day {facts.get('newest_verdict_day')}, newest "
               f"judge cycle {facts.get('newest_cycle_day')}; "
               f"{facts.get('covered', 0)}/{facts.get('due', 0)} registered "
               f"strategies covered; {facts.get('open_dial_lessons', 0)} open "
               "dial lesson(s) to have been seen")
    inputs = (f"store={TELEMETRY} (shape=verdict); progress={PROGRESS} "
              f"judge_cycles={facts.get('judge_cycles')}")
    if f:
        return _worst(f), _say(f, summary), inputs
    tail = (" — every one seen by its day's verdict"
            if facts.get("open_dial_lessons") else
            " — the seen-on-the-day clause had nothing to read tonight "
            "(vacuous, not passed)")
    return GREEN, summary + tail, inputs


def grounded(rec: Records) -> Tuple[str, str, str]:
    if rec.verdicts is None:
        return SKIPPED, "UNMEASURED — waiting on: verdict ledger", ""
    if not rec.verdicts:
        return SKIPPED, ("UNMEASURED — the verdict ledger holds no rows yet"), \
            f"store={TELEMETRY}"
    bad, example = 0, ""
    for r in rec.verdicts:
        miss = [k for k in GROUNDED_FIELDS if r.get(k) in (None, "", [], {})]
        if miss:
            bad += 1
            example = example or f"{r.get('strategy_id')}: missing {miss}"
    n = len(rec.verdicts)
    if bad:
        return RED, (f"{bad}/{n} verdicts lack their grounds ({example}) "
                     "[WRITE-ENFORCED: a row this writer could not write]"), \
            f"store={TELEMETRY} n={n}"
    return GREEN, (f"all {n} verdicts carry {list(GROUNDED_FIELDS)} "
                   "[WRITE-ENFORCED by telemetry_store.write_verdict]"), \
        f"store={TELEMETRY}"


#: The store the spec's "Verdict vindication (once matured)" needs. None is
#: built; it is named so the day it is owed reads as owed.
VINDICATION_STORE = "data/tester/verdict_vindication.jsonl"


def productive(rec: Records, *, root: Optional[str] = None
               ) -> Tuple[str, str, str]:
    """The estate's stage pattern (`monitors.stage_monitor`): a record store
    that is not yet owed is CORRECTLY absent, and owed-and-absent is RED.
    A vindication record is owed from the FIRST non-hold verdict — it must
    be registered when the act is decided, not reconstructed once it
    matures (the spec's documentation contract: reconstruction after the
    fact is not a record) — so the precondition is any demote, retire or
    promote on the ledger, never a maturity horizon chosen here."""
    if rec.verdicts is None:
        return SKIPPED, "UNMEASURED — waiting on: verdict ledger", ""
    acts = [r for r in rec.verdicts if r.get("verdict") in
            ("demote", "retire", "promote")]
    have = root is not None and os.path.exists(
        os.path.join(root, VINDICATION_STORE))
    if not acts:
        return GREEN, (f"{VINDICATION_STORE} correctly absent — precondition "
                       f"not reached (0 non-hold of {len(rec.verdicts)} "
                       "verdicts: nothing to vindicate); evaluates the day "
                       "the first act is decided"), \
            f"store={VINDICATION_STORE}"
    if not have:
        return RED, (f"{VINDICATION_STORE} is OWED and absent — "
                     f"{len(acts)} non-hold verdict(s) on record (first "
                     f"{acts[0].get('strategy_id')} {acts[0].get('verdict')} "
                     f"{acts[0].get('decided_on')}) and no vindication "
                     "record registered at decision time"), \
            f"store={VINDICATION_STORE}"
    return SKIPPED, (f"UNMEASURED — waiting on: a vindication READER over "
                     f"{VINDICATION_STORE} ({len(acts)} acts on record)"), \
        f"store={VINDICATION_STORE}"
