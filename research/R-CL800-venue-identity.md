# R-CL800: the instrument's venue and the market event's venue are never compared (F205-VENUE-IDENTITY, CL-800)

Session A4, worktree wt-A4, 2026-11-19. RESEARCH ONLY in this context window. The build claim was REFUSED by
CL-692 (one cluster per context window; A4 built F131 in this one), so the build waits for a clear. Read at
the live head of about 16:10Z.

## Route (R4)

**The claim, with its file and quote.** CL-800 (vault `05-build/open-items.md`): *"Cost is priced on the market
event's venue while eligibility is judged on the instrument spec's venue, and nothing refuses when the two
disagree."* The register row H2 (`CP-VENUE-IDENTITY`) carries it, and its definition of done is already
written: *"a disagreement between the instrument's venue and the event's venue is REFUSED at the boundary
rather than resolved to either, because a cost taken from the wrong venue is worse than no cost; the refusal
names both venues; and the check is WIRED, not injectable"*.

* Step 2, the owner's code. `adaptive_apex/runtime/pipeline.py` `process_market_event(instrument,
  market_event)` sets `venue = market_event.get("venue")` on its second line and never reads
  `instrument.venue`. `compliance/sharia.py` `evaluate` resolves eligibility on `instrument.venue`.
  `InstrumentSpec` (`compliance/universe.py`) has no `__post_init__`.
* Step 4, the consumers. **The row understates the reach.** The EVENT's venue feeds more than cost. It feeds
  the session calendar (`session_calendar.state_for(venue, ...)`, stage SESSION), the halt register (stage
  TRADEABILITY), the venue-rules lookup (:1315), cost (:1836) and every PipelineResult's `venue`. The SPEC's
  venue feeds only compliance. The stage order is CONFIG, COMPONENTS, PAUSED, SOURCE_VALUES, AMBIGUITY, SOURCE,
  SESSION, TRADEABILITY, INGEST, GOVERNANCE, COMPLIANCE, SIGNAL, then cost and COMPLETE.

**The claim SURVIVES at step 4.** The two values are never compared.

## Own measurement (measured on this tree)

I recorded every `process_market_event` call in the tests that reach it: 52 test files, a scratchpad pytest
plugin, no repo change. **4,472 calls: 4,469 pair identical venues (4,469 kraken/kraken or ibkr/ibkr), 3 do
not.** All 3 are deliberate fixtures:

* `test_cost_registry_conformance.py::test_t5_the_raise_propagates_out_of_the_pipeline_uncaught`: spec kraken,
  event coinbase, expecting `SessionCalendarMisuse`.
* `test_authority_model.py::test_governance_preempts_a_compliance_path_that_would_otherwise_raise`: spec
  coinbase, event kraken, expecting `EligibilityAbsent` and then a GOVERNANCE stop. It appears twice.

Production callers, read: `live_bot` and `paper_bot` take the event venue from the adapter literal.
`replay_runner` hard-codes the spec as `venue="kraken"` beside the event's own `event.venue`.
`run_strategy_tester` builds both from `args.venue`. `s023_backtest` uses ibkr on both. **One latent
mismatch:** `strategy_testing/t1_strategy_tester.py`'s DEFAULT spec is `venue="replay"`, while its replay
events carry the adapter's venue (default kraken). Every production constructor passes its own instrument,
so the default is unexercised today. Spelling: the specs and events in code are lowercase ids, except a
`"KRX"`/`"krx"` pair, so a case-folding comparison would hide a real key difference downstream (the cost and
eligibility registries key on the exact string).

## Differential

* **G-a (taken): no comparison anywhere.** The refusal belongs before the first stage that READS the event's
  venue (SESSION), because the session calendar, the halt register and cost all read the event's venue on the
  path. Placed only before cost (the row's literal locus), it would leave the session gate and the halt
  register reading a venue that compliance never judged.
* **G-b: the venue is right and only cost is wrong.** Refuted: cost is one of four event-venue readers.
* **G-c: SYMBOL has the same split.** The pipeline uses `market_event["symbol"]` while compliance uses
  `instrument.symbol`, and they are never compared either. This is the same mechanism and owes its own row
  (to log at the build, through the door).

## Gap (R3)

**Missing:** an identity check between `InstrumentSpec.venue` and `market_event["venue"]` at the pipeline's
boundary. **Today:** compliance judges one venue while session, halt and cost read another. It is equal only
by coincidence, and it holds for every production caller measured.

## Classification

Engineering (register: *"eng | no"*). It adds no number, money, order, universe or compliance VALUE. It
refuses a decision whose inputs disagree. The H2 row already gives the definition of done.

## Planned build (for the session after the clear)

1. `pipeline.process_market_event`: right after COMPONENTS (so CONFIG and COMPONENTS halts still record
   first), compare by EXACT string. A disagreement, or either side absent or empty, returns SKIPPED at a new
   stage `VENUE_IDENTITY`, NO_TRADE, reason `VENUE_IDENTITY:spec=<a>:event=<b>`. Not injectable: no flag.
2. **Fixture conflicts, stated now so that no one reads them as a check changed to fit the build:** the two
   tests above use a mismatched pair only to REACH their raise. Under the build, T5's tail gets a matching
   coinbase pair (the same `SessionCalendarMisuse` property), and the authority test needs an unlisted SYMBOL
   at kraken on both sides (the same `EligibilityAbsent` and GOVERNANCE properties). Each property asserted
   is unchanged; the edits are by function identity, with collected and passed recorded before and after (S2).
3. Plants: a mismatched pair refused at VENUE_IDENTITY, naming both; a missing event venue refused; a case-only
   difference refused. GREEN twin: a matching pair reaches the same stages as before.
4. Simulation leg, owed at the build: `scripts/mc_cl800_venue_identity.py`, over random (spec, event) worlds
   drawn from the venue strings the code holds. Every disagreement must refuse at VENUE_IDENTITY, and every
   agreement must reach the stage it reached before. Plants: the guard placed before cost only (session
   reads an unjudged venue) and case-folding (`KRX`/`krx` passes).
5. Log G-c (symbol identity) through the door.

## Pre-mortem

Assume it failed in a month. (1) A caller builds its spec from config and its events from an adapter whose
literal changed (for example `"kraken"` to `"Kraken"`). Every decision then refuses: loud, and visible as
`VENUE_IDENTITY` in the decision record, which is the intent. (2) T1's default `"replay"` spec gets used and
every T1 decision refuses. Measured unexercised; the build should give the default the adapter's venue, not
a literal.

## Research, graded

| Grade | Source | Finding used |
|---|---|---|
| A | Codd, "A Relational Model of Data for Large Shared Data Banks", CACM 1970 | one fact held in two independently set places is an update anomaly; the cure is one source, or a check that the copies agree |
| A | Meyer, "Applying Design by Contract", IEEE Computer 1992 | a precondition is checked where the call enters and refused there, not repaired inside |
| B | Postel, RFC 1122 §1.2.2, the robustness principle (IETF; its interest is interoperability of deployed stacks), **arguing the other way** | *"be liberal in what you accept"*: resolve the disagreement instead of refusing |
| B | Allman, "The Robustness Principle Reconsidered", ACM Queue 2011 (practitioner essay, nothing sold) | liberal acceptance hides faults and is exploitable; it supports the refusal |

## Reconciliation

The code (no comparison), the vault (H2's definition of done: refuse, name both, wired) and the research
(Codd and Meyer, against Postel as answered by Allman) agree. The one thing the vault did not have is the
reach: H2 names cost, but the event's venue also drives session and halt. **Cause: a stale document.** The
row predates the session calendar (family J1, 2026-08-06), so it named the one consumer it knew of.

**Agreement:** the three legs agree on refusing at the boundary. The measurement shows the refusal moves no
production decision today (every production pair agrees). The counter-source (Postel) would resolve rather
than refuse; it is answered by Allman and by H2's own ground, that a cost taken from the wrong venue is worse
than no cost. The simulation leg is planned and not yet run: no leg below has been measured by simulation.

## The build, 2026-11-20 (session A4, after the clear)

*Dated note, 2026-11-20: the sections above were written on 2026-11-19 before any build. This section is
what was built and measured the day after. Nothing above is changed.*

**Built.** `RuntimePipeline._venue_identity_halt(instrument, venue)` returns the refusal reason, or None when
both venues are the same non-empty string. `process_market_event` calls it right after COMPONENTS and returns
SKIPPED at stage `VENUE_IDENTITY`, NO_TRADE, reason `VENUE_IDENTITY:spec=<a>:event=<b>`. It is one static
method so that the simulation's plants run the shipped path and change only that method. No constructor
parameter, flag or collaborator reaches it. `t1_strategy_tester.StrategyTester`'s default instrument takes the
adapter's `venue`, and keeps `"replay"` only for an adapter that states none.

**What the mechanism does that the check does not require (R3).** CL-800 names cost. The guard also stops the
session calendar, the halt register and the venue rules from reading a venue compliance never judged; it
refuses an absent or empty venue on either side, including the case where both are absent and compare equal;
and it refuses a case-only difference.

**The two fixtures, as stated on 2026-11-19.** `test_t5_the_raise_propagates_out_of_the_pipeline_uncaught`
now pairs a coinbase instrument with its coinbase event and still asserts `SessionCalendarMisuse`.
`test_governance_preempts_a_compliance_path_that_would_otherwise_raise` now uses an unlisted symbol at kraken
on both sides and still asserts `EligibilityAbsent`, then the GOVERNANCE stop. Both edits are inside the one
function, struck text left in place. The two files with the new plants: 92 collected before and after; with
the guard and the old fixtures 2 failed (these two) and 90 passed; after the fixture edits 92 passed.

**Plants.** `tests/test_cl800_venue_identity.py`, 11 nodes. On the tree before the guard: 9 RED, and the 2
twins GREEN. After: 11 passed.

## Simulation leg

`scripts/mc_cl800_venue_identity.py`, 400 worlds a run, each run through the shipped pipeline and, when the
pair agrees, through a twin whose guard never fires. Measured on this tree, 2026-11-20:

| Seed | Agreeing worlds | Disagreeing worlds | I1 breaks | I2 breaks | Verdict |
|---|---|---|---|---|---|
| 800 (fixed, chosen a priori: the row's number) | 209 | 191 | 0 | 0 | GREEN |
| 4472 (fixed, chosen a priori: the call count measured above) | 197 | 203 | 0 | 0 | GREEN |
| 20261120 (fresh, the run day) | 192 | 208 | 0 | 0 | GREEN |

* I1: every disagreeing world is SKIPPED at VENUE_IDENTITY with the exact reason and nothing judged or
  priced, and none raises.
* I2: every agreeing world ends where the guardless twin ends: same stage, status, action and reasons, or
  the same exception. The agreeing worlds reached six distinct ends on each seed (COMPLETE, SESSION, and
  raises from the session calendar, eligibility and the cost registry), so the comparison is not vacuous.
* I3: every disagreement kind was drawn on every seed.

Plants, each RED on both fixed seeds: `--plant-none` (191 and 203 I1 breaks, every disagreeing world),
`--plant-casefold` (27 and 32, the case-only worlds), `--plant-cost-only` (191 and 203: a refusal that
arrives after the session gate and compliance have already run, or an exception before it arrives).
400 worlds a run is chosen a priori: each kind is drawn at least 24 times on every seed.

**Scenarios the research covers, against the gate.** Codd's two copies set independently: the
unequal-registered and absent-side kinds. Meyer's check at entry and not inside: `--plant-cost-only`.
Postel's liberal acceptance: `--plant-casefold`. None is missed.

**Limit.** The worlds vary the venue pair, two instruments, six decision moments and three screening dates.
They do not vary governance position, pause or component health, which sit beside the guard and read no
venue.

## Break-test before adopting

* Reused holdout, hindsight labels, small N per cell, uncounted trials: not applicable; nothing is fitted or
  selected, and no figure enters a decision path.
* Cost differences: none. An agreeing pair is priced as before (I2); a disagreeing pair is not priced.
* A settled ruling it re-opens: none found. H2's definition of done is the ruling built.
* An existing module it duplicates: `tools/capability_inventory.py --check` for "venue identity" and
  "venue_identity" returns only this build's own gate.
* What broke: placing the guard ahead of COMPONENTS would let a venue refusal mask a halt that says the
  system may not decide at all, so it sits after it. A pause (PAUSED) is recorded after the guard; a paused
  book handed a disagreeing pair records VENUE_IDENTITY and not the pause. Both are refusals with NO_TRADE, and
  the pause state is still on the ledger that owns it. Recorded as a limit.

**Agreement:** *(dated 2026-11-20, replacing nothing above)* the code now refuses at the boundary, the vault
row H2 asks for exactly that, the research supports it, and the simulation leg now measured agrees on all three
seeds. Where the legs differ: the measurement found no production pair that disagrees, so the guard moves no
decision today, and the simulation shows what it would do on pairs the stores do not hold. Still open and not
built here: symbol identity (G-c), which owes its own row.

## CL-927 and CL-929: the symbol half, and the replay entry point (2026-11-20, session A4)

*Dated note, 2026-11-20: both rows were logged through the door during the CL-800 build and joined to F205.
The graded sources, the classification and the reconciliation above apply unchanged: it is the same split on
the other half of the identity.*

### Route (R4)

**CL-927, the claim with its file and quote.** `adaptive_apex/runtime/pipeline.py` `process_market_event`:
`symbol = market_event.get("symbol")` feeds `source_health.state_of(symbol)`, `halt_register.is_halted(symbol)`,
`increments_from_event(market_event, instrument=symbol, venue=venue)`, the candidate values and every result's
`symbol`; `cost_model.estimate(instrument_id=instrument.symbol, ...)`, `fee_change_watch.assess(
instrument_id=instrument.symbol, ...)` and `compliance/sharia.py`'s `asset_id=instrument.symbol` read the
SPEC's. Step 4 (the consumers) answered: two readers each, no comparison. The claim survives.

**CL-929, the claim with its file and quote.** `adaptive_apex/run_replay.py`: `CSVReplayAdapter(
csv_path=args.csv, symbol="BTC-USD", venue="replay")`, then `ReplayRunner(replay_adapter=adapter)`, whose
default instrument was `venue="kraken"`. Step 2, the adapter's own docstring: the venue *"defaulted to
'replay' — not a venue"*; the default moved and this caller still passed it by name. **Correction of this
note:** the Own-measurement section above says of production callers that `replay_runner` *"hard-codes the
spec as venue=kraken beside the event's own"* and counts one latent mismatch (T1). That missed this caller,
which was a second one and not latent: it is the step-4 read (who consumes the value) done on the runner and
not on the script that constructs it.

### Differential

* **CL-927. G-a (taken):** no comparison. **G-b:** the symbol is equal by construction of the event, so no
  check is needed. Refuted by the code: the instrument and the event are two arguments set by the caller, and
  the two replay defaults pair a literal BTC-USD with whatever the adapter carries.
* **CL-929. G-a (taken):** the caller passes a venue that is not one. **G-b:** the session calendar should
  register "replay". Refuted by the adapter's docstring, which retired the word as a venue, and by the cost
  registry, which holds no schedule for it.

### Gap (R3)

**CL-927.** Missing: an identity check between `InstrumentSpec.symbol` and `market_event["symbol"]`. Today a
spec for one instrument beside an event for another is judged and priced as the first and halted, sized and
recorded as the second. **CL-929.** Missing: an entry point whose adapter and instrument agree. Today
`run_replay` decides no bar.

### Own measurement (measured on this tree)

A recording wrapper over the 50 test files that reach `process_market_event`: **4,377 calls, 4,377 with
identical symbols, 0 disagreeing.** No fixture change is owed. For CL-929: a kraken BTC-USD instrument beside
an event at venue "replay", through a pipeline whose venue guard never fires, raises `SessionCalendarMisuse`;
through the pipeline as CL-800 left it, it is SKIPPED at VENUE_IDENTITY.

### Pre-mortem

Assume it failed in a month. (1) A caller normalises symbols on one side only (`BTC-USD` against `BTC/USD` or
`BTC-USD.CC`): every decision refuses, visibly, at SYMBOL_IDENTITY. The live and paper bots take both from one
adapter literal, read. (2) A replay of another instrument under the default BTC-USD spec is refused on every
bar. That is the intent: before, it was priced and screened as BTC-USD.

### Built

`RuntimePipeline._symbol_identity_halt`, asked right after the venue guard, at its own stage `SYMBOL_IDENTITY`,
reason `SYMBOL_IDENTITY:spec=<a>:event=<b>`; exact string; absent or empty on either side refuses. The venue is
asked first and the order is fixed, so a pair wrong on both halves always records the same reason.
`ReplayRunner`'s default instrument takes the adapter's venue (as T1's does since CL-800) and keeps BTC-USD as
its symbol on purpose. `run_replay.py` no longer names a symbol or a venue: the sidecar declares the
instrument.

**What the mechanism does that the check does not require (R3).** It refuses the absent and the both-empty
pairs and a case-only difference, and it gives the symbol its own stage so the record says which half
disagreed.

**Limit, stated.** `run_replay` now hands the pipeline an agreeing pair and passes the identity stages, the
session gate and compliance. A one-series replay then ends in `ResolutionAbsent` from
`adaptive_apex/contracts/resolution.py`, because the default alpha asks for a resolution a single series does
not carry. That refusal is deliberate (*"No default and no nearest match"*) and belongs to another owner. This
build does not claim the entry point produces decisions, only that identity no longer stops it.

### Plants

`tests/test_cl927_symbol_identity.py`, 12 nodes. On the tree at 5609de93, before the symbol guard: 9 RED and 3
GREEN (the twins, and the both-halves case, which CL-800's guard already answers). After: 12 passed.

### Simulation leg

`scripts/mc_cl927_symbol_identity.py`, built on the venue gate's worlds (one owner), 400 worlds a run, the
venue pair always agreeing and the symbol pair drawn. Measured on this tree, 2026-11-20:

| Seed | Agreeing worlds | Disagreeing worlds | I1 breaks | I2 breaks | Verdict |
|---|---|---|---|---|---|
| 927 (fixed, chosen a priori: the row's number) | 224 | 176 | 0 | 0 | GREEN |
| 4377 (fixed, chosen a priori: the call count measured above) | 208 | 192 | 0 | 0 | GREEN |
| 20261120 (fresh, the run day) | 202 | 198 | 0 | 0 | GREEN |

Plants, RED on both fixed seeds: `--plant-none` (176 and 192 I1 breaks), `--plant-casefold` (33 and 29),
`--plant-cost-only` (176 and 192). The agreeing worlds reached four or five distinct ends on each seed.
`scripts/mc_cl800_venue_identity.py` re-run after this build: GREEN.

### Break-test before adopting

Reused holdout, hindsight labels, small N per cell, uncounted trials, cost differences: as for CL-800, not
applicable or none. A settled ruling it re-opens: none found. An existing module it duplicates: none; the
gate reuses the venue gate's worlds and adds no second world builder. What broke: the first version of the
entry-point plant asserted that `run_replay` completes, and it does not, for the reason stated under Limit.
The plant was narrowed to what this build owns before the build was called done, and the limit is written
down.

**Agreement:** *(dated 2026-11-20, for CL-927 and CL-929)* code, vault rows and research agree on refusing at
the boundary, and the simulation agrees on all three seeds. Where the legs differ: the measurement found no
suite call that disagrees on the symbol, so the guard moves no decision today; and the read of production
callers in the CL-800 section was wrong about `run_replay`, corrected above.
