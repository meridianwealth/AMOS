"""Chain receipts for recorded events — idempotent (Builder Track G-03A).

Receipting happens at the EVENT, never at the projection: the emitter
reads the chain, it never writes it. This script is the Phase-A writer —
it walks the event stores and chains anything not yet receipted, keyed
by event identity, so re-running it appends nothing new. It is invoked
from the tester loop's cycle (and runnable by hand); a future live fills
writer receipts at write time and this backfill becomes a no-op.

What gets a receipt, and why exactly these:
  - fills (data/forward/fills_unattributed.jsonl), keyed fill_id — the
    consequence chain the design's `fills.rcp` names (CR-017).
  - lessons (data/forward/lessons.jsonl), keyed lesson_id, ONLY rows of
    kind REAL that carry a response_route — CR-007's learned law needs
    evidence + a named downstream effect; a lesson without a stated
    response has no effect to name, so it is not receipted as learning.
  - drills (data/health/adversarial_runs.jsonl), keyed run_id — G-05's
    drill files a receipt before its result counts (law: receipts
    precede consequences).
  - changes (data/prospecting/fabric_ledger.jsonl), keyed change_id —
    CR-007's learned ledger publishes only a CHANGE (CL-381, ruled in
    addendum 886, option a): a named component changed a parameter or a
    label, with its old and new values. The one producer whose record
    carries both is the focus allocator's focus SET: when one tick's
    FOCUS_DECISION patches differ from the previous tick's, that is a
    change, its old value read from the previous tick's rows HERE, at
    the event, never inferred at read time. A SHADOW_PROMOTION is not
    one: measured on the live ledger, 0 of 23 promotions entered the
    next tick's focus, so a promotion changed nothing
    (research/R-F110-learned-gate-cr007.md).
    *Dated note, 2026-11-13 (F170 / CL-687, session A8):* from this date
    the allocator APPLIES a promotion at the next allocating tick, so an
    applied promotion is a focus-set change and is chained here like any
    other, its FOCUS_DECISION reason naming the promotion. The
    SHADOW_PROMOTION row itself is still not a change: it records the
    challenge's verdict, and the change is the next tick's focus
    (research/R-F170-shadow-promotion-applied.md).

Timestamps are threaded from each event's own record — this script
never reads the wall clock (estate determinism rule).

Each event is receipted through `receipts.append_once` (F113 / CL-393,
2026-10-26): the find that decides an event is new and the append that
receipts it hold one lock, so two backfills running at once (the tester
loop and a hand run, or two releases) cannot receipt one event twice.
Before, the find and the append were two unlocked steps.
"""

from __future__ import annotations

import json
import os
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from adaptive_apex.reporting import receipts
from adaptive_apex.governance import jsonl_rows as _jsonl_rows  # CL-672


def _rows(path):
    try:
        with open(path, encoding="utf-8") as fh:
            return [json.loads(l) for l in _jsonl_rows.lines(fh) if l.strip()]
    except (OSError, json.JSONDecodeError):
        return []


def _fill_day(f):
    try:
        return time.strftime("%Y-%m-%d",
                             time.localtime(float(f.get("executed_at"))))
    except (TypeError, ValueError):
        return str(f.get("captured_on", "?"))


#: The fabric ledger, relative to the root; the change receipt names it so
#: the learned gate can reproduce the change from it.
FABRIC_LEDGER = "data/prospecting/fabric_ledger.jsonl"
FOCUS_COMPONENT = "prospecting.focus_allocator"
FOCUS_EFFECT = ("the focus set is where the next-level looks go "
                "(scripts/run_prospecting.py focus ranks, each look "
                "authorised by the budget governor)")


def _fabric_rows(path):
    """FOCUS_DECISION and INDEX_VALUE rows only: the ledger is large, so a
    line is parsed only when it names one of the two events."""
    out = []
    try:
        with open(path, encoding="utf-8") as fh:
            for line in _jsonl_rows.lines(fh):
                if ('"FOCUS_DECISION"' not in line
                        and '"INDEX_VALUE"' not in line):
                    continue
                try:
                    row = json.loads(line)
                except ValueError:
                    continue
                if isinstance(row, dict):
                    out.append(row)
    except OSError:
        return []
    return out


def _tick_of(entry_id, marker):
    """The allocator's tick id: entry ids are f"{tick}-focus-{patch}" and
    f"{tick}-idx-{patch}" (`focus_allocator.allocate_attention`)."""
    eid = str(entry_id or "")
    return eid.split(marker, 1)[0] if marker in eid else None


def focus_set_changes(rows) -> list:
    """One CR-007 change event per allocator TICK whose focus set differs
    from the previous tick's. A tick is the prefix of the FOCUS_DECISION
    entry ids, never the date: five dates on the live ledger hold several
    ticks (up to eleven) with different sets, and a date's union is a set
    no tick ever had. Ticks are ordered by first appearance in the
    append-only ledger. The old value is the previous tick's set, the new
    value this tick's, and the reproducing rows are both ticks'
    FOCUS_DECISION entry ids. The evidence is this tick's INDEX_VALUE rows
    (the index the focus is the top-k of), its window the two ticks' dates.
    A first tick has no old value and so is no change; an unchanged set is
    no change."""
    focus, day_of, index_n, order = {}, {}, {}, []
    for r in rows:
        day = str(r.get("occurred_at") or "")[:10]
        if not day:
            continue
        if r.get("event") == "FOCUS_DECISION" and r.get("patch_id"):
            tick = _tick_of(r.get("entry_id"), "-focus-")
            if tick is None:
                continue
            if tick not in focus:
                focus[tick] = {}
                day_of[tick] = day
                order.append(tick)
            focus[tick][str(r["patch_id"])] = str(r.get("entry_id"))
        elif r.get("event") == "INDEX_VALUE":
            tick = _tick_of(r.get("entry_id"), "-idx-")
            if tick is not None:
                index_n[tick] = index_n.get(tick, 0) + 1
    out = []
    for prev, tick in zip(order, order[1:]):
        old, new = sorted(focus[prev]), sorted(focus[tick])
        if old == new:
            continue
        gone = [p for p in old if p not in focus[tick]]
        came = [p for p in new if p not in focus[prev]]
        out.append({
            "change_id": f"focus:{tick}",
            "day": day_of[tick],
            "crew": "prospecting",
            "component": FOCUS_COMPONENT,
            "param": "focus set",
            "old": old, "new": new,
            "what": f"focus set (tick {tick}): " + " ".join(
                [f"-{p}" for p in gone] + [f"+{p}" for p in came]),
            "window": f"{day_of[prev]}..{day_of[tick]} (ticks {prev}..{tick})",
            "n": index_n.get(tick, 0),
            "source": f"{FABRIC_LEDGER} (INDEX_VALUE rows of tick {tick})",
            "effect": FOCUS_EFFECT,
            "reproduce": {"store": FABRIC_LEDGER, "field": "patch_id",
                          "event": "FOCUS_DECISION",
                          "old_ids": sorted(focus[prev].values()),
                          "new_ids": sorted(focus[tick].values())},
        })
    return out


def run(root: str) -> dict:
    """The backfill. A chain the anchor refuses (CL-404: BEHIND under the
    refuse policy, or DIVERGED) is RETURNED as a refusal with its reason —
    the tester loop swallows exceptions, so a raise would say nothing."""
    try:
        return _run(root)
    except ValueError as exc:
        return {"chained": 0, "posture": "REFUSED", "reason": str(exc)[:300]}


def _run(root: str) -> dict:
    path = receipts.chain_path(root)
    state = receipts.verify(path)
    if state["posture"] not in (receipts.EMPTY, receipts.VALID):
        return {"chained": 0, "posture": state["posture"],
                "reason": state["reason"]}

    chained = 0
    held = _rows(os.path.join(root, "data/forward/fills_unattributed.jsonl"))
    # F315 / CL-1368: read the chain against the held store BEFORE receipting.
    # A held fill whose receipt it contradicts (DRIFTED) or whose key two held
    # rows dispute (CONFLICT) is never receipted again: a second receipt
    # would launder the edit. Keyed by (venue, fill_id): a fill id is the
    # venue's, so another venue's fill reusing one gets its own receipt.
    before = receipts.reconcile_fills(path, held)
    refused = set(before["drifted"]) | set(before["conflicting"])
    for f in held:
        fid = f.get("fill_id")
        if fid and receipts.fill_key(f) not in refused:
            _row, new = receipts.append_once(
                path, t=_fill_day(f), kind="fill", key="fill_id",
                match_keys=("venue",), event=receipts.fill_event(f))
            chained += new

    for l in _rows(os.path.join(root, "data/forward/lessons.jsonl")):
        lid = l.get("lesson_id")
        if (l.get("kind") == "REAL" and lid
                and str(l.get("response_route") or "").strip()):
            _row, new = receipts.append_once(
                path, t=str(l.get("date", "?")), kind="lesson",
                key="lesson_id",
                event={"lesson_id": lid,
                       "source": l.get("source"),
                       "strategy_id": l.get("strategy_id"),
                       "cause": l.get("cause"),
                       "response_route": l.get("response_route")})
            chained += new

    for d in _rows(os.path.join(root, "data/health/adversarial_runs.jsonl")):
        rid = d.get("run_id")
        if rid:
            _row, new = receipts.append_once(
                path, t=str(d.get("run_on", "?")), kind="drill", key="run_id",
                event={"run_id": rid, "clazz": d.get("clazz"),
                       "mode": d.get("mode"),
                       "outcome": d.get("outcome")})
            chained += new

    for c in focus_set_changes(_fabric_rows(os.path.join(root, FABRIC_LEDGER))):
        if c["n"] < 1:
            continue          # no index evidence that tick: not citable (CR-007)
        _row, new = receipts.append_once(
            path, t=c["day"], kind="change",
            key="change_id", event=c)
        chained += new

    final = receipts.verify(path)
    rec = receipts.reconcile_fills(path, held)
    return {"chained": chained, "posture": final["posture"],
            "rows": final["rows"],
            # CL-1368: what the chain says of the held store after this pass
            "fills": {"attested": len(rec["attested"]),
                      "unreceipted": rec["unreceipted"],
                      "drifted": sorted(rec["drifted"]),
                      "conflicting": rec["conflicting"],
                      "orphaned": rec["orphaned"]}}


if __name__ == "__main__":
    root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    print(json.dumps(run(root)))
