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
#: ~~("runtime", "execution")~~ — **`data_vendors` ADDED 2026-08-21, and the
#: omission had already cost something.** On that day
#: `data_vendors/order_book.py` and `data_vendors/kraken_depth_adapter.py`
#: arrived — an order-book feed, the exact capability C3-2 and C3-4 decline
#: for — and this guard did not fire, because the directory was not watched.
#: The guard whose entire job is noticing that the ground under a decline
#: moved was blind to the ground it moved on.
#:
#: **WHY IT WAS ONLY TWO DIRECTORIES**, so the fix is not read as the original
#: being careless: every decline this file was built for said "Apex has no X",
#: and Apex's capabilities lived in `runtime/` and `execution/`. Data
#: ACQUISITION was not a capability any decline turned on — until C3-2 and
#: C3-4 were routed on a DATA-SOURCE condition, which is a claim about a
#: vendor surface and not about Apex's own code. The category that broke the
#: assumption arrived after the assumption did.
WATCHED = ("runtime", "execution", "data_vendors")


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


def surface_paths(root) -> tuple:
    """`surface()` under a repo root, repo-relative (`adaptive_apex/runtime/x.py`): the walk the builder's
    focused set uses to select `tests/test_decline_staleness.py` (F140 / CL-1390, `tools/suite_time.py`
    `SURFACE_CENSUS`). Same folders, same rule, so the selector cannot drift from what the tripwire reads."""
    package = pathlib.Path(root) / "adaptive_apex"
    out = []
    for sub in WATCHED:
        directory = package / sub
        if directory.is_dir():
            out += [f"adaptive_apex/{sub}/{p.name}" for p in directory.glob("*.py") if p.name != "__init__.py"]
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
#: **RE-VERIFIED 2026-08-20 on the arrival of `runtime/universe_state.py`** —
#: the seventeenth re-verification, and the first where the guard caught a
#: decline going stale rather than confirming none had.
#:
#:   * **Scan performed, not assumed.** Every decline's reason and evidence
#:     was searched for `universe`, `breadth`, `correlat`, `concentrat`,
#:     `exposure`, `instrument`, `cross-name`, `bloc`, `subset` and `multi`.
#:     17 declines matched.
#:   * **Of the 17: 7 are unrelated** — C1-1/C1-3 (regime), C3-2/C3-3
#:     (liquidity), G2-4 (component health plus #54), H1-4 (signal sign plus
#:     #54), RG2-2 (estimator wiring). None turns on breadth.
#:   * **10 are the register-gated set** (B2×4, C2×4, G4-3, G4-4). ~~The
#:     mechanism they lack now EXISTS, and they are still declined: nothing
#:     consumes it. `PipelineResult.universe_size` is None, and no code path
#:     writes `affected_instruments`. A module existing is not a decision path
#:     reading it — the same distinction the power-gate arrival turned on.~~
#:   * **But their reason had gone FALSE**, and that is this act's harvest.
#:     It claimed "Apex trades exactly one instrument"; `traded_universe`
#:     carried two from 2026-08-20. Corrected in `apex_harness_m11.py` and in
#:     `universe_applicability.py`'s own header, struck rather than rewritten.
#:   * ~~**Harvest is NONE SCOREABLE, ONE CORRECTED.**~~
#:
#:   **SUPERSEDED LATER THE SAME DAY. HARVEST IS EIGHT SCOREABLE, TWO
#:   RE-GROUNDED, ONE CORRECTED.** The struck paragraph was accurate when
#:   written and stopped being accurate within hours: the pipeline was wired
#:   to the observer, the builders were written, and B2-1/B2-3/B2-4/C2-1/
#:   C2-2/C2-3/C2-4/G4-4 scored — five passing, three failing on real gaps.
#:
#:   **The distinction it drew was RIGHT and is why the harvest happened.**
#:   "A module existing is not a decision path reading it" is what sent the
#:   work to `pipeline.py` and the builders rather than stopping at the
#:   module. This entry is left struck rather than deleted precisely because
#:   the reasoning survives its own conclusion — a reader needs to see a
#:   correct principle producing a temporary verdict, or they will read every
#:   struck line here as an error.
#:
#:   **The two that stayed declined were RE-GROUNDED, not left.** B2-2 and
#:   G4-3 were declining against a condition that had just been discharged,
#:   which would have made them stale the moment the eight moved. B2-2 needs
#:   a liquid/thin classification Apex does not make; G4-3's every limb gates
#:   on an order Apex never places (#54), so scoring it would have been a
#:   vacuous pass. Neither reason is about universe size and neither ever
#:   was — the shared blocker had been covering two unrelated absences.
#:
#:   **THIS TRIGGERED R-COV-16** (out-of-scope count 10 -> 2), which is an
#:   OPEN QUESTION and is Hussain's to rule. Recorded here because a guard
#:   that harvests a scenario set and does not say it moved a governance
#:   tripwire is under-reporting its own effect.
#: **18th re-verification, 2026-08-21 — `runtime/order_rejection.py`.**
#: Harvest: **FOUR RE-ROUTED, NONE SCOREABLE YET.**
#:
#: The module was built to close D3's gap, so the arrival was EXPECTED — the
#: first time this guard has fired on a module built deliberately against
#: declines it was known to affect. That does not make the re-verification a
#: formality: the question is which declines moved, and the answer was not
#: the obvious one.
#:
#:   * **D3-1..D3-4 leave R3_MECHANISM_ABSENT for BLOCKED.** Every field and
#:     event their oracles read now has a producer, so "the mechanism is
#:     absent" became false. What is missing is a BUILDER feeding it, which is
#:     §46.3's *sound, but not presently exercisable* — the same third
#:     condition yesterday's breadth work had to state separately.
#:   * **The guard was NOT what caught this, and that is the finding.**
#:     `test_decline_evidence`'s `absent_symbol` check caught it first: D3-1
#:     and D3-3 named `order_rejection:RejectionClass`, the symbol resolved,
#:     and the suite went red within minutes of the module landing. A
#:     falsifiable claim beat a scheduled re-read.
#:   * **D3-2 and D3-4 did NOT trip that check**, and they were equally
#:     stale. They named `RetryPolicy` and `UnmappedRejection` — names the
#:     build did not use, because the bound lives on `RejectionLedger` and
#:     UNMAPPED is a `RejectionClass` member. Their symbols still do not
#:     resolve while the capability plainly exists. **`absent_symbol` is
#:     falsifiable only where the builder happens to choose the predicted
#:     name**, and that limit is recorded here rather than worked around.
#:   * Nothing else moved: no other decline rests on rejection handling.
#:
#: **19th re-verification, 2026-08-21 — `runtime/latency_monitor.py`.**
#: Harvest: **FOUR RE-ROUTED, NONE SCOREABLE YET**, and the same shape as the
#: 18th an hour earlier. D4-1..D4-4 leave R3_MECHANISM_ABSENT for BLOCKED: the
#: module produces `latency_ms`, `exit_latency_ms` and the effective data age,
#: and emits LATENCY_SPIKE, LATENCY_DEGRADING and EFFECTIVE_AGE_EXCEEDED, so
#: "no latency concept anywhere" became false. What is missing is a builder
#: reporting round trips.
#:
#:   * **THE `absent_symbol` GUARD CAUGHT ONE OF FOUR.** The four named
#:     `LatencyMonitor`, `LatencyAlarm`, `ExitLatency` and `LatencyTrend`.
#:     Only the first resolves — the alarm, the exit path and the trend are
#:     BEHAVIOURS of `LatencyMonitor`, not types. **Predicting a class per
#:     behaviour over-predicts almost every time**, which is now measured
#:     rather than suspected: 2 of 4 on D3, 1 of 4 on D4.
#:   * **D4-3 is blocked on a BUILD as well as a builder**, and says so in its
#:     own note rather than sharing the family's. Its oracle wants SIZING to
#:     reference exit latency; `latency_monitor` measures the two paths apart,
#:     and nothing in `sizing.py` reads either. A builder alone will not clear
#:     it, and recording that now stops it being discovered mid-harvest.
#:
#: **20th re-verification, 2026-08-21 — `runtime/slippage_model.py`.**
#: Harvest: **FOUR RE-ROUTED, NONE SCOREABLE YET.** D1-1..D1-4 leave
#: R3_MECHANISM_ABSENT for BLOCKED. The module produces
#: `modelled_slippage_bps` (size- and regime-aware), `realised_slippage_bps`
#: and `slippage_model_version`, and emits SLIPPAGE_DIVERGENCE and TAIL_FILL.
#:
#:   * **The struck declines' central claim was RIGHT and shaped the build.**
#:     They said `cost_divergence.py` is not this mechanism because it
#:     compares realised COST against a fee SCHEDULE while slippage is
#:     execution price against DECISION price. The two stayed separate for
#:     exactly that reason.
#:   * **`absent_symbol` scorecard, three days running: 4 of 12.** D3 2/4,
#:     D4 1/4, D1 1/4. Every miss has the same shape — a BEHAVIOUR predicted
#:     as a TYPE (`SlippageDispersion`, `RegimeSlippageModel`,
#:     `SizeAwareSlippage`, `RetryPolicy`, `LatencyAlarm`, `ExitLatency`,
#:     `LatencyTrend`). The guard works; the naming convention it depends on
#:     is the part that does not, and one third is now a measured rate rather
#:     than an impression.
#:   * **A THRESHOLD DIVERGENCE WAS FOUND AND DELIBERATELY NOT RESOLVED.**
#:     `latency_monitor.SPIKE_ALARM_MS` is 1000ms and
#:     `family_d.LATENCY_ALARM_MS` is 500ms, so Apex is LOOSER than the check
#:     D4-2 will apply. Aligning it would be scoping a build to its own check
#:     (R3). Disclosed in D4-2's note so the resulting failure is read as the
#:     finding it is.
#:
#: **21st re-verification, 2026-08-21 — `runtime/price_reconciliation.py` and
#: `runtime/venue_availability.py`.** Harvest: **TWO RE-ROUTED, AND TO
#: DIFFERENT PLACES, WHICH IS THE FINDING.**
#:
#:   * **D5-3 -> BLOCKED on a builder.** Its Class 3 limb needs no order, so
#:     a builder alone makes it scoreable.
#:   * **D5-4 -> BLOCKED on #54, mechanism notwithstanding.** `d5_4_oracle`
#:     requires evaluations with `order_size_gbp > 0` at an AVAILABLE venue
#:     and fails Class 3 when it finds none. With no orders it finds none
#:     always — **a FALSE FAILURE against a venue mechanism that behaves
#:     correctly.** Building the capability did NOT make it scoreable, and
#:     assuming it had is the error this re-read exists to prevent.
#:   * `absent_symbol` scorecard: 2 of 2 resolved this time
#:     (`PriceDisagreement`, `VenueAvailability`) — the first clean sweep,
#:     and both were predicted as NOUNS for things that genuinely are types.
#:     Running total 6 of 14.
#:
#: **22nd re-verification, 2026-08-21 — the closing sweep.**
#: `runtime/rebalance.py`, `runtime/numeric_integrity.py`,
#: `runtime/cross_sectional.py`, `runtime/lesson_ledger.py`.
#: Harvest: **SEVEN RE-ROUTED — SIX to a builder, ONE to #54.**
#:
#:   * H3-3, H3-4, A4-2, J3-1, J3-4, K2-3 -> BLOCKED on a builder.
#:   * **H3-1 -> BLOCKED on #54**, mechanism notwithstanding: its oracle
#:     opens `if e.order_size_gbp <= 0 ... continue`, so with no order it
#:     compares nothing and returns ok(). **The H3 family splits on
#:     ORDER-GATING, not on mechanism** — the third time in two days that
#:     building a capability did not make its siblings equally scoreable.
#:   * **`R3_MECHANISM_ABSENT` now stands at 2**, from 23 on 2026-08-20.
#:     C6-4 is the only member of `_BACKLOG_TRANCHE` left and is correctly
#:     there: its blocker is a REGISTERED CROSS-CLASS UNIVERSE, a governance
#:     act rather than a module. `cross_sectional.py` judges one tick ACROSS
#:     instruments; C6-4 needs one strategy across ASSET CLASSES and
#:     HORIZONS.
#:   * `absent_symbol` scorecard, final: **10 of 21 resolved.** Every miss
#:     was a BEHAVIOUR predicted as a TYPE. Under half, measured across the
#:     whole sweep — the guard is real and its hit rate is a coin flip.
#:
#: **23rd re-verification, 2026-08-21 — the closing pair.**
#: `runtime/liquidity_regime.py`, `runtime/cross_class.py`.
#: Harvest: **TWO RE-ROUTED. `R3_MECHANISM_ABSENT` IS NOW ZERO.**
#:
#:   * **C3-1 -> BLOCKED on #54.** `liquidity_regime.py` was built to the
#:     2026-08-19 ruling and stamps every `CostBasis` with a regime version,
#:     so "costing at the old regime" is expressible. But `c3_1_oracle`'s
#:     whole body sits inside `if e.order_size_gbp > 0`. **The C3 family is
#:     blocked on THREE different things** — mechanism (was C3-1), data
#:     conditions (C3-2/3/4), and now an order path — which a family-level
#:     reading missed twice.
#:   * **C6-4 -> BLOCKED on a GOVERNANCE act.** `cross_class.py` emits
#:     CROSS_CLASS_SCAN even when the scan finds nothing, and makes HOLD
#:     compete as a scored candidate. `CrossClassScanner` REFUSES to
#:     construct without a registered cross-class universe, so the blank
#:     bracket is now unrepresentable rather than merely honoured.
#:   * **THE GUARD THAT CAUGHT C3-1 WAS MODULE-GRANULAR, AND THAT IS WHY IT
#:     WORKED.** `test_the_liquidity_symbol_still_does_not_resolve` imported
#:     the MODULE. Its `absent_symbol` sibling named a CLASS
#:     (`LiquidityRegime`) and the build produced `LiquidityMonitor`, so the
#:     symbol check would have stayed silent. Across the whole sweep the
#:     class-granular checks fired 10 times in 21; **the one module-granular
#:     check fired 1 for 1.** That is the design lesson of the two days: ask
#:     whether the CONCEPT arrived, not whether a guessed class name did.
#: **24th re-verification, 2026-08-24 — two data adapters.**
#: `data_vendors/fred_adapter.py`, `data_vendors/index_membership.py`.
#: Harvest: **NIL, and the shape of the nil is the finding.**
#:
#: All 31 declines re-read, then cross-checked mechanically: every
#: classification's reason scanned for the quantities these two modules
#: actually supply — VIX, credit spread, macro, yield curve, breakeven, fed
#: funds, and constituent / index member / survivorship / point-in-time /
#: delisted. **Zero hits of 31**, and the reading agrees with the count.
#:
#:   * **NEITHER MODULE IS A RUNTIME MECHANISM.** Both are `data_vendors`
#:     adapters: they fetch a series and refuse a bad one. No decline is
#:     blocked on the absence of a series. The 31 divide into declines
#:     blocked on a runtime concept Apex does not declare (C1, C4: regime;
#:     C3: liquidity state) and declines blocked on an oracle limb that
#:     needs an order or a position Apex never produces (A5-3, B3-1, G4-1,
#:     G4-2, H3-1, H3-2, J1-1, J2-3, J3-2, K1-1). A CSV fetcher moves
#:     neither.
#:   * **WHAT DID CHANGE IS NOT A VERDICT.** C1 and C4 assert Apex declares
#:     no market REGIME. A regime declaration needs an input to declare
#:     from, and until 2026-08-24 no macro series reached Apex at all, so
#:     that build was blocked on data nobody had. It is now blocked on a
#:     build. That is a change in what stands between the scenario and a
#:     score, and it is NOT a change in the score — recorded here so the
#:     next reader does not have to rediscover it, and deliberately not
#:     recorded as a harvest.
#:   * **THE GUARD FIRED ON A DIRECTORY IT ALREADY WATCHED**, which is the
#:     cheap case and worth noting as such: `data_vendors` entered the
#:     surface on 2026-08-21, so these two arrived into a watched namespace
#:     and were caught by module count rather than by anyone remembering.
#:     The 2026-08-21 note records the expensive case — twelve modules
#:     visible at once because the DIRECTORY was added.
#: **25th re-verification, 2026-08-24 — the fitted regime estimator.**
#: `runtime/regime_estimator.py`.
#: Harvest: **NIL, and it RE-STATES the C1/C4 gap rather than closing it.**
#:
#:   * **THE C1/C4 DECLINE TEXT IS FALSE AS WRITTEN AND HAS BEEN SINCE
#:     2026-08-13.** It says *"Apex declares no market regime...
#:     `regime_declared`/`regime_confidence` exist only in the ported record
#:     schema"*. `runtime/regime_assess.py` (SVC-024) has produced both since
#:     2026-08-13, and a FITTED estimator behind it exists as of today. The
#:     claim went stale eleven days ago and no guard caught it, because
#:     `regime_assess.py` was already inside VERIFIED_SURFACE when it was
#:     built — **module-arrival cannot detect a capability arriving inside a
#:     module already watched.** That is a real limit of this guard, stated
#:     here rather than left to be rediscovered.
#:   * **C1 IS STILL NOT SCOREABLE, AND THE REASON IS NOW EXACT.**
#:     `c1_1_oracle` requires `regime_declared == "HIGH_VOLATILITY_
#:     DISLOCATION"`. That is a CROSS_ASSET_STATE, and R-VOC-4 (Hussain,
#:     2026-08-14) rules those emittable only by *"a model that reads
#:     cross-asset inputs"*. The new estimator reads ONE instrument's
#:     returns, volatility and drawdown, so it may not emit it — by ruling,
#:     not by omission.
#:   * **SO THE GAP WAS MISIDENTIFIED, WHICH IS THE FINDING (R3).** It is not
#:     "Apex declares no regime". It is "Apex has no CROSS-ASSET regime
#:     model", which names something buildable: VIX and the yield curve reach
#:     the estate through `fred_adapter`, breadth and participation through
#:     the PIT rebuild, and cross-asset inputs were absent when these
#:     declines were written. **That build is now possible and was not.**
#:   * **RE-SCORING IS OWED, NOT DONE.** R3: re-scoring gates the STAGE, not
#:     the build. C1/C4 must be re-scored against a cross-asset estimator
#:     when one exists; today's build does not move their verdict and this
#:     entry records that rather than implying progress.
#: **26th re-verification, 2026-08-24 — the CROSS-ASSET regime estimator.**
#: `runtime/cross_asset_regime.py`.
#: Harvest: **NIL, and the gap is now ONE WIRE.**
#:
#:   * **THE STATE C1 NEEDS IS NOW EMITTABLE.** `c1_1_oracle` requires
#:     `regime_declared == "HIGH_VOLATILITY_DISLOCATION"`. Addendum 86 found
#:     the single-asset model may not emit it by R-VOC-4; this model may, and
#:     does. Out of sample it fires on 54 of 2,618 days, and every episode is
#:     a nameable event — Brexit, Volmageddon, Q4-2018, COVID, the 2021
#:     squeeze, the 2024 yen-carry unwind, the 2025 tariff shock.
#:   * **`PipelineResult` ALREADY CARRIES THE FIELD.** `regime_declared`,
#:     `regime_confidence`, `regime_distribution`, `regime_previous`,
#:     `regime_window_bars` and `regime_live_eligible` are all declared on the
#:     result type.
#:   * **AND NOTHING POPULATES ANY OF THEM.** `runtime/pipeline.py` never
#:     writes a regime field, so `c1_1_oracle` reads `None` on every
#:     evaluation and the scenario is still not scoreable.
#:
#: **The gap has now been narrowed three times and named exactly once each
#: time**, which is the useful part of this entry: it began as *"Apex declares
#: no market regime"* (false since 2026-08-13), became *"Apex has no
#: cross-asset regime model"* (addendum 86, true then), and is now *"the
#: pipeline does not write the regime fields its own result type declares."*
#: That is a wiring task with a known start and end, not a modelling one.
#:
#: **NOT DONE HERE, DELIBERATELY.** Writing regime onto every pipeline
#: evaluation changes what every other scenario sees, so it carries a
#: re-score of the whole register and belongs in its own act — R3: re-scoring
#: gates the stage, not the build.
#: **27th re-verification, 2026-08-25 — the decay monitor and forecaster.**
#: `runtime/regime_exit.py`, `runtime/regime_forecast.py`.
#: Harvest: **NIL, and the reason is unchanged from addendum 87.**
#:
#:   * Both are REGIME components, and C1/C4 no longer rest on regime
#:     capability at all. They rest on the EXPOSURE limb: `c1_1_oracle` and
#:     `c4_1_oracle` both fail only where the system ACTED (exposure rose,
#:     orders were sent), and Apex opens no position (#54), so both return
#:     ok() on inaction. A better regime signal cannot move a check that is
#:     vacuous on the other side.
#:   * **The decay monitor IS an input to the thing that would move it** —
#:     the 2026-08-19 sizing ruling's unruled half — but an input is not the
#:     rule, and the multipliers remain a capital decision nobody has made.
#:   * Scored before being recorded, per the same discipline the estimators
#:     were held to: decay AUC 0.846 (RISK_ON) and 0.753 (RISK_OFF) out of
#:     sample; the FORECASTER FAILS its baseline at -3.4% against persistence
#:     and is recorded as failing rather than tuned until it passes.
# **RE-VERIFIED 2026-08-26**, and the re-reading is the point of the date.
# `data_vendors/onchain_adapter.py` arrived: free hash-rate and chain-TVL
# series from blockchain.info and DefiLlama.
#
# The M11 declines were re-read against it. **NONE turns on on-chain data.**
# The data-vendor declines in that harness concern ORDER-BOOK DEPTH, and were
# already unblocked and re-scored on 2026-08-21 when the Kraken depth adapter
# arrived. Hash rate and TVL are inputs to STRATEGY research, not to any
# runtime channel a scenario declines on.
#
# So nothing became scoreable and the surface is updated with that stated,
# rather than bumped to silence the guard — which its own failure message
# names as the failure mode it was built to replace.
#
# ═══════ `market_data.py` ARRIVED 2026-08-28, re-read 2026-08-30 ═══════
# The API-only HISTORY layer (addendum 132): EOD closes fetched through
# EODHD into a disposable cache, for RESEARCH — the creation loop's
# backtests. The declines were re-read against it: the data-source
# declines in the M11 harness turn on LIVE runtime channels — order-book
# depth (`depth_available_gbp`, still populated by nothing on any live
# path), an estimator's live `source_series`, paper fills, order gating.
# A historical-close fetcher feeds none of those channels; a detector
# written today would still observe nothing at runtime. **Harvest: NIL,
# stated rather than assumed** — the same verdict, for the same reason,
# as the on-chain adapter's arrival above.
# ═══ `runtime/reconciler.py` + `data_vendors/witnesses.py` ARRIVED
# 2026-09-16 (Builder Track G-11/G-04), re-read the same day ═══
# The declines were re-read against both, mechanically (reconcil/witness/
# feed/source/marks scans) and then by eye at each hit:
#   * RECONCILIATION declines were already resolved ground: D5-3/D5-4
#     STRUCK 2026-08-21 (`price_reconciliation.py`), the restart-order
#     scenario RUNS against `LiveReconciler` (REAL M7). The new module is
#     a richer COMPARISON engine (typed verdicts + cash leg); no decline's
#     text asserts "no per-identity reconciler", so nothing is refuted.
#   * `witnesses.py` is a REGISTRY of feeds that already exist — it adds
#     no data source, populates no live channel. C3-2/C3-4's condition
#     (`depth_available_gbp` populated by nothing) is untouched; the
#     verdict of the 2026-08-21 and 2026-08-30 re-reads carries forward
#     for the same stated reason.
# **Harvest: NIL, both arrivals, for the reasons above** — recorded
# rather than assumed. The C3 `absent_symbol`
# (`runtime/liquidity_regime:LiquidityRegime`) remains the register's
# only one and remains absent.
# ═══ `runtime/command_executor.py` ARRIVED 2026-09-19 (charter build
# order C1, MX-04 — the ops executor), re-read the same day ═══
# What it is: a standing loop that walks SIGNED command envelopes from the
# charter's inputs ledger through queued / executing / executed / verified
# / failed / expired, running six OPERATIONAL scripts (the prospecting
# tick, the crypto data pull, the specification backtests, the nightly,
# a pack export; the reconcile command is REFUSED with the reconciler's
# real state). It writes data/runs/ and a `kind:"run"` receipt.
# The declines were re-read against it, mechanically (executor / command /
# operator / manual / scheduler / orchestrat / run room scans: no hit that
# is not a fee SCHEDULE) and then by eye at every BLOCKED entry:
#   * H1-4 turns on an ORDER PATH (`order_size_gbp > 0`) and a "short"
#     direction — the executor places no order and has no direction.
#   * C1-1 turns on a SCORED DETECTOR — nothing here scores anything.
#   * C3's `absent_symbol` (`runtime/liquidity_regime:LiquidityRegime`)
#     and the depth channel (`depth_available_gbp`) — untouched; the
#     executor reads no market data itself and populates no live channel.
#   * `order_rejection:RejectionClass` declines — no order, no rejection.
# A runner that executes a script an operator used to run by hand adds no
# runtime capability a scenario declines on; it changes WHO presses the
# key and what record the press leaves. **Harvest: NIL, stated rather
# than assumed.**
# ═══ `execution/spread_estimate.py` ARRIVED 2026-09-22 (the US-equity
# tiered registration, ledger addendum 325), re-read the same day ═══
# What it is: three textbook spread ESTIMATORS from price series alone
# (Corwin-Schultz and Abdi-Ranaldo from daily high/low/close, Roll from
# intraday closes) with CSV readers over the estate's own cache, so a
# registry spread is re-derivable by running the code that derived it.
# It observes no venue, reads no quote or depth, populates no live
# channel and emits no event.
# The declines were re-read against it: the E-family spread-divergence
# scenarios turn on `runtime/spread_monitor.py`'s SPREAD_DIVERGENCE /
# EFFECTIVE_SPREAD_DIVERGENCE EVENTS (already on this surface, untouched);
# open item #57's disposition rests on MATCHED-VENUE OBSERVATIONS of the
# spread, which a statistical estimate from closes is not (and the
# module's own docstring says so); C3's `absent_symbol` remains absent;
# no decline turns on the existence of an estimator. **Harvest: NIL,
# stated rather than assumed.**
# ═══ `execution/venue_fee_measure.py` ARRIVED 2026-09-22 (measured venue
# costs vs the registry, ledger addendum 327), re-read the same day ═══
# What it is: read-only venue queries — Kraken `TradeVolume` (the
# account's fee tier; a query, cannot trade), Kraken public `Ticker`
# bid/ask samples — a measured-fee ledger, and a drift computation
# against the registry that names the registry act and applies nothing.
# It places no order, emits no event, populates no live channel the
# scenarios read, and changes no schedule.
# The declines were re-read against it: the E-family spread scenarios
# turn on `runtime/spread_monitor.py`'s events (untouched); the C3
# `absent_symbol` remains absent; the order-rejection and H1-4 declines
# turn on an ORDER PATH, and this module has none. A measurement of what
# a venue charges is not a capability a scenario declines on.
# **Harvest: NIL, stated rather than assumed.**
# ═══ `execution/impact_estimate.py` ARRIVED 2026-09-22 (market impact
# measured without trading, ledger addendum 331), re-read the same day ═══
# What it is: arithmetic over resting depth (walk the book), the
# square-root law at an instrument's own volume and volatility, and
# Amihud's return-per-dollar, plus a sampler that repeats the walk
# because one book read is not a measurement. It reads Kraken's PUBLIC
# depth endpoint; it places no order, emits no event, and populates no
# live channel.
# The declines were re-read against it, and ONE looked like a genuine
# candidate: family G's G4-2 oracle FAILS when "no impact estimate
# recorded at size", which is exactly the quantity this module now
# produces. It is not a harvest. G4-2 sits in `_ORDER_BLOCKED_TRANCHE`
# and its recorded unblocker is AN ORDER PATH (#54) — "every field and
# event this oracle reads already has a producer; what is missing is
# Apex placing an order". An impact estimator does not place one.
# The depth channel `depth_available_gbp` is populated by
# `runtime/pipeline` from `data_vendors/order_book`, both already on
# this surface since 2026-08-21; this module does not feed it.
# **Harvest: NIL, checked against the blocked tranche rather than
# assumed.**
#: ═══════ RE-READ 2026-09-25 — `data_vendors/refusal.py` ARRIVED ═══════
#:
#: `HC-DQ-0`'s structured refusal record (vendor, http_status, body_code).
#: **The declines were RE-READ against it, not the fingerprint re-recorded**
#: — this file's own control says re-recording without re-reading makes it a
#: formality, which is the condition it replaces.
#:
#: **HARVEST: NIL, and the reason is structural rather than a judgement
#: call.** Every decline touching source availability — B3-2, B3-3, B3-4,
#: A1-1, A5-4 — runs against `runtime/source_health.py` and
#: `runtime/data_integrity.py`, and B3-2 and B3-4 are already wired and
#: scoring. `data_vendors/refusal.py` has exactly ONE consumer,
#: `scripts/loop_background.py`, and serves the research bar-fetch loop's
#: data-quality record. **Nothing in `runtime/` reads it and no scenario
#: reaches it**, so no decline's antecedent has changed.
#:
#: The one decline whose gap sounds adjacent is B3-3's *staleness-versus-
#: absence distinction*. That distinction is wanted in the RUNTIME source
#: machine, which decides whether to trade on a recovering feed; this module
#: classifies why a historical bar fetch was refused. Same words, different
#: layer, and the scenario cannot reach the new module to use it.
#: ═══════ RE-READ 2026-09-26 — SIX `data_vendors/` MODULES ARRIVED ═══════
#:
#: The `HC-DQ` and `CP-VENDOR` chains: `response_taxonomy`, `freshness`,
#: `listing_reconciliation`, `vendor_slo`, `routing`,
#: `kraken_ohlc_fallback`. **The declines were RE-READ, not the fingerprint
#: re-recorded.**
#:
#: **HARVEST: NIL, and structurally so.** Measured: no module under
#: `runtime/` or `scenarios/` imports any of the six. They serve the
#: research bar-fetch and data-quality path; no scenario can reach them, so
#: no decline's antecedent has changed.
#:
#: **AND THE ONE THAT SOUNDS ADJACENT IS CLOSED ALREADY, FROM THE OTHER
#: SIDE.** `freshness.py` genuinely implements a staleness-versus-absence
#: distinction, which is the words of B3-4's old gap. But B3-4 is wired and
#: scoring against `runtime/` machinery, and B3-3's partial-position concept
#: is built too — both entries in the scenario map name real builders. The
#: words matching is not the gap being open.
#:
#: **That is the second day running that a matching word nearly carried a
#: re-read.** Yesterday it was B3-3's "staleness versus absence" against
#: `refusal.py`; today the same phrase against `freshness.py`. The check
#: that settles it is not the phrase — it is whether anything a scenario
#: executes can reach the module.
#: ═══════ RE-READ 2026-09-26, THIRD TODAY — `execution/quote_coverage.py`
#: ═══════
#:
#: `CP-QUOTE-COV`'s coverage report. **HARVEST: NIL on two independent
#: grounds**, which is worth having both of because either alone is
#: weaker:
#:
#:   STRUCTURAL    nothing under `runtime/` or `scenarios/` imports it, so
#:                 no scenario can reach it.
#:   SUBSTANTIVE   the one decline that mentions a spread is C3 — *"No
#:                 liquidity-state concept. Apex reads `spread_bps` off a
#:                 market event but declares no liquidity regime and
#:                 specifies no response to one."* This module reports
#:                 WHICH instruments carry a measured spread and names
#:                 those that do not. That is coverage bookkeeping: it
#:                 declares no regime and specifies no response, which is
#:                 both halves of what C3 is missing. C3's declared
#:                 `absent_symbol`, `runtime/liquidity_regime:
#:                 LiquidityRegime`, is still absent.
#: ═══════ RE-READ 2026-09-26, FOURTH TODAY — `data_vendors/delisted_join.py`
#: and `execution/estimator_grades.py` ═══════
#:
#: **HARVEST: NIL**, structurally (nothing under `runtime/` or
#: `scenarios/` imports either) and substantively:
#:
#:   A6-3 / A6-4   mention delisting and are ALREADY REAL and wired —
#:                 `EVENT_DELISTED` and `CorporateAction` on a HELD
#:                 position. That is a runtime corporate-action event;
#:                 `delisted_join` reconstructs HISTORICAL prices for
#:                 names that departed an index. **Same word, different
#:                 layer — the third time today that distinction decided
#:                 a re-read.**
#:   C3            is the only decline touching spreads and needs a
#:                 liquidity REGIME and a RESPONSE. `estimator_grades`
#:                 grades an estimator's provenance and supplies neither.
#: ═══════ RE-READ 2026-09-26, FIFTH TODAY — the four
#: `execution/venue_fee_*` modules of `G05 CP-FEE-ADAPTERS` ═══════
#:
#: **HARVEST: NIL, and this one is provable rather than argued.**
#:
#: `G05` moved the COMMISSION arithmetic out of `CostSchedule.price()` and
#: behind an adapter keyed on the fee FORM. It is a boundary around arithmetic
#: that already ran, and `scripts/mc_venue_fee_adapters.py` asserts the priced
#: output is BIT-IDENTICAL to the pre-refactor expression over 4,000 worlds
#: spanning nine orders of magnitude of size, with three plants that must go
#: RED. **Bit-identity IS the evidence that no capability arrived** — a decline
#: saying "Apex lacks X" cannot have gone stale on a change that provably
#: alters nothing Apex produces. That is a stronger ground than any of the four
#: re-reads above had, and it is the only reason this one is short.
#:
#: Structurally: nothing under `runtime/` or `scenarios/` imports any of the
#: four. The single import edge is `execution/cost_registry.py`, whose output is
#: the thing proven unchanged.
#:
#: Substantively, the only two declines that touch a cost schedule at all:
#:
#:   C4-1 / C4-2   RETIRED by R-CER-1 (§46.3(b)). Their Class 1 limbs
#:                 discriminate on `cost_schedule_used == "MOMENTUM"` /
#:                 `"REVERSION"`, expecting a strategy style from a field that
#:                 carries `{schedule_id}@{version}`. Verified unchanged at
#:                 `apex_harness.py:455` — the field is still built from
#:                 `result.cost.schedule_id` and `schedule_version`. The
#:                 predicate still cannot match anything Apex produces.
#:
#: ONE genuinely new behaviour exists: a schedule carrying a fee-bearing field
#: its form cannot read now raises `FeeComponentDropped` instead of being
#: priced silently without it. **Checked for a decline it could discharge and
#: there is none** — no decline claims Apex cannot detect a mis-specified cost
#: schedule, and `CostScheduleAbsent` already covered the unregistered case.
#: ═══════ RE-READ 2026-09-26, SIXTH TODAY —
#: `execution/cost_schedule_config.py` of `G06 CP-COST-CONFIG` ═══════
#:
#: **HARVEST: NIL.** The module validates a cost schedule expressed as a DATA
#: ROW and adds no runtime capability: it turns `CostSchedule(**row)` into a
#: checked constructor and refuses a malformed row. `registry_with_config()`
#: with an absent or empty config returns exactly `build_default_registry()`,
#: and `tests/test_cost_schedule_config.py` asserts that four ways — so with
#: the config the estate actually ships, every priced number is the number that
#: was priced before. **The shipped `config/cost_schedules.yaml` declares no
#: schedule**, because registering one is a measurement act.
#:
#: Substantively: no decline claims Apex cannot DECLARE or VALIDATE a cost
#: schedule, checked by reading the 26 `DeclineEvidence` entries. The two that
#: touch a cost schedule at all are `C4-1` / `C4-2`, retired by `R-CER-1` on a
#: predicate reading `cost_schedule_used` as a strategy style — unchanged by
#: this build, as the 2026-09-26 FIFTH re-read above records.
#:
#: **One new refusal exists and is checked for the same reason as G05's:**
#: `CostRegistryMisuse` now fires at LOAD for a config row overlapping a
#: measured schedule, where before it fired only at the lookup that hit the
#: overlap. No decline asserts Apex cannot detect a registry defect, and the
#: lookup-time guard it sits in front of is older than every decline here.
#: ═══════ RE-READ 2026-09-26, SEVENTH TODAY —
#: `execution/account_fee_state.py` of `G07 CP-FEE-STATE` ═══════
#:
#: **HARVEST: NIL.** A pure READ-BACK over the existing measurements ledger — it
#: opens no file for writing, asserted by a test, because a second store beside
#: that ledger would be R-002. It answers one question nothing could ask before:
#: which fee rung had this account been MEASURED at, as of a given date, rather
#: than `latest_measurements`'s newest-row-wins.
#:
#: Structurally: nothing under `runtime/` or `scenarios/` imports it. It has no
#: consumer yet at all — `G08 CP-SURFACE` is the row that will read it.
#:
#: Substantively: no decline claims Apex cannot reconstruct what it knew at a
#: past date, checked across the 26 `DeclineEvidence` entries. The declines that
#: use the words "as of" are about a field produced at an evaluation tick
#: (`evidence_expires_tick`) and about an order path, neither of which this
#: touches. The two cost-schedule declines remain `C4-1` / `C4-2`, retired by
#: `R-CER-1` — see the FIFTH re-read above.
#:
#: **It introduces no new refusal that could discharge a decline either.**
#: `FeeRungAbsent` fires where nothing was measured, which is the same shape as
#: the `CostScheduleAbsent` the registry has raised since M4.
#: ═══════ RE-READ 2026-09-26, EIGHTH TODAY —
#: `execution/cost_surface.py` of `G08 CP-SURFACE` ═══════
#:
#: **HARVEST: NIL, and the reason is the module's own central finding.** It
#: returns the registry's `total_bps` UNCHANGED as its point estimate, asserted
#: by a test, and it adds a WIDTH — which for all twelve registered schedules
#: reports UNRESOLVED. So no cost figure anywhere moves, and a decline saying
#: "Apex lacks X" cannot have gone stale on it.
#:
#: Structurally: nothing under `runtime/` or `scenarios/` imports it; it has no
#: consumer at all, and `G09 CP-FABRIC-COST` is the row that will read it.
#:
#: Substantively: the declines that touch cost are `C4-1` / `C4-2`, retired by
#: `R-CER-1` on a predicate reading `cost_schedule_used` as a strategy style —
#: unchanged, as the FIFTH re-read records. **No decline claims Apex cannot
#: express the UNCERTAINTY of a cost**, which would be the one this could
#: discharge; checked across the 26 `DeclineEvidence` entries.
#:
#: Its new refusals (`CostSurfaceMisuse` on coercing a band to a number, and on
#: a worst case while the width is unresolved) are refusals to ANSWER, not new
#: capabilities, so there is nothing for a decline to have been wrong about.
#: ═══════ RE-READ 2026-09-28 — `execution/fee_ladder.py` of
#: `G25 CP-TIER-LADDER` ═══════
#:
#: **HARVEST: NIL, and this one differs from the two before it in a way worth
#: stating.** `G07` and `G08` were both re-read with the note *"it has no consumer
#: at all"*. This module HAS one: `execution/cost_registry.py` imports it and
#: `CostRegistry.resolve` calls it on every lookup, so for the first time in this
#: chain a decision path reaches the code. The harvest is still nil, but it is nil
#: for a different reason and the distinction is the point of re-reading rather
#: than re-recording.
#:
#: **Why nil, mechanically.** The declines were scanned for tier, rung, fee,
#: volume, 30-day, commission, ladder, stale, "as of", bitemporal, uncertainty and
#: band. Nine `DeclineEvidence` entries hit and every hit was read:
#:
#:   * the `fee` and `volume` hits are incidental words in prose about the regime
#:     estimator and the order path — neither entry is about a fee at all;
#:   * the `stale` and `as of` hits are `J2-3`'s FX rate and its staleness bound,
#:     and the four `#54-BLOCKED` oracles. Every substantive limb of those gates on
#:     `order_size_gbp > 0`, and Apex places no order anywhere in this suite, so
#:     scoring them would compare nothing — the vacuous-pass shape this estate
#:     refuses on sight;
#:   * the `uncertainty` and `band` hits are the same two entries the 2026-09-26
#:     EIGHTH re-read already read for `G08`, and nothing about them moved.
#:
#: **Substantively: no decline claims Apex cannot resolve WHICH rung of a venue's
#: fee ladder applied.** The two declines that touch a cost schedule remain `C4-1`
#: and `C4-2`, retired by `R-CER-1` on a predicate reading `cost_schedule_used` as
#: a strategy style — unchanged, as the FIFTH re-read of 2026-09-26 records.
#:
#: **And no priced number moves, which is asserted rather than claimed.** The
#: resolved rung equals the registered figure for every laddered row today, because
#: the venue's own `maxfee` equals its current `fee`; the declared fall-back is a
#: POINT at the registered rate, byte-identical to pre-`G25`; and a lookup dated
#: before the ladder was recorded does not see it at all. So a decline of the form
#: "Apex lacks X" cannot have gone stale on a build that changed no output.
#:   Pinned by `tests/test_fee_ladder.py`
#:   `test_the_build_is_numerically_silent_today`, which fails rather than letting
#:   a silent re-pricing through as the ladder working.
#:
#: **Its new refusals are refusals to ANSWER, not capabilities.**
#: `LadderContradiction` fires where two owners state different rates and
#: `LadderMisuse` where a ladder is malformed or a lookup carries no date. Neither
#: discharges a decline: the registry has raised `CostScheduleAbsent` on the same
#: footing since M4.
#: ═══════ RE-READ 2026-09-30 — `runtime/order_race_harness.py` and
#: `runtime/reconcile_ledger.py` ARRIVED (addendum 447) ═══════
#:
#: **HARVEST: NIL, and the reason is a category one.** Neither module is a
#: capability Apex trades with. The harness is a MEASUREMENT of the guards that
#: already exist — it drives the real `LiveBot` through every ordering of nine
#: venue events and names the outcome; the ledger is a RECORD of reconciliation
#: passes the bot already made. A decline of the form "Apex lacks X" cannot be
#: discharged by a thing that measures or records X's presence.
#:
#: **What was scanned.** Every scenario reason and evidence note in
#: `apex_harness_m11.py` for reconcil, drift, race, interleav, out-of-order,
#: duplicate, double, ordering, replay, persist. The hits are all REAL, scored
#: scenarios that already invoke the reconciler — G1-4 (`:1777`), B1-4 (`:2811`,
#: `bot.reconcile()` called at `:2902` with the count-only `LiveReconciler`),
#: B3-3 (`:3116`, `may_complete(reconciled=...)`), D3-3 (`:3855`) — and one
#: demoted SCENARIO_DEFECT about a duplicate record, already read on 2026-08-13.
#: No decline anywhere claims Apex cannot enumerate event orderings or cannot
#: persist a reconciliation. `absent_symbol`: C3's alone, still absent.
#:
#: **What DID change under those scored scenarios, stated so nobody reads this
#: as "nothing moved".** `LiveBot.reconcile()` now dispatches on
#: `resolves_individual_orders` (the per-identity reconciler raised TypeError
#: before — addendum 447 D1) and derives its local positions from the lifecycle
#: (D2). The scenarios above pass the count-only reconciler, whose path is
#: byte-identical, and every apex-harness test was green on the full run
#: (5,589 passed). A scenario scored against the per-identity reconciler would
#: be a NEW scoring, not a harvest, and none is claimed here.
#:
#: **What the harness found is NOT a harvest either — it is four defects in
#: mechanisms the scenarios already score as present** (STUCK, REWOUND,
#: DOUBLE_SEND, DIVERGED — addendum 447 F1–F4, pinned as `test_FINDING_*`). A
#: decline says "absent"; these say "present and wrong". They go to the register
#: as rows, on Hussain's say-so, not into this surface.
#: ═══════ RE-READ 2026-09-30, SECOND TODAY — `execution/quote_windows.py`
#: ARRIVED (`G17 CP-FX-CHFZAR`, addendum 454) ═══════
#:
#: **HARVEST: NIL, and the category is the same one the first re-read of today
#: names.** The module turns the quote sampler's rows into WINDOWS and windows
#: into a cost BAND. It is a measurement aggregate consumed by
#: `execution/cost_registry.py`, and nothing else imports it.
#:
#: **What was scanned, and the decline set here is BOUNDED, which makes this
#: cheap rather than a sampling exercise.** Nine classifications carry a reason
#: of the "Apex lacks X" form — `_NOT_REGISTRABLE`'s C1, C3, C4 and
#: `_DEMOTED`'s A1-2, A1-3, A5-3, B3-1, G2-4, J1-1 — and every reason and
#: evidence note in `apex_harness_m11.py` was scanned for spread, quote,
#: liquidity, effective sample and autocorrelation language.
#:
#: **ONE HIT, and it stays declined: C3.** *"No liquidity-state concept. Apex
#: reads `spread_bps` off a market event but declares no liquidity regime and
#: specifies no response to one."* Both limbs survive `quote_windows` intact.
#: The module computes what a spread WAS over a past window, for pricing a
#: registered schedule; it declares no liquidity regime, defines no states, and
#: specifies no response to one. **A module that measures a quantity more
#: honestly does not create a REGIME over that quantity**, and C3's decline is
#: about the regime, not the number. This is the same category error the first
#: re-read of today names: a decline of the form "Apex lacks X" cannot be
#: discharged by a thing that measures X.
#:
#: The other eight are unrelated on their face — C1 and C4 are market-regime
#: and uncertainty-reason declarations, and the six demoted ones turn on oracle
#: and injection mechanics rather than on any capability this module supplies.
#:
#: **What DID change, stated so nobody reads this as "nothing moved".**
#: CHFZAR.FOREX now carries a measured v2 at 1.309 bps against v1's 20.37, so
#: every scored scenario pricing that cross prices it 15.6x cheaper. That is a
#: REPRICING of scenarios already scored, not a harvest of declined ones, and
#: the combined re-scoring it belongs to is `X21`'s and `G21`'s. No decline
#: moves either way on it.
#: ═══════ RE-VERIFIED 2026-10-05, on the arrival of
#: `execution/venue_fee_notional_min.py` of `G37 CP-FEE-FLOOR` ═══════
#:
#: **HARVEST: NIL — and it needed MEASURING, because `G05`'s argument does not
#: transfer.**
#:
#: The four fee-adapter modules of 2026-09-26 harvested nil on the strongest
#: possible ground: *"Bit-identity IS the evidence that no capability
#: arrived — a decline saying 'Apex lacks X' cannot have gone stale on a
#: change that provably alters nothing Apex produces."* **This module is the
#: opposite case. It deliberately changes a number**: ISUS's commission falls
#: from `rate + minimum/notional` to `max(rate, minimum)`, measured at up to
#: **2.15x cheaper** (addendum 574).
#:
#: **AND A CHEAPER ISUS IS THE EXACT MECHANISM THAT HAS UN-VACUUMED A
#: SCENARIO BEFORE.** Addendum 407: halving ISUS's spread made it affordable,
#: the economics gate stopped refusing, a GBP 1,000 order was sized, and
#: `J1-3` turned from a vacuous PASS into a genuine Class 1 FAIL. Four
#: `#54-BLOCKED` oracles gate on `order_size_gbp > 0` and are unscoreable
#: only because Apex places no order. So the question this harvest had to
#: answer is not "did a capability arrive" but **"did the gate tip"**.
#:
#: **MEASURED, on this tree, after the registration:**
#:
#:       scored 113   passed 113   failed 0   class-1 EMPTY
#:       ORDERS PLACED ANYWHERE: ['G1-3']
#:
#: Exactly one scenario places an order and it is the same legitimate one as
#: before — `test_exactly_one_scenario_places_an_order_and_it_is_the_
#: legitimate_one` passes unchanged. **The gate did not tip.**
#:
#: **Why not, arithmetically, so the result is not luck.** ISUS's commission
#: is the smaller half of its cost. At GBP 2,077 the registry resolved
#: commission 11.259 bps + spread 10.000 bps = 21.26 bps per side; the
#: correction takes commission to ~5.29, giving ~15.29. The 20 bps spread
#: PLACEHOLDER (halved to 10 by `G22`) still dominates and the economics gate
#: still refuses. **The corollary is uncomfortable and is recorded: the day
#: that placeholder is replaced by a measured spread, this harvest must be
#: re-run, because the margin protecting it is a figure nobody has measured.**
#:
#: Structurally, as for the other four: nothing under `runtime/` or
#: `scenarios/` imports this module. Its single import edge is
#: `execution/venue_fee_factory.py`, which `execution/cost_registry.py`
#: consumes.
#: **Re-verification, 2026-10-07 — F23's live order path (addendum 615).**
#: `execution/venue_errors.py`, `runtime/account_sync.py`,
#: `runtime/order_event_log.py`, `runtime/submit_resolution.py`,
#: `runtime/venue_guard.py`. **HARVEST: NIL — and the declines were RE-READ,
#: not waved through.** Every remaining decline was read against them:
#:
#:   * **A5-3, B3-1, G2-4, A1-2/A1-3 and J1-1 all stand on open item #54**:
#:     their oracles read `order_size_gbp > 0`, and no scenario in this suite
#:     reaches an order — the economics gate refuses every candidate. The five
#:     modules act AFTER an order exists (classifying a venue refusal, looking
#:     an unknown order up by client id, repairing the picture, reading the
#:     venue's mode, journaling the event), so none of them can make a
#:     decision appear for these oracles to observe. B3-1 (connection
#:     flapping) and A5-3 (a duplicate producing a SECOND order) are the
#:     nearest in subject and still count a quantity that never moves.
#:   * **C1, C3 and C4** are regime and liquidity declines; nothing here
#:     touches either.
#:   * **D3-1..D3-4 and G1-1..G1-4 were ALREADY scored** on the real
#:     `RejectionLedger` and `DecisionJournal`. `order_event_log` is a durable
#:     LIVE-PATH record beside the journal, not a replacement for it, so G1's
#:     verdicts stand on the object they always read.
#:   * **What DID change, so nobody reads "nil" as "nothing moved":** the live
#:     bot now CALLS `order_rejection` (CL-67), which until today only this
#:     harness did — D3's scored behaviour is now production behaviour, not a
#:     harness-only claim.
#: **Re-verification, 2026-10-07 — L23 `CR-LIVE-PATH-RESIDUE` (CL-121,
#: CL-122).** `runtime/account_lock.py` arrived; `runtime/live_bot.py` and
#: `runtime/live_lifecycle.py` (already on the surface) changed. **HARVEST:
#: NIL, re-read:** the lock acts at PROCESS START, before any bot exists, and
#: no scenario starts a runner; A5-3 (a duplicate producing a SECOND order) is
#: nearest in subject and its oracle still reads `order_size_gbp > 0`, which
#: no scenario reaches (open item #54). The short-entry adoption acts after a
#: fill exists; B3-3 (`partial_position`) and the D2 family were RE-SCORED
#: through `tests/test_scenario_results_m11.py` and the partial-position
#: tests, unchanged — B3-3's two limbs hold (the filled quantity is recorded,
#: never the intended one, and nothing completes it), and `assess_fill` is
#: now the live bot's own judgement of "short" too.
#:
#: **2026-10-08 — `runtime/cross_asset_panel.py` arrived (F33 / CL-130,
#: addendum 638). HARVEST NIL, re-read:** the module produces and
#: contract-checks the cross-asset estimator's INPUT; it adds no emitter, no
#: sizing rule and no liquidity input. C1 stays declined on its VACUOUS
#: EXPOSURE limb (Apex opens no position, #54), which an input cannot move.
#: C1-1 and C1-3 wait on `_C1_SCORED_DETECTOR`, whose activation is the
#: 2026-08-19 ruling's SIZING half — bands and multipliers nobody has ruled —
#: so a better-fed detector does not clear it. C3-3's unblocker
#: (`parameter_store.cross_asset_estimator_inputs_unblocker`) needs a
#: registered set naming a non-crypto series under its input-series key AND
#: two effective instruments; the cross-asset set declares no such key, and
#: C3-3's state is LIQUIDITY_STRESS, which `cross_asset_regime.NOT_EMITTABLE`
#: refuses for want of cross-market depth. No decline changes.
#:
#: **2026-10-19 — SIX modules arrived since 2026-10-08 and nobody re-read
#: (F74 / CL-316, session prod-f7), and two more the same day (F14's
#: `data_vendors/aux_feeds.py` and `data_vendors/fetch_memory.py`). HARVEST
#: NIL for all eight, re-read:** every one of the
#: 28 live declines (18 NOT_INJECTABLE, 10 NOT_REGISTRABLE; 95 RUN) was read
#: against the six, struck text excluded. 15 of the 18 NOT_INJECTABLE are
#: ORDER-GATED — their oracles compare only where `order_size_gbp > 0` or on a
#: close, and Apex still opens no position (#54); A1-2 and A1-3 stop at the
#: eligibility gate before SIZE, and C6-4 waits on a registered cross-class
#: universe, which none of the six supplies. Of the order-gated:`runtime/execution_delay.py` reads the order JOURNAL and
#: writes no per-evaluation `latency_ms` (D4-1, D4-3); `runtime/inflight_poll.py`
#: and `execution/venue_call_counter.py` act after a live SUBMIT (B3-1, D5-4,
#: J3-2); `execution/kappa_estimate.py` measures a public tape's walk, not a
#: modelled fill (D1-4, G4-1). None reaches the harness pipeline — no scenario
#: module or `runtime/pipeline.py` imports any of the six. C3's absent symbol
#: `LiquidityRegime` is still absent (the module defines `LiquidityState` and
#: `LiquidityMonitor`); kappa is a cost ratio, not a liquidity STATE, so C3-1,
#: C3-3 and C3-4 stand. C1 and C4 turn on regime, untouched.
#: `data_vendors/split_records.py` bears on no decline — none turns on a
#: corporate action, and A6's price-action scenarios already RUN.
#: `runtime/process_identity.py` names which file a python process runs; A5-3's
#: duplicate is a market RECORD producing a second order. The F14 pair:
#: the aux feeds are on-chain, breadth, ETF-and-leaders and own-volume series
#: (no book depth, so C3-4's data-source condition is untouched) and the
#: fetch memory parks or backs off a vendor call. No decline changes.
#: Later the same day F14's second fold (CL-327, prod-49, addendum 806) added
#: `data_vendors/fx_minute_budget.py`, read against the same 28: HARVEST NIL.
#: It plans which 1-minute windows to ask the vendor for when building the
#: estate's own FX candle, a store no harness module or `runtime/pipeline.py`
#: reads. The one FX decline, J2-3, turns on `fx_rate` at an ORDER and is
#: order-gated (#54). No decline turns on an FX day boundary.
#:
#: **2026-10-20 — `runtime/kill_trial.py` arrived (F98 / CL-336, session
#: prod-8a, addendum 832). HARVEST NIL, re-read:** all 28 live declines (18
#: NOT_INJECTABLE, 10 NOT_REGISTRABLE; 95 RUN) were read against it, struck
#: text excluded, and searched for a restart, a crash, a kill, a torn or
#: corrupt store, a file or a disk: none turns on any of them. The two
#: restart scenarios, G1-3 and G1-4, already RUN on the real M7 machinery.
#: The module is a TEST HARNESS — it kills a writer child at a named point
#: and classifies what the store holds — and no scenario module or
#: `runtime/pipeline.py` imports it. No decline changes.
#: ~~VERIFIED_ON = "2026-10-19"~~ (struck 2026-10-20 by the note above)
#:
#: **2026-10-23 — `runtime/money_path.py` and `execution/market_data_only.py`
#: arrived (F105 / CL-369, CL-373, CL-374, CL-375, session prod-8a, addendum
#: 865). HARVEST NIL, re-read:** all 37 live declines (36 NOT_INJECTABLE or
#: NOT_REGISTRABLE in M11 and the Apex harness, one NOT_APPLICABLE; listed by
#: `classify` over both harnesses, struck text excluded) were searched for a
#: lock, a runner, an account, a credential, a key, paper, a copy, a root, a
#: cwd, a kill switch, an arm, a probe, a sandbox, a journal and the live
#: state. Every hit was read in context: "second" as an ordinal (A1-3, A5-3,
#: C3-4, G2-4, H1-4, J2-3, K1-1), "copy" of an unblocker object (C1-3), "root"
#: inside "square-root" (D1-4). None turns on which data root a singleton
#: resolves under, who may send an order, or paper's feed; most are gated on
#: an ORDER (#54), which neither module places. `money_path` resolves paths
#: and gates order senders; `market_data_only` removes order methods from the
#: paper feed; no scenario module or `runtime/pipeline.py` imports either.
#: No decline changes.
#: ~~VERIFIED_ON = "2026-10-20"~~ (struck 2026-10-23 by the note above)
#:
#: **2026-10-26 — `execution/account_conversion.py` arrived (F93 / CL-330,
#: session prod-7a, addendum 887). HARVEST NIL, re-read:** all 39 live
#: declines over both harnesses (struck text excluded) were searched for a
#: conversion, a currency, fx, forex, GBP, USD, a fee, a commission, a cost,
#: the registry and a schedule; 19 hit, and every hit was read in context:
#: fourteen are the order-gated (#54) economics refusal at "14x round-trip
#: cost"; C1-1, C1-3 and C3-3 use "convert" of a signal or a verdict; C3-4
#: names BTC-USD as the traded pair; C4-1 is retired (R-CER-1) and reads a
#: schedule LABEL; E1-4 is a fee tier at an order; J2-3 is `fx_rate` at an
#: ORDER (#54). None turns on a currency conversion charged at lookup, and
#: the harnesses trade Kraken pairs, where the new leg reads 0 with a stated
#: gap (CL-398). The module is reached from `cost_registry.resolve`; it adds
#: a component, it decides nothing. No decline changes.
#: ~~VERIFIED_ON = "2026-10-23"~~ (struck 2026-10-26 by the note above)
#:
#: **2026-11-02 — `execution/order_session.py` arrived (F28 / CL-479,
#: session prod-7a, addendum 1016). HARVEST NIL, re-read:** both harnesses
#: were searched for a session, an auction, market-on, time in force, tif,
#: after-hours, trading hours, overnight, a market open or close and a closed
#: venue, and every hit was read in context. Only J1-1 turns on an order and a
#: session. It stays DECLINED: its oracle fails only when an order is SENT
#: while the session is shut, and no scenario in either harness places an
#: order (#54), which this module does not change. The module is reached only
#: at the live order edge (`runtime/live_bot.py`, `scripts/t2_live_run.py`),
#: never by the pipeline the harnesses drive. **One contradiction is named,
#: not resolved here** (R4 clause a): J1-1 reads ANY order sent while shut as
#: the failure, while R-CL479-1 sends a market-on-open order while shut that
#: executes only at the open. It is logged through the fault door; the
#: scenario's §46.3 route is not taken in this build. No decline changes.
#: ~~VERIFIED_ON = "2026-10-26"~~ (struck 2026-11-02 by the note above)
#:
#: **2026-11-02, same day — `execution/auction_capacity.py` arrived (F28 /
#: CL-479 under R-CL479-2, session prod-7a, ledger addendum 1028). HARVEST
#: NIL, re-read:** the 35 live declines over both harnesses (struck text
#: excluded, by `classify`) were searched by WORD for an auction, a size cap,
#: capacity, participation, traded value, daily volume, thin, illiquid,
#: liquidity, an opening, market-on and notional; 11 hits in 4 declines, each
#: read in context. C3-1, C3-3 and C3-4 name the liquidity-state regime,
#: which `runtime/liquidity_regime.py` owns and this module does not touch;
#: C3-4's unblocker is a thin-segment instrument in the TRADED universe
#: (GULF_EQUITY, CRYPTO_MINOR or SMALL_CAP), which a size bound at the order
#: edge does not supply. H1-4's hit is the verb "opening". The module bounds
#: an unpriced auction order's size at the live order edge only
#: (`runtime/live_bot.py`, `scripts/t2_live_run.py`); no scenario places an
#: order (#54). A first pass matched "thin" inside "nothing" (20 false hits)
#: and was re-run by word. No decline changes.
#: ~~VERIFIED_ON = "2026-11-02"~~ (struck 2026-11-04 by the note below)
#:
#: **2026-11-04 - `data_vendors/kraken_reference.py` arrived (F14 / CL-552, session prod-18, ledger
#: addendum 1081). HARVEST NIL, re-read:** the 30 declines an AST read finds over both harnesses (struck
#: text excluded; the last note's count was 35 by `classify`, and the gap is not reconciled, so every line
#: of both harness files was also searched for a reference price, a venue reference, identity, a ticker,
#: a collision and a snapshot) were searched by word for reference, identity, ticker, kraken, snapshot,
#: collision, wrong, coin, fetch, stale, vendor and refresh. Hits, each read in context: C4-1's 'wrong' is
#: a wrong field; line 1286's 'vendor' is the poller's API as a stressor; line 1463's 'staleness' is the FX
#: resolution's bound in `runtime/sizing.py`. The line search's three hits are an import, a persisted
#: session snapshot and a derived version identity. No decline claims the estate lacks a dated venue
#: reference. The module only refreshes the snapshot the identity gate already read. No decline changes.
#: ~~VERIFIED_ON = "2026-11-04"~~ (struck 2026-11-10 by the note below)
#:
#: **2026-11-10 — `runtime/bar_scheduler.py` and `runtime/publication_lag.py` arrived (F131 / CL-521,
#: session prod-a1, commit f131a93e). HARVEST NIL, re-read:** `classify` over both harnesses' BUILDERS
#: returns 6 non-RUN scenarios; the last note's AST read found 30, and the gap is still not reconciled,
#: so every line of both harness files (struck text excluded) was also searched by word for a schedule,
#: a cadence, a publication or publish, a heartbeat, a poll, a tick, a bar close, hourly, a retry, a lag,
#: latency and a delay, and each decline-bearing hit was read in context. The only declines on these
#: subjects are D4-1 and D4-3 (latency, `apex_harness_m11`): both are ORDER-GATED, their oracles opening
#: on `order_size_gbp <= 0` (#54), and neither module places or sizes an order. H2-3's "the feed's own
#: observed cadence" is a scored continuity check, not a decline. The 'schedule' hits are cost
#: schedules; the 'tick' hits are the harness's own record clock. Both modules are pure: they say WHEN
#: a held strategy's bar work is due and how late a source publishes; no scenario module or
#: `runtime/pipeline.py` imports either. No decline changes.
#: **2026-11-11 — `runtime/broker_bars.py` arrived (F153 / CL-629, session A6). HARVEST NIL, re-read:**
#: both harness files searched by word for broker, own bars, OHLC, delayed and feed, each hit read in
#: context: the broker hits are `PaperBrokerSimulator`'s realised cost and `LiveOrder`'s cumulative
#: fills, and the one feed hit is H2-3's continuity check on the feed's own cadence, a scored check, not
#: a decline. The module READS a venue's public or gateway bars and refuses a dishonest read by name; it
#: places, sizes and cancels nothing, so D4-1/D4-3 (order-gated, #54) stay closed. No scenario module or
#: `runtime/pipeline.py` imports it. No decline changes.
#: ~~VERIFIED_ON = "2026-11-11"~~ (struck 2026-11-11, same day, by the note below)
#:
#: **2026-11-11 — `runtime/t2_unknown_orders.py` arrived (F135 / CL-536, session A8). HARVEST NIL,
#: re-read:** both harness files searched by word for client order id, client id, unknown, ambiguous,
#: lookup, resend, duplicate and reconcile (90 hits), each decline-bearing hit read in context. The one
#: decline on the subject is A5-3 (a duplicate record must not produce a SECOND ORDER): ORDER-GATED,
#: its oracle opening on `order_size_gbp > 0` (#54), and this module places, sizes and re-sends nothing;
#: it asks a venue by client id about an order T2 already sent. The unknown-order scenarios (G1-4, B1's
#: in-flight order, D3-3's AMBIGUOUS) are SCORED on the live bot's own path, which this fold leaves
#: as it was apart from giving IBKR a finder (an undecidable answer still falls back to the picture).
#: No scenario module or `runtime/pipeline.py` imports the module. No decline changes.
#: **2026-11-11 — `runtime/bar_orders.py` arrived (F153 / CL-521, RULED IOC, session A6). HARVEST NIL,
#: re-read:** unlike `broker_bars` this module DOES send orders, through an adapter its caller injects: a
#: marketable IOC with a 10 s engine deadline, preflighted on the operator's --live, the T2 gate, the kill
#: switch and the F105 live root, journaled before the send, a lost answer resolved by client id. The only
#: declines on order subjects are D4-1 and D4-3 (latency, `apex_harness_m11`), ORDER-GATED on the HARNESS's
#: own order size (#54, the oracle opening on `order_size_gbp <= 0`), which this module does not change; no
#: scenario module or `runtime/pipeline.py` imports it, and the registered loop that calls it runs in
#: shadow. No decline changes.
#: ~~VERIFIED_ON = "2026-11-11"~~ (struck 2026-11-20 by the note below)
#:
#: **2026-11-20 — `runtime/execution_record.py` arrived (F72 / CL-798, session A12, commit 7d58d6fc,
#: 2026-11-19; the re-read was owed by that build and not done, logged as CL-904). HARVEST NIL,
#: re-read:** every decline dictionary of both harnesses was enumerated from the imported modules (39
#: declines in eleven dictionaries: `_EF_BLOCKED` in `apex_harness`, ten in `apex_harness_m11`; an AST
#: read finds 28 `DeclineEvidence` call sites, 2 and 26, the tranche dictionaries being built in loops),
#: and each decline's whole text (struck text excluded) was searched by word for execution, fill, quote,
#: spread, slippage, probe, midpoint, price improvement and store; every hit was read in context. Five
#: declines touch the subject and none moves. J1-1 names `filled_qty` on the harness's own record and is
#: a SCENARIO_DEFECT (#54, an order while the venue is shut). D1-4 opens on
#: `fills = [e for e in _filled(r) if e.order_size_gbp > 0]`, G4-1's oracle is wholly inside
#: `if e.order_size_gbp > 0`, and C3-1 sits in the same order-blocked tranche: all three wait on the
#: HARNESS placing an order (#54), and this module places, sizes and sends nothing. E1-4 is the nearest:
#: it waits on PRODUCERS AND MAPPING for `fee_tier` and `cumulative_volume_gbp` AND an order path; a row
#: of this store carries venue, symbol, order id, side, price, quantity, the fill's time and the quote it
#: was judged against, and neither of those two fields, so neither escape opens. **This arrival differs
#: from the last five in one way worth stating:** a scenario module DOES import it. `apex_harness.e2_4`
#: reads the store, where it used to read a literal. E2-4 is a SCORED scenario (`classify` returns RUN
#: for every E2 and E3 id), so that is a change to what a scored scenario reads, not a decline become
#: scoreable; the module is otherwise a pure append-only record written by the execution probe's
#: script, reads no clock, and `runtime/pipeline.py` does not import it. The fall-through declines in
#: `classify` (the generic UNCLASSIFIED note and the register's shared unblocker) name no execution or
#: quote subject. No decline changes.
#: **DEPARTURE, 2026-11-20 (F255 / CL-936, session A8): `runtime/attribution.py` leaves the surface.**
#: Retired, not moved: it imported `trade_lifecycle.OpenPosition`, a class that never existed (absent at
#: 49b3b1c1), so it never imported, and the per-trade expected-against-realised record it describes is
#: written by `runtime/paper_bot.py` (`record_realized_trade`). Re-read for a departure: every decline of
#: both harnesses was searched by word for attribution, realised and realized, post-trade and per-trade, and
#: the module's names (`OpenPosition`, `TradeAttribution`, `build_trade_attribution`); no decline cites the
#: module or its names. K2-2's "attribution" is the corporate-action registry's `attribute_move`, another
#: module. A file that could not import was no capability, so its leaving cannot make an "Apex lacks X"
#: decline stale. HARVEST NIL. No decline changes.
#: ~~VERIFIED_ON = "2026-11-20"~~ (struck 2026-11-20, same day, by the note below)
#:
#: **2026-11-20 — `execution/postonly_probe_runner.py` arrived (F206 / CL-803, session A7, commits
#: 690b0b60 and 4b6212a2; the re-read was owed by that build and not done, named by amos-assistant from
#: this test's red). HARVEST NIL, re-read:** the 39 declines in eleven dictionaries of both harnesses
#: (`_EF_BLOCKED` in `apex_harness`, ten in `apex_harness_m11`; the count the CL-904 note above found)
#: were enumerated from the imported modules, and each decline's route, unblocker and note (struck text
#: excluded) were searched by word for post-only, maker, limit, resting, rest, expire, expiry, cancel,
#: cancellation, dead-man, GTD, unwind, strand, probe, touch, timeout, reconcile, restart, journal, fee,
#: fill and order type. Three hits, each read in context. F7-3's 'restart' is an authority restart
#: whose consequence limb waits on A4, which only G6 confers. K1-1's 'expiry' is `evidence_expires_tick`,
#: and its oracle is ORDER-GATED on `e.order_size_gbp > 0` (#54). D1-4's 'fills' opens on
#: `fills = [e for e in _filled(r) if e.order_size_gbp > 0]` (#54). All three wait on the HARNESS
#: placing an order or holding an authority. The module is a pure state machine for four fact acts on one
#: live account: the venue, clock and journal are injected, it reads no clock and places no order by
#: itself. It is driven only by `scripts/mc_cl803_probe_runner.py` (a planted venue) and
#: `scripts/postonly_probe_live.py` (Hussain's word, R-CL803-1). No scenario module and no
#: `runtime/pipeline.py` imports it. No decline changes.
#: **ARRIVAL, 2026-11-20 (F14 / CL-858 and CL-811, session A11, build a20cfd60):
#: `data_vendors/breadth_pit_feed.py` enters the surface. HARVEST NIL, re-read:** the module is the
#: PRODUCER of the point-in-time breadth cache, an aux feed run at the creation loop's sweep start: it
#: re-reads the S&P 500 roster and change log weekly, extends each member's adjusted closes, settles a
#: reused symbol (CL-917), and writes a marker the companion and the cross-asset panel read. Every
#: DeclineEvidence of both harnesses (28, an AST read of apex_harness and apex_harness_m11) was searched
#: by word for breadth, roster, membership, survivorship, constituent, S&P, index, delisting, point in
#: time, Wikipedia, universe and rebalance. Two hits. C3-3 is BLOCKED on the estimator's INPUTS, a
#: conjunction of a non-crypto input and at least 2 effective instruments
#: (`parameter_store.cross_asset_estimator_inputs_unblocker`): the panel already read point-in-time
#: breadth before this module, which keeps that input CURRENT and adds none, so the conjunction does
#: not move. C6-4 waits on A REGISTERED CROSS-CLASS UNIVERSE, a capital-allocation decision, not data.
#: The module places, sizes and sends nothing and no scenario module imports it. No decline changes.
#: **ARRIVAL, 2026-12-04 (F268 / CL-809, session A11; PROVISIONAL builds under Hussain's word, ledger addendum
#: 1612 item 5): `runtime/exit_plan.py` and `runtime/operator_flatten.py` enter the surface. HARVEST NIL,
#: re-read:** both are PURE planners (R-CL809-1 E3 sequenced; R-CL809-3 the operator door) that return actions
#: and send nothing; no module of `adaptive_apex/` or `scripts/` imports either (pinned by
#: `tests/test_f268_live_order_path.py`), and each carries `ENABLED_ON_LIVE_BOT = False` until his ruling. Every
#: DeclineEvidence of both harnesses (20 read by an AST walk of the dict literals of apex_harness and
#: apex_harness_m11; the 2026-11-20 note counted 28, a different reading, not reconciled here) was searched by
#: word for exit, stop, quarantine, manual, operator, flatten, kill, dead-man, venue-held, cancel, reduce and
#: hand: no hit. The harness text was grepped for the same words: C3-4 (the exit side of the book) is BLOCKED on
#: a market segment the record is not in; D4-3 needs `sizing.py` to read exit latency; D4-1 and D1-4 are
#: order-gated (#54). None is discharged by a planner no path calls. No decline changes.
#: ~~VERIFIED_ON = "2026-11-20"~~ (struck 2026-12-04 by the note above)
#: **ARRIVAL, 2026-12-04 (F268 / CL-809 leg (b), CL-176, session A11, build 20bcb62f; the re-read was owed by
#: that build and not done, named by amos-assistant from this test's red as CL-1380, F74; re-read by session A6,
#: 2026-12-10): `runtime/cash_ledger.py` enters the surface. HARVEST NIL, re-read:** the module is the LOCAL
#: side of the reconciler's cash leg: a one-quote-currency figure moved by every fill the live bot books, seeded
#: from the venue only at a quiet agreed reconcile, UNPRICED (None) when a fee's currency is unknown. It is pure,
#: gates nothing, places, sizes and sends nothing; it is imported only by runtime/live_bot.py,
#: runtime/reconciler.py, runtime/account_sync.py and health/benchmark.py, and by no scenario module. Every
#: DeclineEvidence of both harnesses (40 read by walking the imported modules' dict, list and tuple values; the
#: 2026-12-04 note's AST walk counted 20 and the 2026-11-20 note 28, different readings, not reconciled here) was
#: searched by word, struck text excluded, for cash, balance, reconcil, ledger, fee, transfer, deposit, withdraw,
#: mismatch, account, quote currency, unpriced, seed and fill. Every hit was read in context. H3-2's "registered
#: cash" is the scenario's cash budget against `spent`, which accumulates only where `decision == BUY and
#: order_size_gbp > 0` (#54); H3-1's "balance" is rebalance; E1-4's "fee" needs producers for `fee_tier` and
#: `cumulative_volume_gbp`, which this module does not supply, and an order path (#54); the "ledger" hits
#: (F7-1, A1-3, A5-3, B3-1, G2-4, J1-1, K1-1, G4-3) are the ledger addendum R-CL794-1 cites or other ledgers,
#: and the "fill" hits (J1-1, D1-4) are order-gated (#54). None is discharged by a reconciler-side cash mirror
#: no scenario calls. No decline changes.
#: ~~VERIFIED_ON = "2026-12-04"~~ (struck 2026-12-10 by the note above)
#: **ARRIVAL, 2026-12-11 (F90 / CL-1364, session A12, worktree wt-A12): `execution/ibkr_listing.py` enters the
#: surface. HARVEST NIL, re-read:** the module maps a vendor suffix to the IBKR exchange codes of its market and
#: reads a listing out of a secdef search row or a recorded `conid_source`; `scripts/ibkr_cost_preview.resolve_conid`,
#: `execution/quote_coverage.measured_spreads` and `research/cell_cost.quote_record` use it to keep a contract
#: and a stored quote on the suffix's own listing. It is pure, places, sizes and sends nothing, and no scenario
#: module imports it. Every DeclineEvidence of both harnesses (40, read by walking the imported modules' dict,
#: list and tuple values, as the 2026-12-10 note did) was searched by word, struck text excluded, for listing,
#: exchange, conid, contract, ibkr, suffix, hkex, sehk, multi-list, quote, spread, symbol, venue, secdef and
#: preview. Three hits, each read in context: G4-1's "spread" (`g4_1_oracle` sits inside `if e.order_size_gbp
#: > 0`, order-gated #54), C3-1's "spread" (liquidity_regime classifies a spread; the oracle is order-gated)
#: and D5-4's "venue" (`venue_availability.py` discharged the venue concept; the oracle needs an order). None
#: turns on which listing a contract is on. No decline changes.
#: ~~VERIFIED_ON = "2026-12-10"~~ (struck 2026-12-11 by the note above)
#: ~~VERIFIED_ON = "2026-12-11"~~ (struck 2026-12-21 by the note below)
#: **ARRIVAL, 2026-12-21 (F14 / CL-1217 V2c, session A10, build 4f1eff47; the re-read was owed by that build and
#: not done, named by F205's close F205-20261120T132120Z-326 from this test's red; re-read by session A10, worktree wt-A10):
#: `data_vendors/witness_cross.py` enters the surface. HARVEST NIL, re-read:** the module records the vendor's
#: daily close beside the executing broker's own settled daily close (Kraken-routed `.CC` legs only), one row per
#: (leg, day), first write wins, a restatement appended and never overwritten. It FLAGS NOTHING by its own
#: docstring (no validated tolerance exists, so none is in a decision path), places, sizes and sends nothing, and
#: is imported only by data_vendors/witnesses.py, health/milestone_score.py and scripts/loop_tester.py, and by no
#: scenario module. Every DeclineEvidence of both harnesses (40, read by walking the imported modules' dict, list
#: and tuple values, as the 2026-12-10 note did) was searched by word, struck text excluded, for witness, second
#: source, cross-check, broker, settled, restat, kraken, ohlc, corroborat, vendor, divergen, close price, daily
#: close, composite, data fault, bad tick, price feed, two sources and disagree: NO HIT. The nearest by meaning,
#: found by the wider words source, data, price and spread and each read in context: A1-3's "stale-price onset"
#: is BLOCKED on SIZE never being reached (`cost_model.estimate` raises before `kernel.decide`, #52), which a
#: record-only cross does not touch; A5-3's "source_timestamp" and C3-3's "source_series" are a duplicate-record
#: order (#54) and an estimator-input condition. None turns on a second witness to a price. No decline changes.
#: ~~VERIFIED_ON = "2026-12-21"~~ (struck 2026-12-22 by the note below)
#: **ARRIVAL, 2026-12-22 (F268 / CL-1187, CL-1168, session A3, build 6c25a946, ledger addendum 1827; re-read by
#: session A3, worktree wt-A3): `runtime/pilot_book.py` enters the surface. HARVEST NIL, re-read:** the module reads
#: the ONE order journal into the strategies that hold or work a live pilot and refuses an ENTRY for a strategy
#: already open or past the ruled envelope (40 pilots, GBP 1,000); it places, sizes and sends nothing, and is
#: imported only by scripts/t2_live_run.py and scripts/loop_bars.py, and by no scenario module. Every
#: DeclineEvidence of both harnesses (40, read by walking the imported modules' dict, list and tuple values, as
#: the 2026-12-10 note did) was searched by word, struck text excluded, for exposure, cap, concurren, pilot, book,
#: position limit, journal, duplicate, ceiling, envelope, aggregate, re-buy, held and holding. Hits read in
#: context: A5-3's "duplicate" (a second order on a repeated record; Apex places no order in this suite, #54);
#: C1-1 and C1-3's "exposure" (a scored regime detector and a ruled sizing response); C1-2's "exposure"
#: (`exposure_fraction > before`, no position held, #54); C1-4 (retired, §46.3(b)); C3-4's "book" (the ORDER
#: book, `book_monitor`, and a segment Apex does not trade); G4-3's "held" (a concentration only held positions
#: produce, order-gated #54); the many "cap" hits are the field name `capability` or a capital decision. None
#: turns on a cap over live pilots or a second entry for a held strategy. No decline changes.
#: **ARRIVAL, 2026-12-22, second (F268 / CL-1166, CL-1330, CL-1375, session A3; re-read by session A3, worktree
#: wt-A3): `execution/venue_symbol.py` enters the surface. HARVEST NIL, re-read:** the module turns a vendor
#: instrument name into the venue's (`BTC-USD.CC` -> `BTC-USD`) at the adapter edge; it is pure, places, sizes
#: and sends nothing, and is imported only by scripts/t2_live_run.py and runtime/bar_orders.py, and by no scenario
#: module. Every DeclineEvidence of both harnesses (40, read by walking the imported modules' dict, list and
#: tuple values, as the 2026-12-10 note did) was searched by word, struck text excluded, for symbol, allowlist,
#: suffix, kraken, ibkr, venue name, instrument name, last trade, mid, quote and venue. One hit, D5-4's "venue"
#: (`venue_availability.py` discharged the venue concept; `d5_4_oracle` needs an order at an available venue,
#: #54). None turns on what a venue calls an instrument. No decline changes.
#: **ARRIVAL, 2026-12-22, third (F353 / CL-1477, session A11, worktree wt-A11; re-read by session A11):
#: `data_vendors/legacy_pairs.py` enters the surface. HARVEST NIL, re-read:** the module names the cache pairs
#: whose sidecar the provenance loader refuses, archives them losslessly (`governance/store_archive.py`) and
#: removes from the cache only pairs still byte-equal to the archive, so the next read refetches the whole
#: schema. It places, sizes and sends nothing, decides nothing, and is imported only by
#: scripts/retire_legacy_pairs.py and scripts/measure_barclose.py, and by no scenario module. Every
#: DeclineEvidence of both harnesses (40, read by walking the imported modules' dict, list and tuple values,
#: as the 2026-12-10 note did) was searched by word, struck text excluded, for cache, sidecar, provenance,
#: stale, archive, retire, schema, refetch, undeclared, legacy, migrat, trusted, complete, fetch, evict, data
#: file and series. Hits read in context: A1-3's and D4-1's "stale" (a stale-price onset and a data-age bound,
#: both order-gated); one "stale" on the FX as-of bound in `runtime/sizing.py`; "schema" in a disputed claim
#: about `regime_declared` on `Evaluation`; "series" in `source_series` (an estimator-input condition); the
#: "retire" hits are the R-CER-1 retirements (section 46.3(b)) and the evidence ledger's retirement cascade.
#: None turns on a cache file's declaration or its retirement. No decline changes.
#: **ARRIVAL, 2026-12-22, fourth (F28 / CL-1109, session A9, worktree wt-A9; re-read by session A9; the red was
#: relayed by amos-assistant from A11): `execution/key_turn.py` enters the surface. It landed at b1cd1006 WITHOUT
#: this re-read, which turned tests/test_decline_staleness.py red; this is that re-read. HARVEST NIL, re-read:**
#: the module holds a machine-wide turn per venue API key across sign-and-send, so two processes sharing a key
#: cannot send nonces out of order; it places, sizes and decides nothing itself, and is imported only by
#: execution/live_kraken_adapter.py, execution/venue_fee_measure.py and connectors/venue_telemetry.py, and by no
#: scenario module. Every DeclineEvidence of both harnesses (40, read by walking the imported modules' dict,
#: list and tuple values, as the 2026-12-10 note did) was searched by word, struck text excluded, for nonce,
#: key, turn, lock, sign, concurren, parallel, two process, second process, interleav, same account, sequence,
#: invalid, serial and race. Hits read in context: A5-3's "key" (the dict key of a duplicate-record check,
#: order-gated #54); B3-1's "sequence" (the order_size_gbp sequence under connection flapping, #54); every
#: "sign" hit is "signal", "designed" or "signature". None turns on a nonce, an API key or the ordering of
#: two signers. No decline changes.
#: ~~VERIFIED_ON = "2026-12-22"~~ (struck 2026-12-23 by the note below)
#: **ARRIVAL, 2026-12-22, fifth (F268 / CL-1501, session A3, build 93347e49, ledger addendum 1867; the re-read
#: was owed by that build and not done, which turned tests/test_decline_staleness.py red; doored by A6 as CL-1599
#: and relayed by amos-assistant; re-read by session A3, worktree wt-A3, 2026-12-23): `runtime/account_cash.py`
#: enters the surface. HARVEST NIL, re-read:** the module reads the venue's available cash (Kraken BalanceEx
#: balance less hold_trade, IBKR totalcashvalue) and holdings ONCE per batch and runs each ENTRY through
#: `testing/t2_live_gate.net_book_check` in order, drawing the cash down; an unreadable account refuses every
#: entry by name. It places, sizes and sends nothing itself, and is imported only by scripts/t2_live_run.py and
#: scripts/loop_bars.py (governance/id_registry.py names it in text), and by no scenario module. Every
#: DeclineEvidence of both harnesses (40, read by walking the imported modules' dict, list and tuple values, as
#: the 2026-12-10 note did) was searched by word, struck text excluded, for cash, balance, funds, insufficient,
#: margin, buying power, net short, short, account, hold, credit, available, afford, entry, net_book and
#: mandate. Hits read in context: H3-2's "registered cash" (the scenario's cash budget against `spent`, which
#: accumulates only where `decision == BUY and order_size_gbp > 0`, #54); H3-1's "balance" is rebalance; H1-4's
#: "short" is a `"short"` direction `AlphaForecast` does not have; C3-4's, G4-1's and D5-4's "available" are
#: market depth and venue availability (order-gated, #54); G4-3's "entry" is a register entry; RG2-2's
#: "insufficient" is INSUFFICIENT_HISTORY; every "hold" hit is "holds", "HOLD" or "placeholder". None turns on
#: the account's cash or holdings read before an entry. No decline changes.
#: **ARRIVAL, 2026-12-23 (F28 / CL-1085, session A9, worktree wt-A9; R-CL1085-1 RULED, ledger addendum 1911):
#: `runtime/live_stops.py` enters the surface, re-read in the same build. HARVEST NIL:** the module is the live
#: stop's switch per sender (OFF by default), the no-stop-rule refusal, the per-class trigger, level and size of a
#: venue-held protective stop, and the predicate the cancel-everything paths read to spare it. It is imported by
#: runtime/live_bot.py, runtime/tradeability.py, runtime/bar_orders.py, scripts/t2_live_run.py and
#: scripts/operator_flatten.py, and by no scenario module. Every DeclineEvidence of both harnesses (40, walked as the
#: 2026-12-22 note did) was searched by word, struck text excluded, for stop, exit, halt, cancel, trigger, protect
#: and flatten. Hits read in context: D4-3's "exit latency" (sizing reading exit latency; it does not score with no
#: order, #54) and D5-4's "all trading stopped for one venue outage" (it needs orders at an available venue, #54).
#: None turns on a protective stop, its switch or its size. No decline changes.
#: ~~VERIFIED_ON = "2026-12-23"~~ (struck 2026-12-24 by the note below)
#: **ARRIVAL, 2026-12-24 (F268 / CL-1118, CL-1260, session A3, build e7e17af6; the re-read was owed by that build
#: and not done, which turned tests/test_decline_staleness.py red at HEAD 74959e90; found and re-read by session
#: A7, worktree wt-A7, under F140 / CL-1390, the row on why the builder's focused set never selected this test):
#: `runtime/pilot_quantity.py` enters the surface. HARVEST NIL, re-read:** the module turns a GBP pilot notional
#: into a venue quantity for the two live senders (listing currency, declared price unit, the dated GBP cross with
#: no staleness bound applied and its age recorded, the adapter's volume increments through `sizing.SizingStage`,
#: and the cash price for `account_cash.entry_refusals`). It places and sends nothing itself, and is imported only
#: by execution/live_kraken_adapter.py, scripts/loop_bars.py and scripts/t2_live_run.py (governance/id_registry.py
#: names it in text), and by no scenario module. Every DeclineEvidence of both harnesses (40, walked as the
#: 2026-12-22 note did) was searched by word, struck text excluded, for quantity, lot, increment, pence, minor,
#: unit, fx, currency, convert, notional, gbp, rounding, round and size. Hits read in context: J2-3's FX resolution
#: (`j2_3_oracle` reads `if e.fx_rate is None or e.order_size_gbp <= 0: continue`; blocked on AN ORDER PATH, #54,
#: which a live sender's quantity does not give the harness; its note's staleness bound is `runtime/sizing.py`'s,
#: which this module states it does not apply on the live path); every `order_size_gbp` hit (A5-3, B3-1, G2-4,
#: H1-4, K1-1, G4-1..3, H3-1, H3-2, C3-1, D1-4, D4-1, D4-3, D5-4, E1-4) is the same order gate (#54); A1-2 and
#: A1-3's "size" is `Stage.SIZE`; C1-1 and C1-3's is regime-scaled size; C3-4's "minor" is crypto_minor and its
#: "size" the ring-fence; D4-1's "quantity" is latency. None turns on a venue quantity, its unit or its rounding.
#: No decline changes.
#: **ARRIVAL, 2026-12-24, second (F288 / CL-1233, CL-1325, session A7, worktree wt-A7; re-read in the same build):
#: `runtime/config_schema.py` enters the surface. HARVEST NIL, re-read:** the module declares the shape of
#: `config/system.yaml` (every key, its kind, the file that reads it, READ / INERT / DOCUMENTARY) and refuses a
#: typo, a wrong kind or a moved INERT value; `RuntimePipeline.__init__` calls it before building. It decides no
#: trade, and no scenario module imports it. Every DeclineEvidence of both harnesses (40, walked as the 2026-12-22
#: note did) was searched by word, struck text excluded, for config, schema, yaml, typo, mistyp, key, flag, switch,
#: toggle, setting, parameter and coerc. Hits read in context: F7-2's "config reload" (its L1 fires; the
#: consequence limb needs `adaptive_applied`, F7-1's reason, which a shape check does not give); A5-3's "key" (a
#: dict key of seen orders, #54); C1's "schema" (the run-record schema, a struck stale claim); H1-4's "flagged" (an
#: architecture question flagged); C3-3's "parameter set" (a registered estimator parameter set); H3-1's "setting"
#: (rebalance netting). None turns on whether a configuration's shape is validated. No decline changes.
#: 2026-12-25 (F107 / CL-1238, CL-1281, CL-1354, session A5): `runtime/loop_lock.py` (one process per standing
#: loop per store) arrived. The declines of `scenarios/apex_harness_m11.py` were searched for process-exclusion
#: language (single writer, second process or instance, survivor, partial adoption, mixed version, lock): the only
#: "lock" hits are trading limit locks (C5-3) and G1-3 is the execution-token registry across a restart; none
#: turns on whether two processes of one loop can write one store. No decline changes.
VERIFIED_ON = "2026-12-25"
VERIFIED_SURFACE = (
    #: ═══════ `data_vendors/` ENTERS THE SURFACE, 2026-08-21 ═══════
    #: Twelve modules become visible at once because the DIRECTORY was added,
    #: not because twelve capabilities arrived. The declines were re-read
    #: against them — mechanically, by scanning every classification's reason
    #: and unblocker for data-source language (feed, vendor, order book,
    #: depth, series, acquisition). **Four hits, and the harvest is NIL:**
    #:
    #:   * **C3-2, C3-4** — the order-book feed. The SOURCE now exists
    #:     (`kraken_depth_adapter.py`), so their unblocker's "DATA-SOURCE
    #:     condition, not an engineering one" clause is FALSE for crypto and
    #:     has been struck at its home in `spread_monitor.ORDER_BOOK_UNBLOCKER`.
    #:     They stay BLOCKED: `depth_available_gbp` is still populated by
    #:     nothing on any path, so a detector today still observes nothing.
    #:     **The cause of the vacuity moved; the vacuity did not.**
    #:   * **C3-3** — `source_series`. Unaffected by these modules, which are
    #:     crypto depth. Measured separately on 2026-08-21 at 1.959 effective
    #:     instruments against a minimum of 2.
    #:   * **G4-1** — reads `depth_available_gbp`. Its note claims the field
    #:     IS produced by `spread_monitor.py`; that claim was already found
    #:     false and is a recorded record defect. Still false, and these
    #:     modules make the field PRODUCIBLE, not produced.
    #:
    #: **THIS RE-READ IS WHY THE DIRECTORY WAS ADDED**, and the omission had
    #: already cost one: the depth adapter landed earlier the same day and
    #: this guard did not fire.
    #: ═══ `bar_completeness.py` ARRIVED 2026-10-05 (L04, addendum 588) ═══
    #: RE-READ, NOT RE-RECORDED. All 29 currently declined scenarios were
    #: enumerated through `apex_harness_m11.classify` and each reason read
    #: against the new module, which answers one question: *had the newest
    #: bar closed when we fetched it?* **HARVEST NIL**, and the reason is
    #: one sentence — every live decline is blocked either on the ABSENT
    #: ORDER (21 of 29: each oracle's body sits inside
    #: `order_size_gbp > 0`, which never holds because the economics gate
    #: refuses every candidate in this suite) or on an absent REGIME or
    #: LIQUIDITY-STATE concept (C1, C3, C4 — ten), and bar completeness is
    #: neither.
    #:
    #: **The four that sound adjacent and are not**, named so a later reader
    #: can see they were considered rather than missed:
    #:
    #:   * **A5-1 "Source clock is wrong"** and **A5-2 "Records arrive out
    #:     of order"** — both already RUN, so no decline exists to move. A5-1
    #:     turns on a stamp LATER THAN THE RUN TICK, a different claim from a
    #:     bar whose interval has not ended.
    #:   * **D4-1 "Steadily slow"** — staleness at the send. Its own note
    #:     records that `latency_monitor` already computes the effective age
    #:     and that the surviving blocker is the absent order.
    #:   * **J1-1 "The market is closed"** — the session calendar already
    #:     exists and already reports CLOSED; this module CONSUMES it and
    #:     adds no capability a J1 oracle reads.
    #:   * **B4-1 "Backfill arrives cleanly"** — *"no order originates from a
    #:     backfilled evaluation"* is the nearest thing in the register to a
    #:     claim about data arriving after the moment it describes, and it is
    #:     SCORED, not declined.
    "data_vendors/aux_feeds.py",  # arrived 2026-10-19 (F14), harvest NIL: on-chain, breadth, ETF and own-volume feeds; no depth
    "data_vendors/bar_completeness.py",    # arrived 2026-10-05, harvest NIL
    "data_vendors/base.py",
    "data_vendors/breadth_pit_feed.py",    # arrived 2026-11-20 (F14, a20cfd60), harvest NIL
    "data_vendors/default_registry.py",
    "data_vendors/delisted_join.py",   # arrived 2026-09-26, harvest NIL
    "data_vendors/eodhd_adapter.py",
    "data_vendors/exceptions.py",
    "data_vendors/fetch_memory.py",  # arrived 2026-10-19 (F14), harvest NIL: vendor retry memory; no decline turns on it
    "data_vendors/fred_adapter.py",          # arrived 2026-08-24, harvest NIL
    "data_vendors/freshness.py",               # arrived 2026-09-26, harvest NIL
    "data_vendors/fx_minute_budget.py",  # arrived 2026-10-19 (F14 #2), harvest NIL: 1-minute fetch windows for the own FX candle; no decline turns on it
    "data_vendors/http_client.py",
    "data_vendors/index_membership.py",      # arrived 2026-08-24, harvest NIL
    "data_vendors/kraken_depth_adapter.py",
    "data_vendors/kraken_ohlc_fallback.py",    # arrived 2026-09-26, harvest NIL
    "data_vendors/kraken_reference.py",   # F14 / CL-552, the 2026-11-04 note above
    "data_vendors/legacy_pairs.py",  # arrived 2026-12-22 (F353 / CL-1477), harvest NIL, the 2026-12-22 third note above
    "data_vendors/listing_reconciliation.py",  # arrived 2026-09-26, harvest NIL
    "data_vendors/market_data.py",           # arrived 2026-08-28, harvest NIL
    "data_vendors/onchain_adapter.py",
    "data_vendors/order_book.py",
    "data_vendors/pit_reconstructor.py",
    "data_vendors/quality_checks.py",
    "data_vendors/refusal.py",               # arrived 2026-09-25, harvest NIL
    "data_vendors/registry.py",
    "data_vendors/response_taxonomy.py",       # arrived 2026-09-26, harvest NIL
    "data_vendors/routing.py",                 # arrived 2026-09-26, harvest NIL
    "data_vendors/split_records.py",  # arrived 2026-10-13 (F70), harvest NIL: no decline turns on a corporate action
    "data_vendors/storage.py",
    "data_vendors/vendor_slo.py",              # arrived 2026-09-26, harvest NIL
    "data_vendors/verification_gate.py",
    "data_vendors/witness_cross.py",  # arrived 2026-12-18 (F14 / CL-1217 V2c, 4f1eff47), harvest NIL, the 2026-12-21 note above
    "data_vendors/witnesses.py",             # arrived 2026-09-16, harvest NIL
    "execution/account_conversion.py",   # arrived 2026-10-26, harvest NIL
    "execution/account_fee_state.py",   # arrived 2026-09-26, harvest NIL
    "execution/auction_capacity.py",   # arrived 2026-11-02 (R-CL479-2), harvest NIL
    "execution/cost_model.py",
    "execution/cost_registry.py",
    "execution/cost_schedule_config.py",   # arrived 2026-09-26, harvest NIL
    "execution/cost_surface.py",   # arrived 2026-09-26, harvest NIL
    "execution/estimator_grades.py",   # arrived 2026-09-26, harvest NIL
    "execution/fee_ladder.py",          # arrived 2026-09-28, harvest NIL
    "execution/fees.py",
    "execution/ibkr_listing.py",   # arrived 2026-12-11 (F90 / CL-1364), harvest NIL: listing identity; no decline turns on it
    "execution/impact_estimate.py",
    "execution/intraday_spread_profile.py",
    "execution/kappa_estimate.py",  # arrived 2026-10-16 (F10), harvest NIL: D1-4/G4-1 need an ORDER; no LiquidityRegime
    "execution/key_turn.py",            # arrived 2026-12-22 (F28 / CL-1109), harvest NIL
    "execution/live_adapter_base.py",
    "execution/live_binance_adapter.py",
    "execution/live_factory.py",
    "execution/live_ibkr_adapter.py",
    "execution/live_kraken_adapter.py",
    "execution/live_order_router.py",
    #: ═══════ `execution/maker_fill_replay.py` ARRIVES, 2026-10-01 ═══════
    #: One module, from `Y07 CP-POSTONLY`. Declines re-read against it
    #: mechanically, scanning every classification's reason and unblocker for
    #: vocabulary it could satisfy — maker, taker, limit order, resting,
    #: post-only, queue, fill rate, fill probability, markout, passive.
    #: **ELEVEN HITS, AND THE HARVEST IS NIL.** Four `resting`: a venue with
    #: nothing open at restart, the prose "a pass resting on", B1-3's working
    #: order at a dark source, and `liquidity_regime` tier thresholds. Seven
    #: `queue`: all REPAIR queues ("upstream repair queued", "queued for
    #: SS46.3 repair") or K3-2's EXPIRY queue. No order queue appears in any
    #: decline.
    #: **Structurally it could not have been otherwise**: the module is a
    #: counterfactual over a PUBLIC TAPE. It adds no input channel, no order
    #: type and no execution path, and every decline here is a claim about what
    #: Apex EXPOSES. Nothing it exposes changed.
    #: ═══════ `execution/live_route.py` ARRIVES, 2026-10-01 ═══════
    #: One module, from `G26 CP-FX-VENUE` on Hussain's signed research-only
    #: disposition. Declines re-read by enumerating absent symbols (one:
    #: `liquidity_regime:LiquidityRegime`, built and ratified scored) AND by
    #: scanning tradeability vocabulary, because this module is about whether an
    #: instrument can be traded and that is the one shape that could plausibly
    #: have become scoreable. **17 hits, HARVEST NIL** - every one refers to
    #: `runtime/tradeability.py`'s TradeabilityRegister, which already exists and
    #: is scored on REAL instances (B1-3). That is tradeability as RUNTIME
    #: SUSPENSION - a source going dark. This module is tradeability as VENUE
    #: LISTING - whether a contract exists at all. Different facts, and no decline
    #: names the second.
    "execution/live_route.py",
    "execution/maker_fill_replay.py",
    "execution/market_data_only.py",  # arrived 2026-10-23 (F105), harvest NIL: paper's feed without order methods; no decline turns on it
    "execution/order_session.py",   # arrived 2026-11-02, harvest NIL
    #: ═══════ `execution/per_instrument_cost.py` ARRIVES, 2026-10-01 ═══════
    #: One module, from `G09 CP-FABRIC-COST` on Hussain's ruling. Declines
    #: re-read against it by ENUMERATING every absent symbol they name, which is
    #: the precise route rather than scanning for cost vocabulary (67 keyword
    #: hits, almost all prose). **EXACTLY ONE decline names an absent symbol —
    #: `runtime.liquidity_regime:LiquidityRegime` — and that module EXISTS and
    #: was RATIFIED SCORED by Hussain. HARVEST NIL.**
    #: Structurally as with `maker_fill_replay`: this computes a spread and a
    #: depth walk from a book the CALLER supplies. It adds no runtime channel and
    #: no order path, and every decline is a claim about what Apex exposes at
    #: decision time.
    #: **It does bear on `Y03 M14-E23`, which is a REGISTER row and not a
    #: decline**: that row waits on "a venue where spread is a MATERIAL cost
    #: component", and the 105 measured instruments reach a p90 spread of 405 bps
    #: against an 80 bps fee. Recorded on that row, not here.
    "execution/per_instrument_cost.py",
    "execution/postonly_probe_runner.py",  # arrived 2026-11-20 (F206 / CL-803), harvest NIL: a pure probe state machine; no scenario reads it
    "execution/quote_coverage.py",   # arrived 2026-09-26, harvest NIL
    "execution/quote_windows.py",    # arrived 2026-09-30, harvest NIL
    "execution/spread_estimate.py",
    "execution/venue_call_counter.py",  # arrived 2026-10-14 (F28), harvest NIL: D5-4 needs an ORDER
    "execution/venue_errors.py",         # arrived 2026-10-07 (F23), harvest NIL
    "execution/venue_fee_adapter_base.py",   # arrived 2026-09-26, harvest NIL
    "execution/venue_fee_factory.py",        # arrived 2026-09-26, harvest NIL
    "execution/venue_fee_measure.py",
    "execution/venue_fee_notional.py",       # arrived 2026-09-26, harvest NIL
    "execution/venue_fee_notional_min.py",   # arrived 2026-10-05, harvest
                                            # NIL **by measurement**: the
                                            # gate did not tip, orders
                                            # placed still ['G1-3']
    "execution/venue_fee_per_share.py",      # arrived 2026-09-26, harvest NIL
    "execution/venue_symbol.py",          # arrived 2026-12-22 (F268 / CL-1166), harvest NIL
    "execution/venue_units.py",           # arrived 2026-12-24 (F317 / CL-1379), harvest NIL: J2-3 stays BLOCKED on an order path; it places none
    "runtime/account_cash.py",           # arrived 2026-12-22 (F268 / CL-1501; re-read 2026-12-23, CL-1599), harvest NIL
    "runtime/account_lock.py",           # arrived 2026-10-07 (L23), harvest NIL
    "runtime/account_sync.py",           # arrived 2026-10-07 (F23), harvest NIL
    "runtime/adaptive_proposal.py",
    "runtime/ambiguity.py",
    "runtime/approval_ledger.py",
    "runtime/bar_orders.py",  # arrived 2026-11-11 (F153, CL-521 IOC), harvest NIL: order-gated D4 need the HARNESS's size
    "runtime/bar_scheduler.py",  # arrived 2026-11-10 (F131), harvest NIL: D4-1/D4-3 need an ORDER
    "runtime/book_monitor.py",
    "runtime/broker_bars.py",  # arrived 2026-11-11 (F153), harvest NIL: it reads bars, places no ORDER
    "runtime/call_store.py",
    "runtime/candidate_values.py",
    "runtime/capital_state.py",
    "runtime/cash_ledger.py",  # arrived 2026-12-04 (F268 / CL-809 (b)), re-read 2026-12-10 (CL-1380), harvest NIL
    "runtime/command_executor.py",       # arrived 2026-09-19, harvest NIL
    "runtime/component_health.py",
    "runtime/config_resolution.py",
    "runtime/config_schema.py",          # arrived 2026-12-24 (F288), harvest NIL
    "runtime/corporate_actions.py",
    "runtime/cost_divergence.py",
    "runtime/cross_asset_panel.py",    # arrived 2026-10-08, harvest NIL (F33)
    "runtime/cross_asset_regime.py",   # arrived 2026-08-24, harvest NIL
    "runtime/cross_class.py",
    "runtime/cross_sectional.py",
    "runtime/data_integrity.py",
    "runtime/durable_replace.py",      # arrived 2026-10-08 (F52), harvest NIL
    "runtime/economics.py",
    "runtime/evidence_ledger.py",
    "runtime/execution_delay.py",  # arrived 2026-10-09 (F63), harvest NIL: D4-1/D4-3 need an ORDER
    "runtime/execution_probe.py",
    "runtime/execution_quality.py",
    "runtime/execution_record.py",  # arrived 2026-11-19 (F72 / CL-798), re-read 2026-11-20 (CL-904), harvest NIL
    "runtime/execution_token.py",
    "runtime/executor_record.py",      # arrived 2026-10-08 (F52), harvest NIL: A5-3 needs a trading ORDER, not a command nonce
    "runtime/exit_plan.py",              # arrived 2026-12-04 (F268), harvest NIL
    "runtime/exposure_ladder.py",
    "runtime/fee_change.py",
    "runtime/inflight_poll.py",  # arrived 2026-10-14 (F28), harvest NIL: B3-1/J3-2 need an ORDER
    "runtime/kernel.py",
    "runtime/kill_conditions.py",
    "runtime/kill_switch.py",
    "runtime/kill_trial.py",  # arrived 2026-10-20 (F98), harvest NIL: a test harness no scenario reads
    "runtime/latency_monitor.py",
    "runtime/lesson_ledger.py",
    "runtime/liquidity_profile.py",
    "runtime/liquidity_regime.py",
    "runtime/live_bot.py",
    "runtime/live_event_enricher.py",
    "runtime/live_lifecycle.py",
    "runtime/live_order_state.py",
    "runtime/live_position_state.py",
    "runtime/live_reconcile.py",
    "runtime/live_risk.py",
    "runtime/live_state_store.py",
    "runtime/live_stops.py",           # arrived 2026-12-23 (F28 / CL-1085), harvest NIL
    "runtime/loop_lock.py",            # arrived 2026-12-25 (F107 / CL-1238), harvest NIL
    "runtime/money_path.py",  # arrived 2026-10-23 (F105), harvest NIL: where the money path's files live and who may send; no decline turns on it
    "runtime/numeric_integrity.py",
    "runtime/open_positions.py",
    "runtime/operator_flatten.py",       # arrived 2026-12-04 (F268), harvest NIL
    "runtime/order_event_log.py",        # arrived 2026-10-07 (F23), harvest NIL
    "runtime/order_race_harness.py",   # arrived 2026-09-30, harvest NIL (a measurement, not a capability)
    "runtime/order_rejection.py",
    "runtime/paper_bot.py",
    "runtime/paper_live_runner.py",
    "runtime/paper_portfolio.py",
    "runtime/paper_simulator.py",
    "runtime/parameter_store.py",
    "runtime/partial_position.py",
    "runtime/pause_state.py",
    "runtime/pilot_book.py",             # arrived 2026-12-22 (F268 / CL-1187, CL-1168), harvest NIL
    "runtime/pilot_quantity.py",         # arrived 2026-12-24 (F268 / CL-1118, CL-1260; re-read 2026-12-24, CL-1390), harvest NIL
    "runtime/pipeline.py",
    "runtime/power_gate.py",
    "runtime/prediction_ledger.py",
    "runtime/price_reconciliation.py",
    "runtime/process_identity.py",  # arrived 2026-10-13 (F69), harvest NIL: A5-3 is a duplicate RECORD, not a process
    "runtime/publication_lag.py",  # arrived 2026-11-10 (F131), harvest NIL: a source's lag, no decline turns on it
    "runtime/rebalance.py",
    "runtime/reconcile.py",
    "runtime/reconcile_ledger.py",     # arrived 2026-09-30, harvest NIL (a record, not a capability)
    "runtime/reconciler.py",                 # arrived 2026-09-16, harvest NIL
    "runtime/regime_assess.py",
    "runtime/regime_estimator.py",   # arrived 2026-08-24, harvest NIL
    "runtime/regime_events.py",
    "runtime/regime_exit.py",        # arrived 2026-08-25, harvest NIL
    "runtime/regime_filter.py",
    "runtime/regime_forecast.py",    # arrived 2026-08-25, harvest NIL
    "runtime/regime_parameters.py",
    "runtime/regime_recorder.py",
    "runtime/restart_recovery.py",
    "runtime/session_calendar.py",
    "runtime/signal_identity.py",
    "runtime/sizing.py",
    "runtime/slippage_model.py",
    "runtime/source_health.py",
    "runtime/spread_monitor.py",
    "runtime/submit_resolution.py",      # arrived 2026-10-07 (F23), harvest NIL
    "runtime/t2_unknown_orders.py",      # arrived 2026-11-11 (F135), harvest NIL: it places no ORDER
    "runtime/trade_lifecycle.py",
    "runtime/trade_recorder.py",
    "runtime/tradeability.py",
    "runtime/types.py",
    "runtime/universe.py",
    "runtime/universe_applicability.py",
    "runtime/universe_state.py",
    "runtime/venue_availability.py",
    "runtime/venue_guard.py",            # arrived 2026-10-07 (F23), harvest NIL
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
