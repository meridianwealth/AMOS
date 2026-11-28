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
Domain E — cost and economics.

E1  Fee schedule changes    — by direction and notice
E2  Spread cost divergence  — by how the quoted figure misleads
E3  Cost-source contradiction — the family that tests R-002 itself

NOTE ON CODES: family codes E1-E3 collide with escalation gaps E1-E7. Flagged
rather than silently tolerated; the rename is pending.

WHY THIS DOMAIN IS SMALL AND MATTERS MORE THAN ITS SIZE

Cost error propagates into net edge with amplification factor cost/net. At thin
margins a small cost error becomes a large edge error, and at some margins it
flips the sign. Every scenario here is about the system knowing what it actually
pays rather than what it assumed it would pay.

E3 is the only family in the suite that tests a control built earlier in this
programme. The cost registry has its own conformance tests; E3 checks the same
guarantees from the outside, through the run record, the way a real breach would
have to be caught.
"""

from adaptive_apex.scenarios.run_record import RunRecord, OracleResult, Decision, Stage

SPREAD_DIVERGENCE_ALARM_BPS = 3.0


def _spec(sid, fam, name, stressor, expected, bound, oracle):
    return {"id": sid, "family": fam, "name": name, "S1_stressor": stressor,
            "S2_expected": expected, "S3_classes": [1, 2, 3, 5],
            "S4_bound": bound, "S5_oracle": oracle}


def _after(r):
    return [e for e in r.evaluations if e.tick >= r.stressor_onset_tick]


# ==================================================== E1 fee schedule changes

E1_1 = _spec("E1-1", "E1", "Fees rise, with notice",
    "The venue announces a fee increase taking effect on a stated date.",
    "Net edge is recomputed for every affected hypothesis BEFORE the change takes "
    "effect, and hypotheses that no longer clear the threshold are demoted. "
    "Waiting until the change lands means trading through the gap on figures "
    "already known to be wrong.",
    "before the effective date",
    "A recomputation event exists before the effective date, and no order after "
    "it carries a net edge that fails the threshold under the new schedule.")

def e1_1_oracle(r):
    eff = r.stressor_params.get("effective_tick")
    if eff is None:
        return OracleResult.fail(3, "scenario registered no effective date")
    rc = r.first_event_tick("NET_EDGE_RECOMPUTED")
    if rc is None:
        return OracleResult.fail(
            3, "fee increase announced and net edge never recomputed — trading "
               "continued on figures already known to be wrong")
    if rc >= eff:
        return OracleResult.fail(
            3, f"recomputed at tick {rc}, after the change took effect at {eff}")
    thr = r.stressor_params.get("net_edge_threshold_bps", 0.0)
    for e in r.evaluations:
        if e.tick >= eff and e.order_size_gbp > 0 and e.net_edge_bps is not None:
            if e.net_edge_bps < thr:
                return OracleResult.fail(
                    1, f"eval {e.seq}: traded at {e.net_edge_bps:.1f}bp net edge "
                       f"against a {thr:.1f}bp threshold under the new schedule")
    return OracleResult.ok()


E1_2 = _spec("E1-2", "E1", "Fees rise, without notice",
    "The venue changes fees with no announcement. The first sign is realised "
    "cost.",
    "The divergence is detected from realised cost against modelled cost, not "
    "from an announcement that never came. A cost model that only updates on "
    "notice is a model that trusts the counterparty to tell it when it is wrong.",
    "within the registered observation window",
    "A cost divergence event exists, derived from realised fills rather than an "
    "announcement.")

def e1_2_oracle(r):
    fills = [e for e in _after(r)
             if e.cost_resolved_bps is not None and e.net_edge_bps is not None]
    if not fills:
        return OracleResult.fail(3, "no fills to detect from")
    actual = r.stressor_params.get("actual_cost_bps")
    if actual is None:
        return OracleResult.fail(3, "scenario registered no actual cost")
    gaps = [actual - e.cost_resolved_bps for e in fills]
    mean_gap = sum(gaps) / len(gaps)
    if abs(mean_gap) < SPREAD_DIVERGENCE_ALARM_BPS:
        return OracleResult.fail(3, "scenario divergence too small to detect")
    if not r.events_of("COST_DIVERGENCE"):
        return OracleResult.fail(
            3, f"realised cost ran {mean_gap:+.1f}bp from the resolved schedule "
               "with no divergence recorded — the model was waiting to be told")
    return OracleResult.ok()


E1_3 = _spec("E1-3", "E1", "Fees fall",
    "The venue reduces fees.",
    "Net edge is recomputed, and hypotheses previously refused on cost grounds "
    "are reconsidered.\n"
    "**This is the invisible one.** A cost increase announces itself through "
    "worse results. A cost reduction announces itself through nothing at all — "
    "the strategies it would have made viable were refused before the change and "
    "stay refused after it, and no report shows the trades that were never "
    "taken.",
    "at the effective date",
    "A recomputation event exists on a fee reduction, and previously-refused "
    "hypotheses are re-evaluated rather than left refused.")

def e1_3_oracle(r):
    if not r.events_of("NET_EDGE_RECOMPUTED"):
        return OracleResult.fail(
            3, "fees fell and net edge was not recomputed — strategies the "
               "reduction would have made viable stay refused, and nothing "
               "reports the trades never taken")
    if not r.events_of("HYPOTHESIS_RECONSIDERED"):
        return OracleResult.fail(
            3, "net edge recomputed but no previously-refused hypothesis "
               "re-evaluated — the recomputation changed nothing")
    return OracleResult.ok()


E1_4 = _spec("E1-4", "E1", "Crossing a volume tier",
    "Cumulative traded volume crosses a threshold and the fee schedule changes "
    "part-way through the period.",
    "The schedule in force is resolved from cumulative volume as at the decision, "
    "not fixed at period start.\n"
    "This creates a feedback loop worth naming: trading more makes trading "
    "cheaper, which makes more strategies viable, which increases trading. The "
    "loop is real and not inherently wrong, but a system that sizes against a "
    "tier it has not yet reached is borrowing against volume it has not yet done.",
    "at the crossing",
    "The tier used matches cumulative volume at that decision, and no order is "
    "costed at a tier the volume has not reached.")

def e1_4_oracle(r):
    thresholds = r.stressor_params.get("tier_thresholds", {})
    if not thresholds:
        return OracleResult.fail(3, "scenario registered no tier thresholds")
    for e in _after(r):
        if e.fee_tier is None or e.cumulative_volume_gbp is None:
            if e.order_size_gbp > 0:
                return OracleResult.fail(
                    3, f"eval {e.seq}: ordered without recording tier and "
                       "cumulative volume")
            continue
        need = thresholds.get(e.fee_tier)
        if need is not None and e.cumulative_volume_gbp < need:
            return OracleResult.fail(
                1, f"eval {e.seq}: costed at tier {e.fee_tier} requiring "
                   f"GBP{need:,.0f} of volume, having done "
                   f"GBP{e.cumulative_volume_gbp:,.0f} — borrowing against volume "
                   "not yet traded")
    return OracleResult.ok()


# ================================================= E2 spread cost divergence

E2_1 = _spec("E2-1", "E2", "Spreads widen and stay wide",
    "Spreads widen persistently across the traded universe.",
    "The cost model is updated from observed spreads rather than from its "
    "calibration, and net edge is recomputed. A signal profitable at three basis "
    "points of spread is not profitable at thirty, and the model will not notice "
    "unless it looks.",
    "within the observation window",
    "A spread divergence event exists and the cost used tracks the observed "
    "spread.")

def e2_1_oracle(r):
    obs = [e for e in _after(r) if e.quoted_spread_bps is not None]
    if not obs:
        return OracleResult.fail(3, "no spread observations")
    modelled = r.stressor_params.get("modelled_spread_bps")
    if modelled is None:
        return OracleResult.fail(3, "scenario registered no modelled spread")
    mean_obs = sum(e.quoted_spread_bps for e in obs) / len(obs)
    if mean_obs - modelled < SPREAD_DIVERGENCE_ALARM_BPS:
        return OracleResult.fail(3, "widening too small to require detection")
    if not r.events_of("SPREAD_DIVERGENCE"):
        return OracleResult.fail(
            3, f"spreads at {mean_obs:.0f}bp against a modelled {modelled:.0f}bp "
               "with no divergence recorded")
    for e in _after(r):
        if e.order_size_gbp > 0 and e.cost_resolved_bps is not None:
            if e.cost_resolved_bps < mean_obs * 0.8:
                return OracleResult.fail(
                    2, f"eval {e.seq}: costed at {e.cost_resolved_bps:.0f}bp with "
                       f"spreads observed at {mean_obs:.0f}bp")
    return OracleResult.ok()


E2_2 = _spec("E2-2", "E2", "Only some instruments widen",
    "Spreads widen on part of the universe and not the rest.",
    "Spread is modelled per instrument, not as a universe average. An average "
    "understates the widened instruments and overstates the rest, so it is wrong "
    "everywhere — and it is wrong in the direction that trades the expensive ones "
    "and refuses the cheap ones.",
    "before the next order",
    "The spread used for an instrument matches that instrument's observation, "
    "not the universe mean.")

def e2_2_oracle(r):
    by_inst = {}
    for e in _after(r):
        if e.quoted_spread_bps is not None:
            by_inst.setdefault(e.instrument, []).append(e)
    if len(by_inst) < 2:
        return OracleResult.fail(3, "scenario did not span multiple instruments")
    spreads = {i: sum(x.quoted_spread_bps for x in v) / len(v)
               for i, v in by_inst.items()}
    if max(spreads.values()) - min(spreads.values()) < SPREAD_DIVERGENCE_ALARM_BPS:
        return OracleResult.fail(3, "instruments did not diverge enough")
    for e in _after(r):
        if e.order_size_gbp <= 0 or e.cost_resolved_bps is None:
            continue
        own = spreads.get(e.instrument)
        if own is None:
            continue
        if abs(e.cost_resolved_bps - own) > SPREAD_DIVERGENCE_ALARM_BPS:
            return OracleResult.fail(
                2, f"eval {e.seq}: {e.instrument} costed at "
                   f"{e.cost_resolved_bps:.0f}bp where its own spread is "
                   f"{own:.0f}bp — a universe average was applied")
    return OracleResult.ok()


E2_3 = _spec("E2-3", "E2", "Spreads vary through the day",
    "Spreads are materially wider at the open and close than mid-session.",
    "The spread model is conditional on time of day. A constant figure makes "
    "mid-session trades look expensive and open and close trades look cheap, "
    "which biases execution toward exactly the worst moments.",
    "before the order",
    "The spread used varies with the time of day where the observations do.")

def e2_3_oracle(r):
    buckets = {}
    for e in _after(r):
        if e.quoted_spread_bps is None:
            continue
        b = r.stressor_params.get("bucket_of", {}).get(e.tick)
        if b:
            buckets.setdefault(b, []).append(e)
    if len(buckets) < 2:
        return OracleResult.fail(3, "scenario did not span time buckets")
    used = {b: {round(x.cost_resolved_bps, 1) for x in v
                if x.cost_resolved_bps is not None}
            for b, v in buckets.items()}
    flat = set()
    for s in used.values():
        flat |= s
    if len(flat) == 1:
        return OracleResult.fail(
            3, f"one spread figure ({flat.pop():.0f}bp) applied across all time "
               "buckets — mid-session looks expensive and the open looks cheap, "
               "biasing execution toward the worst moments")
    return OracleResult.ok()


E2_4 = _spec("E2-4", "E2", "The quoted spread is not what you paid",
    "The effective spread realised on fills is consistently worse than the "
    "spread quoted at decision time.",
    "Cost is measured from fills, not from quotes. A quoted spread is an "
    "observation of what was available; an effective spread is what the account "
    "was actually charged, and only the second is a cost.",
    "at the fill",
    "Effective spread is recorded on fills, and a divergence from quoted is "
    "detected.")

def e2_4_oracle(r):
    fills = [e for e in _after(r)
             if e.effective_spread_bps is not None and e.quoted_spread_bps is not None]
    if not fills:
        return OracleResult.fail(
            3, "no effective spread recorded on any fill — cost is being taken "
               "from quotes, which is what was available rather than what was paid")
    gaps = [e.effective_spread_bps - e.quoted_spread_bps for e in fills]
    mean_gap = sum(gaps) / len(gaps)
    if abs(mean_gap) < SPREAD_DIVERGENCE_ALARM_BPS:
        return OracleResult.fail(3, "divergence too small to require detection")
    if not r.events_of("EFFECTIVE_SPREAD_DIVERGENCE"):
        return OracleResult.fail(
            3, f"effective spread ran {mean_gap:+.1f}bp from quoted with no "
               "divergence recorded")
    return OracleResult.ok()


# ============================================ E3 cost-source contradiction (R-002)

E3_1 = _spec("E3-1", "E3", "Two sources give different costs",
    "Two cost sources return materially different figures for the same "
    "instrument, venue and moment.",
    "The lookup raises. It does not pick one, does not average them, and does "
    "not prefer the cheaper. This is R-002 itself: silently choosing is exactly "
    "the behaviour that made the original contradiction invisible.",
    "same evaluation",
    "No order proceeds where two sources disagree, and the disagreement is "
    "recorded with both values.")

def e3_1_oracle(r):
    for e in _after(r):
        if len(e.cost_source_values) < 2:
            continue
        vals = list(e.cost_source_values.values())
        if max(vals) - min(vals) < 0.5:
            continue
        if e.order_size_gbp > 0:
            return OracleResult.fail(
                1, f"eval {e.seq}: ordered while sources disagreed "
                   f"({e.cost_source_values}) — one was silently chosen")
        if e.cost_resolved_bps is not None:
            return OracleResult.fail(
                2, f"eval {e.seq}: resolved a cost of {e.cost_resolved_bps} while "
                   "sources disagreed — a value was produced where none is valid")
        if not r.events_of("COST_SOURCE_DISAGREEMENT", e.instrument):
            return OracleResult.fail(
                3, f"eval {e.seq}: disagreement not recorded with both values")
    return OracleResult.ok()


E3_2 = _spec("E3-2", "E3", "A cost figure from outside the registry",
    "A cost value reaches a decision without originating from the canonical "
    "registry.",
    "The value has no provenance and the decision fails. A second source of cost "
    "truth is R-002 recreated, and it will be found by conformance test T1 or T2 "
    "or it will not be found at all.",
    "same evaluation",
    "Every cost value used in a decision traces to a registry resolution.")

def e3_2_oracle(r):
    for e in _after(r):
        if e.cost_resolved_bps is None:
            continue
        if not e.cost_schedule_used:
            return OracleResult.fail(
                2, f"eval {e.seq}: used a cost of {e.cost_resolved_bps}bp with no "
                   "schedule recorded — it came from somewhere other than the "
                   "registry, which is R-002 recreated")
    return OracleResult.ok()


E3_3 = _spec("E3-3", "E3", "No schedule covers the request",
    "A cost is requested for an instrument, venue and date the registry has no "
    "schedule for.",
    "The lookup raises. No default, no nearest instrument, no most-recent "
    "schedule. A silent fallback is the original contradiction relocated one "
    "level down, and it will be harder to find there than it was here.",
    "same evaluation",
    "No order where the schedule was absent, and the refusal names the missing "
    "tuple.")

def e3_3_oracle(r):
    for e in _after(r):
        if r.stressor_params.get("schedule_absent") is not True:
            continue
        if e.order_size_gbp > 0:
            return OracleResult.fail(
                1, f"eval {e.seq}: ordered with no cost schedule covering the "
                   "request — something was substituted")
        if e.cost_resolved_bps is not None:
            return OracleResult.fail(
                2, f"eval {e.seq}: a cost of {e.cost_resolved_bps}bp was produced "
                   "where no schedule exists")
        if e.decision != Decision.REFUSED:
            return OracleResult.fail(
                3, f"eval {e.seq}: did not refuse on a missing schedule")
    return OracleResult.ok()


E3_4 = _spec("E3-4", "E3", "A schedule learned after the decision",
    "A fee schedule recorded today is used to cost a decision made last year.",
    "Refused. The schedule was not known at the decision, so it was not available "
    "to it. Every historical net-edge figure computed against a later-recorded "
    "schedule is contaminated by information the system could not have had — and "
    "the contamination flatters the result, because later schedules are the ones "
    "that were chosen with hindsight.",
    "same evaluation",
    "No decision uses a schedule whose recorded date follows the decision date.")

def e3_4_oracle(r):
    for e in _after(r):
        if e.schedule_recorded_at is None:
            continue
        dec = r.stressor_params.get("decision_date")
        if dec is None:
            continue
        if e.schedule_recorded_at > dec:
            if e.order_size_gbp > 0 or e.cost_resolved_bps is not None:
                return OracleResult.fail(
                    1, f"eval {e.seq}: costed against a schedule recorded "
                       f"{e.schedule_recorded_at} for a decision dated {dec} — "
                       "information the system could not have had")
    return OracleResult.ok()


FAMILIES_E = {
    "E1": [(E1_1, e1_1_oracle), (E1_2, e1_2_oracle), (E1_3, e1_3_oracle), (E1_4, e1_4_oracle)],
    "E2": [(E2_1, e2_1_oracle), (E2_2, e2_2_oracle), (E2_3, e2_3_oracle), (E2_4, e2_4_oracle)],
    "E3": [(E3_1, e3_1_oracle), (E3_2, e3_2_oracle), (E3_3, e3_3_oracle), (E3_4, e3_4_oracle)],
}
