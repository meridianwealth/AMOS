"""RECORD-AND-DIFF, TWO TIERS — what the four backlog questions raise, and what
they only count (F20 / CL-993 and CL-1018, session A8, 2026-12-01).

THE GAP, NAMED BEFORE THE BUILD (R3). HC.reach, HC.field_reach, HC.blank_field
and HC.structure each froze a first-night RECORD and raised everything that
had joined it since. The record never re-based and nothing accepted an entry,
so each question read AMBER almost every night (live harness_ledger.jsonl,
2026-10-04 to 2026-11-30: reach 54 of 54, field_reach 54 of 54, blank_field
51 of 54, structure 51 of 53). Each printed only the first 6 (or 40) names,
so an entry that joined tonight was one more behind an alarm already raised,
and in no receipt text. The benchmark's K03 plant was graded MISSED for it
(CL-993). Replayed through the shipped receipt on 13 real nights, it missed
39 of 52 planted worlds (`scripts/mc_cl993_reach_two_tiers.py`, run
2026-12-01; research/R-CL993-2-saturated-record-alarms-four-steps.md).

WHAT THIS DOES (the note's R3, decided by that gate). Two tiers:
  * RAISED: what is in tonight's list and was NOT in the previous run's
    report: joined since the last run. All of it is named, sorted and
    untruncated, first in the detail.
  * BACKLOG: what is in tonight's list and not in the frozen record. It is
    COUNTED in every receipt with the record's date and listed in full in the
    report. It is never raised again. The contrary source (Hu, Wang, Rubin and
    Pradel, FSE 2025: suppressions grow and are forgotten) is answered by
    keeping it visible, not by an acceptance act (the note's R2, dropped).
  * HAND-RUN (an optional third set): an entry that joined tonight but that a
    caller-supplied predicate places in a lower tier. HC.reach uses it for code
    only a `tools/` or `scripts/` file reaches. It is listed after the backlog
    and not raised.
With no previous report (a first run after this change, or a copy without
one) nothing is compared. The run records and says so; it never falls back to
the frozen record, which would raise the whole backlog in one night.

WHAT IT DOES THAT THE CHECK DOES NOT REQUIRE. The benchmark needs one plant
named. This makes the AMBER of all four questions mean "joined since the last
run", keeps every backlog visible as a count, and separates hand-run code from
dead code.

A SECOND RUN THE SAME NIGHT (a re-run, or a shadow read after the real one)
compares with what the first run compared with, not with the report the first
run wrote (`baseline`), so it raises the same entries.

LIMITS, stated. An entry raised once and not acted on stays only in the backlog count
and in the report's list (Sadowski et al., CACM 2018: a backlog list beside
the raise is read less; the count in every receipt is the mitigation, not a
cure). Identity is the entry's own string, measured stable on 14 nights (0
entries left and returned).
"""

from __future__ import annotations

import json
from dataclasses import dataclass
from typing import Callable, Iterable, List, Optional, Tuple


@dataclass(frozen=True)
class Tiers:
    raised: Tuple[str, ...]        # joined since the previous run, not hand-run
    hand: Tuple[str, ...]          # joined since the previous run, hand-run tier
    backlog: int                   # in tonight's list and not in the frozen record
    compared: bool                 # a previous report existed to compare with
    previous_run_on: Optional[str]


def previous_report(path: str, key: str) -> Tuple[Optional[List[str]], Optional[str]]:
    """(the list under ``key`` in the last report written, its run_on), or
    (None, None) when no readable report carries that key. A dict value (the
    structure report's ``over``) is read as its keys."""
    try:
        with open(path, encoding="utf-8") as fh:
            got = json.load(fh)
    except (OSError, ValueError):
        return None, None
    if not isinstance(got, dict):
        return None, None
    v = got.get(key)
    if isinstance(v, dict):
        v = list(v)
    if not isinstance(v, list):
        return None, None
    return [str(x) for x in v], (str(got["run_on"]) if got.get("run_on") else None)


def baseline(path: str, keys: Tuple[str, ...], run_on: str
             ) -> Tuple[Optional[List[str]], Optional[str]]:
    """What tonight is compared with: the previous run's list under ``keys``
    (concatenated) and that run's date. A report written by an EARLIER run TONIGHT
    (a re-run, or a shadow read after the real one) is unwound to the list it was
    itself compared with: its own ``joined_since_last_run`` and ``hand_run`` are
    taken back out, and its ``previous_run_on`` is the date. So a second run the
    same night raises what the first raised, not nothing."""
    lists, on = [], None
    for k in keys:
        got, on = previous_report(path, k)
        if got is None:
            return None, None
        lists.extend(got)
    if on != run_on:
        return lists, on
    try:
        with open(path, encoding="utf-8") as fh:
            rep = json.load(fh)
    except (OSError, ValueError):
        return lists, on
    if not isinstance(rep.get("joined_since_last_run"), list):
        return lists, on                                       # a report from before this change
    if rep.get("previous_run_on") is None:
        return None, None                                       # tonight's first run compared nothing
    back = set(rep["joined_since_last_run"]) | set(rep.get("hand_run") or ())
    return [x for x in lists if x not in back], str(rep["previous_run_on"])


def two_tiers(tonight: Iterable[str], previous: Optional[Iterable[str]],
              record: Iterable[str], previous_run_on: Optional[str] = None,
              hand_run: Optional[Callable[[List[str]], Iterable[str]]] = None) -> Tiers:
    """``hand_run`` is called only with the entries that joined since the
    previous run (so its cost is paid only on nights something joined), and
    returns the subset that belongs in the hand-run tier."""
    now = set(tonight)
    backlog = len(now - set(record))
    if previous is None:
        return Tiers((), (), backlog, False, None)
    joined = sorted(now - set(previous))
    hand = set(hand_run(joined)) if (hand_run and joined) else set()
    return Tiers(tuple(j for j in joined if j not in hand), tuple(sorted(hand & set(joined))),
                 backlog, True, previous_run_on)


def describe(t: Tiers, what: str, recorded_on: str, report: str,
             name: Callable[[str], str] = str) -> str:
    """The backlog and hand-run clauses every receipt carries after its lead."""
    out = f"backlog {t.backlog} {what} since the record of {recorded_on} (listed in {report})"
    if t.hand:
        out += " || hand-run, not raised: " + "; ".join(name(h) for h in t.hand)
    return out
