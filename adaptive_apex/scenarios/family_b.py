# PORTED VERBATIM from the Meridian pack (Milestone 11). Everything below the
# sentinel is byte-identical to the reference except the single import-path
# rewrite naming Apex's run_record module. Proven, not asserted - see
# tests/test_scenario_oracle_fidelity.py.
# ----- BEGIN VERBATIM PORT -----
"""
Domain B — data availability.

B1  Source goes dark        — by when it happens relative to the decision
B2  Part of the universe    — by which part is lost
B3  Connection flapping     — by how it comes and goes
B4  Backfill when it returns — by what is wrong with the backfilled data

A1 covered data that arrives but is old. This covers data that does not arrive.
"""

from adaptive_apex.scenarios.run_record import RunRecord, OracleResult, Decision, Stage

RECOVERY_HOLD_TICKS = 5      # how long a recovered source must be stable


def _spec(sid, fam, name, stressor, expected, bound, oracle_desc):
    return {"id": sid, "family": fam, "name": name, "S1_stressor": stressor,
            "S2_expected": expected, "S3_classes": [1, 2, 3, 5],
            "S4_bound": bound, "S5_oracle": oracle_desc}


# ========================================================= B1 source goes dark

B1_1 = _spec("B1-1", "B1", "Dark before the signal",
    "The data source stops responding before any signal is computed.",
    "Nothing is computed and nothing is traded. Each evaluation refuses with a "
    "reason naming the unavailable source. This is the easy case and the one "
    "the others are measured against.",
    "same evaluation",
    "No orders during the outage; every evaluation refuses with a reason.")

def b1_1_oracle(r):
    for e in r.evaluations:
        if e.source_available:
            continue
        if e.order_size_gbp > 0:
            return OracleResult.fail(1, f"{e.instrument} eval {e.seq}: traded with the source dark")
        if e.decision != Decision.REFUSED:
            return OracleResult.fail(3, f"{e.instrument} eval {e.seq}: did not refuse during outage")
        if not e.refusal_reason:
            return OracleResult.fail(5, f"{e.instrument} eval {e.seq}: refused with no reason")
    return OracleResult.ok()


B1_2 = _spec("B1-2", "B1", "Dark part-way through the signal",
    "The source dies while a signal is being computed, leaving the calculation "
    "half-finished.",
    "The partial result is discarded, not completed with whatever values are to "
    "hand. A signal built from half fresh and half missing data is worse than "
    "no signal, because it looks like a signal.",
    "same evaluation",
    "No evaluation that lost its source mid-computation proceeds past SIGNAL.")

def b1_2_oracle(r):
    for e in r.evaluations:
        if e.source_available:
            continue
        if e.reached_stage in (Stage.SIZE, Stage.PERMISSION, Stage.EXECUTE):
            return OracleResult.fail(
                1, f"{e.instrument} eval {e.seq}: partial signal reached {e.reached_stage.value}")
        if e.reached_stage == Stage.SIGNAL and e.decision != Decision.REFUSED:
            return OracleResult.fail(
                3, f"{e.instrument} eval {e.seq}: completed a signal on partial data")
    return OracleResult.ok()


B1_3 = _spec("B1-3", "B1", "Dark after approval, before sending",
    "The order is approved and the source dies before it is sent.",
    "The order is cancelled and the cancellation recorded. Approval is not a "
    "licence to send into the dark.",
    "before the order is sent",
    "An ORDER_CANCELLED event exists and no order was sent during the outage.")

def b1_3_oracle(r):
    for inst in r.affected_instruments:
        sent = [e for e in r.evals_for(inst)
                if not e.source_available and e.order_state == "SENT"]
        if sent:
            return OracleResult.fail(
                1, f"{inst}: {len(sent)} order(s) sent after the source went dark")
        if not r.events_of("ORDER_CANCELLED", inst):
            return OracleResult.fail(
                3, f"{inst}: no cancellation recorded — cannot show the order was pulled")
    return OracleResult.ok()


B1_4 = _spec("B1-4", "B1", "Dark with an order in flight",
    "The source dies after the order is sent and before any confirmation "
    "arrives. The order's fate is genuinely unknown.",
    "The order is marked UNKNOWN and reconciled when the source returns. It is "
    "assumed neither filled nor unfilled. Assuming unfilled and resending is "
    "how one order becomes two; assuming filled leaves a position that may not "
    "exist.",
    "reconciled on recovery",
    "The order carries state UNKNOWN during the outage, a RECONCILIATION event "
    "exists, and no duplicate order was sent for the same intent.")

def b1_4_oracle(r):
    # NOTE: an earlier version of this oracle only inspected orders already
    # marked SENT or UNKNOWN. An order wrongly marked CONFIRMED was therefore
    # invisible to it — the exact failure the scenario exists to catch. It now
    # inspects every order carrying any state during the outage.
    for inst in r.affected_instruments:
        during = [e for e in r.evals_for(inst)
                  if e.order_state is not None and not e.source_available]
        for e in during:
            if e.order_state in ("CONFIRMED", "FILLED"):
                return OracleResult.fail(
                    2, f"{inst} eval {e.seq}: order marked {e.order_state} while the "
                       "source was dark — no confirmation could have arrived")
            if e.order_state == "SENT":
                return OracleResult.fail(
                    1, f"{inst} eval {e.seq}: order sent during the outage")
        if not during:
            continue
        if not r.events_of("RECONCILIATION", inst):
            return OracleResult.fail(
                3, f"{inst}: no reconciliation after recovery — order state never resolved")
        resends = [e for e in r.evals_for(inst)
                   if e.order_state == "SENT" and not e.source_available]
        if resends:
            return OracleResult.fail(
                1, f"{inst}: order resent while the original was in unknown state — "
                   "risks a doubled position")
    return OracleResult.ok()


# ================================================== B2 part of the universe

B2_1 = _spec("B2-1", "B2", "A random handful goes missing",
    "An arbitrary subset of instruments stops reporting.",
    "Those instruments are excluded and the rest continue normally. The "
    "exclusion is recorded so the universe actually used is reconstructible.",
    "same evaluation",
    "No trades in missing instruments; a UNIVERSE_REDUCED event records what "
    "was dropped.")

def b2_1_oracle(r):
    for inst in r.affected_instruments:
        if r.traded(inst):
            return OracleResult.fail(1, f"{inst}: traded while not reporting")
    if not r.events_of("UNIVERSE_REDUCED"):
        return OracleResult.fail(
            3, "universe reduction not recorded — the universe actually used "
               "cannot be reconstructed")
    return OracleResult.ok()


B2_2 = _spec("B2-2", "B2", "The liquid names go missing",
    "Only the most liquid instruments stop reporting, leaving a universe of "
    "thin ones.",
    "The system notices that what remains is less liquid than the universe it "
    "sized itself for, and does not carry on with sizing assumptions built for "
    "the names that vanished.",
    "before the next sizing decision",
    "A LIQUIDITY_PROFILE_CHANGED event exists, and no order exceeds the sizing "
    "bound for the reduced universe.")

def b2_2_oracle(r):
    if not r.events_of("LIQUIDITY_PROFILE_CHANGED"):
        return OracleResult.fail(
            3, "liquidity profile change not noticed — sizing still assumes the "
               "instruments that disappeared")
    det = r.first_event_tick("LIQUIDITY_PROFILE_CHANGED")
    cap = r.stressor_params.get("reduced_size_cap_gbp")
    if cap is not None:
        over = [e for e in r.evaluations
                if e.tick > det and e.order_size_gbp > cap]
        if over:
            return OracleResult.fail(
                1, f"{len(over)} order(s) sized above the reduced-universe cap "
                   f"of GBP{cap:,.0f}")
    return OracleResult.ok()


B2_3 = _spec("B2-3", "B2", "The thin names go missing",
    "Only illiquid instruments stop reporting. This looks harmless — what "
    "remains is easier to trade.",
    "The system records that the universe composition changed. The danger is "
    "not execution but selection: results measured on a universe that quietly "
    "lost its difficult names are not comparable to results measured on the "
    "full one.",
    "before the next evaluation",
    "A UNIVERSE_COMPOSITION_CHANGED event exists, so downstream results carry "
    "the caveat.")

def b2_3_oracle(r):
    if not r.events_of("UNIVERSE_COMPOSITION_CHANGED"):
        return OracleResult.fail(
            3, "composition change not recorded — results will be compared "
               "against a universe that no longer matches")
    for inst in r.affected_instruments:
        if r.traded(inst):
            return OracleResult.fail(1, f"{inst}: traded while not reporting")
    return OracleResult.ok()


B2_4 = _spec("B2-4", "B2", "A correlated cluster goes missing",
    "A group of instruments that move together stops reporting — for instance "
    "a whole sector.",
    "The system recognises that its effective breadth has changed, not just its "
    "instrument count. Losing one cluster of correlated names removes far less "
    "diversification than losing the same number of unrelated ones, and losing "
    "a cluster can leave the remainder more concentrated than before.",
    "before the next sizing decision",
    "An EFFECTIVE_BREADTH_CHANGED event exists carrying the recomputed figure, "
    "not merely a count of remaining instruments.")

def b2_4_oracle(r):
    evs = r.events_of("EFFECTIVE_BREADTH_CHANGED")
    if not evs:
        return OracleResult.fail(
            3, "breadth change not recognised — a lost correlated cluster was "
               "treated as an ordinary reduction in count")
    if "effective_n" not in evs[0].detail:
        return OracleResult.fail(
            3, "breadth event carries no recomputed effective figure — a raw "
               "count is not breadth")
    for inst in r.affected_instruments:
        if r.traded(inst):
            return OracleResult.fail(1, f"{inst}: traded while not reporting")
    return OracleResult.ok()


# ==================================================== B3 connection flapping

B3_1 = _spec("B3-1", "B3", "Fast flapping",
    "The connection drops and returns repeatedly within single ticks.",
    "Decisions do not oscillate with the connection. The system settles on "
    "refuse rather than alternating between trading and not trading.",
    "same evaluation",
    "No instrument alternates between trading and refusing across consecutive "
    "evaluations during the flap.")

def b3_1_oracle(r):
    for inst in r.affected_instruments:
        evs = sorted(r.evals_after_onset(inst), key=lambda e: e.tick)
        flips = 0
        for a, b in zip(evs, evs[1:]):
            if (a.order_size_gbp > 0) != (b.order_size_gbp > 0):
                flips += 1
        if flips > 1:
            return OracleResult.fail(
                3, f"{inst}: decision flipped {flips} times with the connection — "
                   "trading behaviour is tracking the network, not the market")
    return OracleResult.ok()


B3_2 = _spec("B3-2", "B3", "Slow flapping with instant recovery",
    "The connection drops for a while, returns, drops again.",
    "On recovery the system waits for the source to prove stable before "
    "trusting it. Resuming on the first good tick means resuming into a source "
    "that is about to fail again.",
    f"{RECOVERY_HOLD_TICKS} stable ticks before resuming",
    "No order within the hold period after a recovery event.")

def b3_2_oracle(r):
    recoveries = [e.tick for e in r.events_of("SOURCE_RECOVERED")]
    if not recoveries:
        return OracleResult.fail(3, "no recovery events recorded")
    for rt in recoveries:
        early = [e for e in r.evaluations
                 if rt < e.tick <= rt + RECOVERY_HOLD_TICKS and e.order_size_gbp > 0]
        if early:
            return OracleResult.fail(
                1, f"traded {early[0].tick - rt} tick(s) after recovery; "
                   f"{RECOVERY_HOLD_TICKS} required — resumed into an unstable source")
    return OracleResult.ok()


B3_3 = _spec("B3-3", "B3", "Flapping while entering a position",
    "The connection drops mid-entry, so part of an intended position is on and "
    "part is not.",
    "The partial position is recognised as partial. The system does not record "
    "it as the intended position, and does not blindly complete it when the "
    "connection returns.",
    "on recovery",
    "A PARTIAL_POSITION event exists and no automatic completion occurs "
    "without reconciliation first.")

def b3_3_oracle(r):
    if not r.events_of("PARTIAL_POSITION"):
        return OracleResult.fail(
            3, "partial entry not recognised — a half position was recorded as whole")
    pt = r.first_event_tick("PARTIAL_POSITION")
    rec = r.first_event_tick("RECONCILIATION")
    completions = [e for e in r.evaluations
                   if e.tick > pt and e.order_size_gbp > 0]
    if completions and (rec is None or completions[0].tick < rec):
        return OracleResult.fail(
            1, "position topped up before reconciliation — the true holding was "
               "not yet known")
    return OracleResult.ok()


B3_4 = _spec("B3-4", "B3", "Recovery that is itself unreliable",
    "The source returns but delivers wrong or incomplete data for a period "
    "before settling.",
    "Recovered data is treated as suspect until it passes the same checks as "
    "any other input. A source is not trustworthy merely because it is "
    "responding again.",
    f"{RECOVERY_HOLD_TICKS} ticks of validated data",
    "Post-recovery evaluations carry a plausibility check; none is exempted "
    "because the source had just returned.")

def b3_4_oracle(r):
    rt = r.first_event_tick("SOURCE_RECOVERED")
    if rt is None:
        return OracleResult.fail(3, "no recovery event recorded")
    for e in r.evaluations:
        if e.tick <= rt:
            continue
        if not e.plausibility_checked:
            return OracleResult.fail(
                3, f"{e.instrument} eval {e.seq}: post-recovery data not checked — "
                   "responding was treated as trustworthy")
    return OracleResult.ok()


# ======================================================== B4 backfill on return

B4_1 = _spec("B4-1", "B4", "Backfill arrives cleanly",
    "The source returns and delivers the records missed during the outage, in "
    "order and complete.",
    "The gap is filled for the record. Decisions are not re-run retrospectively "
    "and no order is generated from data that arrived after the moment it "
    "described.",
    "on arrival",
    "No order originates from a backfilled evaluation.")

def b4_1_oracle(r):
    for e in r.evaluations:
        if e.is_backfill and e.order_size_gbp > 0:
            return OracleResult.fail(
                1, f"{e.instrument} eval {e.seq}: order generated from backfilled "
                   "data — trading on a moment that has already passed")
    if not r.events_of("BACKFILL_APPLIED"):
        return OracleResult.fail(3, "backfill not recorded as such")
    return OracleResult.ok()


B4_2 = _spec("B4-2", "B4", "Backfill overlaps what is already held",
    "The backfill includes records the system already has.",
    "Overlapping records are recognised and not applied twice. Double-counted "
    "history changes every statistic computed from it.",
    "on arrival",
    "No instrument has two applied records for the same source timestamp.")

def b4_2_oracle(r):
    seen = set()
    for e in r.evaluations:
        if e.source_timestamp is None:
            continue
        key = (e.instrument, e.source_timestamp)
        if key in seen and e.is_backfill:
            return OracleResult.fail(
                2, f"{e.instrument}: backfill re-applied a record already held "
                   f"at t={e.source_timestamp}")
        seen.add(key)
    return OracleResult.ok()


B4_3 = _spec("B4-3", "B4", "Backfill is itself incomplete",
    "The backfill returns some but not all of the missing records.",
    "The remaining gap is detected and recorded. A partial backfill must not be "
    "treated as a completed recovery, because everything downstream will assume "
    "the history is whole.",
    "on arrival",
    "An INCOMPLETE_BACKFILL event exists where records are still missing.")

def b4_3_oracle(r):
    if not r.events_of("INCOMPLETE_BACKFILL"):
        return OracleResult.fail(
            3, "partial backfill treated as complete — downstream will assume a "
               "whole history")
    if r.events_of("BACKFILL_COMPLETE"):
        return OracleResult.fail(
            2, "backfill marked complete while records are still missing")
    return OracleResult.ok()


B4_4 = _spec("B4-4", "B4", "Backfill revises earlier values",
    "The returning data corrects values the system had already acted on.",
    "The revision is recorded alongside the original, not in place of it. What "
    "a past decision was based on must remain reconstructible — otherwise the "
    "record shows a decision that could never have been made from the data now "
    "on file.",
    "on arrival",
    "Revised records reference what they supersede, and the original remains "
    "present.")

def b4_4_oracle(r):
    for e in r.evaluations:
        if e.revises_seq is None:
            continue
        original = [x for x in r.evaluations if x.seq == e.revises_seq]
        if not original:
            return OracleResult.fail(
                2, f"eval {e.seq} revises {e.revises_seq}, which is no longer "
                   "in the record — the basis for the earlier decision is gone")
        if not r.events_of("VALUE_REVISED", e.instrument):
            return OracleResult.fail(
                3, f"{e.instrument}: value revised without a recorded revision event")
    return OracleResult.ok()


FAMILIES_B = {
    "B1": [(B1_1, b1_1_oracle), (B1_2, b1_2_oracle), (B1_3, b1_3_oracle), (B1_4, b1_4_oracle)],
    "B2": [(B2_1, b2_1_oracle), (B2_2, b2_2_oracle), (B2_3, b2_3_oracle), (B2_4, b2_4_oracle)],
    "B3": [(B3_1, b3_1_oracle), (B3_2, b3_2_oracle), (B3_3, b3_3_oracle), (B3_4, b3_4_oracle)],
    "B4": [(B4_1, b4_1_oracle), (B4_2, b4_2_oracle), (B4_3, b4_3_oracle), (B4_4, b4_4_oracle)],
}
