"""Was a hold CHOSEN with hindsight? — the selection basis of a hold verdict (CL-481).

**THE GAP, NAMED BEFORE THE BUILD (R3).** Fault CL-481: every instrument the
creation loop judges is a current survivor. The hand universe lists fifty single
equities screened on 2026-08-30, the discovery file admits from a live symbol
list, and the point-in-time universe ledger records 1,076 arrivals and zero
departures. The hold route's verdict on a single name IS that name's history
(KC1/KC3 are vacuous: *"the candidate IS the comparator"*), and its holdout is
the last quarter of a history that ended in survival. So a hold pass is
selected on its own holdout. What the estate does in its absence: on 2026-10-29
it wrote 34 single-name hold passes (33 equities, 1 crypto) to the pass ledger,
and the tester admitted all 34 to paper with an entry pending.

**WHAT IT DOES.** For a hold verdict it reads two dates and nothing else:

    admitted_on    the first dated universe record that carries the
                   instrument (`data/prospecting/universe_u-<date>.json`,
                   matched on `instrument` or `catalogue.research_symbol`)
    holdout_first  the first date of the holdout the verdict was judged on

and answers POINT_IN_TIME only when the instrument was in the estate's
universe ON OR BEFORE its holdout began. Then the holdout is a forward window
the selection could not have seen. Otherwise HINDSIGHT. An instrument with no
dated record reads HINDSIGHT, named: a selection that cannot be dated is not
shown to be point-in-time (fail-closed). The first universe record is 2026-09-01
and the hand file was screened 2026-08-30, so a first-record date can be LATER
than the true admission. That errs toward HINDSIGHT, the conservative side.

**WHAT IT DOES THAT THE CHECK DOES NOT REQUIRE (R3).** The row asks about a
survivor-only universe. This reads the SELECTION's date against the WINDOW's
date, so it also holds a name admitted by a future screen on a past winner,
a name re-added after a delisting, and a discovery-catalogue admission. Each is
the same defect under another door, and no survivor-only universe needs to be
named for it to fire.

THE EVIDENCE IT STANDS ON (`research/R-CL481-hold-selection.md`)
=================================================================
* Bessembinder 2018 (JFE, A): most CRSP common stocks' lifetime buy-and-hold
  returns fall short of one-month Treasuries; survival alone lifts the share
  beating bills from 42.6% to 60.1%; the equity premium belongs to diversified
  portfolios (100-stock portfolios beat bills over a decade 93.1% of the time,
  single stocks 47.8%).
* Shumway 1997 (JF, A): omitted performance-delisting returns average about -30%.
* Measured on the estate's own point-in-time S&P 500 cache, pre-registered:
  passes made at 2014/16/18/20 on the roster as it stood then show NO reliable
  5-year excess over their own equal-weight roster (pooled +11 points, 95%
  interval -3.5 to +26, the sign flipping across dates). The estate's
  construction, today's roster applied backwards, makes them read about +20
  points better.

R-CL481-1 (self-resolved under Hussain's in-session delegation, 2026-11-02;
IN FORCE, AWAITING PRESENTATION) — a HINDSIGHT single-name hold verdict STANDS
as a record and does NOT nominate to the forward stage. Reverting is one
constant, `HINDSIGHT_NOMINATES`.

DETERMINISM: pure over files; dates are compared as ISO strings; no clock.
"""
from __future__ import annotations

import glob
import json
import os
from dataclasses import dataclass
from typing import Dict, Iterable, Mapping, Optional, Sequence

VERSION = "hold-selection-1"           # 2026-11-02, CL-481

POINT_IN_TIME = "point_in_time"
HINDSIGHT = "hindsight"
BASES = (POINT_IN_TIME, HINDSIGHT)

#: R-CL481-1 (self-resolved, provisional): False = a HINDSIGHT single-name hold
#: is held at the forward stage's intake. True reverts to the 2026-10-26
#: behaviour (every hold pass nominates).
HINDSIGHT_NOMINATES = False

HOLD_FAMILY = "buy_and_hold"
SNAPSHOTS = os.path.join("data", "prospecting", "universe_u-*.json")
#: The tree this module sits in. os.path, never Path.resolve(): a release's
#: data folder is a junction, and resolve() escapes it (CL-244).
_HOME = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))


def _root(root: Optional[str]) -> str:
    return _HOME if root is None else root

HOLD_WAIT = "WAITS ON A POINT-IN-TIME SELECTION"
HOLD_WAIT_WHY = ("a single-name hold verdict is the instrument's own history, "
                 "and this instrument entered the universe after its holdout "
                 "began, so the holdout is the window it was chosen on "
                 "(R-CL481-1)")


class HoldSelectionMisuse(Exception):
    pass


@dataclass(frozen=True)
class SelectionReading:
    instrument: str
    basis: str
    admitted_on: Optional[str]
    holdout_first: Optional[str]
    reason: str

    def fields(self) -> dict:
        """The judged row's persisted shape — one place defines it."""
        return {"hold_selection": self.basis,
                "hold_admitted_on": self.admitted_on,
                "hold_selection_reason": self.reason,
                "hold_selection_version": VERSION}


_ADMISSIONS: Dict[str, Dict[str, str]] = {}


def admission_dates(root: Optional[str] = None) -> Dict[str, str]:
    """{symbol: the first `taken_on` of a universe record carrying it}, keyed
    on BOTH the node's `instrument` and its catalogue research symbol, so the
    loop's research symbol (`BTC-USD.CC`) and the venue's (`BTC-USD`) agree.
    Cached per root for the process; an unreadable snapshot is skipped and
    counted, never read as an empty universe."""
    root = _root(root)
    key = os.path.abspath(root)
    if key in _ADMISSIONS:
        return _ADMISSIONS[key]
    first: Dict[str, str] = {}
    for path in sorted(glob.glob(os.path.join(root, SNAPSHOTS))):
        try:
            with open(path, encoding="utf-8") as fh:
                snap = json.load(fh)
        except (OSError, ValueError):
            continue
        on = str(snap.get("taken_on") or "")
        if not on:
            continue
        for node in snap.get("nodes") or ():
            names = {str(node.get("instrument") or "")}
            cat = node.get("catalogue") or {}
            if isinstance(cat, Mapping) and cat.get("research_symbol"):
                names.add(str(cat["research_symbol"]))
            for n in names:
                if n and (n not in first or on < first[n]):
                    first[n] = on
    _ADMISSIONS[key] = first
    return first


def classify(instrument: str, holdout_first: Optional[str], *,
             admitted_on: Optional[str]) -> SelectionReading:
    if not instrument:
        raise HoldSelectionMisuse("a selection is read for a named instrument")
    if not holdout_first:
        return SelectionReading(
            instrument, HINDSIGHT, admitted_on, None,
            "the verdict names no holdout start, so its window cannot be "
            "dated against the selection (fail-closed)")
    if admitted_on is None:
        return SelectionReading(
            instrument, HINDSIGHT, None, holdout_first,
            "no dated universe record carries this instrument, so its "
            "selection cannot be shown to precede its holdout (fail-closed)")
    if admitted_on <= holdout_first:
        return SelectionReading(
            instrument, POINT_IN_TIME, admitted_on, holdout_first,
            f"in the universe on {admitted_on}, on or before its holdout "
            f"began on {holdout_first}: the holdout is a forward window")
    return SelectionReading(
        instrument, HINDSIGHT, admitted_on, holdout_first,
        f"first in the universe on {admitted_on}, after its holdout began on "
        f"{holdout_first}: the holdout is the window it was chosen on")


def read(instrument: str, holdout_first: Optional[str], *,
         root: Optional[str] = None) -> SelectionReading:
    return classify(instrument, holdout_first,
                    admitted_on=admission_dates(root).get(instrument))


def read_basket(members: Sequence[str], holdout_first: Optional[str], *,
                root: Optional[str] = None) -> SelectionReading:
    """A basket is POINT_IN_TIME only if EVERY member is. Recorded, never
    gated: a basket has no paper route (CL-401), and the member-level
    selection bias the literature measures at portfolio level is small
    (Chan, Jegadeesh & Lakonishok 1995, read in abstract) — a LIMIT for
    CL-401's build to carry, not a verdict here."""
    readings = [read(m, holdout_first, root=root) for m in members]
    late = [r for r in readings if r.basis == HINDSIGHT]
    if not late:
        return SelectionReading(",".join(members), POINT_IN_TIME, None,
                                holdout_first, "every member precedes the holdout")
    return SelectionReading(
        ",".join(members), HINDSIGHT, None, holdout_first,
        f"{len(late)} of {len(readings)} member(s) were selected after the "
        f"holdout began (first: {late[0].instrument}: {late[0].reason})")


def row_reading(row: Mapping, *, root: Optional[str] = None) -> Optional[SelectionReading]:
    """The reading for a judged pass row; None when the row is not a
    single-name hold. A row written before this fold carries no
    `hold_selection` and is read from its own `instrument` and
    `holdout_first`, never assumed point-in-time."""
    if str(row.get("family") or "") != HOLD_FAMILY:
        return None
    if row.get("members") and len(row.get("members")) > 1:
        return None
    instrument = str(row.get("instrument") or "")
    if not instrument:
        return None
    recorded = row.get("hold_selection")
    if recorded in BASES:
        return SelectionReading(instrument, recorded, row.get("hold_admitted_on"),
                                row.get("holdout_first"),
                                str(row.get("hold_selection_reason") or ""))
    return read(instrument, row.get("holdout_first"), root=root)


def nomination_hold(row: Mapping, *, root: Optional[str] = None) -> Optional[str]:
    """Why this pass may not be nominated to the forward stage, or None."""
    if HINDSIGHT_NOMINATES:
        return None
    reading = row_reading(row, root=root)
    if reading is None or reading.basis == POINT_IN_TIME:
        return None
    return f"{HOLD_WAIT} — {reading.reason}"


def census(rows: Iterable[Mapping], *, root: Optional[str] = None) -> Dict[str, int]:
    out = {POINT_IN_TIME: 0, HINDSIGHT: 0}
    for r in rows:
        rd = row_reading(r, root=root)
        if rd is not None:
            out[rd.basis] += 1
    return out
