"""The FAULT-TO-FIX LOOP — the checker opens and closes, the agent builds,
neither can do the other's act, and the queue is a fold of two logs.

**THE GAP, NAMED BEFORE THE BUILD (R3).** Measured 2026-10-05
(`research/R-F2F-fault-to-fix-loop.md` §1): 785 work orders ever, **1
closed**; 782 of 787 closure-chain rows at DIAGNOSED; fixes happen on a fourth
track (register rows built by sessions) that closes none of the stores that
found the fault. Detection filled; nothing drained; nothing inspected the
handoff or the fix. What the system did in the gap's absence: nothing after
the order was written.

**THE DESIGN, AS THE BREAK TEST LEFT IT** (`scripts/mc_two_log_register.py`,
addendum 582): each side appends only to ITS OWN log, through the locked
append (I53); a row's id is its DEFECT KEY (the finding id without its date),
never a counter; the queue is FOLDED causally by instance number — the
checker's `opened`/`reopened` mint instances, the agent's `taken`/`proved`/
`recorded` name the instance they act on — so order between the logs cannot
change the outcome, the agent cannot close, and a proof of a previous
instance cannot close a reopened row.

**THE REGISTER IS NOT WRITTEN (settled ruling, HC-39d: "The register is
governance and no tool edits it").** The fold renders `fix_queue.json` — the
agent's inbox — and a block of proposed register rows in the register's own
schema (`health/register_rows.row_for`) for a person to review. The checker
"takes away" in the stores it owns: it appends a CLOSED row to the work-order
stream when it closes, never a cell in the vault.

**THE CHECKER'S RULES (`checker_step`)**
  open      an OPEN work order whose condition is FIRING tonight and whose row
            is not open → `opened` (first time) or `reopened` (instance + 1).
  close     an open row whose detector has read GREEN on each of the last
            QUIET_DAYS run days → `closed` for the current instance, and a
            CLOSED row on the work-order stream. QUIET_DAYS = 3 = receipt_
            findings' AMBER_PERSISTENCE_DAYS: the persistence that opens an
            order is the persistence that closes it (derived, R1). A SKIPPED
            receipt is neither quiet nor firing — a missing measurement is
            not a fixed fault (R4 clause c).
  inspect   three receipts:
            HC.fixloop.untaken    one of the top WIP_CAP rows of the triaged
                                  queue has waited > UNTAKEN_DAYS with no
                                  `taken` — the HANDOFF failed (bounded to the
                                  WIP cap, so a backlog is not 200 alarms).
            HC.fixloop.claimed    a row `proved` for its current instance
                                  whose detector still fires on a run day
                                  after the proof — CLAIMED FIXED, STILL FIRING.
            HC.fixloop.summary    the queue: open by role, closed with proof,
                                  closed without proof (the condition went
                                  quiet with no fix on record — listed, not an
                                  alarm: the world can change on its own).

**DELEGATION (who a row is for).** Role from the fix class by HC-39d's rule
(`register_rows.ROLE_BY_FIX_CLASS`): C/G → engineering (the agent's inbox),
D/R → operator, I → Hussain (`reporting/owner_tasks` already lists those). A
row on the money path is PARKED for the sitting whatever its class —
provisional until X24's HALT list is ratified (research/R-GOV §5), stated.

**TRIAGE (the inbox's order).** Exposure, never count (Kerr 1975): days open
× (2 on the money path) × (1 + the order's severity). The weights are chosen a
priori and stated; the order is the evidence's to re-rule (I52's sitting).

UNTAKEN_DAYS = 7 and WIP_CAP = 8: 7 a priori (the weekly heavy cadence — a
row the agent has not taken in a week of nightlies has not been delivered);
8 is the WIP cap the work-order queue already rules (`work_orders.py`).

**F86 WORK-ORDER-RETIREMENT (2026-10-19, CL-291 / CL-293 / CL-294 / CL-296;
the design and its measurements are `order_retirement.py`'s docstring).**
The close pass now (a) resolves a row's order by CONDITION, never by the
`meta.order_id` it was opened from, because that id was re-minted onto other
conditions and the pass closed one of them on 2026-10-18; (b) reads the
REGISTER first through a `RegisterView` — a keyed CL that is DONE retires the
order WITH PROOF (the `closed` event and the order carry it, and the fold
reads CLOSED), a DONE whose condition fired after its date is a FALSE DONE
that suppresses the close and raises `HC.fixloop.retirement` AMBER, a quiet
condition whose CL is not DONE closes under I54 and is NAMED; (c) offers
I54's own rule to every OPEN order with no LIVE row, the 17 that went quiet
before the loop began. A CLOSED order now carries `closed_on`.

DETERMINISM: dates threaded; no clock.
"""
from __future__ import annotations

import datetime as _dt
import json
import os
import re
from collections import defaultdict
from typing import Dict, List, Optional, Tuple

from adaptive_apex.governance.locked_append import append_line

from .ledger import CheckReceipt
from adaptive_apex.governance import jsonl_rows as _jsonl_rows  # CL-672

LOOP_DIR = "fix_loop"
CHECKER_LOG = "checker_events.jsonl"
AGENT_LOG = "agent_events.jsonl"
QUEUE_BASENAME = "fix_queue.json"
ROWS_BASENAME = "fix_queue_register_rows.md"

CHECKER_VERBS = ("opened", "reopened", "closed")
AGENT_VERBS = ("taken", "diagnosed", "contracted", "proved", "recorded")
#: R-JUDGE (addendum 587): `diagnosed` names the gap (fault class + locus +
#: the differential), `contracted` is the falsifiable fix contract written
#: BEFORE the fix; both are preconditions of `proved` (fix_judgement.py).
QUIET_DAYS = 3          # = receipt_findings.AMBER_PERSISTENCE_DAYS (derived)
UNTAKEN_DAYS = 7        # a priori: the weekly heavy cadence
WIP_CAP = 8             # the work-order queue's ruled WIP cap
ALARM = ("AMBER", "RED", "ERROR")
COMPONENT = (50, "Harness itself")
_DATE = re.compile(r"^F-\d{4}-\d{2}-\d{2}-")


def condition_key(finding_id: str) -> str:
    """The defect, not the day it was filed: `F-2026-10-04-CAP-fact:x` →
    `F-CAP-fact:x`. 835 findings were 207 conditions (measured 2026-10-05).

    I58 / CL-108 (2026-10-06): the canonical form is the STABLE finding id
    (`adaptive_apex/health/finding.py` `stable_finding_id`, "keyed on the
    DEFECT"), which the estate switched to on 2026-09-26. The first form of
    this key stripped "F-<date>-" and left a stable id untouched, so one
    defect filed both ways became TWO rows (`FX-CAP-x` and `FX-F-CAP-x`; ten
    live pairs on 2026-10-06)."""
    return _DATE.sub("F-", str(finding_id))


def canon_row(rid: Optional[str]) -> Optional[str]:
    """A row id in the canonical form. Rows opened before CL-108 under a
    dated condition (`FX-CAP-x`) fold onto the stable one (`FX-F-CAP-x`); the
    two logs are append-only, so the mapping is applied when they are READ."""
    if not rid or not str(rid).startswith("FX-") or str(rid).startswith("FX-F-"):
        return rid
    return "FX-F-" + str(rid)[3:]


def row_condition(rid: str) -> str:
    return str(canon_row(rid))[3:]


def row_id(order: dict) -> Optional[str]:
    fids = sorted(order.get("finding_ids") or [])
    return ("FX-" + condition_key(fids[0])) if fids else None


def _rows(path: str) -> List[dict]:
    out = []
    if not os.path.exists(path):
        return out
    with open(path, encoding="utf-8", errors="replace") as fh:
        for line in _jsonl_rows.lines(fh):
            if not line.endswith("\n"):
                continue                      # an append in flight
            try:
                r = json.loads(line)
            except ValueError:
                continue
            if isinstance(r, dict):
                out.append(r)
    return out


def loop_paths(health_root: str) -> Tuple[str, str]:
    d = os.path.join(health_root, LOOP_DIR)
    return os.path.join(d, CHECKER_LOG), os.path.join(d, AGENT_LOG)


# --------------------------------------------------------------------------
# the fold
# --------------------------------------------------------------------------

def fold(checker_events: List[dict], agent_events: List[dict]) -> Dict[str, dict]:
    """Causal fold. Each verb is accepted only from its owner and only for an
    instance number; nothing compares timestamps across the two logs."""
    rows: Dict[str, dict] = {}

    def _row(rid):
        return rows.setdefault(rid, {"row": rid, "instance": 0, "opened_on": {}, "closed": {},
                                     "closed_proof": {},
                                     "taken": {}, "diagnosed": {}, "contracted": {}, "proved": {},
                                     "recorded": {}, "meta": {}, "violations": []})
    for e in checker_events:
        r = _row(canon_row(e.get("row")))
        v, inst = e.get("verb"), int(e.get("inst") or 0)
        if e.get("who") != "checker" or v not in CHECKER_VERBS:
            r["violations"].append(f"{e.get('who')} may not write {v} in the checker's log")
            continue
        if v in ("opened", "reopened"):
            r["instance"] = max(r["instance"], inst)
            r["opened_on"][inst] = e.get("on")
            r["meta"] = {k: e.get(k) for k in ("order_id", "fix_class", "role", "money_path",
                                               "severity", "question_ids", "symptom", "since")}
        else:
            r["closed"][inst] = e.get("on")
            # F86 / CL-291 (2026-10-19): a close the REGISTER proved — the
            # keyed CL's row BUILT-AND-VERIFIED and the detector quiet after
            # its date — carries its proof; the fold reads it as CLOSED.
            if e.get("proof"):
                r["closed_proof"][inst] = e.get("proof")
    for e in agent_events:
        if is_hand_row(e.get("row")):
            continue                         # F148 / CL-615: a board hand's row, read by `hand_progress`
        r = _row(canon_row(e.get("row")))
        v, inst = e.get("verb"), int(e.get("inst") or 0)
        if e.get("who") != "agent" or v not in AGENT_VERBS:
            r["violations"].append(f"{e.get('who')} may not write {v} in the agent's log")
            continue
        r[v][inst] = {k: val for k, val in e.items() if k not in ("row", "who", "verb", "inst")}
    for r in rows.values():
        cur = r["instance"]
        if cur == 0:
            r["state"] = "UNKNOWN"            # an agent event for a row the checker never opened
        elif cur in r["closed"]:
            r["state"] = ("CLOSED" if (cur in r["proved"] or cur in r["closed_proof"])
                          else "CLOSED_WITHOUT_PROOF")
        elif cur in r["proved"]:
            r["state"] = "PROVED_AWAITING_CHECKER"
        elif cur in r["taken"]:
            r["state"] = "TAKEN"
        else:
            r["state"] = "OPEN"
    return rows


def load(health_root: str) -> Dict[str, dict]:
    cp, ap = loop_paths(health_root)
    return fold(_rows(cp), _rows(ap))


# --------------------------------------------------------------------------
# the detector's word
# --------------------------------------------------------------------------

def _matches(qid: str, wanted: List[str]) -> bool:
    return any(qid == w or qid.startswith(w + ".") for w in wanted)


#: I58 / CL-108 (2026-10-06). A producer that writes ONE receipt per firing
#: condition every night it runs, and a completion heartbeat in the same run,
#: is a ROSTER: on a night its heartbeat is on the ledger, a condition it did
#: not name has cleared. That is the closed-world assumption (Reiter 1978),
#: which holds only for a COMPLETE record — hence the heartbeat, and hence
#: GREEN-by-absence only from the first night the roster carried per-item
#: receipts. Longest prefix first: a spec requirement's receipt also matches
#: "CAP.G8.". Each pair read from its producer's code, never inferred.
ROSTERS: Tuple[Tuple[str, str], ...] = (
    ("CAP.G8.spec-req-", "H35a.requirements"),   # spec_requirements.py
    ("CAP.G8.", "CAP.reconcile"),                # capability.py, the G8 gaps
    ("CAP.G5.", "CAP.reconcile"),                # capability.py, the G5 facts
)


def roster_of(qid: str) -> Optional[Tuple[str, str]]:
    for prefix, beat in ROSTERS:
        if qid.startswith(prefix):
            return prefix, beat
    return None


def _day_state(recs: List[Tuple[str, str]]) -> str:
    if any(o in ALARM or (o == "SKIPPED" and d.startswith("SHADOW")) for o, d in recs):
        return "FIRING"
    if all(o == "GREEN" for o, _d in recs):
        return "GREEN"
    return "UNMEASURED"


def detector_days(ledger_rows: List[dict], question_ids: List[str], run_on: str,
                  condition: Optional[str] = None) -> Dict[str, str]:
    """run_on -> FIRING | GREEN | UNMEASURED for the given questions, from the
    harness ledger, every day up to ``run_on``. A shadow "would read AMBER"
    is FIRING; a plain SKIPPED is UNMEASURED; GREEN only when every receipt
    of those questions that day is GREEN.

    With ``condition`` (a ROW's reading — I58 / CL-108, 2026-10-06): only the
    row's OWN receipts decide — those carrying a finding id of this condition,
    or this exact question id. The question ids of a CAPABILITY finding name
    its gap CLASS ("CAP.G8") while its receipts name the module
    ("CAP.G8.<module>"), and the prefix match read every other module's gap
    as this row firing: 57 of 74 live rows could never close. On a night with
    no own receipt the row reads GREEN only if its producer's roster
    completed that night (``ROSTERS``), else UNMEASURED — never a guess."""
    if condition is None:
        by: Dict[str, List[Tuple[str, str]]] = defaultdict(list)
        for r in ledger_rows:
            day = str(r.get("run_on", ""))
            if day > run_on or not _matches(str(r.get("question_id", "")), question_ids):
                continue
            by[day].append((str(r.get("outcome")), str(r.get("detail", ""))))
        return {day: _day_state(recs) for day, recs in by.items()}
    # the row's SPECIFIC questions, learned from receipts that carry its own
    # finding id ("REPLAY.OPP-2026-09-02-1" for a finding filed under the
    # stage class "REPLAY.detection"): a producer's GREEN for the same item
    # often carries no finding id, and must still count as the row's
    exact = set(question_ids)
    learned = {str(r.get("question_id", "")) for r in ledger_rows
               if r.get("finding_id") and condition_key(r["finding_id"]) == condition}
    own: Dict[str, List[Tuple[str, str]]] = defaultdict(list)
    rosters = set()
    for r in ledger_rows:
        day = str(r.get("run_on", ""))
        if day > run_on:
            continue
        qid = str(r.get("question_id", ""))
        fid = r.get("finding_id")
        mine = (condition_key(fid) == condition) if fid else (qid in exact or qid in learned)
        if mine:
            own[day].append((str(r.get("outcome")), str(r.get("detail", ""))))
            ro = roster_of(qid)
            if ro and fid:
                rosters.add(ro)
    out = {day: _day_state(recs) for day, recs in own.items()}
    if len(rosters) != 1:
        return out                       # no roster, or an ambiguous one: own receipts only
    prefix, beat = next(iter(rosters))
    since = min((str(r.get("run_on", "")) for r in ledger_rows
                 if roster_of(str(r.get("question_id", ""))) == (prefix, beat) and r.get("finding_id")),
                default=None)
    beats = {str(r.get("run_on", "")) for r in ledger_rows if r.get("question_id") == beat}
    for day in beats:
        if since and since <= day <= run_on and day not in out:
            out[day] = "GREEN"               # the roster completed and did not name this condition
    return out


def is_quiet(days: Dict[str, str]) -> bool:
    last = sorted(days)[-QUIET_DAYS:]
    return len(last) == QUIET_DAYS and all(days[d] == "GREEN" for d in last)


def _days_between(a: str, b: str) -> int:
    try:
        return (_dt.date.fromisoformat(b[:10]) - _dt.date.fromisoformat(a[:10])).days
    except (TypeError, ValueError):
        return 0


# --------------------------------------------------------------------------
# triage and delegation
# --------------------------------------------------------------------------

def role_of(fix_class: Optional[str], money_path: bool) -> str:
    from .register_rows import ROLE_BY_FIX_CLASS
    if money_path:
        return "sitting"                      # provisional until X24's HALT list is ratified
    return ROLE_BY_FIX_CLASS.get(str(fix_class or ""), "unclassified")


def exposure(row: dict, run_on: str) -> float:
    m = row.get("meta") or {}
    # exposure runs from when the fault was FIRST FILED (the order's date),
    # not from the loop's first night: the loop's start must not reset the
    # record's 11-day median age to one
    opened = m.get("since") or row["opened_on"].get(row["instance"]) or run_on
    days = max(1, _days_between(opened, run_on))
    return round(days * (2.0 if m.get("money_path") else 1.0) * (1.0 + float(m.get("severity") or 0.0)), 3)


def queue(rows: Dict[str, dict], run_on: str) -> List[dict]:
    live = [r for r in rows.values() if r["state"] in ("OPEN", "TAKEN", "PROVED_AWAITING_CHECKER")]
    out = []
    for r in live:
        m = r.get("meta") or {}
        out.append({"row": r["row"], "instance": r["instance"], "state": r["state"],
                    "role": m.get("role"), "fix_class": m.get("fix_class"),
                    "order_id": m.get("order_id"), "money_path": bool(m.get("money_path")),
                    "opened_on": r["opened_on"].get(r["instance"]),
                    "exposure": exposure(r, run_on), "symptom": (m.get("symptom") or "")[:200],
                    "question_ids": m.get("question_ids") or []})
    out.sort(key=lambda x: (-x["exposure"], x["row"]))
    return out


# --------------------------------------------------------------------------
# the checker's step
# --------------------------------------------------------------------------

def _newest_chain(health_root: str) -> Dict[str, dict]:
    from .closure_chain import _rows as chain_rows
    out = {}
    for r in chain_rows(os.path.join(health_root, "closure_chain.jsonl")):
        out[r.get("order_id")] = r
    return out


def checker_step(run_on: str, health_root: str, write: bool = True,
                 register=None) -> Tuple[List[CheckReceipt], dict]:
    """One night of the checker's side. ``register`` (F86, 2026-10-19) is the
    `order_retirement.RegisterView` the close pass reads — the declared
    condition→CL keys and each keyed CL's DONE verdict; None reads the live
    vault and git (nothing is read while no key is declared), and the tests
    PLANT one so no test reads the estate."""
    from .closure_chain import latest_findings, latest_orders
    from .order_retirement import (CLASSES, FALSE_DONE, QUESTION, QUIET_UNMARKED, RETIRE_WITH_PROOF,
                                   RegisterView, classify, load_register_view, proof_text)
    from .work_orders import LIVE_STATUSES
    if register is None:
        try:
            register = load_register_view()
        except Exception as exc:                     # noqa: BLE001 — named, never a silent empty view
            register = RegisterView({}, {}, f"register unread: {type(exc).__name__}: {exc}")
    cp, ap = loop_paths(health_root)
    rows = fold(_rows(cp), _rows(ap))
    orders = latest_orders(health_root)
    findings = latest_findings(health_root)
    # one condition is filed under many dated ids: look a finding up by its
    # CONDITION, newest filing wins (the row's own key)
    by_condition = {}
    for fid in sorted(findings, key=lambda k: str(findings[k].get("run_on", ""))):
        by_condition[condition_key(fid)] = findings[fid]
    chain = _newest_chain(health_root)
    ledger_rows = _rows(os.path.join(health_root, "harness_ledger.jsonl"))
    events, closed_orders = [], []
    detector_cache: Dict[str, Dict[str, str]] = {}

    def det(qids, condition=None):
        key = "|".join(sorted(qids)) + "#" + str(condition)
        if key not in detector_cache:
            detector_cache[key] = detector_days(ledger_rows, qids, run_on, condition)
        return detector_cache[key]

    # open / reopen: OPEN orders whose condition fires tonight. Several open
    # orders can share one condition (234 orders over 164 conditions,
    # measured 2026-10-05): the row opens once, keyed on the condition.
    opened_tonight = set()
    for o in sorted(orders.values(), key=lambda o: o["order_id"]):
        if o.get("status") != "OPEN":
            continue
        rid = row_id(o)
        if rid is None:
            continue
        cond = condition_key(sorted(o.get("finding_ids"))[0])
        f = by_condition.get(cond) or {}
        qids = list(f.get("question_ids") or [])
        if not qids:
            continue
        days = det(qids, cond)
        tonight = days.get(run_on) or (days[sorted(days)[-1]] if days else None)
        if tonight != "FIRING":
            continue
        r = rows.get(rid)
        if rid in opened_tonight or (r is not None and r["state"] in ("OPEN", "TAKEN", "PROVED_AWAITING_CHECKER")):
            continue
        opened_tonight.add(rid)
        m_date = re.match(r"WO-(\d{4}-\d{2}-\d{2})", o["order_id"])
        inst = (r["instance"] + 1) if r is not None else 1
        fx = (chain.get(o["order_id"]) or {}).get("fix_class") or f.get("fix_class")
        mp = bool(o.get("money_path"))
        events.append({"row": rid, "who": "checker", "verb": "reopened" if r else "opened", "inst": inst,
                       "on": run_on, "order_id": o["order_id"], "fix_class": fx,
                       "role": role_of(fx, mp), "money_path": mp,
                       "severity": float(o.get("severity") or 0.0), "question_ids": qids,
                       "symptom": f.get("symptom"),
                       "since": (m_date.group(1) if (m_date and r is None) else run_on)})
    # close: open rows whose detector has been quiet QUIET_DAYS run days.
    #
    # F86 (2026-10-19; `order_retirement.py` carries the design): the row's
    # order is resolved BY CONDITION (`row_id`), never by the `meta.order_id`
    # it was opened from — that id was re-minted onto other conditions
    # (CL-294) and on 2026-10-18 this pass closed another condition's order.
    # Before the quiet rule, the REGISTER's word on the row's condition:
    # FALSE_DONE (a keyed CL DONE, the detector fired after its date) is a
    # contradiction between two owners and SUPPRESSES the close; RETIRE_WITH_
    # PROOF closes with the proof on the event and the order; QUIET_UNMARKED
    # closes under I54 and is NAMED. The same rule is then offered to every
    # OPEN order with no LIVE row (CL-293): I54's close for the units it
    # never reached, nothing about the rule changed.
    quiet_note = f"fix loop {run_on}: detector GREEN on the last {QUIET_DAYS} run days"
    tally: Dict[str, int] = {c: 0 for c in CLASSES}
    false_dones: List[Tuple[str, dict]] = []
    orphans_closed: List[str] = []
    closed_conditions = set()

    def live_orders_of(row: str) -> List[dict]:
        return [o for o in orders.values()
                if o.get("status") in LIVE_STATUSES and row_id(o) == row]

    def close_order(o: dict, how: str) -> None:
        closed_orders.append(dict(o, status="CLOSED", closed_on=run_on, closed_by=how))

    def unmarked_note(cls: str, info: dict) -> str:
        return (f" — register: QUIET_UNMARKED, {'; '.join(info.get('not_done') or ())}"
                if cls == QUIET_UNMARKED else "")

    for r in rows.values():
        if r["state"] not in ("OPEN", "TAKEN", "PROVED_AWAITING_CHECKER"):
            continue
        qids = (r.get("meta") or {}).get("question_ids") or []
        if not qids:
            continue
        cond = row_condition(r["row"])
        days = det(qids, cond)
        cls, info = classify(cond, days, register)
        tally[cls] += 1
        if cls == FALSE_DONE:
            false_dones.append((r["row"], info))
            continue
        proved = r["instance"] in r["proved"]
        if cls == RETIRE_WITH_PROOF:
            proof = proof_text(info)
            events.append({"row": r["row"], "who": "checker", "verb": "closed", "inst": r["instance"],
                           "on": run_on, "proved": proved, "proof": proof})
            for o in live_orders_of(r["row"]):
                close_order(o, f"{quiet_note}; {proof}")
            closed_conditions.add(r["row"])
            continue
        if is_quiet(days):
            events.append({"row": r["row"], "who": "checker", "verb": "closed", "inst": r["instance"],
                           "on": run_on, "proved": proved})
            for o in live_orders_of(r["row"]):
                close_order(o, quiet_note + ("" if proved else " (no proof on record)")
                            + unmarked_note(cls, info))
            closed_conditions.add(r["row"])
    # the orphan (CL-293): an OPEN order whose condition has no LIVE row
    live_rows = {rid for rid, r in rows.items()
                 if r["state"] in ("OPEN", "TAKEN", "PROVED_AWAITING_CHECKER")}
    for o in sorted(orders.values(), key=lambda o: o["order_id"]):
        if o.get("status") != "OPEN":
            continue
        rid = row_id(o)
        if rid is None or rid in live_rows or rid in closed_conditions or rid in opened_tonight:
            continue
        cond = row_condition(rid)
        qids = list((by_condition.get(cond) or {}).get("question_ids") or [])
        if not qids:
            continue
        days = det(qids, cond)
        cls, info = classify(cond, days, register)
        tally[cls] += 1
        if cls == FALSE_DONE:
            false_dones.append((rid, info))
            continue
        orphan = " (no proof on record; no fix-loop row — the condition went quiet before a row was opened)"
        if cls == RETIRE_WITH_PROOF:
            close_order(o, f"{quiet_note}; {proof_text(info)}; no fix-loop row")
            orphans_closed.append(o["order_id"])
        elif is_quiet(days):
            close_order(o, quiet_note + orphan + unmarked_note(cls, info))
            orphans_closed.append(o["order_id"])
    if write:
        for e in events:
            append_line(cp, json.dumps(e, sort_keys=True))
        for o in closed_orders:
            from .work_orders import WORK_ORDERS_BASENAME
            append_line(os.path.join(health_root, WORK_ORDERS_BASENAME), json.dumps(o, sort_keys=True))
    rows = fold(_rows(cp) if write else _rows(cp) + events, _rows(ap))
    q = queue(rows, run_on)
    receipts = inspect(rows, q, run_on, det)
    # F86 / CL-291: the register's word on every live condition, one receipt
    # a night — AMBER only on a FALSE DONE (a keyed CL marked DONE whose
    # condition fired after its date); the class tally rides in the detail
    receipts.append(_r(
        run_on, QUESTION, "AMBER" if false_dones else "GREEN",
        f"{LOOP_DIR}/{CHECKER_LOG}; harness ledger; register view: {register.source}",
        (f"{len(false_dones)} FALSE DONE — the register says DONE and the detector fired after it: "
         + "; ".join(f"{row} ({', '.join(info['cls'])} DONE {info['done_on']}, fired "
                     f"{', '.join(info['fired'][:3])})" for row, info in false_dones[:5])
         + f"; classes {dict(sorted(tally.items()))}")
        if false_dones else
        f"no false done; classes {dict(sorted(tally.items()))}; "
        f"{len(orphans_closed)} rowless order(s) closed under I54's rule; keys declared "
        f"{len(register.keys)}"))
    # R-JUDGE (addendum 587): the judgement audit — contracts scored at
    # closure, the blind reads' verdicts, the drift detector, the drill audit
    from .fix_judgement import judgement_receipts
    receipts += judgement_receipts(rows, q, run_on, det, health_root, events)
    rec = {"run_on": run_on, "events": len(events),
           "opened": sum(1 for e in events if e["verb"] in ("opened", "reopened")),
           "closed": sum(1 for e in events if e["verb"] == "closed"),
           # F86: the retirement classes, the orphans closed, the false dones
           "retirement": dict(sorted(tally.items())),
           "orphans_closed": sorted(orphans_closed),
           "false_dones": [{"row": row, **{k: v for k, v in info.items()}} for row, info in false_dones],
           "register_source": register.source,
           "queue": q,
           "by_state": {s: sum(1 for r in rows.values() if r["state"] == s)
                        for s in ("OPEN", "TAKEN", "PROVED_AWAITING_CHECKER", "CLOSED",
                                  "CLOSED_WITHOUT_PROOF", "UNKNOWN")}}
    if write:
        path = os.path.join(health_root, LOOP_DIR, QUEUE_BASENAME)
        # the folder existed only as a side effect of an event append; a night
        # with no event (now the usual case for a quiet queue) raised here
        os.makedirs(os.path.dirname(path), exist_ok=True)
        tmp = path + ".tmp"
        with open(tmp, "w", encoding="utf-8") as fh:
            json.dump(rec, fh, indent=1, sort_keys=True)
        os.replace(tmp, path)
        _render_register_rows(q, findings, orders, os.path.join(health_root, LOOP_DIR, ROWS_BASENAME))
    return receipts, rec


def inspect(rows: Dict[str, dict], q: List[dict], run_on: str, det) -> List[CheckReceipt]:
    note = f"{LOOP_DIR}/{CHECKER_LOG} + {LOOP_DIR}/{AGENT_LOG}, folded causally; harness ledger"
    out = []
    # the handoff: the top of the agent's inbox, untaken
    inbox = [x for x in q if x["role"] == "engineering"][:WIP_CAP]
    stale = [x for x in inbox if x["state"] == "OPEN"
             and _days_between(x["opened_on"] or run_on, run_on) > UNTAKEN_DAYS]
    out.append(_r(run_on, "HC.fixloop.untaken", "AMBER" if stale else "GREEN", note,
                  (f"{len(stale)} of the top {WIP_CAP} engineering rows waited over {UNTAKEN_DAYS} days "
                   f"with no `taken` — the handoff did not land: "
                   + "; ".join(f"{x['row']} ({x['opened_on']}, exposure {x['exposure']})" for x in stale[:5]))
                  if stale else
                  f"every one of the top {len(inbox)} engineering rows is taken or under {UNTAKEN_DAYS} days old"))
    # the fix: proved and still firing
    claimed = []
    for r in rows.values():
        cur = r["instance"]
        if r["state"] != "PROVED_AWAITING_CHECKER":
            continue
        proved_on = (r["proved"].get(cur) or {}).get("on") or run_on
        days = det((r.get("meta") or {}).get("question_ids") or [], row_condition(r["row"]))
        if any(d > proved_on and v == "FIRING" for d, v in days.items()):
            claimed.append(r["row"])
    out.append(_r(run_on, "HC.fixloop.claimed", "AMBER" if claimed else "GREEN", note,
                  (f"{len(claimed)} row(s) PROVED by the agent whose detector still fires after the "
                   f"proof — claimed fixed, still firing: {', '.join(sorted(claimed)[:6])}")
                  if claimed else "no proved row fires after its proof"))
    by = defaultdict(int)
    for r in rows.values():
        by[r["state"]] += 1
    roles = defaultdict(int)
    for x in q:
        roles[x["role"]] += 1
    viol = sum(len(r["violations"]) for r in rows.values())
    out.append(_r(run_on, "HC.fixloop.summary", "AMBER" if viol else "GREEN", note,
                  f"queue {len(q)} live rows by role {dict(sorted(roles.items()))}; states "
                  f"{dict(sorted(by.items()))}; authority violations {viol}"
                  + (" — an event written by the wrong side was IGNORED" if viol else "")))
    return out


def _r(run_on, qid, outcome, note, detail) -> CheckReceipt:
    return CheckReceipt(run_on=run_on, checker="CAPABILITY", component_no=COMPONENT[0],
                        component_label=COMPONENT[1], question_id=qid, outcome=outcome,
                        seed=None, inputs_note=note, detail=detail)


def _render_register_rows(q: List[dict], findings: Dict[str, dict], orders: Dict[str, dict], path: str) -> None:
    """The proposed register rows for the live queue, in the register's own
    schema, for a person to review — HC-39d: the register is never edited by a
    tool."""
    from .finding import Finding
    from .register_rows import emit, row_for
    rows = []
    for x in q:
        o = orders.get(x["order_id"]) or {}
        fid = sorted(o.get("finding_ids") or [None])[0]
        f = findings.get(fid)
        if not f:
            continue
        try:
            fobj = Finding(**{k: f.get(k) for k in Finding.__dataclass_fields__ if k in f})
            rows.append(row_for(fobj))
        except Exception:                        # noqa: BLE001 — a malformed finding is listed, not fatal
            continue
    tmp = path + ".tmp"
    with open(tmp, "w", encoding="utf-8") as fh:
        fh.write("<!-- proposed register rows from the fix loop's live queue; review and commit by hand "
                 "(HC-39d: no tool edits the register) -->\n")
        fh.write(emit(rows) if rows else "(no live rows)\n")
    os.replace(tmp, path)


# --------------------------------------------------------------------------
# the agent's verbs — the only writer of the agent log
# --------------------------------------------------------------------------

def agent_event(health_root: str, *, row: str, verb: str, on: str, **fields) -> dict:
    """Append one agent event for the row's CURRENT instance. The agent has
    no `closed` verb; that is the checker's."""
    if verb not in AGENT_VERBS:
        raise ValueError(f"the agent's verbs are {AGENT_VERBS}; {verb!r} is not one of them")
    row = canon_row(row)
    rows = load(health_root)
    r = rows.get(row)
    if r is None or r["state"] in ("CLOSED", "CLOSED_WITHOUT_PROOF", "UNKNOWN"):
        raise ValueError(f"{row} is not a live row in the queue (state "
                         f"{r['state'] if r else 'absent'}); only the checker opens rows")
    from .fix_judgement import check_agent_event
    check_agent_event(health_root, rows, r, verb, on, fields)   # raises ValueError with the reasons
    e = {"row": row, "who": "agent", "verb": verb, "inst": r["instance"], "on": on}
    e.update({k: v for k, v in fields.items() if v is not None})
    _cp, ap = loop_paths(health_root)
    append_line(ap, json.dumps(e, sort_keys=True))
    return e


# --------------------------------------------------------------------------
# F148 / CL-615: a board HAND's progress, in the same builder log
# --------------------------------------------------------------------------
#
# The log above was designed for the builder's account (`agent_events.jsonl`)
# and had never been written (measured 2026-11-10: the file did not exist):
# its verbs accept only an `FX-` row the checker opened from a health work
# order, and every build since 2026-10-05 has been a board hand of CL rows.
# So a hand gets a row of its own here — `H-<cluster>` — OPENED BY THE BOARD
# (`tools/assignments.py`'s `handed` event, read when the record is read), so
# "the agent never opens a row" still holds: the board plays the checker's
# part. One record, not a second (CL-615's bundle, item 1). The nightly's
# `fold` skips these rows; `hand_progress` reads them.
#
# What it records: where the build IS — a FIX_DRILL step and the next act,
# with the files, commits and evidence in flight — so a compaction, a restart
# or a re-hand resumes there instead of re-deriving it (R-CL615 §Gap).

HAND_PREFIX = "H-"
#: the agent's verbs on a hand row. The drill's judgement verbs (diagnosed,
#: contracted, proved, recorded) stay on the checker's FX rows: their audit
#: (`fix_judgement.check_agent_event`) reads a health queue row a CL build has
#: not got. Stated out of scope here, not silently absent.
HAND_VERBS = ("taken", "progressed")
#: FIX_DRILL.md's steps table, 1..23 — held equal to the table by
#: tests/test_cl615_continuity_spine.py, never re-counted by hand.
DRILL_STEPS = 23
#: a priori: one line a reader acts on; longer is a paragraph nobody re-reads
NEXT_CHARS = 300
#: a priori: the default room a hook gives the block — under half of the
#: documented 10,000-character hook output cap, so the start hook's rules and
#: section 28 keep the rest (R-CL615 pre-mortem 2)
PROGRESS_BUDGET = 4000


def hand_row(cluster: str) -> str:
    return HAND_PREFIX + str(cluster)


def is_hand_row(rid) -> bool:
    return str(rid or "").startswith(HAND_PREFIX)


def _board_current(board_events, cluster: str):
    from adaptive_apex.governance import assignments as AS
    hist = AS.fold(board_events).get(cluster) or []
    return (hist[-1] if hist else None), hist


def hand_event(health_root: str, board_events, *, cluster: str, session: str, verb: str,
               on: str, at: Optional[str] = None, **fields) -> dict:
    """Append one agent event on a board hand's row: refused unless the board
    reads `cluster` OPEN and held by `session`. `progressed` carries `step`
    (a FIX_DRILL step) and `next` (the next act, one line), optionally
    `files`, `commits` and `evidence`, and `notes` — research notes under
    `research/`, each proven COMMITTED by the caller's `committed(path)`
    predicate (F167 / CL-682: research a successor cannot read is not carried).
    `on` and `at` are the caller's clock, read once at the edge (Standing
    rules: determinism)."""
    if verb not in HAND_VERBS:
        raise ValueError(f"a hand row's verbs are {HAND_VERBS}; {verb!r} is not one of them")
    cur, _hist = _board_current(board_events, cluster)
    if cur is None or cur.state != "OPEN":
        raise ValueError(f"{cluster} has no OPEN hand on the board; only the board opens a hand row")
    if cur.session != session:
        raise ValueError(f"{cur.session} holds {cur.key}, not {session}")
    e = {"row": hand_row(cluster), "who": "agent", "verb": verb, "inst": cur.number,
         "session": session, "on": on}
    if at:
        e["at"] = at
    if verb == "progressed":
        step, nxt = fields.get("step"), str(fields.get("next") or "").strip()
        if not isinstance(step, int) or isinstance(step, bool) or not 1 <= step <= DRILL_STEPS:
            raise ValueError(f"step must be a FIX_DRILL step, 1..{DRILL_STEPS}")
        if not nxt:
            raise ValueError("next must name the next act, in one line")
        e.update(step=step, next=nxt[:NEXT_CHARS])
        for k in ("files", "commits"):
            if fields.get(k):
                e[k] = [str(x) for x in fields[k]]
        if fields.get("evidence"):
            e["evidence"] = str(fields["evidence"])
        if fields.get("notes"):
            e["notes"] = _committed_notes(fields["notes"], fields.get("committed"))
    _cp, ap = loop_paths(health_root)
    os.makedirs(os.path.dirname(ap), exist_ok=True)
    append_line(ap, json.dumps(e, sort_keys=True))
    return e


def hand_progress(agent_events, board_events, cluster: str) -> dict:
    """The current hand of `cluster` and where its build is: `latest` is the
    newest `progressed` of THIS instance (None when none), `previous` the last
    one of the instance before — so a re-handed session starts where the last
    one stopped, and says it is someone else's account."""
    cur, hist = _board_current(board_events, cluster)
    row = hand_row(cluster)
    by_inst: Dict[int, List[dict]] = defaultdict(list)
    for e in agent_events:
        if e.get("row") == row and e.get("who") == "agent" and e.get("verb") == "progressed":
            by_inst[int(e.get("inst") or 0)].append(e)
    n = cur.number if cur else 0
    prev = next((by_inst[i][-1] for i in range(n - 1, 0, -1) if by_inst.get(i)), None)
    return {"key": cur.key if cur else f"{cluster}#0", "session": cur.session if cur else None,
            "state": cur.state if cur else "ABSENT", "latest": (by_inst.get(n) or [None])[-1],
            "previous": prev, "count": len(by_inst.get(n) or []),
            "research": hand_research(agent_events, board_events, cluster)}


# --------------------------------------------------------------------------
# F167 / CL-682: the hand's RESEARCH, carried on the record
# --------------------------------------------------------------------------
#
# Research a session did lived in its private scratchpad: on 2026-11-12 four
# sessions held theirs there while research-only, and of 109 re-hands from a
# working session 73 had no note committed during the outgoing hand that named
# the cluster or its rows (research/R-F167-research-carry.md, measured). The
# record now carries the COMMITTED notes a hand recorded (`hand_event` with
# `notes`), every reader of a hand's progress shows them — across instances
# and across keys withdrawn into this one — and the two doors that end a hand
# for someone else (`tools/assignments.py` release and withdraw) read
# `carry_refusal` first.

NOTE_DIR = "research/"
#: the board name whose holds are placeholders, never research (dispatcher.BATCH_WRITER's value)
PLACEHOLDER_HOLDER = "amos-assistant"


def _committed_notes(notes, committed) -> List[str]:
    out: List[str] = []
    for n in notes:
        p = str(n).replace("\\", "/").strip()
        if not p.startswith(NOTE_DIR) or not p.endswith(".md") or ".." in p.split("/"):
            raise ValueError(f"a research note is a markdown file under {NOTE_DIR}, "
                             f"repo-relative; {n!r} is not one")
        if committed is None:
            raise ValueError("a note must be proven committed: pass the committed(path) check")
        if not committed(p):
            raise ValueError(f"{p} is not committed: commit it first, or a successor cannot read it "
                             "(CL-682)")
        if p not in out:
            out.append(p)
    return out


def _predecessors(board_events, cluster: str) -> List[str]:
    """`cluster` and every key withdrawn into it, transitively (CL-343's
    `moved_to`), oldest first, each once."""
    from adaptive_apex.governance import assignments as AS
    state = AS.fold(board_events)
    seen, todo = [cluster], [cluster]
    while todo:
        tgt = todo.pop()
        for k, hist in sorted(state.items()):
            if k not in seen and any(a.moved_to == tgt for a in hist):
                seen.append(k)
                todo.append(k)
    return list(reversed(seen))


def hand_research(agent_events, board_events, cluster: str) -> List[dict]:
    """Every committed note recorded on `cluster`'s hand row, in any instance,
    or on a key withdrawn into it: one entry per note path, the first record of
    it, as {note, cluster, session, on, inst}."""
    rows = {hand_row(k): k for k in _predecessors(board_events, cluster)}
    out: Dict[str, dict] = {}
    for e in agent_events:
        if e.get("row") in rows and e.get("who") == "agent":
            for n in e.get("notes") or []:
                out.setdefault(n, {"note": n, "cluster": rows[e["row"]], "session": e.get("session"),
                                   "on": e.get("on"), "inst": e.get("inst")})
    return list(out.values())


def recorded_notes(live) :
    """F160 / CL-751: a reader, cluster key -> the note paths recorded on its hand (`hand_research`), over the
    LIVE root's fix-loop log and assignments board, each read once. The dispatcher takes it as a parameter
    (`read_world(notes=...)`), because the dispatcher is in the loops' import closure and this module is not."""
    from adaptive_apex.governance import assignments as AS
    agent = _rows(loop_paths(os.path.join(str(live), "data", "health"))[1])
    board = AS._rows(AS.ledger_path(None))
    return lambda cluster: [n["note"] for n in hand_research(agent, board, cluster)]


def carry_refusal(agent_events, board_events, cluster: str) -> Optional[str]:
    """Why a hand may not be released or withdrawn yet, or None. Refused only
    when a WORKING session holds the OPEN hand and no committed note is on
    record for the cluster: an assistant's placeholder hold, or no open hand,
    carries nothing. The escape is a stated reason (`--no-note WHY`), recorded."""
    cur, _hist = _board_current(board_events, cluster)
    if cur is None or cur.state != "OPEN" or cur.session == PLACEHOLDER_HOLDER:
        return None
    if hand_research(agent_events, board_events, cluster):
        return None
    return (f"{cluster} is held by {cur.session} and no research note is on record for it "
            f"(CL-682): have the session commit its note under {NOTE_DIR} and record it with "
            f"`scripts/fix_loop.py progress {cluster} --step N --next TEXT --note PATH`, or pass "
            f"--no-note WHY saying why there is nothing to carry")


def open_hand_progress(health_root: str, board_events, session: str) -> List[dict]:
    """`hand_progress` for every OPEN hand `session` holds on the board."""
    from adaptive_apex.governance import assignments as AS
    agent = _rows(loop_paths(health_root)[1])
    keys = [c for c, h in sorted(AS.fold(board_events).items())
            if h and h[-1].state == "OPEN" and h[-1].session == session]
    return [hand_progress(agent, board_events, c) for c in keys]


def _one(e: dict) -> List[str]:
    out = [f"  at FIX_DRILL step {e.get('step')} ({e.get('on')}{' ' + e['at'] if e.get('at') else ''}, "
           f"{e.get('session')}); NEXT: {e.get('next')}"]
    if e.get("files"):
        out.append("  files in flight: " + ", ".join(e["files"]))
    if e.get("commits"):
        out.append("  commits: " + ", ".join(e["commits"]))
    if e.get("evidence"):
        out.append("  evidence: " + e["evidence"])
    return out


def progress_block(views: List[dict], budget: int = PROGRESS_BUDGET) -> str:
    """The text the hooks carry: each open hand's latest progress, or a line
    saying none was recorded, cut to `budget` (the cut said)."""
    lines = ["BUILD PROGRESS (the fix loop's builder log, F148 / CL-615): where each open hand's "
             "build was, as its builder recorded it"]
    for v in views:
        lines.append(f"{v['key']} (held by {v['session']}; {v['count']} progress row(s)):")
        if v.get("latest"):
            lines += _one(v["latest"])
        else:
            lines.append("  NO PROGRESS RECORDED for this hand")
        if v.get("previous") and not v.get("latest"):
            lines.append("  the previous hand stopped here:")
            lines += _one(v["previous"])
        if "research" in v:                 # F167 / CL-682
            if v["research"]:
                lines.append("  research on record (committed; read before researching again): "
                             + ", ".join(f"{r['note']} ({r['session']}, {r['on']})" for r in v["research"]))
            else:
                lines.append("  NO RESEARCH NOTE ON RECORD for this cluster (CL-682): commit research "
                             "under research/ as you go and record it with fix_loop.py progress --note "
                             "PATH; a scratchpad is lost at a clear")
    text = "\n".join(lines)
    if len(text) > budget:
        tail = "\n... (cut at the hook's budget; read the builder log for the rest)"
        text = text[: budget - len(tail)].rstrip() + tail
    return text
