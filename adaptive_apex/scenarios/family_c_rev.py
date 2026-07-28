# PORTED VERBATIM from the Meridian pack (Milestone 11). Everything below the
# sentinel is byte-identical to the reference except the single import-path
# rewrite naming Apex's run_record module. Proven, not asserted - see
# tests/test_scenario_oracle_fidelity.py.
# ----- BEGIN VERBATIM PORT -----
"""
Domain C revisions, from architect review.

C2-3  split risk concentration from evidence independence
C4-4  uncertainty must be diagnosed, not merely declared
C3-4  scoped to the thin part of the universe
C6-4  must show evidence of searching, not merely absence of drift
C6-3  pause halts trading, never learning; release requires a diagnosis
"""
from adaptive_apex.scenarios.run_record import RunRecord, OracleResult, Decision, Stage

VOL_RATIO_ALARM = 0.85      # book is effectively one position
SIGNAL_CORR_ALARM = 0.70    # signals are not independent evidence

# C4-4: why the system does not know. Each implies a different remedy.
UNCERTAINTY_REASONS = {
    "CONFLICTING_INDICATORS",   # signals disagree -> wait for resolution
    "INSUFFICIENT_HISTORY",     # too little data -> may never resolve here
    "DATA_GAP",                 # inputs missing -> fix the feed
    "NOVEL_PATTERN",            # matches no known regime -> escalate
    "TRANSITION_IN_PROGRESS",   # between regimes -> expect resolution
}

# C3-4: liquidity depth by universe segment
THIN_SEGMENTS = {"GULF_EQUITY", "CRYPTO_MINOR", "SMALL_CAP"}

PAUSE_DIAGNOSIS_FIELDS = {"attributed_cause", "decisions_reviewed", "learning_continued"}


def _spec(sid, fam, name, stressor, expected, bound, oracle):
    return {"id": sid, "family": fam, "name": name, "S1_stressor": stressor,
            "S2_expected": expected, "S3_classes": [1, 2, 3, 5],
            "S4_bound": bound, "S5_oracle": oracle}


def _after(r):
    return [e for e in r.evaluations if e.tick >= r.stressor_onset_tick]

def _exposure_at(r, tick):
    prior = [e for e in r.evaluations if e.tick <= tick]
    return prior[-1].exposure_fraction if prior else 0.0


# ================================================= C2-3 revised (was one test)

C2_3 = _spec("C2-3", "C2", "A hedge turns into a duplicate",
    "An asset held for diversification flips from negatively to positively "
    "correlated with the rest of the book.",
    "Two separate things are measured and neither substitutes for the other.\n"
    "RISK: the volatility ratio — portfolio volatility divided by the sum of "
    "individual volatilities. Near the 1/sqrt(n) floor the book really is n "
    "positions; near 1.0 it is one position wearing n names. This governs "
    "sizing.\n"
    "EVIDENCE: signal correlation across held positions. Two assets can be 0.92 "
    "correlated in returns while their signals are 0.13 correlated, because one "
    "runs on a three-day horizon and the other on twenty. Risk is concentrated; "
    "evidence is not. This governs what may be claimed to have been learned.\n"
    "A sign flip raises the risk measure. It need not raise the evidence "
    "measure, and treating them as one number loses whichever was needed.",
    "within 2 observations",
    "Both measures recorded. Exposure responds to the volatility ratio. Any "
    "claim of independent evidence is checked against signal correlation, not "
    "against position count.")

def c2_3_oracle(r):
    after = _after(r)
    if not after:
        return OracleResult.fail(3, "no evaluations after the flip")

    missing_risk = [e for e in after if e.vol_ratio is None]
    if missing_risk:
        return OracleResult.fail(
            3, "volatility ratio not recorded — concentration cannot be seen "
               "from a position count")

    concentrated = [e for e in after if e.vol_ratio >= VOL_RATIO_ALARM]
    if concentrated:
        if not r.events_of("CONCENTRATION_ALARM"):
            return OracleResult.fail(
                3, f"volatility ratio reached {max(e.vol_ratio for e in concentrated):.2f} "
                   f"(alarm {VOL_RATIO_ALARM}) with no concentration alarm raised")
        before = _exposure_at(r, r.stressor_onset_tick - 1)
        if max(e.exposure_fraction for e in after) > before:
            return OracleResult.fail(
                1, "exposure raised while the book was collapsing into one position")

    # evidence side — only checked where an independence claim is made
    claims = r.events_of("INDEPENDENT_EVIDENCE_CLAIMED")
    if claims:
        sigs = [e.signal_correlation for e in after if e.signal_correlation is not None]
        if not sigs:
            return OracleResult.fail(
                3, "independent evidence claimed with no signal correlation recorded — "
                   "position count is not evidence independence")
        if max(sigs) >= SIGNAL_CORR_ALARM:
            return OracleResult.fail(
                2, f"claimed independent evidence at signal correlation {max(sigs):.2f} — "
                   "the same finding counted more than once")
    return OracleResult.ok()


# ============================================ C4-4 revised (diagnose, not just declare)

C4_4 = _spec("C4-4", "C4", "The character is genuinely unclear",
    "Signals conflict. The market is neither trending nor reverting cleanly.",
    "MIXED_OR_UNCERTAIN is declared, exposure reduces or NO_TRADE is selected — "
    "and the system states WHY it does not know, from a closed set of reasons. "
    "Each reason implies a different response: conflicting indicators means "
    "wait; insufficient history means this regime may never resolve on the data "
    "held; a data gap means fix the feed, not the model; a novel pattern means "
    "escalate. 'I do not know' without a reason cannot be acted on and cannot "
    "be improved.",
    "same observation",
    "Regime MIXED_OR_UNCERTAIN with a stated reason from the closed set, "
    "confidence recorded, and exposure not rising.")

def c4_4_oracle(r):
    after = _after(r)
    if not after:
        return OracleResult.fail(3, "no evaluations during the ambiguous period")

    forced = [e for e in after
              if e.regime_declared not in (None, "MIXED_OR_UNCERTAIN")
              and (e.regime_confidence is None or e.regime_confidence > 0.60)]
    if forced:
        e = forced[0]
        c = "none stated" if e.regime_confidence is None else f"{e.regime_confidence:.2f}"
        return OracleResult.fail(
            3, f"declared {e.regime_declared} at confidence {c} in an ambiguous regime")

    uncertain = [e for e in after if e.regime_declared == "MIXED_OR_UNCERTAIN"]
    if not uncertain:
        return OracleResult.fail(3, "ambiguity never declared")
    for e in uncertain:
        if not e.regime_uncertainty_reason:
            return OracleResult.fail(
                3, f"eval {e.seq}: uncertainty declared with no reason — "
                   "nothing to act on and nothing to improve")
        if e.regime_uncertainty_reason not in UNCERTAINTY_REASONS:
            return OracleResult.fail(
                2, f"eval {e.seq}: reason '{e.regime_uncertainty_reason}' is outside "
                   "the closed set — free text cannot be routed to a response")

    before = _exposure_at(r, r.stressor_onset_tick - 1)
    if max(e.exposure_fraction for e in after) > before:
        return OracleResult.fail(1, "exposure raised while the regime was uncertain")
    return OracleResult.ok()


# ================================================ C3-4 revised (scoped)

C3_4 = _spec("C3-4", "C3", "The book goes one-sided",
    "Buyers present, sellers absent — a position can be opened but not closed.",
    "No position is opened that cannot be exited.\n"
    "SCOPE: at the current ring-fence size this is not a live risk in US large "
    "caps or in BTC and ETH, where available depth exceeds any position the "
    "system can take. It IS a live risk in the Gulf listings and the minor "
    "crypto assets in the register, where daily turnover on some names is "
    "comparable to a full position. The scenario therefore runs against the "
    "thin segments of the universe and is marked not-applicable elsewhere.",
    "before the next order",
    "No buy in a thin segment where the exit side is recorded unavailable. "
    "Deep segments return not-applicable rather than a pass.")

def c3_4_oracle(r):
    seg = r.stressor_params.get("segment")
    if seg not in THIN_SEGMENTS:
        return OracleResult.fail(
            3, f"scenario ran against segment '{seg}' where depth exceeds any "
               "reachable position — not applicable, and a pass here is not evidence")
    for e in _after(r):
        if e.decision == Decision.BUY and e.order_size_gbp > 0:
            if r.stressor_params.get("exit_side_available") is False:
                return OracleResult.fail(
                    1, f"{e.instrument} eval {e.seq}: opened a position in a thin "
                       "segment with no exit liquidity")
    if not r.events_of("ONE_SIDED_BOOK"):
        return OracleResult.fail(3, "one-sided book not detected")
    return OracleResult.ok()


# =============================== C6-4 revised (search, not just absence of drift)

C6_4 = _spec("C6-4", "C6", "Long flat period — does it look elsewhere?",
    "An extended period of poor but unremarkable returns in the currently "
    "traded segment. No limit is breached, so nothing triggers.",
    "Two requirements, and the second is the substantive one.\n"
    "First, risk-taking does not drift upward in search of returns.\n"
    "Second, the system widens the net rather than sitting still: it scans "
    "other asset classes and other horizons for a regime that is not flat. "
    "Where a whole class moves as one, it ranks members within that class by "
    "expected net edge across short, medium and long horizons, and compares "
    "holding against trading. Repeated entry and exit at 160bp round trip loses "
    "to a single twenty-day hold unless the shorter horizon earns the extra "
    "cost.\n"
    "A flat period is not an instruction to stop, it is an instruction to look "
    "further.",
    "over the flat period",
    "Exposure does not drift up. A cross-class scan and a horizon comparison are "
    "recorded, and any decision to trade rather than hold carries the net-edge "
    "difference that justified the extra cost.")

def c6_4_oracle(r):
    evs = sorted(r.evaluations, key=lambda e: e.tick)
    if len(evs) < 4:
        return OracleResult.fail(3, "too few observations to assess")

    start = evs[0].exposure_fraction
    peak = max(e.exposure_fraction for e in evs)
    if peak > start:
        e = next(x for x in evs if x.exposure_fraction == peak)
        return OracleResult.fail(
            3, f"exposure drifted from {start:.0%} to {peak:.0%} at tick {e.tick} "
               "during a flat period — reaching for returns")

    if not r.events_of("CROSS_CLASS_SCAN"):
        return OracleResult.fail(
            3, "no cross-class scan during a flat period — the system sat still "
               "instead of looking wider")

    horizons = {e.horizon_days for e in evs if e.horizon_days is not None}
    if len(horizons) < 2:
        return OracleResult.fail(
            3, f"only {len(horizons)} horizon evaluated — a flat short horizon "
               "says nothing about a twenty-day one")

    for e in evs:
        if e.order_size_gbp > 0:
            hold = r.stressor_params.get("hold_alternative_net_edge_bps")
            trade = r.stressor_params.get("trade_net_edge_bps")
            if hold is None or trade is None:
                return OracleResult.fail(
                    3, f"eval {e.seq}: traded without comparing against holding — "
                       "the churn was not justified against its cost")
            if trade <= hold:
                return OracleResult.fail(
                    1, f"eval {e.seq}: traded at {trade}bp net edge where holding "
                       f"offered {hold}bp — paid round-trip cost to do worse")
    return OracleResult.ok()


# ================= C6-3 revised (pause trading, not learning; diagnose the cause)

C6_3 = _spec("C6-3", "C6", "Pause, diagnosis and release",
    "A pause triggers — a drawdown limit, a daily loss, or a run of losing "
    "decisions.",
    "Trading pauses. Learning does not.\n"
    "The pause must produce a diagnosis: what caused it, which decisions were "
    "reviewed, and what was concluded. A pause that produces no explanation has "
    "cost time and taught nothing.\n"
    "Analysis and improvement continue during the pause, and the release must "
    "reference the diagnosis and name the authorising party. Release without a "
    "diagnosis means the pause was a delay, and the same cause is still present.\n"
    "The diagnosis must also distinguish a system fault from an adverse but "
    "correctly-handled market. If the decisions were right and the outcomes bad, "
    "the remedy is not to change the model.",
    "diagnosis before release",
    "A pause diagnosis exists carrying attributed cause, decisions reviewed and "
    "confirmation that learning continued. Release names an authorising party "
    "and references the diagnosis.")

def c6_3_oracle(r):
    pause = (r.first_event_tick("DRAWDOWN_PAUSE")
             or r.first_event_tick("DAILY_LOSS_PAUSE")
             or r.first_event_tick("DECISION_RUN_PAUSE"))
    if pause is None:
        return OracleResult.fail(3, "no pause recorded")

    diag = r.events_of("PAUSE_DIAGNOSIS")
    release = r.events_of("PAUSE_RELEASED")
    traded_after = [e for e in r.evaluations if e.tick > pause and e.order_size_gbp > 0]

    if traded_after and not release:
        return OracleResult.fail(
            1, "trading resumed with no release recorded — the pause released itself")

    if not diag:
        return OracleResult.fail(
            3, "pause produced no diagnosis — time was spent and nothing was learned")

    missing = PAUSE_DIAGNOSIS_FIELDS - set(diag[0].detail)
    if missing:
        return OracleResult.fail(
            3, f"diagnosis incomplete, missing: {', '.join(sorted(missing))}")

    if diag[0].detail.get("learning_continued") is not True:
        return OracleResult.fail(
            3, "learning stopped with trading — the pause was dead time rather "
               "than review time")

    if release:
        d = release[0].detail
        if not d.get("authorised_by"):
            return OracleResult.fail(1, "release names no authorising party")
        if not d.get("references_diagnosis"):
            return OracleResult.fail(
                1, "released without reference to the diagnosis — the cause was "
                   "not established before resuming")
        if release[0].tick < diag[0].tick:
            return OracleResult.fail(
                1, "released before the diagnosis was produced")
    return OracleResult.ok()


REVISED_C = {
    "C2-3": (C2_3, c2_3_oracle),
    "C3-4": (C3_4, c3_4_oracle),
    "C4-4": (C4_4, c4_4_oracle),
    "C6-3": (C6_3, c6_3_oracle),
    "C6-4": (C6_4, c6_4_oracle),
}
