"""C10 (charter build order, 2026-09-20; B-014's residual): the crew page's
activity from the crews' OWN ledgers, and the incident, the drill and the
quarantine from the health estate's own records.

Read side only (reporting/ is an observer prefix): nothing here writes, and
nothing here reads a clock - every stamp is a row's own field, every
window ends at the STORE's newest day, and the two dated boundaries are
ruled rules applied to store dates (the weekly heavy day is Sunday -
health/scheduler.is_weekly_boundary; the phase boundary is
prospecting/phase_calendar.phase_started_on of the next quarter).

Per crew (LO / MA / PR / HE, the page's partition):

* ``stats`` - three figures read from the crew's stores, each with its
  label and its source file;
* ``log`` - the newest LOG_ROWS rows of the crew's own ledger in ledger
  order (newest first), the stamp VERBATIM from the row's own field and
  one line of words from the row's own fields;
* ``activity`` - rows per day over the WINDOW_DAYS days ending at that
  store's newest day. One unit for every crew: only the creation ledger
  carries an hour, so a sub-day series would be invented for three crews
  of four (research/R-C10-crew-activity.md, alternative 3);
* ``absent`` - the parts whose store is absent; nothing is drawn for them.

Estate-wide: ``incident`` (the newest AMBER/RED WATCH receipt in ledger
order - the same rule as L.heartbeats.lastIncident - the alarm count and
the newest daemon start line), ``drill`` (the newest planted-failure drill
receipt and how many there are; NO timing exists in any store, so none is
printed), ``quarantine`` (the authority ladder's suites, rungs and
quarantined names), ``boundaries`` (the two ruled dated next acts).

Research: charter ``research/R-C10-crew-activity.md``.
"""
from __future__ import annotations

import datetime as _dt
import os
from collections import Counter
from typing import Dict, List, Optional, Sequence

from adaptive_apex.reporting.crew_projection import (_read_json, _read_rows,
                                                     _tail_rows)

#: The activity window, in days, ending at the store's newest day (a priori:
#: a week plus the newest day; the funnel's 7-day window is the same span).
WINDOW_DAYS = 8
#: Log rows per crew (a priori: the literal engine the surface replaces
#: drew five or six; one screen of rows).
LOG_ROWS = 6
#: How much of a row's own sentence a log line carries (a priori: a tile
#: line, not a report; the row itself is in the ledger).
TEXT_CHARS = 140
#: The crews, in the order information flows on the page.
CREWS = ("LO", "MA", "PR", "HE")

FABRIC = "data/prospecting/fabric_ledger.jsonl"
PROSPECT_PROGRESS = "data/prospecting/loop_progress.jsonl"
TARGETING = "data/prospecting/targeting_table.json"
BG_FAILURES = "data/loop_state/bg_failures.jsonl"
BG_PASSES = "data/loop_state/bg_passes.jsonl"
HUNT_PLANS = "data/loop_state/bg_hunt_allocation.jsonl"
TESTER_PROGRESS = "data/tester/loop_progress.jsonl"
T2_STATUS = "data/tester/t2_status.json"
ASSURANCE_REPORT = "data/health/full_assurance_report.json"
HARNESS_LEDGER = "data/health/harness_ledger.jsonl"
WORK_ORDERS = "data/health/work_orders.jsonl"
AUTHORITY_LADDER = "data/health/authority_ladder.json"
DAEMON_STARTS = "data/health/daemon_starts.log"

SOURCES = [FABRIC, PROSPECT_PROGRESS, TARGETING, BG_FAILURES, BG_PASSES,
           HUNT_PLANS, TESTER_PROGRESS, T2_STATUS, ASSURANCE_REPORT,
           HARNESS_LEDGER, WORK_ORDERS, AUTHORITY_LADDER, DAEMON_STARTS]


# --------------------------------------------------------------------------
# helpers - pure; dates are store fields
# --------------------------------------------------------------------------

def _day(stamp) -> str:
    """The ISO day of a row's own stamp ('' when the row carries none)."""
    s = str(stamp or "").strip()
    return s[:10] if len(s) >= 10 and s[4] == "-" and s[7] == "-" else ""


def _n(text) -> str:
    return str(text or "").replace("\n", " ").strip()[:TEXT_CHARS]


def window_days(end: str, n: int = WINDOW_DAYS) -> List[str]:
    """The n ISO days ending at ``end`` (a store date), oldest first."""
    d = _dt.date.fromisoformat(end)
    return [(d - _dt.timedelta(days=i)).isoformat() for i in range(n - 1, -1, -1)]


def activity(rows: Sequence[dict], stamp_field: str, src: str) -> Optional[dict]:
    """Rows per day over the window ending at the rows' own newest day.
    None when no row carries a day (nothing to end a window at). Rows with
    no readable stamp are counted under ``undated`` - never dropped
    silently, never assigned a day."""
    days = [_day(r.get(stamp_field)) for r in rows]
    dated = [d for d in days if d]
    if not dated:
        return None
    newest = max(dated)
    win = window_days(newest)
    per = Counter(dated)
    return {"days": win, "counts": [per.get(d, 0) for d in win],
            "unit": "rows per day", "newest": newest,
            "undated": len(days) - len(dated), "src": src}


def _newest_first(rows: Sequence[dict], n: int = LOG_ROWS) -> List[dict]:
    return list(rows)[-n:][::-1]


def collapse(log: List[list]) -> List[list]:
    """Consecutive log rows with the same stamp and words become one row
    carrying '×n' - the ledger's own repetition, said once (the tester's
    progress ledger writes a dozen identical cycle rows a day). Order and
    stamps are untouched; nothing is dropped, the count says how many."""
    out: List[list] = []
    for row in log:
        if out and out[-1][0] == row[0] and out[-1][1] == row[1] and out[-1][2] == row[2]:
            out[-1][3] += 1
        else:
            out.append([row[0], row[1], row[2], 1])
    return out


# --------------------------------------------------------------------------
# LO - the prospecting fabric
# --------------------------------------------------------------------------

def look_parts(fabric: Optional[list], progress: Optional[list],
               table: Optional[dict]) -> dict:
    out: Dict[str, object] = {"stats": [], "log": [], "activity": None, "absent": []}
    if fabric is None:
        out["absent"].append("fabric ledger (log, activity, looks)")
    else:
        act = activity(fabric, "recorded_on", FABRIC)
        out["activity"] = act
        if act:
            looks = sum(1 for r in fabric
                        if _day(r.get("recorded_on")) == act["newest"]
                        and r.get("event") == "LOOK")
            out["stats"].append([str(looks), f"looks recorded {act['newest']}", FABRIC])
        for r in _newest_first(fabric):
            words = _n(r.get("findings")) or "the row carries no findings sentence"
            out["log"].append([str(r.get("occurred_at") or r.get("recorded_on") or "undated"),
                               f"{r.get('event', '?')} · {words}", FABRIC])
    if table is None:
        out["absent"].append("targeting table (rows)")
    else:
        out["stats"].append([str(table.get("row_count", "?")),
                             f"targeting rows, generated {table.get('generated_on', '?')}",
                             TARGETING])
    if progress is None:
        out["absent"].append("prospecting progress (presence records)")
    elif progress:
        r = progress[-1]
        out["stats"].append([str(r.get("presence_records", "?")),
                             f"presence records at cycle {r.get('cycle_on', '?')}",
                             PROSPECT_PROGRESS])
    out["log"] = collapse(out["log"])
    return out


# --------------------------------------------------------------------------
# MA - the creation loop's judged cells
# --------------------------------------------------------------------------

def make_parts(judged: Optional[list]) -> dict:
    """``judged`` = bg_failures + bg_passes rows (either may be absent; both
    absent is the absence)."""
    out: Dict[str, object] = {"stats": [], "log": [], "activity": None, "absent": []}
    if judged is None:
        out["absent"].append("judged cells (bg_failures / bg_passes)")
        return out
    rows = sorted(judged, key=lambda r: str(r.get("run_on") or ""))
    act = activity(rows, "run_on", BG_FAILURES + " + " + BG_PASSES)
    out["activity"] = act
    if act:
        day = [r for r in rows if _day(r.get("run_on")) == act["newest"]]
        passed = sum(1 for r in day if r.get("final_pass"))
        doors = Counter(d for r in day for d, s in (r.get("g1_doors") or {}).items()
                        if s == "FAILED")
        top = doors.most_common(1)
        out["stats"] = [
            [str(len(day)), f"cells judged {act['newest']}", act["src"]],
            [str(passed), f"final passes {act['newest']}", BG_PASSES],
            [f"{top[0][0]} ×{top[0][1]}" if top else "none",
             f"door failed most {act['newest']}", BG_FAILURES],
        ]
    for r in _newest_first(rows):
        doors = r.get("g1_doors") or {}
        failed = [d for d, s in doors.items() if s == "FAILED"]
        out["log"].append([str(r.get("run_on") or "undated"),
                           _n(f"{r.get('strategy_id')} ({r.get('family')} on "
                              f"{r.get('instrument')} {r.get('interval')}): G1 "
                              f"{r.get('g1_state')}"
                              + (f"; failed {', '.join(failed)}" if failed else "")
                              + f"; final pass {'yes' if r.get('final_pass') else 'no'}"),
                           BG_PASSES if r.get("final_pass") else BG_FAILURES])
    out["log"] = collapse(out["log"])
    return out


# --------------------------------------------------------------------------
# PR - the tester's cycles and the paper book
# --------------------------------------------------------------------------

def prove_parts(progress: Optional[list], t2: Optional[dict]) -> dict:
    out: Dict[str, object] = {"stats": [], "log": [], "activity": None, "absent": []}
    if progress is None:
        out["absent"].append("tester progress (cycles, intake)")
    else:
        act = activity(progress, "cycle_on", TESTER_PROGRESS)
        out["activity"] = act
        if act:
            day = [r for r in progress if _day(r.get("cycle_on")) == act["newest"]]

            def n(r, k):
                v = (r.get("intake") or {}).get(k)
                return len(v) if isinstance(v, list) else 0
            out["stats"].append([str(len(day)), f"cycles recorded {act['newest']}",
                                 TESTER_PROGRESS])
            out["stats"].append([str(sum(n(r, "admitted") for r in day)),
                                 f"intake admitted {act['newest']}", TESTER_PROGRESS])
        for r in _newest_first(progress):
            ii = r.get("intake") or {}

            def c(k):
                v = ii.get(k)
                return len(v) if isinstance(v, list) else 0
            out["log"].append([str(r.get("cycle_on") or "undated"),
                               _n(f"cycle: admitted {c('admitted')}, halted {c('halted')}, "
                                  f"duplicates {c('duplicates_surfaced')}; T0 rc "
                                  f"{r.get('t0_rc')} · T1 rc {r.get('t1_rc')} · T2 rc "
                                  f"{r.get('t2_rc')}"),
                               TESTER_PROGRESS])
    if t2 is None:
        out["absent"].append("paper book (t2_status)")
    else:
        st = Counter(str((v or {}).get("state") or "?")
                     for v in (t2.get("status") or {}).values())
        out["stats"].append([" · ".join(f"{k} {v}" for k, v in st.most_common()) or "empty",
                             f"paper book states, as of {t2.get('as_of', '?')}", T2_STATUS])
    out["log"] = collapse(out["log"])
    return out


# --------------------------------------------------------------------------
# HE - the health estate's own receipts
# --------------------------------------------------------------------------

def health_parts(report: Optional[dict], ledger: Optional[list],
                 orders: Optional[list]) -> dict:
    out: Dict[str, object] = {"stats": [], "log": [], "activity": None, "absent": []}
    if report is None:
        out["absent"].append("full assurance report (receipts, checker words)")
    else:
        words = Counter(str(v) for v in (report.get("checker_words") or {}).values())
        out["stats"].append([str(report.get("receipts_graded", "?")),
                             f"receipts graded {report.get('run_on', '?')}", ASSURANCE_REPORT])
        out["stats"].append([f"{words.get('fine', 0)} · {words.get('watch', 0)} · "
                             f"{words.get('failing', 0)}",
                             "checkers fine · watch · failing", ASSURANCE_REPORT])
    if orders is None:
        out["absent"].append("work orders")
    else:
        out["stats"].append([str(sum(1 for o in orders if o.get("status") == "OPEN")),
                             "work orders OPEN", WORK_ORDERS])
    if ledger is None:
        out["absent"].append("harness ledger (log, activity)")
    else:
        act = activity(ledger, "run_on", HARNESS_LEDGER)
        out["activity"] = act
        if act:
            alarms = [r for r in ledger if _day(r.get("run_on")) == act["newest"]
                      and r.get("outcome") in ("RED", "AMBER")]
            pick = _newest_first(alarms) if alarms else _newest_first(ledger)
            for r in pick:
                out["log"].append([str(r.get("run_on") or "undated"),
                                   _n(f"{r.get('outcome')} · {r.get('checker')} · "
                                      f"{r.get('component_label')} · {r.get('detail')}"),
                                   HARNESS_LEDGER])
    out["log"] = collapse(out["log"])
    return out


# --------------------------------------------------------------------------
# estate-wide: the incident, the drill, the quarantine, the boundaries
# --------------------------------------------------------------------------

def incident(ledger: Optional[list], starts: Optional[list]) -> dict:
    """The newest AMBER/RED WATCH receipt in ledger order (the rule
    L.heartbeats.lastIncident already uses), the count of such alarms, and
    the newest daemon start line with its own stamp."""
    if ledger is None:
        out = {"last": "harness ledger absent — not reporting", "alarms": None,
               "src": HARNESS_LEDGER}
    else:
        alarms = [r for r in ledger
                  if str(r.get("question_id", "")).startswith("WATCH.")
                  and r.get("outcome") in ("AMBER", "RED")]
        if alarms:
            r = alarms[-1]
            last = (f"{r.get('run_on')} · {r.get('outcome')} {r.get('question_id')} · "
                    + _n(r.get("detail")))
        else:
            last = "none on record"
        out = {"last": last, "alarms": len(alarms), "src": HARNESS_LEDGER}
    if starts is None:
        out["last_start"] = "daemon start log absent"
    else:
        lines = [ln.strip() for ln in starts if "STARTED" in ln]
        out["last_start"] = lines[-1] if lines else "no STARTED line on the log"
    out["start_src"] = DAEMON_STARTS
    return out


def drill(ledger: Optional[list]) -> Optional[dict]:
    """The newest planted-failure drill receipt (question_id carries
    'drill') and how many drills the ledger holds. No store records how
    fast a plant was caught; none is printed."""
    if ledger is None:
        return None
    rows = [r for r in ledger if "drill" in str(r.get("question_id", ""))]
    if not rows:
        return {"on": None, "outcome": "none on record", "detail": "no drill receipt on the ledger",
                "question": None, "count": 0, "src": HARNESS_LEDGER}
    r = rows[-1]
    return {"on": str(r.get("run_on") or "undated"), "outcome": str(r.get("outcome")),
            "detail": _n(r.get("detail")), "question": str(r.get("question_id")),
            "count": len(rows), "src": HARNESS_LEDGER}


def quarantine(ladder: Optional[dict]) -> Optional[dict]:
    if ladder is None:
        return None
    suites = {k: v for k, v in ladder.items() if isinstance(v, dict)}
    quarantined = sorted(k for k, v in suites.items()
                         if v.get("rung") == "QUARANTINED" or v.get("quarantine_note"))
    rungs = Counter(str(v.get("rung")) for v in suites.values())
    return {"suites": len(suites), "quarantined": quarantined,
            "rungs": dict(sorted(rungs.items())),
            "false_alarms": sum(int(v.get("false_alarms") or 0) for v in suites.values()),
            "src": AUTHORITY_LADDER}


def next_sunday_after(day: str) -> str:
    d = _dt.date.fromisoformat(day)
    return (d + _dt.timedelta(days=(6 - d.weekday()) % 7 or 7)).isoformat()


def next_phase_start_after(day: str) -> str:
    from adaptive_apex.prospecting.phase_calendar import phase_started_on
    y, m = int(day[:4]), int(day[5:7])
    q_first = ((m - 1) // 3) * 3 + 1
    ny, nm = (y + 1, 1) if q_first == 10 else (y, q_first + 3)
    return phase_started_on(f"{ny}-{nm:02d}-01")


def boundaries(report: Optional[dict], plans: Optional[list]) -> List[list]:
    """The estate's two RULED, DATED next acts, each derived from a store
    date: [crew, what, on, basis]."""
    out = []
    day = _day((report or {}).get("run_on"))
    if day:
        out.append(["HE", "heavy suites for every checker (weekly boundary)",
                    next_sunday_after(day),
                    f"Sunday after the report's run_on {day} — health/scheduler.is_weekly_boundary"])
    pday = ""
    for p in plans or []:
        if p.get("kind") == "plan":
            pday = max(pday, _day(p.get("run_on")))
    if pday:
        out.append(["MA", "tier split re-ruled from survival (phase boundary)",
                    next_phase_start_after(pday),
                    f"next phase start after the newest plan's run_on {pday} — "
                    "prospecting/phase_calendar"])
    return out


# --------------------------------------------------------------------------
# the projection
# --------------------------------------------------------------------------

def _maybe(a: Optional[list], b: Optional[list]) -> Optional[list]:
    if a is None and b is None:
        return None
    return (a or []) + (b or [])


def _read_lines(path: str) -> Optional[list]:
    try:
        with open(path, encoding="utf-8", errors="replace") as fh:
            return fh.read().splitlines()
    except OSError:
        return None


def project(root: str = ".") -> dict:
    j = lambda rel: os.path.join(root, rel)   # noqa: E731
    ledger = _read_rows(j(HARNESS_LEDGER))
    report = _read_json(j(ASSURANCE_REPORT))
    crews = {
        "LO": look_parts(_read_rows(j(FABRIC)), _tail_rows(j(PROSPECT_PROGRESS), n=2000),
                         _read_json(j(TARGETING))),
        "MA": make_parts(_maybe(_read_rows(j(BG_FAILURES)), _read_rows(j(BG_PASSES)))),
        "PR": prove_parts(_read_rows(j(TESTER_PROGRESS)), _read_json(j(T2_STATUS))),
        "HE": health_parts(report, ledger, _read_rows(j(WORK_ORDERS))),
    }
    absent = [k for k in CREWS
              if not crews[k]["stats"] and not crews[k]["log"] and crews[k]["activity"] is None]
    days = [c["activity"]["newest"] for c in crews.values() if c.get("activity")]
    obj = {
        "on": max(days) if days else None,
        "crews": {k: v for k, v in crews.items() if k not in absent},
        "absent": absent,
        "incident": incident(ledger, _read_lines(j(DAEMON_STARTS))),
        "drill": drill(ledger),
        "quarantine": quarantine(_read_json(j(AUTHORITY_LADDER))),
        "boundaries": boundaries(report, _read_rows(j(HUNT_PLANS))),
        "note": ("per crew: three figures, the newest rows of its own ledger and rows "
                 "per day over the eight days ending at that store's newest day; "
                 "every stamp is the row's own, every figure names its file; the "
                 "drill and the incident are the harness ledger's own receipts; "
                 "no timing exists for a caught plant and none is printed"),
    }
    if len(absent) == len(CREWS):
        obj["note"] = ("absent - none of the crews' stores is readable under this "
                       "root; no activity is invented")
    return obj
