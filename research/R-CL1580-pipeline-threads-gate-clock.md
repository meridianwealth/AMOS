# R-CL1580 — the pipeline threads a decision clock into the integrity gate

Session A13, 2026-12-24, F345 / CL-1580 (eng). Carrier of settled CL-1282's leftover (F286, build 5fa948af,
addendum 1694). Built on 1b82b24cf.

## 1. Route (R4)

**The claim, with its file and quote.** Addendum 1694's LEFTOVERS: "no caller passes now to
DataIntegrityGate.evaluate yet ... Threading the clock through RuntimePipeline.process_market_event is wiring this
build did not do". `adaptive_apex/runtime/pipeline.py` at 1b82b24cf: `return self.data_integrity_gate.evaluate(market_event)`
(`observe`) and `integrity = self.data_integrity_gate.evaluate(market_event)` (`process_market_event`): neither
passes `now`, and `process_market_event(self, instrument, market_event)` takes no clock. Answered at step 2, the
gate's own docstring (`data_integrity.py`, `evaluate`): "Without `now` the gate holds no clock and cannot see a
future stamp". The defect claim survives: on the pipeline path a future stamp is admitted and becomes the stream
position (CL-1282's measurement: the next true bar reads STALENESS_DETECTED).

## 2. Check what exists

`tools/capability_inventory.py --check future_timestamp` and `--check "decision clock"`: no module. What exists:
the gate's `now=` (F286); `LiveBot(clock=)` and `LiveBot._now()` (F23, the bot's threaded clock, already passed by
`run_live_loop.py` as `clock=time.time`); `venue_guard.SKEW_TOLERANCE_S` (1.0 s, chosen a priori there), already
reused by `health/host_clock.py` as `TOLERANCE_S`. Nothing threads a clock into `RuntimePipeline`. No duplicate.

## 3. Measure on our stores

Measured on this tree 2026-12-24. Callers of `RuntimePipeline.process_market_event` outside tests: replay_runner,
paper_bot, live_bot, t1_strategy_tester, the scenario harnesses and two mc subclasses (all two-argument). Every
`LiveBot(...)` that passes a `clock=` in tests and harnesses also passes its own `pipeline=`
(test_cl1085_live_stops, test_cl538, test_f23, mc_f23, apex_harness_m11), so only `run_live_loop.py`'s production
bot gets the clocked default pipeline. The Kraken live adapter stamps `ts` as the origin on OUR clock
(`live_kraken_adapter.py`: "`ts` is the ORIGIN time ... the origin is the first poll"), so for Kraken
`ts <= now` always; a venue-stamped feed (IBKR) carries the venue's clock. Exposure today: the RuntimePipeline path
is dormant on the standing loops (CL-1282's consumer trace); live the moment it runs.

## 4. Differential

- **G1 (taken): the wiring is missing.** The gate can refuse; nothing hands it a clock.
- **G2: add `now=` to every call site and every pipeline stub.** Rejected as the mechanism: about fifteen
  `process_market_event(self, instrument, market_event)` stubs (tests, order_race_harness, apex_harness_m11) would
  raise TypeError the moment LiveBot passed `now=`. An injected `clock=` on the pipeline (the shape LiveBot already
  uses) reaches the gate without touching any stub. A keyword-only per-call `now=` was built first and DROPPED:
  the focused set's `tests/test_cl800_venue_identity.py::test_plant_the_check_is_wired_and_takes_no_switch` pins
  the call's parameters as exactly `["self", "instrument", "market_event"]` (CL-800's H2: no call parameter that
  could switch a check off). R3 forbids changing that check for this build, so the clock enters only at
  construction.
- **G3: the gate should read the wall clock itself.** Rejected: S8.

## 5. Gap (R3)

Missing: a path from the caller's clock to the integrity gate's `now`. Today, without it, a future-stamped bar on
the pipeline path is admitted, recorded as the stream position, and every later true bar of the symbol is refused
FROZEN. **What the mechanism does that the check does not require:** it carries the bot's clock to the gate by
default (no caller has to remember), bounds it by the estate's stated clock-agreement tolerance so a venue clock
slightly ahead of ours does not refuse every live bar, covers `observe` (the skipped-bar path) as well as decisions,
and leaves every clockless caller (replay, backtest, tester) byte-identical in behaviour.

## 6. Classification

Not money, not a venue order, not the universe or compliance, no §51/§46.3 amendment, no append-only rewrite, no
external send. **One number enters a decision path: the 1.0 s skew allowance.** It is not new: it is
`venue_guard.SKEW_TOLERANCE_S` reused for the meaning it was chosen for (how far our clock and the venue's may
disagree), as `host_clock` already does. Recorded as **PROVISIONAL R-CL1580-1** (self-resolved; recommendation:
keep the reuse) and routed to amos-assistant, not parked (a ruling never parks a build).

## 7. Pre-mortem

Assume this failed in a month. Why?
1. Every live bar refused FUTURE_TIMESTAMP because the venue's clock ran ahead. *Mitigation:* the 1.0 s allowance;
   Kraken stamps on our clock; beyond 1.0 s the ClockCheck already calls our clock unverified.
2. A harness with a fake small clock and 2026 event stamps refused everything. *Check:* every clocked LiveBot in
   tests passes its own pipeline (section 3); the focused set ran.
3. A positional two-argument caller broke. *Twin:* `test_twin_cl1580_positional_two_argument_call_still_works`.
4. A replay changed. *Twin:* `test_twin_cl1580_no_clock_keeps_the_gate_clockless`; no clock, no future check.

## 8. Research, graded

Research on record read first: `research/R-F286-nonfinite-gate-inputs.md` §5 (IEEE 754, Saltzer & Schroeder fail-safe
defaults) governs the refusal; this row adds only the clock bound.

| Grade | Source | What it says (read in full text this session) | Used for |
|---|---|---|---|
| A | Corbett et al. 2012, *Spanner: Google's Globally-Distributed Database*, OSDI 2012, §3 (peer-reviewed) | TrueTime: "TT.now() returns a TTinterval that is guaranteed to contain the absolute time"; "TT.before(t) true if t has definitely not arrived"; ε "varying from about 1 to 7 ms over each poll interval" with GPS and atomic masters | A "this stamp is in the future" judgement is made against now PLUS the clock's uncertainty, never the bare reading: the allowance |
| A | RFC 5905 (NTPv4), §1 (IETF standard) | "servers and clients are precise within a few tens of milliseconds with poll intervals up to 36 hours" | Scale of host-to-host disagreement under NTP: 1.0 s is generous |
| — | Kafka `message.timestamp.after.max.ms` (KIP-937) | NOT USED: the documentation page fetched was a redirect shell; not read | — |

**Argues the other way:** RFC 5905's tens of milliseconds, against Spanner's 1-7 ms, says 1.0 s is 15-1000x looser
than synchronized clocks need, so a stamp up to 1 s ahead is admitted. Reconciled in section 9. Decided on A.

## 9. Reconciliation

Code (what runs): the gate refuses against `now`, nothing passes it. Vault (what was ruled): CL-1282 FIXED with the
wiring named as a LIMIT, CL-1580 opened as its carrier. Research: bound the judgement by the clock's uncertainty.
They disagree only on the WIDTH: the literature's synchronized-clock ε is milliseconds; the estate's stated bound is
1.0 s. Why: the estate has no measured ε of its own and SKEW_TOLERANCE_S is the one bound it states (chosen a priori in
venue_guard: "half of Kraken's 2-second minimum deadline"). A stamp admitted up to 1 s early is harmless to the failure this row is about: on
5-second polls and daily bars the next true bar is later than it, so the stream is not frozen. Kept at 1.0 s; a
measured ε would be a numbered proposal with its basis.

## 10. Simulation leg

**Simulation leg (planted run):** tests/test_cl1580_pipeline_threads_gate_clock.py

No figure, threshold or policy moves on any path that runs today: the allowance reuses a stated constant, and
clockless callers are unchanged. No Monte Carlo is owed (FIX_DRILL step 13 applies "where a figure, threshold or
policy moves"); the deterministic plants carry the evidence. Scenario coverage: the research's case (a stamp inside
the uncertainty is not "definitely future") is `test_plant_cl1580_skew_allowance_is_the_venue_guard_tolerance`.

## 11. Break-test before adopting (addendum 411's seven items)

1. Reused holdout: none (no fit, no window).
2. Hindsight labels: none; the clock is the caller's at decision time.
3. Small N per cell: deterministic fixtures, no sample.
4. Uncounted trials: one design built; G2 rejected by reading, not by trying.
5. Cost differences: none; no cost path touched.
6. A settled ruling it re-opens: none; CL-1282's fix is extended as its LIMIT named, S8 kept.
7. An existing module it duplicates: none; it wires F286's `now=` and reuses `SKEW_TOLERANCE_S`.

## 12. Plants

`tests/test_cl1580_pipeline_threads_gate_clock.py`, 8 collected. On 1b82b24cf's bytes: 5 plants failed, 3 twins
passed (`research/cl1580/plants_on_head_1b82b24c.txt`). Built, with `tests/test_cl800_venue_identity.py`: 19
collected, 19 passed (`research/cl1580/built.txt`).

## 13. Agreement

**Agreement:** the leftover's own words, the gate's docstring and the code agree on one missing wire, and the
research agrees a future judgement needs an uncertainty allowance; they DISAGREE on its width (milliseconds in the
literature, 1.0 s stated here), kept at the estate's stated bound as PROVISIONAL R-CL1580-1.
