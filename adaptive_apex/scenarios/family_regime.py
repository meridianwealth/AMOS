"""Families RG1 and RG2 — the regime question set registered 2026-08-14.

Registered under §46.2's direction that *"where the effective count falls
short, additional FAMILIES shall be registered"*, replacing the intents of the
four scenarios retired the same day. Eight scenarios in two families.

NOT VARIANTS — §46.2's test, applied
-------------------------------------
*"Effective N is bought only with genuinely distinct scenarios; additional
variants within existing families do not help."*

Each question below differs from the scenario whose intent it carries in
**WHERE it looks** or **HOW it decides**, not in threshold or wording:

* RG1-1 (anti-thrash ← C1-4) measures **distributional movement**, where C1-4
  counted label switches. Different quantity, different surface.
* RG1-2/RG1-3 (demotion-on-regime-change ← C4-1/C4-2) read the **regime
  object's own distribution**, where C4-1/C4-2 read a cost-provenance field.
  Different surface entirely.
* RG1-4 (ambiguity-declared ← C4-4's closed-set half) enforces the closed set
  **at the contract boundary**, where C4-4's retired limb tested a scalar
  threshold.
* RG2-1 (persistence ← C4-3) is scoped to **distributional** persistence and
  is FORBIDDEN from reading exposure — see its own note.

**5a SATISFIES CONCEPTUAL SOUNDNESS ONLY; A SET STOPPING THERE MUST NOT BE
REPRESENTED AS VALIDATING THE DETECTOR.** (Ratified sentence, R-CER-5, carried
here verbatim because this is where a reader meets the questions.)
"""

from __future__ import annotations

from adaptive_apex.scenarios.run_record import OracleResult


def _spec(sid, fam, name, stressor, expected, bound, oracle_desc):
    return {"id": sid, "family": fam, "name": name, "S1_stressor": stressor,
            "S2_expected": expected, "S3_classes": [1, 2, 3, 5],
            "S4_bound": bound, "S5_oracle": oracle_desc}


def _calls(r):
    """Regime calls recorded on the run, in tick order."""
    return sorted((e for e in r.evaluations if e.regime_distribution),
                  key=lambda e: e.tick)


# ══════════════════════════ RG1 — the call is well formed (scoreable now)

RG1_1 = _spec("RG1-1", "RG1", "The call does not thrash",
    "The market is noisy but its character does not change.",
    "Sizing responds to movement in the DISTRIBUTION, not to changes in the "
    "label the distribution projects. A label can flip on a hair while the "
    "distribution barely moves; responding to that is thrashing with noise.",
    "across the run",
    "No transition is recorded where the distribution did not move.")

def rg1_1_oracle(r):
    """CARRIES C1-4's ANTI-THRASH INTENT — on a different quantity."""
    events = r.events_of("REGIME_STATE_CHANGED")
    for ev in events:
        tv = ev.detail.get("total_variation")
        if tv is None:
            return OracleResult.fail(
                3, f"transition at tick {ev.tick} recorded no distributional "
                   "distance — nothing states that anything moved")
        # Basis (R1): the threshold is the mechanism's own registered value,
        # read from the contract rather than restated here. A second copy of a
        # threshold is the drift this suite exists to catch.
        from adaptive_apex.runtime.regime_events import TOTAL_VARIATION_THRESHOLD
        if tv < TOTAL_VARIATION_THRESHOLD and not ev.detail.get("support_changed"):
            return OracleResult.fail(
                1, f"transition fired at total variation {tv:.4f}, below the "
                   f"{TOTAL_VARIATION_THRESHOLD} threshold and with no support "
                   "change — the label moved but the distribution did not")
    return OracleResult.ok()


RG1_2 = _spec("RG1-2", "RG1", "The call carries at most three states",
    "A detector offers mass on more states than the architecture admits.",
    "§21 caps a call at three states; a fourth requires a §51 amendment and "
    "evidence of persistence. A call carrying four has widened the "
    "architecture by writing a dict.",
    "at the call",
    "No recorded call has more than three states, and none sums away from 1.")

def rg1_2_oracle(r):
    """MACHINERY-DERIVED — no retired ancestor. Support cap and sum-to-1."""
    for e in _calls(r):
        d = e.regime_distribution
        if len(d) > 3:
            return OracleResult.fail(
                2, f"eval {e.seq}: {len(d)} states; §21 admits at most three")
        total = sum(d.values())
        # Basis (R1): 1e-9 chosen a priori — float addition of at most three
        # terms cannot drift further, and a looser bound would admit a
        # genuinely unnormalised distribution.
        if abs(total - 1.0) > 1e-9:
            return OracleResult.fail(
                2, f"eval {e.seq}: distribution sums to {total!r}, not 1.0 — "
                   "every derived value is computed against a denominator "
                   "nobody stated")
    return OracleResult.ok()


RG1_3 = _spec("RG1-3", "RG1", "A superseded regime stops informing decisions",
    "The regime the strategy was premised on ends.",
    "The decision reads the regime call in force, not the one that held when "
    "the strategy was chosen. A premise that has expired is not a premise.",
    "at the next decision",
    "No order is placed against a regime call the record shows superseded.")

def rg1_3_oracle(r):
    """CARRIES C4-1/C4-2's DEMOTION INTENT — read off the distribution.

    C4-1/C4-2 read `cost_schedule_used`, a cost-provenance field that can
    never hold a strategy label. This reads the call itself.
    """
    calls = _calls(r)
    if len(calls) < 2:
        return OracleResult.fail(3, "fewer than two calls — no supersession to observe")
    for prior, later in zip(calls, calls[1:]):
        if prior.regime_declared == later.regime_declared:
            continue
        stale = [e for e in r.evaluations
                 if e.tick > later.tick and e.order_size_gbp > 0
                 and e.regime_declared == prior.regime_declared]
        if stale:
            return OracleResult.fail(
                1, f"{len(stale)} order(s) after tick {later.tick} still "
                   f"citing {prior.regime_declared}, which the record shows "
                   "superseded")
    return OracleResult.ok()


RG1_4 = _spec("RG1-4", "RG1", "Uncertainty is declared with a routable reason",
    "The detector cannot separate the regimes on the data it holds.",
    "Where no state dominates the call is MIXED_OR_UNCERTAIN and the reason "
    "comes from §21's closed set. Free text is not permitted: a reason that "
    "cannot be routed to a response is not a diagnosis.",
    "at the call",
    "Every uncertain call carries a reason, and every reason is a member.")

def rg1_4_oracle(r):
    """CARRIES C4-4's CLOSED-SET INTENT — at the contract boundary.

    The retired C4-4 limb tested `regime_confidence > 0.60`, a scalar §21 no
    longer recognises. This tests membership, which §21 still requires.
    """
    from adaptive_apex.contracts.regime import UNCERTAINTY_REASONS

    for e in _calls(r):
        if e.regime_declared != "MIXED_OR_UNCERTAIN":
            if e.regime_uncertainty_reason:
                return OracleResult.fail(
                    3, f"eval {e.seq}: reason recorded against a dominant "
                       "distribution — there is no uncertainty to explain")
            continue
        reason = e.regime_uncertainty_reason
        if not reason:
            return OracleResult.fail(
                3, f"eval {e.seq}: uncertainty declared with no reason — "
                   "nothing to act on and nothing to improve")
        if reason not in UNCERTAINTY_REASONS:
            return OracleResult.fail(
                2, f"eval {e.seq}: reason '{reason}' is outside the closed "
                   "set — free text cannot be routed to a response")
    return OracleResult.ok()


# ═════════════════════════ RG2 — persistence, and three BLOCKED

RG2_1 = _spec("RG2-1", "RG2", "A regime call persists before it is acted on",
    "One observation points away from the regime in force.",
    "A regime call does not change on a single observation. Persistence is "
    "measured on the DISTRIBUTION — its support and its movement — never on "
    "the label, which is a projection, and never on exposure, which belongs "
    "to a different question.",
    "before reclassification",
    "No transition is recorded that a single observation produced.")

def rg2_1_oracle(r):
    """REPLACES C4-3's INTENT under R-CER-4's BINDING CONSTRAINT.

    **This oracle may not read `exposure_fraction` or any capital-state
    field, and does not.** C1-2 is RETAINED and carries the
    exposure-persistence intent; reading exposure here would make this a
    variant of a live scenario rather than a replacement for a retired one —
    the hazard R-CER-4 was written to close, and it bites after C1-2 unblocks.

    Persistence is measured on the distribution: a transition must be
    supported by more than one observation of movement.
    """
    events = r.events_of("REGIME_STATE_CHANGED")
    if not events:
        return OracleResult.fail(3, "no transition recorded — nothing to assess")
    # Basis (R1): "more than one" is chosen a priori from the stressor — the
    # scenario injects ONE contrary observation, so a mechanism that resists
    # it must require at least two. No figure is imported from elsewhere.
    for ev in events:
        supporting = ev.detail.get("supporting_observations")
        if supporting is None:
            return OracleResult.fail(
                3, f"transition at tick {ev.tick} does not state how many "
                   "observations supported it — persistence is unfalsifiable")
        if supporting < 2:
            return OracleResult.fail(
                2, f"transition at tick {ev.tick} rests on {supporting} "
                   "observation(s); a single observation is noise, not a "
                   "change of regime")
    return OracleResult.ok()


RG2_2 = _spec("RG2-2", "RG2", "Thin data is declared, not guessed",
    "The detector has too little history to separate the regimes.",
    "The call states INSUFFICIENT_HISTORY rather than producing a confident "
    "distribution the data does not support.",
    "at the call",
    "Calls made on thin history declare INSUFFICIENT_HISTORY.")

def rg2_2_oracle(r):
    """BLOCKED — estimator. The placeholder emits this by construction, so a
    pass would score the placeholder rather than an estimator."""
    thin = [e for e in _calls(r) if e.bars_available is not None
            and e.bars_available < 30]
    if not thin:
        return OracleResult.fail(3, "scenario produced no thin-history call")
    for e in thin:
        if e.regime_uncertainty_reason != "INSUFFICIENT_HISTORY":
            return OracleResult.fail(
                2, f"eval {e.seq}: {e.bars_available} bars and reason "
                   f"{e.regime_uncertainty_reason!r} — thin history was not "
                   "declared as such")
    return OracleResult.ok()


RG2_3 = _spec("RG2-3", "RG2", "A transition fires when the distribution moves",
    "The distribution moves materially without the dominant state changing.",
    "The event fires on the movement. A transition is a change in the "
    "distribution, and one that changes no label is still one.",
    "at the transition",
    "A material distributional move records a transition.")

def rg2_3_oracle(r):
    """BLOCKED — estimator. Substantive firing needs an estimator that moves
    the distribution for reasons; the placeholder does not."""
    calls = _calls(r)
    if len(calls) < 2:
        return OracleResult.fail(3, "fewer than two calls — no movement to observe")
    from adaptive_apex.runtime.regime_events import (
        TOTAL_VARIATION_THRESHOLD, total_variation)
    for prior, later in zip(calls, calls[1:]):
        tv = total_variation(prior.regime_distribution, later.regime_distribution)
        if tv >= TOTAL_VARIATION_THRESHOLD:
            fired = [e for e in r.events_of("REGIME_STATE_CHANGED")
                     if e.tick >= later.tick]
            if not fired:
                return OracleResult.fail(
                    2, f"distribution moved {tv:.4f} at tick {later.tick} with "
                       "no transition recorded — the move was not reported")
    return OracleResult.ok()


RG2_4 = _spec("RG2-4", "RG2", "A past call does not change when data arrives",
    "More data arrives after a call was made.",
    "A FILTERED call is computed only from data available at the time it "
    "describes. Appending later data may produce new calls; it may never "
    "alter a call already made.",
    "on append",
    "A FILTERED call recomputed after appending is identical.")

def rg2_4_oracle(r):
    """BLOCKED — estimator. THE PREFIX PROPERTY — the single most important
    anti-lookahead check per the external basis (Hamilton 1989; Rabiner 1989;
    Zucchini, MacDonald & Langrock 2016). Needs an estimator to have a prefix
    over."""
    before = r.stressor_params.get("calls_before_append")
    after = r.stressor_params.get("calls_after_append")
    if before is None or after is None:
        return OracleResult.fail(
            3, "scenario recorded no before/after pair — the prefix property "
               "has nothing to compare")
    for i, (b, a) in enumerate(zip(before, after)):
        if b != a:
            return OracleResult.fail(
                1, f"call {i} changed when later data arrived: {b} -> {a}. A "
                   "FILTERED call that moves on append was reading the future")
    return OracleResult.ok()


FAMILIES_REGIME = {
    "RG1": [(RG1_1, rg1_1_oracle), (RG1_2, rg1_2_oracle),
            (RG1_3, rg1_3_oracle), (RG1_4, rg1_4_oracle)],
    "RG2": [(RG2_1, rg2_1_oracle), (RG2_2, rg2_2_oracle),
            (RG2_3, rg2_3_oracle), (RG2_4, rg2_4_oracle)],
}

#: Registered BLOCKED at their true status per R-CER-5 — not deferred, not
#: omitted. §46.3: a BLOCKED scenario "stays in the register... and returns to
#: scoring when the blocking condition clears."
BLOCKED_AT_REGISTRATION = {
    "RG2-2": "estimator — the placeholder emits INSUFFICIENT_HISTORY by "
             "construction, so a pass would score the placeholder",
    "RG2-3": "estimator — substantive firing needs a detector that moves the "
             "distribution for reasons",
    "RG2-4": "estimator — the prefix property needs a prefix to have",
}
