# R-CL1195 — the Phase-2 feature builders manufacture values for missing inputs (F11 / CL-1195; session A1, 2026-12-10)

Handed by amos-assistant on 2026-12-10 as a row of F11, A1's open hand: *"Refuse or mark the input missing
rather than inventing a value"*.

## Route (R4)

**The claim, with its file and quote.** `adaptive_apex/features/daily.py` `DailyFeatureBuilder.build`:
*"trend_strength = min(1.0, max(0.0, adx_14 / 50.0))"* (a NaN ADX gives 0.0, because `max(0.0, nan)` is 0.0) and
*"breadth_advance_pct = float(market_event.get("breadth_advance_pct_d", 0.5))"*. `adaptive_apex/features/h4.py`
`H4FeatureBuilder.build`: *"prev_high_available = bool("* (the string `'false'` reads as True) and
*"zscore = float(market_event.get("zscore_4h", 0.0))"*.

- Step 1, our own data: run on the pre-fix tree (61c9b852, exported with `git archive`), a NaN ADX builds
  trend_strength 0.0; absent breadth builds 0.5; `'false'` builds prev_high_available True and breakout_up True;
  an absent zscore, volume and volume SMA build 0.0, 0.0 and volume_confirmed False.
- Step 2, the docstring: h4 says *"Default 0.0 is a defensive fallback"*; daily says the 0.5 exists *"so existing
  strategies/fixtures that never set breadth_advance_pct_d are unaffected"*.
- Step 4, who consumes: `alpha/breadth_thrust_v1.py` appends `float(features.daily.breadth_advance_pct)` to its
  thrust history; `alpha/mean_reversion_v2.py` fires on `h4.zscore <= -threshold`; `alpha/trend_breakout_v1.py`
  reads `volume_confirmed`. **Answered at step 4:** the manufactured values reach the strategies' decisions.
- Step 6, the ledger: R-TB-2 (2026-08-14) rules *"fails clearly rather than receiving a manufactured number"*,
  applied to whole resolutions by `contracts/resolution.AbsentResolution`, not to fields.

## Differential

- **G1: fields are defaulted where R-TB-2 says absent.** For: R-TB-2 is applied at resolution level and the
  builders still default per field. Against: none.
- **G2: the inputs are always present in production, so the defaults are dead.** For: h4's comment *"in
  production the dict always carries zscore_4h"*. Against: the replay and harness enrichers
  (`replay/replay_feature_enricher.py`, `runtime/live_event_enricher.py`) and test fixtures build events without
  breadth, and S023 then reads 0.5 as data. The defaults are reached. G1 holds.

## Gap

**Missing:** a field-level form of R-TB-2, and a finite-domain check on the required inputs. **Today:** a missing or
non-finite input becomes a number indistinguishable from a measurement; S023's thrust window can be fed a fake
0.5 between real readings, and a malformed flag can declare a breakout.

**What the mechanism does that no check requires:** `contracts/resolution.AbsentField` refuses at the line that
USES the value, naming the field and the input. Strategies that never read the field are unaffected, so the
fix does not force every event to carry breadth. It is falsey for a consumer that checks first, it formats
plainly in a log line, and it refuses a numeric format.

## Classification

No money, order, universe or compliance change; no §51 or §46.3 amendment; no append-only rewrite; no external
send. **No new number enters a decision path.** It REMOVES three invented numbers. The one bound added, breadth
in [0, 1], is the definition of a share, not a choice. No standing loop reaches these builders today.

## Pre-mortem

Assume this failed in a month.
1. A replay that ran S023 without breadth now raises where it used to trade on 0.5. That is intended, and it
   says what to supply.
2. A consumer formats `zscore` with a spec in a log line and crashes: the refusal names the field.
3. A fixture that omitted volume now gets `volume_confirmed` absent: `trend_breakout_v1` raises on it, so the
   closure set names every such fixture.
4. The lockstep files (`research/historical_features.py`, `indicators/indicator_engine.py`) compute these fields
   from series and never read missing keys, so they do not drift.

## Research

| Grade | Source | Bears on |
|---|---|---|
| A | IEEE 754-2019, §5.11: comparisons involving NaN are unordered, so `max(0.0, nan)` returns its first operand and every `<`/`>` against NaN is False | why NaN ADX became 0.0 |
| A | Python documentation, *Truth Value Testing*: any non-empty string is true, so `bool("false")` is True | the flag fault |
| B | the estate's own ruled R-TB-2 (2026-08-14) and `features/execution.py`'s `ExecutionFeatureInvalid` (open item #39): no default, no silent zero | the mechanism chosen; argues AGAINST a default that keeps old fixtures quiet |

## Reconciliation

The code defaulted three fields; the vault rules (R-TB-2) that absence fails clearly; the research names why NaN
and string flags pass silently. The disagreement was an unbuilt intent: R-TB-2 was built for resolutions
(`AbsentResolution`) and not for fields. The build extends it one level down, in the same module.

## Measured on this tree

Derived from data, 2026-12-10, on the pre-fix export 61c9b852: NaN ADX gives trend_strength 0.0; absent breadth
gives 0.5; `'false'` gives prev_high_available True and breakout_up True; absent zscore and volume give 0.0 and
volume_confirmed False. With the fix, each is refused or absent (`tests/test_cl1195_feature_inputs.py`).

## Simulation

**Simulation leg (planted run):** tests/test_cl1195_feature_inputs.py

No figure, threshold or policy moves; the planted run is the leg. Four RED plants (each fault) and two GREEN
twins (a well-formed event builds exactly as before).

**Agreement:** the three legs agree. The code, the ruling and the measurement all say these fields carried
invented values, and the fix makes each one absent or refused. They disagree only on the old breadth test's
intent: `test_breadth_advance_pct_defaults_neutral_when_absent` asserted the 0.5. Its stated purpose (an event
without breadth still builds) is kept, and its assertion is struck and replaced in place, by function identity.
