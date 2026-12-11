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

3. DATA FRESHNESS (H76, added 2026-09-11) — is the series under each
   admitted tester leg CURRENT against the calendar? Nothing checked
   this before, and the 2026-09-01..11 freeze ran ten days with every
   loop green while the stall alarm blamed intake (addendum 263).
   Newest cached daily bar per leg vs the threaded cycle day, class-
   aware limits measured from the caches' own gap history; a breach
   alarms AMBER per (instrument, day) and re-attributes any concurrent
   stall finding to the data.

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

import datetime as _dt
import json
import os
import re
from dataclasses import dataclass
from typing import Dict, List, Optional, Tuple

from .finding import REQUIRED_VERIFICATION
from .ledger import CheckReceipt, HarnessLedger
from adaptive_apex.governance.locked_append import open_append

HEARTBEAT_BASENAME = "watcher_heartbeat.json"
#: CL-89 component 7 (2026-10-03). Thirty minutes = the notifier's own
#: dead-pipe interval (a priori, addendum 536); 09:00 = one hour past the
#: ruled digest hour (08:00), so a slow digest is not a dead one.
ALERTS_HEARTBEAT_STALE_S = 30 * 60
ALERTS_DIGEST_DEADLINE_HOUR = 9
STATE_BASENAME = "watcher_state.json"
FUNNEL_BASENAME = "funnel_history.jsonl"

#: See module docstring. Provisional, a priori (the estate's three-count).
STALL_DAYS = 3

#: DATA FRESHNESS against the threaded cycle day (H76; addendum 263 gap 3:
#: the 2026-09-01..11 freeze ran ten days with every loop green because
#: nothing anywhere compared the newest daily bar to the calendar — the
#: sentinel's 30d staleness gate is dead-token detection measured against
#: run_on, the very date that was pinned). Thresholds per class, R1:
#: DERIVED FROM DATA — max calendar gap between consecutive daily bars,
#: measured 2026-09-11 over two years of the estate's own caches (crypto
#: 1 day across BTC/DASH/CKB; fx 3 across the three crosses; equity 4 US
#: / 6 Swiss holiday clusters) — plus 2 days margin, chosen a priori for
#: holiday clusters longer than the sample showed. A breach is AMBER once
#: per (instrument, day): a vendor outage is not an estate defect, and
#: recurrence escalates on the H33 charts like every finding class.
FRESHNESS_MAX_AGE_DAYS = {"crypto": 3, "fx": 5, "equity": 8}
FRESHNESS_DEFAULT_MAX_AGE = 8   # widest measured class, for the unmapped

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
        # F20 / CL-1378: kill-safe, as the heartbeat below; a truncating write left a torn state file
        from adaptive_apex.runtime import durable_replace as _dr
        _dr.write_text(self.path, json.dumps(self.data, sort_keys=True), encoding="utf-8")


def _read_json(path):
    try:
        with open(path, encoding="utf-8") as fh:
            return json.load(fh)
    except (OSError, json.JSONDecodeError, UnicodeDecodeError):
        return None


# ---------------------------------------------------------------------------
# F20 / CL-1352, CL-1353, CL-1378 (research/R-CL1352-1353-1378-heartbeat-reads.md):
# the two heartbeats the estate watches its watchers by. A heartbeat is ABSENT,
# UNREADABLE (torn, empty, not a JSON object, or no numeric last_cycle_epoch) or
# READ; the first two are never confused with each other or with a healthy file.
ABSENT, UNREADABLE, READ = "ABSENT", "UNREADABLE", "READ"
#: the nightly's bound on the watcher's heartbeat (the watcher cycles every 5 minutes); unchanged
WATCHER_HEARTBEAT_STALE_MIN = 15


def _clock_value(clock) -> float:
    """A time threaded in from the edge (S8): a float, or the edge's clock function,
    called HERE, after the file was read, so the age is never measured against a
    reading taken before the write it is compared with."""
    return float(clock() if callable(clock) else clock)


def read_heartbeat(path: str) -> Tuple[str, Optional[dict], str]:
    """(state, heartbeat, why). READ only for a JSON object with a numeric
    `last_cycle_epoch`; never raises."""
    if not os.path.exists(path):
        return ABSENT, None, "no file"
    try:
        with open(path, encoding="utf-8") as fh:
            obj = json.load(fh)
    except (OSError, json.JSONDecodeError, UnicodeDecodeError) as exc:
        return UNREADABLE, None, type(exc).__name__
    if not isinstance(obj, dict):
        return UNREADABLE, None, f"a JSON {type(obj).__name__}, not an object"
    e = obj.get("last_cycle_epoch")
    if isinstance(e, bool) or not isinstance(e, (int, float)):
        return UNREADABLE, None, f"last_cycle_epoch is {type(e).__name__}"
    return READ, obj, ""


def notifier_has_run(root: str) -> bool:
    """Has the notifier run on this root? Read from its OWN record: an outbox row
    that is a send or a digest. A fresh root (a worktree, a test) has none, so an
    absent heartbeat there is "never ran here", as before."""
    rows = _read_jsonl(os.path.join(root, "data/alerts/outbox.jsonl")) or []
    return any(isinstance(r, dict) and r.get("kind") in ("sent", "digest") for r in rows)


def notifier_reading(root: str, now) -> Tuple[str, Optional[dict], str, Optional[float]]:
    """(state, heartbeat, why, age_s) of the notifier's heartbeat, where state is
    NEVER_RAN (absent on a root where it has no record), ABSENT, UNREADABLE,
    STALE or FRESH against ALERTS_HEARTBEAT_STALE_S."""
    state, hb, why = read_heartbeat(os.path.join(root, "data/alerts/heartbeat.json"))
    if state == ABSENT:
        return ("ABSENT" if notifier_has_run(root) else "NEVER_RAN"), None, why, None
    if state == UNREADABLE:
        return UNREADABLE, None, why, None
    age = _clock_value(now) - float(hb["last_cycle_epoch"])
    return ("STALE" if age > ALERTS_HEARTBEAT_STALE_S else "FRESH"), hb, "", age


def notifier_heartbeat_receipt(run_on: str, root: str, now: float) -> CheckReceipt:
    """The nightly's daily reading of the notifier (protocol item O1.1's exercise):
    GREEN when fresh, RED when stale, absent or unreadable on a root where it has
    run, SKIPPED (never GREEN) where it never ran. `now` is the clock read when the
    file is read, passed in from the edge."""
    state, _hb, why, age = notifier_reading(root, now)
    note = f"state={state}" + (f" age_min={age / 60.0:.1f}" if age is not None else "")
    if state == "FRESH":
        outcome, detail = "GREEN", f"notifier heartbeat {age / 60.0:.1f} min old (bound {ALERTS_HEARTBEAT_STALE_S // 60})"
    elif state == "NEVER_RAN":
        outcome, detail = "SKIPPED", "UNMEASURED: the notifier has no record on this root (no heartbeat, no send)"
    elif state == "STALE":
        outcome, detail = "RED", f"NOTIFIER DOWN: heartbeat {age / 60.0:.0f} min old — nothing is being sent"
    else:
        outcome, detail = "RED", (f"NOTIFIER HEARTBEAT {state} ({why}) on a root where the notifier has "
                                  "run — nothing shows it is sending")
    return CheckReceipt(run_on=run_on, checker="ALIVE", component_no=50,
                        component_label="Harness itself", question_id="WATCH.alerts_notifier",
                        outcome=outcome, seed=None, inputs_note=note, detail=detail)


def watcher_heartbeat_receipt(run_on: str, path: str, read_at: float) -> CheckReceipt:
    """The nightly's reading of the health watcher (CL-1353, CL-1378). The age is
    measured against `read_at`, the clock read when this file is read (passed in
    from the edge), never a clock read hours earlier. Never raises."""
    state, hb, why = read_heartbeat(path)
    read_at = _clock_value(read_at)
    base = dict(run_on=run_on, checker="ALIVE", component_no=50,
                component_label="Harness itself", question_id="WATCH.heartbeat", seed=None)
    if state == ABSENT:
        return CheckReceipt(outcome="RED", inputs_note="no heartbeat file",
                            detail="WATCHER NEVER RAN: no heartbeat file on disk", **base)
    if state == UNREADABLE:
        return CheckReceipt(outcome="RED", inputs_note=f"heartbeat UNREADABLE ({why})",
                            detail=(f"WATCHER HEARTBEAT UNREADABLE ({why}): torn, empty or not the "
                                    "watcher's record — constant monitoring cannot be shown to run"), **base)
    age_s = read_at - float(hb["last_cycle_epoch"])
    age_min = age_s / 60.0
    note = f"heartbeat_age_min={age_min:.1f}"
    # the clock is read AFTER the file, on the machine that stamped it, so a sound clock never gives a
    # negative age: one is a clock disagreement, read as such (no tolerance is chosen)
    if age_s < 0:
        return CheckReceipt(outcome="AMBER", inputs_note=note,
                            detail=(f"watcher heartbeat stamped {-age_min:.0f} min AFTER the clock that read "
                                    "it — the two clocks disagree; liveness unmeasured"), **base)
    if age_min <= WATCHER_HEARTBEAT_STALE_MIN:
        return CheckReceipt(outcome="GREEN", inputs_note=note,
                            detail=f"watcher heartbeat {max(age_min, 0.0):.1f} min old (cycle cadence 5 min)", **base)
    return CheckReceipt(outcome="RED", inputs_note=note,
                        detail=(f"WATCHER DOWN: heartbeat {age_min:.0f} min old — constant monitoring "
                                "is not running"), **base)


def write_heartbeat(health_root: str, heartbeat: dict) -> str:
    """CL-1378: the watcher's heartbeat, written kill-safe (temp then replace), so a
    reader sees the previous file or this one and never a truncated one."""
    from adaptive_apex.runtime import durable_replace as _dr
    os.makedirs(health_root, exist_ok=True)
    path = os.path.join(health_root, HEARTBEAT_BASENAME)
    _dr.write_text(path, json.dumps(heartbeat), encoding="utf-8")
    return path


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
# Data freshness: is the series under each admitted leg CURRENT?
# --------------------------------------------------------------------------

def _age_vs_day(last_bar: str, day: str) -> Optional[int]:
    import datetime as _dt
    try:
        return (_dt.date.fromisoformat(day[:10])
                - _dt.date.fromisoformat(last_bar[:10])).days
    except (ValueError, TypeError):
        return None


def _cache_last_bar(root: str, symbol: str) -> Optional[str]:
    """Newest bar date in the daily cache the tester actually steps on —
    the cache IS the decision input, so its last row is the fact."""
    safe = symbol.replace("/", "-").replace(".", "_")
    path = os.path.join(root, "data", "cache", f"{safe}_daily.csv")
    last = None
    try:
        with open(path, encoding="utf-8") as fh:
            next(fh)                       # header
            for line in fh:
                line = line.strip()
                if line:
                    last = line.split(",", 1)[0]
    except OSError:
        return None
    return last


def data_freshness(root: str, day: str) -> List[Dict[str, object]]:
    """One row per admitted tester leg: instrument, class, newest cached
    bar, age vs the THREADED cycle day (never the wall clock in here),
    the class limit, and whether it breaches. A missing cache is a breach
    with age None — a leg the tester steps on with no series at all is
    staler than stale. Guarded imports, watcher-style: a resolution
    failure skips the leg with a note rather than killing the cycle."""
    reg = _read_jsonl(os.path.join(root, "data/tester/registry.jsonl"))
    if not reg:
        return []
    try:
        from adaptive_apex.testing.asset_access import asset_class_of
    except Exception:
        asset_class_of = lambda inst: None            # noqa: E731
    try:
        from adaptive_apex.testing.t0_parity import research_symbol, scoring_spec
    except Exception:
        research_symbol = lambda inst: (inst, False)  # noqa: E731
        scoring_spec = lambda inst: (None, None)      # noqa: E731
    out: List[Dict[str, object]] = []
    seen = set()
    for row in reg:
        legs = row.get("instruments") or [row.get("instrument")]
        for inst in legs:
            if not inst or inst in seen:
                continue
            seen.add(inst)
            # F47 / CL-186: the declaration through its accessor
            symbol, declared = research_symbol(inst)
            # F57 / CL-1250: the series the tester STEPS on, which for a leg
            # T1 scores on its trade route (CL-813) is the route, not the
            # research symbol: watching SPY.US read the frozen ISUS.LSE leg
            # as fresh.
            scored, tag = scoring_spec(inst)
            if tag and scored:
                symbol = scored["symbol"]
            cls = asset_class_of(inst) or ("equity" if declared else None)
            limit = FRESHNESS_MAX_AGE_DAYS.get(
                cls, FRESHNESS_DEFAULT_MAX_AGE)
            last = _cache_last_bar(root, symbol)
            age = _age_vs_day(last, day) if last else None
            out.append({
                "instrument": inst, "series_symbol": symbol,
                "asset_class": cls, "last_bar": last, "age_days": age,
                "limit_days": limit,
                "breach": last is None or age is None or age > limit,
            })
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
    # R-HC-VIS fix 3 (2026-09-17): the creation stage, from its own
    # ledgers. Recorded in the funnel history; deliberately NOT part of
    # _progress_signature, so every day already recorded stays comparable
    # for the stall rule.
    snap["creation"] = _creation_snapshot(root)
    return snap


def _creation_snapshot(root: str) -> Optional[Dict[str, object]]:
    """The watcher's day is the data's newest day — the same rule the
    funnel history uses everywhere else (no clock in a decision path).
    Returns None when the creation ledgers are absent."""
    # F179 / CL-709: whole ledgers. The newest judged day is a max over
    # dates, and `run_on` is not in file order, so a byte tail of
    # replayed rows named a day years old.
    from .creation_funnel import measure_creation_funnel, _ledger_rows, \
        PASSES_REL, FAILURES_REL
    days = []
    for rel in (PASSES_REL, FAILURES_REL):
        for r in _ledger_rows(os.path.join(root, rel)) or []:
            d = str(r.get("run_on") or "")[:10]
            if d:
                days.append(d)
    if not days:
        return None
    m = measure_creation_funnel(root, max(days))
    if m is None:
        return None
    return {k: m[k] for k in ("today", "state", "passes_in_window",
                              "judged_in_window", "last_pass_on",
                              "days_since_last_pass", "toll_gate_share",
                              "failing_doors", "statement")}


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
    with open_append(os.path.join(root, FUNNEL_BASENAME), "a",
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


def creation_starving(snap: Dict[str, object]) -> Optional[Dict[str, object]]:
    """R-HC-VIS fix 3 (2026-09-17) — THE GAP, NAMED: the two funnel rules
    above cannot see a creation stage that judges hundreds and passes
    none. The stall signature includes parity rows, which grow every day
    the tester runs, so it never repeats; the intake rule needs halted >
    0, which an intake with nothing to admit never has. Eight days of
    zero G1 passes against 454 judged were invisible to both.

    The rule is ABSOLUTE and reads the day's creation snapshot: STARVING
    = zero passes in the window with judged >= the floor. IDLE is not
    starving (ALIVE's question). Returns the snapshot when starving,
    else None. What it does that no check requires: the snapshot carries
    the gate that ate the candidates and the failing doors, so the alarm
    names a cause, not a count."""
    c = snap.get("creation") if isinstance(snap, dict) else None
    if not isinstance(c, dict):
        return None
    if c.get("state") == "STARVING":
        return c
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

CADENCE_BASENAME = "watcher_cadence.jsonl"


def append_cadence(health_root: str, heartbeat: dict) -> None:
    """C4 (charter build order, 2026-09-19): the heartbeat file is
    overwritten each cycle, so the gap DISTRIBUTION between cycles was
    never stored and the page's alive tile said "cadence history not yet
    stored". One row per cycle, append-only, from the heartbeat the cycle
    already built (`last_cycle_epoch` is the edge's one clock read — no
    clock is read here)."""
    import json as _json
    os.makedirs(health_root, exist_ok=True)
    row = {"epoch": heartbeat.get("last_cycle_epoch"),
           "day": heartbeat.get("day"),
           "alarms": heartbeat.get("alarms_this_cycle", 0)}
    with open_append(os.path.join(health_root, CADENCE_BASENAME), "a",
              encoding="utf-8", newline="\n") as fh:
        fh.write(_json.dumps(row) + "\n")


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
    # Read through the BOT's reader (F73 / CL-251): re-parsing here missed a
    # file the bot stops on (a non-boolean `enabled`, a non-object body) and
    # raised TypeError on a JSON scalar.
    from adaptive_apex.runtime.kill_switch import KillSwitch
    ks = KillSwitch(path=os.path.join(root, "data/kill_switch.json")).observe()
    if ks["state"] in ("MISSING", "UNREADABLE"):
        alarm("kill_switch", "RED", 46, "Kill switches & stop-outs",
              "WATCH.kill_switch",
              f"kill_switch.json {ks['state']} ({ks['status']}: "
              f"{str(ks.get('reason') or '')[:160]}) — trading is STOPPED "
              "and the one-tap flatten path has no readable state",
              "data/kill_switch.json")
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

    # 1b. The NOTIFIER's own liveness (CL-89 component 7, 2026-10-03): the
    # alerts loop writes data/alerts/heartbeat.json every poll. Absent file =
    # the loop has never run here (nothing to grade). A heartbeat older than
    # thirty minutes means nothing is being sent; a configured notifier that
    # has sent no digest by 09:00 is the dead-man's switch firing — a night
    # on which nothing ran must not look like a quiet night (CL-64).
    # F20 / CL-1352: the reading is notifier_reading's. Absent is "never ran here"
    # ONLY where the notifier has no record; on a root where it has sent, an absent
    # or unreadable heartbeat is a finding, and the digest dead-man's switch runs on.
    a_state, ahb, a_why, a_age = notifier_reading(root, now)
    if a_state in ("STALE", "ABSENT", UNREADABLE):
        alarm("alerts.heartbeat", "RED", 50, "Harness itself",
              "WATCH.alerts_notifier",
              "alerts loop heartbeat "
              + (f"{a_age/60:.0f} min old" if a_state == "STALE"
                 else f"{a_state} ({a_why}) where the notifier has run")
              + " — nothing is being sent; the manager's ensure should "
              "have restarted it", "data/alerts/heartbeat.json")
    if a_state != "NEVER_RAN":
        hour = _dt.datetime.fromtimestamp(now).hour
        configured = bool(ahb.get("configured")) if ahb is not None else notifier_has_run(root)
        if configured and hour >= ALERTS_DIGEST_DEADLINE_HOUR:
            obx = _read_jsonl(os.path.join(root, "data/alerts/outbox.jsonl")) or []
            if not any(isinstance(r, dict) and r.get("kind") == "digest" and r.get("day") == day
                       for r in obx):
                alarm("alerts.digest", "RED", 50, "Harness itself",
                      "WATCH.alerts_digest",
                      f"no digest went out on {day} by {ALERTS_DIGEST_DEADLINE_HOUR}:00 "
                      "— the dead-man's switch: the notifier is configured and "
                      "silent", "data/alerts/outbox.jsonl")

    # 1c. The nightly backup (F104 / CL-368; option (A) ruled in ledger addendum
    # 863). Graded only once INSTALLED — the folder holding its record exists
    # (the registration script and any run create it); absent, nothing is
    # graded, as for the notifier above (R-CL368-3, provisional). Installed: no
    # run reads NEVER_RUN and a 26-hour gap STALE, AMBER; a secret refused or a
    # remote that does not hold what was pushed reads RED. The verdict is the
    # module's own `reading`, never re-derived here.
    from adaptive_apex.governance import backup as _backup
    if os.path.isdir(os.path.dirname(_backup.record_path(root))):
        try:
            bk = _backup.reading(_backup.read_records(_backup.record_path(root)), now)
        except Exception as exc:              # an unreadable record is a finding
            bk = {"state": "UNREADABLE", "severity": "AMBER",
                  "why": f"{type(exc).__name__}: {str(exc)[:160]}"}
        if bk.get("severity"):
            alarm(f"backup.{bk['state']}", bk["severity"], 50, "Harness itself",
                  "WATCH.backup", f"backup {bk['state']}: {bk['why']}",
                  _backup.RECORD_REL.replace(os.sep, "/"))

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

    # 3. Data freshness (H76) — BEFORE the stall rule, so a stall whose
    # cause is frozen data is attributed to the data, not to whatever
    # intake reason happens to sit first on the record (the 2026-09-01..11
    # freeze ran ten days under exactly that misattribution).
    fresh = data_freshness(root, day)
    breaches = [f for f in fresh if f.get("breach")]
    for f in breaches:
        inst = f["instrument"]
        if f.get("last_bar") is None:
            what = "no cached daily series exists at all"
        else:
            what = (f"newest bar {f['last_bar']} is {f['age_days']}d old "
                    f"(class {f['asset_class']!r} limit "
                    f"{f['limit_days']}d)")
        alarm(f"freshness.{inst}", "AMBER", 33, "Feed verification",
              "WATCH.funnel_data_freshness",
              f"DATA STALE under {inst}: {what} — the tester is stepping "
              "on a frozen series; every downstream figure ages with it. "
              "Vendor outage and pipeline defect look identical here, so "
              "AMBER once per day; recurrence escalates on the H33 "
              "charts.", f"data/cache ({f['series_symbol']}) vs cycle "
              f"day {day}")

    # 4. The funnel.
    snap = funnel_snapshot(root)
    snap["data_stale_legs"] = len(breaches)
    snap["data_newest_bar"] = max(
        (f["last_bar"] for f in fresh if f.get("last_bar")), default=None)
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
    creation = creation_starving(snap)
    if creation:
        alarm("funnel.creation_starving", "AMBER", 26,
              "Spawn (single-first)", "WATCH.funnel_creation",
              f"CREATION STARVING: {creation.get('statement')} — the "
              "hunt is being fed candidates the gates price out; the "
              "hunt directive is the operator's call (R3), surfaced not "
              "resolved",
              f"bg_passes+bg_failures as of {creation.get('today')} "
              f"judged={creation.get('judged_in_window')} "
              f"passes={creation.get('passes_in_window')}")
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
        if breaches:
            worst = max(breaches,
                        key=lambda f: f.get("age_days") or 10**6)
            detail += (f" LIKELY CAUSE — DATA STALE: {len(breaches)} "
                       f"leg(s) on frozen series (worst "
                       f"{worst['instrument']}: last bar "
                       f"{worst.get('last_bar')}, age "
                       f"{worst.get('age_days')}d) — a funnel cannot "
                       "move on data that does not.")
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
