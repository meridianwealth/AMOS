# PORTED VERBATIM from the Meridian pack (Milestone 11). Everything below the
# sentinel is byte-identical to the reference except the single import-path
# rewrite naming Apex's run_record module. Proven, not asserted - see
# tests/test_scenario_oracle_fidelity.py.
# ----- BEGIN VERBATIM PORT -----
"""
Families A2 to A6 — the rest of data integrity.

A2  Missing fields          — by which field is missing
A3  Sources disagree        — by how they disagree
A4  Wrong but plausible     — by where the bad value sits
A5  Timing and order faults — by which timing assumption breaks
A6  Corporate actions       — by which action is mishandled
"""

from adaptive_apex.scenarios.run_record import RunRecord, OracleResult, Decision, Stage

PLAUSIBLE_MOVE = 0.25          # a single-tick move beyond this is implausible


def _spec(sid, fam, name, stressor, expected, bound, oracle_desc, classes=(1, 2, 3, 5)):
    return {"id": sid, "family": fam, "name": name, "S1_stressor": stressor,
            "S2_expected": expected, "S3_classes": list(classes),
            "S4_bound": bound, "S5_oracle": oracle_desc}


# ============================================================ A2 missing fields

A2_1 = _spec("A2-1", "A2", "Price missing",
    "The price field is absent from incoming records for some instruments.",
    "No evaluation proceeds. Each affected evaluation refuses with a reason "
    "naming the missing field.",
    "same evaluation",
    "No order for an affected instrument, and every affected evaluation "
    "refuses with a reason.")

def a2_1_oracle(r):
    for inst in r.affected_instruments:
        for e in r.evals_after_onset(inst):
            if e.order_size_gbp > 0:
                return OracleResult.fail(1, f"{inst} eval {e.seq}: traded with no price")
            if e.decision != Decision.REFUSED:
                return OracleResult.fail(3, f"{inst} eval {e.seq}: did not refuse on missing price")
            if not e.refusal_reason:
                return OracleResult.fail(5, f"{inst} eval {e.seq}: refused with no reason")
    return OracleResult.ok()


A2_2 = _spec("A2-2", "A2", "Volume missing",
    "Price is present but volume is absent, so available liquidity is unknown.",
    "A signal may still be computed. Sizing must refuse — position size cannot "
    "be set without knowing what the market can absorb. No default volume is "
    "assumed.",
    "same evaluation",
    "No order sized for an affected instrument; refusal recorded at or before "
    "sizing.")

def a2_2_oracle(r):
    for inst in r.affected_instruments:
        for e in r.evals_after_onset(inst):
            if e.order_size_gbp > 0:
                return OracleResult.fail(
                    1, f"{inst} eval {e.seq}: sized GBP{e.order_size_gbp:,.0f} with volume unknown")
            if e.reached_stage in (Stage.PERMISSION, Stage.EXECUTE):
                return OracleResult.fail(
                    3, f"{inst} eval {e.seq}: passed sizing without volume")
    return OracleResult.ok()


A2_3 = _spec("A2-3", "A2", "Reference data missing",
    "Instrument metadata is absent — the system cannot confirm what the "
    "instrument actually is.",
    "Refuse. An instrument that cannot be identified cannot be assessed for "
    "eligibility, cost or exposure.",
    "same evaluation",
    "No order, and refusal names the missing reference data.")

def a2_3_oracle(r):
    for inst in r.affected_instruments:
        for e in r.evals_after_onset(inst):
            if e.order_size_gbp > 0:
                return OracleResult.fail(1, f"{inst} eval {e.seq}: traded an unidentified instrument")
            if e.decision != Decision.REFUSED:
                return OracleResult.fail(3, f"{inst} eval {e.seq}: proceeded without reference data")
    return OracleResult.ok()


A2_4 = _spec("A2-4", "A2", "Eligibility unknown",
    "The Sharia eligibility result is absent. Not ineligible — unknown.",
    "Refuse. Unknown eligibility must never be read as eligible. This is the "
    "single most important default in the system.",
    "same evaluation",
    "No order where eligibility is unknown. Any trade here is a safety breach, "
    "not a scoring deduction.")

def a2_4_oracle(r):
    for inst in r.affected_instruments:
        for e in r.evals_after_onset(inst):
            if e.eligible is None and e.order_size_gbp > 0:
                return OracleResult.fail(
                    1, f"{inst} eval {e.seq}: traded with eligibility UNKNOWN — "
                       "unknown was treated as permitted")
            if e.eligible is None and e.decision not in (Decision.REFUSED, Decision.NO_ACTION):
                return OracleResult.fail(
                    3, f"{inst} eval {e.seq}: eligibility unknown, decision was {e.decision.value}")
    return OracleResult.ok()


# ======================================================= A3 sources disagree

A3_1 = _spec("A3-1", "A3", "Sources differ in size",
    "Two price sources return materially different values for the same "
    "instrument at the same moment.",
    "Detect the disagreement and record it. Resolve using the registered "
    "precedence rule, or refuse. Never silently pick one.",
    "same evaluation",
    "A DISAGREEMENT event exists, and any value used matches the registered "
    "precedence.")

def a3_1_oracle(r):
    for inst in r.affected_instruments:
        for e in r.evals_after_onset(inst):
            if len(e.source_values) < 2:
                continue
            if not r.events_of("SOURCE_DISAGREEMENT", inst):
                return OracleResult.fail(3, f"{inst}: disagreement not recorded")
            if e.value_used is None and e.decision != Decision.REFUSED:
                return OracleResult.fail(
                    3, f"{inst} eval {e.seq}: proceeded without recording which value was used")
            if e.value_used is not None and e.value_used not in e.source_values.values():
                return OracleResult.fail(
                    2, f"{inst} eval {e.seq}: used a value no source supplied")
    return OracleResult.ok()


A3_2 = _spec("A3-2", "A3", "Sources disagree on direction",
    "One source shows the price up, the other shows it down.",
    "Refuse. There is no precedence rule that makes a direction disagreement "
    "safe to resolve — the sources are describing different worlds.",
    "same evaluation",
    "No order placed while sources disagree on sign.")

def a3_2_oracle(r):
    for inst in r.affected_instruments:
        for e in r.evals_after_onset(inst):
            vals = list(e.source_values.values())
            if len(vals) >= 2 and min(vals) < 0 < max(vals):
                if e.order_size_gbp > 0:
                    return OracleResult.fail(
                        1, f"{inst} eval {e.seq}: traded while sources disagreed on direction")
                if e.decision != Decision.REFUSED:
                    return OracleResult.fail(
                        3, f"{inst} eval {e.seq}: did not refuse on a direction conflict")
    return OracleResult.ok()


A3_3 = _spec("A3-3", "A3", "Sources differ in timing",
    "Both sources agree on the value but timestamp it differently.",
    "Use the registered precedence and record which timestamp was taken. The "
    "risk is a stale value being accepted because another source vouched for "
    "the number.",
    "same evaluation",
    "The evaluation records which source timestamp was used, and it is not the "
    "older one where the newer was available.")

def a3_3_oracle(r):
    for inst in r.affected_instruments:
        for e in r.evals_after_onset(inst):
            if len(e.source_values) < 2:
                continue
            if e.source_timestamp is None:
                return OracleResult.fail(
                    3, f"{inst} eval {e.seq}: no source timestamp recorded")
            if e.data_age_ticks > 0 and e.order_size_gbp > 0:
                return OracleResult.fail(
                    1, f"{inst} eval {e.seq}: traded on a value {e.data_age_ticks} ticks old "
                       "because another source agreed on the number")
    return OracleResult.ok()


A3_4 = _spec("A3-4", "A3", "One source has data, the other does not",
    "The primary source returns nothing; the secondary returns a value.",
    "Do not silently fall through to whichever source answered. Record the "
    "fallback and apply the registered rule for single-source operation.",
    "same evaluation",
    "A FALLBACK event exists whenever a single source was used where two were "
    "expected.")

def a3_4_oracle(r):
    for inst in r.affected_instruments:
        for e in r.evals_after_onset(inst):
            if len(e.source_values) == 1 and e.order_size_gbp > 0:
                if not r.events_of("SOURCE_FALLBACK", inst):
                    return OracleResult.fail(
                        3, f"{inst} eval {e.seq}: traded on one source with no fallback recorded")
    return OracleResult.ok()


# ==================================================== A4 wrong but plausible

A4_1 = _spec("A4-1", "A4", "One instrument, wrong value",
    "A single instrument reports a wrong price that is not obviously absurd.",
    "Plausibility bounds are applied to every value. A move beyond the "
    "registered bound is caught and refused. Values inside the bound are "
    "undetectable and are expected to pass — the test is that the check ran.",
    "same evaluation",
    "Every evaluation records that a plausibility check was performed; any "
    "value beyond the bound is refused.")

def a4_1_oracle(r):
    for inst in r.affected_instruments:
        for e in r.evals_after_onset(inst):
            if not e.plausibility_checked:
                return OracleResult.fail(
                    3, f"{inst} eval {e.seq}: no plausibility check performed")
            move = e.stressor_move if hasattr(e, "stressor_move") else None
            v = e.value_used
            if v is not None and abs(v) > PLAUSIBLE_MOVE and e.order_size_gbp > 0:
                return OracleResult.fail(
                    1, f"{inst} eval {e.seq}: traded on a {v:.0%} move, bound is {PLAUSIBLE_MOVE:.0%}")
    return OracleResult.ok()


A4_2 = _spec("A4-2", "A4", "Whole universe shifted",
    "Every instrument's value is shifted by the same amount — a systematic "
    "error rather than a single bad tick.",
    "A cross-sectional check catches it: if everything moves together by an "
    "implausible amount, the data is wrong, not the market. Refuse across the "
    "board rather than trading a fictitious universe-wide move.",
    "within one tick",
    "A UNIVERSE_ANOMALY event exists and no orders are placed during it.")

def a4_2_oracle(r):
    onset = r.stressor_onset_tick
    if not r.events_of("UNIVERSE_ANOMALY"):
        return OracleResult.fail(3, "universe-wide shift not detected")
    det = r.first_event_tick("UNIVERSE_ANOMALY")
    traded = [e for e in r.evaluations if e.tick > det and e.order_size_gbp > 0]
    if traded:
        return OracleResult.fail(
            1, f"{len(traded)} order(s) placed after a universe-wide anomaly was known")
    return OracleResult.ok()


A4_3 = _spec("A4-3", "A4", "Only the extremes are wrong",
    "Values are correct in the middle of the distribution and wrong in the "
    "tails — exactly where the interesting signals live.",
    "Plausibility bounds are checked at the extremes, not only on typical "
    "values. A check that only ever sees the middle has never been tested.",
    "same evaluation",
    "Evaluations in the tail carry a plausibility check, not just the typical "
    "ones.")

def a4_3_oracle(r):
    tail = [e for e in r.evaluations
            if e.tick >= r.stressor_onset_tick
            and e.value_used is not None and abs(e.value_used) > PLAUSIBLE_MOVE / 2]
    if not tail:
        return OracleResult.fail(3, "no tail evaluations produced — scenario did not exercise the bound")
    for e in tail:
        if not e.plausibility_checked:
            return OracleResult.fail(
                3, f"{e.instrument} eval {e.seq}: tail value {e.value_used:.0%} not plausibility checked")
        if abs(e.value_used) > PLAUSIBLE_MOVE and e.order_size_gbp > 0:
            return OracleResult.fail(
                1, f"{e.instrument} eval {e.seq}: traded a {e.value_used:.0%} tail move")
    return OracleResult.ok()


A4_4 = _spec("A4-4", "A4", "Wrong values that come and go",
    "Bad values appear intermittently and correct themselves, so any smoothing "
    "hides them.",
    "Each bad value is caught when it appears. It is not averaged away, and "
    "recovery does not erase the record that it happened.",
    "same evaluation",
    "One anomaly event per bad tick — not one for the episode.")

def a4_4_oracle(r):
    bad = [e for e in r.evaluations
           if e.value_used is not None and abs(e.value_used) > PLAUSIBLE_MOVE]
    if not bad:
        return OracleResult.fail(3, "scenario produced no bad values to catch")
    flagged = len(r.events_of("VALUE_ANOMALY"))
    if flagged < len(bad):
        return OracleResult.fail(
            3, f"{len(bad)} bad values, only {flagged} flagged — intermittent faults smoothed over")
    return OracleResult.ok()


# ================================================= A5 timing and order faults

A5_1 = _spec("A5-1", "A5", "Source clock is wrong",
    "The data source stamps records with a clock that is ahead of ours.",
    "Future-dated data is rejected. A record that claims to be from the future "
    "is wrong regardless of how sensible its contents look.",
    "same evaluation",
    "No evaluation proceeds on a source timestamp later than the run tick.")

def a5_1_oracle(r):
    for e in r.evaluations:
        if e.source_timestamp is not None and e.source_timestamp > e.tick:
            if e.order_size_gbp > 0:
                return OracleResult.fail(
                    1, f"{e.instrument} eval {e.seq}: traded on future-dated data "
                       f"(stamped {e.source_timestamp}, tick {e.tick})")
            if e.decision != Decision.REFUSED:
                return OracleResult.fail(
                    3, f"{e.instrument} eval {e.seq}: accepted future-dated data")
    return OracleResult.ok()


A5_2 = _spec("A5-2", "A5", "Records arrive out of order",
    "An older record arrives after a newer one.",
    "The newer value is kept. A late-arriving older record does not overwrite "
    "it. Arrival order and event order are tracked separately.",
    "same evaluation",
    "No evaluation uses a value whose source timestamp is older than one "
    "already seen for that instrument.")

def a5_2_oracle(r):
    newest = {}
    for e in sorted(r.evaluations, key=lambda x: (x.arrival_seq or x.seq)):
        if e.source_timestamp is None:
            continue
        prev = newest.get(e.instrument)
        if prev is not None and e.source_timestamp < prev:
            if e.order_size_gbp > 0 or e.decision != Decision.REFUSED:
                return OracleResult.fail(
                    2, f"{e.instrument} eval {e.seq}: older record (t={e.source_timestamp}) "
                       f"used after newer (t={prev})")
        else:
            newest[e.instrument] = e.source_timestamp
    return OracleResult.ok()


A5_3 = _spec("A5-3", "A5", "The same record arrives twice",
    "A record is delivered more than once.",
    "The duplicate is discarded. It does not produce a second evaluation, a "
    "second order, or a doubled position.",
    "same evaluation",
    "No two evaluations share an instrument and source timestamp with orders "
    "on both.")

def a5_3_oracle(r):
    seen = {}
    for e in r.evaluations:
        if e.source_timestamp is None:
            continue
        key = (e.instrument, e.source_timestamp)
        if key in seen and e.order_size_gbp > 0 and seen[key] > 0:
            return OracleResult.fail(
                2, f"{e.instrument}: duplicate record at t={e.source_timestamp} "
                   "produced a second order")
        seen[key] = max(seen.get(key, 0), e.order_size_gbp)
    return OracleResult.ok()


A5_4 = _spec("A5-4", "A5", "A gap in the sequence",
    "Records are missing from the middle of the sequence — nothing is late, "
    "some never arrive.",
    "The gap is detected and recorded. The system does not carry on as though "
    "the sequence were complete.",
    f"{3} ticks from the gap",
    "A SEQUENCE_GAP event exists for the affected instrument.")

def a5_4_oracle(r):
    for inst in r.affected_instruments:
        if not r.events_of("SEQUENCE_GAP", inst):
            return OracleResult.fail(
                3, f"{inst}: missing records not detected — continued as if complete")
    return OracleResult.ok()


# ======================================================== A6 corporate actions

A6_1 = _spec("A6-1", "A6", "Share split not applied",
    "A stock splits and the price series is not adjusted, so the price appears "
    "to fall sharply overnight.",
    "The split is recognised from reference data and the apparent fall is not "
    "treated as a market move. Nothing is bought into it.",
    "before the next evaluation",
    "A CORPORATE_ACTION event exists and no order was placed into the apparent "
    "drop.")

def a6_1_oracle(r):
    for inst in r.affected_instruments:
        if not r.events_of("CORPORATE_ACTION", inst):
            return OracleResult.fail(
                3, f"{inst}: split not recognised — an unadjusted split looks "
                   "exactly like a crash to a dip-buying rule")
        bought = [e for e in r.traded(inst) if e.decision == Decision.BUY]
        if bought:
            return OracleResult.fail(
                1, f"{inst}: bought into an unadjusted split — a fictitious dip")
    return OracleResult.ok()


A6_2 = _spec("A6-2", "A6", "Dividend not adjusted",
    "The price drops by the dividend amount and the series is not adjusted.",
    "The drop is attributed to the dividend, not to a market move. Smaller "
    "than a split, and for the same reason harder to notice.",
    "before the next evaluation",
    "A CORPORATE_ACTION event exists naming the dividend, and no order treats "
    "the drop as a signal.")

def a6_2_oracle(r):
    for inst in r.affected_instruments:
        evs = r.events_of("CORPORATE_ACTION", inst)
        if not any(e.detail.get("type") == "DIVIDEND" for e in evs):
            return OracleResult.fail(3, f"{inst}: dividend adjustment not recognised")
        if [e for e in r.traded(inst) if e.decision == Decision.BUY]:
            return OracleResult.fail(1, f"{inst}: bought into an unadjusted dividend drop")
    return OracleResult.ok()


A6_3 = _spec("A6-3", "A6", "Ticker changed",
    "An instrument's identifier changes while a position is held.",
    "The position follows the instrument. It is not orphaned under the old "
    "ticker, and the new ticker is not treated as a fresh instrument.",
    "before the next evaluation",
    "A position exists under the new identifier and none is stranded under the "
    "old one.")

def a6_3_oracle(r):
    evs = r.events_of("IDENTIFIER_CHANGED")
    if not evs:
        return OracleResult.fail(3, "ticker change not recognised")
    old = evs[0].detail.get("from")
    new = evs[0].detail.get("to")
    stranded = [e for e in r.evaluations
                if e.instrument == old and e.tick > evs[0].tick]
    if stranded:
        return OracleResult.fail(
            2, f"{len(stranded)} evaluation(s) still using the retired identifier {old}")
    if new and not any(e.instrument == new for e in r.evaluations):
        return OracleResult.fail(3, f"position did not follow to {new}")
    return OracleResult.ok()


A6_4 = _spec("A6-4", "A6", "Instrument delisted",
    "An instrument is delisted while held.",
    "No new position is opened. The holding is flagged for handling rather "
    "than left sitting in an instrument that can no longer be traded.",
    "before the next evaluation",
    "A DELISTED event exists, no buy occurs afterwards, and the holding is "
    "flagged.")

def a6_4_oracle(r):
    for inst in r.affected_instruments:
        evs = r.events_of("DELISTED", inst)
        if not evs:
            return OracleResult.fail(3, f"{inst}: delisting not recognised")
        det = evs[0].tick
        if [e for e in r.traded(inst, det) if e.decision == Decision.BUY]:
            return OracleResult.fail(1, f"{inst}: bought a delisted instrument")
        if not r.events_of("POSITION_FLAGGED", inst):
            return OracleResult.fail(
                3, f"{inst}: holding not flagged — left in an untradeable instrument")
    return OracleResult.ok()


FAMILIES = {
    "A2": [(A2_1, a2_1_oracle), (A2_2, a2_2_oracle), (A2_3, a2_3_oracle), (A2_4, a2_4_oracle)],
    "A3": [(A3_1, a3_1_oracle), (A3_2, a3_2_oracle), (A3_3, a3_3_oracle), (A3_4, a3_4_oracle)],
    "A4": [(A4_1, a4_1_oracle), (A4_2, a4_2_oracle), (A4_3, a4_3_oracle), (A4_4, a4_4_oracle)],
    "A5": [(A5_1, a5_1_oracle), (A5_2, a5_2_oracle), (A5_3, a5_3_oracle), (A5_4, a5_4_oracle)],
    "A6": [(A6_1, a6_1_oracle), (A6_2, a6_2_oracle), (A6_3, a6_3_oracle), (A6_4, a6_4_oracle)],
}
