"""T1 — the pessimistic-fill paper engine, and the future twin.

**T-R1, MADE STRUCTURAL:** the engine may never grant a better fill
than the market showed. Three pessimisms are built in and none is a
parameter a caller can soften:

1. **One bar of delay, always.** A signal computed at bar t's close
   executes at bar t+1's close — never the same bar. (Basis: the
   decision cannot precede the information; grade-A queue evidence says
   real fills sit at the back, −0.775bp vs −0.058bp front.)
2. **The fill is worsened by the full declared side cost** — spread
   plus taker fee as the class interim (equity 5.51bps/side, the
   measured IBKR interim; crypto 80bps/side, the conservative
   registered Kraken figure). A buy fills ABOVE the close, a sell
   BELOW, and `cost_side <= 0` is refused — an optimistic fill is
   unrepresentable because no argument exists through which one could
   arrive.
3. **Depth is a declared seam.** Partial fills against visible depth
   activate where a book exists (the Kraken depth adapter, crypto
   only); elsewhere the whole size fills at the worsened price and the
   telemetry's opportunity part says so as a stated gap — pessimism by
   charge, not by silence. SEAM: not fitted, not calibrated, this is
   where the depth wiring goes.

Every executed trade is written to the telemetry store at decision time
(all four Perold parts: delay measured, explicit charged, implicit and
opportunity declared not_applicable with their reasons until a book and
a live twin exist). The running score is FORWARD ONLY (the F25 header's
own words): the annualised Sharpe of the paper equity curve, weighted
by T-R8's provisional 0.5 paper rate, recorded through
`RunningScoreLedger` (wired, not duplicated) with the ruling reference
the ledger's refusal gate demands, and written to the scorecard through
the grey writer alone.
[Dated correction, 2026-09-18 (item 14 S2): the sentence above was FALSE
on disk from the day it was written — this module never imported the
ledger, and `scripts/t1_paper_run.py` said so in a NOTE. The ledger is
now called on the T1 path through `testing/exchange_rate_wire.
ledger_update`, with `EXCHANGE_RATE_RULING` as the ruling reference (its
first reader), and the gate's result rides the period row's `learning`
block. The claim is left as written so the correction can be checked.]

R-CL-19 stops applying the moment this module runs: T1 is the first
stage that EARNS evidence.

DETERMINISM: dates from the data; no clock; identical series produce
identical trades, equity and score.

[Dated amendment, 2026-11-04, F16 / CL-523 and CL-525 (session
adaptive-apex-oneclick-prod-49; research/R-CL523-CL525-twin-delay.md).
Pessimism 1 above is true in BARS and was false in SECONDS below a one-hour
bar: on a 15m series the next close is 900 s after the decision, while the
live path's own declared delay bound is 3,660 s (ibkr) and 3,600 s (kraken),
`fill_convention.DELAY_BOUNDS`. So the pessimistic twin was OPTIMISTIC
against live for every sub-day holder. Since this date a SUB-DAY step is
handed a `FillDelay` (the judge's own delay: measured, else the declared
bound, `fill_convention.decision_delay_s`), and a decision fills at the
first bar close of the series AT OR AFTER its close instant plus that delay,
which is the next close wherever the bar is longer than the delay. Orders
waiting for that close are QUEUED, and the rule compares a new signal with
the position the queue will leave, so an order in flight is never sent
twice. A daily step is unchanged. One bar is still the MINIMUM: the decision
cannot precede the information. Measured limit, carried: a later fill is
worse only while the edge accrues in the signal's direction; an edge whose
first minutes run AGAINST the signal from the decision itself is the one
shape in which the bound-delayed twin beats live (the gate
`scripts/mc_cl523_twin_delay.py`, its known-gap world). Every trade row now
names its `decision_bar` (CL-525): `decided_on` was always the fill bar.
The GROUND of this rule is R-CL521-2 (Hussain, addendum 1064, ruled the same
day for the tester's pricing): accuracy against the price at the bound, NOT
pessimism, which `research/R-CL521-ii-bound-pricing.md` could not show in one
week. A decision whose bound runs past its venue's session close follows
R-CL521-3 (Hussain, addendum 1065, the day-order reading): an ENTRY so decided
is not taken and is recorded in the state row's `unfillable`, and an EXIT so
decided carries overnight and fills at the first close of the series at or
after the next session's open plus the delay, so the gap is charged
(`fill_timing.carried_overnight`). A 24/7 venue, and fx outside a real closure,
have no such close (`FillDelay.closure` is empty or silent for the bar).]
"""

from __future__ import annotations

import bisect
import datetime as _dt
import json
import pathlib
from dataclasses import dataclass, field
from typing import Callable, Dict, List, Mapping, Optional, Sequence

from adaptive_apex.testing.t0_parity import _rule_signals
from adaptive_apex.testing.telemetry_store import write_trade
from adaptive_apex.testing import series_seam as _seam  # F57 / CL-813
from adaptive_apex.governance.locked_append import open_append

#: declared per-side costs by instrument class (fraction, not bps).
#: R1 — equity: the measured IBKR interim (5.51bps/side, live
#: 2026-08-21); crypto: the conservative registered Kraken schedule
#: (80bps/side taker, v2).
#: `SIDE_COST` was DELETED here by `G13 CP-ASSET-CLASS` (2026-09-26, ledger
#: addendum 438), not shadowed. It was a TWO-class table — equity and crypto —
#: duplicating `testing/asset_access.SIDE_COST_BY_CLASS`, which carries fx as
#: well. The pairing of that table with a two-way ternary in
#: `scripts/t1_paper_run.py` charged the three registered fx crosses in the
#: paper book EQUITY cost at 5.51 bps/side against fx's 29.45 — a 5.34x
#: under-charge across four strategy slots. There is one table now, and
#: `tests/test_asset_class_authority.py` asserts this name is absent.

#: T-R8's ruling reference, verbatim — what the ledger's gate demands.
EXCHANGE_RATE_RULING = ("T-R8, amos_testing_loop_v3 (ratified with "
                        "corrections 2026-08-30, addendum 142): paper "
                        "provisionally 0.5 of live until the first "
                        "pilot measures the ratio")
PAPER_WEIGHT = 0.5


class PaperMisuse(Exception):
    pass


#: F95 / CL-801 (R-CL801-1 option T-prime, ledger addendum 1538): a per-fill
#: rate source, (bar date, bar close) -> `paper_rate.SideRate`.
SideRateFn = Callable[[str, Optional[float]], object]


def _charge(side_rate: Optional[SideRateFn], cost_side: float, d: str,
            px: float, side: Optional[str]):
    """One fill's charge: (fraction applied to equity, the row's `cost`
    record or None, the explicit Perold part, `venue_fees_bps`).

    Without `side_rate`, the engine as before: `cost_side` everywhere and no
    cost record. With it, the registry rate on the bar date `d`; where none
    is known the fill is UNPRICED: nothing is applied to equity, the
    explicit part is `{"unpriced": reason}`, never a number, and the record
    says `equity_charge_bps` 0.0 so a reader restates exactly what was
    applied (`paper_rate.restate_points`)."""
    if side_rate is None:
        return cost_side, None, cost_side * 1e4, cost_side * 1e4
    r = side_rate(d, px)
    rec = dict(r.record, price=px, side=side)
    if r.rate is not None:
        rec["equity_charge_bps"] = r.rate * 1e4
        return r.rate, rec, r.rate * 1e4, r.rate * 1e4
    rec["equity_charge_bps"] = 0.0
    return 0.0, rec, {"unpriced": str(rec.get("reason") or "UNPRICED")}, None


#: The rule a delayed step fills by, as its record names it (CL-523).
DELAYED_RULE = "first_close_at_or_after_decision_plus_delay"
#: The rule a sub-day step with NO delay falls back to, named on the record.
NEXT_CLOSE_RULE = "next_close"


@dataclass(frozen=True)
class FillDelay:
    """How a SUB-DAY step times its fills (F16 / CL-523).

    `seconds` is the delay the creation judge charges the same decision
    (`fill_convention.decision_delay_s`: measured, else R-CL517-2's declared
    bound), `basis` its words and `bounded` whether it is the bound;
    `close_at` maps each series stamp to its bar's CLOSE instant
    (`research/intraday_session.close_instant`, the vendor's convention).
    `seconds` None means no delay could be read: the step keeps the next
    close and its record says that this fill is UNBOUNDED against live.

    `closure` (R-CL521-3) maps a bar's stamp to (the close of the session it
    lies in, the next session's open), only where the market really closes
    after that session; a bar it does not name has no closure to cross."""
    seconds: Optional[float]
    basis: str
    bounded: bool = False
    close_at: Mapping[str, _dt.datetime] = field(default_factory=dict)
    closure: Mapping[str, tuple] = field(default_factory=dict)
    #: R-CL568-1: where given, the fill is due this long after the close, while what
    #: is held past a session's close still reads `seconds`. None is `seconds`.
    price_seconds: Optional[float] = None

    def record(self) -> dict:
        if self.seconds is None:
            return {"rule": NEXT_CLOSE_RULE, "delay_s": None,
                    "basis": self.basis,
                    "against_live": ("UNBOUNDED: no delay was read, so a "
                                     "sub-day next-close fill may be better "
                                     "than any live fill (CL-523)")}
        out = {"rule": DELAYED_RULE, "delay_s": float(self.seconds),
               "basis": self.basis, "bounded": bool(self.bounded)}
        if self.price_seconds is not None:
            out["priced_at_s"] = float(self.price_seconds)
        return out


def _iso(t: _dt.datetime) -> str:
    return t.astimezone(_dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def _from_iso(s: str) -> _dt.datetime:
    return _dt.datetime.strptime(s, "%Y-%m-%dT%H:%M:%SZ").replace(
        tzinfo=_dt.timezone.utc)


def _close_of(delay: FillDelay, d: str) -> _dt.datetime:
    t = delay.close_at.get(d)
    if t is None:
        raise PaperMisuse(
            f"no close instant for bar {d!r}: a delayed step cannot time a "
            "fill it cannot place in time, and a guessed instant is a "
            "guessed fill (CL-523)")
    return t


def _order(kind: str, value, d: str, decision_px: float,
           delay: FillDelay) -> dict:
    """One queued order: what it does, the bar and price it was decided on,
    and the instant before which no fill may be granted."""
    t0 = _close_of(delay, d)
    return {kind: value, "decision_bar": d, "decision_price": decision_px,
            "decision_close_utc": _iso(t0),
            "due_at": _iso(t0 + _dt.timedelta(seconds=float(delay.seconds)))}


def _decide(kind: str, value, entering: bool, d: str, px: float,
            delay: FillDelay, orders: List[dict], unfillable: List[dict]) -> None:
    """Queue this bar's decision, or record why it cannot be (R-CL521-3): a
    decision whose delay runs past its session's close is a day order that
    would not fill. An entry is not taken and is recorded; an exit carries to
    the next session's open plus the delay."""
    o = _order(kind, value, d, px, delay)
    c = delay.closure.get(d)
    if c is not None and _from_iso(o["due_at"]) > c[0]:
        if entering:
            unfillable.append({"decision_bar": d, "wanted": value,
                               "decision_close_utc": o["decision_close_utc"],
                               "due_at": o["due_at"],
                               "session_close_utc": _iso(c[0])})
            return
        o["session_close_utc"] = _iso(c[0])
        o["carried_overnight"] = True
        if c[1] is not None:
            o["due_at"] = _iso(c[1] + _dt.timedelta(seconds=float(delay.seconds)))
    elif delay.price_seconds is not None:
        o["due_at"] = _iso(_close_of(delay, d)
                           + _dt.timedelta(seconds=float(delay.price_seconds)))
    orders.append(o)


def _timing(o: Mapping, d: str, delay: FillDelay, dates: Sequence[str],
            closes: Mapping[str, float]) -> dict:
    """The record of how one delayed order was timed (the row's
    `fill_timing`): the delay, its basis, the three instants, the elapsed
    seconds, and the NEXT close's price, kept so the delay's own cost can be
    read off the row (the next close is what the twin charged before)."""
    tf = _close_of(delay, d)
    k = bisect.bisect_left(dates, o["decision_bar"])
    nxt = dates[k + 1] if (k < len(dates) and dates[k] == o["decision_bar"]
                           and k + 1 < len(dates)) else None
    return {"rule": DELAYED_RULE, "delay_s": float(delay.seconds),
            "basis": delay.basis, "bounded": bool(delay.bounded),
            "decision_close_utc": o["decision_close_utc"],
            "due_at": o["due_at"], "fill_close_utc": _iso(tf),
            "elapsed_s": (tf - _from_iso(o["decision_close_utc"])).total_seconds(),
            "next_close_bar": nxt,
            "next_close_px": closes.get(nxt) if nxt else None,
            "carried_overnight": bool(o.get("carried_overnight"))}


def _bars_between(dates: Sequence[str], a: str, b: str) -> Optional[float]:
    """Series bars from decision bar `a` to fill bar `b` (1.0 = the next)."""
    i, j = bisect.bisect_left(dates, a), bisect.bisect_left(dates, b)
    if i < len(dates) and dates[i] == a and j < len(dates) and dates[j] == b:
        return float(j - i)
    return None


def _read_state(path, strategy_id, series_tag: Optional[str] = None,
                telemetry_path=None) -> Optional[dict]:
    """The leg's newest snapshot, or None.

    F57 / CL-813 (R-F57-1 option (H), PROVISIONAL): a snapshot on ANOTHER
    scoring series than `series_tag` is not this leg's prior. The leg is
    RE-BASED: it replays from admission on the new series (the caller's
    `start_after`), and, where `telemetry_path` is given, one
    `series_seam.REBASE` marker is written so trade readers retire the old
    series' trades. A snapshot's `hold_px` is a price on ITS series, so
    resuming it against another series' prices would mark a USD position in
    pence. Untagged rows and an untagged step (every leg but a declared
    route) match each other: nothing changes for them."""
    p = pathlib.Path(path)
    latest = None
    if p.exists():
        from adaptive_apex.governance import jsonl_rows as _jr
        for row in _jr.rows(p):
            if row["strategy_id"] == strategy_id:
                latest = row      # append-only; last snapshot wins
    if latest is not None and _seam.tag_of(latest) != series_tag:
        if telemetry_path is not None:
            _append(telemetry_path, _seam.rebase_marker(
                strategy_id, to_series=series_tag,
                from_series=_seam.tag_of(latest),
                prior_last_date=latest.get("last_date")))
        return None
    return latest


from adaptive_apex.testing.per_bar_writes import STATE as STATE_SHAPE, repeats_last  # noqa: E402


#: F16 / CL-1116: the forward tail guard's fields a state row keeps. The rest of
#: `ForwardSeries.record()` (basis, data file, note, last kept bar) stays on the period row.
TAIL_FIELDS = ("state", "trusted", "bars_excluded", "enforced")


def step_reading(prior: Optional[Mapping], step_record: Optional[Mapping]) -> dict:
    """F16 / CL-1116: what a state row records about the STEP, not the strategy. Pure.

    `step_record` is the runner's: `stepped_on` (its reading day), `stepped_at` (the one
    instant `main` read, S8) and `tail` (`ForwardSeries.record()` for the leg). None gives
    nothing, so every other caller's row is exactly as before.

    `stepped_on` and `stepped_at` are the row's own stamp, IGNORED by the per-bar
    comparison (`per_bar_writes.IGNORED[STATE]`): a bar row says when it was stepped, and a
    new instant alone writes no row. The tail reading IS compared, so a changed reading
    writes, as the period row does. Because the per-bar rule writes only a changed row, a
    run of identical non-OK readings would leave one row; so the row also carries
    `tail_non_ok_days`, the step DAYS read non-OK since `tail_counted_since`, counted once a
    day (`tail_non_ok_last`). A non-OK day therefore writes at most one row. A prior row
    without the count starts it at zero on this day: never back-filled."""
    if not isinstance(step_record, Mapping):
        return {}
    day = step_record.get("stepped_on")
    out = {"stepped_on": day, "stepped_at": step_record.get("stepped_at")}
    tail = step_record.get("tail")
    if not isinstance(tail, Mapping):
        return out
    reading = {k: tail.get(k) for k in TAIL_FIELDS}
    counted = isinstance(prior, Mapping) and "tail_counted_since" in prior
    since = prior["tail_counted_since"] if counted else day
    n = int(prior.get("tail_non_ok_days") or 0) if counted else 0
    last = prior.get("tail_non_ok_last") if counted else None
    if reading["state"] != "OK" and day and last != day:
        n, last = n + 1, day
    out.update(tail_reading=reading, tail_non_ok_days=n, tail_non_ok_last=last,
               tail_counted_since=since)
    return out


def _append(path, row) -> None:
    from adaptive_apex.governance.live_root import stamp_row
    row = stamp_row(row)  # CL-244, addendum 717 ruling 1: every record row carries the release id (ruling 3: on the window's own rows)
    p = pathlib.Path(path)
    p.parent.mkdir(parents=True, exist_ok=True)
    with open_append(p, "a", encoding="utf-8") as fh:
        fh.write(json.dumps(row, ensure_ascii=False) + "\n")


def _carried_is_stale(last, closes, prev_in_series) -> bool:
    """`G14 CP-PENDING-EXPIRY`'s test for a decision CARRIED IN from a previous
    call: stale unless the bar about to be processed is the immediately next
    bar of the series. Extracted unchanged (F102, 2026-10-22) so the 0/1 and
    the averaged engine apply one rule; what it can and cannot catch is
    stated at its call site in `step_paper`."""
    return last is None or last not in closes or prev_in_series != last


#: F320 / CL-1397: what the hold records, so a reader can tell it from a quiet leg.
SCALE_BREAK_RULE = ("F320 / CL-1397: a close at x{bound:g} or more of the bar before it (or at its "
                    "inverse or less) is a change of scale, not a market move; the step stops before "
                    "it and steps it next cycle if the vendor has corrected it")


def _scale_break(dates: Sequence[str], closes: Mapping[str, float],
                 after: str) -> tuple:
    """F320 / CL-1397: (index, record) of the first bar after `after` whose close is
    `budget_estimator.UNMARKED_RESCALE` times or more its predecessor's, either way,
    or a non-positive close; (None, None) where there is none.

    THE GAP. Every engine here marks equity by the ratio of two closes and never asks
    whether the two are on one scale. On 2026-10-10 S-BG-7900 (MXNZAR.FOREX) was
    stepped on a close about 1000 times the one before it (equity 0.958 -> 959.1, the
    cached close since 0.912 -> 0.896); the next window carried the corrected bar, the
    store had already booked the step, and `step_paper` never revisits a bar it has
    processed. So one bad print became a permanent x1001 in the leg's path.

    WHAT THE HOLD DOES THAT A READER'S EXCLUSION DOES NOT. The bar is not consumed:
    the step ends before it, the snapshot names it (`scale_break`), and the next cycle
    tries again on whatever the vendor then serves. A corrected print steps normally
    and the path never carries the break; a scale change that persists keeps the leg
    held and named every cycle, never booked as a return. A real move of that size
    is not one a daily close makes (A4's measured largest genuine paper step was
    0.23, research/R-CL1183-measure-2026-12-10.txt). The bound is the one owner's,
    `budget_estimator.UNMARKED_RESCALE` (R-CL1183-1, chosen a priori: an order of
    magnitude), read, never copied. No clock, no randomness."""
    from adaptive_apex.testing.budget_estimator import UNMARKED_RESCALE as bound
    for i in range(1, len(dates)):
        d = dates[i]
        if d <= after:
            continue
        p0, p1 = closes.get(dates[i - 1]), closes.get(d)
        if p0 is None or p1 is None:
            continue
        p0, p1 = float(p0), float(p1)
        broken = p0 <= 0 or p1 <= 0 or p1 / p0 >= bound or p1 / p0 <= 1.0 / bound
        if broken:
            return i, {"date": d, "previous_date": dates[i - 1],
                       "previous_close": p0, "close": p1,
                       "ratio": (p1 / p0) if p0 > 0 else None,
                       "bound": bound, "rule": SCALE_BREAK_RULE.format(bound=bound)}
    return None, None


def step_paper(state_path, telemetry_path, *, strategy_id: str,
               family: str, instrument: str, params: Mapping,
               series: Sequence, cost_side: float,
               start_after: str,
               delay: Optional[FillDelay] = None,
               side_rate: Optional[SideRateFn] = None,
               series_tag: Optional[str] = None,
               step_record: Optional[Mapping] = None) -> dict:
    """Advance one strategy's paper life over any new bars.

    `side_rate` (F95 / CL-801, R-CL801-1 option T-prime, RULED by Hussain,
    "approved", ledger addendum 1538; ruling 737's condition 2): where given,
    each fill is charged the instrument's registry RATE a side on its OWN bar
    date (`paper_rate.registry_side_rate`), not `cost_side`. A bar with no
    schedule known on its date fills UNPRICED: no charge to equity, recorded
    as UNPRICED with the registry's reason, never as zero
    (`telemetry_store.write_trade`'s `cost`). None is the engine exactly as
    before, at `cost_side`.

    `delay` (F16 / CL-523): given for a SUB-DAY step only. With seconds, the
    step fills each decision at the first close at or after its close instant
    plus that delay (`_step_paper_delayed`); without, it keeps the next close
    and the snapshot's `fill_rule` says the fill is unbounded against live.
    None (every daily step) is the engine exactly as before.

    **`start_after` is the admission date and it is MANDATORY: paper
    life begins at the first bar AFTER it.** History before admission
    is the backtest — already judged, already priced into the creation
    score — and replaying it here would write reconstructed trades
    into a decision-time store (the exact violation the store's
    contract names) and dress a backtest up as forward evidence. The
    full series still feeds the RULE (warm-up needs it); only
    execution and equity begin after admission.

    Idempotent: bars at or before the last processed date are skipped.
    """
    if not (start_after or "").strip():
        raise PaperMisuse(
            "start_after (the admission date) is mandatory: without it "
            "the engine would replay history as forward evidence")
    if cost_side <= 0:
        raise PaperMisuse(
            "cost_side must be positive: a zero or negative side cost is "
            "an optimistic fill, and T-R1 makes those unrepresentable")
    if delay is not None and delay.seconds is not None:
        return _step_paper_delayed(
            state_path, telemetry_path, strategy_id=strategy_id,
            family=family, params=params, series=series,
            cost_side=cost_side, start_after=start_after, delay=delay,
            side_rate=side_rate, series_tag=series_tag,
            step_record=step_record)
    signals = _rule_signals(family, params, series)
    dates = [d for d, _ in series]
    closes = dict(series)
    prior = _read_state(state_path, strategy_id, series_tag, telemetry_path)
    held = bool(prior["held"]) if prior else False
    equity = float(prior["equity"]) if prior else 1.0
    hold_px = prior.get("hold_px") if prior else None
    last = prior["last_date"] if prior else None
    pending: Optional[str] = prior.get("pending") if prior else None
    stop, scale_break = _scale_break(dates, closes, max(start_after, last or ""))  # F320 / CL-1397

    #: `G14 CP-PENDING-EXPIRY` (2026-09-26, ledger addendum 439). A decision
    #: CARRIED IN from a previous call is only fresh if the bar about to be
    #: processed is the IMMEDIATELY NEXT bar of the series. Within one call
    #: adjacency holds by construction -- `pending` is set at the end of bar
    #: i-1 and executed at bar i -- so the check belongs to the resumption
    #: boundary alone, and `carried` is consumed on the first processed bar.
    carried: Optional[str] = pending
    expired: Optional[dict] = None

    trades, rets = [], []
    for i, d in enumerate(dates):
        if stop is not None and i >= stop:
            break                                  # F320 / CL-1397: held, named below
        if d <= start_after:
            continue
        if last is not None and d <= last:
            continue
        if carried is not None:
            # THE COUNT IS IN BARS, AND THE SERIES DEFINES WHAT A BAR IS. No
            # interval parameter is needed or wanted: a day-based rule would
            # wrongly admit an 8-hour strategy resuming a day later, which is
            # THREE bars, and would wrongly reject a daily strategy resuming
            # after a weekend, which is ONE.
            prev_in_series = dates[i - 1] if i > 0 else None
            #: WHAT THIS CATCHES AND WHAT IT CANNOT, stated because the first
            #: draft over-claimed. Two conditions, both SOUND — neither can
            #: wrongly expire a legitimate fill:
            #:
            #:   * `last` is absent from the series. The runner fetches a
            #:     ROLLING WINDOW, so a resumption after a long pause returns
            #:     bars that begin after the decision, and adjacency cannot be
            #:     established at all. This is the real operational case.
            #:   * the bar before the one being processed is not `last`, so the
            #:     series itself shows intervening bars.
            #:
            #: **IT CANNOT CATCH A SERIES THAT IS ITSELF MISSING BARS** between
            #: `last` and the next one: those two dates then LOOK adjacent, and
            #: nothing here can tell a market holiday from an absent bar. That
            #: needs the venue's own calendar and belongs to the data-quality
            #: chain, which already owns it — `HC-DQ-3` grades freshness on the
            #: LAST BAR against the venue's own calendar. Named rather than
            #: papered over with a wall-clock rule, which would wrongly drop
            #: every Monday fill of every daily equity strategy.
            if _carried_is_stale(last, closes, prev_in_series):
                expired = {
                    "pending": carried, "decided_after": last,
                    "would_execute_on": d,
                    "previous_bar_in_series": prev_in_series,
                    "last_in_series": last in closes,
                    "reason": ("a decision one bar old is a decision; this one "
                               "is older. The bar after the decision is "
                               f"{prev_in_series!r} and the bar being processed "
                               f"is {d!r}, so the order is stale and is DROPPED "
                               "rather than filled at whatever price arrived "
                               "next")}
                pending = None
            carried = None
        px = closes[d]
        # 1) execute yesterday's decision at TODAY's close, worsened
        if pending == "enter" and not held:
            _c, _cost, _ex, _vf = _charge(side_rate, cost_side, d, px, "buy")
            fill = px * (1.0 + _c)                 # buy ABOVE the close
            decision_d = dates[i - 1] if i > 0 else d
            write_trade(
                telemetry_path, strategy_id=strategy_id, scored_series=series_tag, decided_on=d,
                stage="T1", decision_price=closes.get(decision_d, px),
                order_route="paper-pessimistic-v1",
                side="buy",  # F289 / CL-1234: the order's side, so the raw delay can be signed
                fills=[{"px": fill, "qty": 1.0, "date": d}],
                shortfall={
                    "delay": (px / closes.get(decision_d, px) - 1) * 1e4,
                    "explicit": _ex,
                    "implicit": {"not_applicable":
                                 "paper: no impact simulated; the "
                                 "pessimistic charge stands in"},
                    "opportunity": {"not_applicable":
                                    "no depth book on this class yet "
                                    "(declared seam); whole size fills "
                                    "at the worsened price"}},
                execution_delay_bars=1.0,
                regime_at_decision="unlabelled-T1",
                regime_realised="unlabelled-T1",
                venue_fees_bps=_vf, cost=_cost,
                decision_bar=dates[i - 1] if i > 0 else None)
            held, hold_px = True, fill
            equity *= px / fill                    # the entry charge
            trades.append({"date": d, "side": "buy", "fill": fill})
        elif pending == "exit" and held:
            _c, _cost, _ex, _vf = _charge(side_rate, cost_side, d, px, "sell")
            fill = px * (1.0 - _c)                 # sell BELOW the close
            prev_px = closes.get(dates[i - 1], px) if i > 0 else px
            equity *= fill / prev_px               # exit day at the fill
            write_trade(
                telemetry_path, strategy_id=strategy_id, scored_series=series_tag, decided_on=d,
                stage="T1", decision_price=prev_px,
                order_route="paper-pessimistic-v1",
                side="sell",  # F289 / CL-1234: the order's side, so the raw delay can be signed
                fills=[{"px": fill, "qty": 1.0, "date": d}],
                shortfall={
                    "delay": (px / prev_px - 1) * 1e4,
                    "explicit": _ex,
                    "implicit": {"not_applicable":
                                 "paper: no impact simulated"},
                    "opportunity": {"not_applicable":
                                    "no depth book (declared seam)"}},
                execution_delay_bars=1.0,
                regime_at_decision="unlabelled-T1",
                regime_realised="unlabelled-T1",
                venue_fees_bps=_vf, cost=_cost,
                decision_bar=dates[i - 1] if i > 0 else None)
            held, hold_px = False, None
            trades.append({"date": d, "side": "sell", "fill": fill})
        elif held and i > 0:
            prev_px = closes.get(dates[i - 1], px)
            equity *= px / prev_px                 # mark to close
        pending = None
        # 2) today's decision, for TOMORROW's execution
        sig = signals.get(d)
        if sig is not None:
            if sig and not held:
                pending = "enter"
            elif not sig and held:
                pending = "exit"
        rets.append({"date": d, "equity": equity})
        last = d

    snapshot = {"strategy_id": strategy_id, "held": held,
                "hold_px": hold_px, "equity": equity,
                "last_date": last, "pending": pending,
                "trades_this_step": len(trades),
                #: `L12 CR-FORWARD-EXPOSURE` (2026-10-07, CL-08 / CL-63). How
                #: many NEW bars this step processed, and each one's equity.
                #: The runner steps every cycle, so most snapshots repeat the
                #: last bar; without the count a reader cannot tell a copy
                #: from an observation, nor a quiet rule from an engine that
                #: saw nothing. Bounded: one pair per new bar, usually 0 or 1.
                "bars_this_step": len(rets),
                "bar_equity": [[p["date"], p["equity"]] for p in rets]}
    if expired is not None:
        # Recorded, never silent: a dropped order is a decision the engine
        # declined to act on, and a reader of the state must be able to see it.
        snapshot["pending_expired"] = expired
    if scale_break is not None:                     # F320 / CL-1397
        snapshot["scale_break"] = scale_break
    if delay is not None:
        snapshot["fill_rule"] = delay.record()     # CL-523: a sub-day step is marked
    if series_tag is not None:      # F57 / CL-813: the leg's scoring series
        snapshot[_seam.TAG] = series_tag
    snapshot.update(step_reading(prior, step_record))   # F16 / CL-1116
    if not repeats_last(prior, snapshot, STATE_SHAPE):  # R-CL521-1 (viii), per-bar writes
        _append(state_path, snapshot)
    return {**snapshot, "trades": trades, "equity_points": rets}


def _load_orders(prior: Optional[Mapping], key: str, last: Optional[str],
                 closes: Mapping[str, float], delay: FillDelay) -> List[dict]:
    """The orders a delayed step carries in: its own queue, or — once, when a
    step of this strategy last ran on the next-close rule — that step's one
    pending decision, due at its close plus the delay."""
    if not prior:
        return []
    if prior.get("pending_orders") is not None:
        return [dict(o) for o in prior["pending_orders"]]
    p = prior.get("pending")
    if p is None or not last or last not in delay.close_at:
        return []
    if key == "side":
        if p not in ("enter", "exit"):
            return []
        value = p
    else:
        value = ({"enter": 1.0, "exit": 0.0}.get(p) if isinstance(p, str)
                 else float(p))
    return [_order(key, value, last, closes.get(last, 0.0), delay)]


def _conversion_lost(prior: Optional[Mapping], last: Optional[str],
                     closes: Mapping[str, float], delay: FillDelay) -> Optional[dict]:
    """CL-534's leftover (session A7, 2026-11-11): the one-bar decision
    `_load_orders` could not convert because its bar is not in this window's
    close instants. It cannot fill and is dropped, as the one-bar path drops it
    (`_carried_is_stale`: the bar is not in the series handed in), and this is
    the record of that drop. Before, it vanished with none
    (`scripts/mc_cl534_queued_carry.py`, I8)."""
    if (not prior or prior.get("pending_orders") is not None
            or prior.get("pending") is None or not last or last in delay.close_at):
        return None
    return {"pending_orders": [], "pending": prior["pending"],
            "decided_after": last, "last_in_series": last in closes,
            "reason": ("a decision carried in from a next-close step is "
                       "converted to a queued order only when its bar is in "
                       f"the window handed in; {last!r} is not, so it is "
                       "DROPPED on the record, as the one-bar path drops it")}


def _stale_queue(orders, last, closes, dates, i, d) -> Optional[dict]:
    """`G14`'s rule (`_carried_is_stale`) on a carried QUEUE: the first bar a
    resuming call processes must be the series' next bar after `last`, or
    every carried order is dropped, on the record."""
    prev_in_series = dates[i - 1] if i > 0 else None
    if not _carried_is_stale(last, closes, prev_in_series):
        return None
    return {"pending_orders": orders, "decided_after": last,
            "would_execute_on": d, "previous_bar_in_series": prev_in_series,
            "last_in_series": last in closes,
            "reason": ("orders carried across a call are fresh only when the "
                       "bar being processed is the series' next bar after the "
                       f"last one processed; the bar before {d!r} is "
                       f"{prev_in_series!r}, so every carried order is DROPPED "
                       "rather than filled at whatever price arrived next")}


def _step_paper_delayed(state_path, telemetry_path, *, strategy_id: str,
                        family: str, params: Mapping, series: Sequence,
                        cost_side: float, start_after: str,
                        delay: FillDelay,
                        side_rate: Optional[SideRateFn] = None,
                        series_tag: Optional[str] = None,
                        step_record: Optional[Mapping] = None) -> dict:
    """`step_paper` for a SUB-DAY step with a delay (F16 / CL-523).

    The three pessimisms, with the first stated in seconds: a decision on
    bar t's close fills at the close of the first series bar whose close
    instant is at or after bar t's close instant plus `delay.seconds`, never
    on bar t itself, worsened by the full side cost; depth stays the seam.
    Orders waiting for their bar are queued in the state row
    (`pending_orders`); a new signal is compared with the position the queue
    will leave, so no order is sent twice. A queue carried into a call obeys
    `G14`'s rule. Where the delay is shorter than the bar this is exactly
    `step_paper` (the gate's twin, I1). `pending` stays None on this path.
    ~~`pending_carry` grades one-bar carries and is not handed a queue.~~
    *(Struck 2026-11-11, F134 / CL-534, session A7:)* `pending_carry` grades
    every order of the queue carried across a call as one token, and a
    one-bar decision this path cannot convert is recorded as expired
    (`_conversion_lost`), never dropped silently."""
    signals = _rule_signals(family, params, series)
    dates = [d for d, _ in series]
    closes = dict(series)
    prior = _read_state(state_path, strategy_id, series_tag, telemetry_path)
    held = bool(prior["held"]) if prior else False
    equity = float(prior["equity"]) if prior else 1.0
    hold_px = prior.get("hold_px") if prior else None
    last = prior["last_date"] if prior else None
    stop, scale_break = _scale_break(dates, closes, max(start_after, last or ""))  # F320 / CL-1397
    orders = _load_orders(prior, "side", last, closes, delay)
    carried = bool(orders)
    lost = _conversion_lost(prior, last, closes, delay)     # CL-534's leftover
    expired: Optional[dict] = None
    unfillable: List[dict] = []

    trades, rets = [], []
    for i, d in enumerate(dates):
        if stop is not None and i >= stop:
            break                                  # F320 / CL-1397: held, named below
        if d <= start_after:
            continue
        if last is not None and d <= last:
            continue
        if lost is not None:
            expired = dict(lost, would_execute_on=d,
                           previous_bar_in_series=dates[i - 1] if i > 0 else None)
            lost = None
        if carried:
            stale = _stale_queue(orders, last, closes, dates, i, d)
            if stale is not None:
                expired, orders = stale, []
            carried = False
        px = closes[d]
        tc = _close_of(delay, d)
        prev_px = closes.get(dates[i - 1], px) if i > 0 else px
        # 1) every order whose due instant this bar's close has reached, in order
        held_from = prev_px if held else None
        moved = False
        while orders and _from_iso(orders[0]["due_at"]) <= tc:
            o = orders.pop(0)
            timing = _timing(o, d, delay, dates, closes)
            dpx = float(o["decision_price"]) or px
            if o["side"] == "enter" and not held:
                _c, _cost, _ex, _vf = _charge(side_rate, cost_side, d, px, "buy")
                fill = px * (1.0 + _c)             # buy ABOVE the close
                write_trade(
                    telemetry_path, strategy_id=strategy_id, scored_series=series_tag, decided_on=d,
                    stage="T1", decision_price=dpx,
                    order_route="paper-pessimistic-v1",
                    side="buy",  # F289 / CL-1234: the order's side, so the raw delay can be signed
                    fills=[{"px": fill, "qty": 1.0, "date": d}],
                    shortfall={
                        "delay": (px / dpx - 1) * 1e4,
                        "explicit": _ex,
                        "implicit": {"not_applicable":
                                     "paper: no impact simulated; the "
                                     "pessimistic charge stands in"},
                        "opportunity": {"not_applicable":
                                        "no depth book on this class yet "
                                        "(declared seam); whole size fills "
                                        "at the worsened price"}},
                    execution_delay_bars=_bars_between(dates, o["decision_bar"], d),
                    regime_at_decision="unlabelled-T1",
                    regime_realised="unlabelled-T1",
                    venue_fees_bps=_vf, cost=_cost,
                    decision_bar=o["decision_bar"], fill_timing=timing)
                held, hold_px, held_from = True, fill, px
                equity *= px / fill                # the entry charge
                moved = True
                trades.append({"date": d, "side": "buy", "fill": fill})
            elif o["side"] == "exit" and held:
                _c, _cost, _ex, _vf = _charge(side_rate, cost_side, d, px, "sell")
                fill = px * (1.0 - _c)             # sell BELOW the close
                equity *= fill / held_from         # held to the fill
                write_trade(
                    telemetry_path, strategy_id=strategy_id, scored_series=series_tag, decided_on=d,
                    stage="T1", decision_price=dpx,
                    order_route="paper-pessimistic-v1",
                    side="sell",  # F289 / CL-1234: the order's side, so the raw delay can be signed
                    fills=[{"px": fill, "qty": 1.0, "date": d}],
                    shortfall={
                        "delay": (px / dpx - 1) * 1e4,
                        "explicit": _ex,
                        "implicit": {"not_applicable":
                                     "paper: no impact simulated"},
                        "opportunity": {"not_applicable":
                                        "no depth book (declared seam)"}},
                    execution_delay_bars=_bars_between(dates, o["decision_bar"], d),
                    regime_at_decision="unlabelled-T1",
                    regime_realised="unlabelled-T1",
                    venue_fees_bps=_vf, cost=_cost,
                    decision_bar=o["decision_bar"], fill_timing=timing)
                held, hold_px, held_from = False, None, None
                moved = True
                trades.append({"date": d, "side": "sell", "fill": fill})
        if held and not moved and i > 0:
            equity *= px / prev_px                 # mark to close
        # 2) this bar's decision, against the position the queue will leave
        intended = (orders[-1]["side"] == "enter") if orders else held
        sig = signals.get(d)
        if sig is not None:
            if sig and not intended:
                _decide("side", "enter", True, d, px, delay, orders, unfillable)
            elif not sig and intended:
                _decide("side", "exit", False, d, px, delay, orders, unfillable)
        rets.append({"date": d, "equity": equity})
        last = d

    snapshot = {"strategy_id": strategy_id, "held": held,
                "hold_px": hold_px, "equity": equity,
                "last_date": last, "pending": None,
                "pending_orders": orders, "unfillable": unfillable,
                "trades_this_step": len(trades),
                "bars_this_step": len(rets),
                "bar_equity": [[p["date"], p["equity"]] for p in rets],
                "fill_rule": delay.record()}
    if expired is not None:
        snapshot["pending_expired"] = expired
    if scale_break is not None:                     # F320 / CL-1397
        snapshot["scale_break"] = scale_break
    if series_tag is not None:      # F57 / CL-813: the leg's scoring series
        snapshot[_seam.TAG] = series_tag
    snapshot.update(step_reading(prior, step_record))   # F16 / CL-1116
    if not repeats_last(prior, snapshot, STATE_SHAPE):  # R-CL521-1 (viii), per-bar writes
        _append(state_path, snapshot)
    return {**snapshot, "trades": trades, "equity_points": rets}


def step_paper_averaged(state_path, telemetry_path, *, strategy_id: str,
                        family: str, instrument: str, params: Mapping,
                        series: Sequence, cost_side: float,
                        start_after: str,
                        delay: Optional[FillDelay] = None,
                        side_rate: Optional[SideRateFn] = None,
                        series_tag: Optional[str] = None,
                        step_record: Optional[Mapping] = None) -> dict:
    """Advance one strategy's paper life when its position is FRACTIONAL.

    `side_rate` (F95 / CL-801, ledger addendum 1538) as in `step_paper`: each
    order is charged the registry rate a side on its own bar date, or fills
    UNPRICED (no charge, recorded so) where no schedule is known then.

    `delay` (F16 / CL-523) as in `step_paper`: a sub-day step with seconds
    goes to `_step_averaged_delayed`; None is the engine exactly as before.

    `F102` (fault CL-348, 2026-10-22). A creation pass judged on the station
    (CL-51 / CL-326, RULED in ledger addendum 814) holds p̄ in [0, 1], the
    average of its members' positions; `step_paper` knows held and flat. This
    engine carries the same three pessimisms and nothing else is different:

    1. one bar of delay — a target decided at bar t's close is traded at bar
       t+1's close, and a target carried in from a previous call is dropped
       when it is stale by `G14`'s rule (`_carried_is_stale`, shared);
    2. every order pays the full declared side cost on its value, a buy above
       the close and a sell below it (`averaged_position.rebalance`);
    3. depth stays the declared seam.

    How a fractional target is executed is `averaged_position`'s docstring:
    units are held between changes of p̄ and the book trades to p̄ times
    equity at a change, so drift is never re-weighted for free. A target is
    re-issued each bar until the book holds it, exactly as `step_paper`
    re-signals an entry until it fills. On a 0/1 path this engine trades as
    `step_paper` does (the F102 gate's I1).

    Every order is written to the telemetry store with its SIZE, `qty` =
    |p̄ − w| of the deployed unit, so a 0.2 step can never be read as a full
    fill (`framework_deployment.restate` charges the flat fee by it). The
    state row carries `position` (the weight after this bar's order),
    `holding`, the booked `target`, and `held` = any position at all.
    """
    from adaptive_apex.testing.averaged_position import position_path, rebalance
    if not (start_after or "").strip():
        raise PaperMisuse(
            "start_after (the admission date) is mandatory: without it "
            "the engine would replay history as forward evidence")
    if cost_side <= 0:
        raise PaperMisuse(
            "cost_side must be positive: a zero or negative side cost is "
            "an optimistic fill, and T-R1 makes those unrepresentable")
    if delay is not None and delay.seconds is not None:
        return _step_averaged_delayed(
            state_path, telemetry_path, strategy_id=strategy_id,
            family=family, params=params, series=series,
            cost_side=cost_side, start_after=start_after, delay=delay,
            side_rate=side_rate, series_tag=series_tag,
            step_record=step_record)
    targets = position_path(family, params, series)
    dates = [d for d, _ in series]
    closes = dict(series)
    prior = _read_state(state_path, strategy_id, series_tag, telemetry_path)
    equity = float(prior["equity"]) if prior else 1.0
    if prior and prior.get("holding") is not None:
        holding = float(prior["holding"])
    else:
        holding = equity if (prior and prior.get("held")) else 0.0
    booked = (float(prior["target"]) if prior and prior.get("target") is not None
              else (1.0 if holding > 0 else 0.0))
    last = prior["last_date"] if prior else None
    stop, scale_break = _scale_break(dates, closes, max(start_after, last or ""))  # F320 / CL-1397
    pending = prior.get("pending") if prior else None
    if isinstance(pending, str):
        pending = {"enter": 1.0, "exit": 0.0}.get(pending)
    carried = pending
    expired: Optional[dict] = None

    trades, rets = [], []
    for i, d in enumerate(dates):
        if stop is not None and i >= stop:
            break                                  # F320 / CL-1397: held, named below
        if d <= start_after:
            continue
        if last is not None and d <= last:
            continue
        if carried is not None:
            prev_in_series = dates[i - 1] if i > 0 else None
            if _carried_is_stale(last, closes, prev_in_series):
                expired = {
                    "pending": carried, "decided_after": last,
                    "would_execute_on": d,
                    "previous_bar_in_series": prev_in_series,
                    "last_in_series": last in closes,
                    "reason": ("a decision one bar old is a decision; this one "
                               "is older. The bar after the decision is "
                               f"{prev_in_series!r} and the bar being processed "
                               f"is {d!r}, so the order is stale and is DROPPED "
                               "rather than filled at whatever price arrived "
                               "next")}
                pending = None
            carried = None
        px = closes[d]
        prev_px = closes.get(dates[i - 1], px) if i > 0 else px
        # 1) mark the units held into today's close
        if holding > 0 and i > 0:
            cash = equity - holding
            holding *= px / prev_px
            equity = cash + holding
        # 2) execute yesterday's target at TODAY's close, worsened
        if pending is not None:
            _c, _cost, _ex, _vf = _charge(side_rate, cost_side, d, px, None)
            equity, holding, side, _value, qty = rebalance(
                equity, holding, float(pending), _c,
                unpriced=_cost is not None and _cost["status"] == "UNPRICED")
            if side is not None:
                buy = side == "buy"
                if _cost is not None:
                    _cost["side"] = side
                fill = px * (1.0 + _c) if buy else px * (1.0 - _c)
                write_trade(
                    telemetry_path, strategy_id=strategy_id, scored_series=series_tag, decided_on=d,
                    stage="T1", decision_price=prev_px,
                    order_route="paper-pessimistic-averaged-v1",
                    side=side,  # F289 / CL-1234: the order's side, so the raw delay can be signed
                    fills=[{"px": fill, "qty": qty, "date": d}],
                    shortfall={
                        "delay": (px / prev_px - 1) * 1e4,
                        "explicit": _ex,
                        "implicit": {"not_applicable":
                                     "paper: no impact simulated; the "
                                     "pessimistic charge stands in"},
                        "opportunity": {"not_applicable":
                                        "no depth book on this class yet "
                                        "(declared seam); the whole order "
                                        "fills at the worsened price"}},
                    execution_delay_bars=1.0,
                    regime_at_decision="unlabelled-T1",
                    regime_realised="unlabelled-T1",
                    venue_fees_bps=_vf, cost=_cost,
                    decision_bar=dates[i - 1] if i > 0 else None)
                trades.append({"date": d, "side": side, "fill": fill,
                               "qty": qty})
            booked = float(pending)
        pending = None
        # 3) today's decision, for TOMORROW's execution
        tgt = targets.get(d)
        if tgt is not None and tgt != booked:
            pending = float(tgt)
        rets.append({"date": d, "equity": equity})
        last = d

    snapshot = {"strategy_id": strategy_id, "held": holding > 0,
                "hold_px": None, "equity": equity,
                "last_date": last, "pending": pending,
                "trades_this_step": len(trades),
                "bars_this_step": len(rets),
                "bar_equity": [[p["date"], p["equity"]] for p in rets],
                "position": (holding / equity) if equity > 0 else 0.0,
                "holding": holding, "target": booked,
                "object": "station"}
    if expired is not None:
        snapshot["pending_expired"] = expired
    if scale_break is not None:                     # F320 / CL-1397
        snapshot["scale_break"] = scale_break
    if delay is not None:
        snapshot["fill_rule"] = delay.record()     # CL-523: a sub-day step is marked
    if series_tag is not None:      # F57 / CL-813: the leg's scoring series
        snapshot[_seam.TAG] = series_tag
    snapshot.update(step_reading(prior, step_record))   # F16 / CL-1116
    if not repeats_last(prior, snapshot, STATE_SHAPE):  # R-CL521-1 (viii), per-bar writes
        _append(state_path, snapshot)
    return {**snapshot, "trades": trades, "equity_points": rets}


def _step_averaged_delayed(state_path, telemetry_path, *, strategy_id: str,
                           family: str, params: Mapping, series: Sequence,
                           cost_side: float, start_after: str,
                           delay: FillDelay,
                           side_rate: Optional[SideRateFn] = None,
                           series_tag: Optional[str] = None,
                           step_record: Optional[Mapping] = None) -> dict:
    """`step_paper_averaged` for a SUB-DAY step with a delay (F16 / CL-523):
    the same queue and timing rule as `_step_paper_delayed`, on targets. A
    new target is compared with the target the queue will leave; at its due
    bar each order trades the book to its target (`averaged_position.
    rebalance`). Where the delay is shorter than the bar this is exactly
    `step_paper_averaged`."""
    from adaptive_apex.testing.averaged_position import position_path, rebalance
    targets = position_path(family, params, series)
    dates = [d for d, _ in series]
    closes = dict(series)
    prior = _read_state(state_path, strategy_id, series_tag, telemetry_path)
    equity = float(prior["equity"]) if prior else 1.0
    if prior and prior.get("holding") is not None:
        holding = float(prior["holding"])
    else:
        holding = equity if (prior and prior.get("held")) else 0.0
    booked = (float(prior["target"]) if prior and prior.get("target") is not None
              else (1.0 if holding > 0 else 0.0))
    last = prior["last_date"] if prior else None
    stop, scale_break = _scale_break(dates, closes, max(start_after, last or ""))  # F320 / CL-1397
    orders = _load_orders(prior, "target", last, closes, delay)
    carried = bool(orders)
    lost = _conversion_lost(prior, last, closes, delay)     # CL-534's leftover
    expired: Optional[dict] = None
    unfillable: List[dict] = []

    trades, rets = [], []
    for i, d in enumerate(dates):
        if stop is not None and i >= stop:
            break                                  # F320 / CL-1397: held, named below
        if d <= start_after:
            continue
        if last is not None and d <= last:
            continue
        if lost is not None:
            expired = dict(lost, would_execute_on=d,
                           previous_bar_in_series=dates[i - 1] if i > 0 else None)
            lost = None
        if carried:
            stale = _stale_queue(orders, last, closes, dates, i, d)
            if stale is not None:
                expired, orders = stale, []
            carried = False
        px = closes[d]
        tc = _close_of(delay, d)
        prev_px = closes.get(dates[i - 1], px) if i > 0 else px
        # 1) mark the units held into this bar's close
        if holding > 0 and i > 0:
            cash = equity - holding
            holding *= px / prev_px
            equity = cash + holding
        # 2) every order whose due instant this bar's close has reached
        while orders and _from_iso(orders[0]["due_at"]) <= tc:
            o = orders.pop(0)
            _c, _cost, _ex, _vf = _charge(side_rate, cost_side, d, px, None)
            equity, holding, side, _value, qty = rebalance(
                equity, holding, float(o["target"]), _c,
                unpriced=_cost is not None and _cost["status"] == "UNPRICED")
            if side is not None:
                buy = side == "buy"
                if _cost is not None:
                    _cost["side"] = side
                fill = px * (1.0 + _c) if buy else px * (1.0 - _c)
                dpx = float(o["decision_price"]) or px
                write_trade(
                    telemetry_path, strategy_id=strategy_id, scored_series=series_tag, decided_on=d,
                    stage="T1", decision_price=dpx,
                    order_route="paper-pessimistic-averaged-v1",
                    side=side,  # F289 / CL-1234: the order's side, so the raw delay can be signed
                    fills=[{"px": fill, "qty": qty, "date": d}],
                    shortfall={
                        "delay": (px / dpx - 1) * 1e4,
                        "explicit": _ex,
                        "implicit": {"not_applicable":
                                     "paper: no impact simulated; the "
                                     "pessimistic charge stands in"},
                        "opportunity": {"not_applicable":
                                        "no depth book on this class yet "
                                        "(declared seam); the whole order "
                                        "fills at the worsened price"}},
                    execution_delay_bars=_bars_between(dates, o["decision_bar"], d),
                    regime_at_decision="unlabelled-T1",
                    regime_realised="unlabelled-T1",
                    venue_fees_bps=_vf, cost=_cost,
                    decision_bar=o["decision_bar"],
                    fill_timing=_timing(o, d, delay, dates, closes))
                trades.append({"date": d, "side": side, "fill": fill,
                               "qty": qty})
            booked = float(o["target"])
        # 3) this bar's target, against the target the queue will leave
        intended = float(orders[-1]["target"]) if orders else booked
        tgt = targets.get(d)
        if tgt is not None and tgt != intended:
            _decide("target", float(tgt), float(tgt) > intended, d, px, delay,
                    orders, unfillable)
        rets.append({"date": d, "equity": equity})
        last = d

    snapshot = {"strategy_id": strategy_id, "held": holding > 0,
                "hold_px": None, "equity": equity,
                "last_date": last, "pending": None,
                "pending_orders": orders, "unfillable": unfillable,
                "trades_this_step": len(trades),
                "bars_this_step": len(rets),
                "bar_equity": [[p["date"], p["equity"]] for p in rets],
                "position": (holding / equity) if equity > 0 else 0.0,
                "holding": holding, "target": booked,
                "object": "station", "fill_rule": delay.record()}
    if expired is not None:
        snapshot["pending_expired"] = expired
    if scale_break is not None:                     # F320 / CL-1397
        snapshot["scale_break"] = scale_break
    if series_tag is not None:      # F57 / CL-813: the leg's scoring series
        snapshot[_seam.TAG] = series_tag
    snapshot.update(step_reading(prior, step_record))   # F16 / CL-1116
    if not repeats_last(prior, snapshot, STATE_SHAPE):  # R-CL521-1 (viii), per-bar writes
        _append(state_path, snapshot)
    return {**snapshot, "trades": trades, "equity_points": rets}


def paper_running_score(equity_points: Sequence[Mapping]) -> Optional[float]:
    """FORWARD ONLY (F25's header): annualised Sharpe of the paper
    equity curve, weighted by T-R8's provisional 0.5. None below 20
    points — a score on a handful of bars is noise wearing a number
    (floor chosen a priori; MinTRL governs anything that gates).

    [Dated note, 2026-10-07, `L12 CR-FORWARD-EXPOSURE` (fault CL-08): this
    function is correct only when each point is a BAR, and annualises by
    252 whatever the instrument's calendar. `scripts/t1_paper_run.py` fed it
    EVERY state row — a snapshot per loop cycle, ~46 a data day — so the
    floor was met by repeats and the Sharpe was taken over the zeros
    between copies. The runner now scores through `running_score_record`
    below. This function is kept as written, for the break scripts that pin
    its arithmetic; it is no longer the path a published score takes.]"""
    import math
    if len(equity_points) < 20:
        return None
    eq = [p["equity"] for p in equity_points]
    rets = [eq[i] / eq[i - 1] - 1 for i in range(1, len(eq))]
    m = sum(rets) / len(rets)
    var = sum((x - m) ** 2 for x in rets) / (len(rets) - 1)
    if var <= 0:
        return None
    return PAPER_WEIGHT * (m / math.sqrt(var)) * math.sqrt(252)


def running_score_record(state_rows: Sequence[Mapping], strategy_id: str
                         ) -> dict:
    """The published forward score, computed over one point per BAR.

    `L12 CR-FORWARD-EXPOSURE` (2026-10-07, fault CL-08). Reduces the state
    store to one equity point per bar date per leg (legs equal-weighted
    AFTER that, R-CL-26), then scores with T-R8's weight, the existing
    20-point floor counted in bars, the series' own calendar for the
    annualisation, and Lo's standard error beside the number — see
    `forward_exposure.score_from_path`. Returns the record; `score` is
    None when the scorer refuses, and `reason` says why."""
    from adaptive_apex.testing.forward_exposure import (
        bar_path, score_from_path)
    return score_from_path(bar_path(state_rows, strategy_id),
                           weight=PAPER_WEIGHT)


#: Why `paper_running_score` refuses — the same words its own docstring uses.
SCORE_REFUSAL_REASON = ("T1: paper_running_score refused — fewer than 20 "
                        "equity points or zero variance; a score on a "
                        "handful of bars is noise wearing a number")


def running_score_field(score, reason: Optional[str] = None):
    """The store's form of the scorer's answer: the number, or the declared
    absence. ONE place, so `t1_paper_run` cannot reach for 0.0 again
    (item 13A, addendum 304) and so the reason travels with the row.
    `reason` (L12, 2026-10-07): the bar-based scorer's own words for WHY it
    refused, prefixed "T1: "; without it the fixed reason stands."""
    if score is None:
        return {"not_applicable": (f"T1: {reason}" if reason
                                   else SCORE_REFUSAL_REASON)}
    return float(score)
