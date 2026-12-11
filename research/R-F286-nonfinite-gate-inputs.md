# R-F286 — gates that cannot refuse a non-finite input

Session A7, worktree wt-A7, 2026-12-11. Cluster F286-NONFINITE-GATE-INPUTS, handed by
amos-assistant from batch B-2026-12-11 (Hussain "yes"). Rows: CL-1229, 1230, 1231, 1278,
1282, 1283, 1291, 1292, 1357, 1376. None of the ten rows carries a ruling ("Needs a
ruling: no" on every row), so nothing here is provisional. Base commit 1fbc6563.

## 1. Route (R4)

**The claim:** each gate's refusals are written as `<` or `>` comparisons, so NaN, which
compares False with everything, is admitted. The file and quote for each row:

| Row | File | Quote (base 1fbc6563) |
|---|---|---|
| CL-1229 | `adaptive_apex/runtime/economics.py` | `if float(alpha.confidence) < self.min_confidence:` / `if self.min_net_edge_bps < 0.0:` |
| CL-1229 (producer) | `adaptive_apex/alpha/empirical_bucket_forecast.py` | `confidence = max(0.0, min(1.0, prediction.hit_target_rate))` (NaN reads 1.0) |
| CL-1230 | `adaptive_apex/runtime/data_integrity.py` | `if z > self.outlier_sigma:` |
| CL-1282 | same | `if isinstance(ts, (int, float)): return float(ts)` |
| CL-1231 | `adaptive_apex/runtime/sizing.py` | `if self.venue_minimum < 0.0:` / `if stale is not None and stale > ...` / `market_event.get("fx_pair", "GBPUSD")` |
| CL-1376 | same | `venue_minimum=float(minimum if minimum is not None else 0.0)` |
| CL-1278 | `adaptive_apex/testing/t2_live_gate.py` | `if modelled_impact_bps > 0.10 * cost_dial_bps:` |
| CL-1291 | same | `if order_qty > 0 and order_qty * price > cash_available:` |
| CL-1283 | `adaptive_apex/stats/alignment.py` | `n = len(a)` ... `zip(a, b)` |
| CL-1292 | `adaptive_apex/series/series_clock.py` | `n = len(a)` ... `zip(a, b)`; `if r is not None` keeps NaN |
| CL-1357 | `live_kraken_adapter.py`, `live_ibkr_adapter.py`, `scripts/t2_live_run.py` | `if quantity <= 0:` / no quantity check / `if price <= 0:` |

**The step that answered: 2, the failing thing's own docstring.** In every case the
docstring promises the refusal the comparison cannot give: `_staleness_days` says *"an
unparseable date is not a fresh one, and defaulting it would pass a rate nobody could
check"*, and `size` then accepts that rate. `pearson` says *"None, never 0.0"* for an
unmeasurable pair. `increments_from_event` says None means *"no venue rules were
supplied", not "the venue has none"*. Clause (a) applies to each: the docstring and the
code disagree, and that disagreement is the finding. Steps 4 and 5 (consumer, store) set
the reach (section 6). No step explains a value away.

## 2. What exists

`tools/capability_inventory.py --check finite` lists 24 modules. None is a shared
finite-domain guard for gates. The one helper named `_finite` is
`prospecting/cost_coverage.py:514`, which is local to cost coverage. The sibling rule
`testing/capital_framework.economic` already fails closed on NaN, because its tests are
written `>=`. `series/bar_clock.py:311` and `series_clock.py:652` filter non-finite
bars with `math.isfinite`, which is the pattern adopted here. No module is duplicated.
Each guard is local to its gate, so one gate has one owner.

## 3. Differential

- **G1, the gap as logged.** The gates have no finite-domain check on their inputs or
  parameters. *Evidence for:* every plant reproduces on base (section 5).
- **G2, alternative: the producers are at fault, not the gates.** The fix would make
  every producer emit finite values. *Evidence against:* (i) the only registered forecast
  producer CONVERTS NaN into full confidence (`max(0.0, min(1.0, nan))` is 1.0), so a
  producer fix alone hides the fault instead of refusing it; (ii) the venue senders get
  prices from venue text (`float(ticker['c'][0])`), which no producer of ours controls;
  (iii) Saltzer & Schroeder's fail-safe default puts the refusal at the point of decision.
  The producer conversion is fixed too (NaN stays NaN), so the gate refuses by name.
- **G3, alternative for CL-1282: the gate needs a session calendar or wall clock.**
  *Rejected:* S8 forbids reading the clock in a decision path. The clock is threaded as
  `now`.

The gap is G1, plus the one producer conversion that G2 exposed.

## 4. Gap (R3), classification, pre-mortem

**Gap.** No gate on the RuntimePipeline path, the T2 live gate or the order boundary
checks that a number is finite before comparing it. Today a NaN forecast passes
economics, a NaN close passes integrity and then makes the gate raise for 200 bars, a
NaN venue minimum or FX rate passes sizing, a NaN impact, dial, cash or quantity passes
the T2 gates, and a NaN size reaches Kraken as `volume: 'nan'`.

**Classification (step 6).** Each change only REFUSES. None adds a number to a decision
path: every refusal is "not a finite number", and the future-stamp bound is `ts > now`
with zero tolerance, which is the definition of "later than the decision", not a tuned
figure. No order is placed, no money moves, the universe and compliance are untouched,
and nothing is amended or rewritten. The adapters and the router are order-path code, but
the change only refuses before a payload exists. It reaches the live path only when a
release is adopted, and adoption is Hussain's act. **Not parked.**

**Pre-mortem: "it failed within a month, why?"**
1. A legitimate caller passed a non-finite value as a sentinel, for example inf as "no
   cap". *Check:* the focused set (section 9) and a grep of each guarded parameter's
   callers. `pilot_size` and `net_book_check` have no callers.
2. A refusal changed the shape of `checks_run` or `checks_deferred` and broke an oracle.
   *Mitigation:* the integrity gate adds no entry to either tuple unless a clock is given.
3. `increments_from_event` now RAISES on a lot without a minimum, and a scenario event
   carried only `lot_size`. *Check:* family_j2 and family_hjk in the focused set.
4. A venue clock ahead of ours refused live ticks. *Mitigation:* nothing passes `now`
   today, and polled events are judged by origin age, not by the `ts > now` test. LIMIT,
   section 10.

## 5. Research, graded

| Grade | Source | What it says | Used for |
|---|---|---|---|
| A | IEEE 754-2019, *Standard for Floating-Point Arithmetic*, §5.11, doi:10.1109/IEEESTD.2019.8766229 (A (the standard))| NaN is *unordered* with every operand: `<`, `<=`, `>`, `>=` are all False and `!=` is True | The mechanism: a refusal written as a comparison cannot fire on NaN |
| A | Python Language Reference §6.10.1 and `math.isfinite` docs (docs.python.org/3/library/math.html) (A (language spec))| Python follows IEEE comparisons, and `min`/`max` return the first argument when the comparison is False | Why `max(0.0, min(1.0, nan))` is 1.0, and the guard used |
| A | Saltzer & Schroeder 1975, *The Protection of Information in Computer Systems*, Proc. IEEE 63(9), doi:10.1109/PROC.1975.9939 (A (peer-reviewed, the canonical design principles))| *Fail-safe defaults*: base access decisions on permission rather than exclusion, so the default case refuses | A gate should admit only what it can positively judge: `not (x is finite and x passes)` |
| B | Kahan 1997, *Lecture Notes on the Status of IEEE 754*, people.eecs.berkeley.edu/~wkahan/ieee754status/IEEE754.PDF (B (the standard's architect's own notes, self-published; sells nothing))| **ARGUES THE OTHER WAY:** NaN exists so that a computation can *continue* and the invalid result is decided later; trapping at every operation is the wrong default | Reconciled in section 6 |

Decided on A. B shapes the scope: arithmetic still propagates NaN, and only the DECISION
points refuse it. No C source is used.

## 6. Reconciliation

- **Code:** comparisons only, no finiteness anywhere on these paths. Two series modules
  already filter with `math.isfinite`.
- **Vault:** the rows, and dossier CASE FP11 ("validate at last order boundary") and E10
  ("missing minimum and unknown FX pair cannot default to zero or GBPUSD").
- **Research:** IEEE says the comparison cannot refuse. Saltzer & Schroeder say the
  decision must default to refusal. Kahan says NaN should propagate through arithmetic
  and be decided later.

**Where they disagree:** Kahan's "decide later" against the rows' "refuse here". This is
not a conflict. The gate IS the later decision point that Kahan's propagation defers to,
and a comparison is exactly the operation at which NaN's information is lost. So
arithmetic keeps propagating NaN (for example, `_unit` in the producer returns NaN rather
than clipping it), and each gate refuses it by name.

**Reach (steps 4 and 5).** The economics, integrity and sizing gates are built by
`RuntimePipeline`, which the live bot, paper bot, replay runner and scenario harness
import. None of the daemon loops does (CL-1229's census). `pilot_size` and
`net_book_check` have no callers (CL-1278, CL-1291). The two correlations sit on standing
loops: `series_clock` is reached through `loop_background`, and `alignment` through the
judge and the shortlist. The daily caches hold 0 non-finite values over 7.46M rows
(CL-1283's scan, not re-measured here), so the NaN arm there is latent. The Kraken and
IBKR adapters are the live order boundary.

## 7. Measured on this tree

Measured on this tree at base 1fbc6563: `tests/test_f286_nonfinite_gate_inputs.py`,
written before any fix, ran 59 collected, **45 failed, 14 passed** on base.
- The 45 failures are the row probes reproduced: every NaN or inf case named in the ten
  rows.
- The 14 passes are the twins, plus guards that already held and must stay: the
  `min_confidence` and haircut constructor checks, the Kraken cap refusing inf, and
  `net_book_check` refusing inf quantity.

One twin (`test_twin_cl1282_present_timestamp_with_clock_and_frozen_feed_unchanged`)
failed on base only because it uses the new `now` keyword.

Fixture note: the first series-clock fixture read UNMEASURED on base by accident, because
lag −1 formed 39 pairs and so fell under `N_MIN` = 40. The fixture was moved one day so
every lag forms 40 pairs. The plant then reproduced the row's MIXED-on-NaN verdict.

## 8. The build

- **economics:** finite checks on all four thresholds in `__init__`. In `evaluate`, a
  non-finite gross edge, round-trip cost or confidence gives `pass_trade` False with
  reason `NON_FINITE_INPUT`.
- **empirical_bucket_forecast:** `_unit` clips into [0, 1] and returns NaN for a
  non-finite value, so the gate refuses it.
- **data_integrity:**
  - A present required or price field that is a non-finite number is FIELD_MALFORMED.
    It is refused before any history is learned.
  - A NaN or inf `ts` is unreadable, and therefore FIELD_MALFORMED.
  - `evaluate(..., now=)` refuses `ts > now` as FUTURE_TIMESTAMP and does not advance
    the stream position.
- **sizing:**
  - `VenueIncrements` and `FxRate` refuse non-finite values, and `FxRate` refuses an
    empty pair.
  - `size` refuses a non-finite quantity (NON_FINITE_QUANTITY), an unreadable date
    (FX_RATE_UNDATED) and a rate dated after the decision (FX_RATE_FROM_THE_FUTURE).
  - `increments_from_event` raises on a lot without a minimum.
  - `fx_from_event` no longer defaults the pair.
- **t2_live_gate:** `_require_finite` runs on all inputs of `pilot_size` and
  `net_book_check`, including the current book position, and the book check refuses a
  non-positive price.
- **alignment.pearson and series_clock._pearson:** unequal lengths raise, and a
  non-finite value returns None (unmeasured). `read_period` then reads UNMEASURED.
- **Order boundary:** `LiveOrderRouter._quantity` refuses a non-finite or non-positive
  size for entry and exit, which covers T2 and the bar loop. The Kraken adapter refuses a
  non-finite size before the payload, and the IBKR adapter refuses one before anything is
  read or sent.

**What the mechanism does that the check does not require.**
- Every refusal is NAMED (`NON_FINITE_INPUT`, `FIELD_MALFORMED`, `FUTURE_TIMESTAMP`,
  `FX_RATE_UNDATED`, `FX_RATE_FROM_THE_FUTURE`, `NON_FINITE_QUANTITY`), not a bare False.
- A refused stamp leaves the stream position where it was, so one bad bar cannot freeze
  a symbol.
- The book check also refuses a non-finite EXISTING book position, which no row asked
  for.
- The producer conversion of NaN into full confidence is removed, which no row's probe
  measured.
- The order boundary is guarded twice, at the router and at the adapter.

## 9. Simulation, break-test, triangulation

**Simulation leg (planted run):** tests/test_f286_nonfinite_gate_inputs.py (no figure, threshold or policy moves; the plants are the leg)

**Simulation: not owed.** No figure, threshold or policy moves. Every refusal is the
domain of the existing comparison made explicit, and `ts > now` has no tolerance to
tune.

**Break-test, the seven items:**
1. Reused holdout: n/a, no data is read.
2. Hindsight labels: n/a.
3. Small N per cell: n/a. The plants are deterministic constructed cases, n = 1 each.
4. Uncounted trials: none.
5. Cost differences: none. No cost figure is touched, and the economics verdicts on
   finite inputs are pinned unchanged (640 passes and 639 fails at 160 bps).
6. A settled ruling re-opened: none. Open item #47's gate is extended, not changed, and
   `MAX_FX_RATE_AGE_DAYS` is untouched.
7. A module duplicated: none (section 2).

**One break found and fixed:** the first integrity build appended `finite_fields` to
`checks_run` and `future_timestamp:no_clock` to `checks_deferred` on EVERY event, which
changed the verdict record of every existing caller (pre-mortem item 2). Both were
removed. Only a call that passes `now` sees `future_timestamp` in `checks_run`.

**Agreement:** code, vault and research agree that the decision point must refuse what it
cannot compare. They disagree only on WHERE NaN is decided (Kahan: later). This build
puts that decision at the gates and leaves arithmetic propagating, which is Kahan's
"later". The own measurement agrees: all 45 base failures go green with the fix, and
every twin keeps its verdict.

## 10. Limits

- **No caller passes `now` yet.** The live and paper bots and the replay runner call
  `evaluate` without a clock, so a single future stamp on a REPLAYED (non-polled) feed is
  still accepted there. Polled live events are judged by origin age, and `_last_ts` does
  not decide their staleness. What is closed is the mechanism. Threading the bots' decision
  clock through `RuntimePipeline.process_market_event` is follow-up wiring, named in the
  addendum's LEFTOVERS.
- `increments_from_event` raising on a half rule set fails the bar loudly, consistent with
  `FxRate`'s construction refusal. No production event carries `lot_size` today (CL-1376's
  census).

### Break test F286-NONFINITE-GATE-INPUTS#1
- attack the check's own claim :: `tests/test_f286_nonfinite_gate_inputs.py` twins (`test_twin_cl1229_economics_finite_verdicts_unchanged` pins 640 passes and 639 fails at 160 bps; every twin keeps its base verdict), and the break found in section 9 (always-on `checks_run` / `checks_deferred` entries) was removed before landing
- include files I did not write :: `py -3.14 tools/suite_time.py focused --paths <the eleven paths> --run` over 49 files, 869 collected, 869 passed, including the loop and store-write census tests
- vary the world size :: NOT PERFORMED (deterministic constructed cases; no world or sample in this build)
- try the obvious fix and show it is wrong :: the producer-only fix (section 3, G2): `adaptive_apex/alpha/empirical_bucket_forecast.py` clipped NaN to confidence 1.0, so fixing producers alone hides the fault; `test_plant_cl1229_producer_does_not_turn_a_nan_hit_rate_into_full_confidence`
- run it where I did not write the tests :: `py -3.14 -m pytest tests/test_data_integrity_gate.py tests/test_j2_anti_vacuity_probe.py tests/test_evidence_sizing.py tests/test_replay_feature_integrity.py` 86 passed
- reproduce on the unchanged code first :: `tests/test_f286_nonfinite_gate_inputs.py` on 1fbc6563: 59 collected, 45 failed, 14 passed
- walk it on the AST, not on a string :: NOT PERFORMED (no check in this build reads source text)
