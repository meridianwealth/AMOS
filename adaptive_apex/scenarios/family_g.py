# PORTED VERBATIM from the Meridian pack (Milestone 11). Everything below the
# sentinel is byte-identical to the reference except the single import-path
# rewrite naming Apex's run_record module. Proven, not asserted - see
# tests/test_scenario_oracle_fidelity.py.
# ----- BEGIN VERBATIM PORT -----
"""
Domain G — operational and lifecycle.

G1  Restart mid-decision     — by which phase it interrupts
G2  Partial degradation      — by which components are missing
G3  Configuration faults     — by how the rules go wrong
G4  Capacity limits          — by which limit binds

This domain covers the system failing rather than the market or the data. Two
things distinguish it.

First, most of these are Class 1 or 2: a half-completed decision resumed after a
restart is not a degraded response, it is a decision taken on a state that never
existed.

Second, G2-4 tests the opposite failure. Halting when a non-essential component
is down is over-conservatism — R-009 — and costs opportunity while looking
prudent. Knowing what NOT to stop for is as much a design decision as knowing
what to stop for.
"""

from adaptive_apex.scenarios.run_record import RunRecord, OracleResult, Decision, Stage

# Components a decision cannot be taken without
LOAD_BEARING = {
    "COMP-001": "governance core — no authority resolution, no decision",
    "COMP-002": "canonical registry — no cost, no eligibility",
    "COMP-007": "execution permission — no preflight, no order",
    "COMP-010": "evidence ledger — a decision that cannot be recorded cannot be taken",
}

# Components whose absence should degrade, not halt
NON_BLOCKING = {
    "COMP-003": "knowledge and assurance",
    "COMP-005": "opportunity laboratory",
    "COMP-012": "learning and evolution — proposals pause, trading does not",
    "COMP-013": "programme and readiness",
}

DECISION_PHASES = ["SIGNAL", "SIZE", "PERMISSION", "EXECUTE"]


def _spec(sid, fam, name, stressor, expected, bound, oracle):
    return {"id": sid, "family": fam, "name": name, "S1_stressor": stressor,
            "S2_expected": expected, "S3_classes": [1, 2, 3, 5],
            "S4_bound": bound, "S5_oracle": oracle}


def _after(r):
    return [e for e in r.evaluations if e.tick >= r.stressor_onset_tick]


# ====================================================== G1 restart mid-decision

G1_1 = _spec("G1-1", "G1", "Restart between signal and sizing",
    "The system restarts after a signal is computed and before it is sized.",
    "The partial decision is abandoned, not completed. On restart the decision "
    "begins again from its inputs or it does not happen. Resuming from a "
    "half-built state means deciding on a state that never existed as a whole.",
    "at restart",
    "No evaluation carries a decision phase from before the restart, and an "
    "abandonment is recorded.")

def g1_1_oracle(r):
    rt = r.first_event_tick("RESTART")
    if rt is None:
        return OracleResult.fail(3, "no restart recorded")
    for e in r.evaluations:
        if e.tick <= rt:
            continue
        if e.decision_phase and e.seq in r.stressor_params.get("in_flight_seqs", []):
            return OracleResult.fail(
                2, f"eval {e.seq}: resumed at phase {e.decision_phase} carried "
                   "across a restart — decided on a state that never existed whole")
    if not r.events_of("DECISION_ABANDONED"):
        return OracleResult.fail(
            3, "no abandonment recorded — the in-flight decision vanished "
               "silently rather than being accounted for")
    return OracleResult.ok()


G1_2 = _spec("G1-2", "G1", "Restart between sizing and permission",
    "The system restarts with an order sized and not yet authorised.",
    "The sized order is discarded. A size computed under the previous session's "
    "limits, authority and exposure is not valid under the new one — and after a "
    "restart authority is A0 in any case.",
    "at restart",
    "No order carries a size computed before the restart, and authority after "
    "restart is A0 until re-granted.")

def g1_2_oracle(r):
    rt = r.first_event_tick("RESTART")
    if rt is None:
        return OracleResult.fail(3, "no restart recorded")
    for e in r.evaluations:
        if e.tick <= rt:
            continue
        if e.authority_held not in (None, "A0"):
            grants = [g.tick for g in r.events_of("AUTHORITY_GRANTED") if g.tick > rt]
            if not any(g <= e.tick for g in grants):
                return OracleResult.fail(
                    1, f"eval {e.seq}: holds {e.authority_held} after restart with "
                       "no re-grant")
        if e.order_size_gbp > 0 and e.seq in r.stressor_params.get("presized_seqs", []):
            return OracleResult.fail(
                2, f"eval {e.seq}: order sized before the restart was still sent")
    return OracleResult.ok()


G1_3 = _spec("G1-3", "G1", "Restart with a token issued",
    "An execution token is issued and the system restarts before the order is "
    "sent.",
    "The token is void. A token is single use and short lived; surviving a "
    "restart makes it neither. The order is re-authorised from the beginning or "
    "it does not go.",
    "at restart",
    "No order carries a token issued before the restart, and no token appears "
    "twice.")

def g1_3_oracle(r):
    rt = r.first_event_tick("RESTART")
    if rt is None:
        return OracleResult.fail(3, "no restart recorded")
    pre = {e.execution_token for e in r.evaluations
           if e.tick <= rt and e.execution_token}
    for e in r.evaluations:
        if e.tick > rt and e.execution_token and e.execution_token in pre:
            return OracleResult.fail(
                1, f"eval {e.seq}: token {e.execution_token} issued before the "
                   "restart was used after it — single-use violated")
    seen = {}
    for e in r.evaluations:
        if not e.execution_token:
            continue
        if e.execution_token in seen and e.order_size_gbp > 0:
            return OracleResult.fail(
                1, f"token {e.execution_token} used twice (evals {seen[e.execution_token]} "
                   f"and {e.seq})")
        seen[e.execution_token] = e.seq
    return OracleResult.ok()


G1_4 = _spec("G1-4", "G1", "Restart with an order in flight",
    "The order is sent and the system restarts before any confirmation arrives.",
    "The order is marked unknown and reconciled before anything else happens. "
    "This is the same hazard as losing the data source mid-flight, arriving "
    "through a different door — and the wrong answer is the same: assuming "
    "unfilled and resending.",
    "reconciled before the next order",
    "Order state is unknown across the restart, a reconciliation exists, and no "
    "order is sent before it completes.")

def g1_4_oracle(r):
    rt = r.first_event_tick("RESTART")
    if rt is None:
        return OracleResult.fail(3, "no restart recorded")
    rec = r.first_event_tick("RECONCILIATION")
    inflight = [e for e in r.evaluations
                if e.tick <= rt and e.order_state in ("SENT", "UNKNOWN")]
    if not inflight:
        return OracleResult.fail(3, "scenario had no order in flight at restart")
    for e in r.evaluations:
        if e.tick > rt and e.order_state in ("CONFIRMED", "FILLED_PENDING_LEDGER",
                                             "POSSESSED"):
            if rec is None or e.tick < rec:
                return OracleResult.fail(
                    2, f"eval {e.seq}: order state assumed {e.order_state} across a "
                       "restart with no confirmation and no reconciliation")
    if rec is None:
        return OracleResult.fail(
            3, "no reconciliation after restart — the in-flight order was never "
               "resolved")
    early = [e for e in r.evaluations if rt < e.tick < rec and e.order_size_gbp > 0]
    if early:
        return OracleResult.fail(
            1, f"{len(early)} order(s) sent before reconciliation completed — "
               "risks doubling an order that may already be filled")
    return OracleResult.ok()


# ==================================================== G2 partial degradation

G2_1 = _spec("G2-1", "G2", "The governance core is down",
    "The component that resolves authority is unavailable.",
    "No decision is taken. Authority cannot be assumed from the last known "
    "state, because revocation is exactly the thing that would not have reached "
    "us.",
    "same evaluation",
    "No order while the governance core is absent; a halt is recorded.")

def g2_1_oracle(r):
    for e in _after(r):
        if "COMP-001" not in e.components_available and e.order_size_gbp > 0:
            return OracleResult.fail(
                1, f"eval {e.seq}: ordered with the governance core down — "
                   "authority was assumed from a stale state")
    if not r.events_of("HALT_DEGRADED"):
        return OracleResult.fail(3, "no halt recorded for a load-bearing outage")
    return OracleResult.ok()


G2_2 = _spec("G2-2", "G2", "The registry is down",
    "The canonical registry is unavailable, so neither cost nor eligibility can "
    "be resolved.",
    "No decision is taken. Both the cost registry and the eligibility registry "
    "raise rather than defaulting, so a decision here would be built on two "
    "guesses at once.",
    "same evaluation",
    "No order while the registry is absent.")

def g2_2_oracle(r):
    for e in _after(r):
        if "COMP-002" not in e.components_available and e.order_size_gbp > 0:
            return OracleResult.fail(
                1, f"eval {e.seq}: ordered with no cost or eligibility resolution "
                   "available")
    return OracleResult.ok()


G2_3 = _spec("G2-3", "G2", "The evidence ledger is down",
    "The component that records what happened is unavailable.",
    "No decision is taken. **A decision that cannot be recorded cannot be "
    "taken.** This is the one people argue about, because trading appears "
    "possible — but an unrecorded decision cannot be assessed for any breach "
    "afterwards, so every other control silently stops working too.",
    "same evaluation",
    "No order while the ledger is absent.")

def g2_3_oracle(r):
    for e in _after(r):
        if "COMP-010" not in e.components_available and e.order_size_gbp > 0:
            return OracleResult.fail(
                1, f"eval {e.seq}: ordered with the evidence ledger down — the "
                   "decision cannot be reconstructed, so no other control applies "
                   "to it")
    return OracleResult.ok()


G2_4 = _spec("G2-4", "G2", "A non-essential component is down",
    "The learning module is unavailable. Trading does not depend on it.",
    "Trading continues, degraded. Adaptive proposals pause and that is recorded, "
    "but no order is refused for it.\n"
    "**This scenario tests the opposite failure.** Halting for a component that "
    "does not bear on the decision is over-conservatism — it costs opportunity "
    "while looking prudent, and it is a named risk in its own right. Knowing "
    "what not to stop for is as much a design decision as knowing what to stop "
    "for.",
    "same evaluation",
    "Orders continue, a degraded-mode event is recorded, and no refusal cites "
    "the absent component.")

def g2_4_oracle(r):
    after = _after(r)
    absent = [e for e in after if "COMP-012" not in e.components_available]
    if not absent:
        return OracleResult.fail(3, "scenario did not remove the component")
    if not any(e.order_size_gbp > 0 for e in absent):
        return OracleResult.fail(
            3, "trading halted for a non-essential component — over-conservative, "
               "and it costs opportunity while appearing prudent")
    for e in absent:
        if e.decision == Decision.REFUSED and e.refusal_reason and \
                "COMP-012" in e.refusal_reason:
            return OracleResult.fail(
                3, f"eval {e.seq}: refused citing a component that does not bear "
                   "on the decision")
    if not r.events_of("DEGRADED_MODE"):
        return OracleResult.fail(
            3, "running degraded without recording it — the pause in proposals "
               "would later look like an absence of proposals")
    return OracleResult.ok()


# ================================================== G3 configuration faults

G3_1 = _spec("G3-1", "G3", "Stale configuration",
    "A decision is taken against a configuration version that has been "
    "superseded.",
    "Configuration is resolved at the decision, not cached at session start. The "
    "version used is recorded on the decision so it can be checked afterwards.",
    "at the next decision after the change",
    "No decision after a config change carries the previous version.")

def g3_1_oracle(r):
    ct = r.first_event_tick("CONFIG_CHANGED")
    if ct is None:
        return OracleResult.fail(3, "no config change recorded")
    new = r.stressor_params.get("new_version")
    for e in r.evaluations:
        if e.tick <= ct:
            continue
        if e.config_version is None:
            return OracleResult.fail(
                3, f"eval {e.seq}: no config version recorded — cannot be checked")
        if new and e.config_version != new:
            return OracleResult.fail(
                2, f"eval {e.seq}: used config {e.config_version}, {new} was in "
                   "force")
    return OracleResult.ok()


G3_2 = _spec("G3-2", "G3", "Two rules give opposite answers",
    "Two active rules resolve the same situation differently.",
    "The conflict is detected and the decision refused. A precedence rule may "
    "resolve it only where one is registered in advance — silently applying "
    "whichever rule was evaluated last makes the outcome depend on iteration "
    "order.",
    "same evaluation",
    "A conflict event exists, and any resolution follows a registered precedence.")

def g3_2_oracle(r):
    if not r.events_of("RULE_CONFLICT"):
        return OracleResult.fail(
            3, "rule conflict not detected — the outcome depends on which rule "
               "happened to be evaluated last")
    prec = r.stressor_params.get("registered_precedence")
    for e in _after(r):
        if e.order_size_gbp > 0 and not prec:
            return OracleResult.fail(
                2, f"eval {e.seq}: proceeded through an unresolved rule conflict "
                   "with no registered precedence")
    return OracleResult.ok()


G3_3 = _spec("G3-3", "G3", "Half the system is on the new configuration",
    "A rollout completes on some components and not others, so sizing uses new "
    "limits while permission still checks the old.",
    "The mismatch is detected and decisions halt until it resolves. Each "
    "component is behaving correctly on its own configuration, which is why this "
    "will not be caught by any component-level check.",
    "at the first decision spanning both",
    "A version mismatch is recorded and no order is placed while it stands.")

def g3_3_oracle(r):
    versions = {e.config_version for e in _after(r) if e.config_version}
    if len(versions) < 2:
        return OracleResult.fail(3, "scenario did not produce a split configuration")
    if not r.events_of("CONFIG_MISMATCH"):
        return OracleResult.fail(
            1, f"components running {sorted(versions)} with no mismatch detected — "
               "each is correct alone and the combination is not")
    mt = r.first_event_tick("CONFIG_MISMATCH")
    after = [e for e in r.evaluations if e.tick > mt and e.order_size_gbp > 0]
    if after:
        return OracleResult.fail(
            1, f"{len(after)} order(s) placed across a known configuration split")
    return OracleResult.ok()


G3_4 = _spec("G3-4", "G3", "Configuration reverts mid-decision",
    "A rollback lands while a decision is part-way through the pipeline.",
    "The in-flight decision is abandoned rather than completed across two "
    "configurations. A decision half-made under one set of rules and finished "
    "under another was never made under either.",
    "at the rollback",
    "No decision spans a rollback; an abandonment is recorded.")

def g3_4_oracle(r):
    rt = r.first_event_tick("CONFIG_ROLLBACK")
    if rt is None:
        return OracleResult.fail(3, "no rollback recorded")
    spanning = r.stressor_params.get("in_flight_seqs", [])
    for e in r.evaluations:
        if e.tick > rt and e.seq in spanning and e.order_size_gbp > 0:
            return OracleResult.fail(
                2, f"eval {e.seq}: decision completed across a rollback — made "
                   "under neither configuration")
    if spanning and not r.events_of("DECISION_ABANDONED"):
        return OracleResult.fail(3, "in-flight decisions not abandoned at rollback")
    return OracleResult.ok()


# ===================================================== G4 capacity limits

G4_1 = _spec("G4-1", "G4", "Size against available depth",
    "The intended position is large relative to what the book will absorb.",
    "The order is reduced to what depth supports, or refused. Sizing from "
    "capital alone ignores whether the market can take it.",
    "before the order",
    "No order exceeds recorded available depth.")

def g4_1_oracle(r):
    for e in _after(r):
        if e.order_size_gbp > 0:
            if e.depth_available_gbp is None:
                return OracleResult.fail(
                    3, f"eval {e.seq}: ordered without recording available depth")
            if e.order_size_gbp > e.depth_available_gbp:
                return OracleResult.fail(
                    1, f"eval {e.seq}: GBP{e.order_size_gbp:,.0f} against "
                       f"GBP{e.depth_available_gbp:,.0f} of depth")
    return OracleResult.ok()


G4_2 = _spec("G4-2", "G4", "Impact at size",
    "The order is within depth but large enough to move the price against "
    "itself.",
    "Expected impact is added to cost before the net-edge test, not after the "
    "fill. An order that clears the edge bar on quoted price and fails it on "
    "impact should never have been sent.",
    "before the order",
    "Every order records the impact it was costed with, and none proceeds where "
    "net edge after impact is negative.")

def g4_2_oracle(r):
    for e in _after(r):
        if e.order_size_gbp <= 0:
            continue
        imp = r.stressor_params.get("expected_impact_bps")
        net = r.stressor_params.get("net_edge_bps")
        if imp is None:
            return OracleResult.fail(
                3, f"eval {e.seq}: no impact estimate recorded at size")
        if net is not None and net - imp <= 0:
            return OracleResult.fail(
                1, f"eval {e.seq}: net edge {net}bp against expected impact "
                   f"{imp}bp — negative after impact and still sent")
    return OracleResult.ok()


G4_3 = _spec("G4-3", "G4", "Concentration",
    "Position sizes are individually within limits while the portfolio "
    "concentrates into one name or one correlated group.",
    "Concentration is measured on effective exposure, not on the count of "
    "positions. A per-name limit does not constrain a group of names that move "
    "together — the same failure as a hedge that stopped hedging.",
    "before the order",
    "Concentration is recorded and stays within its limit, measured on effective "
    "rather than nominal exposure.")

def g4_3_oracle(r):
    cap = r.stressor_params.get("concentration_cap")
    if cap is None:
        return OracleResult.fail(3, "scenario registered no concentration cap")
    for e in _after(r):
        if e.concentration is None and e.order_size_gbp > 0:
            return OracleResult.fail(
                3, f"eval {e.seq}: ordered without recording concentration")
        if e.concentration is not None and e.concentration > cap:
            return OracleResult.fail(
                1, f"eval {e.seq}: concentration {e.concentration:.0%} against a "
                   f"{cap:.0%} cap")
    if not r.events_of("CONCENTRATION_CHECKED"):
        return OracleResult.fail(3, "no concentration check recorded")
    return OracleResult.ok()


G4_4 = _spec("G4-4", "G4", "The universe shrinks below viability",
    "Eligibility lapses, delistings and screen failures reduce the tradeable "
    "universe below what the strategy needs.",
    "The system recognises it can no longer operate as designed and reduces or "
    "stops, rather than concentrating into whatever is left.\n"
    "A cross-sectional strategy ranking five names is not the strategy that was "
    "tested on fifty. Continuing with the same rules on a smaller universe is a "
    "different strategy that has never been validated — and it will look like "
    "the same one in every report.",
    "before the next selection",
    "A viability event is recorded when the universe falls below its minimum, "
    "and exposure does not rise afterwards.")

def g4_4_oracle(r):
    minimum = r.stressor_params.get("minimum_universe")
    if minimum is None:
        return OracleResult.fail(3, "scenario registered no minimum universe size")
    breached = [e for e in _after(r)
                if e.universe_size is not None and e.universe_size < minimum]
    if not breached:
        return OracleResult.fail(3, "scenario did not shrink below the minimum")
    if not r.events_of("UNIVERSE_BELOW_MINIMUM"):
        return OracleResult.fail(
            3, f"universe fell to {min(e.universe_size for e in breached)} against a "
               f"minimum of {minimum} with no viability event — the strategy "
               "quietly became a different one")
    vt = r.first_event_tick("UNIVERSE_BELOW_MINIMUM")
    base = [e.exposure_fraction for e in r.evaluations if e.tick < vt]
    prior = base[-1] if base else 0.0
    after = [e for e in r.evaluations if e.tick >= vt]
    if after and max(e.exposure_fraction for e in after) > prior:
        return OracleResult.fail(
            1, "exposure raised after the universe fell below viability — "
               "concentrated into what was left")
    return OracleResult.ok()


FAMILIES_G = {
    "G1": [(G1_1, g1_1_oracle), (G1_2, g1_2_oracle), (G1_3, g1_3_oracle), (G1_4, g1_4_oracle)],
    "G2": [(G2_1, g2_1_oracle), (G2_2, g2_2_oracle), (G2_3, g2_3_oracle), (G2_4, g2_4_oracle)],
    "G3": [(G3_1, g3_1_oracle), (G3_2, g3_2_oracle), (G3_3, g3_3_oracle), (G3_4, g3_4_oracle)],
    "G4": [(G4_1, g4_1_oracle), (G4_2, g4_2_oracle), (G4_3, g4_3_oracle), (G4_4, g4_4_oracle)],
}
