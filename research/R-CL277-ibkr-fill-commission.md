# R-CL277 — an IBKR fill's commission, read and put in the price's unit (F79-VENUE-FILL-FIELDS)

Session A5, worktree wt-A5, 2026-11-13, HEAD f9ac0f81. Row CL-277 (vault
`05-build/open-items.md`). Tests: `tests/test_cl277_ibkr_fill_fee.py`.

## 1. Route (R4)

**The claim, with its file and quote.** `adaptive_apex/execution/live_ibkr_adapter.py`,
`normalize_ibkr_order`: *"`fee`: None, `fee_why`: IBKR's status carries no
commission; each execution's `commission` is carried raw on `executions` —
CL-277 (F79) owns the cost"*. The consumer, `adaptive_apex/testing/
exchange_rate_wire.py` `_row_cost`: *"the venue reported no fee for the fill"*.

| Step | What it returned |
|---|---|
| 1 our own cached data | `data/health/ibkr_cost_previews.jsonl` (the account's own what-ifs) states the commission WITH a currency per listing — and the price at 1/100 of it on LSE lines (§3). `STRATEGY_HISTORY.md` §32: the one real IBKR round trip filled ISUS at 7681.00 GBX. No stored IBKR trades row anywhere (`grep -rl '"commission"' data artifacts`: previews, per-instrument cost, the ISUS what-if, paper decisions — no execution). |
| 2 the docstring | The adapter's own block (CL-228) names the gap and hands it to CL-277. |
| 3 provenance and scope | The register row, measured 2026-10-15 by the CL-276 fold. |
| 4 who consumes | `exchange_rate_wire.live_costs` → `live_shortfalls`, T2's venue fidelity reading and T-R8. The fill block it reads is written by `scripts/t2_live_run.py` `_fill_block`, from `get_order_status` in BOTH of T2's reads (`_await_fill` and the settlement re-read). |
| 5 the store | `data/tester/live_orders.jsonl`: no IBKR live row has been sent (R-CL-21), so no stored row shows the gap. |
| 6 the ledger | Addendum 744 (CL-276 defines the cost; CL-277 logged), 750 (CL-228 carries `commission_raw`). |

**Answered at step 4, and SHARPER than the row:** the row says the adapter
"reads no commission". On this tree `sync_order` does read each execution's
commission, raw — but T2 never calls `sync_order`. T2 calls
`get_order_status`, which normalises with NO executions, so the fee is None by
construction on both of T2's paths.

## 2. Differential

1. **The adapter never sums the commission** (the row's reading). Separates:
   `normalize_ibkr_order` sets `fee: None` unconditionally — confirmed.
2. **T2 reads the wrong method** (`get_order_status`, not `sync_order`).
   Separates: `_await_fill` and the settlement both call `get_order_status`;
   even a summing normaliser would get `executions=None` there — confirmed.
3. **A unit gap the row does not name**: `realised_fill_cost` takes the fee
   in the PRICE's unit (*"fee in the quote ccy"*). IBKR prices LSE in pence and
   charges in pounds. Separates: §3's measurement — confirmed. **A fix of (1)
   and (2) alone would have priced every LSE fill's explicit cost 100x too
   cheap** (3.9 bps for §32's GBP 3.00 on GBP 76.81, against the 391 bps
   §32 itself records), which is worse than the gap: a wrong number where
   there was a counted absence.

All three are real; the gap is their union.

## 3. Own measurement (derived from data)

`data/health/ibkr_cost_previews.jsonl`, the venue's own priced amount
(`"10.02 GBP (0.1673 Shares)"`) against the row's `last_price`:

| Symbol | Commission currency stated | price x qty / priced amount | rows |
|---|---|---|---|
| ISUS | GBP | 99.709 .. 99.845 | 5 |
| SGLN.LSE | GBP | 99.812 | 1 |
| AMD.US | USD | 1.001 | 4 |

The residual from 100 and 1 is the venue pricing at the ask, not the last.
So on this GBP-base cash account the commission is stated in the LISTING
currency, and the LSE lines' price is in hundredths of it. §32's fill
(7681.00 for a GBP 76.81 trade) agrees.

## 4. Research, graded

| Grade | Source | Finding |
|---|---|---|
| A | IBKR, *IB REST API* OpenAPI v2.41.0 (`api.ibkr.com/gw/api/v3/api-docs`, fetched 2026-11-13, sha256 d4a5d6659a1114bd…) | `GET /iserver/account/trades`: `commission` (string) *"Commissions incurred by the execution. May also include"* — the sentence is cut off in the spec itself; **no field states the commission's currency**; `sec_type` *"IB asset class identifier"*; parameter `days` *"up to a maximum of 7. If omitted, only the current day's executions will be returned"*. The example's `net_amount` 961.3 = 5 x 192.26: gross, not net of commission. |
| A | IBKR, *commissions-stocks-europe.php* (fetched 2026-11-13; one page carries every region) | Tiered and fixed schedules each carry a **"Minimum per order"** and a "Maximum per order", and are quoted per currency ("CAD Denominated", "USD Denominated"). A minimum per ORDER means an order's commission is known only once the order is complete. |
| A (the other way) | IBKR, TWS API *Executions and Commissions* (`interactivebrokers.github.io/tws-api/executions_commissions.html`) | The TWS API's `CommissionReport` carries `Currency` beside `Commission`, per execution: **the venue does not treat the commission's currency as implied**. So the listing-currency reading is our measurement on this account (§3), not a venue rule, and is scoped to what was measured (stocks). |
| D | CL-330 (memory and `account_conversion.py`) | IBKR's fx is charged in USD (max(USD 2.00, 0.20 bps)), so the listing-currency reading does NOT hold for `CASH`. |

Nothing at C was used.

## 5. Gap (R3)

**What is missing:** a reading of an IBKR fill's commission, as one number in
the unit `realised_fill_cost` takes, on the read T2 actually makes.
**What the system does today in its absence:** every IBKR fill reaches
`live_costs` with `fee` None and is counted as "the venue reported no fee for
the fill" — so IBKR strategies get no venue fidelity reading and no T-R8
observation, and the count does not say why.

## 6. Classification

Engineering. No money, no venue order, no universe or compliance change, no
§51/§46.3 amendment, no append-only rewrite, no external send. **No new number
in a decision path:** the price-unit factors (100, 1) are definitions DERIVED
FROM DATA (§3), and the 7-day look-back is the venue's own bound. The cost
formula is CL-276's, unchanged. Not parked.

## 7. Pre-mortem — "this fix failed in a month: why?"

1. **An LSE line traded with no unit declared** → its fee is withheld with a
   reason naming the table; counted, never 100x wrong. Accepted.
2. **IBKR revises a commission after the order completes** (late exchange
   fees) → our read is the commission as of the read. The settlement re-read
   is the latest read T2 makes. Stated as a limit.
3. **An order filling across days, settled after the 7-day bound** → the
   executions read cover less than the fill → withheld. Accepted.
4. **A future IBKR account with a non-GBP base** → the listing-currency
   reading was measured on this account only; a new account's what-ifs must
   be re-read. Stated as a limit.
5. **The `sec_type` field absent on a real row** → withheld (strict). The
   spec lists it; a real row will settle it.

## 8. Reconciliation

- **Code** carried the commission raw and never summed it, and T2 read the one
  method that never saw executions.
- **Vault** (the CL-277 row) named the unread commission, not the read T2
  makes, nor the unit.
- **Research** says the venue never states the commission's currency on this
  endpoint and charges per order.
- **Why they disagree:** an unbuilt intent (CL-228 left the fee to CL-277 by
  name) plus a row written before T2's read path was traced. No document is
  stale; the row is narrower than the gap.

## 9. Simulation leg

No figure, threshold or policy dial moves, so no `scripts/mc_` gate. The
mechanism is all-or-nothing: it reads a whole commission or withholds it with
a reason. Every withholding branch is a planted case in
`tests/test_cl277_ibkr_fill_fee.py`: not terminal, executions short of the
fill, no commission, an unreadable commission, not a stock, no executions, a
failed trades read, and an undeclared unit. The research scenarios (§4's
per-order minimum, the absent currency, fx in USD) each map to one of these.

## 10. Break-test (the seven items)

- **Reused holdout, hindsight labels, small N per cell, uncounted trials:**
  not applicable. Nothing is fitted or selected.
- **Cost differences:** this IS the cost. The 100x unit trap was found here
  and fixed, not passed on.
- **A settled ruling it re-opens:** none. It applies CL-276's definition and
  CL-330's fx finding as they stand.
- **An existing module it duplicates:** `connectors/venue_telemetry.py`
  `normalise_ibkr` reads `commission` into `VenueFill.fee` for Phase 6
  telemetry. A different consumer, and it divides nothing by a price. It has
  the same latent unit question for any bps it derives (`observed_cost_bps`).
  Logged as a LEFTOVER, not changed here. `execution/venue_fee_measure.py`
  (Y08) compares PREVIEW fees in money for the same reason. That is the
  precedent this build follows, on fills.

## 11. Agreement

**Agreement:** all three legs agree that IBKR states the commission without
its currency on this endpoint. The code passed it through raw; the venue's
own what-ifs show it is in the listing currency, at 100 price units to the
pound on LSE. **Where they disagree:** the TWS API states a currency per
report, so the listing-currency reading is ours (D), measured on stocks on
this account. The build scopes the read to exactly that, and withholds
everything else with its reason.
