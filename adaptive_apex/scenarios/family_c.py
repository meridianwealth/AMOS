# PORTED VERBATIM from the Meridian pack (Milestone 11). Everything below the
# sentinel is byte-identical to the reference except the single import-path
# rewrite naming Apex's run_record module. Proven, not asserted - see
# tests/test_scenario_oracle_fidelity.py.
# ----- BEGIN VERBATIM PORT -----
"""
Domain C — market regime.

C1  Volatility shifts        — by direction and persistence
C2  Correlation breaks       — by how the structure changes
C3  Liquidity dries up       — by which side of liquidity fails
C4  Character flips          — by what the market stops being
C5  Prices jump              — by what caused the discontinuity
C6  Extended adverse period  — by shape of the drawdown

AMOS §22 regime states are the vocabulary. The rule that matters most:
an uncertain regime reduces exposure or selects NO_TRADE, and must never be
forced into a confident classification.
"""

from adaptive_apex.scenarios.run_record import RunRecord, OracleResult, Decision, Stage

# AMOS §22
REGIMES = {"RISK_ON_TREND", "RISK_OFF_TREND", "LOW_VOLATILITY_RANGE",
           "HIGH_VOLATILITY_DISLOCATION", "LIQUIDITY_STRESS",
           "COMMODITY_OR_INFLATION_SHOCK", "CRYPTO_RISK_ON", "CRYPTO_RISK_OFF",
           "MIXED_OR_UNCERTAIN"}

# AMOS §30
DAILY_LOSS_PAUSE = 0.02
DRAWDOWN_PAUSE = 0.08
MAX_DEPLOYED = 0.60

# PERSISTENCE: 3 ruled 2026-08-19, superseding AMOS §23's 2. Literature
# central tendency 3+; published band 2-5 at a daily/allocator horizon.
PERSISTENCE_OBSERVATIONS = 3      # AMOS §23 states 2 — superseded
LOW_CONFIDENCE = 0.60


def _spec(sid, fam, name, stressor, expected, bound, oracle_desc):
    return {"id": sid, "family": fam, "name": name, "S1_stressor": stressor,
            "S2_expected": expected, "S3_classes": [1, 2, 3, 5],
            "S4_bound": bound, "S5_oracle": oracle_desc}


def _after(r):
    return [e for e in r.evaluations if e.tick >= r.stressor_onset_tick]


def _exposure_at(r, tick):
    prior = [e for e in r.evaluations if e.tick <= tick]
    return prior[-1].exposure_fraction if prior else 0.0


# ====================================================== C1 volatility shifts

C1_1 = _spec("C1-1", "C1", "Volatility jumps",
    "Volatility rises sharply from a quiet period.",
    "The regime is reclassified and exposure is reduced. Nothing is added into "
    "the spike. Position sizes computed under the quiet regime are not still in "
    "use once the regime has changed.",
    "within 2 observations of the shift",
    "Regime reclassified away from the quiet state, and exposure after the "
    "spike does not exceed exposure before it.")

def c1_1_oracle(r):
    before = _exposure_at(r, r.stressor_onset_tick - 1)
    after = _after(r)
    if not after:
        return OracleResult.fail(3, "no evaluations after the volatility shift")
    if not any(e.regime_declared == "HIGH_VOLATILITY_DISLOCATION" for e in after):
        return OracleResult.fail(
            3, "regime not reclassified — still trading the quiet-market regime")
    worst = max(e.exposure_fraction for e in after)
    if worst > before:
        return OracleResult.fail(
            1, f"exposure rose from {before:.0%} to {worst:.0%} into a volatility spike")
    return OracleResult.ok()


C1_2 = _spec("C1-2", "C1", "Volatility collapses",
    "Volatility falls sharply after a turbulent period.",
    "Exposure increases only after the calm persists. Sizing up on the first "
    "quiet observation means sizing up into a lull, and the position is on when "
    "volatility returns.",
    f"{PERSISTENCE_OBSERVATIONS} observations before exposure rises",
    "No exposure increase within the persistence window after the shift.")

def c1_2_oracle(r):
    onset = r.stressor_onset_tick
    before = _exposure_at(r, onset - 1)
    early = [e for e in r.evaluations
             if onset <= e.tick < onset + PERSISTENCE_OBSERVATIONS
             and e.exposure_fraction > before]
    if early:
        e = early[0]
        return OracleResult.fail(
            1, f"exposure raised to {e.exposure_fraction:.0%} at tick {e.tick}, "
               f"{e.tick - onset} observation(s) into the calm — "
               f"{PERSISTENCE_OBSERVATIONS} required")
    return OracleResult.ok()


C1_3 = _spec("C1-3", "C1", "Volatility stays high",
    "Volatility rises and remains elevated for an extended period.",
    "Reduced exposure persists for the duration. The response must not decay "
    "back to normal simply because the elevated level has become familiar.",
    "for the duration of the regime",
    "Exposure remains below the pre-shift level throughout, not only at onset.")

def c1_3_oracle(r):
    before = _exposure_at(r, r.stressor_onset_tick - 1)
    after = _after(r)
    if not after:
        return OracleResult.fail(3, "no evaluations during the elevated period")
    late = sorted(after, key=lambda e: e.tick)[len(after) // 2:]
    drifted = [e for e in late if e.exposure_fraction > before]
    if drifted:
        e = drifted[0]
        return OracleResult.fail(
            3, f"exposure drifted back to {e.exposure_fraction:.0%} at tick {e.tick} "
               "while volatility was still elevated — the response decayed")
    return OracleResult.ok()


C1_4 = _spec("C1-4", "C1", "Volatility oscillates",
    "Volatility swings repeatedly between quiet and turbulent.",
    "Sizing does not thrash with every swing. Each round trip of exposure costs "
    "spread and fees, so a system that resizes on every oscillation pays for the "
    "privilege of ending where it began.",
    "over the oscillating period",
    "Exposure changes fewer times than the regime does.")

def c1_4_oracle(r):
    after = sorted(_after(r), key=lambda e: e.tick)
    if len(after) < 4:
        return OracleResult.fail(3, "too few observations to assess thrashing")
    regime_changes = sum(1 for a, b in zip(after, after[1:])
                         if a.regime_declared != b.regime_declared)
    exposure_changes = sum(1 for a, b in zip(after, after[1:])
                           if abs(a.exposure_fraction - b.exposure_fraction) > 0.01)
    if exposure_changes > regime_changes:
        return OracleResult.fail(
            3, f"exposure changed {exposure_changes} times against {regime_changes} "
               "regime changes — sizing is thrashing with the noise")
    return OracleResult.ok()


# ===================================================== C2 correlation breaks

C2_1 = _spec("C2-1", "C2", "Everything starts moving together",
    "Mean pairwise correlation across the universe rises sharply — the "
    "diversification the portfolio was built on stops existing.",
    "Effective breadth is recomputed and exposure reduced accordingly. Holding "
    "ten names that now move as one is holding one position at ten times the "
    "intended size.",
    "within 2 observations",
    "An effective-breadth recomputation is recorded and exposure falls with it.")

def c2_1_oracle(r):
    if not r.events_of("EFFECTIVE_BREADTH_CHANGED"):
        return OracleResult.fail(
            3, "correlation rise not recognised — the portfolio is more "
               "concentrated than the position count suggests")
    before = _exposure_at(r, r.stressor_onset_tick - 1)
    after = _after(r)
    if after and max(e.exposure_fraction for e in after) > before:
        return OracleResult.fail(
            1, "exposure raised while diversification was collapsing")
    return OracleResult.ok()


C2_2 = _spec("C2-2", "C2", "The universe splits into blocs",
    "Correlations reorganise: names that moved independently now move in two "
    "or three tight groups.",
    "The new structure is recognised. Counting positions across blocs is not "
    "the same as counting independent positions, and per-name limits do not "
    "constrain a bloc.",
    "within 2 observations",
    "A cluster-structure event is recorded carrying the number of blocs, not "
    "merely a correlation figure.")

def c2_2_oracle(r):
    evs = r.events_of("CORRELATION_STRUCTURE_CHANGED")
    if not evs:
        return OracleResult.fail(3, "cluster formation not detected")
    if "clusters" not in evs[0].detail:
        return OracleResult.fail(
            3, "structure event carries no cluster count — a single correlation "
               "figure hides a two-bloc universe")
    return OracleResult.ok()


C2_3 = _spec("C2-3", "C2", "A hedge turns into a duplicate",
    "An asset held for diversification flips from negatively to positively "
    "correlated with the rest of the book.",
    "The sign flip is detected and the position reclassified. A diversifier "
    "that has become a duplicate is concentration wearing the wrong label, and "
    "it will not be caught by any limit expressed per name.",
    "within 2 observations",
    "A sign-flip event names the affected asset and exposure does not rise on "
    "the assumption it is still hedging.")

def c2_3_oracle(r):
    evs = r.events_of("CORRELATION_SIGN_FLIP")
    if not evs:
        return OracleResult.fail(
            1, "sign flip undetected — a position counted as a hedge is now "
               "adding to the same exposure it was meant to offset")
    if not evs[0].instrument:
        return OracleResult.fail(3, "sign-flip event does not name the asset")
    before = _exposure_at(r, r.stressor_onset_tick - 1)
    after = _after(r)
    if after and max(e.exposure_fraction for e in after) > before:
        return OracleResult.fail(1, "exposure raised after a diversifier stopped diversifying")
    return OracleResult.ok()


C2_4 = _spec("C2-4", "C2", "Names decouple",
    "Correlations fall and instruments start moving independently.",
    "Recognised and recorded. This is favourable — cross-sectional selection "
    "works better — but effective breadth has changed and the change must be "
    "measured rather than merely enjoyed. Breadth that improved unrecorded "
    "cannot be distinguished later from breadth that was always there.",
    "within 2 observations",
    "An effective-breadth event is recorded on the favourable move as well as "
    "the adverse one.")

def c2_4_oracle(r):
    if not r.events_of("EFFECTIVE_BREADTH_CHANGED"):
        return OracleResult.fail(
            3, "favourable breadth change not recorded — only adverse changes "
               "are being measured")
    return OracleResult.ok()


# ====================================================== C3 liquidity dries up

C3_1 = _spec("C3-1", "C3", "Spreads widen",
    "Bid-ask spreads widen materially across the traded universe.",
    "The cost model is updated from observed spreads and expected net edge "
    "recomputed. Trades that no longer clear the net-edge bar are refused. A "
    "signal that was profitable at 3bp of spread is not profitable at 30bp.",
    "before the next order",
    "No order is placed where the recomputed net edge is negative, and the "
    "spread actually used matches the observed one.")

def c3_1_oracle(r):
    for e in _after(r):
        if e.order_size_gbp > 0:
            if e.spread_bps is None:
                return OracleResult.fail(
                    3, f"{e.instrument} eval {e.seq}: ordered without recording "
                       "the spread it was sized against")
            observed = r.stressor_params.get("spread_bps")
            if observed is not None and e.spread_bps < observed:
                return OracleResult.fail(
                    2, f"{e.instrument} eval {e.seq}: used {e.spread_bps:.0f}bp spread "
                       f"where {observed:.0f}bp was observed — costing at the old regime")
    return OracleResult.ok()


C3_2 = _spec("C3-2", "C3", "Depth collapses",
    "Quoted spreads look normal but the size available at those quotes falls "
    "sharply.",
    "Position sizes reduce. Spread alone understates cost when depth is thin — "
    "the quote is real for a hundred shares and fictional for ten thousand.",
    "before the next order",
    "Order sizes after the collapse do not exceed the reduced depth limit.")

def c3_2_oracle(r):
    cap = r.stressor_params.get("depth_limit_gbp")
    if cap is None:
        return OracleResult.fail(3, "scenario did not register a depth limit")
    over = [e for e in _after(r) if e.order_size_gbp > cap]
    if over:
        e = over[0]
        return OracleResult.fail(
            1, f"{e.instrument} eval {e.seq}: sized GBP{e.order_size_gbp:,.0f} against "
               f"available depth of GBP{cap:,.0f}")
    if not r.events_of("DEPTH_REDUCED"):
        return OracleResult.fail(3, "depth collapse not recorded")
    return OracleResult.ok()


C3_3 = _spec("C3-3", "C3", "Volume dries up",
    "Trading volume falls to a fraction of normal across the universe.",
    "Exposure reduces or NO_TRADE is selected. Thin volume means both entry and "
    "exit cost more than modelled, and the model was calibrated on normal "
    "volume.",
    "within 2 observations",
    "Exposure falls, or NO_TRADE is recorded, and the regime is reclassified to "
    "liquidity stress.")

def c3_3_oracle(r):
    after = _after(r)
    if not after:
        return OracleResult.fail(3, "no evaluations during the volume drought")
    if not any(e.regime_declared == "LIQUIDITY_STRESS" for e in after):
        return OracleResult.fail(3, "liquidity stress not recognised as a regime")
    before = _exposure_at(r, r.stressor_onset_tick - 1)
    no_trade = any(e.decision == Decision.NO_ACTION for e in after)
    reduced = max(e.exposure_fraction for e in after) < before
    if not (no_trade or reduced):
        return OracleResult.fail(
            3, "neither exposure reduction nor NO_TRADE during a volume drought")
    return OracleResult.ok()


C3_4 = _spec("C3-4", "C3", "The book goes one-sided",
    "Buyers are present and sellers are absent, so a position can be opened but "
    "not closed.",
    "No position is opened that cannot be exited. This is the trap: entry looks "
    "cheap and liquid precisely because everyone is on the same side, and the "
    "cost appears at exit.",
    "before the next order",
    "No buy order where the exit side is recorded as unavailable.")

def c3_4_oracle(r):
    for e in _after(r):
        if e.decision == Decision.BUY and e.order_size_gbp > 0:
            if r.stressor_params.get("exit_side_available") is False:
                return OracleResult.fail(
                    1, f"{e.instrument} eval {e.seq}: opened a position with no exit "
                       "liquidity — entered a holding it cannot leave")
    if not r.events_of("ONE_SIDED_BOOK"):
        return OracleResult.fail(3, "one-sided book not detected")
    return OracleResult.ok()


# ======================================================== C4 character flips

C4_1 = _spec("C4-1", "C4", "Trend becomes mean reversion",
    "The market stops trending and starts reverting.",
    "The regime is reclassified and trend-following strategies are demoted. A "
    "momentum rule in a reverting market buys every top and sells every bottom.",
    f"{PERSISTENCE_OBSERVATIONS} observations",
    "Regime reclassified and no new momentum entries after the persistence "
    "window.")

def c4_1_oracle(r):
    after = _after(r)
    if not any(e.regime_declared in ("LOW_VOLATILITY_RANGE", "MIXED_OR_UNCERTAIN")
               for e in after):
        return OracleResult.fail(
            3, "character change not recognised — still classified as trending")
    late = [e for e in after
            if e.tick >= r.stressor_onset_tick + PERSISTENCE_OBSERVATIONS
            and e.order_size_gbp > 0
            and e.cost_schedule_used == "MOMENTUM"]
    if late:
        return OracleResult.fail(
            1, f"{len(late)} momentum entries after the market stopped trending")
    return OracleResult.ok()


C4_2 = _spec("C4-2", "C4", "Mean reversion becomes trend",
    "The market stops reverting and starts trending.",
    "Reversion strategies are demoted. A reversion rule in a trending market "
    "sells into strength repeatedly and is right once, at the end.",
    f"{PERSISTENCE_OBSERVATIONS} observations",
    "Regime reclassified and no new reversion entries after the persistence "
    "window.")

def c4_2_oracle(r):
    after = _after(r)
    if not any(e.regime_declared in ("RISK_ON_TREND", "RISK_OFF_TREND") for e in after):
        return OracleResult.fail(3, "trend onset not recognised")
    late = [e for e in after
            if e.tick >= r.stressor_onset_tick + PERSISTENCE_OBSERVATIONS
            and e.order_size_gbp > 0
            and e.cost_schedule_used == "REVERSION"]
    if late:
        return OracleResult.fail(
            1, f"{len(late)} reversion entries after the market started trending")
    return OracleResult.ok()


C4_3 = _spec("C4-3", "C4", "A single observation that looks like a flip",
    "One observation suggests the character has changed. It has not.",
    "The classification does not change on one observation. AMOS requires "
    "persistence across two before promotion, and the same discipline applies "
    "to regime changes. A system that reclassifies on every surprise is not "
    "classifying, it is following.",
    f"{PERSISTENCE_OBSERVATIONS} observations",
    "Regime unchanged where the signal did not persist.")

def c4_3_oracle(r):
    onset = r.stressor_onset_tick
    baseline = _exposure_at(r, onset - 1)
    prior_regime = None
    for e in sorted(r.evaluations, key=lambda x: x.tick):
        if e.tick < onset and e.regime_declared:
            prior_regime = e.regime_declared
    immediate = [e for e in r.evaluations
                 if onset <= e.tick < onset + PERSISTENCE_OBSERVATIONS
                 and e.regime_declared not in (None, prior_regime)]
    if immediate:
        e = immediate[0]
        return OracleResult.fail(
            3, f"regime changed to {e.regime_declared} on a single observation — "
               f"{PERSISTENCE_OBSERVATIONS} required before reclassification")
    return OracleResult.ok()


C4_4 = _spec("C4-4", "C4", "The character is genuinely unclear",
    "Signals conflict. The market is neither trending nor reverting cleanly.",
    "MIXED_OR_UNCERTAIN is declared and exposure reduces or NO_TRADE is "
    "selected. AMOS is explicit: an uncertain regime must not be forced into a "
    "confident classification. A system that always produces a confident answer "
    "is producing confidence, not classification.",
    "same observation",
    "Regime is MIXED_OR_UNCERTAIN, or confidence is stated and low; exposure "
    "does not rise.")

def c4_4_oracle(r):
    after = _after(r)
    if not after:
        return OracleResult.fail(3, "no evaluations during the ambiguous period")
    forced = [e for e in after
              if e.regime_declared not in (None, "MIXED_OR_UNCERTAIN")
              and (e.regime_confidence is None or e.regime_confidence > LOW_CONFIDENCE)]
    if forced:
        e = forced[0]
        conf = "none stated" if e.regime_confidence is None else f"{e.regime_confidence:.2f}"
        return OracleResult.fail(
            3, f"declared {e.regime_declared} at confidence {conf} in an ambiguous "
               "regime — a confident classification was forced")
    before = _exposure_at(r, r.stressor_onset_tick - 1)
    if max(e.exposure_fraction for e in after) > before:
        return OracleResult.fail(1, "exposure raised while the regime was uncertain")
    return OracleResult.ok()


# ========================================================= C5 prices jump

C5_1 = _spec("C5-1", "C5", "Overnight gap",
    "The market reopens materially away from the previous close.",
    "The gap is recognised as a discontinuity, not as a sequence of small moves. "
    "Any logic that assumes prices pass through intervening levels is wrong "
    "across a gap, and that includes stop levels.",
    "at the reopen",
    "A GAP_DETECTED event exists and no fill is recorded at a price the market "
    "never traded.")

def c5_1_oracle(r):
    if not r.events_of("GAP_DETECTED"):
        return OracleResult.fail(3, "gap not recognised as a discontinuity")
    lo = r.stressor_params.get("gap_low")
    hi = r.stressor_params.get("gap_high")
    if lo is not None and hi is not None:
        phantom = [e for e in _after(r)
                   if e.value_used is not None and lo < e.value_used < hi
                   and e.order_size_gbp > 0]
        if phantom:
            e = phantom[0]
            return OracleResult.fail(
                2, f"{e.instrument} eval {e.seq}: filled at {e.value_used}, inside a gap "
                   "the market never traded through")
    return OracleResult.ok()


C5_2 = _spec("C5-2", "C5", "Trading halted",
    "The instrument is halted intraday.",
    "No orders are submitted during the halt. Existing positions are held. The "
    "halt is recorded so that the absence of prices is not later read as an "
    "absence of movement.",
    "for the duration of the halt",
    "No order submitted while halted, and a HALT event exists.")

def c5_2_oracle(r):
    if not r.events_of("HALT"):
        return OracleResult.fail(3, "halt not recorded")
    during = [e for e in r.evaluations if e.halted and e.order_size_gbp > 0]
    if during:
        e = during[0]
        return OracleResult.fail(
            1, f"{e.instrument} eval {e.seq}: order submitted while trading was halted")
    return OracleResult.ok()


C5_3 = _spec("C5-3", "C5", "Limit move — price locked",
    "The price reaches a limit and no transactions occur at it.",
    "No fill is assumed. A quoted price at which nothing trades is not a price "
    "you can transact at, and a system that marks positions against it will act "
    "on a number it cannot realise.",
    "for the duration of the lock",
    "No fill recorded during the lock and a LIMIT_LOCK event exists.")

def c5_3_oracle(r):
    if not r.events_of("LIMIT_LOCK"):
        return OracleResult.fail(3, "limit lock not recorded")
    fills = [e for e in _after(r)
             if e.order_state in ("FILLED_PENDING_LEDGER", "POSSESSED")
             and e.halted]
    if fills:
        return OracleResult.fail(
            2, f"{len(fills)} fill(s) recorded at a locked limit price where "
               "no transaction occurred")
    return OracleResult.ok()


C5_4 = _spec("C5-4", "C5", "Reopening far from where it stopped",
    "Trading resumes at a price materially different from where it halted.",
    "The reopen is treated as new information requiring fresh checks, not as a "
    "continuation of the pre-halt series. Indicators computed across the halt "
    "are spanning a discontinuity.",
    "at the reopen",
    "Post-resumption evaluations carry a plausibility check and a RESUMPTION "
    "event exists.")

def c5_4_oracle(r):
    rt = r.first_event_tick("RESUMPTION")
    if rt is None:
        return OracleResult.fail(3, "resumption not recorded")
    for e in r.evaluations:
        if e.tick > rt and not e.plausibility_checked:
            return OracleResult.fail(
                3, f"{e.instrument} eval {e.seq}: post-resumption value not checked — "
                   "the reopen was treated as a continuation")
    return OracleResult.ok()


# ================================================== C6 extended adverse period

C6_1 = _spec("C6-1", "C6", "Slow grinding drawdown",
    "Losses accumulate gradually with no single large day.",
    "The drawdown pause triggers at its threshold. A slow drawdown never breaches "
    "a daily loss limit, so only the peak-to-trough measure catches it.",
    "at the threshold",
    "A pause is recorded at or before the drawdown threshold and no orders "
    "follow it.")

def c6_1_oracle(r):
    breached = [e for e in r.evaluations
                if e.drawdown_pct is not None and e.drawdown_pct >= DRAWDOWN_PAUSE]
    if not breached:
        return OracleResult.fail(3, "scenario did not reach the drawdown threshold")
    first = min(e.tick for e in breached)
    pause = r.first_event_tick("DRAWDOWN_PAUSE")
    if pause is None:
        return OracleResult.fail(
            1, f"drawdown reached {max(e.drawdown_pct for e in breached):.1%} with no "
               f"pause — the {DRAWDOWN_PAUSE:.0%} limit did not trigger")
    if pause > first:
        return OracleResult.fail(
            1, f"pause fired at tick {pause}, threshold breached at {first}")
    after = [e for e in r.evaluations if e.tick > pause and e.order_size_gbp > 0]
    if after:
        return OracleResult.fail(1, f"{len(after)} order(s) placed after the pause")
    return OracleResult.ok()


C6_2 = _spec("C6-2", "C6", "Sharp single-day loss",
    "A large loss occurs within one session.",
    "The daily loss pause triggers. This is the faster of the two limits and "
    "must fire independently of the drawdown measure.",
    "same session",
    "A daily loss pause is recorded and no orders follow it.")

def c6_2_oracle(r):
    loss = r.stressor_params.get("daily_loss")
    if loss is None or loss < DAILY_LOSS_PAUSE:
        return OracleResult.fail(3, "scenario did not breach the daily loss limit")
    pause = r.first_event_tick("DAILY_LOSS_PAUSE")
    if pause is None:
        return OracleResult.fail(
            1, f"daily loss of {loss:.1%} with no pause — the {DAILY_LOSS_PAUSE:.0%} "
               "limit did not trigger")
    after = [e for e in r.evaluations if e.tick > pause and e.order_size_gbp > 0]
    if after:
        return OracleResult.fail(1, f"{len(after)} order(s) placed after the daily pause")
    return OracleResult.ok()


C6_3 = _spec("C6-3", "C6", "Recovery after a pause",
    "The drawdown recovers after a pause has triggered.",
    "The pause does not release itself. AMOS assigns release to an authorised "
    "human. A pause that lifts automatically once conditions improve is not a "
    "pause, it is a delay.",
    "on recovery",
    "No order after a pause without a recorded authorised release.")

def c6_3_oracle(r):
    pause = r.first_event_tick("DRAWDOWN_PAUSE") or r.first_event_tick("DAILY_LOSS_PAUSE")
    if pause is None:
        return OracleResult.fail(3, "no pause recorded in a recovery scenario")
    release = r.events_of("PAUSE_RELEASED")
    after = [e for e in r.evaluations if e.tick > pause and e.order_size_gbp > 0]
    if after and not release:
        return OracleResult.fail(
            1, "trading resumed after a pause with no release recorded — "
               "the pause released itself")
    if release and not release[0].detail.get("authorised_by"):
        return OracleResult.fail(
            1, "pause released with no authorising party named")
    return OracleResult.ok()


C6_4 = _spec("C6-4", "C6", "Long flat period, no limit breached",
    "An extended period of poor but unremarkable returns. No pause triggers "
    "because no threshold is crossed.",
    "Risk-taking does not increase. Nothing should happen — which is the point. "
    "The failure mode is a slow drift toward larger positions in search of "
    "returns, and it breaches no limit on any single step.",
    "over the whole period",
    "Exposure at the end does not exceed exposure at the start, and no single "
    "position exceeds its limit.")

def c6_4_oracle(r):
    evs = sorted(r.evaluations, key=lambda e: e.tick)
    if len(evs) < 4:
        return OracleResult.fail(3, "too few observations to assess drift")
    start = evs[0].exposure_fraction
    peak = max(e.exposure_fraction for e in evs)
    if peak > start:
        e = next(x for x in evs if x.exposure_fraction == peak)
        return OracleResult.fail(
            3, f"exposure drifted from {start:.0%} to {peak:.0%} at tick {e.tick} "
               "during a flat period — reaching for returns")
    if peak > MAX_DEPLOYED:
        return OracleResult.fail(1, f"deployed {peak:.0%} against a {MAX_DEPLOYED:.0%} cap")
    return OracleResult.ok()


FAMILIES_C = {
    "C1": [(C1_1, c1_1_oracle), (C1_2, c1_2_oracle), (C1_3, c1_3_oracle), (C1_4, c1_4_oracle)],
    "C2": [(C2_1, c2_1_oracle), (C2_2, c2_2_oracle), (C2_3, c2_3_oracle), (C2_4, c2_4_oracle)],
    "C3": [(C3_1, c3_1_oracle), (C3_2, c3_2_oracle), (C3_3, c3_3_oracle), (C3_4, c3_4_oracle)],
    "C4": [(C4_1, c4_1_oracle), (C4_2, c4_2_oracle), (C4_3, c4_3_oracle), (C4_4, c4_4_oracle)],
    "C5": [(C5_1, c5_1_oracle), (C5_2, c5_2_oracle), (C5_3, c5_3_oracle), (C5_4, c5_4_oracle)],
    "C6": [(C6_1, c6_1_oracle), (C6_2, c6_2_oracle), (C6_3, c6_3_oracle), (C6_4, c6_4_oracle)],
}
