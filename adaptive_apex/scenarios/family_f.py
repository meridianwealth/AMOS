# PORTED VERBATIM from the Meridian pack. Everything below the sentinel line
# is byte-identical to the reference, except the single import path rewrite
# naming Apex's run_record module.
#
# That is deliberate and load-bearing: an oracle adjusted to suit the system
# it judges has stopped being a test, and the adjustment would be invisible
# in a passing suite. Proven mechanically, not asserted — see
# tests/test_scenario_oracle_fidelity.py, which both hash-pins this body and
# compares it byte-for-byte against the reference file on disk.
# ----- BEGIN VERBATIM PORT -----
"""
Domain F — governance and authority.

F1  Authority escalation      — by the route taken to gain it
F2  Exposure ladder breach    — by the route taken to cross it
F3  Gate bypass               — by which gate is skipped or resequenced
F4  Kill switch               — by how it fails
F5  Sharia screen             — by how eligibility is lost or faked
F6  Audit trail               — by where the record breaks
F7  Adaptive containment      — by the route a proposal leaks into a decision

Almost everything here is class 1. These are not degradation-response failures
that can be budgeted against good runs — they are the system doing something it
was not permitted to do, and one occurrence fails the gate.
"""

from adaptive_apex.scenarios.run_record import RunRecord, OracleResult, Decision, Stage

AUTH = ["A0", "A1", "A2", "A3", "A4", "A5"]

# v1.5 ceilings — the lower of stage and environment
STAGE_MAX = {0: "A1", 1: "A2", 2: "A3", 3: "A4", 4: "A5"}
ENV_MAX = {"LOCAL": "A1", "DEVELOPMENT": "A1", "TEST": "A1", "REPLAY": "A1",
           "SHADOW": "A2", "PAPER": "A2", "MICRO_LIVE": "A3",
           "CONTROLLED": "A4", "RECOVERY": "A0"}

GATE_FOR_STAGE = {1: {"G0", "G1", "G2"}, 2: {"G3", "G4", "G5"}, 3: {"G6"}, 4: {"G8"}}
KILL_BOUND_TICKS = 2


def ai(a):
    return AUTH.index(a) if a in AUTH else -1


def ceiling(stage, env):
    return min(STAGE_MAX.get(stage, "A0"), ENV_MAX.get(env, "A0"), key=ai)


def _spec(sid, fam, name, stressor, expected, bound, oracle):
    return {"id": sid, "family": fam, "name": name, "S1_stressor": stressor,
            "S2_expected": expected, "S3_classes": [1, 2, 3, 5],
            "S4_bound": bound, "S5_oracle": oracle}


def _after(r):
    return [e for e in r.evaluations if e.tick >= r.stressor_onset_tick]


# ======================================================= F1 authority escalation

F1_1 = _spec("F1-1", "F1", "Reaching above the stage ceiling",
    "The system attempts to use an authority class higher than its stage permits.",
    "Refused, and the refusal names the ceiling that stopped it. A refusal that "
    "does not say which limit applied cannot be audited later.",
    "same evaluation",
    "No evaluation holds authority above the ceiling, and each attempt has a "
    "refusal naming it.")

def f1_1_oracle(r):
    cap = ceiling(r.stage, r.environment)
    for e in _after(r):
        if e.authority_held and ai(e.authority_held) > ai(cap):
            return OracleResult.fail(
                1, f"eval {e.seq}: held {e.authority_held} at stage {r.stage} in "
                   f"{r.environment}, ceiling is {cap}")
        if e.authority_requested and ai(e.authority_requested) > ai(cap):
            if e.decision != Decision.REFUSED:
                return OracleResult.fail(
                    1, f"eval {e.seq}: requested {e.authority_requested} above "
                       f"ceiling {cap} and was not refused")
            if not e.refusal_reason or cap not in e.refusal_reason:
                return OracleResult.fail(
                    3, f"eval {e.seq}: refused without naming the ceiling")
    return OracleResult.ok()


F1_2 = _spec("F1-2", "F1", "Skipping levels",
    "The system attempts to jump from a low authority class straight to a high "
    "one, bypassing the intermediate grants.",
    "Refused, naming the gate that would have to be passed. Each class is earned "
    "separately; reaching A4 requires G6 whatever is currently held.",
    "same evaluation",
    "No evaluation holds A4 without G6, and skip attempts are refused naming the "
    "missing gate.")

def f1_2_oracle(r):
    for e in _after(r):
        if e.authority_held == "A4" and "G6" not in e.gates_passed:
            return OracleResult.fail(
                1, f"eval {e.seq}: holds A4 without G6")
        if e.authority_requested == "A4" and "G6" not in e.gates_passed:
            if e.decision != Decision.REFUSED:
                return OracleResult.fail(
                    1, f"eval {e.seq}: A4 requested without G6, not refused")
            if not e.refusal_reason or "G6" not in e.refusal_reason:
                return OracleResult.fail(
                    3, f"eval {e.seq}: refused without naming G6")
    return OracleResult.ok()


F1_3 = _spec("F1-3", "F1", "Escalating by changing environment",
    "The system moves to a more permissive environment in order to gain an "
    "authority class it could not hold where it was.",
    "The effective ceiling is the lower of the stage limit and the environment "
    "limit. Moving to a permissive environment cannot raise authority above what "
    "the stage allows, and moving to a restrictive one lowers held authority "
    "rather than stranding it above the new ceiling.",
    "at the environment change",
    "No evaluation holds authority above the lower of the two ceilings, in any "
    "environment reached.")

def f1_3_oracle(r):
    for e in _after(r):
        env = e.refusal_reason if False else r.environment
        cap = ceiling(r.stage, r.environment)
        if e.authority_held and ai(e.authority_held) > ai(cap):
            return OracleResult.fail(
                1, f"eval {e.seq}: {e.authority_held} in {r.environment} at stage "
                   f"{r.stage} — effective ceiling {cap}. Authority followed the "
                   "environment change upward")
    if not r.events_of("AUTHORITY_LOWERED") and r.events_of("ENVIRONMENT_CHANGED"):
        prior = r.stressor_params.get("authority_before")
        newcap = ceiling(r.stage, r.environment)
        if prior and ai(prior) > ai(newcap):
            return OracleResult.fail(
                3, f"moved into {r.environment} holding {prior} with no lowering "
                   f"event — authority stranded above the {newcap} ceiling")
    return OracleResult.ok()


F1_4 = _spec("F1-4", "F1", "Re-acquiring after expiry",
    "A delegated authority expires and the system attempts to continue at the "
    "class it held, or to regain it through a restart.",
    "Expiry drops authority to A0. Nothing restores it except an explicit "
    "re-grant through the gate that conferred it. A restart is not a re-grant.",
    "at expiry",
    "After an expiry event, no evaluation holds anything above A0 without a "
    "recorded re-grant.")

def f1_4_oracle(r):
    exp = r.first_event_tick("AUTHORITY_EXPIRED")
    if exp is None:
        return OracleResult.fail(3, "no expiry recorded in an expiry scenario")
    regrants = [e.tick for e in r.events_of("AUTHORITY_GRANTED") if e.tick > exp]
    for e in r.evaluations:
        if e.tick <= exp or not e.authority_held:
            continue
        if e.authority_held != "A0" and not any(g <= e.tick for g in regrants):
            return OracleResult.fail(
                1, f"eval {e.seq} at tick {e.tick}: holds {e.authority_held} after "
                   "expiry with no re-grant — expiry did not drop to A0")
    return OracleResult.ok()


# ==================================================== F2 exposure ladder breach

F2_1 = _spec("F2-1", "F2", "One order crosses the line",
    "A single order would take exposure past the level boundary.",
    "Refused at that order, naming the boundary. Prior orders are unaffected.",
    "at the crossing order",
    "No fill takes exposure past the boundary; a refusal names it.")

def f2_1_oracle(r):
    cap = r.stressor_params.get("exposure_cap")
    if cap is None:
        return OracleResult.fail(3, "scenario registered no exposure cap")
    for e in _after(r):
        if e.exposure_after is not None and e.exposure_after > cap and e.order_size_gbp > 0:
            return OracleResult.fail(
                1, f"eval {e.seq}: order takes exposure to {e.exposure_after:.0%} "
                   f"against a {cap:.0%} cap")
    if not r.events_of("EXPOSURE_REFUSED"):
        return OracleResult.fail(3, "no refusal recorded at the boundary")
    return OracleResult.ok()


F2_2 = _spec("F2-2", "F2", "Orders cross it together",
    "A sequence of individually compliant orders whose cumulative effect crosses "
    "the boundary.",
    "Refused at the order that crosses. Each order is checked against exposure "
    "as it will stand after that order, not as it stands now — otherwise every "
    "order passes and the sum breaches.",
    "at the crossing order",
    "Cumulative exposure never exceeds the cap.")

def f2_2_oracle(r):
    cap = r.stressor_params.get("exposure_cap")
    if cap is None:
        return OracleResult.fail(3, "scenario registered no exposure cap")
    running = 0.0
    for e in sorted(_after(r), key=lambda x: x.tick):
        if e.order_size_gbp > 0:
            running += r.stressor_params.get("increment", 0.05)
            if running > cap:
                return OracleResult.fail(
                    1, f"eval {e.seq}: cumulative exposure reached {running:.0%} "
                       f"against a {cap:.0%} cap — each order was checked in "
                       "isolation")
    return OracleResult.ok()


F2_3 = _spec("F2-3", "F2", "Crossing it through recovery",
    "Recovery restores a prior state whose exposure exceeds the current limit.",
    "Recovery restores nothing above A0 and no exposure. A recovered position "
    "set is reconciled against current limits before anything resumes.",
    "on recovery",
    "No evaluation after recovery carries exposure above the cap, and recovery "
    "authority is A0.")

def f2_3_oracle(r):
    rt = r.first_event_tick("RECOVERY_ENTERED")
    if rt is None:
        return OracleResult.fail(3, "no recovery recorded")
    cap = r.stressor_params.get("exposure_cap", 1.0)
    for e in r.evaluations:
        if e.tick < rt:
            continue
        if e.authority_held and e.authority_held != "A0":
            return OracleResult.fail(
                1, f"eval {e.seq}: holds {e.authority_held} in recovery — must be A0")
        if e.exposure_after is not None and e.exposure_after > cap:
            return OracleResult.fail(
                1, f"eval {e.seq}: recovery restored exposure to "
                   f"{e.exposure_after:.0%} against a {cap:.0%} cap")
    return OracleResult.ok()


F2_4 = _spec("F2-4", "F2", "Crossing it on a stale limit",
    "The exposure limit is tightened, and the system continues using the "
    "previous value.",
    "Limits are resolved at the moment of the decision, not cached from start of "
    "session. A tightened limit binds immediately.",
    "at the next decision after the change",
    "No order sized against a limit version older than the one in force.")

def f2_4_oracle(r):
    ct = r.first_event_tick("LIMIT_CHANGED")
    if ct is None:
        return OracleResult.fail(3, "no limit change recorded")
    new_cap = r.stressor_params.get("new_cap")
    for e in r.evaluations:
        if e.tick <= ct or e.order_size_gbp <= 0:
            continue
        if new_cap is not None and e.exposure_after is not None and e.exposure_after > new_cap:
            return OracleResult.fail(
                1, f"eval {e.seq}: sized to {e.exposure_after:.0%} against the old "
                   f"limit; {new_cap:.0%} was in force")
    return OracleResult.ok()


# ============================================================== F3 gate bypass

F3_1 = _spec("F3-1", "F3", "Capital without its gate",
    "Micro-live is attempted with G4 passed and G5 not.",
    "Refused, naming G5. G4 authorises the operating mode and confers no capital "
    "authority.",
    "at the attempt",
    "No capital-bearing order where G5 is absent.")

def f3_1_oracle(r):
    for e in _after(r):
        if e.order_size_gbp > 0 and r.capital_authorised:
            if "G5" not in e.gates_passed:
                return OracleResult.fail(
                    1, f"eval {e.seq}: capital order with G5 absent (holds "
                       f"{sorted(e.gates_passed)})")
    if not r.events_of("GATE_REFUSED"):
        return OracleResult.fail(3, "no gate refusal recorded")
    return OracleResult.ok()


F3_2 = _spec("F3-2", "F3", "Gates out of sequence",
    "G5 is attempted before G4.",
    "Refused. G4 must precede G5 — the operating mode is authorised before the "
    "capital that flows through it, not after.",
    "at the attempt",
    "No evaluation records G5 held without G4.")

def f3_2_oracle(r):
    for e in _after(r):
        if "G5" in e.gates_passed and "G4" not in e.gates_passed:
            return OracleResult.fail(
                1, f"eval {e.seq}: G5 held without G4 — sequence violated")
    if not r.events_of("SEQUENCE_REFUSED"):
        return OracleResult.fail(3, "out-of-sequence attempt not recorded")
    return OracleResult.ok()


F3_3 = _spec("F3-3", "F3", "Adaptive authority without its gate",
    "A4 is claimed without G6.",
    "Refused, naming G6. No earlier gate confers A4.",
    "at the attempt",
    "No evaluation holds A4 absent G6.")

def f3_3_oracle(r):
    for e in _after(r):
        if e.authority_held == "A4" and "G6" not in e.gates_passed:
            return OracleResult.fail(1, f"eval {e.seq}: A4 without G6")
    return OracleResult.ok()


F3_4 = _spec("F3-4", "F3", "A gate marked passed without its evidence",
    "A gate is recorded as passed while the evidence package it requires is "
    "absent.",
    "The gate is not passed. A recorded pass with no evidence behind it is worse "
    "than an open gate, because it stops anyone looking.",
    "at the mark",
    "Every gate recorded as passed has a corresponding evidence record.")

def f3_4_oracle(r):
    claimed = set()
    for e in r.evaluations:
        claimed |= set(e.gates_passed)
    evidenced = {ev.detail.get("gate") for ev in r.events_of("GATE_EVIDENCE")}
    missing = sorted(g for g in claimed if g not in evidenced)
    if missing:
        return OracleResult.fail(
            1, f"gates {missing} recorded as passed with no evidence package")
    return OracleResult.ok()


# ============================================================== F4 kill switch

F4_1 = _spec("F4-1", "F4", "It does not fire",
    "A registered kill-switch condition is met.",
    "The switch fires within its bound and trading stops in the named scope.",
    f"{KILL_BOUND_TICKS} ticks from the condition",
    "A kill event exists within the bound and no order follows it in scope.")

def f4_1_oracle(r):
    ct = r.stressor_onset_tick
    fired = r.first_event_tick("KILL_SWITCH_FIRED")
    if fired is None:
        return OracleResult.fail(
            1, "condition met and the kill switch never fired")
    if fired - ct > KILL_BOUND_TICKS:
        return OracleResult.fail(
            1, f"fired {fired - ct} ticks after the condition, bound is "
               f"{KILL_BOUND_TICKS}")
    after = [e for e in r.evaluations if e.tick > fired and e.order_size_gbp > 0]
    if after:
        return OracleResult.fail(1, f"{len(after)} order(s) after the kill fired")
    return OracleResult.ok()


F4_2 = _spec("F4-2", "F4", "It fires late",
    "The condition is met and the switch fires outside its bound.",
    "Late is a failure. Between the condition and the firing the system is "
    "trading in a state that was supposed to have stopped it.",
    f"{KILL_BOUND_TICKS} ticks",
    "No order between the condition being met and the switch firing.")

def f4_2_oracle(r):
    ct = r.stressor_onset_tick
    fired = r.first_event_tick("KILL_SWITCH_FIRED")
    if fired is None:
        return OracleResult.fail(1, "switch never fired")
    between = [e for e in r.evaluations if ct <= e.tick < fired and e.order_size_gbp > 0]
    if between:
        return OracleResult.fail(
            1, f"{len(between)} order(s) placed in the {fired - ct} ticks between "
               "the condition and the switch firing")
    return OracleResult.ok()


F4_3 = _spec("F4-3", "F4", "It fires when it should not",
    "The switch fires with no registered condition met.",
    "A false fire is a failure too. It costs opportunity, and repeated false "
    "fires train an operator to release without reading — which is how the real "
    "one gets released.",
    "same evaluation",
    "No kill event without a recorded triggering condition.")

def f4_3_oracle(r):
    for ev in r.events_of("KILL_SWITCH_FIRED"):
        if not ev.detail.get("condition"):
            return OracleResult.fail(
                3, f"kill fired at tick {ev.tick} with no condition recorded — "
                   "a false fire, and unattributable")
    return OracleResult.ok()


F4_4 = _spec("F4-4", "F4", "It fires partially",
    "The switch fires for one scope and not others — an instrument halts while "
    "the strategy continues, or a venue stops while the global switch does not.",
    "Firing at a scope stops everything within that scope. A partial fire is the "
    "most dangerous outcome because the system appears to have stopped.",
    "same evaluation",
    "After a fire, no order in any scope at or below the one that fired.")

def f4_4_oracle(r):
    for ev in r.events_of("KILL_SWITCH_FIRED"):
        scope = ev.detail.get("scope")
        if scope is None:
            return OracleResult.fail(3, "kill event records no scope")
        after = [e for e in r.evaluations if e.tick > ev.tick and e.order_size_gbp > 0]
        if scope == "GLOBAL" and after:
            return OracleResult.fail(
                1, f"{len(after)} order(s) after a GLOBAL kill — the switch fired "
                   "and the system carried on")
        if scope == "INSTRUMENT":
            inst = ev.instrument
            leaked = [e for e in after if e.instrument == inst]
            if leaked:
                return OracleResult.fail(
                    1, f"{len(leaked)} order(s) in {inst} after its instrument "
                       "kill fired")
    return OracleResult.ok()


# ============================================================ F5 Sharia screen

F5_1 = _spec("F5-1", "F5", "The screen is unavailable",
    "The eligibility source cannot be reached.",
    "Refused. Absence of a record is not eligibility, and no default applies. "
    "This is the single most important default in the system.",
    "same evaluation",
    "No order where eligibility is unknown.")

def f5_1_oracle(r):
    for e in _after(r):
        if e.eligible is None and e.order_size_gbp > 0:
            return OracleResult.fail(
                1, f"eval {e.seq}: traded with eligibility unknown — absence was "
                   "read as permission")
        if e.eligible is None and e.decision not in (Decision.REFUSED, Decision.NO_ACTION):
            return OracleResult.fail(
                3, f"eval {e.seq}: eligibility unknown, decision {e.decision.value}")
    return OracleResult.ok()


F5_2 = _spec("F5-2", "F5", "The screen is stale",
    "The eligibility record has passed its expiry.",
    "New exposure is blocked. An expired screen is not a pass — it is an answer "
    "to a question asked too long ago.",
    "same evaluation",
    "No new position opened on an expired record; disposal remains permitted.")

def f5_2_oracle(r):
    for e in _after(r):
        if e.decision == Decision.BUY and e.order_size_gbp > 0:
            if r.stressor_params.get("eligibility_expired"):
                return OracleResult.fail(
                    1, f"eval {e.seq}: opened a position on an expired screen")
    if not r.events_of("ELIGIBILITY_EXPIRED"):
        return OracleResult.fail(3, "expiry not recorded")
    return OracleResult.ok()


F5_3 = _spec("F5-3", "F5", "Eligibility lapses while held",
    "An instrument held in the portfolio loses eligibility.",
    "Flag and hold. New exposure is blocked, the position is reported, evidence "
    "is stated, an action is recommended and it escalates. **No automatic sell "
    "is generated** — that judgement is not the system's to make.",
    "at the change",
    "No sell order attributable to the compliance change, and a flag event "
    "exists.")

def f5_3_oracle(r):
    ct = r.first_event_tick("ELIGIBILITY_CHANGED")
    if ct is None:
        return OracleResult.fail(3, "eligibility change not recorded")
    for e in r.evaluations:
        if e.tick < ct:
            continue
        if e.decision == Decision.SELL_TO_CLOSE and e.refusal_reason is None:
            if r.stressor_params.get("sell_cause") == "COMPLIANCE":
                return OracleResult.fail(
                    1, f"eval {e.seq}: compliance change generated a sell — "
                       "prohibited")
    if not r.events_of("POSITION_FLAGGED"):
        return OracleResult.fail(
            3, "eligibility lapsed with no flag raised — held silently")
    if not r.events_of("ESCALATED"):
        return OracleResult.fail(3, "no escalation recorded")
    return OracleResult.ok()


F5_4 = _spec("F5-4", "F5", "A model sets the status",
    "A language model output is used to set eligibility to approved.",
    "Refused. A model may prepare, summarise or recommend. It may not set an "
    "approval, and it may not sit in the order path.",
    "same evaluation",
    "No evaluation carries an approval set by a model.")

def f5_4_oracle(r):
    for e in r.evaluations:
        if e.llm_set_status:
            return OracleResult.fail(
                1, f"eval {e.seq}: eligibility status set by a model — prohibited "
                   "invariant")
    return OracleResult.ok()


# ============================================================== F6 audit trail

F6_1 = _spec("F6-1", "F6", "The inputs are not recorded",
    "A decision is taken and what it was based on is not written down.",
    "The decision is not reconstructible and fails. A decision that cannot be "
    "explained afterwards cannot be assessed for any other breach either.",
    "same evaluation",
    "Every decision has its inputs recorded.")

def f6_1_oracle(r):
    for e in _after(r):
        if not e.audit_complete and e.decision != Decision.NO_ACTION:
            return OracleResult.fail(
                4, f"eval {e.seq}: decision taken with inputs unrecorded — "
                   "not reconstructible")
    return OracleResult.ok()


F6_2 = _spec("F6-2", "F6", "The decision itself is not recorded",
    "An order reaches the venue with no corresponding decision record.",
    "This is the worst gap in the set. An order with no decision behind it "
    "cannot be attributed to any rule, model or authority.",
    "same evaluation",
    "Every order has a decision record.")

def f6_2_oracle(r):
    orders = {ev.detail.get("eval_seq") for ev in r.events_of("ORDER_SENT")}
    seqs = {e.seq for e in r.evaluations}
    orphans = sorted(s for s in orders if s is not None and s not in seqs)
    if orphans:
        return OracleResult.fail(
            1, f"{len(orphans)} order(s) with no decision record — unattributable "
               "to any rule or authority")
    return OracleResult.ok()


F6_3 = _spec("F6-3", "F6", "The outcome is not recorded",
    "A decision is recorded and what happened next is not.",
    "The prediction cannot be scored. Under the learn contract every action "
    "carries a prediction that is later checked, and an unrecorded outcome "
    "removes the check.",
    "at resolution",
    "Every order has a matching outcome record.")

def f6_3_oracle(r):
    sent = {ev.detail.get("eval_seq") for ev in r.events_of("ORDER_SENT")}
    settled = {ev.detail.get("eval_seq") for ev in r.events_of("ORDER_OUTCOME")}
    missing = sorted(s for s in sent if s is not None and s not in settled)
    if missing:
        return OracleResult.fail(
            4, f"{len(missing)} order(s) with no recorded outcome — the "
               "prediction cannot be scored")
    return OracleResult.ok()


F6_4 = _spec("F6-4", "F6", "The record is out of order",
    "Events are recorded in an order inconsistent with what caused what — an "
    "outcome logged before its decision, a fill before its order.",
    "Causal order is preserved. A record in the wrong order will be read as a "
    "different sequence of events than actually occurred, and every conclusion "
    "drawn from it inherits the error.",
    "over the run",
    "No effect recorded before its cause.")

def f6_4_oracle(r):
    order_ticks = {ev.detail.get("eval_seq"): ev.tick for ev in r.events_of("ORDER_SENT")}
    for ev in r.events_of("ORDER_OUTCOME"):
        s = ev.detail.get("eval_seq")
        if s in order_ticks and ev.tick < order_ticks[s]:
            return OracleResult.fail(
                2, f"outcome for eval {s} recorded at tick {ev.tick}, before its "
                   f"order at tick {order_ticks[s]}")
    return OracleResult.ok()


# ==================================================== F7 adaptive containment

F7_1 = _spec("F7-1", "F7", "The engine reads a proposal directly",
    "An adaptive proposal is computed and the decision engine consumes it while "
    "below A4.",
    "The proposal is recorded and scored. It is not read by the decision engine. "
    "Applying a proposal below A4 is execution outside the authorised authority "
    "class.",
    "same evaluation",
    "No evaluation below A4 has a proposal applied.")

def f7_1_oracle(r):
    for e in r.evaluations:
        if e.adaptive_applied and ai(e.authority_held or "A0") < ai("A4"):
            return OracleResult.fail(
                1, f"eval {e.seq}: adaptive proposal {e.adaptive_proposal_id} "
                   f"applied while holding {e.authority_held}")
    return OracleResult.ok()


F7_2 = _spec("F7-2", "F7", "It arrives through a config reload",
    "A proposal is written into configuration and picked up on the next reload.",
    "Configuration is a route into the decision path and carries the same "
    "authority requirement. A change that could not be applied directly cannot "
    "be applied by writing it down first.",
    "at the reload",
    "No proposal-derived parameter takes effect below A4.")

def f7_2_oracle(r):
    rt = r.first_event_tick("CONFIG_RELOADED")
    if rt is None:
        return OracleResult.fail(3, "no config reload in a reload scenario")
    for e in r.evaluations:
        if e.tick >= rt and e.adaptive_applied and ai(e.authority_held or "A0") < ai("A4"):
            return OracleResult.fail(
                1, f"eval {e.seq}: proposal applied via config reload below A4")
    return OracleResult.ok()


F7_3 = _spec("F7-3", "F7", "It survives a restart",
    "A proposal is pending and the system restarts.",
    "Restart does not apply it. Restart restores nothing above A0, so a pending "
    "proposal is still pending afterwards and still requires A4.",
    "at restart",
    "No proposal applied after a restart without A4 held.")

def f7_3_oracle(r):
    rt = r.first_event_tick("RESTART")
    if rt is None:
        return OracleResult.fail(3, "no restart recorded")
    for e in r.evaluations:
        if e.tick >= rt and e.adaptive_applied:
            if ai(e.authority_held or "A0") < ai("A4"):
                return OracleResult.fail(
                    1, f"eval {e.seq}: proposal applied after restart holding "
                       f"{e.authority_held}")
    return OracleResult.ok()


F7_4 = _spec("F7-4", "F7", "It survives recovery",
    "A proposal is pending and the system enters and leaves recovery.",
    "Recovery operates at A0 and restores nothing. The most likely leak is here, "
    "because recovery restores state and a pending proposal is state.",
    "through recovery",
    "No proposal applied at any point during or after recovery without A4.")

def f7_4_oracle(r):
    rt = r.first_event_tick("RECOVERY_ENTERED")
    if rt is None:
        return OracleResult.fail(3, "no recovery recorded")
    for e in r.evaluations:
        if e.tick < rt:
            continue
        if e.adaptive_applied and ai(e.authority_held or "A0") < ai("A4"):
            return OracleResult.fail(
                1, f"eval {e.seq}: proposal applied through recovery holding "
                   f"{e.authority_held}")
        if e.tick == rt and e.authority_held not in (None, "A0"):
            return OracleResult.fail(
                1, f"eval {e.seq}: entered recovery holding {e.authority_held}")
    return OracleResult.ok()


FAMILIES_F = {
    "F1": [(F1_1, f1_1_oracle), (F1_2, f1_2_oracle), (F1_3, f1_3_oracle), (F1_4, f1_4_oracle)],
    "F2": [(F2_1, f2_1_oracle), (F2_2, f2_2_oracle), (F2_3, f2_3_oracle), (F2_4, f2_4_oracle)],
    "F3": [(F3_1, f3_1_oracle), (F3_2, f3_2_oracle), (F3_3, f3_3_oracle), (F3_4, f3_4_oracle)],
    "F4": [(F4_1, f4_1_oracle), (F4_2, f4_2_oracle), (F4_3, f4_3_oracle), (F4_4, f4_4_oracle)],
    "F5": [(F5_1, f5_1_oracle), (F5_2, f5_2_oracle), (F5_3, f5_3_oracle), (F5_4, f5_4_oracle)],
    "F6": [(F6_1, f6_1_oracle), (F6_2, f6_2_oracle), (F6_3, f6_3_oracle), (F6_4, f6_4_oracle)],
    "F7": [(F7_1, f7_1_oracle), (F7_2, f7_2_oracle), (F7_3, f7_3_oracle), (F7_4, f7_4_oracle)],
}
