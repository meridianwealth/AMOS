# R-CL1350-1 — in what unit is an IBKR Flex fill's price, and how does the book learn it? (F79 / CL-1350, PROVISIONAL)

Session A14, worktree wt-A14, 2026-12-11. The four steps behind the reading addendum 1720 declared self-resolved:
the Flex price unit is DERIVED from the statement row's own cash fields and refused otherwise, with three numbers
chosen a priori. The build is 11d323a7; the build's own note is `research/R-CL1145-venue-fill-fields.md`. No venue
was contacted. CL-1350 stays OPEN by Hussain's "keep it open" (addendum 1654).

**Simulation leg:** scripts/mc_cl1350_flex_unit.py

## 1. Step 1: each option broken alone on our stores

**Four-step: step 1 of 4**

**The options.**
- **A.** Copy the live path: give a Flex STK fill the registry factor `cost_registry.PRICE_UNITS_PER_LISTING_UNIT`
  (100 for ISUS and SGLN), as `normalise_ibkr` does.
- **B.** Derive the unit from the row: `netCash` = `proceeds` + `ibCommission` + `taxes` to the cent, then
  quantity x `tradePrice` / |`proceeds`| near 1 or 100; otherwise no unit, and the book refuses (built, 11d323a7).
- **C.** Refuse every Flex fill on a listing whose registry factor is not 1 until one real statement is read (E1).
- **D.** Keep the 1.0 default (the code before 11d323a7).

**What our stores hold (measured 2026-12-11, read-only).**
- M1. `data/forward/fill_backfills.jsonl` does not exist and `data/forward/fills_unattributed.jsonl` holds 14 rows,
  all Kraken: no Flex row has ever been read on this machine (measured). No option can be tested on a real Flex row.
- M2. The registry's factor is derived from data: the account's own IBKR what-ifs give ISUS 99.71 to 99.85 over five
  rows, SGLN 99.81, AMD.US 1.001 (`research/R-CL277-ibkr-fill-commission.md` section 3). That measures the WEB API's
  unit, not Flex's.
- M3. STRATEGY_HISTORY section 32 records the one real ISUS round trip as *"Filled @ 7681.00 GBX"* and
  *"Notional (1 share @ 7681 GBX) : £76.81"*, a commission of about GBP 3 per side (measured, the order-status path).

**Each option, broken alone.**
- **A breaks** if Flex states `tradePrice` in pounds: every ISUS fill then books at 1/100 of its value (a GBP 76.81
  buy reads as GBP 0.77). Nothing in M1-M3 rules that out, because none of them is Flex. A is right only in one of
  the two worlds, and our stores cannot say which.
- **B breaks** in one world: every field of a GBX row, cash and commission included, stated in pence. The row then
  reconciles in pence, the ratio reads 1, and the book is 100x wrong (the same size as the defect). Against the
  gate's 900 worlds of the two other shapes (pence price with pounds cash, pounds throughout) B booked 0 wrong and
  refused 0 (`research/data/R-CL1145/mc_run.txt`, run 2). It also refuses a query that omits `proceeds` or
  `netCash`, which is safe but leaves the book UNMEASURED (CL-1434 now says so before the statement is written).
- **C breaks** nothing in the book, but it leaves the IBKR capture hole uncured for every LSE line until E1 is
  done, and the hole has no other cure (R-CL280): the book stays UNMEASURED by construction.
- **D is the defect**: the gate's plant `--plant-default-unit` booked 137, 158 and 156 of 300 worlds wrong, all of
  them pence-priced.

## 2. Step 2: the sources, graded and quoted

**Four-step: step 2 of 4**

Two research legs read these on 2026-12-11 (research-leg agents of session A14). Grades by addendum 411's scale.
The question each source bears on: in what unit does a Flex Trades row state `tradePrice`, and in what money its
cash fields, on a pence-quoted LSE line?

| Grade | Source | Quote | Bears on |
|---|---|---|---|
| B | S1 IBKR Reporting Reference Guide, Trades (Flex) fields, https://ibkrguides.com/reportingreference/reportguide/tradesfq.htm (IBKR documents its own product, which it sells) | *"Proceeds: Calculated by multiplying the quantity and the transaction price."* and *"Net cash is calculated by adding the proceeds plus tax plus commissions."* | ARGUES AGAINST A pence price with pounds cash: read literally, price and proceeds share a unit. It names no GBX unit and no field stating one. B's first check (netCash = proceeds + commission + tax) is this definition. |
| B | S2 TWS API ContractDetails, PriceMagnifier, https://interactivebrokers.github.io/tws-api/classIBApi_1_1ContractDetails.html (IBKR's own spec) | *"Allows execution and strike prices to be reported consistently with market data, historical data and the order price, i.e. Z on LIFFE is reported in Index points and not GBP."* | A sub-unit price exists on IBKR's socket API; its only example is a LIFFE future. Silent on Flex. |
| B | S3 NautilusTrader IB adapter, data/convert.rs, https://nautilustrader.io/docs/rust-api-latest/src/nautilus_interactive_brokers/data/convert.rs.html (open-source integrator selling a hosted platform) | *"IB reports a magnified contract's prices in a sub-unit of its currency (CBOT grains in cents, LSE stocks in pence), so these are divided by the contract's price magnifier."* | LSE prices are pence on the socket API. Silent on Flex. |
| B | S4 Portfolio Performance, IBFlexStatementExtractor.java, https://raw.githubusercontent.com/portfolio-performance/portfolio/master/name.abuchen.portfolio/src/name/abuchen/portfolio/datatransfer/ibflex/IBFlexStatementExtractor.java (open-source importer, self-published) | `Money.of(asCurrencyCode(element.getAttribute("currency")), asAmount(element.getAttribute("netCash")))` | A working Flex importer books a trade at netCash in the row's currency (GBP): netCash is pounds. Silent on tradePrice. |
| C | S5 Portfolio Performance forum, https://forum.portfolio-performance.info/t/convert-gbp-gbx-when-importing-from-interactive-brokers/14536 | *"Flex Query gives me the data in GBP back and therefore this throws an error in PP."* | Flex states `currency="GBP"` on GBX lines, never GBX. Anecdote. |

**What the sources settle, and what they do not.** They settle that Flex names GBP, never GBX (S5, with S4's map),
and that netCash is pounds to a working importer (S4). They do NOT settle the unit of `tradePrice` on Flex: S3 and
our own M3 say pence on other interfaces, S1 reads same-unit. No source shows a real Flex LSE row. Decide on: none
is A. Let B shape: S1's own definition is the reconciliation test B applies; S3/S4 make "pence price, pounds cash"
the expected shape and S1 makes "one unit throughout" possible, so the reading must work in both. Never lean on C.

## 3. Step 3: the options refined, and the recommendation

**Four-step: step 3 of 4**

**Refined after steps 1 and 2.**
- **A is dropped.** It is right only if Flex prices in pence, and step 2 found no source for that on Flex while S1,
  IBKR's own definition, reads the other way. If wrong, it books every LSE fill at 1/100 of its value.
- **C is dropped as the standing answer.** It is safe but cures nothing: the IBKR capture hole has no other cure
  (step 1). It stays as the FALLBACK if E1 shows the all-pence shape.
- **D is dropped**: it is the defect (step 1).
- **B is kept and refined to B'.** S1's netCash definition becomes B's first test, so the reading leans on IBKR's
  own words rather than on any one importer. The unit is admitted only from `FLEX_PRICE_UNITS = (1.0, 100.0)`
  (chosen a priori: every value the registry has measured, step 1 M2). Its residual world, every field in pence, is
  named and handed to E1: one real statement, read once, decides it (needs Hussain: a broker read).

**RECOMMENDATION: B'** (as built at 11d323a7): derive the unit from the row's own cash fields, refuse otherwise; keep
CL-1350 OPEN until E1 is read, as Hussain ruled.

**Reason:** B' is right in both shapes the sources leave open (pence price with pounds cash; one unit throughout),
and in every other shape it refuses rather than books. A and D each book 100x wrong in one of the two open shapes.

**Break-test of B' (the seven items).**
1. **Reused holdout:** none; nothing is fitted.
2. **Hindsight labels:** none; the oracle is arithmetic on the world's own prices.
3. **Small N per cell:** STANDS, stated: n = 0 real Flex rows. That is why B' refuses rather than assumes, and why
   E1 is named.
4. **Uncounted trials:** the gate ran twice before this note (run 1 failed on its own oracle, both recorded in
   `research/data/R-CL1145/mc_run.txt`); the replication below is the third, pre-registered.
5. **Cost differences:** none charged; `fee_bps` on a held IBKR row is evidence, not a registry cost.
6. **A settled ruling it re-opens:** none. "Keep it open" (addendum 1654) is honoured: CL-1350 stays OPEN.
7. **An existing module it duplicates:** none. It reuses `VenueFill.price_units_per_money_unit` (CL-713) and adds
   no second unit table.

## 4. Step 4a: pre-registration of the replication

**Four-step: step 4 of 4 (pre-registration, committed before the replication runs)**

**The gate.** `scripts/mc_cl1350_flex_unit.py`, an EXISTING gate committed with the build at 11d323a7, blob
`00839608a12545ee42efb26562ee0f22ccf62b4f`, unchanged at the results commit. It was run twice before this note
(`research/data/R-CL1145/mc_run.txt`); this pre-registration fixes the third run in advance.

**Seeds.** The gate's fixed seeds 1350 and 7, plus the fresh seed 1724 (chosen a priori: the number of the
addendum this act cites, never run before), passed as `--fresh 1724`.

**Deciding inputs:** W_worlds, M_modes, S_seeds

- W_worlds = 300 per seed (the gate's literal `WORLDS`).
- M_modes = 3: healthy, `--plant-default-unit`, `--plant-cash-mismatch`.
- S_seeds = 3: 1350, 7, 1724.

**Predictions, each all-or-nothing.** Materiality: one 100x booking moves a venue's book by its whole notional, so
one wrong world fails P1.
- **P1 (healthy, B').** WRONG = 0 and REFUSED_GE_1GBP = 0 in every seed.
- **P2 (plant, the pre-F79 unit 1.0).** WRONG > 0 in every seed, every WRONG a pence world (WRONG = WRONG_PENCE).
- **P3 (plant, cash 10p off).** RIGHT + WRONG = 0 in every seed (all refused).

**Verdict rule.** GREEN when P1-P3 hold. Any miss is recorded as it fell, and the gate is not repaired in this act.
The record is `research/data/R-CL1350-1/rep_run.txt`, written by the three runs' own output.

## 5. Step 4b: results of the replication

**Four-step: step 4 of 4 (results, against the pre-registration 77401333)**

Run 2026-12-11 15:40Z at 77401333, gate blob `00839608a12545ee42efb26562ee0f22ccf62b4f` (unchanged), record
`research/data/R-CL1350-1/rep_run.txt`. Columns: RIGHT, WRONG, WRONG_PENCE, REFUSED, REFUSED_GE_1GBP, of 300.

| Mode | Seed 1350 | Seed 7 | Seed 1724 (fresh) |
|---|---|---|---|
| healthy (B') | 300, 0, 0, 0, 0 | 300, 0, 0, 0, 0 | 300, 0, 0, 0, 0 |
| `--plant-default-unit` | 163, 137, 137, 0, 0 | 142, 158, 158, 0, 0 | 132, 168, 168, 0, 0 |
| `--plant-cash-mismatch` | 0, 0, 0, 300, 300 | 0, 0, 0, 300, 300 | 0, 0, 0, 300, 300 |

- **P1 HOLDS:** 0 wrong and 0 refused at notionals of GBP 1 or more, in 900 worlds.
- **P2 HOLDS:** the pre-F79 unit books 137, 158 and 168 worlds wrong, every one a pence world.
- **P3 HOLDS:** every world with cash 10p off is refused.

**Verdict: GREEN.** Seeds 1350 and 7 reproduce run 2 of the build's record exactly; the fresh seed agrees.

**Coverage against step 2.** Both shapes the sources leave open are simulated (pence price with pounds cash: S3,
S4; one unit throughout: S1). The all-pence shape is NOT simulated, because no row-level test can tell it from
the one-unit shape: it is E1's question, and CL-1350 stays OPEN for it.

**Agreement:** the three legs agree that B' books right in both open shapes and refuses everywhere else: the
simulation (900 worlds, 0 wrong), our stores (n = 0 Flex rows, so no assumed unit can be checked), and the sources
(none states the Flex unit). They DISAGREE on which shape Flex uses (S1 against S3/S4/M3), and B' is built not to
depend on it.

## 6. Step 4c: pre-registration 2, section 4 reproduced through a wrapper gate (fixed before the wrapper is written)

**Four-step: step 4 of 4 (pre-registration 2, committed before the wrapper gate)**

**Why.** `tools/ask_readiness.py` read this note NOT READY on G1 (the gate run at section 5 is
`scripts/mc_cl1350_flex_unit.py`, committed with the build at 11d323a7, not alone and not after a
pre-registration) and on F2 (deciding inputs declared, and no record carries an o4e `feasibility` block).
The gate cannot be edited after its results. The cure on record is A7's (R-CL96-1 section 10) and A3's
(R-CL1269 section 7): a wrapper gate, committed alone after this section, runs the gate under test on
EXACTLY section 4's seeds and modes and writes one JSON record per mode and seed with the block at top level.
No figure, criterion or verdict changes.

The gate under test: `scripts/mc_cl1350_flex_unit.py` at blob `00839608a12545ee42efb26562ee0f22ccf62b4f`

The wrapper is `scripts/mc_cl1350_rep_wrapper.py`. It calls the gate under test's own `run` and `WORLDS`,
and adds nothing to the scoring.

**Deciding inputs:** healthy_worlds, plant_unit_worlds, plant_cash_worlds

Each is the number of worlds its mode scores for one seed, `WORLDS` = 300 (the gate's literal), counted by
`prereg_feasibility.times_entry` and read by `prereg_feasibility.require_inputs` before any world is
scored. The floor is the module's `FLOOR` = 1 (primary source: its docstring, the logical edge), so 300
holds every prediction; no new minimum is set.

**Seeds and predictions.** Section 4's: seeds 1350, 7 and 1724; P1, P2 and P3 as stated there, unchanged.
Expected: every figure identical to section 5's table (the gate is deterministic in its seed), and the
verdict GREEN. A different figure is itself a finding (non-determinism) and is recorded as it fell.
The records go to `artifacts/mc_cl1350_flex_unit_rep_2026-12-11/`, one file per mode and seed, plus
`summary.json`.

## 7. Step 4d: results of pre-registration 2

**Four-step: step 4 of 4 (results, against pre-registration 2 at 27df30de)**

Run 2026-12-11 16:29Z at 64ea002b by the wrapper gate `scripts/mc_cl1350_rep_wrapper.py` (committed alone at
64ea002b, after 27df30de, not run before that commit), the gate under test at blob
`00839608a12545ee42efb26562ee0f22ccf62b4f` (unchanged). Records, one per mode and seed, each with its o4e
`feasibility` block at top level (FEASIBLE: 300 worlds per deciding input, floor 1, read before scoring):
`artifacts/mc_cl1350_flex_unit_rep_2026-12-11/summary.json`, and beside it
`artifacts/mc_cl1350_flex_unit_rep_2026-12-11/healthy_seed1350.json`,
`artifacts/mc_cl1350_flex_unit_rep_2026-12-11/plant_default_unit_seed1350.json`,
`artifacts/mc_cl1350_flex_unit_rep_2026-12-11/plant_cash_mismatch_seed1350.json` and their seed 7 and 1724
twins. Columns as section 5: RIGHT, WRONG, WRONG_PENCE, REFUSED, REFUSED_GE_1GBP, of 300.

| Mode | Seed 1350 | Seed 7 | Seed 1724 |
|---|---|---|---|
| healthy (B') | 300, 0, 0, 0, 0 | 300, 0, 0, 0, 0 | 300, 0, 0, 0, 0 |
| `--plant-default-unit` | 163, 137, 137, 0, 0 | 142, 158, 158, 0, 0 | 132, 168, 168, 0, 0 |
| `--plant-cash-mismatch` | 0, 0, 0, 300, 300 | 0, 0, 0, 300, 300 | 0, 0, 0, 300, 300 |

- **P1 HOLDS**, **P2 HOLDS**, **P3 HOLDS**, in every seed.
- Every figure is identical to section 5's table: the gate is deterministic in its seed, as predicted.

**Verdict: GREEN.** Section 3's recommendation (B') is unchanged; CL-1350 stays OPEN for E1 (a real Flex
statement), as section 5 says.
