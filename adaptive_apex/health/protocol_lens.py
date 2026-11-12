"""I38b HC-PROTOCOL-LENS — grade the estate against an EXTERNAL backtest
protocol, item by item, on reach and exercise; never on a name.

THE GAP, NAMED BEFORE THE BUILD (R3). Every check in this package measures
the estate against the estate's own spec. Seventeen rows of the fault log
are design ABSENCES — no point-in-time replay, no planted-leak gate, no
notifier — that a human found by reading the pipeline against something
outside it, and no check could have, because nothing outside it was on the
record. `config/protocol_reference.yaml` (I38a) is that something: the
Arnott-Harvey-Markowitz 2019 protocol expanded to gradeable items, with
Bailey et al.'s arithmetic and an alerting item, each carrying the modules
that would implement it and the exercise that would prove them. This module
grades each item nightly.

WHAT PRESENT MEANS, AND WHY A NAME IS NOT ENOUGH. The research note
(`research/R-I38-design-absence.md`, break test B1) graded nine items by
NAME against the capability inventory and read three PRESENT that were
absent or dead: "notifier" matched four modules on a tree with no notifier.
So an item is PRESENT only on two legs read from two records neither of
which this module writes:

  reach      a named module is in the import closure of something that RUNS
             — `data/health/reach.json`, I21's census, recomputed by the
             nightly before this runs. A module on disk that no loop and not
             the nightly imports is dead code, and dead code implements
             nothing. The census is read only through `reach.verified_reach`
             (F30, CL-129): trusted while its tree digest matches the tree,
             recomputed by the same walker when it does not, and a module
             it never listed as reached is never graded reached.
  exercise   the item's named receipt on the harness ledger passed on a day
             within the window — a planted truth the stage refused, or a
             measurement against the venue. A mechanism nobody has ever
             tried to fool is a claim.

The states, in order of what they ask of the reader:

  PRESENT        reached AND exercised and passed.
  FAILING        reached, exercised, did not pass — the item exists and does
                 not work. A finding, not a gap.
  UNEXERCISED    reached and nothing plants a truth against it — the planter
                 backlog (I38c builds four).
  ABSENT         no named module is reached — none exists, or those that do
                 are dead. The design-gap list, which is what Hussain asked
                 the checker to produce: PIT replay reads here tonight.
  RULED-ABSENT   absent by a dated ruling; listed with its addendum and the
                 condition that re-opens it; never alarmed (break test B3:
                 without this state three standing AMBERs teach the reader to
                 ignore the lens).
  NOT-GRADEABLE  a process item code cannot measure; listed with where its
                 evidence lives.

WHAT IT RAISES. One receipt per item, `HC.protocol.<item id>`: GREEN for
PRESENT, AMBER for ABSENT, SKIPPED (with the state named) for the rest —
FAILING included, because the exercise's own receipt already carries that
alarm and a second receipt on one condition is the R-002 shape; and one
summary, `HC.protocol.summary`, AMBER when any item is ABSENT, carrying the
design-gap list in full and the FAILING list for the reader. An ABSENT item is
a STANDING condition: it stays AMBER until built or ruled, and on
persistence `receipt_findings` files ONE work order keyed on the item and
does not re-file — which is the lens telling the operator that a design
element needs an upgrade, through the channel every other finding uses.

IN SHADOW FIRST (H68). The detector gate has no benchmark evidence for this
question until class K17 (a reference item whose module nothing reaches) is
planted fresh and caught; until then every would-be AMBER is reported as
"SHADOW — would read AMBER". The proof the research note asked for is PIT
replay reading ABSENT in shadow for seven nights while the human-only rows
stay silent.

WHAT IT CANNOT DO, STATED. The ceiling is the reference: seven of the
seventeen logged absences are the shape of the estate's own search space
and no protocol in the literature names them (reference `limits`). Reach is
IMPORT reach: a module imported and never called reads reached (I21's
`uncalled` list is the finer grain, not read here). The `faults:` mapping in
the reference is the proposal's claim; the nightly reading is the evidence.
"""
from __future__ import annotations

import datetime as _dt
import json
import os
from dataclasses import dataclass
from typing import Dict, List, Optional, Sequence, Tuple

from .ledger import CheckReceipt
from adaptive_apex.governance import jsonl_rows as _jsonl_rows  # CL-672

REFERENCE = os.path.join("config", "protocol_reference.yaml")
REACH = os.path.join("data", "health", "reach.json")
LEDGER = os.path.join("data", "health", "harness_ledger.jsonl")
REPORT = os.path.join("data", "health", "protocol_lens.json")
QUESTION = "HC.protocol"
COMPONENT = (50, "Harness itself")
#: An exercise counts only if its receipt is dated within this many days of
#: the run — a planted truth from a month ago says nothing about tonight.
#: Seven, a priori: the sealed-plant harness and the heavy run are weekly.
EXERCISE_WINDOW_DAYS = 7
#: The reach census must be at least this fresh or the lens declines to
#: grade: a stale census would grade yesterday's tree.
REACH_WINDOW_DAYS = 2

STATES = ("PRESENT", "FAILING", "UNEXERCISED", "ABSENT", "RULED-ABSENT",
          "NOT-GRADEABLE")
ALARMING = ("ABSENT", "FAILING")


@dataclass(frozen=True)
class ItemGrade:
    item_id: str
    item: str
    category: str
    state: str
    reason: str
    reach: Tuple[Tuple[str, str], ...]      #: (module, reached|unreached|missing)
    exercise: str                            #: one line on the exercise leg
    faults: Tuple[str, ...]


def load_reference(root: str = ".") -> Optional[dict]:
    path = os.path.join(root, REFERENCE)
    if not os.path.exists(path):
        return None
    import yaml
    with open(path, encoding="utf-8") as fh:
        ref = yaml.safe_load(fh)
    return ref if isinstance(ref, dict) and isinstance(ref.get("items"), list) else None


def load_reach(root: str = ".") -> Optional[dict]:
    path = os.path.join(root, REACH)
    try:
        with open(path, encoding="utf-8") as fh:
            got = json.load(fh)
    except (OSError, ValueError):
        return None
    return got if isinstance(got, dict) and isinstance(got.get("unreached"), list) else None


def _days_between(a: str, b: str) -> Optional[int]:
    try:
        return abs((_dt.date.fromisoformat(a) - _dt.date.fromisoformat(b)).days)
    except (TypeError, ValueError):
        return None


def reach_of(root: str, modules: Sequence[str], reach) -> Tuple[Tuple[str, str], ...]:
    """Per module: reached | unreached | uncensused | missing. A module not
    on disk is missing whatever the census says; otherwise its state is read
    from a POSITIVE record — `reach.ReachView` — never from absence.

    (F30, CL-129: this read "otherwise it is in a running closure", so a
    module born after the census was graded reached. Absence from a census
    is not presence in a closure.) ``reach`` is the view, or a raw census,
    which is verified against the tree here."""
    from .reach import ReachView, verified_reach

    view = reach if isinstance(reach, ReachView) else verified_reach(root, reach)
    out = []
    for m in modules:
        if not os.path.exists(os.path.join(root, m)):
            out.append((m, "missing"))
        else:
            out.append((m, view.state(m)))
    return tuple(out)


def newest_receipt(root: str, question_id: str, before_run: Optional[str] = None
                   ) -> Optional[dict]:
    """The newest harness-ledger row for a question, by file order (the
    ledger is append-only, so the last row is the newest). Rows dated
    ``before_run`` or earlier only when given, so tonight's own writes are
    not read as exercise."""
    path = os.path.join(root, LEDGER)
    if not os.path.exists(path):
        return None
    found = None
    with open(path, encoding="utf-8", errors="replace") as fh:
        for raw in _jsonl_rows.lines(fh):
            raw = raw.strip()
            if not raw or f'"{question_id}"' not in raw:
                continue
            try:
                row = json.loads(raw)
            except ValueError:
                continue
            if row.get("question_id") != question_id:
                continue
            if before_run and str(row.get("run_on", "")) > before_run:
                continue
            found = row
    return found


def exercise_of(root: str, exercise: Optional[dict], run_on: str
                ) -> Tuple[str, str]:
    """(passed | failed | not_run | stale | none, one line)."""
    if not exercise or not isinstance(exercise, dict) or not exercise.get("receipt"):
        return "none", "no exercise named — nothing plants a truth against this item"
    qid = str(exercise["receipt"])
    passed_when = tuple(exercise.get("passed_when") or ("GREEN",))
    row = newest_receipt(root, qid, before_run=run_on)
    if row is None:
        return "not_run", f"{qid}: no receipt on the harness ledger"
    age = _days_between(str(row.get("run_on", "")), run_on)
    if age is None or age > EXERCISE_WINDOW_DAYS:
        return "stale", (f"{qid}: newest receipt {row.get('run_on')} is outside the "
                         f"{EXERCISE_WINDOW_DAYS}-day window")
    outcome = str(row.get("outcome"))
    if outcome in passed_when:
        return "passed", f"{qid} {outcome} on {row.get('run_on')}"
    if outcome in ("SKIPPED", "ERROR"):
        return "not_run", f"{qid} {outcome} on {row.get('run_on')}: did not run"
    return "failed", f"{qid} {outcome} on {row.get('run_on')}: {str(row.get('detail', ''))[:160]}"


def grade_item(root: str, item: dict, reach, run_on: str) -> ItemGrade:
    iid = str(item.get("id"))
    name = str(item.get("item", ""))
    cat = str(item.get("category", ""))
    faults = tuple(str(f) for f in (item.get("faults") or ()))
    modules = [str(m) for m in (item.get("modules") or ())]
    reached = reach_of(root, modules, reach)
    if item.get("ruled_absent"):
        ra = item["ruled_absent"]
        return ItemGrade(iid, name, cat, "RULED-ABSENT",
                         f"absent by ruling, addendum {ra.get('addendum')} "
                         f"({ra.get('ruled_on')}); re-opens when {ra.get('reopens_when')}",
                         reached, "not asked of a ruled absence", faults)
    if item.get("not_gradeable"):
        return ItemGrade(iid, name, cat, "NOT-GRADEABLE",
                         str(item["not_gradeable"].get("reason", "a process item")).strip(),
                         reached, "not asked of a process item", faults)
    any_reached = any(s == "reached" for _m, s in reached)
    if not any_reached:
        if not modules:
            why = "no module in the estate is named as implementing it"
        else:
            why = "named module(s) " + ", ".join(f"{m} ({s})" for m, s in reached) + \
                  " — none in the import closure of anything that runs"
            if any(s == "uncensused" for _m, s in reached):
                why += (" (an uncensused module is one the census never listed as "
                        "reached and the closure could not be recomputed here: "
                        "absence from a census is not presence in a closure)")
        return ItemGrade(iid, name, cat, "ABSENT", why, reached,
                         "not asked — nothing reached to exercise", faults)
    status, line = exercise_of(root, item.get("exercise"), run_on)
    reached_names = ", ".join(m for m, s in reached if s == "reached")
    dead = [f"{m} ({s})" for m, s in reached if s != "reached"]
    dead_note = f"; also named and not reached: {', '.join(dead)}" if dead else ""
    if status == "passed":
        return ItemGrade(iid, name, cat, "PRESENT",
                         f"reached by {reached_names}; exercised: {line}{dead_note}",
                         reached, line, faults)
    if status == "failed":
        return ItemGrade(iid, name, cat, "FAILING",
                         f"reached by {reached_names}; exercise did not pass: {line}{dead_note}",
                         reached, line, faults)
    return ItemGrade(iid, name, cat, "UNEXERCISED",
                     f"reached by {reached_names}; {line}{dead_note}",
                     reached, line, faults)


def grade_all(root: str = ".", run_on: Optional[str] = None
              ) -> Tuple[Optional[str], List[ItemGrade], dict]:
    """(why_unmeasured or None, grades, census note)."""
    run_on = run_on or _dt.date.today().isoformat()
    ref = load_reference(root)
    if ref is None:
        return f"UNMEASURED — {REFERENCE} is absent or carries no items", [], {}
    reach = load_reach(root)
    if reach is None:
        return f"UNMEASURED — {REACH} is absent; the reach census must run first", [], {}
    age = _days_between(str(reach.get("run_on", "")), run_on)
    if age is None or age > REACH_WINDOW_DAYS:
        return (f"UNMEASURED — the reach census is dated {reach.get('run_on')}, "
                f"older than {REACH_WINDOW_DAYS} days; a stale census grades yesterday's tree",
                [], {})
    from .reach import verified_reach
    view = verified_reach(root, reach)
    grades = [grade_item(root, it, view, run_on) for it in ref["items"] if isinstance(it, dict)]
    # yaml reads bare dates as date objects; the record wants strings
    census = {"reference_version": ref.get("version"),
              "reference_recorded_on": str(ref.get("recorded_on")),
              "reach_run_on": str(reach.get("run_on")), "items": len(grades),
              "reach_basis": view.basis, "reach_note": view.note}
    return None, grades, census


def _receipt(run_on: str, qid: str, outcome: str, note: str, detail: str,
             shadow: bool) -> CheckReceipt:
    if shadow and outcome == "AMBER":
        outcome, detail = "SKIPPED", (
            "SHADOW — not adopted by the detector gate, so not raised; it "
            "would read AMBER: " + detail)
    return CheckReceipt(run_on=run_on, checker="CAPABILITY", component_no=COMPONENT[0],
                        component_label=COMPONENT[1], question_id=qid, outcome=outcome,
                        seed=None, inputs_note=note, detail=detail)


def protocol_receipts(run_on: str, root: str = ".", shadow: bool = False,
                      write_report: bool = True) -> List[CheckReceipt]:
    why, grades, census = grade_all(root, run_on)
    note = f"{REFERENCE}; {REACH}; {LEDGER} (exercise window {EXERCISE_WINDOW_DAYS}d)"
    if why:
        return [_receipt(run_on, QUESTION + ".summary", "SKIPPED", note, why, shadow)]
    out: List[CheckReceipt] = []
    by_state: Dict[str, List[str]] = {s: [] for s in STATES}
    for g in grades:
        by_state[g.state].append(g.item_id)
        if g.state == "PRESENT":
            outcome = "GREEN"
        elif g.state == "ABSENT":
            outcome = "AMBER"
        else:
            # FAILING is deliberately NOT an alarm here: the exercise's own
            # receipt (HC.plants.leak, cost.drift, ...) already carries it,
            # and a second receipt on the same condition is the R-002 shape
            # — one fact, two alarms, two work orders. The lens states it.
            outcome = "SKIPPED"
        detail = (f"protocol item {g.item_id} \"{g.item}\" ({g.category}) reads {g.state}: "
                  f"{g.reason}" + (f" [fault-log rows the mapping claims: {', '.join(g.faults)}]"
                                   if g.faults else ""))
        if g.state == "FAILING":
            detail += " — the exercise's own receipt carries the alarm; not raised twice"
        out.append(_receipt(run_on, f"{QUESTION}.{g.item_id}", outcome, note, detail, shadow))
    gaps = by_state["ABSENT"]
    failing = by_state["FAILING"]
    summary_outcome = "AMBER" if gaps else "GREEN"
    counts = ", ".join(f"{s} {len(v)}" for s, v in by_state.items())
    detail = (f"protocol reference v{census['reference_version']} ({census['items']} items) "
              f"graded on reach of {census['reach_run_on']} ({census['reach_basis']}: "
              f"{census['reach_note']}): {counts}. "
              + (f"DESIGN-GAP LIST (ABSENT): {', '.join(gaps)}. " if gaps else "no item ABSENT. ")
              + (f"FAILING: {', '.join(failing)}. " if failing else "")
              + (f"planter backlog (UNEXERCISED): {', '.join(by_state['UNEXERCISED'])}."
                 if by_state["UNEXERCISED"] else ""))
    out.insert(0, _receipt(run_on, QUESTION + ".summary", summary_outcome, note, detail, shadow))
    if write_report:
        path = os.path.join(root, REPORT)
        try:
            os.makedirs(os.path.dirname(path), exist_ok=True)
            rec = {"run_on": run_on, "shadow": shadow, "census": census,
                   "by_state": by_state,
                   "items": [{"id": g.item_id, "item": g.item, "category": g.category,
                              "state": g.state, "reason": g.reason,
                              "reach": [list(r) for r in g.reach], "exercise": g.exercise,
                              "faults": list(g.faults)} for g in grades]}
            tmp = path + ".tmp"
            with open(tmp, "w", encoding="utf-8") as fh:
                json.dump(rec, fh, indent=1, sort_keys=True)
            os.replace(tmp, path)
        except OSError:
            pass
    return out


def report_lines(root: str = ".", path: Optional[str] = None,
                 run_on: Optional[str] = None) -> List[str]:
    """The nightly's words-on-top block, from the record this module wrote.
    With ``run_on``, a record from another day reads as not graded tonight —
    "not graded" means nothing ran, never that nothing was wrong."""
    path = path or os.path.join(root, REPORT)
    try:
        with open(path, encoding="utf-8") as fh:
            rec = json.load(fh)
    except (OSError, ValueError):
        return ["PROTOCOL LENS (I38b): not graded — no record"]
    if run_on and rec.get("run_on") != run_on:
        return [f"PROTOCOL LENS (I38b): not graded tonight — newest record is {rec.get('run_on')}"]
    by = rec.get("by_state", {})
    head = (f"PROTOCOL LENS (I38b){' — SHADOW' if rec.get('shadow') else ''}: "
            + ", ".join(f"{s} {len(by.get(s, []))}" for s in STATES))
    lines = [head]
    for it in rec.get("items", []):
        if it["state"] in ALARMING:
            lines.append(f"  {it['state']:<8} {it['id']:<5} {it['item']} — {it['reason'][:150]}")
    return lines
