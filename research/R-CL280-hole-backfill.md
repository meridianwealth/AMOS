# R-CL280 — closing an IBKR fill-capture HOLE with the venue's own statement (F80: CL-280, CL-712)

Session A9, worktree wt-A9, 2026-11-13. Base 92163588. Cluster F80-CAPTURE-HOLE-BACKFILL.

## Route (R4)

**Claim CL-280:** *"once the fill capture's OK runs for IBKR are further apart than its 7-day lookback ... the book reads UNMEASURED naming the hole on every later day, and no act in the estate can close it"* (vault `05-build/open-items.md`, row CL-280). Answered at **step 2**, the failing thing's own docstring: `adaptive_apex/connectors/fill_capture.py` says of a hole *"no later capture can recover them"*, and `testing/venue_book.py`'s refusal says *"no later run can recover (R-F72-3)"*. Step 5, the live store, measured it below: two holes since the grant are open now. Not a false alarm. The defect is real and designed in. F72 shipped it on purpose and named it.

**Claim CL-712 (found by this build):** *"`executed_at` is the venue's own epoch seconds (the capture's form)"* (`testing/venue_book.py` `_day`), against `connectors/venue_telemetry.py` `normalise_ibkr`: `executed_at=str(t.get("trade_time", ""))`. Answered at **step 2**, clause **(a)**: two owners contradict each other, and that is the finding. Planting surfaced a third face: the open-position mark took its currency from `_quote({"symbol": s})`, so an `ISUS` position raised KeyError.

## Differential

| Candidate gap | What separates it | Verdict |
|---|---|---|
| G1 the hole rule is wrong (too strict) | J4 of F72's gate: ignoring the lookback reads MEASURED with the drawdown wrong by up to 16.3 pp | rejected: the rule is right |
| G2 no act can re-read a window behind the 7-day reach | a source with a longer, venue-stated reach exists (Flex), and nothing in `adaptive_apex/`, `scripts/` or `tools/` reads it (grep `flexquery\|FlexStatement\|/pa/transactions`: no hits) | **the gap** |
| G3 the gateway login is the only route | Flex Web Service is served by token, without the gateway (IBKR's Flex Web Service docs) | rejected |
| G4 PA `/pa/transactions` closes it | the v1 reference: `conids` *required*, one contract per call; a hole is exactly where the traded instruments are unknown | rejected (it could confirm, never close) |

## Gap

**What is missing:** a record that a window behind the capture's reach has been read from a source that states its own period, and a coverage rule that subtracts such a window from a hole. **What the system does today without it:** the book reads UNMEASURED for IBKR on every day after the first hole that reaches past the grant. Live now: holes `1970-01-01T00:00:00Z -> 2026-10-13T10:34:38Z` and `2026-10-20T14:32:21Z -> 2026-10-28T16:10:43Z`, so the ruled L = 30% ladder can never act on IBKR again. **CL-712:** any held IBKR fill falls out of the book silently, so a backfill without the CL-712 fix would make the book read MEASURED and wrong.

**What the mechanism does that the check does not require (R3):** it holds the statement's fills, not only its window, so the reading is priced, not just unblocked. It refuses a statement that cannot state its window. It clips the window so the claim holds in every timezone. Its record carries provenance (SHA-256, origin, statement period). It is idempotent with the hourly capture by execution id. The same record would serve any bounded venue.

## Classification

Not money, not a venue order (a statement READ), not the universe, not compliance, no §51 or §46.3 amendment, no append-only rewrite (new append-only record; the run record is untouched), no external send. New numbers in a decision path: the window clip of 12 h and 14 h is **primary-source derived**, not tuned (the civil UTC offset range −12 to +14, IANA tz database: Etc/GMT+12, Pacific/Kiritimati). `STATEMENT_TZ = America/New_York` is **chosen a priori** on grade-B sources and carried as provisional **R-CL280-1**. It moves a fill by hours inside the clipped window, never across it, and the book reads days. Delegable; no park.

## Pre-mortem

Assume it failed in a month. (1) The Flex query was built at ORDER or CLOSED_LOT level, so no executions came through and an empty window was read as "nothing traded". Mitigated: only EXECUTION rows are fills, but a query with NO execution rows and a Trades section present reads as empty. **Residual, stated:** the parser cannot tell "the query excluded executions" from "no executions". The tool's doc names the required level, and a statement whose Trade rows are all non-EXECUTION is a candidate refusal (LEFTOVER). (2) The operator's query has a non-NY timezone. Fill days could then shift across midnight; the coverage claim does not move (clip). (3) A cancellation arrives later: refused whole, by name. (4) `ibExecID` differs from the Web API's `execution_id`, so fills get held twice. Grade B that they match (ibflex field naming, IBKR's own "IB Execution ID"). The gate cannot test this on real data; it is a LEFTOVER to verify on the first real statement.

## Research (graded)

| # | Source | Grade | Finding |
|---|---|---|---|
| 1 | IBKR Flex Web Service reference (interactivebrokers.com/docs/web-api, flex-web-service: send-request, retrieve-the-report) | A-equivalent (venue primary) | two calls: SendRequest(t, q, v=3) gives ReferenceCode, then GetStatement(t, q=ref). Pacing 1/s, 10/min per token. Token created in Client Portal |
| 2 | IBKR Web API v1, Portfolio Analyst transaction-history | A-equivalent (venue primary) | `conids` **required, one contract per call**; `days` default 90. **Argues the other way** against the register's first route |
| 3 | IBKR API reference "get-transactions" (newer) | A-equivalent | `conids` optional list. **Contradicts #2**: the two owners disagree (R4 a), so PA cannot be relied on to enumerate |
| 4 | csingley/ibflex `Types.py`, `enums.py` (open source, sells nothing) | B (practitioner, self-published; no commercial interest) | FlexStatement carries accountId, fromDate, toDate, whenGenerated; Trade carries ibExecID, dateTime, buySell, quantity, tradePrice, ibCommission, currency, levelOfDetail. BuySell includes `BUY (Ca.)`/`SELL (Ca.)` cancellations and `EXCHANGE` rows |
| 5 | RealTest user guide; TradesViz import guide | B (both SELL trade-journal / backtest software that imports IBKR) | Flex trade times are NYC time, even for non-US markets: the basis of R-CL280-1 |
| 6 | Tradezella setup guide | C (marketing) | Trades > Executions at query setup. Not leaned on |
| 7 | IBKR `/iserver/account/trades` (ibind transcription, in F72) | B | the 7-day reach that makes holes |
| 8 | Akidau et al., *The Dataflow Model* (PVLDB 8, 2015); Begoli et al. (PVLDB 14, 2021) | A | late data is absorbed by re-reading a window with its own completeness claim, and the watermark is not moved. Matches "a backfill never moves the watermark" |

## Reconciliation

Code (what runs): the hole is computed and refused correctly, and nothing re-reads it. The book's time and side rules assume the Kraken form. Vault (what was ruled): CL-280's row names three routes (PA transactions, statement import, attested empty window) and says *"every one needs the IBKR gateway login"*. Research: **that premise is stale.** Flex is served by token without the gateway (#1), and PA cannot enumerate (#2, #3). Why they disagree: an **assumption the literature overturns**. The register's author had the Web API's gateway-bound endpoints in view. The "attested empty window" survives in the stronger form: a statement with a present, empty Trades section is the venue's own attestation. An operator's word is grade C and is not built.

## Measured on our stores

Read-only, live tree `data/forward/`, 2026-11-13T17:3xZ: IBKR runs 707 (VOIDED 478, UNREACHABLE 161, OK 68); 0 OK runs with `n_read > 0`; 0 held IBKR fills; grant 2026-10-09, capital 10,000; `read_book('ibkr', '2026-11-13')` UNMEASURED on the open-start hole. `tools/ibkr_backfill.py holes` lists the two holes above. A dry-run import of a planted empty statement for 2026-10-01..2026-11-12 reports *"LEFT OPEN after it: none"*, so one statement closes both. CL-712 probe on HEAD: a held IBKR buy reads MEASURED, n_fills 0, drawdown 0.0 against a truth of 10.03%.

## Simulation

`scripts/mc_f80_hole_backfill.py`, R24 literal in the file. Worlds: grant 2026-10-09, 60 days, one 8-20 day outage, Poisson round trips at 0.05-2 a day, prices N(−0.15%, 3%) a day on GBP 4,000 pairs (a priori, F72's gate). The statement is built from the same executions in NY time, with an ORDER row beside each EXECUTION. **PASS.** Fixed seeds [280, 712]: 40 worlds, 1,149 readings, 803 fills only the statement could recover, I1 (MEASURED and equal to the truth within 1e-9) 0 violations, I2 (a statement short of the hole never MEASURED) 0. Fresh seed 20261113: 20 worlds, 630 readings, 0 and 0. Plants red on every seed: P1 window without fills 1,092 of 1,149 (max error 11.2 pp); P2 ORDER rows counted 1,149 (31.8 pp); P3 the old day rule 1,103 (31.8 pp); P4 the old side rule 1,149 (100 pp); P5 an unclipped, stretched window 1,149. **A correction of my own, recorded:** the gate's first run read I2 RED on 192 of 898 fresh readings. The "short" statement ended at outage start + 2 days, which covers the whole hole when the outage is 9 days or less. The gate was wrong, not the code. It now ends the day before the outage. Scenario coverage against the research: cancellations (#4) are pinned by the refusal test, not simulated; timezone (#5) is pinned by the clip test and P5.

## Break-test before adopting

Reused holdout: none (no fitted parameter). Hindsight labels: the truth is the planted execution list, never the reader's output. Small N per cell: smallest cell 20 worlds, 630 readings, every plant red on at least 94% of its readings (lowest: P1 on the fresh seed, 595 of 630). Uncounted trials: two gate runs, both recorded here. Cost differences: fees are carried as the statement's `abs(ibCommission)`; CL-713 (A5, F79) owns the fee-unit question for GBX listings. Settled ruling re-opened: none. R-F72-3 stands, and this adds a way to answer the hole. CL-530's voids are untouched. Existing module duplicated: none. `hold_unattributed` is reused (one writer); `capture_voids.py` voids runs and does not read windows.

**Agreement:** code, vault and research agree that the hole rule is right and that only a venue-stated record over the window may answer it. They DISAGREE on whether the gateway login is needed: the vault says yes, the research says no (Flex by token). The build follows the research, and the vault row's premise is corrected in this cluster's addendum.

## Leftovers

- The Flex token and query are Hussain's to create (Client Portal > Settings > Flex Web Service; an Activity query, Trades at Executions, period covering 2026-10-01 onward). Until then, `fetch` refuses by name and `import` takes a statement saved by hand.
- Verify `ibExecID` equals the Web API `execution_id` on the first real statement that overlaps a captured fill.
- A statement whose Trade rows are all non-EXECUTION is read as empty; consider refusing it.
- PRICE UNITS (raised by A5, F79 / CL-713, 2026-11-13): the book prices a held fill as quantity x price in the row's `quote_ccy`. On an LSE line quoted in pence (GBX) with the fee in GBP, that notional is 100x too large. `execution/cost_registry.PRICE_UNITS_PER_LISTING_UNIT` (keyed (venue, symbol), 5fc2f30e) is the table. `venue_book` does not read it, for capture-held and statement-held fills alike, so this build neither introduces nor fixes the trap. It is logged as a LEFTOVER for the book, not CL-713's fee_bps.
- Flex fetch is not wired into the hourly loop. It needs the token first, and a loop arm without a credential would read NO_CREDENTIALS forever.

*Dated addition, 2026-11-18 (session A6, F74 / CL-322; a restatement, not new research):* this note grades
its sources in a table whose grade sits in a later column, and `tools/r24_conformance.py` reads a grade only in a
table's FIRST column. The rows below copy this note's OWN grades, unchanged, each citing the line it restates.
No source is added and none is regraded.

| Grade | Source, as graded in this note |
|---|---|
| B | csingley/ibflex `Types.py`, `enums.py` (open source, sells nothing) (line 41) |
| B | RealTest user guide; TradesViz import guide (line 42) |
| B | IBKR `/iserver/account/trades` (ibind transcription, in F72) (line 44) |
| A | Akidau et al., *The Dataflow Model* (PVLDB 8, 2015); Begoli et al. (PVLDB 14, 2021) (line 45) |
