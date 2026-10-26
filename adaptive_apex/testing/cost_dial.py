"""The T2 cost dial, resolved from the cost registry — build order line 11
(item 2), R-B RULED 2026-09-17 (ledger addendum 291's dated note).

THE GAP, NAMED (R3). `scripts/t2_live_run.py` carried
`COST_DIAL_BPS = {"equity": 2 * 5.51, "crypto": 2 * 80.0}` — a second cost
source beside `execution/cost_registry.py`, which CLAUDE.md names as THE
single source and which already held the RATIFIED fx-cross schedules
(addenda 266/267) and ISUS's interim. Addendum 288's first discovery: 5 of
8 paper strategies REFUSED at T2 with "no cost dial for class 'fx'" (x4)
and "class 'unknown'" (ISUS). What the estate did in the gap's absence:
two classes were judged for LIVE promotion at a figure with no registry
basis, dated to nothing, and two more could not be judged at all.

THE RULING (verbatim, addendum 291's dated note): "the T2 runner resolves
each strategy's cost dial from the cost registry — the instrument's
schedule as of the cycle day, round trip — and the hard-coded
COST_DIAL_BPS table is deleted. No new figure is introduced; the figures
are the ratified schedules."

WHAT THIS DOES THAT THE RULING'S CHECK DOES NOT REQUIRE
========================================================
- BITEMPORAL. The dial is the schedule as of the CYCLE DAY, known by that
  day — a cycle judged in June reads June's Kraken fee (40 bps/side), not
  August's (80). A class table cannot express that; this can, because the
  registry does and this only asks it.
- TWO LEGS PRICED SEPARATELY. Round trip = BUY leg + SELL_TO_CLOSE leg, each
  priced by the registry (transaction tax is BUY-only in the registry's own
  `price()`), never "one side doubled".
- SIZE-DEPENDENT TERMS ARE SEPARATED, NOT BLURRED. The registry prices a
  flat commission (`commission_flat_usd`) and market impact at a NOTIONAL.
  At the £25 pilot (t2_envelope_v1) IBKR's USD 2 fx minimum is ~625 bps a
  side — a dial carrying it would make the T2 gate's containment test
  (`promotion_judge.t2_promotion_gate` conditions c and d: paper shortfall
  inside the dial) TRIVIALLY TRUE for fx, i.e. the gate would pass on the
  pilot's smallness. Found by this build's own break-test before wiring.
  So `dial_bps` is the RATE round trip (size-invariant components: rate
  commission, spread, slippage, tax, fx conversion, custody), which is the
  quantity the paper twin charges (`asset_access.SIDE_COST_BY_CLASS`, a
  per-side RATE) and therefore the quantity a paper shortfall can be
  contained within; the flat and impact terms are priced at the STATED
  notional and carried beside it in `at_notional`, so the pilot-size
  problem (addendum 291: "STILL OPEN ... the pilot size") is VISIBLE on
  every status row rather than hidden in a blurred figure. CHOSEN ON THE
  GATE'S OWN CONTRACT, UNRULED: a ruling that the gate should read the
  all-in figure at notional changes one line in the runner.
- ABSENCE IS A DECLARED OUTCOME. An instrument the registry has no schedule
  for (today: every equity but ISUS — `research/backtest_costs.py` found
  the same on 2026-08-25) resolves to `CostDialAbsent` carrying the
  registry's own reason and WHAT THE REGISTRY HOLDS, so the unblock is on
  the row: register the schedule. Never zero, never a nearest match, never
  a class blur — the registry's three rules reach the T2 verdict. No
  interim is accepted here, deliberately: T2 is the order edge, and a
  strategy promoted to real money on an ASSUMED cost is R-002 at its most
  expensive point. (Backtests may declare an interim and COUNT it —
  `backtest_costs.price_window`; that is research, this is promotion.)
- THE VENUE IS THE REGISTRY'S, NOT A HAND MAP'S. The schedule that covers
  the instrument names its venue and account class; the runner's
  `VENUE_BY_CLASS` (which lacked fx entirely) is not consulted here.
- THE F28 BREAK-EVEN IS CARRIED BESIDE THE DIAL. A pass row's `f28.
  cost_dial_bps` is a different quantity — the strategy's gross capture per
  round trip, "the cost at which net capture is zero" (`creation_feedback.
  f28_block`). `margin_bps(f28, dial)` is what the strategy has left after
  the venue's round trip as of the cycle day; a negative margin means the
  cost moved past the strategy since it was judged.

DETERMINISM: no clock — `on` is threaded by the caller; no randomness.
"""

from __future__ import annotations

import datetime as dt
from dataclasses import dataclass, field
from typing import Dict, Mapping, Optional, Sequence, Tuple

from adaptive_apex.execution.cost_registry import (
    CostRegistry, CostRegistryMisuse, CostScheduleAbsent, CostSchedule,
    build_default_registry,
)

#: Vendor suffix the tester's registry rows carry for crypto instruments
#: (`asset_access.asset_class_of`: ".CC" -> crypto) while the cost
#: registry keys Kraken's schedule on the bare pair ("BTC-USD"). The alias
#: is an IDENTITY (same instrument, vendor spelling), not a nearest match,
#: and the dial records which spelling matched.
CRYPTO_VENDOR_SUFFIX = ".CC"


class CostDialMisuse(Exception):
    """The dial was asked for in a way that cannot be answered honestly."""


@dataclass(frozen=True)
class CostDial:
    """One strategy's round-trip cost dial as of one cycle day."""
    strategy_id: str
    instrument: str
    #: The registry spelling that matched (== instrument unless aliased).
    matched_as: str
    venue: str
    account_class: str
    schedule_id: str
    schedule_version: str
    as_of: str
    known_by: str
    #: RATE round trip, bps — what the gate reads. Size-invariant.
    dial_bps: float
    buy_rate_bps: float
    sell_rate_bps: float
    #: The size-dependent terms at the stated notional, bps round trip.
    at_notional: Dict[str, float]
    stated_gaps: Tuple[str, ...] = ()
    basis: str = ""

    def as_record(self) -> dict:
        return {
            "resolved": True,
            "instrument": self.instrument, "matched_as": self.matched_as,
            "venue": self.venue, "account_class": self.account_class,
            "schedule": f"{self.schedule_id}@{self.schedule_version}",
            "as_of": self.as_of, "known_by": self.known_by,
            "dial_bps": self.dial_bps,
            "buy_rate_bps": self.buy_rate_bps,
            "sell_rate_bps": self.sell_rate_bps,
            "at_notional": dict(self.at_notional),
            "stated_gaps": list(self.stated_gaps),
            "basis": self.basis,
        }


@dataclass(frozen=True)
class CostDialAbsent:
    """The registry could not price this instrument on this day. A
    declared outcome carrying the registry's reason and its holdings."""
    strategy_id: str
    instrument: str
    as_of: str
    reason: str
    registry_holds: Tuple[str, ...] = ()

    def as_record(self) -> dict:
        return {
            "resolved": False,
            "instrument": self.instrument, "as_of": self.as_of,
            "reason": self.reason,
            "registry_holds": list(self.registry_holds),
            "unblock": ("register a dated cost schedule for this instrument "
                        "in execution/cost_registry.build_default_registry "
                        "(a registry act with its own evidence and ruling, "
                        "addendum 266/267's route); no interim is accepted "
                        "at the T2 dial"),
        }


def _day(on) -> dt.date:
    if isinstance(on, dt.date):
        return on
    try:
        return dt.date.fromisoformat(str(on)[:10])
    except ValueError as exc:
        raise CostDialMisuse(f"cycle day {on!r} is not a date: {exc}")


def _candidates(registry: CostRegistry, instrument: str
                ) -> Tuple[str, Sequence[CostSchedule]]:
    """Schedules keyed on this instrument, trying the exact spelling first
    and the crypto vendor alias second. Returns (spelling matched, list)."""
    exact = [s for s in registry.schedules if s.instrument_id == instrument]
    if exact:
        return instrument, exact
    if instrument.upper().endswith(CRYPTO_VENDOR_SUFFIX):
        bare = instrument[: -len(CRYPTO_VENDOR_SUFFIX)]
        alias = [s for s in registry.schedules if s.instrument_id == bare]
        if alias:
            return bare, alias
    return instrument, []


def _rate_and_size_terms(est, schedule: CostSchedule,
                         share_price_usd: Optional[float] = None
                         ) -> Tuple[float, float, float]:
    """(rate bps, flat bps at notional, impact bps at notional) for one
    priced leg. The registry folds the flat commission into `commission`
    as `commission_flat_usd / size * 1e4`; the schedule's own
    `commission_bps` is the rate part, so the flat share is the difference.
    Impact is its own component. 2026-09-22: a per-share leg's rate is
    `per_share_rate_bps(side, price)` (size-invariant given the price);
    its minimum / maximum / TAF-cap excess is the size term."""
    rate_commission = schedule.commission_bps
    if schedule.needs_share_price:
        # the regulatory part of the per-share rate lands in transaction_tax,
        # the commission part in commission; split the same way
        ps_total = schedule.per_share_rate_bps(est.side, share_price_usd)
        ps_reg = schedule.per_share_rate_bps(est.side, share_price_usd) - \
            schedule.per_share_rate_bps("BUY", share_price_usd)
        rate_commission += ps_total - ps_reg
    flat_bps = est.commission.bps - rate_commission
    # `F93` / `CL-330` (2026-10-26): the currency conversion is NOT a part of the
    # dial. The dial is, by this module's own contract, "the quantity the paper
    # twin charges" - and the paper twin's class rate charges no conversion - so
    # a conversion inside it would widen T2's containment bound by up to 3 bps a
    # round trip, a decision threshold moved by a build. It is carried BESIDE
    # the dial as its own at-notional term (`conversion_round_trip_bps`), and
    # `total_round_trip_bps` - the all-in figure creation reads - includes it.
    # Not folded into `flat_round_trip_bps` either: four readers (the budget
    # floor, cost parity, containment, the benchmark) read that as a commission
    # minimum, and every one of them stays byte-identical.
    impact_bps = est.market_impact.bps
    conv_bps = est.fx_conversion.bps
    # Rounded to 9 dp: the subtraction leaves ~1e-13 of floating residue
    # that differs by notional, and the rate dial must be EXACTLY
    # size-invariant (the break-test's own plant, 2026-09-19).
    rate_bps = round(est.total_bps - flat_bps - impact_bps - conv_bps, 9)
    return rate_bps, round(flat_bps, 9), round(impact_bps, 9)


def resolve_cost_dial(*, instrument: str, on, notional_usd: float,
                      strategy_id: str = "", registry: Optional[CostRegistry] = None,
                      known_by=None, share_price_usd: Optional[float] = None):
    """One instrument's dial as of `on`. Returns `CostDial` or
    `CostDialAbsent` — never raises for absence, only for misuse."""
    if notional_usd is None or float(notional_usd) <= 0:
        raise CostDialMisuse(
            f"{strategy_id or instrument}: a notional is required to price "
            "the size-dependent terms; a zero would read a flat fee as free")
    reg = registry or build_default_registry()
    day = _day(on)
    kb = _day(known_by) if known_by is not None else day
    matched_as, cands = _candidates(reg, instrument)
    holds = tuple(sorted({s.instrument_id for s in reg.schedules}))
    if not cands:
        return CostDialAbsent(
            strategy_id=strategy_id, instrument=instrument, as_of=str(day),
            reason=(f"no cost schedule for {instrument!r} on any venue; the "
                    "registry applies no default and substitutes no nearest "
                    "match"),
            registry_holds=holds)
    # 2026-09-22: a per-share schedule (US equities on IBKR's tiered plan)
    # needs the share price to be a number at all; a caller that has none
    # gets ABSENT with the reason, never a zero and never a crash.
    if any(s.needs_share_price for s in cands) and (
            share_price_usd is None or float(share_price_usd) <= 0):
        return CostDialAbsent(
            strategy_id=strategy_id, instrument=instrument, as_of=str(day),
            reason=(f"{matched_as!r} is priced PER SHARE (IBKR tiered) and the "
                    "caller supplied no share price; a per-share fee at an "
                    "unknown price is not a number (no silent zero)"),
            registry_holds=holds)
    pairs = sorted({(s.venue, s.account_class) for s in cands})
    priced = []
    refusals = []
    for venue, acct in pairs:
        try:
            buy = reg.resolve(instrument_id=matched_as, venue_id=venue,
                              account_class=acct, side="BUY",
                              size_usd=float(notional_usd),
                              as_of_timestamp=day, known_by=kb,
                              share_price_usd=share_price_usd)
            sell = reg.resolve(instrument_id=matched_as, venue_id=venue,
                               account_class=acct, side="SELL_TO_CLOSE",
                               size_usd=float(notional_usd),
                               as_of_timestamp=day, known_by=kb,
                               share_price_usd=share_price_usd)
        except CostScheduleAbsent as exc:
            refusals.append(" ".join(str(exc).split())[:200])
            continue
        except CostRegistryMisuse as exc:
            # Overlapping schedules are a registry defect; surface, never pick.
            raise CostDialMisuse(f"{strategy_id or instrument}: {exc}")
        priced.append((venue, acct, buy, sell))
    if not priced:
        return CostDialAbsent(
            strategy_id=strategy_id, instrument=instrument, as_of=str(day),
            reason=(f"schedule(s) exist for {matched_as!r} but none covers "
                    f"{day} known by {kb}: " + " | ".join(refusals)),
            registry_holds=holds)
    if len(priced) > 1:
        raise CostDialMisuse(
            f"{strategy_id or instrument}: {len(priced)} venues price "
            f"{matched_as!r} on {day} ({[p[0] for p in priced]}); the "
            "execution venue is a ruling, not a tie to break here")
    venue, acct, buy, sell = priced[0]
    # `R-COST-CORRECTIONS` (2026-10-09): the row may be a CORRECTION, which
    # `schedules` (and so `cands`) does not list; `row_for` reads both.
    schedule = reg.row_for(buy)
    b_rate, b_flat, b_imp = _rate_and_size_terms(buy, schedule, share_price_usd)
    s_rate, s_flat, s_imp = _rate_and_size_terms(sell, schedule, share_price_usd)
    dial = b_rate + s_rate
    at_notional = {
        "notional_usd": float(notional_usd),
        "share_price_usd": (float(share_price_usd) if share_price_usd else None),
        "flat_round_trip_bps": b_flat + s_flat,
        "impact_round_trip_bps": b_imp + s_imp,
        # F93 / CL-330: the currency conversion, BESIDE the dial (see
        # `_rate_and_size_terms`); 0.0 where the listing is GBP or the lookup
        # is known before the account record.
        "conversion_round_trip_bps": buy.fx_conversion.bps + sell.fx_conversion.bps,
        "total_round_trip_bps": buy.total_bps + sell.total_bps,
    }
    return CostDial(
        strategy_id=strategy_id, instrument=instrument, matched_as=matched_as,
        venue=venue, account_class=acct,
        schedule_id=buy.schedule_id, schedule_version=buy.schedule_version,
        as_of=str(day), known_by=str(kb),
        dial_bps=dial, buy_rate_bps=b_rate, sell_rate_bps=s_rate,
        at_notional=at_notional, stated_gaps=tuple(buy.stated_gaps),
        basis=(f"cost_registry {buy.schedule_id}@{buy.schedule_version} "
               f"({venue}/{acct}) as of {day} known by {kb}: BUY rate "
               f"{b_rate:.2f} + SELL_TO_CLOSE rate {s_rate:.2f} bps; flat "
               f"{b_flat + s_flat:.2f} and impact {b_imp + s_imp:.2f} bps "
               f"round trip at USD {float(notional_usd):.2f} carried beside "
               "(R-B, addendum 291)"))


def resolve_book(registry_rows: Sequence[Mapping], *, on, notional_usd: float,
                 registry: Optional[CostRegistry] = None,
                 legs_of=None, price_of=None
                 ) -> Tuple[Dict[str, CostDial], Dict[str, CostDialAbsent]]:
    """Every strategy's dial, keyed by strategy id, split into resolved and
    absent. The first leg is the priced instrument (the runner's own
    convention, `legs_of(s)[0]`); a strategy with no instrument is ABSENT
    with that reason, never skipped."""
    reg = registry or build_default_registry()
    dials: Dict[str, CostDial] = {}
    absent: Dict[str, CostDialAbsent] = {}
    for row in registry_rows:
        sid = str(row.get("strategy_id") or "")
        legs = (legs_of(row) if legs_of is not None
                else tuple(row.get("instruments") or ()) or (row.get("instrument"),))
        inst = legs[0] if legs else None
        if not inst:
            absent[sid] = CostDialAbsent(
                strategy_id=sid, instrument="", as_of=str(_day(on)),
                reason="registry row names no instrument; nothing to price")
            continue
        # 2026-09-22: `price_of(instrument, on)` -> the share price a
        # per-share schedule needs (None where the caller has none).
        px = price_of(str(inst), on) if price_of is not None else None
        out = resolve_cost_dial(instrument=str(inst), on=on,
                                notional_usd=notional_usd, strategy_id=sid,
                                registry=reg, share_price_usd=px)
        if isinstance(out, CostDial):
            dials[sid] = out
        else:
            absent[sid] = out
    return dials, absent


def pool_dial(member_dials: Mapping[str, CostDial]) -> Optional[dict]:
    """ONE dial for a (family, venue) pool whose members carry their own:
    the MINIMUM member dial — the tightest budget — so a pool is contained
    only if it is contained within its most expensive-to-clear member's
    budget. CHOSEN A PRIORI, UNRULED, conservative direction stated; the
    members' own dials ride beside it so the choice is auditable. None
    for an empty pool (nothing to budget against, never zero)."""
    if not member_dials:
        return None
    by_sid = {sid: d.dial_bps for sid, d in member_dials.items()}
    tight = min(by_sid, key=lambda s: (by_sid[s], s))
    return {"dial_bps": by_sid[tight], "tightest_member": tight,
            "member_dials_bps": dict(sorted(by_sid.items())),
            "rule": "min over members (a priori, UNRULED, conservative)"}


def margin_bps(f28_cost_dial_bps: Optional[float], dial: CostDial) -> Optional[dict]:
    """The strategy's F28 break-even capture minus the venue round trip as
    of the cycle day. None where the pass row carried no F28 cost dial —
    a gap, never a zero."""
    if f28_cost_dial_bps is None:
        return None
    m = float(f28_cost_dial_bps) - dial.dial_bps
    return {"f28_breakeven_bps": float(f28_cost_dial_bps),
            "registry_round_trip_bps": dial.dial_bps,
            "margin_bps": m,
            "note": ("gross capture per trip at judgement minus the venue's "
                     "rate round trip as of the cycle day; negative means the "
                     "cost moved past the strategy since it was judged")}
