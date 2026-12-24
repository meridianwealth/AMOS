# R-F268 — a GBP pilot is sent as a quantity in the listing's own currency and unit (F268 / CL-1118, CL-1260)

Session A3, worktree wt-A3, 2026-12-24. Hand: F268-LIVE-ORDER-PATH-RESIDUE (batch
B-2026-12-18, Hussain "approved"). CL-1118 and CL-1260 both read `Needs a ruling: no`, owner
eng. CL-1260 is the same defect as CL-1118 on the second sender, and is built in the same act so
that neither sender is left wrong. Base e1057069.

## 1. Route (R4)

**The claim, with file and quote.** `scripts/t2_live_run.py` `_live_order_held`, at base:
*"qty = notional_gbp / price  # GBP~USD 1:1 a priori, conservative"*. `scripts/loop_bars.py`
`_live_sender`: *"bo.order_request(it, float(notional) / float(px), sess)"*, where `px` is the
broker close in the instrument's own quote unit. Neither `bar_orders.order_request` nor
`LiveOrderRouter.build_entry_order` converts or rounds; each passes `float(quantity)` on.

**The step that answered: step 2 (the failing thing's own docstring), with step 4 (the
consumer).** The T2 line names its own basis as *"a priori"*, and `runtime/account_cash.py`, the
consumer of the same product, says: *"The cost is `quantity x sizing price` ... under their
existing 1:1 a priori ... The conversion is CL-1118's, and it changes both sides together."*
Clause (c) of R4 applies: "a priori" declares no measurement and places no bound on the error.
The error is measured in section 8: 100x for a pence line.

## 2. Differential

* **G1: one sizing function both senders call**, converting GBP to the listing currency at the
  cached cross, applying the listing's declared price unit, and rounding through the existing
  `runtime/sizing.SizingStage` where the venue declares an increment. **Chosen.**
* G2: convert inside `LiveOrderRouter.build_entry_order`. The router is handed a quantity and
  has no price, currency or decision day, and its exit path (CL-1180) must never be converted
  (an exit sells what the entry filled). Rejected: it would put a decision in the transmit layer
  (`sizing.py`: *"`execution/` prices or transmits an order that already exists"*).
* G3: size in USD everywhere (the venue's base for most lines) and let the account convert. It
  leaves pence lines wrong by 100x and HKD by about 10x. Rejected.

The evidence that separates them: the router's own signature carries no price or day, and
`sizing.py`'s module note puts the decision in `runtime/`.

## 3. Gap (R3)

**Missing:** a conversion from the pilot's GBP notional to a quantity in the listing's currency
and price unit, and a rounding to the venue's volume increment. **Today:** both senders divide
GBP by a price in the venue's own unit. A pence line gets 1/100 of the pilot, a USD line about
0.77 of it, an HKD line about a tenth. CL-1501's cash check compares that product with cash in
another currency under the same 1:1.

**What the mechanism does that the check does not require:**
* One module (`adaptive_apex/runtime/pilot_quantity.py`) serves both senders. Neither keeps a
  copy.
* Every figure the size stands on goes on the order's SUBMIT_INTENT (`sizing`): currency and its
  basis, price unit and its basis, the cross, its date and its age in days, the unrounded and
  rounded quantity, and the increments with their source. The bar loop's intent carried no
  quantity at all before. It now carries it.
* A listing in a currency quoted in a minor unit (pence, cents, agorot) with no declared factor
  is REFUSED, never guessed. A missing cross is REFUSED, never 1:1.
* Kraken's declared volume rules (`AssetPairs`) are read by the adapter (`volume_increments`) and
  applied always DOWN. A size below `ordermin`, or below `costmin` at the order's price, is
  SKIPPED, never inflated.
* CL-1501's cash check is given the cost in the cash's own currency: the quote asset on Kraken,
  GBP on IBKR.

## 4. Classification

The change sizes the pilot the envelope already rules (GBP 25, `t2_envelope_v1`). It does not
change the notional, the venue, the instrument set or the envelope's caps. It does change the
quantity sent: a USD line's order grows from about USD 25 to about GBP 25, which is what the
envelope means. Every other change is a refusal. **No new number:**
* The cross is the estate's existing reader (`budget_estimator.cached_gbp_rate`, used by
  CL-1185 and CL-1192 as ruled, addendum 1809).
* The pence factors are the registry's own (`cost_registry.PRICE_UNITS_PER_LISTING_UNIT`,
  derived from the account's IBKR what-ifs).
* The increments are the venue's.

`MINOR_UNIT_CURRENCIES` is a refusal list, chosen a priori, and can only make a sender refuse.
**Deliberately NOT applied:** `sizing.MAX_FX_RATE_AGE_DAYS` (one day, *"PROVISIONAL and
UNMEASURED"*). Applying a staleness bound to the live path would be a new number in a decision
path, so it is not chosen here. The age is recorded on every order instead, and the cache's
staleness is logged as a LEFTOVER (section 11). Same class as CL-1501, CL-1168 and CL-1187.
**Not parked.**

## 5. Pre-mortem

Assume this failed in a month. Why?
* **A line quoted in pence that is not in the factor table** is refused (DPLM.LSE today). That
  is intended. Each line is added from a measured what-if, as ISUS and SGLN were.
* **A GBP line quoted in POUNDS** (some LSE ETFs) with no declared factor is also refused. It
  cannot be told apart from pence by its price.
* **A stale cross.** GBPUSD's daily cache last reads 2026-12-08 (section 8). A rate 16 days old
  mis-sizes by the cross's drift over 16 days: about 2% (one sd) at GBPUSD's daily volatility
  (a priori, roughly 0.5%/day x sqrt 16). That is small against the 23% (USD) to 100x (pence)
  error it replaces, and it is recorded on every order.
* **IBKR has no declared increment** in our adapter, so an IBKR quantity is not rounded. A
  fractional quantity the venue cannot take is refused by IBKR and journalled SUBMIT_REFUSED
  (CL-1335). The risk is the row's own: wrong evidence, not capital. Logged as a LEFTOVER.
* **A Kraken `lot_multiplier` other than 1** would change the volume unit. It refuses by name.

## 6. Research, graded

| Grade | Source | Quote | Bears on |
|---|---|---|---|
| B | Kraken, "Get Tradable Asset Pairs" (`/public/AssetPairs`), docs.kraken.com/api-reference/market-data/get-tradable-asset-pairs.md (Kraken sells the exchange service) | `lot_decimals`: *"Number of decimal places for volume (base asset terms)"*; `lot_multiplier`: *"Amount to multiply lot volume by to get currency volume"*; `ordermin`: *"Minimum order size (in terms of base currency)"*; `costmin`: *"Minimum order cost (in terms of quote currency)"*; `lot`: *"Volume lot size"*, `deprecated: true` | Kraken's volume increment is 10^-lot_decimals in the base asset; the minimum is the larger of ordermin and costmin / price |

**Read depth (addendum 1833):** read WHOLE by this session, 2026-12-24, from the raw markdown the
docs serve (curl, 15,293 bytes, sha256 prefix `7f999be9fe94`). Every quote above was found
verbatim in it.

**Argues the other way:** the same page. `lot` (*"Volume lot size"*) is marked deprecated, which
shows the venue has changed how it states increments before. So a reader keyed on field names
can go stale silently. The adapter reads `lot_decimals` and returns None (no rounding, said on
the record) where it is absent, rather than read zero decimals. **Our own record argues the other
way on pence:** `compliance/instrument_screening.py` records ISUS as *"the GBX line of ISDU's
fund"*. ISDU is the same fund's USD line on the same exchange, so the `.LSE` suffix does not fix
the unit. That is why the factor is declared per line and never parsed off the ticker.

**NOT USED:** IBKR's Client Portal contract-rules field definitions (`sizeIncrement`). The IBKR
API page returned HTTP 403 to this session (`interactivebrokers.com/campus/ibkr-api-page/cpapi-v1/`,
2026-12-24), as under CL-1501. ISO 4217's page returned 403. A general encyclopedia page on pence
was fetched and is NOT USED (grade C, never leaned on).

## 7. Reconciliation

* **Code:** a sizing stage with rounding and FX (`runtime/sizing.py`) built with *"zero
  producers"* on the live path, and two senders each holding the 1:1 a priori. This is an
  unbuilt intent. `sizing.py`'s own module note names the live order path as *"named follow-on
  work"*.
* **Vault:** CL-1118 and CL-1260 measure the error. CL-1185's fix (F68, addendum 1809 era)
  retired the same 1:1 on the status row and left the order line, *"a venue-order line, outside
  this build"* (`t2_live_run.py`, its dated note at `GBP_USD_A_PRIORI`).
* **Research:** the venue declares its increments. Our own what-ifs declare the pence factors.

They agree on the conversion. **One place they disagree** is the FX staleness bound. The code
has one (one day, provisional), the vault has none on the ruled readers (CL-1185, CL-1192 read
"on or before"), and our store shows a weekday cache whose Friday-to-Monday gap is 3 days and
whose GBPUSD is 16 days old. The cause is an unmeasured provisional figure meeting a store that
is not refreshed. The live path follows the ruled readers: no bound, the age recorded.

## 8. Own measurement

Derived from data, live tree, read-only, 2026-12-24, by `pilot_quantity` over every
instrument in `data/tester/t2_status.json` (49 rows; 38 instruments: the HOLD- legs at their
latest `t1_state.jsonl` hold_px, plus the row's named lines), decision day 2026-12-23, the live
`data/cache`. Output: `research/data/R-F268-pilot-quantity/live_book_measured_2026-12-24.txt`.
* **35 of 38 size.** AAPL.US at USD 338.51: GBP 25 -> USD 32.46 -> 0.0959 shares (cost check
  GBP 25.00). BTC-USD.CC at 77,832: 0.000417 BTC (USD 32.46). The base sent 0.0739 AAPL shares
  (USD 25, about GBP 19.3).
* **3 refuse by name:** 005930.KO (no KRW cross cached), 1308.HK (no HKD cross cached), DPLM.LSE
  (GBP listing, no declared price unit).
* **Every cross is 15 to 16 days old**, because each is dated by the older of its two USD legs
  and the GBP leg is stale. `GBPUSD_FOREX_daily.csv` last row is 2026-12-08 (file mtime
  2026-12-08 06:14), `CADUSD` 2026-12-08 and `AUDUSD` 2026-12-07, while `EURUSD` reads
  2026-12-22 and `USDCAD` 2026-12-23. The reader takes `{CCY}USD` before `USD{CCY}`, so a fresh
  `USDCAD` sits behind a stale `CADUSD`. Weekday rows only: the gap from 2026-10-23 (Fri) to
  2026-10-26 (Mon) is 3 days.

## 9. Simulation leg

**Simulation leg (planted run):** tests/test_f268_pilot_quantity.py, 15 collected. On HEAD
e1057069's code (exported by `git archive`, the new test copied in), 12 plants RED, the two
sender twins GREEN, and the new module's own twin RED (the module is absent there)
(`research/data/R-F268-pilot-quantity/plants_on_head_e1057069.txt`). After the build, 15 passed.
No ruled figure, threshold or policy moves, so no `scripts/mc_` gate is owed. The conversion is
arithmetic on declared inputs, and the plants check it exactly.

## 10. Break-test

* Holdout, labels, N, trials: none apply; nothing is fitted.
* **Cost differences:** the cost registry prices a USD line at its deployed size in USD at the
  cached cross (CL-1185). The live order is now the same size, so the evidence the pilot gathers
  is at the size the cost was priced at. Before, it was 0.77 of that size.
* **A settled ruling re-opened:** none. Envelope v1's GBP 25 stands, and is now what is sent.
  R-CL1510-1's band and CL-1372's higher-of price are untouched: the price is still
  `_bounded_sizing`'s.
* **A module duplicated:** none. `SizingStage`, `cached_gbp_rate`, `listing_currency` and
  `PRICE_UNITS_PER_LISTING_UNIT` are called, never restated. The Kraken read sits beside
  `dust_floor`, which reads the same `AssetPairs` answer for `ordermin`.
* **Found by the break-test and fixed:** the first build's minor-unit refusal caught
  CHFZAR.FOREX, a rate quoted in rand per franc. A pair's rate is in the major unit, so `.FOREX`
  and `.CC` are exempt (twin `..._an_fx_cross_in_a_minor_unit_currency_...`).
* **Worlds amended, criteria unchanged:** every sender world had no fx cache and now refuses. Each
  is given the crosses it needs AT PARITY (1.0), by dated note, so every quantity it asserts is
  unchanged. Collected before and after:
  * `tests/test_cl1510_order_edge_refusal.py`: 13 and 13.
  * `tests/test_cl536_t2_unknown_order.py`: 20 and 20.
  * `tests/test_f268_account_cash.py`: 9 and 9 (its T2 world and two bar-loop worlds).
  * `tests/test_f268_pilot_book.py`: 13 and 13.
  * `tests/test_f268_quote_grade_and_collar.py`: 18 and 18.
  * `tests/test_f268_venue_symbol_and_price.py`: 7 and 7.
  * `tests/test_f132_t2_reads_and_journal.py`: 45 and 45. This covers its `_order` world, and
    `scripts/mc_f132_t2_reads_and_journal.py` `order_world`. The gate world answers the cross
    reader in memory, at parity and dated the decision day, so it writes no file: the commit
    route refuses a new in-place writer in a gate.

  All pass, every plant included.

## 11. LEFTOVERS (to log through the door)

* Some legs of the daily fx cache are not refreshed. GBPUSD, CADUSD and AUDUSD last read
  2026-12-07/08, while EURUSD, USDCAD, EURGBP and CHFGBP read 2026-12-22/23. `cached_gbp_rate`
  prefers the stale `CADUSD` over the fresh `USDCAD`. Every live order is sized on a 16-day-old
  cross.
* No IBKR volume increment is read: `live_ibkr_adapter` declares none, so an IBKR quantity is not
  rounded (contract rules `sizeIncrement` unread; the API page refused this session).
* No KRW or HKD cross is cached, so 005930.KO and 1308.HK are refused. Log it if those lines are
  to trade.

**Agreement:** the code's unbuilt sizing stage, the vault's measured error and CL-1185's
retired 1:1, and the venue's declared increments agree on the conversion. They DISAGREE on FX
staleness: the code's provisional one-day bound against the ruled readers' "on or before" and a
store 16 days stale. The live path follows the ruled readers, records the age, and logs the
store.
