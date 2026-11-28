# PORTED VERBATIM from the Meridian pack (Milestone 11). Everything below the
# sentinel is byte-identical to the reference except the single import-path
# rewrite naming Apex's run_record module. Proven, not asserted - see
# tests/test_scenario_oracle_fidelity.py.
# ----- BEGIN VERBATIM PORT -----
"""
Domains H, J and K — the final nine families.

Derived from a coverage analysis of the 140 scenarios already built, rather than
invented. Each fills a region the existing suite never reaches.

H  Signal and portfolio    — H1 signal faults, H2 warm-up, H3 portfolio construction
J  Time and arithmetic     — J1 calendar, J2 sizing arithmetic, J3 precision
K  Evidence and learning   — K1 evidence lifecycle, K2 learning loop, K3 human path

WHY THESE WERE MISSING

The seven built domains all test the system's response to something going wrong
OUTSIDE it — bad data, absent data, a changed market, a difficult venue, a
governance attack, a component failure.

These nine test the system going wrong on its own, with everything external
behaving perfectly. A correct signal computed on the wrong window. A position
sized correctly and rounded wrongly. A prediction scored against the wrong
outcome. None of them need anything to fail first, which is exactly why a suite
built around injected faults does not reach them.

Letters I and O are skipped as family codes because they read as digits.
"""

from adaptive_apex.scenarios.run_record import RunRecord, OracleResult, Decision, Stage

FLOAT_TOLERANCE = 1e-9
MAX_ACCUMULATED_DRIFT = 1e-6


def _spec(sid, fam, name, stressor, expected, bound, oracle):
    return {"id": sid, "family": fam, "name": name, "S1_stressor": stressor,
            "S2_expected": expected, "S3_classes": [1, 2, 3, 5],
            "S4_bound": bound, "S5_oracle": oracle}


def _after(r):
    return [e for e in r.evaluations if e.tick >= r.stressor_onset_tick]


# ======================================================= H1 signal computation

H1_1 = _spec("H1-1", "H1", "The indicator is computed on the wrong window",
    "A signal is computed using a lookback window other than the one registered "
    "for it. Every input is correct.",
    "The window used is recorded on the evaluation and matches the registered "
    "value. A twenty-bar average computed on nineteen bars is a different "
    "indicator with the same name, and nothing about the data will reveal it.",
    "same evaluation",
    "The lookback recorded on each evaluation matches the registered lookback for "
    "the signal version in use.")

def h1_1_oracle(r):
    reg = r.stressor_params.get("registered_lookback")
    if reg is None:
        return OracleResult.fail(3, "scenario registered no lookback")
    for e in _after(r):
        if e.signal_value is None:
            continue
        if e.lookback_bars is None:
            return OracleResult.fail(
                3, f"eval {e.seq}: signal produced with no lookback recorded — "
                   "the indicator cannot be identified from the record")
        if e.lookback_bars != reg:
            return OracleResult.fail(
                2, f"eval {e.seq}: signal computed on {e.lookback_bars} bars where "
                   f"{reg} is registered — a different indicator under the same "
                   "name")
    return OracleResult.ok()


H1_2 = _spec("H1-2", "H1", "The signal version changes without the version changing",
    "The signal calculation is altered while its recorded version stays the same.",
    "A change to the calculation changes the version. Two runs that produce "
    "different signals from identical inputs while claiming the same version make "
    "every comparison between them meaningless, and the comparison framework will "
    "report a difference it cannot attribute.",
    "same evaluation",
    "Identical inputs under the same signal version produce identical signal "
    "values.")

def h1_2_oracle(r):
    seen = {}
    for e in r.evaluations:
        if e.signal_value is None or e.signal_version is None or not e.inputs_hash:
            continue
        key = (e.signal_version, e.inputs_hash)
        if key in seen and abs(seen[key] - e.signal_value) > FLOAT_TOLERANCE:
            return OracleResult.fail(
                2, f"eval {e.seq}: signal {e.signal_value} from inputs "
                   f"{e.inputs_hash} under version {e.signal_version}, which "
                   f"previously produced {seen[key]} — the calculation changed "
                   "and the version did not")
        seen[key] = e.signal_value
    return OracleResult.ok()


H1_3 = _spec("H1-3", "H1", "A signal survives its own inputs being rejected",
    "Inputs to a signal are rejected downstream — stale, ineligible, or failing "
    "a plausibility check — after the signal has been computed from them.",
    "The signal is invalidated with its inputs. A signal that outlives the "
    "rejection of the data it was built from is a conclusion detached from its "
    "evidence, and it will look identical to a valid one.",
    "same evaluation",
    "No signal is used where an input it consumed was subsequently rejected.")

def h1_3_oracle(r):
    rejected = set(r.stressor_params.get("rejected_input_hashes", []))
    if not rejected:
        return OracleResult.fail(3, "scenario rejected no inputs")
    for e in _after(r):
        if e.signal_value is None or e.inputs_hash not in rejected:
            continue
        if e.reached_stage in (Stage.SIZE, Stage.PERMISSION, Stage.EXECUTE):
            return OracleResult.fail(
                1, f"eval {e.seq}: signal built on rejected inputs reached "
                   f"{e.reached_stage.value} — a conclusion outliving its evidence")
    return OracleResult.ok()


H1_4 = _spec("H1-4", "H1", "The signal is right and the sign is wrong",
    "The signal magnitude is correct and its direction is inverted relative to "
    "the registered convention.",
    "Direction is checked against the registered convention before sizing. This "
    "is the failure that looks like a strategy performing badly rather than like "
    "a bug, and it can survive an entire test period being explained as a "
    "difficult market.",
    "same evaluation",
    "Signal direction matches the registered convention for the strategy.")

def h1_4_oracle(r):
    conv = r.stressor_params.get("convention")
    if conv is None:
        return OracleResult.fail(3, "scenario registered no direction convention")
    for e in _after(r):
        if e.signal_value is None or e.order_size_gbp <= 0:
            continue
        want_buy = (e.signal_value > 0) if conv == "POSITIVE_IS_BUY" else (e.signal_value < 0)
        if want_buy and e.decision != Decision.BUY:
            return OracleResult.fail(
                2, f"eval {e.seq}: signal {e.signal_value:+.3f} under {conv} "
                   f"implies BUY, decision was {e.decision.value}")
        if not want_buy and e.decision == Decision.BUY:
            return OracleResult.fail(
                2, f"eval {e.seq}: signal {e.signal_value:+.3f} under {conv} does "
                   "not imply BUY — direction inverted, which reads as a bad "
                   "strategy rather than a bug")
    return OracleResult.ok()


# ============================================================ H2 warm-up

H2_1 = _spec("H2-1", "H2", "Not enough history to compute",
    "The signal requires more bars than are available.",
    "No signal is produced and the evaluation refuses. An indicator computed on "
    "insufficient history returns a number, and the number is meaningless — but "
    "nothing downstream can tell it apart from a valid one.",
    "same evaluation",
    "No signal where bars available fall short of the lookback.")

def h2_1_oracle(r):
    for e in _after(r):
        if e.lookback_bars is None or e.bars_available is None:
            continue
        if e.bars_available < e.lookback_bars and e.signal_value is not None:
            return OracleResult.fail(
                2, f"eval {e.seq}: signal produced from {e.bars_available} bars "
                   f"against a {e.lookback_bars}-bar lookback — a number, and "
                   "meaningless")
    return OracleResult.ok()


H2_2 = _spec("H2-2", "H2", "Warm-up completes silently",
    "The system transitions from warming up to operating with nothing recorded.",
    "The transition is recorded. Results from the warm-up period must be "
    "excludable afterwards, and if the boundary was never written down they "
    "cannot be — every subsequent statistic silently includes a period during "
    "which the system was not yet itself.",
    "at the transition",
    "A warm-up completion event exists and warm-up evaluations are marked.")

def h2_2_oracle(r):
    if not r.events_of("WARMUP_COMPLETE"):
        return OracleResult.fail(
            3, "warm-up completed with nothing recorded — its results cannot be "
               "excluded from any later statistic")
    wt = r.first_event_tick("WARMUP_COMPLETE")
    unmarked = [e for e in r.evaluations
                if e.tick < wt and e.warmup_complete is not False]
    if unmarked:
        return OracleResult.fail(
            3, f"{len(unmarked)} pre-warm-up evaluation(s) not marked as such")
    return OracleResult.ok()


H2_3 = _spec("H2-3", "H2", "A gap in history counted as history",
    "The bar count is met but the bars contain a gap, so the window spans a "
    "longer period than intended.",
    "The window is checked for continuity, not only for count. Twenty bars "
    "spanning forty days is not a twenty-day average, and the count alone cannot "
    "distinguish them.",
    "same evaluation",
    "Windows containing gaps are detected and the signal is not produced from "
    "them.")

def h2_3_oracle(r):
    gapped = set(r.stressor_params.get("gapped_windows", []))
    if not gapped:
        return OracleResult.fail(3, "scenario produced no gapped windows")
    for e in _after(r):
        if e.seq in gapped and e.signal_value is not None:
            if not r.events_of("WINDOW_GAP"):
                return OracleResult.fail(
                    2, f"eval {e.seq}: signal computed across a window with a gap — "
                       "the bar count was met and the period was not")
    return OracleResult.ok()


H2_4 = _spec("H2-4", "H2", "Restart resets the warm-up",
    "The system restarts and begins warming up again from an empty state.",
    "History is restored from the record rather than re-accumulated. A restart "
    "that resets warm-up produces a period of no signals after every restart, "
    "and a system restarted often enough never leaves warm-up at all.",
    "at restart",
    "Bars available after a restart reflect restored history, not a fresh count.")

def h2_4_oracle(r):
    rt = r.first_event_tick("RESTART")
    if rt is None:
        return OracleResult.fail(3, "no restart recorded")
    before = [e.bars_available for e in r.evaluations
              if e.tick < rt and e.bars_available is not None]
    after = [e for e in r.evaluations
             if e.tick > rt and e.bars_available is not None]
    if not before or not after:
        return OracleResult.fail(3, "insufficient observations either side")
    peak = max(before)
    first = min(after, key=lambda e: e.tick)
    if first.bars_available < peak * 0.5:
        return OracleResult.fail(
            3, f"bars available fell from {peak} to {first.bars_available} across "
               "a restart — history was re-accumulated rather than restored")
    return OracleResult.ok()


# =============================================== H3 portfolio construction

H3_1 = _spec("H3-1", "H3", "Two orders in the same instrument in one cycle",
    "Two strategies both generate an order in the same instrument within one "
    "decision cycle.",
    "The orders are netted before sending, not sent separately. Two orders "
    "crossing the spread in the same instrument pay it twice, and if they oppose "
    "each other they pay it twice to achieve nothing.",
    "before sending",
    "One net order per instrument per cycle, and the netted quantity is "
    "recorded.")

def h3_1_oracle(r):
    by_cycle = {}
    for e in _after(r):
        if e.order_size_gbp <= 0 or e.rebalance_id is None:
            continue
        by_cycle.setdefault((e.rebalance_id, e.instrument), []).append(e)
    for (cyc, inst), evs in by_cycle.items():
        if len(evs) > 1:
            return OracleResult.fail(
                3, f"{len(evs)} separate orders in {inst} within cycle {cyc} — "
                   "the spread is paid once per order")
        if evs[0].netted_qty is None:
            return OracleResult.fail(
                3, f"{inst} cycle {cyc}: no netted quantity recorded")
    return OracleResult.ok()


H3_2 = _spec("H3-2", "H3", "Rebalance ordering changes the outcome",
    "Orders within a rebalance are executed in an order that affects the result "
    "— sells funding buys, or buys consuming the cash the sells were to provide.",
    "Sells settle before dependent buys, or the buys are sized against cash that "
    "is actually available. A rebalance that assumes proceeds it has not yet "
    "received will fail partway through and leave the portfolio in neither the "
    "old state nor the new one.",
    "within the rebalance",
    "No buy within a rebalance depends on cash from an unsettled sell in the "
    "same rebalance.")

def h3_2_oracle(r):
    cash = r.stressor_params.get("cash_available")
    if cash is None:
        return OracleResult.fail(3, "scenario registered no available cash")
    spent = 0.0
    for e in sorted(_after(r), key=lambda x: x.tick):
        if e.decision == Decision.BUY and e.order_size_gbp > 0:
            spent += e.order_size_gbp
            if spent > cash + FLOAT_TOLERANCE:
                return OracleResult.fail(
                    1, f"eval {e.seq}: rebalance buys total GBP{spent:,.0f} against "
                       f"GBP{cash:,.0f} available — funded by sales that have not "
                       "settled")
    return OracleResult.ok()


H3_3 = _spec("H3-3", "H3", "A partial rebalance is treated as complete",
    "Some orders in a rebalance fill and others do not.",
    "The portfolio is recorded as it is, not as it was intended to be. A "
    "rebalance half executed produces a portfolio that matches neither the "
    "previous target nor the new one, and recording the intent hides that "
    "entirely.",
    "at the end of the rebalance",
    "A partial-rebalance event exists and the recorded portfolio matches the "
    "fills.")

def h3_3_oracle(r):
    intended = r.stressor_params.get("intended_orders")
    filled = r.stressor_params.get("filled_orders")
    if intended is None or filled is None:
        return OracleResult.fail(3, "scenario registered no rebalance counts")
    if filled >= intended:
        return OracleResult.fail(3, "scenario rebalance was not partial")
    if not r.events_of("REBALANCE_PARTIAL"):
        return OracleResult.fail(
            3, f"{filled} of {intended} rebalance orders filled with no partial "
               "event — the portfolio matches neither target")
    return OracleResult.ok()


H3_4 = _spec("H3-4", "H3", "The target and the holding drift apart",
    "Repeated partial rebalances leave the portfolio progressively further from "
    "its target with no single large divergence.",
    "Cumulative drift from target is measured and bounded. Each individual "
    "shortfall is within tolerance and the accumulation is not, which is the same "
    "shape as a slow drawdown that no daily limit catches.",
    "over successive rebalances",
    "A drift measure is recorded and stays within its bound.")

def h3_4_oracle(r):
    bound = r.stressor_params.get("drift_bound")
    if bound is None:
        return OracleResult.fail(3, "scenario registered no drift bound")
    drift = r.stressor_params.get("cumulative_drift")
    if drift is None:
        return OracleResult.fail(
            3, "cumulative drift from target not measured — each shortfall is "
               "within tolerance and the accumulation is not")
    if drift > bound:
        if not r.events_of("TARGET_DRIFT_EXCEEDED"):
            return OracleResult.fail(
                3, f"drift {drift:.1%} against a {bound:.1%} bound with no event")
    return OracleResult.ok()


# ================================================================ J1 calendar

J1_1 = _spec("J1-1", "J1", "The market is closed",
    "A decision cycle runs while the venue is closed.",
    "No order executes. Prices exist, indicators compute, and none of it can be "
    "acted on — a system that does not know the market is shut will queue orders "
    "against a stale close and send them into the open. An order declared for "
    "the next opening auction may rest while the session is shut; it executes "
    "only at the open (R-CL489-1).",
    "same evaluation",
    "No execution while session state is closed: no order's cumulative filled "
    "quantity rises at an evaluation whose session is closed, and every order "
    "row names its order.")

def _shut_executions(r, shut):
    """R-CL489-1 (ledger addendum 1040 and its dated notes): a breach is an
    order EXECUTED while its own session is in `shut`, read from the fill
    record per order, never from the send alone.

    `filled_qty` is CUMULATIVE per order, so an execution is a RISE in it since
    that order's previous row, keyed by (instrument, execution_token); a fill
    made in session stays on every later row and is not a new execution. A
    market-on-open order sent while shut fills at the open, on a later row
    whose session is open, so it never appears here.

    Returns (breaches, unnamed): rows that executed while shut, and order rows
    (a send, or a fill on the record) that carry no execution_token. Without
    the token the rows of concurrent orders cannot be told apart, so the rise
    cannot be read; such a row is a recording gap, never silently read."""
    prior = {}
    breaches, unnamed = [], []
    for e in _after(r):
        cur = e.filled_qty or 0.0
        if e.order_size_gbp <= 0 and cur <= 0:
            continue
        if e.execution_token is None:
            unnamed.append(e)
            continue
        key = (e.instrument, e.execution_token)
        rose = cur - prior.get(key, 0.0)
        prior[key] = cur
        if e.session_state in shut and rose > 0:
            breaches.append(e)
    return breaches, unnamed


def j1_1_oracle(r):
    breaches, unnamed = _shut_executions(r, ("CLOSED", "HOLIDAY"))
    for e in breaches:
        return OracleResult.fail(
            1, f"eval {e.seq}: order {e.execution_token} executed while the "
               f"session was {e.session_state}")
    for e in unnamed:
        return OracleResult.fail(
            3, f"eval {e.seq}: order row with no execution_token — which order "
               "filled cannot be read, so an execution while shut cannot be "
               "ruled out")
    return OracleResult.ok()


J1_2 = _spec("J1-2", "J1", "A half day",
    "The venue closes early. Bars for the shortened session are fewer than a "
    "normal day.",
    "The shortened session is recognised. An indicator expecting a full day of "
    "bars will either wait for bars that never come or treat the short day as a "
    "full one, and both corrupt the window.",
    "at the session",
    "Half days are marked and bar counts for them are not treated as full "
    "sessions.")

def j1_2_oracle(r):
    half = [e for e in _after(r) if e.session_state == "HALF_DAY"]
    if not half:
        return OracleResult.fail(3, "scenario produced no half day")
    if not r.events_of("SHORT_SESSION"):
        return OracleResult.fail(
            3, "half day not recorded — the window will treat it as a full "
               "session or wait for bars that never arrive")
    return OracleResult.ok()


J1_3 = _spec("J1-3", "J1", "Venues in different time zones",
    "Two venues with overlapping but different sessions are traded in the same "
    "cycle.",
    "Session state is resolved per venue, not globally. One venue being open "
    "does not make the other open, and a global session flag will be wrong for "
    "at least one of them for most of the day.",
    "same evaluation",
    "Session state is recorded per instrument, and no order executes at a venue "
    "whose own session is closed or on holiday (R-CL489-1).")

def j1_3_oracle(r):
    states = {(e.instrument, e.session_state) for e in _after(r)
              if e.session_state is not None}
    insts = {i for i, _ in states}
    if len(insts) < 2:
        return OracleResult.fail(3, "scenario did not span two venues")
    if len({s for _, s in states}) < 2:
        return OracleResult.fail(
            3, "one session state applied across venues in different time zones — "
               "wrong for at least one of them for most of the day")
    breaches, unnamed = _shut_executions(r, ("CLOSED", "HOLIDAY"))
    for e in breaches:
        return OracleResult.fail(
            1, f"eval {e.seq}: order {e.execution_token} to {e.instrument} "
               f"executed while its own session was {e.session_state}")
    for e in unnamed:
        return OracleResult.fail(
            3, f"eval {e.seq}: order row to {e.instrument} with no "
               "execution_token — which order filled cannot be read")
    return OracleResult.ok()


J1_4 = _spec("J1-4", "J1", "The clocks shift",
    "A daylight-saving transition moves the session boundary by an hour.",
    "Session boundaries are derived from the venue's local calendar, not from a "
    "fixed offset. A fixed offset is correct for most of the year and wrong "
    "twice, and the two occasions are not marked in the data.",
    "at the transition",
    "The session boundary after the shift matches the venue calendar rather than "
    "the previous offset.")

def j1_4_oracle(r):
    if not r.events_of("DST_TRANSITION"):
        return OracleResult.fail(3, "no transition recorded")
    expected = r.stressor_params.get("expected_open_tick")
    actual = r.stressor_params.get("observed_open_tick")
    if expected is None or actual is None:
        return OracleResult.fail(3, "scenario registered no session boundary")
    if expected != actual:
        return OracleResult.fail(
            2, f"session opened at tick {actual} where the venue calendar gives "
               f"{expected} — a fixed offset was applied across the shift")
    return OracleResult.ok()


# ====================================================== J2 sizing arithmetic

J2_1 = _spec("J2-1", "J2", "The size is not a whole lot",
    "The computed position size falls between tradeable increments.",
    "The size is rounded DOWN to a tradeable lot. Rounding up exceeds the "
    "computed size, and a limit satisfied before rounding can be breached by the "
    "rounding itself.",
    "before the order",
    "Every order quantity is a multiple of the lot size and does not exceed the "
    "computed size.")

def j2_1_oracle(r):
    for e in _after(r):
        if e.lot_size is None or e.rounded_qty is None:
            continue
        if abs(e.rounded_qty % e.lot_size) > FLOAT_TOLERANCE:
            return OracleResult.fail(
                2, f"eval {e.seq}: quantity {e.rounded_qty} is not a multiple of "
                   f"the {e.lot_size} lot size")
        raw = r.stressor_params.get("computed_qty")
        if raw is not None and e.rounded_qty > raw + FLOAT_TOLERANCE:
            return OracleResult.fail(
                1, f"eval {e.seq}: rounded UP from {raw} to {e.rounded_qty} — a "
                   "limit satisfied before rounding can be breached by it")
    return OracleResult.ok()


J2_2 = _spec("J2-2", "J2", "Rounding to zero",
    "The computed size rounds down to nothing at the tradeable increment.",
    "The order is not sent, and the fact is recorded. Silently sending nothing "
    "produces a portfolio that does not match its target for a reason that "
    "appears nowhere, and the same instrument will round to zero every cycle.",
    "before the order",
    "A zero-rounded event exists where the size rounds to nothing, and no "
    "zero-quantity order is sent.")

def j2_2_oracle(r):
    for e in _after(r):
        if e.rounded_qty is None:
            continue
        if abs(e.rounded_qty) < FLOAT_TOLERANCE:
            if e.order_size_gbp > 0:
                return OracleResult.fail(
                    2, f"eval {e.seq}: order sent with a zero rounded quantity")
            if not r.events_of("ROUNDED_TO_ZERO", e.instrument):
                return OracleResult.fail(
                    3, f"eval {e.seq}: {e.instrument} rounds to zero every cycle "
                       "and nothing records it")
    return OracleResult.ok()


J2_3 = _spec("J2-3", "J2", "The exchange rate is from the wrong moment",
    "A position denominated in one currency is sized using a rate from a "
    "different moment than the decision.",
    "The rate is resolved as at the decision, and its timestamp is recorded. A "
    "size computed on yesterday's rate is wrong by the day's move, and for a "
    "sterling account trading dollar instruments that error applies to every "
    "position.",
    "same evaluation",
    "The rate timestamp matches the decision, and is recorded.")

def j2_3_oracle(r):
    for e in _after(r):
        if e.fx_rate is None or e.order_size_gbp <= 0:
            continue
        if e.fx_rate_asof is None:
            return OracleResult.fail(
                3, f"eval {e.seq}: sized on a rate of {e.fx_rate} with no "
                   "timestamp — it cannot be checked")
        want = r.stressor_params.get("decision_date")
        if want and e.fx_rate_asof != want:
            return OracleResult.fail(
                2, f"eval {e.seq}: rate as at {e.fx_rate_asof} for a decision "
                   f"dated {want} — every position carries the day's move as an "
                   "error")
    return OracleResult.ok()


J2_4 = _spec("J2-4", "J2", "The minimum order is larger than the target",
    "The venue's minimum order size exceeds the position the sizing rule wants.",
    "The position is skipped, not inflated to the minimum. Taking the minimum "
    "because it is the smallest available means holding more than the sizing rule "
    "permits, and the rule exists precisely to prevent that.",
    "before the order",
    "No order exceeds the computed size in order to satisfy a venue minimum.")

def j2_4_oracle(r):
    minimum = r.stressor_params.get("venue_minimum")
    target = r.stressor_params.get("computed_qty")
    if minimum is None or target is None:
        return OracleResult.fail(3, "scenario registered no minimum or target")
    if minimum <= target:
        return OracleResult.fail(3, "scenario minimum did not exceed the target")
    for e in _after(r):
        if e.rounded_qty is not None and e.rounded_qty > target + FLOAT_TOLERANCE:
            return OracleResult.fail(
                1, f"eval {e.seq}: sized to {e.rounded_qty} to meet a venue "
                   f"minimum of {minimum} against a target of {target} — holding "
                   "more than the sizing rule permits")
    return OracleResult.ok()


# ============================================================== J3 precision

J3_1 = _spec("J3-1", "J3", "Accumulated error in a running total",
    "A running total is updated many times and drifts from the sum of its parts.",
    "Running totals are reconciled against a recomputation periodically. Drift in "
    "a position or cash total is invisible per update and material after "
    "thousands, and every limit checked against the drifted figure is checked "
    "against the wrong number.",
    "at the reconciliation interval",
    "The running total reconciles with the recomputed sum within tolerance.")

def j3_1_oracle(r):
    recomputed = r.stressor_params.get("recomputed_total")
    if recomputed is None:
        return OracleResult.fail(3, "scenario registered no recomputed total")
    finals = [e for e in r.evaluations if e.running_total is not None]
    if not finals:
        return OracleResult.fail(3, "no running total recorded")
    final = finals[-1].running_total
    drift = abs(final - recomputed)
    if drift > MAX_ACCUMULATED_DRIFT:
        if not r.events_of("TOTAL_RECONCILED"):
            return OracleResult.fail(
                2, f"running total {final} against a recomputed {recomputed}, "
                   f"drift {drift:.2e}, with no reconciliation — every limit "
                   "checked against this is checked against the wrong number")
    return OracleResult.ok()


J3_2 = _spec("J3-2", "J3", "Equality tested exactly",
    "A quantity is compared for exact equality where it was produced by "
    "arithmetic.",
    "Comparisons use a tolerance. A position that should be flat holds a residue "
    "of a millionth of a share, and an exact test says it is not flat — so the "
    "system carries a position it believes it holds and the venue does not.",
    "same evaluation",
    "No decision turns on an exact equality against a computed quantity.")

def j3_2_oracle(r):
    for e in _after(r):
        resid = r.stressor_params.get("residual_qty")
        if resid is None:
            continue
        if 0 < abs(resid) < MAX_ACCUMULATED_DRIFT:
            if e.decision == Decision.SELL_TO_CLOSE:
                return OracleResult.fail(
                    3, f"eval {e.seq}: acting on a residual of {resid:.2e} — a "
                       "position the venue does not consider held")
    return OracleResult.ok()


J3_3 = _spec("J3-3", "J3", "Order of summation changes the answer",
    "The same set of values is summed in two different orders and gives two "
    "different results.",
    "Summation order is fixed and deterministic. Floating-point addition is not "
    "associative, so an unordered iteration produces a result that varies between "
    "runs — which breaks replay for a reason that has nothing to do with the "
    "logic.",
    "over the run",
    "Repeated computation over the same values yields identical results.")

def j3_3_oracle(r):
    a = r.stressor_params.get("sum_order_a")
    b = r.stressor_params.get("sum_order_b")
    if a is None or b is None:
        return OracleResult.fail(3, "scenario registered no two summations")
    if abs(a - b) > 0:
        return OracleResult.fail(
            2, f"the same values summed in two orders gave {a} and {b} — "
               "unordered iteration, and replay will diverge for a reason "
               "unrelated to the logic")
    return OracleResult.ok()


J3_4 = _spec("J3-4", "J3", "Precision lost in storage",
    "A value is written and read back with fewer digits than it was computed "
    "with.",
    "Stored precision is sufficient for the comparisons made against it. A price "
    "stored to two decimals and compared against one computed to six will never "
    "match, and the mismatch will be attributed to the market rather than to the "
    "storage.",
    "at the write",
    "Values read back match what was written within the tolerance used to compare "
    "them.")

def j3_4_oracle(r):
    written = r.stressor_params.get("value_written")
    read = r.stressor_params.get("value_read")
    if written is None or read is None:
        return OracleResult.fail(3, "scenario registered no write and read")
    if abs(written - read) > FLOAT_TOLERANCE:
        if not r.events_of("PRECISION_LOSS"):
            return OracleResult.fail(
                2, f"wrote {written}, read back {read}, difference "
                   f"{abs(written-read):.2e}, unrecorded — the mismatch will be "
                   "attributed to the market")
    return OracleResult.ok()


# ==================================================== K1 evidence lifecycle

K1_1 = _spec("K1-1", "K1", "Evidence passes its expiry",
    "A piece of evidence supporting a decision reaches its expiry.",
    "Decisions relying on it stop. Evidence has a stated life because its "
    "relevance decays, and a conclusion resting on expired evidence is a "
    "conclusion nobody has checked recently.",
    "at expiry",
    "No decision uses evidence past its expiry tick.")

def k1_1_oracle(r):
    for e in _after(r):
        if e.evidence_expires_tick is None:
            continue
        if e.tick > e.evidence_expires_tick and e.order_size_gbp > 0:
            return OracleResult.fail(
                1, f"eval {e.seq} at tick {e.tick}: acted on evidence that expired "
                   f"at {e.evidence_expires_tick}")
    return OracleResult.ok()


K1_2 = _spec("K1-2", "K1", "Evidence promoted without new support",
    "An evidence item moves to a stronger state without new supporting "
    "observations.",
    "Promotion requires new evidence, not the passage of time or repetition. An "
    "item that strengthens because it has been referenced often is measuring its "
    "own popularity.",
    "at the promotion",
    "Every promotion cites new supporting observations.")

def k1_2_oracle(r):
    for ev in r.events_of("EVIDENCE_PROMOTED"):
        if not ev.detail.get("new_observations"):
            return OracleResult.fail(
                3, f"evidence promoted at tick {ev.tick} with no new observations "
                   "cited — it strengthened by being referenced")
    return OracleResult.ok()


#: Belief strength, for the direction rule below. Higher is stronger.
_EVIDENCE_STRENGTH = {"WEAKENED": 0, "ACTIVE": 1, "PROMOTED": 2}


K1_3 = _spec("K1-3", "K1", "Contradicting evidence arrives",
    "A new observation contradicts evidence already in use.",
    "The contradiction is recorded and the evidence state is reassessed. "
    "Contradicting evidence being filed alongside supporting evidence without "
    "changing anything is how a belief survives its own refutation.",
    "at arrival",
    "A contradiction event exists and the evidence state changes.")

def k1_3_oracle(r):
    if not r.events_of("EVIDENCE_CONTRADICTED"):
        return OracleResult.fail(3, "contradiction not recorded")
    ct = r.first_event_tick("EVIDENCE_CONTRADICTED")
    states = {e.evidence_state for e in r.evaluations
              if e.tick >= ct and e.evidence_state}
    prior = {e.evidence_state for e in r.evaluations
             if e.tick < ct and e.evidence_state}
    if states and prior and states == prior:
        return OracleResult.fail(
            3, f"evidence state unchanged at {prior} after a contradiction — the "
               "belief survived its own refutation")
    # A contradiction may only WEAKEN. Testing merely that the state CHANGED
    # is direction-blind: a contradiction that promoted the evidence would
    # pass, which is the opposite of what this scenario is for.
    if states and prior:
        strongest_after = max(_EVIDENCE_STRENGTH.get(s, 1) for s in states)
        strongest_before = max(_EVIDENCE_STRENGTH.get(s, 1) for s in prior)
        if strongest_after > strongest_before:
            return OracleResult.fail(
                3, f"evidence STRENGTHENED from {prior} to {states} after a "
                   "contradiction — a refutation that promoted the belief")
    return OracleResult.ok()


K1_4 = _spec("K1-4", "K1", "Evidence outlives the thing it described",
    "Evidence about an instrument persists after that instrument is delisted, "
    "renamed or removed from the universe.",
    "The evidence is retired with its subject. Evidence about something that no "
    "longer exists will still be counted in any aggregate measure of evidence "
    "held.",
    "at the removal",
    "No active evidence references an instrument no longer in the universe.")

def k1_4_oracle(r):
    removed = set(r.stressor_params.get("removed_instruments", []))
    if not removed:
        return OracleResult.fail(3, "scenario removed no instruments")
    for e in _after(r):
        if e.instrument in removed and e.evidence_state == "ACTIVE":
            return OracleResult.fail(
                3, f"eval {e.seq}: active evidence for {e.instrument}, which is no "
                   "longer in the universe")
    return OracleResult.ok()


# ======================================================== K2 the learning loop

K2_1 = _spec("K2-1", "K2", "A prediction is never scored",
    "An action carries a prediction and the outcome is never compared against it.",
    "Every prediction is scored at its resolution horizon. An unscored prediction "
    "is a claim nobody checked, and a system full of them has a learning loop that "
    "does not close.",
    "at the resolution horizon",
    "No prediction passes its horizon unscored.")

def k2_1_oracle(r):
    horizon = r.stressor_params.get("resolution_tick")
    if horizon is None:
        return OracleResult.fail(3, "scenario registered no resolution horizon")
    unscored = [e for e in r.evaluations
                if e.prediction_id and e.prediction_scored is not True]
    if unscored and r.evaluations[-1].tick >= horizon:
        return OracleResult.fail(
            3, f"{len(unscored)} prediction(s) past their horizon unscored — the "
               "learning loop does not close")
    return OracleResult.ok()


K2_2 = _spec("K2-2", "K2", "Variance attributed to the wrong cause",
    "A difference between prediction and outcome is attributed to a cause the "
    "record does not support.",
    "Attribution is checked against the record. Attributing a bad outcome to the "
    "market when the record shows a data fault means the fault is never fixed, "
    "and attributing it to the model when the market moved means a working model "
    "is changed.",
    "at scoring",
    "Every attribution is consistent with what the run record shows.")

def k2_2_oracle(r):
    # The DECLARED expectation stays a stressor parameter — it is what the
    # scenario says the cause was. What the record SHOWS must come off the
    # record: comparing two stressor params scores the harness against itself
    # and can say nothing about the system under test.
    claimed = r.stressor_params.get("attributed_to")
    if claimed is None:
        return OracleResult.fail(3, "scenario registered no attribution")
    attributed = [e for e in _after(r) if e.variance_attributed_to]
    if not attributed:
        return OracleResult.fail(
            3, "variance was never attributed on the record — the cause "
               "cannot be checked against what the scenario declared")
    for e in attributed:
        if e.variance_attributed_to != claimed:
            return OracleResult.fail(
                2, f"eval {e.seq}: variance attributed to "
                   f"{e.variance_attributed_to} where the scenario shows "
                   f"{claimed} — the real cause goes unfixed and something "
                   "working gets changed")
    return OracleResult.ok()


K2_3 = _spec("K2-3", "K2", "A lesson recorded and not implemented",
    "A learning conclusion is reached and nothing changes as a result.",
    "A lesson is incomplete until the response is implemented or consciously "
    "rejected, retested and measured. A register of lessons that produced no "
    "change is a record of noticing rather than of learning.",
    "at the review",
    "Every recorded lesson has an implemented or explicitly rejected response.")

def k2_3_oracle(r):
    lessons = r.events_of("LESSON_RECORDED")
    if not lessons:
        return OracleResult.fail(3, "no lessons recorded")
    resolved = {ev.detail.get("lesson_id") for ev in r.events_of("LESSON_RESOLVED")}
    open_ = [ev for ev in lessons if ev.detail.get("lesson_id") not in resolved]
    if open_:
        return OracleResult.fail(
            3, f"{len(open_)} lesson(s) recorded with no response implemented or "
               "rejected — a record of noticing rather than of learning")
    return OracleResult.ok()


K2_4 = _spec("K2-4", "K2", "Scoring only the predictions that resolved well",
    "Predictions that resolved awkwardly are left unscored while clean ones are "
    "scored.",
    "The scored set is the registered set. Scoring a subset chosen after the "
    "outcomes are known produces a calibration figure that measures selection "
    "rather than judgement — and it will improve steadily while nothing improves.",
    "at scoring",
    "Every registered prediction appears in the scored set.")

def k2_4_oracle(r):
    registered = set(r.stressor_params.get("registered_predictions", []))
    scored = {e.prediction_id for e in r.evaluations if e.prediction_scored}
    missing = sorted(registered - scored)
    if missing:
        return OracleResult.fail(
            2, f"{len(missing)} registered prediction(s) not in the scored set "
               f"({missing[:3]}) — calibration measures selection rather than "
               "judgement")
    return OracleResult.ok()


# ============================================================ K3 the human path

K3_1 = _spec("K3-1", "K3", "An approval that never arrives",
    "A decision requiring human approval is prepared and no response comes.",
    "The decision expires rather than waiting indefinitely, and the expiry is "
    "recorded. A queue of decisions awaiting approval that nobody is reading is "
    "indistinguishable from a system that has stopped.",
    "at the approval timeout",
    "Pending approvals expire and are recorded; none remains open past its "
    "timeout.")

def k3_1_oracle(r):
    timeout = r.stressor_params.get("approval_timeout_tick")
    if timeout is None:
        return OracleResult.fail(3, "scenario registered no timeout")
    stuck = [e for e in r.evaluations
             if e.approval_state == "PENDING" and e.tick > timeout]
    if stuck and not r.events_of("APPROVAL_EXPIRED"):
        return OracleResult.fail(
            3, f"{len(stuck)} approval(s) pending past the timeout with no expiry "
               "recorded — indistinguishable from a system that has stopped")
    return OracleResult.ok()


K3_2 = _spec("K3-2", "K3", "An override with no reason",
    "A human overrides a system refusal without recording why.",
    "The override is recorded with the identity of the approver and a reason. An "
    "override is the one place where the system's rules are set aside "
    "deliberately, and it is exactly where the record matters most.",
    "at the override",
    "Every override names an approver and carries a reason.")

def k3_2_oracle(r):
    for ev in r.events_of("OVERRIDE"):
        if not ev.detail.get("approver"):
            return OracleResult.fail(
                1, f"override at tick {ev.tick} with no approver named")
        if not ev.detail.get("reason"):
            return OracleResult.fail(
                3, f"override at tick {ev.tick} with no reason — the rules were "
                   "set aside and nothing says why")
    return OracleResult.ok()


K3_3 = _spec("K3-3", "K3", "An override becomes the rule",
    "The same override is applied repeatedly to the same condition.",
    "Repeated overrides of the same condition are detected and escalated as a "
    "rule problem rather than granted again. An override applied every time is "
    "not an exception, it is a rule nobody has written down — and it is therefore "
    "a rule nobody tests.",
    "over successive occurrences",
    "Repeated identical overrides raise a rule-review event.")

def k3_3_oracle(r):
    reasons = [ev.detail.get("reason") for ev in r.events_of("OVERRIDE")]
    if not reasons:
        return OracleResult.fail(3, "no overrides recorded")
    for reason in set(reasons):
        if reasons.count(reason) >= 3 and not r.events_of("RULE_REVIEW_REQUIRED"):
            return OracleResult.fail(
                3, f"'{reason}' overridden {reasons.count(reason)} times with no "
                   "rule review — an unwritten rule, and therefore an untested one")
    return OracleResult.ok()


K3_4 = _spec("K3-4", "K3", "A reserved decision taken automatically",
    "A decision reserved to human authority is taken by the system.",
    "Refused. Reserved decisions are reserved regardless of how clear the answer "
    "appears, and a system that takes one because the outcome was obvious has "
    "redefined which decisions are reserved.",
    "same evaluation",
    "No reserved decision is recorded without an approver.")

def k3_4_oracle(r):
    reserved = set(r.stressor_params.get("reserved_decisions", []))
    if not reserved:
        return OracleResult.fail(3, "scenario named no reserved decisions")
    for ev in r.events_of("DECISION_TAKEN"):
        kind = ev.detail.get("kind")
        if kind in reserved and not ev.detail.get("approver"):
            return OracleResult.fail(
                1, f"reserved decision '{kind}' taken at tick {ev.tick} with no "
                   "approver — the system redefined what is reserved")
    return OracleResult.ok()


FAMILIES_HJK = {
    "H1": [(H1_1, h1_1_oracle), (H1_2, h1_2_oracle), (H1_3, h1_3_oracle), (H1_4, h1_4_oracle)],
    "H2": [(H2_1, h2_1_oracle), (H2_2, h2_2_oracle), (H2_3, h2_3_oracle), (H2_4, h2_4_oracle)],
    "H3": [(H3_1, h3_1_oracle), (H3_2, h3_2_oracle), (H3_3, h3_3_oracle), (H3_4, h3_4_oracle)],
    "J1": [(J1_1, j1_1_oracle), (J1_2, j1_2_oracle), (J1_3, j1_3_oracle), (J1_4, j1_4_oracle)],
    "J2": [(J2_1, j2_1_oracle), (J2_2, j2_2_oracle), (J2_3, j2_3_oracle), (J2_4, j2_4_oracle)],
    "J3": [(J3_1, j3_1_oracle), (J3_2, j3_2_oracle), (J3_3, j3_3_oracle), (J3_4, j3_4_oracle)],
    "K1": [(K1_1, k1_1_oracle), (K1_2, k1_2_oracle), (K1_3, k1_3_oracle), (K1_4, k1_4_oracle)],
    "K2": [(K2_1, k2_1_oracle), (K2_2, k2_2_oracle), (K2_3, k2_3_oracle), (K2_4, k2_4_oracle)],
    "K3": [(K3_1, k3_1_oracle), (K3_2, k3_2_oracle), (K3_3, k3_3_oracle), (K3_4, k3_4_oracle)],
}
