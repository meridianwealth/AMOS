# R-CL798 — E2-4 cannot accrue: nothing carries a measured fill to it

F72-FILL-CAPTURE-UNSCHEDULED#4, row CL-798, session A12, worktree wt-A12,
2026-11-19. Researched at b4f12a5b, built on d1a92fb1.

## 1. Route (R4)

**The claim, with its file and quote.** `adaptive_apex/scenarios/apex_harness.py`
`e2_4` (:1257 at b4f12a5b): `LEGS = (("BUY", 7681.0, True), ("SELL", 7668.0, False))`
— the scenario builds its executions from a literal and reads no store, while the
ledger files E2-4 as accruing: *"E2-4 needs more fills"* (MILESTONE_LEDGER.md
~45690).

1. **Our cached data.** Measured on the live tree, 2026-11-19:
   `data/forward/fills_unattributed.jsonl` holds 11 fills, all `venue: kraken`,
   and **no row carries a bid, ask or quote** (fields: venue, fill_id, symbol,
   side, executed_at, quantity, price, notional, fee, fee_bps, captured_on,
   status). `data/live/` holds no `order_events.jsonl`. No
   `execution_quotes`-like store exists anywhere under `data/`: a grep for
   `quote_bid` or `"bid"` over `data/**/*.jsonl` finds only
   `data/health/ibkr_quote_spreads.jsonl` and `data/health/venue_fee_measurements.jsonl`,
   both quote SAMPLES taken at health-run times, never beside a fill.
2. **The failing thing's own docstring.** `e2_4` says the legs are §32's and the
   FAIL is *"a statement about the DATA"*; `runtime/execution_quality.py`
   KNOWN_GAPS: *"Nothing here CAPTURES a quote. The bid and ask are supplied with
   the execution by whoever placed it"*.
3. **Provenance and scope.** The literal's provenance is `STRATEGY_HISTORY.md`
   §32, scoped to ONE round trip.
4. **Who consumes.** `e2_4_oracle` (`scenarios/family_e.py`:284) and through it
   `scripts/m14_gate_score.py`'s per-scenario floor (E2-4 below 60%).
5. **The store of what happened.** See 1: the fill capture records what the
   venue filled and never the quote; the probe runner
   (`scripts/run_execution_probe.py`) prints `monitor.check(...)` and **writes
   nothing**.
6. **The ledger.** Addendum 36 (2026-08-07, ruled "go with B"): *"E2-4 still
   needs the three authorised probes"*. R-COV-10 (E2-4 BLOCKED) is registered as
   an id only; addendum ~10265: *"It does not rule on whether E2-4 qualifies as
   BLOCKED"*. No ruling re-opened here.

Step 5 answered: the claim SURVIVES and is wider than filed. Even if the builder
read the fill store, no fill on record carries a quote, and the one producer
that measures one (the probe) persists nothing.

## 2. Differential

- **(G1) the builder reads a literal** — the row as filed. Evidence: :1257.
- **(G2) no store holds an execution with its quote** — evidence: step 1's
  measurement; the probe runner has no write; `LiveOrder.quote_bid` lives in
  memory only (`runtime/live_order_state.py`:29; `live_bot.execution_quality`
  reads the in-memory book).
- **(G3) the fill capture should be joined to quotes after the fact** — e.g.
  match each captured Kraken fill to the nearest `venue_fee_measurements`
  Ticker sample. Separating evidence, measured on the live tree 2026-11-19:
  the 1,508 Ticker samples in `data/health/venue_fee_measurements.jsonl` begin
  2026-09-22, and every one of the 11 captured fills (executed 2026-05-31 to
  2026-09-03) lies **447 to 2,727 hours (19 to 114 days)** from its nearest
  sample, several on pairs (XLM-GBP, BTC-GBP, USDT-USD) the samples never
  quote. Holden & Jacobsen show a mistimed quote biases the very spread being
  measured; a join would manufacture `contemporaneous=False` measurements of
  unknown error. Rejected.

G1 alone would read an empty fill route and change nothing (R3: the narrowest
fix that turns the row green). G1 + G2 is the gap.

## 3. Gap

**Missing:** a durable record of executions WITH the quote each was judged
against, written by the producer that measures it, and read by E2-4.
**Today, in its absence:** a probe — the only route the 2026-08-07 ruling
authorised for E2-4 — measures each leg, prints it, and loses it; E2-4 reads two
literal legs forever; the gate's per-scenario floor cannot move.

**What the mechanism does that the check does not require:** it keeps every
probe execution (including the filled buy of a STRANDED probe) as evidence
independent of the scenario; it carries the quote's timing flag on every row;
it replays the record as it stood on a day (`as_of`), so a gate run can be
re-scored; it holds an unquoted execution as UNMEASURABLE rather than dropping
it; and it refuses a row that does not say who measured it.

## 4. Classification

Not money, not a venue order (the probe already exists and is Hussain's to run;
this only records what it measured), not the universe or compliance, not a
§51/§46.3 amendment (the oracle is untouched; the builder change is filed as
`HARNESS_CHANGE_OUTSIDE_REPAIR`, the route `scenario_changes.py` gives a builder
change that is not a repair, "recorded, not gated"), no append-only rewrite, no
external send, **no new number in a decision path**. Engineering's to build.

## 5. Pre-mortem

*Assume it failed in a month — why?*
- A probe ran and E2-4 did not move: the runner's write failed silently.
  Countered: the write is outside the stranded check's path and prints
  `*** NOT RECORDED` loudly; append validates every row before opening the file.
- E2-4 moved on a stale record row twice: countered by de-duplication on
  (venue, order_id, side), §32's legs included.
- The suite in the live tree went red after a probe because two tests pin
  E2-4's §32 shape (`tests/test_prediction_scoring.py`:366,
  `tests/test_scenario_results_apex.py`:98). True and stated: those become
  live-state once the store holds a row. The store is absent today, so they are
  code-true now; a probe is a venue order Hussain runs, so this cannot arrive
  unannounced. Carried as a LEFTOVER (declare them in
  `tests/live_state_tests.json` when the first row lands).
- E2-4 PASSES on price-improved real fills, which is not its stressor
  ("consistently worse"). The oracle scores *"a divergence from quoted is
  detected"* (`family_e.py`:281), so a detected improvement passes it. Not a
  defect by its own text; an observation for the sitting, not taken in the same
  act as a build (R3).

## 6. Sources (graded)

| Grade | Source | What it says, scoped |
|---|---|---|
| A | SEC Regulation NMS Rule 600, definition of average effective spread (17 CFR 242.600), eCFR | buys: double the difference between execution price and the NBBO midpoint; sells the other way; midpoint **at the time of order receipt**. Same convention as `execution_quality` (per execution, own mid). Regulatory definition, not empirical |
| A | Holden & Jacobsen, "Liquidity Measurement Problems in Fast, Competitive Markets", JF 69(4) 1747-1785 (2014) | the argues-the-other-way leg: spreads computed from mistimed or withdrawn quotes are distorted enough to change research inferences. Read via abstract and RePEc listing only; full text not re-read this session |
| B | SEC 2024 Rule 605 amendments (FR 2024-05556), via the Federal Register summary | receipt and execution time in millisecond increments — timing of the quote is part of the measurement. Regulator, sells nothing; graded B because only the summary was read |

Decided on the A rows: the quote must be stored WITH the execution and its
timing flagged; a post-hoc join to distant samples (G3) is what Holden &
Jacobsen warn against.

## 7. Reconciliation

- **Code** (what runs): a literal; a probe that prints; a fill store with no
  quotes.
- **Vault/ledger** (what was ruled): E2-4 accrues with probes (addendum 36);
  the probes are authorised (2026-08-07, three at GBP 100).
- **Research**: measure against the quote at receipt, carry its timing.
- **Why they disagree:** an UNBUILT INTENT — addendum 36 named the producer and
  nobody built the route from it to the scenario. Not a stale document, not an
  overturned assumption.

## 8. Own measurement

Measured on the live tree 2026-11-19 (step 1): 11 captured fills, 0 with a
quote; 0 execution-with-quote stores; 0 order-event journals. Derived from data
on this tree after the build: `e2_4()` with no record gives per-leg
-13.02 / +15.62 bp, mean 1.30, oracle FAIL class 3 "divergence too small" —
identical to the record before the change.

## 9. Simulation

No figure, threshold or policy moves, so no `mc_` script. The planted worlds are
the two tests: RED plant (three recorded probe executions, each +20 bp worse
than a 10 bp quote) — on d1a92fb1 E2-4 read 2 evaluations, not 5, and FAILED the
test; after the build 5 evaluations, the event fires, the oracle passes. GREEN
twin (no record) — E2-4 exactly as §32, before and after. It misses no scenario
the sources cover: a non-contemporaneous quote is carried as such (§32's sell);
an unquoted execution is held unmeasurable.

## 10. Break-test (step 14)

- reused holdout / hindsight labels / small N per cell / uncounted trials — not
  applicable: no strategy is judged; the record is evidence, not a trial.
- cost differences — none: no cost figure is touched; `cost_registry` and
  `cost_model` do not import the new module (`tests/test_live_override_forbidden.py`
  keeps that structural).
- a settled ruling it re-opens — none: R-COV-10 (BLOCKED) is left unruled as it
  stood; Option B of addendum 36 is untouched.
- an existing module it duplicates — `capability_inventory --check "fill
  capture"` names `connectors/fill_capture.py` (venue-stated fills, no quotes)
  and `execution_quality` (comparison only, "Nothing here CAPTURES a quote").
  Neither stores an execution with its quote; the new module reuses
  `Execution`/`Quote` and invents no second convention.

**Agreement:** the code, the ruling and the research agree that E2-4 should be
fed by probe fills measured against their own quotes; they disagree only in
that the code never carried the ruled route, which is the gap built. The one
open disagreement is the oracle passing on detected price improvement, which
is carried to the sitting, not resolved here.
