# R-CL1379 — the capital framework sizes legs the venue cannot hold

Session A6, worktree wt-A6, base 818a4124c, 2026-12-24. Cluster F317-FRAMEWORK-UNIT-FEASIBILITY, row
CL-1379 (logged by A14 as audit role R09, 2026-12-10). Dispatched from batch B-2026-12-24a.

## Route

**The claim, with its file and quote.** `adaptive_apex/testing/framework_deployment.py`, `deploy`,
excludes a leg from the book only for three reasons, quoted from the code:
`"cost dial ABSENT, excluded from the book"`, `"series REFUSED: a one-day 10x move (unit seam)"`
and `"no cached daily series for {inst!r} to measure its risk"`. Nothing in `deploy` reads
`execution.live_route` or any venue quantity unit before a leg is written `"state": "SIZED"`.

R4, read in order:

1. **Our own cached data.** `data/tester/t2_status.json` in the live tree, `as_of` 2026-12-24 (read
   today, not the row's 2026-12-10 copy): S-BG-7669 (CHFSGD.FOREX) `deployment.state` SIZED,
   `deployed_gbp` 1838.47; HOLD-1308.HK-1d SIZED 153.91; HOLD-ASML.AS-1d SIZED 132.50. The IBKR book
   totals GBP 9,999.79. The defect is live today.
2. **The failing thing's own docstring.** `framework_deployment.py` says the deployed size is
   "RISK-ONLY ... a function of the book's risk and never of its own capture". It says nothing about
   whether the size can be held. The docstring does not explain the absence; it is silent (clause b).
3. **Provenance and its scope.** `execution/live_route.py` `NO_LIVE_ROUTE` holds CHFSGD.FOREX:
   "RESEARCH-ONLY by Hussain's disposition of 2026-10-01 ... nothing may ever be promoted to live money
   on them". Its scope is promotion and live money. The framework's deployed size is the size
   promotion would trade at. The scope covers it.
4. **Who consumes the value.** `scripts/t2_live_run.py` reads `deployed_gbp` for the SESOI
   (`sesoi_record(... deployed_gbp=dep.get("deployed_gbp"))`), the budget
   (`framework_notional_gbp`) and the all-in restatement (`restate`). Every consumer takes a
   non-SIZED record as "no deployed size" (`if _vlim and dep.get("state") == "SIZED" else None`).
   `promotion_judge.py` line 544, `conditions["e_live_route_exists"] = live_route_absent_reason is
   None`, refuses the same leg later. **Two owners disagree** (clause a): the judge says the leg has no
   route, the framework gives it 18.4% of the book. That contradiction is the finding.
5. **The store that records what happened.** `audit/venue_reads/ibkr_contract_details_2026-12-10.json`
   (live tree, Hussain's sitting, addendum 1654): 1308 on SEHK `sizeIncrement` 1000; ASML
   `sizeIncrement` 1; **and AAPL 40, TJX 100, AZO 10, DOL.TO 100**. US shares trade in single
   shares, so `sizeIncrement` is not uniformly the smallest quantity the venue takes. The row's
   proposed fix ("convert each deployed GBP to the venue quantity through the venue's increment") would
   read AAPL's unit as 40 shares. Section Research settles what the field means.
6. **The ledger.** G26 (addendum 488) signs CHFSGD research-only. No ruling covers a quantity unit
   at the framework. The order path's half is logged and built (CL-1118, CL-1260, F268,
   `runtime/pilot_quantity.py`), and it declares IBKR increments absent: "Where the adapter declares
   none (IBKR today), the quantity is not rounded".
7. External research: section Research.

**Step that answered:** step 4 (the two owners contradict) for the route; step 5 for the quantity,
with the correction that the venue's `sizeIncrement` cannot be read as the unit as it stands.

## Check what exists

- `tools/capability_inventory.py --check live_route`: `execution/live_route.py` (the declaration and
  its reader `live_route_absent_reason`). Reused, not rebuilt.
- `--check lot_size`: `runtime/sizing.py` (`VenueIncrements`, `round_to_increment`, `SizingStage`,
  "DECLARED, NEVER INFERRED"). `runtime/pilot_quantity.py` converts a GBP notional to a venue
  quantity for the order path, through `research.cell_cost.listing_currency` and
  `testing.budget_estimator.cached_gbp_rate`. Both readers are reused here.
- `--check sizeIncrement`, `--check min_qty`, `--check board lot`, `--check fundable`: no module.
  `grep -rn "sizeIncrement"` over `adaptive_apex/`, `scripts/`, `tools/`: no reader. The only copy of
  the venue's units is the untracked live-tree read in step 5.
- `capital_framework.size_book` already drops members "one at a time — the furthest from economic
  first — and the rest re-solved to a fixed point". The unit check reuses that shape for its own
  reason rather than inventing another loop.

## Differential

- **G1: the framework does not read the route.** Evidence for: S-BG-7669 SIZED while
  `live_route.is_research_only("CHFSGD.FOREX")` is True. Evidence against: none.
- **G2: the framework does not convert GBP to a venue quantity.** Evidence for: HOLD-1308.HK-1d at
  GBP 153.91, one SEHK board lot of 1,000 at HK$ 41.5 is about GBP 4,100. Evidence against: none.
- **G3 (alternative): the defect is the venue read, not the framework.** If IBKR accepted odd lots for
  1308, the HK leg would be holdable and only the route half would be real. Separated by the research
  leg (does IBKR take an odd-lot opening order on SEHK?).
- **G4 (alternative): the defect is the order path, and the framework is a notional by design.** The
  docstring calls the size "what the forward stage judges", not an order. Against: the SESOI, the
  budget and the dial are all computed at it; a size that cannot exist cannot be judged at.
  Rejected on the consumers (R4 step 4).

G1 and G2 stand; G3 is settled by the research below; G4 is rejected.

## Gap

**What is missing:** (1) the framework never consults the recorded live-route absence before it gives
a leg a share of the book; (2) it never asks whether the GBP it deploys buys one unit the venue will
take to open a position.

**What the system does today in its absence:** a research-only leg and a leg below one venue unit
each take their ERC share of the GBP 10,000; their dial, SESOI and budget are computed at a position
that cannot exist; the legs that can trade are funded about a fifth below their share; the record
reads GBP 9,999.79 deployed.

## Classification

Against the delegation interval:
- **Money:** no capital moves. The framework records a size; the pilot path places orders and is
  unchanged (`t2_live_run.py`: "Nothing here places an order"). Every IBKR row is HOLDING_AT_T1.
- **A venue order:** none placed, none changed.
- **The universe or compliance:** the universe is unchanged. CHFSGD stays a research-only paper leg;
  only its framework size goes. G26 is applied, not re-opened.
- **A §51 / §46.3 amendment, an append-only rewrite, an external send:** none.
- **A new number in a decision path:** none. Each unit is the venue's own declared figure with its
  read cited; the drop rule is `size_book`'s own one-at-a-time shape. No threshold is chosen.

Not in the STOP interval. The register row names the owner "eng" and no ruling.

## Pre-mortem

Assume this fix failed in a month. Why?
- (a) A unit read as binding when the venue takes less (AAPL's 40). Every US leg would drop and the
  book would shrink to a handful. Guarded by the research: only a unit the venue enforces for an
  opening order is declared.
- (b) A unit missing for a leg that has one. The leg stays sized, as today, but the record says
  UNDECLARED, so the absence is visible and not read as a pass.
- (c) The FX conversion is wrong (pence, HKD). Guarded by reusing `cached_gbp_rate` and
  `listing_currency`, the readers the order path already relies on, and by a plant in HKD.
- (d) A dropped leg would have been fundable after others were dropped. Guarded by dropping one leg
  at a time, the smallest fraction of a unit first, and re-solving each time.
- (e) A consumer reads the new states wrongly. Guarded by keeping every consumer's existing branch:
  the new states are not SIZED and carry no `deployed_gbp`.

## Research

Question put to a research leg (2026-12-24): what IBKR's `sizeIncrement` means, and the smallest
opening order per market. Every IBKR domain returned HTTP 403 (Client Portal API reference, ibkb,
FAQ, .ie and .co.uk mirrors), as `research/R-F268-pilot-quantity.md` line 114 recorded the same day.

| Grade | Source | Finding | Scope |
|---|---|---|---|
| A | Cboe, Reg NMS round-lot enhancements FAQ, https://www.cboe.com/document/tech-spec/content/technical-specifications/cboe-regulation-nms-round-lots-enhancements-faq | tiered round lot: USD 0-250 is 100 shares, 250.01-1,000 is 40, 1,000.01-10,000 is 10; "Activation will take place on Monday, November 3, 2025" | US quoting unit. The read's AAPL 40, AZO 10, TJX 100 fit the tiers (prices not checked: derived from the pattern only) |
| A | SEC final rule, 89 FR 81620 (2024-10-08), https://www.govinfo.gov/content/pkg/FR-2024-10-08/html/2024-21867.htm | ARGUES THE OTHER WAY against reading the increment as a minimum: an odd lot is "an order for the purchase or sale of an NMS stock in an amount less than a round lot" | US: orders below a round lot exist; says nothing of IBKR |
| A | TSX, order types, https://tsx.com/en/trading/toronto-stock-exchange/order-types-and-features/order-types | "Orders with volume less than a standard trading unit are considered Odd Lot"; "Odd Lots only trade as All or None" | TSX accepts odd lots, so DOL.TO's 100 is not an opening minimum |
| A | HKEX market communication, 30 June 2026, https://www.hkex.com.hk/News/Market-Communications/2026/260630news?sc_lang=en | automatic odd-lot matching "considered to be launched earliest by the third quarter of 2027"; "The new board lot framework will be implemented in phases, starting 2 July 2026" | SEHK: below one board lot there is no automatic match today; the lot may change |
| A | HKMA, Linked Exchange Rate System, https://www.hkma.gov.hk/eng/key-functions/money/linked-exchange-rate-system/ (last revision 27 June 2024) | "the LERS ensures that the Hong Kong dollar exchange rate remains stable within a band of HK$7.75-7.85 to one US dollar" | the HKD bound used where no HKD rate is cached |
| B | IBKR TWS API ContractDetails, https://interactivebrokers.github.io/tws-api/classIBApi_1_1ContractDetails.html. Sells: brokerage | MinSize "Order's minimal size", SizeIncrement "Order's size increment", SuggestedSizeIncrement "Order's suggested size increment": three separate fields | TWS API, not the Client Portal; which one the Client Portal's `sizeIncrement` is, is unsourced |
| B | Stake, "minimum parcels", https://hellostake.com/au/blog/stake-updates/minimum-parcels. Sells: brokerage | "All opening buys are subject to a A$500 minimum order as determined by the ASX"; ARGUES THE OTHER WAY on the same page: "The MMP applies to all CHESS-sponsored trades" | ASX; whether IBKR is CHESS-sponsored is unsourced: NOT declared |
| C | docs.rs `ib` crate, Client Portal OpenAPI models | `sizeIncrement` carries no description | not leaned on |
| — | IBKR Client Portal contract-rules page; ibkb 4418; IBKR FAQs on odd lots, fractional shares, KRX. NOT USED: HTTP 403 on 2026-12-24; not cited for any finding | (would settle what `fraqTypes` admits and what IBKR takes on SEHK and ASX) | literature asked for through amos-assistant |

**Decided on:** A only. The SEHK board lot (A: no automatic odd-lot match) is declared. The US and
TSX `sizeIncrement` is not a minimum (A), so it is not declared. B shapes the record: the ASX parcel
is named as not declared. Nothing leans on C.

## Reconciliation

- **Code (what runs):** `deploy` sizes every priced, measured leg; `pilot_quantity` declares IBKR
  increments absent; `promotion_judge` refuses a routeless leg.
- **Vault (what was ruled):** G26 signs CHFSGD and MXNZAR research-only; the register row proposes
  the venue's `sizeIncrement` as the unit.
- **Research:** `sizeIncrement` is a round lot in the US (a quoting unit), and the venue read lists
  fractional order types for US, Euronext, LSE, SIX and TSX listings.

They disagree in two places, and each has a cause. The code and the ruling disagree on the route
because of **an unbuilt intent**: G26 was wired into the judge, never into the framework. The row and
the research disagree on the unit because of **an assumption the research overturns**: the row read
`sizeIncrement` as the smallest tradable quantity. On the 1308.HK and route halves the row stands.
On ASML ("about 0.13 of a share") it is not established: the read lists fractional order types for
ASML, and what they admit is unsourced.

## Measurement

Measured on this tree's stores (the live tree's `data/tester/t2_status.json`, as of 2026-12-24, and
`audit/venue_reads/ibkr_contract_details_2026-12-10.json`). Derived from data:
- S-BG-7669 CHFSGD.FOREX SIZED GBP 1,838.47 (18.4% of the IBKR book of GBP 9,999.79); HOLD-1308.HK-1d
  SIZED GBP 153.91; HOLD-ASML.AS-1d SIZED GBP 132.50.
- The read: SEHK 1308 `sizeIncrement` 1000, `fraqTypes` [], `fraqInt` 0; BHP.AU and PME.AU
  `sizeIncrement` 1, `fraqTypes` []; every US, Euronext, LSE, SIX and TSX leg has `fraqTypes` listing
  eight order types and `fraqInt` 4; 005930.KO, 009150.KO and the three fx crosses carry no conid.
- The live cache carries no HKD rate (`cached_gbp_rate("HKD", ...)` is None on 2026-12-24); EUR, AUD,
  USD and ZAR rates are dated 2026-12-08.

**Simulation leg:** scripts/mc_cl1379_unit_feasibility.py

**Agreement:** before the gate runs, the measurement and the research agree that CHFSGD has no route and
that 1308.HK's share is below one SEHK board lot (GBP 153.91 against about GBP 4,000 a lot). They
DISAGREE with the row on the unit: the row's `sizeIncrement` would refuse AAPL at 40 shares, which
the SEC rule says is a quoting unit. The gate's results are appended below the pre-registration.

## What the live book would read

`research/data/R-CL1379/live_unit_readings_2026-12-24.txt` holds the shipped `unit_reading`, run
read-only on the live tree's cache against the shares recorded in `t2_status.json` on 2026-12-24.
HOLD-1308.HK-1d buys 0.0357 of one SEHK lot (one lot is GBP 4,317.26, priced through the HKMA band's
weak side, because no HKD rate is cached). BHP.AU buys 12 shares and PME.AU 1.40 (1 held). The
other 30 HOLD legs read UNDECLARED, by name. The live book's next T2 cycle drops S-BG-7669 (route) and
HOLD-1308.HK-1d (unit), and re-solves the IBKR book over the rest. Every remaining IBKR leg's deployed
share rises, so its dial, SESOI and budget move with it. That is the correction the row asks for, and
it is why the contract names the Kraken book as what must not move.

## Break-test before adopting

- reused holdout: none, since nothing is fitted.
- hindsight labels: none. A unit is the venue's own read or a sourced lot, fixed before any book is
  solved.
- small N per cell: the declared table has 3 rows. That is a deliberate limit, not a sample: the
  rest is UNDECLARED by name. The gate draws 120 worlds a seed over every unit class.
- uncounted trials: two shapes were tried. The first read `sizeIncrement` as the unit (the row's
  proposal); it was dropped on the SEC and TSX sources before any code ran. The second is shipped.
- cost differences: none charged. The dial is resolved at the deployed size exactly as before, for
  the legs that remain.
- a settled ruling it re-opens: none. G26 is applied, not re-read. R-F02-6 (risk-only sizing) is kept:
  the unit check reads no cost and no capture. R-ECON-1's economic solve now runs over the fundable
  legs only, the set the risk-only solve kept.
- an existing module it duplicates: none. `live_route`, `listing_currency`, `cached_gbp_rate` and
  `size_book` are reused. `runtime/sizing.round_to_increment` rounds an ORDER's quantity at the order
  path. `venue_units.held_units` reads whether a book SHARE is one unit. The two meet at the same venue
  fact. `pilot_quantity` still declares IBKR increments absent; the new table could feed it, and that
  is left to its owner (F268) and named in the hand-off.

## What the mechanism does that the check does not require

The row's check is "a leg that cannot be held takes no ERC share". The mechanism also:
(1) re-solves one leg at a time, so a leg that another leg's drop would fund is never lost (G4);
(2) writes every SIZED leg's venue quantity: units, the quantity held whole and its GBP, or the reason
it cannot be read (UNDECLARED or UNMEASURED, never read as a pass);
(3) prices a pegged currency with no cached rate from its published band, on the side that can only
fund; and (4) refuses the row's own proposed reading of `sizeIncrement`, which would have dropped
every US leg.

## Contract

`scripts/fix_loop.py` diagnose, contract and prove refuse CL-1379 as not a live queue row, as they
did for CL-1093, CL-1148 and CL-1149, so the contract is stated here and scored at the close.
- **Goes quiet, by the first T2 cycle after adoption:** in `data/tester/t2_status.json`, no IBKR
  strategy whose instrument `live_route.is_research_only` holds reads `deployment.state` SIZED
  (today: S-BG-7669), and no SIZED leg reads a MEASURED `venue_quantity` below one unit (today:
  HOLD-1308.HK-1d, which reads NOT_FUNDABLE_AT_FRAMEWORK_SIZE).
- **Must not move:** the Kraken venue's book and records (no Kraken listing is declared and no
  Kraken instrument is route-absent); every T2 row's `state` (all HOLDING_AT_T1/VOID/DEMOTED today);
  the pilot order path (`t2_live_run`'s pilot and `pilot_quantity` are not touched).
- **Moves by design:** the remaining IBKR legs' `deployed_gbp`, and with it their dial, SESOI and
  budget, as the book is re-solved without the two legs.
- **By:** 2026-12-31.

## Simulation pre-registration

Committed before either pre-registered seed is run. The gate is `scripts/mc_cl1379_unit_feasibility.py`
and its `R24` literal governs: G1-G5 green, `--plant-no-route` MUST breach G2, `--plant-no-unit` MUST
breach G1. Seeds: fixed 1379 and fresh 20261224, 120 worlds each, 3-14 legs a world, drawn from 14
IBKR listings with a random opening unit (none, 1, 10, 100, 1000) and a 12% chance of a route absence
per leg; one world in five is bare (nothing declared, no absence) for G5. Prices log-uniform on 1 to
1,500 in the listing currency (chosen a priori to put one unit on both sides of a typical book
share). HKD has no fx file in the world, so the HKMA band prices every 1308.HK leg.

Disclosed before the run: a mechanics smoke on seed 1 (with fixed 1379), 8 worlds, was GREEN; both
plants breached their target. Under each plant **G3 also breaches**, because G3's re-deploy runs the
unplanted shipped path; G3 is a consistency check of the shipped path, so a planted book differing
from it is expected and is not counted for or against the plants.

## Simulation results (run after the pre-registration landed in 8e22bdc56)

`research/data/R-CL1379/gate_run.txt`; records `artifacts/R-CL1379/gate.json`, `plant_no_route.json`,
`plant_no_unit.json`.
- Seeds 1379 and fresh 20261224, 120 worlds each: G1-G5 all 0. **GREEN.** States: 708 / 741 SIZED,
  101 / 88 NOT_ROUTABLE, 195 / 223 NOT_FUNDABLE; mean drops a world 1.63 / 1.86; the HKMA band
  priced 33 / 25 sized legs.
- `--plant-no-route`: G2 breached, 68 / 61 (its target). G3 55 / 45 and G4 6 / 6 also breach,
  because both re-deploy on the unplanted shipped path. G3 was disclosed before the run. **G4 under
  this plant was NOT disclosed**: its re-deploy re-admits a routeless leg that the planted book had
  sized, so a dropped leg reads fundable on return. Recorded here, not counted for the plant.
- `--plant-no-unit`: G1 breached, 216 / 240 (its target). G3 77 / 86 also breaches, as disclosed.

Scenario check against the research: SEHK board lot (worlds with unit 1000, and 1308.HK through the
band), whole shares (unit 1), US round lots (never declared, so 1308-style drops never touch them:
G5's bare worlds size every leg), route absence (12% per leg). The ASX parcel and fractional order
types are not simulated, because neither is declared; that is the research's open question, not a
scenario the gate misses.

**Agreement (after the gate):** the code, the measurement and the simulation agree. The two legs the
live book cannot hold drop, the rest are re-solved, and no leg that a drop would fund is lost. They
disagree with the register row only on the unit reading (`sizeIncrement`), where the A sources win.

### Break test F317-FRAMEWORK-UNIT-FEASIBILITY#1
- attack the check's own claim :: `scripts/mc_cl1379_unit_feasibility.py` G4 re-adds every dropped leg alone to the final book and re-solves; 0 fundable on return over 240 worlds (`artifacts/R-CL1379/gate.json`)
- include files I did not write :: `research/data/R-CL1379/focused.txt`: the direct tests of each changed path, 141 collected, 140 passed, the 1 red (`tests/test_decline_staleness.py`, not mine) caught my arrival and was fixed
- vary the world size :: `scripts/mc_cl1379_unit_feasibility.py` draws 3 to 14 legs a world, 120 worlds a seed, two seeds (`research/data/R-CL1379/gate_run.txt`)
- try the obvious fix and show it is wrong :: the row's own fix (`sizeIncrement` as the unit) would read AAPL at 40 shares; `research/data/R-CL1379/live_unit_readings_2026-12-24.txt` and the note's Research table (SEC 89 FR 81620) show it is a round lot, so it was dropped before any code ran
- run it where I did not write the tests :: NOT PERFORMED (run only in wt-A6; the close's linked tree runs it at check T)
- reproduce on the unchanged code first :: `research/data/R-CL1379/plants_on_head_818a4124c.txt` (5 RED on 818a4124c)
- walk it on the AST, not on a string :: NOT PERFORMED. The unit check reads declared figures, not source text; the route check calls `live_route.live_route_absent_reason`, the judge's own reader
