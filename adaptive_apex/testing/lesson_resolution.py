"""Lesson RESOLUTION — what closes a filed lesson, by the lesson's own
cause, from the records that would show it closed (charter build order
addendum 21, row F5; 2026-09-20).

The lessons ledger (``data/forward/lessons.jsonl``) is append-only and
carries NO resolution field - it never did (C9's line read one that does
not exist; the H33 class, schema assumed not sampled). Nothing may write
into that ledger. Resolution is therefore its OWN append-only store,
``data/forward/lesson_resolutions.jsonl``, one row per resolved lesson,
appended by the tester loop at the end of a cycle, DERIVED from later
records by the rule the cause names:

* ``intake_mismatch`` (tester intake HALTED - no scorecard row; "regenerate
  the scorecard from the records and re-verify") resolves when the row the
  lesson said was missing EXISTS: a tester registry row for the strategy
  (``data/tester/registry.jsonl``, ``scorecard_status``) whose
  ``verified_on`` is on or after the lesson's date (the halt and the
  regeneration may share a day - measured: S-BG-8878, 2026-09-11) - or
  when the tester later ADMITS the strategy (a ``loop_progress`` row whose
  ``intake.admitted`` names it, on a later cycle). The evidence is that
  row; ``resolved_on`` is its own date.
* ``data_revision`` (a recorded signal flipped on recomputation) resolves
  when a later T0 parity row for the strategy (``data_date`` after the
  lesson's) reads ``PARITY_OK``. The evidence is that row.
* any other cause has no rule: never resolved by this module, listed as
  ``unruled`` so the gap is visible, never silently open.

No clock: ``resolved_on`` is the evidence record's own date; ``recorded_on``
is the cycle day the loop threads in. Idempotent: a lesson resolves once
(keyed by ``lesson_id``); a second pass appends nothing.

Research: charter ``research/R-F5-lesson-resolution.md``.
"""
from __future__ import annotations

import json
import os
from typing import Dict, Iterable, List, Mapping, Optional, Sequence, Set
from adaptive_apex.governance import jsonl_rows as _jsonl_rows  # CL-672
from adaptive_apex.governance.locked_append import open_append

LESSONS = "data/forward/lessons.jsonl"
RESOLUTIONS = "data/forward/lesson_resolutions.jsonl"
TESTER_PROGRESS = "data/tester/loop_progress.jsonl"
T0_PARITY = "data/tester/t0_parity.jsonl"
REGISTRY = "data/tester/registry.jsonl"

RULES = {
    "intake_mismatch": ("a tester registry row for the strategy exists with verified_on on or after "
                        "the lesson (the scorecard row the lesson said was missing), or the tester "
                        "admitted it on a later cycle (loop_progress intake.admitted)"),
    "data_revision": "a later T0 parity row for the strategy reads PARITY_OK (t0_parity data_date after the lesson)",
}


def _read(path: str) -> Optional[list]:
    if not os.path.exists(path):
        return None
    out = []
    with open(path, encoding="utf-8", errors="replace") as fh:
        for line in _jsonl_rows.lines(fh):
            line = line.strip()
            if line:
                try:
                    out.append(json.loads(line))
                except ValueError:
                    continue
    return out


def admissions(progress: Sequence[dict]) -> Dict[str, List[str]]:
    """strategy_id -> the cycle days it was admitted on (from the tester's
    own progress rows)."""
    out: Dict[str, List[str]] = {}
    for row in progress:
        day = str(row.get("cycle_on") or "")
        for sid in ((row.get("intake") or {}).get("admitted") or []):
            if day:
                out.setdefault(str(sid), []).append(day)
    return out


def parity_ok_days(parity: Sequence[dict]) -> Dict[str, List[str]]:
    out: Dict[str, List[str]] = {}
    for row in parity:
        if row.get("verdict") == "PARITY_OK" and row.get("data_date"):
            out.setdefault(str(row.get("strategy_id")), []).append(str(row["data_date"]))
    return out


def registry_days(registry: Sequence[dict]) -> Dict[str, List[str]]:
    """strategy_id -> the verified_on days of its registry rows (the
    scorecard rows an intake halt said were missing)."""
    out: Dict[str, List[str]] = {}
    for row in registry:
        if row.get("strategy_id") and row.get("verified_on"):
            out.setdefault(str(row["strategy_id"]), []).append(str(row["verified_on"]))
    return out


def resolve(lessons: Sequence[dict], progress: Optional[Sequence[dict]],
            parity: Optional[Sequence[dict]],
            registry: Optional[Sequence[dict]] = None) -> dict:
    """{'resolved': [row...], 'unruled': [cause...], 'open': n} - a
    resolution row per REAL lesson whose cause's rule holds on a record
    dated on/after (registry) or after (admission, parity) the lesson. An
    absent record store resolves nothing of its kind (never a guess)."""
    adm = admissions(progress or [])
    pok = parity_ok_days(parity or [])
    regd = registry_days(registry or [])
    resolved: List[dict] = []
    unruled: Set[str] = set()
    open_n = 0
    #: ids already resolved IN THIS PASS. A lesson filed many times is still
    #: ONE lesson, and this function's contract is "a resolution row per REAL
    #: lesson". Without this it emitted one row per lesson ROW: measured
    #: 2026-10-02, 424 rows for 15 lessons, the counts mirroring the legacy
    #: REAL-row counts exactly (88, 75, 36 ...). `append_resolutions` dedupes
    #: against the STORE, which catches a second run and not a first.
    #: One pass per LESSON, not per lesson ROW — for the open tally as much
    #: as for the resolved one. A lesson filed four times and unresolved is
    #: ONE open lesson; counting it four times inflated `open` in exactly the
    #: way the resolutions were inflated (measured 537 rows, 2026-10-02).
    handled: Set[str] = set()
    for les in lessons:
        if les.get("kind") != "REAL":
            continue
        lid = str(les.get("lesson_id") or "")
        if lid and lid in handled:
            continue        # already counted this pass, resolved or open
        cause = str(les.get("cause") or "")
        sid = str(les.get("strategy_id") or "")
        filed = str(les.get("date") or "")
        if cause == "intake_mismatch":
            rows_on = sorted(d for d in regd.get(sid, []) if d >= filed) if registry is not None else []
            if rows_on:
                handled.add(lid)
                resolved.append({"lesson_id": les.get("lesson_id"), "strategy_id": sid,
                                 "cause": cause, "filed": filed, "resolved_on": rows_on[0],
                                 "rule": RULES[cause],
                                 "evidence": f"{REGISTRY}: {sid} scorecard row verified_on {rows_on[0]}"})
                continue
            later = sorted(d for d in adm.get(sid, []) if d > filed) if progress is not None else []
            if later:
                handled.add(lid)
                resolved.append({"lesson_id": les.get("lesson_id"), "strategy_id": sid,
                                 "cause": cause, "filed": filed, "resolved_on": later[0],
                                 "rule": RULES[cause],
                                 "evidence": f"{TESTER_PROGRESS}: cycle {later[0]} intake.admitted names {sid}"})
                continue
        elif cause == "data_revision":
            later = sorted(d for d in pok.get(sid, []) if d > filed) if parity is not None else []
            if later:
                handled.add(lid)
                resolved.append({"lesson_id": les.get("lesson_id"), "strategy_id": sid,
                                 "cause": cause, "filed": filed, "resolved_on": later[0],
                                 "rule": RULES[cause],
                                 "evidence": f"{T0_PARITY}: {sid} data_date {later[0]} verdict PARITY_OK"})
                continue
        else:
            unruled.add(cause)
        handled.add(lid)
        open_n += 1
    return {"resolved": resolved, "unruled": sorted(unruled), "open": open_n}


def append_resolutions(root: str, recorded_on: str) -> dict:
    """Append the resolutions not yet on the store; return what was
    appended and what stays open. ``recorded_on`` is the cycle day the
    caller threads in (never a clock read here)."""
    lessons = _read(os.path.join(root, LESSONS))
    if lessons is None:
        return {"appended": 0, "open": 0, "unruled": [], "note": "lessons ledger absent"}
    have = {str(r.get("lesson_id")) for r in (_read(os.path.join(root, RESOLUTIONS)) or [])}
    out = resolve(lessons, _read(os.path.join(root, TESTER_PROGRESS)),
                  _read(os.path.join(root, T0_PARITY)),
                  _read(os.path.join(root, REGISTRY)))
    new = [r for r in out["resolved"] if str(r.get("lesson_id")) not in have]
    path = os.path.join(root, RESOLUTIONS)
    if new:
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open_append(path, "a", encoding="utf-8") as fh:
            for r in new:
                fh.write(json.dumps(dict(r, recorded_on=recorded_on), ensure_ascii=False) + "\n")
                fh.flush()  # F98 / CL-336: one write call per record
    return {"appended": len(new), "already": len(out["resolved"]) - len(new),
            "open": out["open"], "unruled": out["unruled"]}


def resolved_ids(root: str) -> Optional[Set[str]]:
    """The lesson ids with a resolution on record; None when the store is
    absent (the reader says 'no resolution store', never 'none resolved')."""
    rows = _read(os.path.join(root, RESOLUTIONS))
    return None if rows is None else {str(r.get("lesson_id")) for r in rows}


def fold_closures(lessons_rows: Iterable[Mapping],
                  resolution_rows: Iterable[Mapping] = ()) -> Dict[str, dict]:
    """lesson_id -> the lesson row with its closure folded in (F17 / CL-1138,
    CL-1211). Pure; reads rows already read.

    A lesson closes in EITHER of two stores, and neither writes the lesson
    row's own ``resolved`` (it is written False and never updated): a
    ``RESOLUTION`` event row in the lessons ledger
    (``decay_monitor.resolve_lesson``: IMPLEMENTED, or declined with a
    reason), or a row in ``lesson_resolutions.jsonl`` (this module, by the
    cause's own rule). A folded row reads ``resolved`` True and
    ``closed_by`` names the store; ``resolution`` is the event's value, or
    None for a rule closure (the condition cleared on a later record: not a
    retirement). The same rule as ``forward_judge._lessons_by_strategy``,
    which now reads through this. A RESOLUTION row with no lesson before it
    closes nothing (decay_monitor's own fold)."""
    folded: Dict[str, dict] = {}
    for row in lessons_rows:
        if row.get("event") == "RESOLUTION":
            base = folded.get(row.get("lesson_id"))
            if base is not None:
                base.update(resolved=True, resolution=row.get("resolution"),
                            closed_by="RESOLUTION")
        elif row.get("kind") == "SEEN" and str(row.get("lesson_id")) in folded:
            # F50 / CL-1240 (2026-12-25): F20's SEEN row says the lesson's
            # condition persists; it is not the lesson. It replaced the
            # lesson row here, so a deduplicated lesson read as kind SEEN and
            # left every REAL reader (measured: 11 ids on the ledger end on a
            # SEEN row). The lesson row stays; the day is kept beside it.
            folded[str(row["lesson_id"])]["last_seen"] = row.get("date")
        elif "lesson_id" in row:
            folded[str(row["lesson_id"])] = dict(row)
    for row in resolution_rows:
        base = folded.get(str(row.get("lesson_id")))
        if base is not None and not base.get("resolved"):
            base.update(resolved=True, closed_by=RESOLUTIONS)
    return folded
