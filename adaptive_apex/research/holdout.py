"""§46.9's out-of-sample holdout — reserved first, untouched until the gate.

**THE GAP.** Measured 2026-08-19: out-of-sample separation had ZERO
implementations. `runtime/regime_parameters.py:122` states the consequence in
the estate's own words — *"No out-of-sample period was held back — the whole
trusted prefix was consumed — so nothing here is evidence of predictive skill,
only of in-sample description."*

**RESERVE FIRST, WALK FORWARD INSIDE THE REST.** §46.9 requires the holdout be
*"untouched until the gate is run"*, and a walk-forward rolling across the whole
span consumes it. So the partition happens once, at the outermost level, and
any fold structure lives inside `development` — never across the boundary. This
module makes the reservation; **it does not build the walk-forward.**

DENOMINATED IN SPAN, NOT IN TRADES
------------------------------------
§46.9's *"contiguous most-recent holdout of at least 25% of the span"*, taken
literally. Two grounds, and neither is that span is easier to compute:

1. **3:1 is the standard in-sample/out-of-sample ratio**, so 25% is the
   DEFAULT rather than a strict criterion — it is what a reader expects unless
   told otherwise.
2. **Adjusting a split rule because a result is thin is the documented
   overfitting mechanism the split exists to prevent.** Where a 25% window
   holds one trade, the literature's answer is that the strategy trades too
   rarely to validate this way — not that the window is wrong.

So a thin holdout is REPORTED, never resized. `HoldoutPartition` carries the
counts precisely so a caller can see the window is too thin to conclude
anything, and say so, rather than quietly widening it.

WHAT THIS MODULE DOES NOT DECIDE
----------------------------------
No embargo length, no fold count, no train/test ratio beyond §46.9's own 25%.
All three are the next act's rulings and nothing here forecloses them: **a
single contiguous partition has ONE boundary and no inter-fold gap**, which is
exactly why it can land while the embargo length is still unruled. An embargo
applies at fold boundaries created later; it does not change where this one is.

Research-side, per the standing ruling that already homes
`research/detectability.py` here: `runtime/universe.py:4-8` ruled the
research-side measures out of the runtime, and no decision path imports this.

TWO ENTRY POINTS, ONE RULE — AND THE SECOND ONE IS WHY THE FIRST HAD NO
CALLERS (CL-95, 2026-10-05)
-------------------------------------------------------------------------
`partition` takes rows carrying `information_anchor` and `resolved_at` — the
evidence corpus's shape — and its only caller in the estate is
`research/evidence_collector.py`. **Every creation and testing loop holds
`[(date, return)]` tuples instead, so none of them could call it**, and
measured 2026-10-05 the boundary is re-derived at **eighteen sites across
nine production files** (`scripts/measure_boundary_sites.py`): nine loops plus
the counterfactual and `run_specifications`. CL-95's row says three files and
four sites; it is nine and eighteen.

**AND THE CLONE IS ALREADY INCONSISTENT, WHICH IS THE WHOLE ARGUMENT.** Those
eighteen sites split five DIFFERENT inputs — `dated`, `dated_net`,
`dated_gross`, `bars`, `rets` — and use two different spellings of the
fraction: seventeen hardcode `0.75` and `run_specifications` alone reads
`1.0 - holdout_frac`. `loop_kk_queue.py:317` splits RAW bars where every other
site splits the label-filtered returns, and the two conventions put the same
instrument's boundary **68 bars apart on every one of five instruments
measured** — 0.25 of the 272 bars dropped before the split. That is not a
style preference; it is one ruled decision with two live answers.

So `boundary_for_dated` is the loops' entry point to the SAME rule: it reuses
`HOLDOUT_FRACTION`, refuses what `partition` refuses, and reports a thin
holdout in the same words rather than resizing. It is not a second rule and
it does not duplicate `partition` — it is the same section read over the
shape the callers have.

**IT COMPUTES THE COUNT BOUNDARY, DELIBERATELY, AND REPORTS THE SPAN IT
ACHIEVES.** The loops have always split by COUNT (`int(len(rows) * 0.75)`) and
§46.9's words are *"a contiguous most-recent holdout of at least 25% of the
span"*. Those differ whenever a series has gaps, and measured 2026-10-05 the
count rule delivers **below 25% of calendar span on three of six real
instruments** (ISUS 24.3%, MXNZAR 24.1%, BTC-USD 25.0% to three figures and
under it on the fourth). Moving the boundary to satisfy the span reading would
change the window every past verdict was judged on, which is not a change
engineering makes inside a consolidation. So the count rule is preserved
EXACTLY — every swap is a no-op by construction — and `span_fraction` and
`meets_span_rule` are REPORTED on every result, so a breach of the ruled floor
is visible instead of invisible. The decision is surfaced, not taken.

THE REFUSAL IS ASKED FOR, NOT AWAITED
---------------------------------------
A prediction row carries `NOT_AN_OBSERVATION` for all three moments.
`NotAnObservation` defines no comparison operators, so a naive `row.anchor <
boundary` raises `TypeError` — a real refusal, but an unhelpful one that names
neither the row nor the reason. **`require_observation` is the loud refusal and
this module CHOOSES to call it**, before any comparison, so a prediction row in
a training corpus is reported as what it is.
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Optional, Sequence

from adaptive_apex.contracts.observation import require_observation

#: The row count below which a holdout is REPORTED thin. A reporting
#: threshold only: no code branches on it and it never moves a boundary —
#: `HoldoutPartition.thin_holdout_note`'s own stated rule, named here so the
#: two entry points report at the same figure rather than at two.
THIN_HOLDOUT_ROWS = 30

#: §46.9: *"a contiguous most-recent holdout of at least 25% of the span"*.
#: The section's own figure, not a tuning knob.
HOLDOUT_FRACTION = 0.25


class HoldoutUndefinable(ValueError):
    """A partition was asked for where no boundary can be placed.

    Distinct from a thin holdout, deliberately: thin is a finding to report,
    undefinable means the question has no answer — an empty corpus, or one
    whose span is zero because every row shares a moment.
    """


@dataclass(frozen=True)
class HoldoutPartition:
    """One boundary, two sides, and the counts needed to judge the split."""

    boundary: float
    development: tuple
    holdout: tuple
    #: Rows whose anchor precedes the boundary and whose resolution follows
    #: it. **Assigned to `holdout`, and named here so the choice is visible.**
    straddling: tuple
    span_start: float
    span_end: float

    @property
    def span_seconds(self) -> float:
        return self.span_end - self.span_start

    @property
    def holdout_span_seconds(self) -> float:
        return self.span_end - self.boundary

    @property
    def holdout_span_fraction(self) -> float:
        return (self.holdout_span_seconds / self.span_seconds
                if self.span_seconds else 0.0)

    def thin_holdout_note(self, minimum_rows: int = 30) -> str:
        """What to report where the window is too thin to conclude from.

        **Reported, never acted on.** `minimum_rows` is a reporting threshold
        for this message alone; it does not move the boundary, and no code
        branches on it.
        """
        if len(self.holdout) >= minimum_rows:
            return ""
        return (
            f"HOLDOUT IS THIN: {len(self.holdout)} row(s) in the most-recent "
            f"{self.holdout_span_fraction:.0%} of span. §46.9's 25% is a span "
            "rule and is NOT resized to reach a row count — adjusting a split "
            "because the result is thin is the overfitting mechanism the "
            "split exists to prevent. A window this thin means the strategy "
            "trades too rarely to validate this way, which is a finding about "
            "the strategy rather than about the window.")


@dataclass(frozen=True)
class DatedBoundary:
    """Where the holdout starts, for a caller holding a dated sequence.

    `index` is the first HOLDOUT element and therefore the development COUNT,
    which is exactly what every loop's `dev_n` has always been — so
    `rows[:b.index]` is the development span and `rows[b.index:]` the holdout,
    unchanged from the eighteen hand-rolled sites this replaces.
    """

    index: int
    total: int
    fraction: float
    development: int
    holdout: int
    #: The key at `index` where the rows are `(key, value)` pairs, else None.
    boundary_label: Optional[str] = None
    #: The share of CALENDAR span the holdout gets measured from the BOUNDARY
    #: row's own date. None where the keys are not ISO dates.
    span_fraction: Optional[float] = None
    #: The same share measured from the LAST DEVELOPMENT row's date, i.e.
    #: counting the interval the boundary sits on as the holdout's.
    #:
    #: **BOTH ARE CARRIED BECAUSE §46.9 DOES NOT SAY WHICH, AND THE
    #: DIFFERENCE DECIDES THE ANSWER AT THE MARGIN.** On a perfectly regular
    #: 400-day series the count rule gives 0.248 on the first reading and
    #: 0.251 on the second: the holdout holds `n - i` ROWS but only
    #: `n - 1 - i` INTERVALS, so measuring from the boundary row undercounts
    #: by exactly one interval. A check built on the first reading alone
    #: would have filed a breach against a regular series — a false breach,
    #: which is the trap `scripts/mc_pit_replay.py`'s I2 fell into two folds
    #: ago and the reason both are reported here.
    span_fraction_inclusive: Optional[float] = None
    #: Whether §46.9's "at least 25% of the span" is met on EITHER reading.
    #: **None is not a pass** — it means the keys were not dates and the
    #: question was not asked. False means it is short on BOTH readings, so
    #: the shortfall does not depend on which one §46.9 meant.
    meets_span_rule: Optional[bool] = None
    thin_note: str = ""

    @property
    def thin(self) -> bool:
        """True where the holdout is under `THIN_HOLDOUT_ROWS` (F62 / CL-1447).
        Callers read `boundary.thin`; before this property existed they read
        it through `getattr(..., "thin", False)`, which answered False on every
        boundary. Reported only, never a resize."""
        return bool(self.thin_note)

    @property
    def span_note(self) -> str:
        """What to report where the ruled span floor is not met. Reported,
        never acted on — moving the boundary would change past verdicts."""
        if self.meets_span_rule is not False:
            return ""
        return (
            f"SPAN FLOOR NOT MET ON BOTH READINGS: the count rule reserved "
            f"{self.holdout} of {self.total} rows, which is "
            f"{self.span_fraction:.1%} of calendar span measured from the "
            f"boundary row and {self.span_fraction_inclusive:.1%} measured "
            f"from the last development row, against ARCH-06 §46.9's 'at "
            f"least 25% of the span'. Short on either reading, so the "
            f"shortfall does not turn on which one the section meant — the "
            f"series has gaps the count rule cannot see. The count rule is "
            f"PRESERVED because moving the boundary would change the window "
            f"every past verdict was judged on; the shortfall is reported so "
            f"it is visible rather than silent.")


def _iso(value) -> Optional[str]:
    text = str(value)
    if len(text) < 10 or text[4] != "-" or text[7] != "-":
        return None
    try:
        import datetime as _dt
        _dt.date.fromisoformat(text[:10])
    except ValueError:
        return None
    return text[:10]


def boundary_for_dated(rows: Sequence, *,
                       fraction: float = HOLDOUT_FRACTION) -> DatedBoundary:
    """§46.9's boundary for a caller holding `[(date, value)]` — the loops' shape.

    ONE owner for a figure that had eighteen (CL-95). The arithmetic is the
    loops' own, `int(total * (1 - fraction))`, so substituting this call for a
    hand-rolled `dev_n` moves no boundary and changes no verdict — which is
    what makes the consolidation safe to do everywhere at once.

    Refuses rather than guesses, on the same grounds as `partition`: an empty
    sequence has no boundary, and a fraction that leaves either side empty is
    not a split. A THIN holdout is REPORTED and never resized.
    """
    if not 0.0 < fraction < 1.0:
        raise HoldoutUndefinable(
            f"fraction={fraction} is not a proper fraction of the span")
    total = len(rows)
    if total == 0:
        raise HoldoutUndefinable(
            "an empty sequence has no span and therefore no boundary. This is "
            "not a thin holdout — it is a question with no answer.")
    index = int(total * (1.0 - fraction))
    if index <= 0 or index >= total:
        raise HoldoutUndefinable(
            f"{total} row(s) at fraction {fraction} puts the boundary at "
            f"{index}, which leaves {'no development span' if index <= 0 else 'no holdout'}. "
            "§46.9's split needs both sides, and this module does not shrink "
            "one to manufacture the other.")

    label = span_fraction = span_incl = meets = None
    first = rows[0]
    if isinstance(first, (tuple, list)) and len(first) >= 1:
        label = str(rows[index][0])
        # **THE QUESTION IS ASKED OFF THE FIRST KEY, AND THEN EVERY KEY MUST
        # ANSWER.** An earlier draft required rows[0], rows[index] AND rows[-1]
        # to parse before checking anything, so a sequence whose LAST key was
        # not a date skipped the whole block in silence — the mixed-key defect
        # read as "not a dated caller" instead of as a defect.
        a = _iso(rows[0][0])
        if a:
            # **AN UNSORTED SEQUENCE IS REFUSED, NOT SPLIT, and the probe
            # found this.** "The most-recent 25%" is undefined without an
            # order: splitting by POSITION on unsorted dates reserves a
            # holdout that is not the most recent, and the first draft
            # returned a NEGATIVE span fraction on such a sequence — a
            # nonsense figure that would have read as "span floor not met"
            # for entirely the wrong reason. Every production caller sorts
            # (the loaders return sorted series), so this refuses the defect
            # of a caller that forgot, and refuses nothing that works today.
            keys = [_iso(r[0]) for r in rows]
            if any(k is None for k in keys):
                raise HoldoutUndefinable(
                    "some keys are ISO dates and some are not; the boundary's "
                    "span cannot be measured over a mixed key space, and "
                    "guessing which to trust is how a split goes wrong quietly")
            if any(keys[i] < keys[i - 1] for i in range(1, len(keys))):
                bad = next(i for i in range(1, len(keys)) if keys[i] < keys[i - 1])
                raise HoldoutUndefinable(
                    f"the sequence is not in date order at position {bad} "
                    f"({keys[bad - 1]} then {keys[bad]}): §46.9 reserves the "
                    "MOST-RECENT quarter, and on an unsorted sequence a split "
                    "by position reserves a window that is not the most recent")
            import datetime as _dt
            d0 = _dt.date.fromisoformat(keys[0])
            db = _dt.date.fromisoformat(keys[index])
            dp = _dt.date.fromisoformat(keys[index - 1])
            dz = _dt.date.fromisoformat(keys[-1])
            span = (dz - d0).days
            if span > 0:
                span_fraction = (dz - db).days / span
                span_incl = (dz - dp).days / span
                meets = (span_fraction >= fraction) or (span_incl >= fraction)

    holdout = total - index
    thin = ""
    if holdout < THIN_HOLDOUT_ROWS:
        thin = (
            f"HOLDOUT IS THIN: {holdout} row(s) in the most-recent "
            f"{fraction:.0%} of the sequence. §46.9's {fraction:.0%} is a span "
            "rule and is NOT resized to reach a row count — adjusting a split "
            "because the result is thin is the overfitting mechanism the split "
            "exists to prevent.")
    return DatedBoundary(index=index, total=total, fraction=fraction,
                         development=index, holdout=holdout,
                         boundary_label=label, span_fraction=span_fraction,
                         span_fraction_inclusive=span_incl,
                         meets_span_rule=meets, thin_note=thin)


def reserve_dated(reservation_path, rows: Sequence, *, instrument: str,
                  bar_size: str, reserved_on: str,
                  fraction: float = HOLDOUT_FRACTION):
    """The boundary AND its reservation record, in one call (CL-95 + CL-96).

    The loops' wiring for `I46` was *"two lines per caller"* across eighteen
    sites; this makes it one, which is the difference between a wiring that
    lands and a wiring that is named and never done. Returns
    `(DatedBoundary, Reservation)`.

    Idempotent on the same boundary and REFUSED on a moved one — the record
    module's rule, not re-implemented here. A caller with no dates in its keys
    is refused by name: a reservation keyed on an unknown series end could
    later be read as a different series'.
    """
    from adaptive_apex.research.holdout_reservation import reserve
    b = boundary_for_dated(rows, fraction=fraction)
    end = _iso(rows[-1][0]) if isinstance(rows[0], (tuple, list)) else None
    label = _iso(b.boundary_label or "")
    if not end or not label:
        raise HoldoutUndefinable(
            "a reservation needs the series end and the boundary as ISO dates; "
            f"this sequence's keys are {rows[0][0]!r}..{rows[-1][0]!r}. A "
            "reservation keyed on an unknown end could later be read as a "
            "different series'.")
    r = reserve(reservation_path, instrument=instrument, bar_size=bar_size,
                series_end=end, total_bars=b.total, boundary_index=b.index,
                boundary_date=label, reserved_on=reserved_on)
    return b, r


#: The states a visit's boundary can be in (F62 / CL-1269, addendum 1743).
VISIT_LOCATED = "LOCATED"        #: the reserved date found; development ends before it
VISIT_UNLOCATED = "UNLOCATED"    #: a reservation exists, its date is not in this series
VISIT_UNRESERVED = "UNRESERVED"  #: no reservation on record for this (instrument, interval)


@dataclass(frozen=True)
class VisitBoundary:
    """The ONE boundary every stage of a creation visit reads (F62 / CL-1269).

    `index` is the first holdout row of the caller's sequence. `state` says
    where it came from; `record_index` is the reservation's own
    `boundary_index` (None with no reservation), `rolling_index` the §46.9
    count rule on today's sequence, and `offset` the located index minus the
    record's, so a vendor restatement is visible on the verdict, never silent.
    """
    index: int
    total: int
    state: str
    rolling_index: int
    record_index: Optional[int] = None
    boundary_date: Optional[str] = None
    reserved_on: Optional[str] = None
    reason: str = ""

    @property
    def offset(self) -> Optional[int]:
        """Located index minus the recorded one; None unless LOCATED."""
        if self.state != VISIT_LOCATED or self.record_index is None:
            return None
        return self.index - self.record_index

    @property
    def holdout(self) -> int:
        return self.total - self.index

    @property
    def thin(self) -> bool:
        """The visit's holdout is under `THIN_HOLDOUT_ROWS` (F62 / CL-1447):
        reported, never resized."""
        return self.holdout < THIN_HOLDOUT_ROWS

    @property
    def holdout_share(self) -> float:
        """The share of today's rows the holdout holds. Recorded, never
        capped: a cap would be a new number in a decision path (A7's
        R-CL96-1 note, section 3)."""
        return self.holdout / self.total if self.total else 0.0

    def as_dict(self) -> dict:
        return {"state": self.state, "index": self.index, "total": self.total,
                "record_index": self.record_index, "offset": self.offset,
                "rolling_index": self.rolling_index,
                "boundary_date": self.boundary_date,
                "reserved_on": self.reserved_on,
                "holdout_share": round(self.holdout_share, 6),
                "reason": self.reason}


def visit_boundary(rows: Sequence, reservation, *,
                   fraction: float = HOLDOUT_FRACTION) -> VisitBoundary:
    """The revisit boundary RULED for CL-1269 (addendum 1743): O3', fixed at
    the reservation, located by its DATE.

    **THE GAP (R3).** Every visit cut its own sequence at 75% of TODAY's rows
    (`boundary_for_dated`), so a revisit of a grown series trained on bars the
    first visit had reserved as holdout and a judge had read. The reservation
    recorded the boundary (`holdout_reservation`, R-L02-1) and no stage read it.

    **THE RULE.** Development is every row dated BEFORE the reserved
    `boundary_date`; the holdout starts at the FIRST row of that date. Located
    by date, not by `boundary_index`, because the vendor inserts and removes
    bars before the boundary (measured on 1,282 reservations, 2026-12-11: the
    index named another bar on 7 daily series after the 2026-12-08 FX Sunday
    bars and two respanned heads; the date held on all 1,282,
    `research/R-CL1269-split-reliability-and-holdout-design.md` section 1.1).
    On an intraday series the date check cannot tell one day's bars apart, so
    the first bar of the day is taken: the boundary can only move EARLIER, by
    under one day's bars, and the holdout can only grow. No new number.

    **WHERE IT CANNOT.** No reservation: UNRESERVED, the rolling cut. A
    reservation whose date is not a row of this sequence, or is its first row
    (no development left): UNLOCATED, the rolling cut, with the reason, which
    is R-L02-1's record-only rule kept wherever the record cannot be placed.
    The reservation is read, never re-written. Restated VALUES are not a
    boundary question (CL-1266).
    """
    rolling = boundary_for_dated(rows, fraction=fraction).index
    total = len(rows)
    if reservation is None:
        return VisitBoundary(index=rolling, total=total, state=VISIT_UNRESERVED,
                             rolling_index=rolling,
                             reason="no reservation on record: the rolling §46.9 cut")
    rec_idx = int(reservation.boundary_index)
    bdate = _iso(getattr(reservation, "boundary_date", "") or "")
    common = dict(total=total, rolling_index=rolling, record_index=rec_idx,
                  boundary_date=bdate,
                  reserved_on=getattr(reservation, "reserved_on", None))
    if bdate is None:
        return VisitBoundary(index=rolling, state=VISIT_UNLOCATED,
                             reason="the reservation's boundary_date is not an ISO "
                                    "date: the rolling cut, recorded only (R-L02-1)",
                             **common)
    located = None
    for i, row in enumerate(rows):
        key = _iso(row[0]) if isinstance(row, (tuple, list)) and row else None
        if key is None:
            return VisitBoundary(index=rolling, state=VISIT_UNLOCATED,
                                 reason=f"row {i} carries no ISO date key: a date "
                                        "cannot be located; the rolling cut, "
                                        "recorded only (R-L02-1)", **common)
        if key == bdate:
            located = i
            break
        if key > bdate:
            break
    if located is None:
        return VisitBoundary(index=rolling, state=VISIT_UNLOCATED,
                             reason=f"the reserved boundary date {bdate} is not a row "
                                    "of this series: the rolling cut, recorded only "
                                    "(R-L02-1)", **common)
    if located <= 0:
        return VisitBoundary(index=rolling, state=VISIT_UNLOCATED,
                             reason=f"the reserved boundary date {bdate} is this "
                                    "series' first row, which leaves no development "
                                    "span: the rolling cut, recorded only (R-L02-1)",
                             **common)
    return VisitBoundary(index=located, state=VISIT_LOCATED,
                         reason=(f"located by date: first row of {bdate} at {located}; "
                                 f"the record says {rec_idx} (offset {located - rec_idx})"),
                         **common)


def partition(rows: Sequence, *, fraction: float = HOLDOUT_FRACTION
              ) -> HoldoutPartition:
    """Reserve the most-recent `fraction` of SPAN as an untouched holdout.

    Span is measured over `information_anchor` — when the information was
    available — because that is the moment a decision could first have used
    the row. Measuring over `resolved_at` would place the boundary by when
    outcomes finished, which is not when the corpus became knowable.

    Every row is checked with `require_observation` FIRST. A prediction row is
    refused by name rather than left to raise `TypeError` on a comparison.
    """
    if not 0.0 < fraction < 1.0:
        raise HoldoutUndefinable(
            f"fraction={fraction} is not a proper fraction of the span")
    if not rows:
        raise HoldoutUndefinable(
            "an empty corpus has no span and therefore no boundary. This is "
            "not a thin holdout — it is a question with no answer.")

    anchors = []
    for index, row in enumerate(rows):
        # ASKED FOR, not awaited. See the module docstring.
        anchor = require_observation(
            getattr(row, "information_anchor", None),
            field="information_anchor", owner=f"row[{index}]")
        require_observation(getattr(row, "resolved_at", None),
                            field="resolved_at", owner=f"row[{index}]")
        anchors.append(float(anchor))

    span_start, span_end = min(anchors), max(anchors)
    if span_end <= span_start:
        raise HoldoutUndefinable(
            f"every row shares one moment ({span_start}); a span of zero has "
            "no most-recent quarter")

    boundary = span_end - (span_end - span_start) * fraction

    development, holdout, straddling = [], [], []
    for row in rows:
        anchor = float(row.information_anchor)
        resolved = float(row.resolved_at)
        if anchor >= boundary:
            holdout.append(row)
        elif resolved > boundary:
            # SAW BOTH SIDES. Assigned to the HOLDOUT, deliberately: its
            # outcome is partly determined by data the development set must
            # not see, so leaving it in development would leak. Assigning it
            # to the holdout costs a row of training data; the reverse costs
            # the holdout its independence, and only one of those is
            # recoverable.
            #
            # **This is what an embargo will later remove entirely** by
            # excluding such rows rather than reassigning them. Act one does
            # not choose that length, so the conservative assignment stands
            # and is named rather than silent.
            straddling.append(row)
            holdout.append(row)
        else:
            development.append(row)

    return HoldoutPartition(
        boundary=boundary,
        development=tuple(development),
        holdout=tuple(holdout),
        straddling=tuple(straddling),
        span_start=span_start,
        span_end=span_end,
    )
