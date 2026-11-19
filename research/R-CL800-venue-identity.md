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
