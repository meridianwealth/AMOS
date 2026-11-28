"""F14 — sub-day crew activity: a WRITE stamp of its own, and the gate that
stops a data date being drawn as one.

Charter build order addendum 45 (2026-10-01). Research:
charter ``research/R-F14-subday-activity.md``.

THE ROW. *"sub-day activity per crew: the fabric ledger, the tester's progress
ledger and the harness ledger stamp a DAY; a finer series needs the loops to
stamp their rows (backend track)"*. C10's own docstring put it as *"only the
creation ledger carries an hour, so a sub-day series would be invented for
three crews of four"*.

**MEASURED 2026-10-01, and it is worse than either says: ZERO of the four
crews carry a sub-day stamp of their OWN ACTIVITY.** Two stores do carry an
hour, and both are carrying a **DATA DATE** in the field that looks like an
activity stamp:

  * ``fabric_ledger.occurred_at`` — 875 of 49,589 rows carry a time, and the
    rows that do include ``occurred_at = 2025-07-04 00:00`` against
    ``recorded_on = 2026-09-18``: the act occurred **fourteen months before
    it was recorded**, because ``occurred_at`` is the date of the thing the
    row is about. 2,810 rows have occurred_at strictly before recorded_on.
  * ``bg_failures.run_on`` — 2,490 of 4,931 carry a time, including
    ``run_on = 2022-10-14 02:00`` on a row whose ``interval`` is ``1h``. That
    is the **data bar's** timestamp.

A sub-day activity series built from either would plot **when the market data
was**, clustered at bar boundaries like 02:00 and 04:00 — plausible-looking
and entirely wrong. That is the F21 shape (the field that looks right is
about something else) and this module exists so the next build cannot walk
into it: the decoys are DECLARED, and a test pins the declaration.

WHY A SEPARATE STORE AND NOT A FIELD — the estate has already answered this
twice, and the fabric ledger makes it a hard constraint rather than a
preference. ``fabric_ledger._from_json`` reads ``d[f]`` over a **closed**
``MEASURED_FIELDS`` and, on a missing key, **refuses the whole file** by
design (*"a ledger that drops what it cannot parse reports fewer acts than
were taken"*). So adding a field would make all 49,589 existing rows
unparseable and break every reader at once. F5 put lesson resolutions in
their own store for the same reason, and F20 filed a SEEN row rather than a
field because *"the ledger is append-only and no writer rewrites a row
already on it"*. One stamp store covers all four crews with one writer,
instead of four schema changes to four differently-designed ledgers.

**This store reads its own rows with ``.get()``, deliberately** — the one
place it departs from the fabric ledger's pattern, so that a later field
addition here cannot refuse the history. The refusal that protects a ledger
of ACTS is the wrong trade for a ledger of stamps: a missing stamp is a
missing stamp, and losing the file loses every other crew's.

FORWARD ONLY, AND IT SAYS SO. No stamp is ever derived from a data date, so
the sub-day series begins on the day stamping begins and ``first_stamped_on``
carries that date. Backfilling a write time from ``occurred_at`` is precisely
the invention this module exists to prevent.

NO CLOCK. ``recorded_at`` is supplied by the caller, exactly as the fabric
ledger's ``recorded_on`` is (*"supplied, never read from a clock"*). The
runner reads the clock once at entry and threads it.

THE GATE. ``subday_series`` draws nothing unless the window's coverage
reaches ``MIN_COVERAGE``, and it carries ``placed`` and ``unplaceable`` on
every answer. A chart's SHAPE is what a reader takes from it, so a series
over 1.8% of rows is a lie that a count beside it does not repair.

A-PRIORI NUMBER, UNRULED, gating only whether a chart is drawn and never a
decision: ``MIN_COVERAGE = 0.95``.
"""
from __future__ import annotations

import json
import os
import re
from dataclasses import dataclass
from pathlib import Path
from typing import Dict, Iterable, List, Optional, Tuple
from adaptive_apex.governance import jsonl_rows as _jsonl_rows  # CL-672
from adaptive_apex.governance.locked_append import open_append

#: The one store, under the health data root (no loop owns it, so no loop
#: can be graded by it as one of its own stores — the mirror guard
#: ``loop_stages`` applies to itself, for the same reason).
STAMPS_BASENAME = "activity_stamps.jsonl"

#: The crews, as the crew page partitions them.
CREWS = ("LO", "MA", "PR", "HE")

#: A full ISO datetime to the minute, at least. A bare date is REFUSED: a
#: stamp whose point is the time of day cannot be a date.
_DATETIME = re.compile(r"^\d{4}-\d{2}-\d{2}[ T]\d{2}:\d{2}(:\d{2})?$")
_DATE = re.compile(r"^\d{4}-\d{2}-\d{2}$")

#: DECOYS — (store, field) pairs that carry a DATA date and must NEVER be
#: read as an activity stamp, with what each is actually about. Measured
#: 2026-10-01; see the module docstring. This is a declaration precisely
#: because both fields LOOK like write stamps and one of them is named
#: ``run_on``.
DATA_DATE_FIELDS: Dict[Tuple[str, str], str] = {
    ("data/prospecting/fabric_ledger.jsonl", "occurred_at"):
        "the date of the act's SUBJECT, not of the write — 2,810 rows carry "
        "an occurred_at strictly before their own recorded_on, one of them "
        "by fourteen months",
    ("data/loop_state/bg_failures.jsonl", "run_on"):
        "the DATA BAR's timestamp — rows carry run_on 2022-10-14 02:00 with "
        "interval 1h, so the hour is the bar's and not the loop's",
    ("data/loop_state/bg_passes.jsonl", "run_on"):
        "the same field as bg_failures by the same writer; a date today, but "
        "it is the same meaning and must not become an activity stamp",
}

#: A priori, UNRULED: the share of a window's rows that must be placeable
#: before a sub-day series is drawn at all. Gates a chart, never a decision.
MIN_COVERAGE = 0.95


class ActivityStampMisuse(Exception):
    """Raised rather than guessed. A stamp this module cannot trust is not
    written, because a wrong stamp is worse than an absent one."""


@dataclass(frozen=True)
class ActivityStamp:
    """One crew act, stamped with WHEN IT WAS WRITTEN.

    ``row_key`` is the acting row's own id in its own ledger, so the stamp
    joins back to the act and nothing has to be duplicated here (R-002's
    shape — the act lives in the crew's ledger, the time lives here).
    """

    crew: str
    store: str
    row_key: str
    #: ISO datetime, supplied by the caller — this module reads no clock.
    recorded_at: str

    def __post_init__(self):
        if self.crew not in CREWS:
            raise ActivityStampMisuse(
                f"{self.crew!r} is not one of the crews {CREWS}")
        if not str(self.store).strip():
            raise ActivityStampMisuse("store is required: a stamp with no "
                                      "ledger cannot be joined to an act")
        if not str(self.row_key).strip():
            raise ActivityStampMisuse(
                "row_key is required and supplied, never generated: without "
                "it the stamp counts an act it cannot name")
        at = str(self.recorded_at)
        if _DATE.fullmatch(at):
            raise ActivityStampMisuse(
                f"{self.row_key}: recorded_at {at!r} is a DATE. The whole "
                "point of this store is the time of day; a date here would "
                "make the sub-day series read as midnight activity")
        if not _DATETIME.match(at):
            raise ActivityStampMisuse(
                f"{self.row_key}: recorded_at {at!r} is not an ISO datetime "
                "to the minute — supplied by the caller, never read from a "
                "clock, so this module cannot repair it")

    @property
    def recorded_on(self) -> str:
        """The stamp's own date, DERIVED, so the date and the time can never
        disagree — the divergence that makes ``occurred_at`` a decoy."""
        return str(self.recorded_at)[:10]

    @property
    def hour(self) -> str:
        """The series bucket: ``YYYY-MM-DDTHH``, normalised off the space
        form so a writer's separator cannot split one hour into two."""
        return str(self.recorded_at)[:13].replace(" ", "T")


def is_activity_stamp_field(store: str, field: str) -> bool:
    """False for a declared DATA date. The guard that keeps a plausible
    hour out of an activity series."""
    return (str(store).replace("\\", "/"), str(field)) not in DATA_DATE_FIELDS


def why_not_a_stamp(store: str, field: str) -> Optional[str]:
    """What that field is actually about, for a report that has to say why
    it drew nothing rather than simply drawing nothing."""
    return DATA_DATE_FIELDS.get((str(store).replace("\\", "/"), str(field)))


def _to_json(s: ActivityStamp) -> dict:
    return {"crew": s.crew, "store": s.store, "row_key": s.row_key,
            "recorded_at": s.recorded_at, "recorded_on": s.recorded_on}


def _from_json(d: dict) -> Optional[ActivityStamp]:
    """``.get()`` and not ``d[f]``, and a bad row is SKIPPED rather than
    refusing the file — the deliberate departure from the fabric ledger,
    reasoned in the module docstring. The skip is COUNTED by ``read_all``,
    never silent."""
    try:
        return ActivityStamp(crew=str(d.get("crew") or ""),
                             store=str(d.get("store") or ""),
                             row_key=str(d.get("row_key") or ""),
                             recorded_at=str(d.get("recorded_at") or ""))
    except ActivityStampMisuse:
        return None


@dataclass
class StampLedger:
    """Append-only JSONL. No update and no delete, by construction."""

    path: Path

    def __post_init__(self):
        self.path = Path(self.path)

    def append(self, stamp: ActivityStamp) -> None:
        self.path.parent.mkdir(parents=True, exist_ok=True)
        with open_append(self.path, "a", encoding="utf-8") as fh:
            fh.write(json.dumps(_to_json(stamp), sort_keys=True) + "\n")

    @staticmethod
    def read_all(path) -> Tuple[List[ActivityStamp], int]:
        """(stamps, skipped). The skipped count is returned rather than
        logged: a reader that cannot say how much it dropped is reporting
        fewer acts than were stamped."""
        p = Path(path)
        if not p.exists():
            return [], 0
        out: List[ActivityStamp] = []
        skipped = 0
        with p.open(encoding="utf-8", errors="replace") as fh:
            for line in _jsonl_rows.lines(fh):
                line = line.strip()
                if not line:
                    continue
                try:
                    d = json.loads(line)
                except ValueError:
                    skipped += 1
                    continue
                s = _from_json(d) if isinstance(d, dict) else None
                if s is None:
                    skipped += 1
                else:
                    out.append(s)
        return out, skipped


def stamp_act(root: str, crew: str, store: str, row_key: str,
              recorded_at: str) -> ActivityStamp:
    """Record one crew act's write time. Raises on misuse rather than
    writing a stamp it cannot trust."""
    s = ActivityStamp(crew=crew, store=store, row_key=row_key,
                      recorded_at=recorded_at)
    StampLedger(Path(root) / "data" / "health" / STAMPS_BASENAME).append(s)
    return s


# ------------------------------------------------------------------ reading

def coverage(stamps: Iterable[ActivityStamp], crew: str, day_counts:
             Dict[str, int], days: Iterable[str],
             store: Optional[str] = None) -> dict:
    """How much of ``days`` this crew can place sub-day.

    ``day_counts`` is the crew's own ledger rows per day — the POPULATION, read
    from the crew's ledger and not from here, so coverage is measured against
    the acts that happened rather than against the stamps that exist. A stamp
    store counting itself would always read 100%.

    ``store`` MUST be given whenever the crew stamps more than one store, and
    the population must be that same store's rows per day. **Corrected
    2026-10-01, the same day this was built**: the first LO wiring stamped one
    row per loop CYCLE (6 a day) while the crew page's LO day series counts
    FABRIC LEDGER rows (1,510 that day), so coverage read 0.2% and could never
    have reached the threshold however long it ran. A wired crew that can never
    draw is worse than an unwired one, because it looks like progress. Filtering
    by store is what keeps two populations from being compared, and it also
    makes the superseded cycle stamps already on the live store harmless rather
    than a 3-row inflation of the fabric count.
    """
    days = list(days)
    want = {d: int(day_counts.get(d, 0)) for d in days}
    have: Dict[str, int] = {d: 0 for d in days}
    for s in stamps:
        if s.crew != crew:
            continue
        if store is not None and s.store != store:
            continue
        if s.recorded_on in have:
            have[s.recorded_on] += 1
    total = sum(want.values())
    placed = sum(min(have[d], want[d]) for d in days)
    # A day with MORE stamps than acts can only be a double-stamping writer.
    # `placed` is capped so coverage cannot read over 100% and unlock a series
    # the ledger does not support — but the cap would then HIDE the bug, so the
    # days are named. The series is drawn from the stamps, so without this a
    # reader could sum the chart and exceed the ledger with nothing to explain it.
    over = sorted(d for d in days if have[d] > want[d])
    return {
        "days": days,
        "rows": total,
        "placed": placed,
        "unplaceable": total - placed,
        "share": (placed / total) if total else None,
        "per_day": {d: [have[d], want[d]] for d in days},
        "over_stamped": over,
        "over_stamped_note": (
            "days whose stamps outnumber their acts — a double-stamping "
            "writer; coverage is capped at the population, so this is the "
            "only place the excess is visible" if over else None),
    }


def subday_series(stamps: Iterable[ActivityStamp], crew: str,
                  day_counts: Dict[str, int], days: Iterable[str],
                  store: Optional[str] = None) -> dict:
    """Acts per HOUR over ``days``, or a stated refusal.

    Draws nothing below ``MIN_COVERAGE``: a chart's shape is what a reader
    takes from it, so a series over a fraction of the rows is a lie a count
    beside it does not repair. Every answer carries ``placed`` and
    ``unplaceable``, drawn or not.
    """
    days = list(days)
    cov = coverage(stamps, crew, day_counts, days, store=store)
    out = dict(cov)
    out["unit"] = "hour"
    out["store"] = store
    out["min_coverage"] = MIN_COVERAGE
    if cov["rows"] == 0:
        out["series"] = None
        out["note"] = ("no act in the window — nothing to place, and an "
                       "empty series is not drawn as zero activity")
        return out
    if cov["share"] is None or cov["share"] < MIN_COVERAGE:
        out["series"] = None
        out["note"] = (
            f"NOT DRAWN: {cov['placed']} of {cov['rows']} acts in the window "
            f"carry a write stamp ({0.0 if cov['share'] is None else cov['share']:.1%}), "
            f"below the a-priori {MIN_COVERAGE:.0%}. Stamping is forward-only, "
            "so a window reaching back before stamping began cannot be "
            "complete; no data date is substituted")
        return out
    buckets: Dict[str, int] = {}
    day_set = set(days)
    for st in stamps:
        if st.crew != crew or st.recorded_on not in day_set:
            continue
        if store is not None and st.store != store:
            continue        # the chart must not draw what coverage did not count
        buckets[st.hour] = buckets.get(st.hour, 0) + 1
    out["series"] = {k: buckets[k] for k in sorted(buckets)}
    out["note"] = ("acts per hour from each row's OWN write stamp; no data "
                   "date is read, and the window ends at the store's newest "
                   "stamped day rather than at a clock")
    return out


def first_stamped_on(stamps: Iterable[ActivityStamp],
                     crew: Optional[str] = None) -> Optional[str]:
    """The day stamping began — the honest left edge of any sub-day series."""
    ds = [s.recorded_on for s in stamps if crew is None or s.crew == crew]
    return min(ds) if ds else None


def granularity_of(rows: Iterable[dict], store: str,
                   field: str) -> dict:
    """What temporal granularity a store's own field actually carries, and
    whether it may be read as an activity stamp at all.

    This is the measurement that refutes the row: it reports the sub-day
    SHARE and, for a declared decoy, refuses the field with the reason. A
    builder running this on ``occurred_at`` is told why the 1.8% it would
    have charted is not activity.
    """
    rows = list(rows)
    fine = sum(1 for r in rows
               if isinstance(r, dict) and _DATETIME.match(str(r.get(field) or "")))
    dated = sum(1 for r in rows
                if isinstance(r, dict) and _DATE.fullmatch(str(r.get(field) or "")))
    why = why_not_a_stamp(store, field)
    return {
        "store": store, "field": field, "rows": len(rows),
        "subday": fine, "date_only": dated,
        "subday_share": (fine / len(rows)) if rows else None,
        "usable_as_activity_stamp": why is None,
        "refused_because": why,
        "note": ("a sub-day share is not a licence: a field carrying a DATA "
                 "date is refused however many of its rows carry an hour"),
    }
