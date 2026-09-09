"""The constant watcher — tick-cadence monitoring between nightly runs.

Built 2026-09-07 on operator instruction: *"we don't know, maybe current
loops aren't optimized enough to give us a go-live-ready strategy and our
checker will find out and report through constant monitoring."*

So this watches TWO things, every few minutes, token-free (pure local
Python — no LLM anywhere in this path):

1. MONEY-PATH INVARIANTS (absolute, no baselines needed): the kill
   switch present and parseable; the authority sign-off present; every
   recorded fill either strategy-attributed or HELD with a reason; a
   promotion past T1 triggering the owed-store checks the instant it
   happens rather than at 02:30.

2. THE FUNNEL — is the estate CONVERGING on a live-ready strategy?
   Stations measured from the loops' own records:
     spawns -> intake (admitted vs halted) -> T0 parity -> T1 paper
     (n climbing toward the 30 floor, T-R3) -> T2 gate.
   A funnel that is RUNNING but NOT MOVING is the failure the operator
   named: every loop green, no strategy ever reaching the gate. Stall
   rule: a station's progress metric unchanged for STALL_DAYS distinct
   days is a finding that names the station and the blocking reason from
   the records themselves.

STALL_DAYS = 3 — chosen a priori: one day is a pause, two a coincidence
under watch, three a pattern (the same three-count the estate uses for
consecutive-amber escalation and H33 recurrence). Provisional; re-ruled
from measured funnel velocity once phases of history exist.

QUIET BY DESIGN: a cycle that finds nothing appends NOTHING to the
harness ledger (288 cycles/day of green receipts would bury the record).
Every cycle updates the heartbeat file; the nightly runner alarms if the
heartbeat goes stale. Alarms are deduped per (finding, day) so a standing
stall reports once per day, not 288 times.
"""

from __future__ import annotations

import json
import os
import re
from dataclasses import dataclass
from typing import Dict, List, Optional, Tuple

from .finding import REQUIRED_VERIFICATION
from .ledger import CheckReceipt, HarnessLedger

HEARTBEAT_BASENAME = "watcher_heartbeat.json"
STATE_BASENAME = "watcher_state.json"
FUNNEL_BASENAME = "funnel_history.jsonl"

#: See module docstring. Provisional, a priori (the estate's three-count).
STALL_DAYS = 3

_N_FLOOR = re.compile(r"n=(\d+)\s+below the 30 floor")


class WatcherState:
    """Change-detection + dedupe state. A cache, not evidence."""

    def __init__(self, root: str = "data/health") -> None:
        self.root = root
        self.path = os.path.join(root, STATE_BASENAME)
        self.data: Dict[str, object] = {"alarmed": {}, "funnel_days": {}}
        if os.path.exists(self.path):
            try:
                with open(self.path, encoding="utf-8") as fh:
                    self.data = json.load(fh)
            except (OSError, json.JSONDecodeError):
                pass

    def already_alarmed(self, key: str, day: str) -> bool:
        return self.data.setdefault("alarmed", {}).get(key) == day

    def mark_alarmed(self, key: str, day: str) -> None:
        self.data.setdefault("alarmed", {})[key] = day

    def persist(self) -> None:
        os.makedirs(self.root, exist_ok=True)
        with open(self.path, "w", encoding="utf-8") as fh:
            json.dump(self.data, fh, sort_keys=True)


def _read_json(path):
    try:
        with open(path, encoding="utf-8") as fh:
            return json.load(fh)
    except (OSError, json.JSONDecodeError, UnicodeDecodeError):
        return None


def _read_jsonl(path, limit=5000):
    if not os.path.exists(path):
        return None
    out = []
    try:
        with open(path, encoding="utf-8") as fh:
            for i, line in enumerate(fh):
                if i >= limit:
                    break
                line = line.strip()
                if line:
                    try:
                        out.append(json.loads(line))
                    except json.JSONDecodeError:
                        continue
    except OSError:
        return None
    return out


# --------------------------------------------------------------------------
# The funnel snapshot: one row per day, from the loops' own records.
# --------------------------------------------------------------------------

def funnel_snapshot(root: str = ".") -> Dict[str, object]:
    """Progress metrics per station. Every figure names its record."""
    snap: Dict[str, object] = {}
    reg = _read_jsonl(os.path.join(root, "data/tester/registry.jsonl"))
    snap["registry_rows"] = len(reg) if reg is not None else None

    lp = _read_jsonl(os.path.join(root, "data/tester/loop_progress.jsonl"))
    if lp:
        last = lp[-1]
        intake = last.get("intake") or {}
        snap["intake_admitted"] = len(intake.get("admitted") or [])
        snap["intake_halted"] = len(intake.get("halted") or [])
        snap["intake_halt_reason"] = (str((intake.get("halted") or [""])[0])
                                      [:120])

    par = _read_jsonl(os.path.join(root, "data/tester/t0_parity.jsonl"))
    snap["parity_rows"] = len(par) if par is not None else None

    t2 = _read_json(os.path.join(root, "data/tester/t2_status.json"))
    if t2:
        ns = []
        states: Dict[str, int] = {}
        for sid, st in (t2.get("status") or {}).items():
            states[st.get("state", "?")] = states.get(st.get("state", "?"), 0) + 1
            m = _N_FLOOR.search(str(st.get("why", "")))
            if m:
                ns.append(int(m.group(1)))
        snap["t2_states"] = states
        snap["t1_n_toward_30_floor"] = sorted(ns, reverse=True)
    return snap


def _progress_signature(snap: Dict[str, object]) -> str:
    """What 'movement' means: any of these changing is progress. A
    backfilled day is marked: its n/parity fields are UNKNOWN, not
    unchanged, so the full-stall rule must never count it as evidence of
    stillness (its first run did exactly that, 2026-09-07 — corrected
    the same cycle; the intake-starvation rule, whose fields ARE
    comparable across backfill, carries that finding instead)."""
    return json.dumps({
        "reg": snap.get("registry_rows"),
        "adm": snap.get("intake_admitted"),
        "par": snap.get("parity_rows"),
        "n": snap.get("t1_n_toward_30_floor"),
        "states": snap.get("t2_states"),
        "backfilled": "backfilled_from" in snap,
    }, sort_keys=True)


def record_funnel_day(snap: Dict[str, object], day: str,
                      state: WatcherState, root: str = "data/health",
                      ) -> None:
    days: Dict[str, str] = state.data.setdefault("funnel_days", {})
    if day in days:
        return
    days[day] = _progress_signature(snap)
    os.makedirs(root, exist_ok=True)
    with open(os.path.join(root, FUNNEL_BASENAME), "a",
              encoding="utf-8") as fh:
        fh.write(json.dumps({"day": day, **snap}, sort_keys=True,
                            default=str) + "\n")


def intake_starving(state: WatcherState, health_root: str = "data/health",
                    ) -> Optional[Tuple[List[str], str]]:
    """The specific stall the estate is suspected of TODAY: cycles run,
    intake admits nothing, and the halted list is non-empty — the feed
    and the authority disagree, so the tester starves and no strategy can
    ever reach the gate. Judged over the last STALL_DAYS recorded days
    (backfilled history counts: admitted/halted are comparable across
    live and backfilled rows). Returns (days, first reason) or None."""
    rows = _read_jsonl(os.path.join(health_root, FUNNEL_BASENAME))
    if not rows:
        return None
    by_day = {r["day"]: r for r in rows if "day" in r}
    recent = sorted(by_day)[-STALL_DAYS:]
    if len(recent) < STALL_DAYS:
        return None
    if all(by_day[d].get("intake_admitted") == 0
           and (by_day[d].get("intake_halted") or 0) > 0 for d in recent):
        return recent, str(by_day[recent[-1]].get("intake_halt_reason", ""))
    return None


def stalled_stations(state: WatcherState) -> List[str]:
    """Signatures identical across the last STALL_DAYS distinct recorded
    days = the funnel is running without moving."""
    days: Dict[str, str] = state.data.get("funnel_days", {})
    if len(days) < STALL_DAYS:
        return []
    recent = sorted(days)[-STALL_DAYS:]
    sigs = {days[d] for d in recent}
    if len(sigs) > 1:
        return []
    if any('"backfilled": true' in days[d] for d in recent):
        return []    # unknown fields are not evidence of stillness
    return recent


# --------------------------------------------------------------------------
# One watcher cycle.
# --------------------------------------------------------------------------

def run_cycle(day: str, now: float, root: str = ".",
              health_root: str = "data/health",
              ) -> Tuple[List[CheckReceipt], Dict[str, object]]:
    """Pure-ish single cycle: reads records, returns (alarm receipts,
    heartbeat). The caller appends receipts and writes the heartbeat.
    ``day``/``now`` threaded in from the edge."""
    state = WatcherState(root=health_root)
    receipts: List[CheckReceipt] = []

    def alarm(key: str, outcome: str, component_no: int, label: str,
              qid: str, detail: str, inputs: str) -> None:
        if state.already_alarmed(key, day):
            return
        state.mark_alarmed(key, day)
        receipts.append(CheckReceipt(
            run_on=day, checker="ALIVE" if qid.startswith("WATCH.funnel")
            else "CORRECT", component_no=component_no,
            component_label=label, question_id=qid, outcome=outcome,
            seed=None, inputs_note=inputs, detail=detail))

    # 1. Money-path invariants (absolute).
    ks = _read_json(os.path.join(root, "data/kill_switch.json"))
    if ks is None or "enabled" not in ks:
        alarm("kill_switch", "RED", 46, "Kill switches & stop-outs",
              "WATCH.kill_switch",
              "kill_switch.json absent or unparseable — the one-tap "
              "flatten path has no state", "data/kill_switch.json")
    so = _read_json(os.path.join(root,
                                 "data/compliance/authority_signoff.json"))
    if so is None or not so.get("authority"):
        alarm("signoff", "RED", 47, "Real-money gate", "WATCH.signoff",
              "authority sign-off absent — no order path has a signed go",
              "data/compliance/authority_signoff.json")
    fills = _read_jsonl(os.path.join(root,
                                     "data/forward/fills_unattributed.jsonl"))
    for f in (fills or []):
        st = str(f.get("status", ""))
        if not st:
            alarm(f"fill.{f.get('fill_id')}", "RED", 37,
                  "Shortfall decomposition", "WATCH.fill",
                  f"fill {f.get('fill_id')} carries NO status — neither "
                  "attributed nor held with a reason",
                  "data/forward/fills_unattributed.jsonl")

    # 2. Promotion trigger: the moment anything moves past T1, the owed
    # stores are checked NOW, not at 02:30.
    t2 = _read_json(os.path.join(root, "data/tester/t2_status.json"))
    promoted = [sid for sid, st in ((t2 or {}).get("status") or {}).items()
                if st.get("state") in ("PROMOTED", "LIVE", "RAMPING")]
    for sid in promoted:
        for store, comp, label in (
                ("data/tester/twin_records.jsonl", 36,
                 "Permanent twin & singles twin"),
                ("data/tester/netting_results.jsonl", 45,
                 "Netting & exclusivity")):
            if not os.path.exists(os.path.join(root, store)):
                alarm(f"owed.{store}.{sid}", "RED", comp, label,
                      "WATCH.promotion",
                      f"{sid} is past T1 and {store} is OWED and absent",
                      f"t2_status + {store}")

    # 3. The funnel.
    snap = funnel_snapshot(root)
    record_funnel_day(snap, day, state, root=health_root)
    starving = intake_starving(state, health_root=health_root)
    if starving:
        days, reason = starving
        alarm("funnel.intake_starving", "AMBER", 33, "Feed verification",
              "WATCH.funnel_intake",
              f"INTAKE STARVING across {days}: cycles ran, admitted 0, "
              f"halted > 0 every day — the feed and the authority "
              f"disagree, the tester starves, and no strategy can reach "
              f"the gate on this path. Blocking reason on record: "
              f"{reason}", f"funnel_history days={days}")
    stalled = stalled_stations(state)
    if stalled:
        ns = snap.get("t1_n_toward_30_floor") or []
        reason = snap.get("intake_halt_reason") or ""
        detail = (f"FUNNEL STALLED: no station moved across {stalled} — "
                  f"registry {snap.get('registry_rows')}, intake admitted "
                  f"{snap.get('intake_admitted')} / halted "
                  f"{snap.get('intake_halted')}, T1 n toward the 30 floor "
                  f"{ns[:5]}. The loops are RUNNING without CONVERGING on "
                  "a live-ready strategy.")
        if reason:
            detail += f" First blocking reason on record: {reason}"
        alarm("funnel.stall", "AMBER", 49, "Two-lane cadence",
              "WATCH.funnel_stall", detail,
              f"funnel_history days={stalled}")

    state.persist()
    heartbeat = {"last_cycle_epoch": now, "day": day,
                 "alarms_this_cycle": len(receipts),
                 "funnel_days_recorded":
                     len(state.data.get("funnel_days", {}))}
    return receipts, heartbeat


def backfill_funnel_history(root: str = ".",
                            health_root: str = "data/health") -> int:
    """Seed funnel days from the tester loop_progress ledger's own dated
    cycles (grade D: derived from the ledger, dataset named), so the
    stall rule can judge from history instead of waiting three days."""
    state = WatcherState(root=health_root)
    lp = _read_jsonl(os.path.join(root, "data/tester/loop_progress.jsonl"))
    if not lp:
        return 0
    by_day: Dict[str, dict] = {}
    for row in lp:
        d = row.get("cycle_on")
        if d:
            by_day[d] = row     # last cycle of each day wins
    seeded = 0
    for d in sorted(by_day):
        if d in state.data.get("funnel_days", {}):
            continue
        row = by_day[d]
        intake = row.get("intake") or {}
        snap = {
            "registry_rows": None,   # not in the historical row; honest
            "intake_admitted": len(intake.get("admitted") or []),
            "intake_halted": len(intake.get("halted") or []),
            "intake_halt_reason": str((intake.get("halted") or [""])[0])[:120],
            "parity_rows": None,
            "t2_states": None,
            "t1_n_toward_30_floor": None,
            "backfilled_from": "data/tester/loop_progress.jsonl",
        }
        record_funnel_day(snap, d, state, root=health_root)
        seeded += 1
    state.persist()
    return seeded
