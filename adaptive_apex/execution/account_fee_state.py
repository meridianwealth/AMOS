r"""What rung was this account on, as known on a given date — never "the newest".

`G07 CP-FEE-STATE` (register row; ledger addendum 363 step 6: *"the daily rung,
append-only, bitemporal read-back. Pin: a lookup returns the rung that applied on
its own date, not the newest."*)

THE GAP, NAMED BEFORE BUILDING (R3)
=====================================
**What is missing.** `venue_fee_measure.latest_measurements()` returns *"The
newest measured row per (venue, instrument, kind) ... Older rows are history."*
That is the whole defect in one sentence: the rows are all on disk, dated, and
append-only, and **nothing can ask what we knew on an earlier date.** So a tier
change reads as though it had always applied, and a June decision re-priced today
would be charged September's rate.

**What the system does in its absence.** Every consumer takes the newest
measurement. Until 2026-09-26 that was harmless because there were none — the fee
arm had never produced a row (`G11`, addendum 433). It stops being harmless the
moment there are two.

**THIS IS A READ-BACK, NOT A SECOND STORE.** The measurements ledger
(`data/health/venue_fee_measurements.jsonl`) is already append-only, already
carries `run_on` per row, and already records the rung per PAIR. Writing a new
`account_fee_state.jsonl` beside it would be two stores for one fact, which is
R-002 — the defect this whole programme exists to close. Nothing here writes.

WHAT THIS STORE CAN AND CANNOT ANSWER, AND THE DIFFERENCE IS NOT PEDANTRY
==========================================================================
`run_on` is **when we LOOKED**, not when the fee CHANGED. Those are Fowler's two
axes, and only one of them is in this file:

      RECORD TIME   answerable. "Which rung had we measured, as of date D?"
      ACTUAL TIME   NOT answerable. "Which rung did the venue actually charge on
                    date D?" Between two measurements the change could have
                    happened on any day, and the ledger does not know.

**So `rung_as_of` is a RECORD-TIME read, and its docstring says so.** The pin's
words are *"the rung that applied on its own date"*; what is delivered is *the
rung we had measured by that date*, which is **the right semantics for
reproducing a decision** — it is the registry's own `recorded_at <= known_by`
rule, and a decision cannot have been priced at a rate nobody had measured yet.
Claiming the actual-time answer would be claiming knowledge the file does not
hold.

WHAT THIS DOES THAT THE PIN DOES NOT REQUIRE
==============================================
**A detected rung change carries an UNCERTAINTY WINDOW, not a date.** If the rung
read A when measured on the 3rd and B on the 21st, the change happened somewhere
in `(3rd, 21st]` — eighteen days wide, and the window's bounds are two real
measurement dates rather than an interpolation. `changes()` returns that
interval. A single "changed on" date would be a fabrication, and it is the
fabrication a reader would otherwise make by eye.

That matters concretely: addendum 360 measured the next taker rung at 0.6000%
against a published retail schedule reading something else, and recorded *"That
public schedule does not apply to this account."* A tier move on this account is
therefore only ever knowable from these measurements, so how WIDE the uncertainty
is decides whether a past re-price can be trusted at all.

THE REFUSALS, AND WHY EACH IS A RAISE AND NOT A DEFAULT
========================================================
  * **No measurement at or before the date** raises `FeeRungAbsent`, naming the
    earliest date that IS available. Falling back to the newest is the defect;
    falling back to zero is the no-silent-zero rule broken.
  * **An unmeasured row is never a rung.** The ledger records refusals — an
    XRP-USD row on 2026-09-26 reads `measured: false` with the note *"pair not in
    the account's fee response"* — and a refusal counted as a rung would be a
    rate invented out of a failure.
  * **`known_by` is a REQUIRED parameter.** No wall clock is read anywhere here:
    CLAUDE.md's determinism rule is that time is threaded, not consulted.
"""
from __future__ import annotations

import json
import os
from dataclasses import dataclass
from datetime import date
from typing import Dict, List, Optional, Sequence

from .venue_fee_measure import HEALTH_DATA_DIR, LEDGER_BASENAME

#: The only source of a rung. TradeVolume rows carry the account's own fee per
#: pair; the public-Ticker rows in the same ledger are spreads and are not rungs.
FEE_SOURCE = "TradeVolume"


class FeeRungAbsent(Exception):
    """No measured rung at or before the date asked for.

    Deliberately a raise: the alternative is returning the newest rung, which is
    the defect `G07` exists to close.
    """


@dataclass(frozen=True)
class FeeRung:
    """One measurement of what this account is charged on one pair.

    `measured_on` is when Apex LOOKED. See the module docstring: it is not when
    the fee changed, and nothing here pretends otherwise.
    """

    venue: str
    instrument: str
    measured_on: date
    taker_bps: float
    maker_bps: Optional[float]
    volume_30d: Optional[float]
    volume_currency: Optional[str]
    tier_volume: Optional[float]
    next_taker_bps: Optional[float]
    next_volume: Optional[float]
    venue_pair: Optional[str]
    basis: str
    #: F269 / CL-1456: the account's Assets on Platform in USD as the venue
    #: stated it on this row (`inputs.domain_assets_on_platform`), or None where
    #: the row carries none — every row written before 2026-12-14. Not part of
    #: `rate_key`: AoP moves daily without the rung moving, as volume does.
    aop_usd: Optional[float] = None

    @property
    def rate_key(self) -> tuple:
        """What has to differ for this to be a DIFFERENT rung.

        The rates and the rung's own volume threshold — not the 30-day volume,
        which moves every day without the rung moving, and not the date.
        """
        return (self.taker_bps, self.maker_bps, self.tier_volume)


@dataclass(frozen=True)
class RungChange:
    """A rung move, with the window it could have happened in.

    **`earliest_possible` is EXCLUSIVE and `latest_possible` INCLUSIVE:** on the
    former date the old rung was measured, so the change was after it; on the
    latter the new rung was measured, so it had happened by then.
    """

    venue: str
    instrument: str
    before: FeeRung
    after: FeeRung
    earliest_possible: date       # exclusive — the old rung was measured here
    latest_possible: date         # inclusive — the new rung was measured here

    @property
    def uncertainty_days(self) -> int:
        return (self.latest_possible - self.earliest_possible).days

    def summary(self) -> str:
        return (f"{self.venue}/{self.instrument}: taker "
                f"{self.before.taker_bps} -> {self.after.taker_bps} bps, maker "
                f"{self.before.maker_bps} -> {self.after.maker_bps}, somewhere "
                f"after {self.earliest_possible} and by {self.latest_possible} "
                f"({self.uncertainty_days} days of uncertainty; the bounds are "
                f"measurement dates, not an interpolation)")


def _as_date(value) -> date:
    if isinstance(value, date):
        return value
    return date.fromisoformat(str(value).strip())


def _ledger_rows(root: str = HEALTH_DATA_DIR) -> List[dict]:
    path = os.path.join(root, LEDGER_BASENAME)
    if not os.path.exists(path):
        return []
    from adaptive_apex.governance import jsonl_rows as _jr
    return _jr.rows(path)


def rungs(venue: str, instrument: str, *,
          root: str = HEALTH_DATA_DIR) -> List[FeeRung]:
    """Every measured rung for one pair, OLDEST FIRST, in ledger order.

    **File order is the tie-break within a date**, and that is not incidental:
    the ledger is append-only, so a later line is later knowledge. It happens on
    2026-09-26, where XRP-USD has a refused row and then a measured one from the
    same day, before and after the symbol-map repair in addendum 433.
    """
    out: List[FeeRung] = []
    for r in _ledger_rows(root):
        if r.get("source") != FEE_SOURCE or not r.get("measured"):
            continue
        if r.get("venue") != venue or r.get("instrument") != instrument:
            continue
        if r.get("fee_bps") is None:
            continue
        out.append(FeeRung(
            venue=r["venue"], instrument=r["instrument"],
            measured_on=_as_date(r["run_on"]),
            taker_bps=float(r["fee_bps"]),
            maker_bps=(None if r.get("maker_fee_bps") is None
                       else float(r["maker_fee_bps"])),
            volume_30d=(None if r.get("volume_30d") is None
                        else float(r["volume_30d"])),
            volume_currency=r.get("volume_currency"),
            tier_volume=(None if r.get("tier_volume") is None
                         else float(r["tier_volume"])),
            next_taker_bps=(None if r.get("next_fee_bps") is None
                            else float(r["next_fee_bps"])),
            next_volume=(None if r.get("next_volume") is None
                         else float(r["next_volume"])),
            venue_pair=r.get("venue_pair"),
            basis=r.get("basis", ""),
            aop_usd=(None if r.get("aop_usd") is None
                     else float(r["aop_usd"])),
        ))
    # stable sort on the date alone, so equal dates keep ledger order
    return sorted(out, key=lambda x: x.measured_on)


def rung_as_of(venue: str, instrument: str, *, known_by: date,
               root: str = HEALTH_DATA_DIR) -> FeeRung:
    """The newest rung measured ON OR BEFORE `known_by`. **Never the newest.**

    A RECORD-TIME read — "what had we measured by then" — which is the registry's
    own `recorded_at <= known_by` rule and the right basis for re-pricing a past
    decision. See the module docstring on why the actual-time question is not
    answerable from this ledger.
    """
    if not isinstance(known_by, date):
        raise FeeRungAbsent(
            "known_by must be a date: this is a bitemporal read and there is no "
            "clock here to fall back on")
    series = rungs(venue, instrument, root=root)
    if not series:
        raise FeeRungAbsent(
            f"no measured rung for {venue}/{instrument} in the measurements "
            "ledger at all. The fee arm may not be running; see `G11`.")
    eligible = [r for r in series if r.measured_on <= known_by]
    if not eligible:
        raise FeeRungAbsent(
            f"no rung for {venue}/{instrument} measured on or before "
            f"{known_by}; the earliest is {series[0].measured_on}. The newest "
            "rung is NOT substituted — that is the defect this refusal exists "
            "to prevent.")
    return eligible[-1]


def changes(venue: str, instrument: str, *,
            root: str = HEALTH_DATA_DIR) -> List[RungChange]:
    """Every rung move, each with the window it could have happened in.

    Compares consecutive measurements on `rate_key`, so a 30-day volume that
    drifts without moving the rung is not a change.
    """
    series = rungs(venue, instrument, root=root)
    out: List[RungChange] = []
    for before, after in zip(series, series[1:]):
        if before.rate_key == after.rate_key:
            continue
        out.append(RungChange(
            venue=venue, instrument=instrument, before=before, after=after,
            earliest_possible=before.measured_on,
            latest_possible=after.measured_on))
    return out


def observed_pairs(*, root: str = HEALTH_DATA_DIR) -> List[tuple]:
    """Every (venue, instrument) with at least one measured rung."""
    seen = []
    for r in _ledger_rows(root):
        if r.get("source") != FEE_SOURCE or not r.get("measured"):
            continue
        key = (r.get("venue"), r.get("instrument"))
        if key not in seen:
            seen.append(key)
    return seen


def state_as_of(*, known_by: date, pairs: Optional[Sequence[tuple]] = None,
                root: str = HEALTH_DATA_DIR) -> Dict[tuple, object]:
    """The rung in force for each pair as of `known_by`, or the refusal reason.

    A mapping rather than a raise, because the point of a state view is to show
    every pair including the ones with nothing to show — a pair silently missing
    from a report reads as a pair with no cost.
    """
    out: Dict[tuple, object] = {}
    for key in (pairs if pairs is not None else observed_pairs(root=root)):
        try:
            out[tuple(key)] = rung_as_of(key[0], key[1], known_by=known_by,
                                         root=root)
        except FeeRungAbsent as exc:
            out[tuple(key)] = str(exc)
    return out
