# R-CL1145 — what a held venue fill keeps: the ref, the price unit, the role (F79 / CL-1145, CL-1350, CL-1351)

Session A14, worktree wt-A14, 2026-12-11. Cluster F79-VENUE-FILL-FIELDS, handed by amos-assistant from batch
B-2026-12-11b ("a data cluster ... PROVISIONAL where unruled; no broker contact"). No venue was contacted by
this build; every measurement below is a read of a store or a run of our own code.

**Simulation leg:** scripts/mc_cl1350_flex_unit.py

## 1. Route (R4)

All three are DEFECT claims, carried with their file and quote by the register rows (vault
`05-build/open-items.md`, rows CL-1145, CL-1350, CL-1351). Re-read on this tree (9a47e3ad):

* **CL-1145.** `adaptive_apex/connectors/venue_telemetry.py`, `hold_unattributed`: the row's keys run
  `"venue" ... "fee_bps", "captured_on", "status"`, with no `client_order_ref`, and the status read
  *"HELD: no strategy attribution — order tagging arrives with the deployment spec; a guessed attribution
  would be manufactured evidence"*. Step 2 (the module's OWN docstring) answered: it says *"id is resolved
  through the order journal, `read_journal_index`"* (CL-538, 2026-11-13). Clause (a): the docstring and the
  row's own status contradict each other, and that contradiction IS the finding.
* **CL-1350.** `adaptive_apex/connectors/fill_backfill.py`, `parse_flex`: `quantity=q, price=px,
  notional=q * px` with no `price_units_per_money_unit`, so the VenueFill default 1.0 applied; and
  `adaptive_apex/testing/venue_book.py`, `read_book`: `px = float(r.get("price") or 0.0) * rate`. Step 3
  (provenance and its scope) answered: the 1.0 default's own comment says *"1.0 where the venue states both in
  one currency (Kraken ...)"*; its scope is Kraken, and parse_flex applied it to IBKR. Step 4 (who consumes):
  `read_book` feeds `book_tier` in `scripts/t2_live_run.py`.
* **CL-1351.** `normalise_kraken` builds a VenueFill from `pair, type, time, vol, price, cost, fee,
  cl_ord_id`; no role. Step 7 (external) answered what the venue offers: Kraken's TradesHistory carries
  `maker` (section 6, S1-S3).

## 2. Check what exists

`tools/capability_inventory.py --check` was not needed to find a second owner: each field has one writer
(`hold_unattributed`, the one writer of `data/forward/fills_unattributed.jsonl`, which `fill_backfill.hold`
also calls). The unit already exists as `VenueFill.price_units_per_money_unit` (CL-713) and the registry
table `cost_registry.PRICE_UNITS_PER_LISTING_UNIT`; this build reuses the field and does not add a second
table. `adaptive_apex/execution/postonly_probe_runner.py` line 335 already reads `view.get("maker")`, so the
probe's slot exists and is fed None by `scripts/postonly_probe_live.py` `find`.

## 3. Differential

* **CL-1145, candidate 1:** only the status text is wrong (a stale string). **Candidate 2:** the held row
  cannot be re-attributed, because the key is dropped AND nothing re-offers a held fill to the journal.
  Separating evidence: `fill_capture.kraken_start` moves Kraken's window to the newest HELD fill less one
  day, so a held Kraken fill older than a day is never fetched again; IBKR's lookback is 7 days. So even with
  the ref kept, the fill is never re-read once its window passes: candidate 2 holds, and the build is the
  ref PLUS a re-attribution pass. A third, found on the way: an attributed Kraken fill is not held, so it does
  not move the window, and is re-returned and re-written to telemetry every cycle (`capture_once` wrote
  without reading existing ids; `decay_monitor.run_monitor` reads its done set once per pass, so two copies
  in one pass are both routed).
* **CL-1350, candidate 1:** parse_flex should copy `normalise_ibkr`'s registry factor (100 for ISUS).
  **Candidate 2:** the Flex row's own unit is unknown, and it must be derived from the row or refused.
  Separating evidence: no IBKR source states the unit of Flex `tradePrice` for a GBX line, and IBKR's own
  definition *"Proceeds: Calculated by multiplying the quantity and the transaction price"* (S4) reads as
  same-unit. Copying the registry factor would be right only if Flex prices in pence; if Flex prices in
  pounds it is wrong by 100x the other way. Candidate 2 holds.
* **CL-1351, candidate 1:** infer the role from the fee. **Candidate 2:** keep the venue's own field.
  Separating evidence: on this account 40 bps has been TAKER (June 2026) and MAKER (November 2026), so the
  fee cannot tell (the row's own measurement). Candidate 2.

## 4. Gap (R3)

* **CL-1145.** Missing: a held fill keeping the venue's ref, and a mechanism that attributes it once the
  journal can. Today: the ref is dropped, the fill is skipped by fill_id forever, and its status gives a
  reason that has not held since 2026-11-13.
* **CL-1350.** Missing: the unit of a Flex fill's price, carried from the parser through the held row into
  the book. Today: the parser leaves the 1.0 default, the held row drops the unit, and the book multiplies a
  pence price by the GBP rate.
* **CL-1351.** Missing: the venue-stated liquidity role on a fill. Today: no store has it.

**What the mechanism does that the check does not require.** The re-attribution pass works for ANY venue's
held row with a ref, not just the planted Kraken one, and it makes telemetry one row per fill for both
producers (the capture and the pass). The unit is derived from four cash fields and refused on any of five
named mismatches, and the book refuses a stated-null unit by fill id with the fields a Flex query must carry.
The live-path IBKR row (`normalise_ibkr`) keeps its registry unit too, which no row asked for.

## 5. Classification

Data and telemetry; no venue order, no universe or compliance change, no §51/§46.3 amendment, no append-only
rewrite (the holding file gains keys on NEW rows only; the 14 existing rows are not touched), no external
send. Money: the book reading feeds the de-risk ladder, and this build changes what it reads only toward the
truth or toward a refusal. **Three new numbers sit in a decision path** (`FLEX_PRICE_UNITS`,
`FLEX_UNIT_REL_TOL`, `FLEX_CASH_ABS_TOL`), each chosen a priori with its reasoning on the constant. Under step
6 that parks the row; under the assistant's hand ("PROVISIONAL where unruled") it is built PROVISIONAL as
**R-CL1350-1**, and routed to amos-assistant with the gate below as its break test. CL-1350 also carries
Hussain's dated note *"TRIGGER: this returns to him ... when a build on this row starts"*: this build
starting is that trigger, and the W6 report says so.

## 6. Pre-mortem: assume this failed in a month — why?

1. A real Flex query does not select `proceeds` or `netCash`: every IBKR Flex fill is then held unitless
   and the book refuses. Safe, but it would read as the fix "breaking" the backfill. Mitigation: the
   refusal names both fields and the function (venue_book), and tools/ibkr_backfill.py's query note is a
   LEFTOVER (section 11).
2. IBKR states everything, cash fields and commission included, in pence on a GBX line. Then the cash
   reconciles in pence, the ratio reads 1.0 and the book is 100x wrong. S5 and S6 (netCash used as pounds by
   a working importer) argue against; no source refutes it. The E1 pre-registration (section 11) closes it.
3. Kraken omits `maker` on old trades or on a `consolidate_taker` row: the role is None, which is stated
   as unstated, never guessed.
4. The re-attribution pass attributes a fill twice: pinned by the ids-in-telemetry check and the plant.

## 7. Sources (graded; R-CL1145 legs, research-leg agents 2026-12-11)

| Grade | Source | What it says, verbatim where quoted | Scope |
|---|---|---|---|
| B | S1 Kraken REST reference, Get Trade History (docs.kraken.com/api/docs/rest-api/get-trade-history); Kraken sells trading | `maker` boolean: *"`true` if trade was executed with user as the maker, `false` if taker"* | schema only; silent on pre-2024 trades and on `consolidate_taker` rows |
| B | S2 Kraken Query Trades Info (same host) | same `trade-2` schema, same `maker` | as S1 |
| B | S3 Kraken API changelog | *"Added `maker` and `ledgers` fields to `TradesHistory` and `QueryTrades`"*, 1 February 2024 (relayed through a fetch summariser) | no backfill statement |
| B | S4 IBKR Reporting Reference, Trades Flex fields (ibkrguides.com/reportingreference/reportguide/tradesfq.htm); IBKR sells brokerage | *"Proceeds: Calculated by multiplying the quantity and the transaction price."* *"Net cash is calculated by adding the proceeds plus tax plus commissions."* | ARGUES THE OTHER WAY: reads as tradePrice and proceeds in one unit; no mention of GBX |
| B | S5 Portfolio Performance IBFlexStatementExtractor.java (open-source importer) | trade amount `Money.of(currency, netCash)`; `Map.of("GBX", "GBP", ...)`, `MINOR_UNIT_RATE = 0.01` | treats netCash as pounds on a GBP row; silent on tradePrice |
| C | S6 Portfolio Performance forum, "Convert GBP/GBX when importing from Interactive Brokers" | *"Flex Query gives me the data in GBP back"*; workaround multiplies netCash by 100 to reach GBX | anecdote: currency attribute is GBP, never GBX |
| B | S7 NautilusTrader IB adapter, convert.rs | *"IB reports a magnified contract's prices in a sub-unit of its currency (... LSE stocks in pence)"* | TWS socket API only, not Flex |
| C | S8 ccxt kraken.py samples | 2020 sample has no `maker` key; 2024 sample has `"maker": false` | consistent with the 2024 addition |

Decided on: the Kraken field (B, the venue's own schema, corroborated by two client libraries). Shaped by:
S4 against S5/S6/S7 — the Flex price unit is NOT decided by any source, so the build derives it from the row
and refuses when the row cannot state it. Nothing leans on a C.

## 8. Own measurement (measured on the live stores, read-only, 2026-12-11)

* `data/forward/fills_unattributed.jsonl`: 14 rows, all Kraken, captured 2026-08-28 to 2026-11-20; keys
  `captured_on, executed_at, fee, fee_bps, fill_id, notional, price, quantity, side, status, symbol, venue`;
  no ref, no unit, no role; all 14 carry the superseded status (measured).
* `data/forward/fill_capture_runs.jsonl`: 2,731 runs, 0 fills attributed (measured).
* `data/live/order_events.jsonl` (the live journal): absent, so today no held fill is attributable; the
  defect is what the row keeps, as the row said.
* `data/live/postonly_probe/P803A.jsonl`: 132 rows, 3 at state filled, maker None / absent on each (measured).
* `fill_backfills.jsonl`: absent: no Flex statement has been read on this machine, so the Flex unit has
  never been observed (derived from data: absence of the store).
* The registry's ISUS factor 100 is derived from data (the account's own what-ifs, R-CL277).

## 9. Simulation

`scripts/mc_cl1350_flex_unit.py`, 300 worlds per seed, seeds 1350, 7 and the run day 20261211; each world a
GBP round trip, pence-stated or pound-stated at random, through the real parse_flex -> hold -> read_book,
against the pounds oracle. Record: `research/data/R-CL1145/mc_run.txt`.

* RUN 1 FAILED healthy (WRONG 24, 24, 20) and the cause was the gate's own oracle: it drew notionals up to
  GBP 400,000 against a GBP 10,000 bankroll, and the book floors equity at 0, so a large loss cannot match
  the oracle (every WRONG world checked had a notional over GBP 150,000). The gate was repaired (notional
  capped at GBP 5,000, the Stage-1 size the row names); the build code did not change between runs. Run 1
  stays in the record.
* RUN 2: healthy WRONG 0, REFUSED 0 in 900 worlds; plant `--plant-default-unit` (the pre-F79 1.0) WRONG
  137 / 158 / 156, all pence worlds; plant `--plant-cash-mismatch` MEASURED 0 / 900. All four criteria hold.
* Coverage against the research: S4's same-unit reading (pounds-stated rows) is covered by the pounds
  worlds; the all-pence world of pre-mortem 2 is NOT simulated, because it cannot be told apart from a
  pounds world by the row alone — it is the E1 pre-registration.

## 10. Break-test before adopting (the seven)

* Reused holdout / hindsight labels: none; no strategy data is fitted.
* Small N per cell: the unit has n = 0 real Flex rows; stated, and why the build refuses rather than assumes.
* Uncounted trials: two gate runs, both recorded.
* Cost differences: the fee_bps a held IBKR row carries now uses the unit; it is evidence, not a charged cost.
* A settled ruling it re-opens: CL-1350's "keep it open" (addendum 1654) is honoured: the row is built
  PROVISIONAL and kept open for E1, and the build's start is reported to Hussain's trigger.
* An existing module it duplicates: none; the unit field and the journal index are reused.

## 11. Reconciliation

Code ran the 1.0 default on Flex (the parser predates CL-713's field); the vault (CL-280's R-CL280 note line
70) recorded the unit as a LEFTOVER for the book that no row carried; the research says Flex states GBP and
names no unit. They disagree because of an unbuilt intent (the LEFTOVER) and an assumption carried out of
scope (Kraken's one-currency 1.0 applied to IBKR). The reconciled picture: derive, or refuse.

**Agreement:** the three legs agree that a Flex row must not be booked on an assumed unit: the code's plant
books 100x wrong, the stores hold no Flex row to measure, and no source states the unit. They DISAGREE on
what Flex states: S4 reads same-unit, S5-S7 read pounds for cash and pence for price on other interfaces;
the build stands on neither and refuses where the row's own cash fields do not decide.

LEFTOVERS (named, not built): E1 — pull one real Flex statement covering the 2026-08-05 ISUS round trip and
record tradePrice, proceeds, netCash, ibCommission, ibCommissionCurrency, multiplier (needs Hussain: a
broker read); tools/ibkr_backfill.py should name proceeds and netCash as query fields; the 14 existing held
Kraken rows carry no role or ref and cannot get one without a venue read; `scripts/postonly_probe_live.py`
`find` still sends `"maker": None` (a live-order script, not edited here; the capture now records the role
for the same fills).
