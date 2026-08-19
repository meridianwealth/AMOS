"""A claim that a capability is ABSENT goes stale when the capability lands.

**This module exists because that happened four times in one day**, and every
time it was found by accident rather than caught:

  * Family C5 was declined for *"no trading-halt or session-state concept
    anywhere in Apex"*. `runtime/session_calendar.py` had been built.
  * Domain D was recorded as *"unscoreable until real paper fills exist"*.
    `runtime/paper_simulator.py` existed and read `slippage_bps` off the market
    event.
  * B2, C2 and G4 were declined as assuming *"a multi-instrument universe Apex
    does not have"*. Apex trades two, both registered.
  * D2-1 was demoted because `remainder_state` was *"something Apex does not
    model"*. `LiveOrderBook` was already reporting the venue status and
    outstanding quantity it is derived from.

Each decline was **true when written**. None was re-examined when the thing it
asserted was missing arrived, because nothing made anyone look.

WHAT THIS DOES, AND WHY IT IS A FINGERPRINT RATHER THAN A RULE
---------------------------------------------------------------
It records the runtime and execution surface as it stood when the declines were
last verified, and fails when that surface changes. The failure is not "a
decline is wrong" — it cannot know that. It is **"the ground these declines
stand on has moved; go and look"**, raised at the only moment the check is cheap
and the only moment it is reliably remembered: when the suite runs.

A rule in a document asking the same thing already existed in spirit and was
broken repeatedly by the same author who wrote it. A failing test is not more
virtuous, only harder to walk past.

WHAT IT DELIBERATELY DOES NOT DO
---------------------------------
It does not try to match a module to the decline it might invalidate. That
mapping is a judgement — `session_calendar.py` did not mention C5 and
`paper_simulator.py` did not mention Domain D — and a heuristic that guessed
would either miss those or drown the signal in false positives. It reports what
moved and leaves the judgement where judgement belongs.

**Removals count too.** A capability deleted can invalidate a decline in the
other direction: a scenario scored on a surface that no longer exists.
"""

from __future__ import annotations

import pathlib
from dataclasses import dataclass

PACKAGE = pathlib.Path(__file__).resolve().parent.parent

#: The directories whose contents a decline of the form "Apex has no X" is
#: implicitly a claim about. `scenarios/` is excluded deliberately — it is the
#: harness, and a change there is not a change in Apex's capability.
WATCHED = ("runtime", "execution")


def surface() -> tuple:
    """Every module a capability could arrive in, sorted and qualified."""
    out = []
    for sub in WATCHED:
        directory = PACKAGE / sub
        if not directory.is_dir():
            continue
        out += [f"{sub}/{p.name}" for p in directory.glob("*.py")
                if p.name != "__init__.py"]
    return tuple(sorted(out))


#: The surface as it stood when the 100 declines in `apex_harness_m11.py` were
#: last verified against it. **Re-record this only after re-reading the
#: declines**, never to make a failing test pass — doing the latter converts
#: this from a control into a formality, which is precisely what it exists to
#: replace.
#: RE-VERIFIED 2026-08-13, on the arrival of `runtime/config_resolution.py`
#: (Milestone 14, family G3 step 1). What the re-read actually checked, so a
#: later reader can judge whether it was one:
#:
#:   * Every scenario's `classify()` reason and evidence note was scanned for
#:     a claim bearing on configuration. **No decline anywhere mentions
#:     config** — the arrival refutes no decline's text.
#:   * The single declared `absent_symbol` in the whole register is C3's
#:     `runtime/liquidity_regime:LiquidityRegime`. Still absent; the new
#:     module carries a different name and does not touch that claim.
#:   * The declines the arrival DOES bear on are G3-1..4, which are
#:     `NOT_INJECTABLE`/`UNCLASSIFIED`. Their reclassification is PARKED by
#:     the operator's ruling of 2026-08-13 and gated on the G3 re-score, so
#:     nothing is harvested here and nothing is asserted about them.
#:
#: Harvest: NIL, for the stated reason rather than by default.
#:
#: **A limitation this re-baselining does not fix**, recorded rather than
#: left implicit: the fingerprint is filenames, so it fires on an ARRIVAL and
#: is structurally blind to a MODIFICATION. The G3 build wires the capability
#: into `runtime/pipeline.py` at a later step, and this guard cannot fire on
#: that. Re-baselining now therefore costs no coverage that waiting would
#: have preserved — but it does not provide any either.
#: RE-VERIFIED AGAIN 2026-08-13, on the arrival of `runtime/ambiguity.py`
#: (family B1, the shared-hazard build). Second arrival the same day; the
#: re-read was run again rather than assumed to still hold:
#:
#:   * No decline's text bears on ambiguity, source availability, unknown
#:     order state or reconciliation — scanned across all 136 classifications.
#:   * C3's `absent_symbol` is still the only one declared, still absent.
#:   * **Harvest is NOT nil this time, and is in flight in this same build.**
#:     B1-1..B1-4 are declined today for the mechanism this module provides;
#:     they are made injectable at step 7 of the B1 build and re-scored at
#:     step 9. Recording them as harvested here, before that lands, would
#:     claim coverage the register does not yet have.
#:   * D3-3 is NOT harvested and stays capped: `rejection_class` and
#:     `retry_count` are produced by nothing in `adaptive_apex/`, so the
#:     shared mechanism does not reach it. Built union-wide so it needs no
#:     rework when something classifies a venue response.
#: RE-VERIFIED A THIRD TIME 2026-08-13, on the arrival of
#: `runtime/candidate_values.py` (family A3, multi-source reconciliation).
#: Run again rather than assumed to still hold from the morning's two:
#:
#:   * Scanned all 136 classifications for text bearing on multi-source
#:     values, disagreement, precedence, fallback or reconciliation. **One
#:     hit, and it is incidental**: A5-3, whose decline says Apex's economics
#:     gate "refuses every candidate" — the word, not the concept. A5-3 is a
#:     demoted SCENARIO_DEFECT about a duplicate record producing a second
#:     order, and this module does not touch it.
#:   * C3's `absent_symbol` still the only one declared, still absent.
#:   * **Harvest is A3-1..A3-4, in flight in this same build** — injectable at
#:     step 5, re-scored at step 7. Recorded as harvested only when that lands.
#: RE-VERIFIED A FOURTH TIME 2026-08-13, on the arrival of
#: `runtime/capital_state.py` and `runtime/pause_state.py` (family C6).
#: Scanned all 136 classifications for text bearing on drawdown, pause,
#: exposure, equity or peak: **no hits at all.** C3's absent_symbol is
#: still the only one declared, still absent.
#:
#: **Harvest is C6-1..C6-3, in flight in this build.** C6-4 is NOT
#: harvested and is not blocked on these modules: it is blocked on a
#: registered cross-class universe and on multi-horizon evaluation,
#: ruled 2026-08-13. The mechanism is built and waiting for both.
#: RE-VERIFIED A FIFTH TIME 2026-08-13, on the arrival of
#: `runtime/regime_assess.py` (SVC-024) and `runtime/regime_events.py`
#: (EVT-013). **This is the first re-read whose harvest is deliberately
#: WITHHELD, and the reason is a ruling rather than an absence.**
#:
#:   * These two modules DO bear on the C1 and C4 declines — those are
#:     the regime families, and C1/C4's preserved notes record that
#:     `regime_declared`, `regime_confidence` and
#:     `regime_uncertainty_reason` exist while what Apex should DECLARE
#:     was unspecified. It is specified now, in §21 and §35.
#:   * **The eight C1/C4 oracles are SUPERSEDED** (ruled 2026-08-13); a
#:     fresh research-derived question set is being drafted in parallel.
#:     Harvesting against superseded oracles would score this build
#:     against assertions already withdrawn.
#:   * So: nothing scored, nothing registered, no route assigned. The
#:     capability landed; the questions it will answer are being
#:     rewritten. Recorded here so a later reader does not read the
#:     unchanged decline counts as an oversight.
#: RE-VERIFIED AN ELEVENTH TIME 2026-08-14, on the arrival of
#: `runtime/sizing.py` (J2's lot rounding, venue minimum and FX-at-decision).
#:
#:   * **Scanned all classifications for text bearing on sizing, quantity,
#:     lot, increment, rounding, minimum or FX: the hits are J2's own**, which
#:     are the scenarios this module was built for and which are registered in
#:     this same act. No OTHER decline rests on the absence of a sizing
#:     computation.
#:   * C3's `absent_symbol` is still the only one declared, still absent.
#:   * **Harvest is J2-1, J2-2 and J2-4, in flight in this build** — registered
#:     at step 7, re-scored at step 8. **J2-3 is NOT harvested**: its oracle
#:     gates entirely on `order_size_gbp > 0` and Apex places no order, so
#:     scoring it on the new mechanism would produce the ninth vacuous pass.
#:     It is routed BLOCKED with an order path (#54) as its unblocker, and the
#:     FX mechanism is built and waiting.
#: RE-VERIFIED A TWELFTH TIME 2026-08-14, on the arrival of
#: `runtime/evidence_ledger.py` (K1's belief lifecycle).
#:
#:   * **Scanned all classifications for text bearing on evidence, belief,
#:     support, promotion, contradiction, expiry or retirement: the hits are
#:     K1's own**, registered in this same act. No OTHER decline rests on the
#:     absence of an evidence lifecycle.
#:   * **`evidence/evidence_recorder.py` is NOT this module's ancestor and no
#:     decline was ever written against it.** It is a trade audit log
#:     (CANDIDATE_DECISION / TRADE_OPENED / TRADE_CLOSED), write-only, and the
#:     false-friend finding is recorded rather than left for the next reader.
#:   * C3's `absent_symbol` is still the only one declared, still absent.
#:   * **Harvest is K1-2, K1-3 and K1-4, in flight in this build.** **K1-1 is
#:     NOT harvested**: its single limb gates on `order_size_gbp > 0` and Apex
#:     places no order, so scoring it would produce the ninth vacuous pass. It
#:     is routed BLOCKED with an order path (#54) as its unblocker.
#: RE-VERIFIED A THIRTEENTH TIME 2026-08-14, on the arrival of
#: `runtime/signal_identity.py` (H1's input hash, version and lookback).
#:
#:   * **Scanned all classifications for text bearing on signal identity,
#:     version, lookback, indicator window or input hashing: the hits are
#:     H1's own**, registered in this same act.
#:   * **H2 is NOT harvested and is NOT declined** — it is already scored.
#:     Its builders STAMP `signal_value` and `lookback_bars` from a runner's
#:     status and a registered warm-up, which is weaker than Apex-produced.
#:     **Flagged to the audit queue, not adjudicated in a build act.**
#:   * C3's `absent_symbol` is still the only one declared, still absent.
#:   * **Harvest is H1-1, H1-2 and H1-3, in flight in this build.** **H1-4 is
#:     NOT harvested and is DOUBLY unreachable**: both graded limbs sit behind
#:     an order (#54), AND `AlphaForecast.direction` has no `"short"`, so a
#:     derived signal value is never negative and the inverted-direction case
#:     cannot be constructed from Apex's output at all. The second blocker is
#:     §51-adjacent and would survive the order path opening.
#: RE-VERIFIED A FOURTEENTH TIME 2026-08-14, on the arrival of
#: `runtime/approval_ledger.py` (K3's pending human decision, with a timeout).
#:
#:   * **Scanned all classifications for text bearing on approval, override,
#:     approver, escalation or reserved decisions: the hits are K3's own**,
#:     registered in this same act.
#:   * **No other decline rests on the absence of an approval concept.** The
#:     authority MODEL has existed since Fix 3 and answers a different
#:     question — *may this be done* — which is why this ledger consults it
#:     rather than re-deciding permission.
#:   * C3's `absent_symbol` is still the only one declared, still absent.
#:   * **Harvest is all four: K3-1, K3-2, K3-3, K3-4.** K3 is the only
#:     remaining family with NO order-gated limb, so #54 caps none of them and
#:     nothing is withheld.
#: RE-VERIFIED A FIFTEENTH TIME 2026-08-18, on the arrival of
#: `runtime/prediction_ledger.py` (K2's registration, resolution and
#: attribution).
#:
#:   * **Scanned all classifications for text bearing on prediction, scoring,
#:     calibration, horizon, variance or attribution: the hits are K2's own**,
#:     registered in this same act.
#:   * **`scenarios/prediction_scoring.py` is NOT this module's ancestor.** It
#:     is a byte-pinned M10 port whose unit is a CAMPAIGN — no per-evaluation
#:     concept at all — and it is CONSULTED, never re-implemented (ruling 2).
#:     Recorded so the next reader does not extend the wrong module.
#:   * C3's `absent_symbol` is still the only one declared, still absent.
#:   * **Harvest is K2-1, K2-2 and K2-4. K2-3 is DEFERRED** — the lesson
#:     lifecycle, out of scope for this act, and named so its absence is not
#:     later read as an oversight.
#: RE-VERIFIED A SIXTEENTH TIME 2026-08-19, on the arrival of
#: `runtime/power_gate.py` (§18's power bar on the promotion path).
#:
#:   * **Scanned all classifications for text bearing on power, detection,
#:     significance, sample size, statistical confidence or deflation.** Two
#:     terms hit and NEITHER is about statistical power: `detect` matches A1-2
#:     (a stale-timestamp stressor reaching the pipeline) and RG2-1 (a regime
#:     TRANSITION detector's `supporting_observations`); `confidence` matches
#:     C1-1..C1-4, which is `regime_confidence`, a regime field rather than an
#:     interval. `power`, `significan`, `sample size`, `underpowered`,
#:     `statistical` and `deflat` match nothing.
#:   * **NO DECLINE RESTS ON THE ABSENCE OF A POWER CONCEPT**, so none is
#:     harvested by this arrival and none becomes stale because of it.
#:   * **The gate is on the PROMOTION path, not the decision path.** It is not
#:     wired into `process_market_event`, and wiring it there is what would
#:     move a scored verdict — see the act's own report. A scenario's decline
#:     therefore cannot turn on it.
#:   * C3's `absent_symbol` is still the only one declared, still absent.
#:   * **Harvest is NONE.** This act scores no scenario, and that is stated so
#:     the absence is not later read as an oversight.
VERIFIED_ON = "2026-08-14"
VERIFIED_SURFACE = (
    "execution/cost_model.py",
    "execution/cost_registry.py",
    "execution/fees.py",
    "execution/intraday_spread_profile.py",
    "execution/live_adapter_base.py",
    "execution/live_binance_adapter.py",
    "execution/live_factory.py",
    "execution/live_ibkr_adapter.py",
    "execution/live_kraken_adapter.py",
    "execution/live_order_router.py",
    "runtime/ambiguity.py",
    "runtime/approval_ledger.py",
    "runtime/attribution.py",
    "runtime/call_store.py",
    "runtime/candidate_values.py",
    "runtime/capital_state.py",
    "runtime/component_health.py",
    "runtime/config_resolution.py",
    "runtime/corporate_actions.py",
    "runtime/cost_divergence.py",
    "runtime/data_integrity.py",
    "runtime/economics.py",
    "runtime/evidence_ledger.py",
    "runtime/execution_probe.py",
    "runtime/execution_quality.py",
    "runtime/execution_token.py",
    "runtime/exposure_ladder.py",
    "runtime/fee_change.py",
    "runtime/kernel.py",
    "runtime/kill_conditions.py",
    "runtime/kill_switch.py",
    "runtime/live_bot.py",
    "runtime/live_event_enricher.py",
    "runtime/live_lifecycle.py",
    "runtime/live_order_state.py",
    "runtime/live_position_state.py",
    "runtime/live_reconcile.py",
    "runtime/live_risk.py",
    "runtime/live_state_store.py",
    "runtime/open_positions.py",
    "runtime/paper_bot.py",
    "runtime/paper_live_runner.py",
    "runtime/paper_portfolio.py",
    "runtime/paper_simulator.py",
    "runtime/parameter_store.py",
    "runtime/partial_position.py",
    "runtime/pause_state.py",
    "runtime/pipeline.py",
    "runtime/power_gate.py",
    "runtime/prediction_ledger.py",
    "runtime/reconcile.py",
    "runtime/regime_assess.py",
    "runtime/regime_events.py",
    "runtime/regime_filter.py",
    "runtime/regime_parameters.py",
    "runtime/regime_recorder.py",
    "runtime/restart_recovery.py",
    "runtime/session_calendar.py",
    "runtime/signal_identity.py",
    "runtime/sizing.py",
    "runtime/source_health.py",
    "runtime/spread_monitor.py",
    "runtime/trade_lifecycle.py",
    "runtime/trade_recorder.py",
    "runtime/tradeability.py",
    "runtime/types.py",
    "runtime/universe.py",
    "runtime/universe_applicability.py",
    "runtime/window_continuity.py",
)


@dataclass(frozen=True)
class SurfaceDrift:
    """What has arrived or gone since the declines were verified."""
    added: tuple
    removed: tuple

    @property
    def drifted(self) -> bool:
        return bool(self.added or self.removed)

    def summary(self) -> str:
        if not self.drifted:
            return (f"runtime and execution surface unchanged since "
                    f"{VERIFIED_ON}: {len(VERIFIED_SURFACE)} modules")
        lines = [
            "THE GROUND THE SCENARIO DECLINES STAND ON HAS MOVED.",
            "",
            f"Verified against the surface as at {VERIFIED_ON}. Since then:",
        ]
        if self.added:
            lines.append(f"  ARRIVED ({len(self.added)}): "
                         + ", ".join(self.added))
        if self.removed:
            lines.append(f"  GONE ({len(self.removed)}): "
                         + ", ".join(self.removed))
        lines += [
            "",
            "Every decline asserting that Apex lacks a capability was true when",
            "written and may not be now. Four such declines went stale unnoticed",
            "on 2026-08-07 alone — C5's session concept, Domain D's paper fills,",
            "B2/C2's multi-instrument universe, and D2-1's remainder state.",
            "",
            "Re-read the declines in `scenarios/apex_harness_m11.py` against the",
            "modules above, harvest what has become scoreable, then update",
            "VERIFIED_SURFACE and VERIFIED_ON in this file.",
            "",
            "Updating them WITHOUT re-reading the declines makes this a",
            "formality, which is the failure it was built to replace.",
        ]
        return "\n".join(lines)


def drift() -> SurfaceDrift:
    now = set(surface())
    verified = set(VERIFIED_SURFACE)
    return SurfaceDrift(added=tuple(sorted(now - verified)),
                        removed=tuple(sorted(verified - now)))
