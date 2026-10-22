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
"""

from __future__ import annotations

import json
import pathlib
from typing import Mapping, Optional, Sequence

from adaptive_apex.testing.t0_parity import _rule_signals
from adaptive_apex.testing.telemetry_store import write_trade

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


def _read_state(path, strategy_id) -> Optional[dict]:
    p = pathlib.Path(path)
    latest = None
    if p.exists():
        for line in p.read_text(encoding="utf-8").splitlines():
            if line.strip():
                row = json.loads(line)
                if row["strategy_id"] == strategy_id:
                    latest = row      # append-only; last snapshot wins
    return latest


def _append(path, row) -> None:
    from adaptive_apex.governance.live_root import stamp_row
    row = stamp_row(row)  # CL-244, addendum 717 ruling 1: every record row carries the release id (ruling 3: on the window's own rows)
    p = pathlib.Path(path)
    p.parent.mkdir(parents=True, exist_ok=True)
    with p.open("a", encoding="utf-8") as fh:
        fh.write(json.dumps(row, ensure_ascii=False) + "\n")


def _carried_is_stale(last, closes, prev_in_series) -> bool:
    """`G14 CP-PENDING-EXPIRY`'s test for a decision CARRIED IN from a previous
    call: stale unless the bar about to be processed is the immediately next
    bar of the series. Extracted unchanged (F102, 2026-10-22) so the 0/1 and
    the averaged engine apply one rule; what it can and cannot catch is
    stated at its call site in `step_paper`."""
    return last is None or last not in closes or prev_in_series != last


def step_paper(state_path, telemetry_path, *, strategy_id: str,
               family: str, instrument: str, params: Mapping,
               series: Sequence, cost_side: float,
               start_after: str) -> dict:
    """Advance one strategy's paper life over any new bars.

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
    signals = _rule_signals(family, params, series)
    dates = [d for d, _ in series]
    closes = dict(series)
    prior = _read_state(state_path, strategy_id)
    held = bool(prior["held"]) if prior else False
    equity = float(prior["equity"]) if prior else 1.0
    hold_px = prior.get("hold_px") if prior else None
    last = prior["last_date"] if prior else None
    pending: Optional[str] = prior.get("pending") if prior else None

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
            fill = px * (1.0 + cost_side)          # buy ABOVE the close
            decision_d = dates[i - 1] if i > 0 else d
            write_trade(
                telemetry_path, strategy_id=strategy_id, decided_on=d,
                stage="T1", decision_price=closes.get(decision_d, px),
                order_route="paper-pessimistic-v1",
                fills=[{"px": fill, "qty": 1.0, "date": d}],
                shortfall={
                    "delay": (px / closes.get(decision_d, px) - 1) * 1e4,
                    "explicit": cost_side * 1e4,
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
                venue_fees_bps=cost_side * 1e4)
            held, hold_px = True, fill
            equity *= px / fill                    # the entry charge
            trades.append({"date": d, "side": "buy", "fill": fill})
        elif pending == "exit" and held:
            fill = px * (1.0 - cost_side)          # sell BELOW the close
            prev_px = closes.get(dates[i - 1], px) if i > 0 else px
            equity *= fill / prev_px               # exit day at the fill
            write_trade(
                telemetry_path, strategy_id=strategy_id, decided_on=d,
                stage="T1", decision_price=prev_px,
                order_route="paper-pessimistic-v1",
                fills=[{"px": fill, "qty": 1.0, "date": d}],
                shortfall={
                    "delay": (px / prev_px - 1) * 1e4,
                    "explicit": cost_side * 1e4,
                    "implicit": {"not_applicable":
                                 "paper: no impact simulated"},
                    "opportunity": {"not_applicable":
                                    "no depth book (declared seam)"}},
                execution_delay_bars=1.0,
                regime_at_decision="unlabelled-T1",
                regime_realised="unlabelled-T1",
                venue_fees_bps=cost_side * 1e4)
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
    _append(state_path, snapshot)
    return {**snapshot, "trades": trades, "equity_points": rets}


def step_paper_averaged(state_path, telemetry_path, *, strategy_id: str,
                        family: str, instrument: str, params: Mapping,
                        series: Sequence, cost_side: float,
                        start_after: str) -> dict:
    """Advance one strategy's paper life when its position is FRACTIONAL.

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
    targets = position_path(family, params, series)
    dates = [d for d, _ in series]
    closes = dict(series)
    prior = _read_state(state_path, strategy_id)
    equity = float(prior["equity"]) if prior else 1.0
    if prior and prior.get("holding") is not None:
        holding = float(prior["holding"])
    else:
        holding = equity if (prior and prior.get("held")) else 0.0
    booked = (float(prior["target"]) if prior and prior.get("target") is not None
              else (1.0 if holding > 0 else 0.0))
    last = prior["last_date"] if prior else None
    pending = prior.get("pending") if prior else None
    if isinstance(pending, str):
        pending = {"enter": 1.0, "exit": 0.0}.get(pending)
    carried = pending
    expired: Optional[dict] = None

    trades, rets = [], []
    for i, d in enumerate(dates):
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
            equity, holding, side, _value, qty = rebalance(
                equity, holding, float(pending), cost_side)
            if side is not None:
                buy = side == "buy"
                fill = px * (1.0 + cost_side) if buy else px * (1.0 - cost_side)
                write_trade(
                    telemetry_path, strategy_id=strategy_id, decided_on=d,
                    stage="T1", decision_price=prev_px,
                    order_route="paper-pessimistic-averaged-v1",
                    fills=[{"px": fill, "qty": qty, "date": d}],
                    shortfall={
                        "delay": (px / prev_px - 1) * 1e4,
                        "explicit": cost_side * 1e4,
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
                    venue_fees_bps=cost_side * 1e4)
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
