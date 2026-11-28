"""Creation-funnel throughput — ONE measurement, three surfaces (R-HC-VIS).

**THE GAP, NAMED BEFORE THE BUILD (R3).** Nothing in the health package
read the creation loop's own ledgers for what they SAY. `lineage_probe`
checks that `bg_passes.jsonl` / `bg_failures.jsonl` are WRITTEN;
`l_emitter._loops` prints their lifetime line counts. So eight days of
zero G1 passes against 454 judged failures, with 78% of cells dying at
one gate, produced no receipt, no alarm, no finding and no line on any
page. The watcher's two funnel rules could not see it either: the stall
rule's signature includes parity rows, which grow every day, and the
intake-starving rule needs `halted > 0`, which an intake with nothing to
admit never has.

**What the estate did in its absence:** re-scored the same pool nightly
and reported the funnel as "moving".

WHAT THIS MODULE DOES THAT NO CHECK REQUIRES
=============================================
- It names the GATE that ate the candidates (toll-gate share of the last
  cells, the failing G1 doors ranked), so the finding carries the cause,
  not just the count. A scenario asserting "starving is detected" would
  pass on the count alone.
- It distinguishes STARVING from IDLE: a loop that judged fewer than
  `STARVE_JUDGED_FLOOR` candidates in the window is not starving, it is
  not running — that is ALIVE's question, and this module says WAITING.
- It is the ONLY reader. The nightly PRODUCTIVE probe (`monitors.py`,
  Q26.P1), the watcher rule (`watcher.creation_starving`) and the emitter
  (`l_emitter._loops`) all call `measure_creation_funnel`. A second
  reader would be R-002's shape — two answers to one question.
- It measures the HUNT (F127 / CL-494, 2026-11-13). Every figure above
  reads hunt rows only; a premium NOMINATION (`creation_route.pass_kind`,
  the hold and bucket-verdict routes) is set apart on both ledgers and
  reported beside it, so a hold judgement can neither mask starvation nor
  vanish from the page.

PROVENANCE (R1)
===============
- `STARVE_WINDOW_DAYS = 7` — DERIVED FROM DATA: the loop's longest
  pass-to-pass gap on record is 8 days (`bg_passes.jsonl`: 2026-09-01 →
  2026-09-09), so a 7-day window alarms on the first gap that exceeds the
  loop's own history.
- `STARVE_JUDGED_FLOOR = 20` — CHOSEN A PRIORI: below twenty judged
  candidates in a week the loop is idle, not starving.
- `TAIL_CELLS = 3000` — CHOSEN A PRIORI: about one daemon pass over the
  targeting table across its hunted intervals (64 rows × ~4 intervals ×
  ~10 families); enough to rank gates, small enough to read per cycle.
- `PASS_RATE_WINDOW_DAYS = 14` — CHOSEN A PRIORI: two starve windows, so
  the XmR series has something to drift over.
- `_TAIL_BYTES = 4_000_000` — bounds ONLY the count-bounded read of the
  newest `TAIL_CELLS` cells (F179 / CL-709, 2026-11-13). DERIVED FROM DATA:
  `bg_progress.jsonl` rows average 206 bytes (470,163 rows in 96.9 MB on
  2026-11-13), so 4 MB holds about 16,000 cells, five times the 3,000
  asked. It no longer bounds a DATED read; see `_ledger_rows`.

DATED READS ARE WHOLE-LEDGER (F179 / CL-709, 2026-11-13)
=========================================================
The judgement ledgers are read whole by `_ledger_rows`, never by a byte
tail. A byte tail cut the 7-day window once `bg_failures.jsonl` passed
4 MB: on 2026-11-13 (28 MB) the window began 10.3 MB from the end and the
funnel counted 159 judged where the file held 411. Reading backwards until
the date leaves the window is NOT a safe economy: `run_on` is not monotone
in file order (303 inversions measured, a row dated 2022-01-16 written after
one dated 2026-09-08), so a row's date says nothing about where it lies.
The cost measured: 0.22 s to read and parse 28 MB. If that becomes material
the remedy is an index of each segment's newest date, not a byte cap
(research/R-F179-funnel-tail-window.md section 7).
"""

from __future__ import annotations

import json
import os
import re
from collections import Counter
from datetime import date, timedelta
from typing import Dict, List, Optional, Tuple
from adaptive_apex.governance import jsonl_rows as _jsonl_rows  # CL-672

STARVE_WINDOW_DAYS = 7
STARVE_JUDGED_FLOOR = 20
TAIL_CELLS = 3000
PASS_RATE_WINDOW_DAYS = 14

PASSES_REL = "data/loop_state/bg_passes.jsonl"
FAILURES_REL = "data/loop_state/bg_failures.jsonl"
PROGRESS_REL = "data/loop_state/bg_progress.jsonl"

STARVING, FLOWING, IDLE = "STARVING", "FLOWING", "IDLE"

_NUM = re.compile(r"[-\d.]+")
_TAIL_BYTES = 4_000_000


def _ledger_rows(path: str) -> Optional[List[dict]]:
    """EVERY row of a judgement ledger, for a DATED read (F179 / CL-709).
    ``None`` when the store is absent or unreadable — the callers must say
    ABSENT, never zero. Malformed lines are skipped, as `_tail_rows` does.
    Streams the file line by line; nothing is cached between calls, so a
    long-running loop holds no copy of the ledger."""
    out: List[dict] = []
    try:
        with open(path, encoding="utf-8", errors="replace") as fh:
            for line in _jsonl_rows.lines(fh):
                line = line.strip()
                if not line:
                    continue
                try:
                    row = json.loads(line)
                except json.JSONDecodeError:
                    continue
                if isinstance(row, dict):
                    out.append(row)
    except OSError:
        return None
    return out


def _tail_rows(path: str, max_bytes: int = _TAIL_BYTES) -> Optional[List[dict]]:
    """The newest rows of a JSONL file, reading at most ``max_bytes`` from
    the end. ``None`` when the store is absent or unreadable — the callers
    must say ABSENT, never zero. A partial first line (cut by the byte
    window) is dropped; malformed lines are skipped.

    For a COUNT-bounded read only (the newest N rows). A dated window must
    use `_ledger_rows`: a byte tail says nothing about which dates it
    reaches (F179 / CL-709)."""
    try:
        size = os.path.getsize(path)
        with open(path, "rb") as fh:
            if size > max_bytes:
                fh.seek(size - max_bytes)
                blob = fh.read()
                blob = blob.split(b"\n", 1)[1] if b"\n" in blob else b""
            else:
                blob = fh.read()
    except OSError:
        return None
    out: List[dict] = []
    for line in _jsonl_rows.lines(blob.decode("utf-8", errors="replace").splitlines()):
        line = line.strip()
        if not line:
            continue
        try:
            row = json.loads(line)
        except json.JSONDecodeError:
            continue
        if isinstance(row, dict):
            out.append(row)
    return out


def _day(row: dict) -> str:
    return str(row.get("run_on") or "")[:10]


def _in_window(day: str, today: str, days: int) -> bool:
    if not day:
        return False
    try:
        d = date.fromisoformat(day)
        t = date.fromisoformat(today)
    except ValueError:
        return False
    return t - timedelta(days=days - 1) <= d <= t


def _outcome_pattern(outcome: str) -> str:
    return _NUM.sub("#", outcome)[:60]


def measure_creation_funnel(root: str, today: str, *,
                            window_days: int = STARVE_WINDOW_DAYS,
                            judged_floor: int = STARVE_JUDGED_FLOOR,
                            tail_cells: int = TAIL_CELLS,
                            rate_window_days: int = PASS_RATE_WINDOW_DAYS,
                            ) -> Optional[Dict[str, object]]:
    """Measure the creation funnel as of ``today`` (threaded in, never the
    clock). Returns ``None`` when EITHER judgement ledger is unreadable —
    the store is absent and every caller must say so. Otherwise a dict
    whose every figure names the record it came from."""
    # F179 / CL-709: whole ledgers. Every figure below is a dated window or
    # the newest pass ever; a byte tail reached neither once a ledger grew.
    passes = _ledger_rows(os.path.join(root, PASSES_REL))
    fails = _ledger_rows(os.path.join(root, FAILURES_REL))
    if passes is None or fails is None:
        # Either ledger unreadable => the funnel cannot be measured. A
        # dead passes file read as "zero passes" would be the fabricated
        # zero the chaos drill exists to catch.
        return None

    # F127 / CL-494: the funnel's question is whether the HUNT is producing.
    # A nomination (`creation_route.NOMINATION_ROUTES`: a hold or bucket
    # verdict judging a premium the sweep found) is set apart on BOTH
    # ledgers and reported beside the hunt, never counted as it: 34 hold
    # passes on 2026-10-29 read FLOWING through a 27-day timing drought.
    # Harness rows are neither.
    from adaptive_apex.research import creation_route as _cr
    unlisted = sum(1 for r in passes + fails if _cr.unlisted_route(r))
    nom_passes = [r for r in passes if _cr.pass_kind(r) == _cr.NOMINATION]
    nom_fails = [r for r in fails if _cr.pass_kind(r) == _cr.NOMINATION]
    passes = [r for r in passes if _cr.pass_kind(r) == _cr.HUNT]
    fails = [r for r in fails if _cr.pass_kind(r) == _cr.HUNT]
    nom_p_win = [r for r in nom_passes if _in_window(_day(r), today, window_days)]
    nom_judged = nom_p_win + [r for r in nom_fails
                              if _in_window(_day(r), today, window_days)]
    nom_days = sorted({_day(r) for r in nom_passes
                       if _day(r) and _day(r) <= today})
    last_nomination_on = nom_days[-1] if nom_days else None

    p_win = [r for r in passes if _in_window(_day(r), today, window_days)]
    f_win = [r for r in fails if _in_window(_day(r), today, window_days)]
    judged = len(p_win) + len(f_win)

    # F127 (2026-11-13): bounded to `today`. Unbounded, a replay of
    # 2026-10-15 named 2026-10-29 as the last pass, a date after the day
    # measured (measured by the CL-494 replay, research/R-F127 section 9).
    pass_days = sorted({_day(r) for r in passes if _day(r) and _day(r) <= today})
    last_pass_on = pass_days[-1] if pass_days else None
    days_since = None
    if last_pass_on:
        try:
            days_since = (date.fromisoformat(today)
                          - date.fromisoformat(last_pass_on)).days
        except ValueError:
            days_since = None

    doors: Counter = Counter()
    for r in f_win:
        for door, verdict in (r.get("g1_doors") or {}).items():
            if verdict != "PASSED":
                doors[str(door)] += 1
    failing_doors: List[Tuple[str, int]] = doors.most_common(3)

    # The cells: where candidates die BEFORE judgement.
    cells = _tail_rows(os.path.join(root, PROGRESS_REL))
    cells_tail: Optional[List[dict]] = None
    toll_share: Optional[float] = None
    top_outcomes: List[Tuple[str, int]] = []
    if cells is not None:
        cells_tail = cells[-tail_cells:]
        if cells_tail:
            pats: Counter = Counter(
                _outcome_pattern(str(c.get("outcome") or ""))
                for c in cells_tail)
            top_outcomes = pats.most_common(3)
            toll = sum(1 for c in cells_tail
                       if str(c.get("outcome") or "").startswith("toll gate"))
            toll_share = toll / len(cells_tail)

    # 14-day pass rate for the XmR series (drift surface).
    p14 = sum(1 for r in passes if _in_window(_day(r), today,
                                              rate_window_days))
    f14 = sum(1 for r in fails if _in_window(_day(r), today,
                                             rate_window_days))
    pass_rate = (p14 / (p14 + f14)) if (p14 + f14) else None

    if p_win:
        state = FLOWING
    elif judged >= judged_floor:
        state = STARVING
    else:
        state = IDLE

    cause = ""
    if failing_doors:
        cause = "failing doors: " + ", ".join(
            f"{d} {n}" for d, n in failing_doors)
    toll_txt = ""
    if toll_share is not None and cells_tail:
        toll_txt = (f"toll gate killed {toll_share:.0%} of the last "
                    f"{len(cells_tail)} cells")
    since_txt = (f"last pass {last_pass_on}, {days_since}d ago"
                 if last_pass_on else "no pass on record")
    if state == STARVING:
        statement = (f"creation funnel STARVING: 0 passes in {window_days}d "
                     f"/ {judged} judged ({since_txt})")
    elif state == FLOWING:
        statement = (f"creation funnel FLOWING: {len(p_win)} pass(es) in "
                     f"{window_days}d / {judged} judged ({since_txt})")
    else:
        statement = (f"creation funnel IDLE: {judged} judged in "
                     f"{window_days}d, below the {judged_floor} floor — "
                     f"not starving, not running ({since_txt})")
    nom_txt = ""
    if nom_judged:
        nom_txt = (f"nominations set apart, not the hunt: {len(nom_p_win)} "
                   f"pass(es) / {len(nom_judged)} judged in {window_days}d "
                   f"(routes {', '.join(_cr.NOMINATION_ROUTES)})")
    unlisted_txt = (f"{unlisted} row(s) carry a route outside "
                    f"{_cr.ROUTE_VERSION}, read as the hunt" if unlisted else "")
    tail_parts = [t for t in (toll_txt, cause, nom_txt, unlisted_txt) if t]
    if tail_parts:
        statement += "; " + "; ".join(tail_parts)

    return {
        "today": today,
        "window_days": window_days,
        "state": state,
        "passes_in_window": len(p_win),
        "failures_in_window": len(f_win),
        "judged_in_window": judged,
        "judged_floor": judged_floor,
        "last_pass_on": last_pass_on,
        "days_since_last_pass": days_since,
        "failing_doors": failing_doors,
        "cells_tail": len(cells_tail) if cells_tail is not None else None,
        "toll_gate_share": toll_share,
        "top_outcomes": top_outcomes,
        "pass_rate_window_days": rate_window_days,
        "pass_rate": pass_rate,
        "nomination_passes_in_window": len(nom_p_win),
        "nomination_judged_in_window": len(nom_judged),
        "last_nomination_on": last_nomination_on,
        "unlisted_route_rows": unlisted,
        "statement": statement,
        "sources": [PASSES_REL, FAILURES_REL, PROGRESS_REL],
    }
