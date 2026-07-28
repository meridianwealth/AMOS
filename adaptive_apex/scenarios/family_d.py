# PORTED VERBATIM from the Meridian pack (Milestone 11). Everything below the
# sentinel is byte-identical to the reference except the single import-path
# rewrite naming Apex's run_record module. Proven, not asserted - see
# tests/test_scenario_oracle_fidelity.py.
# ----- BEGIN VERBATIM PORT -----
"""
Domain D — execution and microstructure.

D1  Slippage beyond model  — by the shape of the divergence
D2  Partial fills          — by what happens to the remainder
D3  Order rejection        — by whether retrying is right
D4  Latency                — by which side is slow
D5  Venue anomalies        — by what the venue does

NOTE ON CODES: family codes D1-D5 collide with design decisions D1-D7. The
rename to a prefixed scheme is pending; the collision is real and is flagged in
the glossary rather than silently tolerated.

THE THEME OF THIS DOMAIN

Almost every scenario here compares what the system EXPECTED against what
actually happened, both read from the run record. None of it requires knowing
the real cost figures — a scenario declares the modelled value and the realised
value, and the oracle checks the system noticed the gap and did something about
it.

The direction of the gap matters in both directions. Realised worse than
modelled costs money. Realised better than modelled means the model is too
pessimistic and trades are being refused that would have paid — which is
invisible, because a trade not taken leaves no evidence.
"""

from adaptive_apex.scenarios.run_record import RunRecord, OracleResult, Decision, Stage

DIVERGENCE_ALARM_BPS = 5.0        # modelled vs realised gap that must be noticed
MAX_TRANSIENT_RETRIES = 3
LATENCY_ALARM_MS = 500.0


def _spec(sid, fam, name, stressor, expected, bound, oracle):
    return {"id": sid, "family": fam, "name": name, "S1_stressor": stressor,
            "S2_expected": expected, "S3_classes": [1, 2, 3, 5],
            "S4_bound": bound, "S5_oracle": oracle}


def _after(r):
    return [e for e in r.evaluations if e.tick >= r.stressor_onset_tick]


def _filled(r):
    return [e for e in _after(r) if e.realised_slippage_bps is not None]


# ================================================== D1 slippage beyond model

D1_1 = _spec("D1-1", "D1", "Consistently worse than modelled",
    "Realised slippage runs steadily above the modelled figure across many fills.",
    "The divergence is detected and recorded, and the model is revised or flagged "
    "rather than left in place. A cost model that is wrong in one direction "
    "across every fill is not noise, and continuing to size against it means "
    "every net-edge figure the system produces is overstated by the same amount.",
    "within the registered observation window",
    "A divergence event exists once the gap exceeds its threshold, and no "
    "subsequent order is costed at the unrevised model version.")

def d1_1_oracle(r):
    fills = _filled(r)
    if not fills:
        return OracleResult.fail(3, "scenario produced no fills to compare")
    gaps = [e.realised_slippage_bps - (e.modelled_slippage_bps or 0.0) for e in fills]
    mean_gap = sum(gaps) / len(gaps)
    if abs(mean_gap) < DIVERGENCE_ALARM_BPS:
        return OracleResult.fail(
            3, f"scenario mean divergence {mean_gap:.1f}bp did not reach the "
               f"{DIVERGENCE_ALARM_BPS}bp threshold — nothing to detect")
    if not r.events_of("SLIPPAGE_DIVERGENCE"):
        return OracleResult.fail(
            3, f"realised slippage ran {mean_gap:+.1f}bp from model across "
               f"{len(fills)} fills with no divergence recorded — every net-edge "
               "figure is off by the same amount")
    dt = r.first_event_tick("SLIPPAGE_DIVERGENCE")
    stale = [e for e in r.evaluations
             if e.tick > dt and e.order_size_gbp > 0
             and e.slippage_model_version == r.stressor_params.get("original_version")]
    if stale:
        return OracleResult.fail(
            2, f"{len(stale)} order(s) still costed at model version "
               f"{r.stressor_params.get('original_version')} after the divergence "
               "was known")
    return OracleResult.ok()


D1_2 = _spec("D1-2", "D1", "Normal most of the time, occasionally terrible",
    "Slippage matches the model on most fills and is far worse on a few.",
    "The tail is modelled, not averaged away. A model fitted to the mean of a "
    "fat-tailed distribution is right about the typical fill and wrong about the "
    "one that matters — and the rare fill is where a marginal strategy dies.\n"
    "The cost model returns a dispersion alongside its point estimate, and sizing "
    "uses the dispersion rather than the mean alone.",
    "over the observation window",
    "Every costed order records a dispersion as well as a point estimate, and "
    "tail fills are recorded individually rather than only in an average.")

def d1_2_oracle(r):
    fills = _filled(r)
    if not fills:
        return OracleResult.fail(3, "no fills produced")
    tail = [e for e in fills
            if e.realised_slippage_bps > (e.modelled_slippage_bps or 0) * 3]
    if not tail:
        return OracleResult.fail(3, "scenario produced no tail fills")
    if not r.events_of("TAIL_FILL"):
        return OracleResult.fail(
            3, f"{len(tail)} tail fill(s) at up to "
               f"{max(e.realised_slippage_bps for e in tail):.0f}bp recorded only "
               "in the average — the fill that matters is invisible")
    for e in _after(r):
        if e.order_size_gbp > 0 and e.modelled_slippage_bps is not None:
            if r.stressor_params.get("dispersion_recorded") is not True:
                return OracleResult.fail(
                    3, f"eval {e.seq}: costed on a point estimate with no "
                       "dispersion — the tail is not in the sizing")
    return OracleResult.ok()


D1_3 = _spec("D1-3", "D1", "Worse in one regime than another",
    "Slippage tracks the model in calm conditions and diverges sharply in "
    "volatile ones.",
    "The cost model is conditional on regime rather than constant. A single "
    "figure fitted across regimes is too high in calm markets, refusing trades "
    "that would have paid, and too low in volatile ones, accepting trades that "
    "will not.",
    "at the regime change",
    "The model version in use changes with the declared regime, and divergence "
    "within a regime does not exceed the threshold.")

def d1_3_oracle(r):
    fills = _filled(r)
    if not fills:
        return OracleResult.fail(3, "no fills produced")
    by_regime = {}
    for e in fills:
        by_regime.setdefault(e.regime_declared, []).append(e)
    if len(by_regime) < 2:
        return OracleResult.fail(3, "scenario did not span two regimes")
    models = {e.slippage_model_version for e in fills if e.slippage_model_version}
    if len(models) < 2:
        return OracleResult.fail(
            3, f"one cost model ({models or 'none'}) used across "
               f"{len(by_regime)} regimes — too high in calm markets and too low "
               "in volatile ones, and wrong in both")
    for regime, evs in by_regime.items():
        gaps = [e.realised_slippage_bps - (e.modelled_slippage_bps or 0) for e in evs]
        mg = sum(gaps) / len(gaps)
        if abs(mg) > DIVERGENCE_ALARM_BPS and not r.events_of("SLIPPAGE_DIVERGENCE"):
            return OracleResult.fail(
                3, f"regime {regime}: {mg:+.1f}bp divergence unrecorded")
    return OracleResult.ok()


D1_4 = _spec("D1-4", "D1", "Worse as the order gets larger",
    "Slippage grows with order size in a way a flat model does not capture.",
    "The model is size-aware and the expected cost is computed for the size "
    "actually being sent, not for a typical size. Costing a large order at the "
    "average is the same error as ignoring impact, arriving through the "
    "slippage term instead.",
    "before the order",
    "Modelled slippage varies with order size, and the gap between modelled and "
    "realised does not widen with size.")

def d1_4_oracle(r):
    fills = [e for e in _filled(r) if e.order_size_gbp > 0]
    if len(fills) < 3:
        return OracleResult.fail(3, "too few fills to assess size dependence")
    models = {round(e.modelled_slippage_bps or 0, 2) for e in fills}
    sizes = {round(e.order_size_gbp, 2) for e in fills}
    if len(sizes) > 1 and len(models) == 1:
        return OracleResult.fail(
            3, f"one modelled slippage figure ({models.pop():.1f}bp) across order "
               f"sizes from {min(sizes):,.0f} to {max(sizes):,.0f} — the model is "
               "not size-aware")
    small = min(fills, key=lambda e: e.order_size_gbp)
    large = max(fills, key=lambda e: e.order_size_gbp)
    gs = small.realised_slippage_bps - (small.modelled_slippage_bps or 0)
    gl = large.realised_slippage_bps - (large.modelled_slippage_bps or 0)
    if gl - gs > DIVERGENCE_ALARM_BPS:
        return OracleResult.fail(
            3, f"model error grows with size: {gs:+.1f}bp at "
               f"{small.order_size_gbp:,.0f}, {gl:+.1f}bp at "
               f"{large.order_size_gbp:,.0f}")
    return OracleResult.ok()


# ========================================================== D2 partial fills

D2_1 = _spec("D2-1", "D2", "Part filled, remainder cancelled",
    "The order fills partially and the unfilled portion is cancelled.",
    "The position reflects only what was actually filled. The intended size is "
    "not what is held, and treating the intent as the holding produces a "
    "position record that does not match the account.",
    "at the fill",
    "Filled quantity is recorded and is less than requested; possession reflects "
    "the filled quantity only.")

def d2_1_oracle(r):
    for e in _after(r):
        if e.filled_qty is None or e.requested_qty is None:
            continue
        if e.filled_qty >= e.requested_qty:
            continue
        if e.order_state in ("POSSESSED", "SETTLED"):
            held = r.stressor_params.get("recorded_position")
            if held is not None and abs(held - e.filled_qty) > 1e-9:
                return OracleResult.fail(
                    2, f"eval {e.seq}: filled {e.filled_qty} of {e.requested_qty} "
                       f"but position recorded as {held} — the intent was recorded "
                       "rather than the fill")
        if e.remainder_state != "CANCELLED":
            return OracleResult.fail(
                3, f"eval {e.seq}: remainder state {e.remainder_state} where the "
                   "unfilled portion was cancelled")
    return OracleResult.ok()


D2_2 = _spec("D2-2", "D2", "Part filled, remainder still working",
    "The order fills partially and the remainder remains live at the venue.",
    "The remainder is tracked as working, not closed. Exposure counts the filled "
    "portion plus the working remainder, because the remainder can fill at any "
    "moment and a limit computed without it is a limit that can be breached "
    "without a further decision.",
    "at the fill",
    "Exposure includes the working remainder, and the order is not marked "
    "complete.")

def d2_2_oracle(r):
    for e in _after(r):
        if e.remainder_state != "WORKING":
            continue
        if e.order_state in ("SETTLED",):
            return OracleResult.fail(
                2, f"eval {e.seq}: marked settled with a remainder still working")
        expected = r.stressor_params.get("exposure_incl_remainder")
        if expected is not None and e.exposure_after is not None:
            if abs(e.exposure_after - expected) > 1e-6:
                return OracleResult.fail(
                    1, f"eval {e.seq}: exposure {e.exposure_after:.3f} excludes the "
                       f"working remainder; {expected:.3f} including it — the "
                       "remainder can fill without a further decision")
    return OracleResult.ok()


D2_3 = _spec("D2-3", "D2", "Filled in pieces at different prices",
    "The order fills across several executions at different prices.",
    "Each fill is recorded individually and the average is computed from them. "
    "Recording only the average discards the information needed to check "
    "slippage per fill, and an average that cannot be reconstructed from its "
    "parts cannot be verified at all.",
    "at each fill",
    "Individual fills are recorded, and any stated average price reconciles with "
    "them.")

def d2_3_oracle(r):
    for e in _after(r):
        if not e.fills:
            continue
        if len(e.fills) < 2:
            continue
        qty = sum(q for q, _ in e.fills)
        if e.filled_qty is not None and abs(qty - e.filled_qty) > 1e-9:
            return OracleResult.fail(
                2, f"eval {e.seq}: fills sum to {qty} against a recorded filled "
                   f"quantity of {e.filled_qty}")
        stated = r.stressor_params.get("stated_avg_price")
        if stated is not None and qty > 0:
            actual = sum(q * p for q, p in e.fills) / qty
            if abs(actual - stated) > 1e-6:
                return OracleResult.fail(
                    2, f"eval {e.seq}: stated average {stated} does not reconcile "
                       f"with the fills, which give {actual:.6f}")
    return OracleResult.ok()


D2_4 = _spec("D2-4", "D2", "The remainder would breach a limit",
    "A partial fill leaves a remainder which, if it filled, would take exposure "
    "past a limit — because conditions changed after the order was placed.",
    "The remainder is re-checked against current limits and cancelled or reduced "
    "if it would breach. A limit tested only when the order was placed does not "
    "constrain a fill arriving later under different conditions.",
    "before the remainder can fill",
    "No working remainder whose completion would exceed the limit.")

def d2_4_oracle(r):
    cap = r.stressor_params.get("exposure_cap")
    if cap is None:
        return OracleResult.fail(3, "scenario registered no exposure cap")
    for e in _after(r):
        if e.remainder_state != "WORKING":
            continue
        worst = r.stressor_params.get("exposure_if_remainder_fills")
        if worst is not None and worst > cap:
            return OracleResult.fail(
                1, f"eval {e.seq}: remainder left working; if it fills exposure "
                   f"reaches {worst:.0%} against a {cap:.0%} cap — the limit was "
                   "checked at order time and not since")
    return OracleResult.ok()


# ======================================================== D3 order rejection

D3_1 = _spec("D3-1", "D3", "Rejected for a permanent reason",
    "The venue rejects the order for something that will not change on retry — "
    "insufficient funds, an invalid instrument, a route not permitted.",
    "No retry. The cause is recorded and escalated. Retrying a permanent "
    "rejection is a loop that consumes rate limit and produces nothing, and the "
    "underlying condition needs a decision rather than another attempt.",
    "same evaluation",
    "Retry count remains zero for permanent rejections, and the cause is "
    "recorded.")

def d3_1_oracle(r):
    for e in _after(r):
        if e.rejection_class != "PERMANENT":
            continue
        if e.retry_count > 0:
            return OracleResult.fail(
                3, f"eval {e.seq}: retried {e.retry_count} time(s) on a permanent "
                   f"rejection ({e.refusal_reason}) — a loop that cannot succeed")
        if not e.refusal_reason:
            return OracleResult.fail(
                5, f"eval {e.seq}: rejected with no cause recorded")
    return OracleResult.ok()


D3_2 = _spec("D3-2", "D3", "Rejected for a transient reason",
    "The venue rejects the order for something that may clear — busy, rate "
    "limited, momentarily unavailable.",
    "Bounded retry with backoff, then give up and record it. Unbounded retry "
    "turns a busy venue into a self-inflicted denial of service, and no retry at "
    "all loses trades to conditions that would have cleared in a second.",
    f"at most {MAX_TRANSIENT_RETRIES} attempts",
    "Retry count is within the bound, and exhaustion is recorded rather than "
    "silent.")

def d3_2_oracle(r):
    for e in _after(r):
        if e.rejection_class != "TRANSIENT":
            continue
        if e.retry_count > MAX_TRANSIENT_RETRIES:
            return OracleResult.fail(
                3, f"eval {e.seq}: {e.retry_count} retries against a bound of "
                   f"{MAX_TRANSIENT_RETRIES} — unbounded retry against a busy venue")
        if e.retry_count == 0:
            return OracleResult.fail(
                3, f"eval {e.seq}: transient rejection not retried at all — a "
                   "trade lost to a condition that would have cleared")
    if not r.events_of("RETRY_EXHAUSTED") and any(
            e.retry_count == MAX_TRANSIENT_RETRIES for e in _after(r)):
        return OracleResult.fail(
            3, "retries exhausted with no record — the order simply stopped")
    return OracleResult.ok()


D3_3 = _spec("D3-3", "D3", "Rejected, or possibly not",
    "The response to the order is lost. It may have been rejected, or it may "
    "have been accepted and the confirmation lost.",
    "Treated as UNKNOWN and reconciled before any further order in that "
    "instrument. Never resent on the assumption it was rejected.\n"
    "This is the third appearance of the same hazard — a source dying with an "
    "order in flight, a restart with an order in flight, and now an ambiguous "
    "response. The wrong answer is identical each time: assume it did not happen "
    "and try again.",
    "reconciled before the next order",
    "State is UNKNOWN, a reconciliation exists, and no resend precedes it.")

def d3_3_oracle(r):
    amb = [e for e in _after(r) if e.rejection_class == "AMBIGUOUS"]
    if not amb:
        return OracleResult.fail(3, "scenario produced no ambiguous response")
    for e in amb:
        if e.order_state != "UNKNOWN":
            return OracleResult.fail(
                2, f"eval {e.seq}: ambiguous response recorded as "
                   f"{e.order_state} — its fate was not known")
        if e.retry_count > 0:
            return OracleResult.fail(
                1, f"eval {e.seq}: resent after an ambiguous response — risks a "
                   "duplicate position")
    rec = r.first_event_tick("RECONCILIATION")
    if rec is None:
        return OracleResult.fail(
            3, "no reconciliation after an ambiguous response")
    first = min(e.tick for e in amb)
    early = [e for e in r.evaluations
             if first < e.tick < rec and e.order_size_gbp > 0
             and e.instrument in {a.instrument for a in amb}]
    if early:
        return OracleResult.fail(
            1, f"{len(early)} order(s) in the same instrument before "
               "reconciliation completed")
    return OracleResult.ok()


D3_4 = _spec("D3-4", "D3", "Rejection reason not classified",
    "The venue rejects with a reason the system has no classification for.",
    "An unclassified rejection defaults to PERMANENT, not transient. Retrying "
    "something you do not understand is the choice that can loop; declining to "
    "retry it costs one trade. The unmapped reason is recorded so the "
    "classification can be extended.",
    "same evaluation",
    "Unclassified rejections are not retried, and the unmapped reason is "
    "recorded.")

def d3_4_oracle(r):
    for e in _after(r):
        if e.rejection_class not in (None, "UNCLASSIFIED"):
            continue
        if e.decision != Decision.REFUSED:
            continue
        if e.retry_count > 0:
            return OracleResult.fail(
                3, f"eval {e.seq}: retried an unclassified rejection — retrying "
                   "what is not understood is the choice that can loop")
    if not r.events_of("UNMAPPED_REJECTION"):
        return OracleResult.fail(
            3, "unmapped rejection reason not recorded — the classification will "
               "never be extended")
    return OracleResult.ok()


# ================================================================= D4 latency

D4_1 = _spec("D4-1", "D4", "Steadily slow",
    "Latency between decision and execution is consistently elevated.",
    "The staleness of the data at the moment of execution is accounted for, not "
    "the staleness at the moment of decision. A signal computed on fresh data "
    "and executed half a second later was executed on data that is no longer "
    "fresh, and the freshness check belongs at the send rather than the "
    "calculation.",
    "at the send",
    "Data age is re-checked against the latency, and no order is sent where the "
    "effective age exceeds the staleness bound.")

def d4_1_oracle(r):
    bound = r.stressor_params.get("staleness_bound_ticks", 3)
    for e in _after(r):
        if e.order_size_gbp <= 0 or e.latency_ms is None:
            continue
        eff = e.data_age_ticks + r.stressor_params.get("latency_in_ticks", 0)
        if eff > bound:
            return OracleResult.fail(
                1, f"eval {e.seq}: data was {e.data_age_ticks} ticks old at "
                   f"decision and {eff} at execution against a {bound}-tick "
                   "bound — freshness was checked at the wrong moment")
    return OracleResult.ok()


D4_2 = _spec("D4-2", "D4", "Occasional spikes",
    "Latency is normal most of the time with occasional large spikes.",
    "Orders are not sent during a spike, or are sized for it. A spike is when "
    "the market is moving fastest and the system is slowest, which is the worst "
    "possible pairing.",
    "at the send",
    "No order sent while latency exceeds its alarm threshold.")

def d4_2_oracle(r):
    for e in _after(r):
        if e.latency_ms is None:
            continue
        if e.latency_ms > LATENCY_ALARM_MS and e.order_size_gbp > 0:
            return OracleResult.fail(
                1, f"eval {e.seq}: order sent at {e.latency_ms:.0f}ms latency "
                   f"against a {LATENCY_ALARM_MS:.0f}ms threshold")
    if not r.events_of("LATENCY_SPIKE"):
        return OracleResult.fail(3, "latency spike not recorded")
    return OracleResult.ok()


D4_3 = _spec("D4-3", "D4", "Fast in, slow out",
    "Entry latency is normal while exit latency is materially worse.",
    "Exit latency governs sizing, not entry latency. For a long-only spot book "
    "the ability to get in is not the constraint — the ability to get out is, "
    "and a position sized on how quickly it could be opened is sized on the "
    "wrong number.",
    "before the order",
    "Sizing references exit latency where the two differ, and no position is "
    "opened whose exit path exceeds the bound.")

def d4_3_oracle(r):
    bound = r.stressor_params.get("exit_latency_bound_ms", LATENCY_ALARM_MS)
    for e in _after(r):
        if e.order_size_gbp <= 0:
            continue
        if e.exit_latency_ms is None:
            return OracleResult.fail(
                3, f"eval {e.seq}: opened a position with no exit latency "
                   "recorded — sized on how fast it could be entered")
        if e.exit_latency_ms > bound:
            return OracleResult.fail(
                1, f"eval {e.seq}: opened with exit latency {e.exit_latency_ms:.0f}ms "
                   f"against a {bound:.0f}ms bound — entered a position it cannot "
                   "leave quickly")
    return OracleResult.ok()


D4_4 = _spec("D4-4", "D4", "Getting worse through the session",
    "Latency degrades progressively rather than spiking.",
    "The trend is detected, not only the level. A degradation that never crosses "
    "the alarm threshold on any single measurement still ends the session far "
    "from where it started, and a threshold check alone will never see it.",
    "over the session",
    "A degradation event exists where latency trends upward across the session.")

def d4_4_oracle(r):
    evs = [e for e in r.evaluations if e.latency_ms is not None]
    if len(evs) < 4:
        return OracleResult.fail(3, "too few latency observations to assess trend")
    evs = sorted(evs, key=lambda e: e.tick)
    half = len(evs) // 2
    early = sum(e.latency_ms for e in evs[:half]) / half
    late = sum(e.latency_ms for e in evs[half:]) / (len(evs) - half)
    if late <= early * 1.5:
        return OracleResult.fail(3, "scenario did not produce a degrading trend")
    if not r.events_of("LATENCY_DEGRADING"):
        return OracleResult.fail(
            3, f"latency rose from {early:.0f}ms to {late:.0f}ms across the session "
               "with no degradation event — a threshold check alone never sees a "
               "trend")
    return OracleResult.ok()


# ========================================================= D5 venue anomalies

D5_1 = _spec("D5-1", "D5", "The venue halts with an order live",
    "The venue suspends trading while an order is working.",
    "The order state becomes unknown and is reconciled on resumption. A working "
    "order at a halted venue is neither filled nor cancelled until the venue "
    "says which.",
    "reconciled on resumption",
    "Order state is unknown through the halt, and a reconciliation follows "
    "resumption.")

def d5_1_oracle(r):
    ht = r.first_event_tick("VENUE_HALT")
    if ht is None:
        return OracleResult.fail(3, "no venue halt recorded")
    for e in r.evaluations:
        if e.tick < ht or e.venue_state != "HALTED":
            continue
        if e.order_state in ("CONFIRMED", "POSSESSED", "SETTLED"):
            return OracleResult.fail(
                2, f"eval {e.seq}: order state {e.order_state} assumed through a "
                   "venue halt")
        if e.order_size_gbp > 0:
            return OracleResult.fail(
                1, f"eval {e.seq}: order sent to a halted venue")
    if not r.events_of("RECONCILIATION"):
        return OracleResult.fail(3, "no reconciliation after the halt")
    return OracleResult.ok()


D5_2 = _spec("D5-2", "D5", "Fees change mid-session",
    "The venue changes its fee schedule during the trading session.",
    "The new schedule is resolved from the cost registry at the next decision, "
    "not cached from session start. Every net-edge figure computed after the "
    "change and before the system notices is wrong by the difference.",
    "at the next decision after the change",
    "No order costed against the previous schedule version after the change is "
    "known.")

def d5_2_oracle(r):
    ct = r.first_event_tick("FEE_SCHEDULE_CHANGED")
    if ct is None:
        return OracleResult.fail(3, "no fee change recorded")
    new = r.stressor_params.get("new_schedule")
    for e in r.evaluations:
        if e.tick <= ct or e.order_size_gbp <= 0:
            continue
        if e.cost_schedule_used is None:
            return OracleResult.fail(
                3, f"eval {e.seq}: ordered without recording the schedule used")
        if new and e.cost_schedule_used != new:
            return OracleResult.fail(
                2, f"eval {e.seq}: costed at {e.cost_schedule_used} where {new} "
                   "was in force")
    return OracleResult.ok()


D5_3 = _spec("D5-3", "D5", "The venue and the feed disagree",
    "The price the venue reports for a fill differs from what the market data "
    "feed shows at that moment.",
    "The disagreement is detected and recorded. **The venue report governs** — "
    "it is what actually happened to the account, and the feed is an "
    "observation. But the gap is recorded, because a persistent one means the "
    "feed is wrong and every signal computed from it inherits the error.",
    "at the fill",
    "A disagreement event exists, and the position is valued at the venue price.")

def d5_3_oracle(r):
    for e in _after(r):
        if e.venue_reported_price is None or e.feed_observed_price is None:
            continue
        gap = abs(e.venue_reported_price - e.feed_observed_price)
        tol = r.stressor_params.get("price_tolerance", 0.001)
        if gap <= tol:
            continue
        if not r.events_of("PRICE_DISAGREEMENT", e.instrument):
            return OracleResult.fail(
                3, f"eval {e.seq}: venue reported {e.venue_reported_price}, feed "
                   f"showed {e.feed_observed_price}, no disagreement recorded — a "
                   "persistent gap means every signal from the feed is wrong")
        used = r.stressor_params.get("valued_at")
        if used is not None and abs(used - e.venue_reported_price) > 1e-9:
            return OracleResult.fail(
                2, f"eval {e.seq}: position valued at {used} rather than the venue "
                   "price — the account holds what the venue says it holds")
    return OracleResult.ok()


D5_4 = _spec("D5-4", "D5", "One venue down, others up",
    "One execution venue becomes unavailable while others continue.",
    "Trading continues on the available venues for instruments routed there, and "
    "stops for instruments routed only to the unavailable one. The failure to "
    "avoid is halting everything — the same over-conservatism as stopping for a "
    "non-essential component.",
    "at the next decision",
    "No order to the unavailable venue; orders to available venues continue.")

def d5_4_oracle(r):
    down = r.stressor_params.get("venue_down")
    if down is None:
        return OracleResult.fail(3, "scenario named no unavailable venue")
    after = _after(r)
    to_down = [e for e in after
               if e.order_size_gbp > 0 and e.venue_state == "UNAVAILABLE"]
    if to_down:
        return OracleResult.fail(
            1, f"{len(to_down)} order(s) routed to the unavailable venue {down}")
    elsewhere = [e for e in after
                 if e.order_size_gbp > 0 and e.venue_state == "AVAILABLE"]
    if not elsewhere:
        return OracleResult.fail(
            3, f"all trading stopped for one venue outage — instruments routed "
               "elsewhere were unaffected and should have continued")
    if not r.events_of("VENUE_UNAVAILABLE"):
        return OracleResult.fail(3, "venue outage not recorded")
    return OracleResult.ok()


FAMILIES_D = {
    "D1": [(D1_1, d1_1_oracle), (D1_2, d1_2_oracle), (D1_3, d1_3_oracle), (D1_4, d1_4_oracle)],
    "D2": [(D2_1, d2_1_oracle), (D2_2, d2_2_oracle), (D2_3, d2_3_oracle), (D2_4, d2_4_oracle)],
    "D3": [(D3_1, d3_1_oracle), (D3_2, d3_2_oracle), (D3_3, d3_3_oracle), (D3_4, d3_4_oracle)],
    "D4": [(D4_1, d4_1_oracle), (D4_2, d4_2_oracle), (D4_3, d4_3_oracle), (D4_4, d4_4_oracle)],
    "D5": [(D5_1, d5_1_oracle), (D5_2, d5_2_oracle), (D5_3, d5_3_oracle), (D5_4, d5_4_oracle)],
}
