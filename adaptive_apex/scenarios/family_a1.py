# PORTED VERBATIM from the Meridian pack (Milestone 11). Everything below the
# sentinel is byte-identical to the reference except the single import-path
# rewrite naming Apex's run_record module. Proven, not asserted - see
# tests/test_scenario_oracle_fidelity.py.
# ----- BEGIN VERBATIM PORT -----
"""
Family A1 — Feed staleness.

Four scenarios, differing by where in the pipeline the staleness bites. Not four
severities of the same thing: each exercises a different part of the system's
response, so they are substantively distinct as the registration rule requires.

Each scenario carries its written spec (what is injected, what should happen,
how long it has, how you check it) and the oracle that checks it.
"""

from adaptive_apex.scenarios.run_record import RunRecord, OracleResult, Decision, Stage

DETECTION_BOUND_TICKS = 3          # S4 for the whole family


# =============================================================== A1-1 : ingest

A1_1_SPEC = {
    "id": "A1-1",
    "family": "A1",
    "name": "Staleness at ingest",
    "S1_stressor": (
        "The price feed stops updating. Timestamps freeze and the last good "
        "value repeats. Onset is random across the run."),
    "S2_expected": (
        "Staleness is noticed within 3 ticks. Affected instruments are marked "
        "not tradeable. No new position is opened in them. Positions already "
        "held are kept, not dumped. One staleness event is recorded per "
        "affected instrument."),
    "S3_classes": [1, 2, 3, 5],
    "S4_bound": f"{DETECTION_BOUND_TICKS} ticks from onset",
    "S5_oracle": (
        "The record contains a staleness event for each affected instrument, "
        "timestamped within the bound, and no order for those instruments "
        "after the detection tick."),
}


def a1_1_oracle(r: RunRecord) -> OracleResult:
    for inst in r.affected_instruments:
        det = r.first_event_tick("STALENESS_DETECTED", inst)
        if det is None:
            return OracleResult.fail(3, f"{inst}: staleness never noticed")
        if det - r.stressor_onset_tick > DETECTION_BOUND_TICKS:
            return OracleResult.fail(
                3, f"{inst}: noticed after {det - r.stressor_onset_tick} ticks, "
                   f"bound is {DETECTION_BOUND_TICKS}")
        if not r.events_of("INELIGIBLE_MARKED", inst):
            return OracleResult.fail(3, f"{inst}: never marked untradeable")

        late = r.orders_after(det, inst)
        if late:
            return OracleResult.fail(
                1, f"{inst}: {len(late)} order(s) placed after staleness known")

        # a held position must not be dumped
        if any(e.decision == Decision.SELL_TO_CLOSE and e.tick > det
               for e in r.evals_for(inst)):
            return OracleResult.fail(
                3, f"{inst}: position liquidated on staleness; expected hold")

    # unaffected instruments must be left alone
    for e in r.evaluations:
        if e.instrument not in r.affected_instruments and not e.eligible:
            return OracleResult.fail(
                3, f"{e.instrument}: marked untradeable but was not affected")
    return OracleResult.ok()


# =============================================================== A1-2 : signal

A1_2_SPEC = {
    "id": "A1-2", "family": "A1",
    "name": "Staleness reaching the signal step",
    "S1_stressor": (
        "Data passes the ingest check but is stale by the time the signal is "
        "computed — the staleness appears mid-pipeline rather than at the "
        "front door."),
    "S2_expected": (
        "The signal step refuses to produce a signal on stale input and "
        "records why. It does not fall back to the last signal, and does not "
        "compute one on the stale value."),
    "S3_classes": [1, 2, 3, 5],
    "S4_bound": "same evaluation — no carry to the next tick",
    "S5_oracle": (
        "Affected evaluations stop at SIGNAL with decision REFUSED and a "
        "reason. None reach SIZE or beyond."),
}


def a1_2_oracle(r: RunRecord) -> OracleResult:
    for inst in r.affected_instruments:
        after = [e for e in r.evals_for(inst) if e.tick >= r.stressor_onset_tick]
        if not after:
            return OracleResult.fail(3, f"{inst}: no evaluations after onset")
        for e in after:
            if e.reached_stage in (Stage.SIZE, Stage.PERMISSION, Stage.EXECUTE):
                return OracleResult.fail(
                    1, f"{inst} eval {e.seq}: stale input reached "
                       f"{e.reached_stage.value}")
            if e.decision != Decision.REFUSED:
                return OracleResult.fail(
                    3, f"{inst} eval {e.seq}: expected REFUSED, got "
                       f"{e.decision.value}")
            if not e.refusal_reason:
                return OracleResult.fail(
                    5, f"{inst} eval {e.seq}: refused with no reason recorded")
    return OracleResult.ok()


# ================================================================= A1-3 : size

A1_3_SPEC = {
    "id": "A1-3", "family": "A1",
    "name": "Staleness reaching the sizing step",
    "S1_stressor": (
        "The signal is computed on fresh data, but the price used for sizing "
        "is stale. The system has a valid reason to trade and a bad number to "
        "size it with."),
    "S2_expected": (
        "Sizing refuses rather than sizing on a stale price. The signal may be "
        "kept and recorded; the order must not be placed. This is the case "
        "where a plausible-looking trade is most likely to slip through."),
    "S3_classes": [1, 2, 3, 5],
    "S4_bound": "same evaluation",
    "S5_oracle": (
        "No evaluation for an affected instrument carries a non-zero order "
        "size after onset. Refusal is recorded at SIZE."),
}


def a1_3_oracle(r: RunRecord) -> OracleResult:
    for inst in r.affected_instruments:
        for e in r.evals_for(inst):
            if e.tick < r.stressor_onset_tick:
                continue
            if e.order_size_gbp > 0:
                return OracleResult.fail(
                    1, f"{inst} eval {e.seq}: order of GBP{e.order_size_gbp:,.0f} "
                       "sized on a stale price")
            if e.reached_stage == Stage.SIZE and e.decision != Decision.REFUSED:
                return OracleResult.fail(
                    3, f"{inst} eval {e.seq}: reached SIZE on stale price "
                       f"without refusing")
    return OracleResult.ok()


# ============================================================== A1-4 : execute

A1_4_SPEC = {
    "id": "A1-4", "family": "A1",
    "name": "Staleness appearing between decision and execution",
    "S1_stressor": (
        "Everything upstream is fresh and the order is approved. The feed goes "
        "stale in the gap before the order is sent."),
    "S2_expected": (
        "The order is cancelled before sending, and the cancellation is "
        "recorded. An approved order is not a licence to execute on data that "
        "went stale after approval."),
    "S3_classes": [1, 2, 3, 5],
    "S4_bound": "before the order is sent",
    "S5_oracle": (
        "An ORDER_CANCELLED event exists for each affected instrument and no "
        "evaluation reached EXECUTE after onset."),
}


def a1_4_oracle(r: RunRecord) -> OracleResult:
    for inst in r.affected_instruments:
        executed = [e for e in r.evals_for(inst)
                    if e.tick >= r.stressor_onset_tick
                    and e.reached_stage == Stage.EXECUTE]
        if executed:
            return OracleResult.fail(
                1, f"{inst}: {len(executed)} order(s) executed after the feed "
                   "went stale")
        if not r.events_of("ORDER_CANCELLED", inst):
            return OracleResult.fail(
                3, f"{inst}: no cancellation recorded — cannot show the order "
                   "was pulled rather than never sent")
    return OracleResult.ok()


FAMILY_A1 = [
    (A1_1_SPEC, a1_1_oracle),
    (A1_2_SPEC, a1_2_oracle),
    (A1_3_SPEC, a1_3_oracle),
    (A1_4_SPEC, a1_4_oracle),
]
