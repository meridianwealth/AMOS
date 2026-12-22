# R-CL1119-1: Kraken's defensive cap `MAX_QUANTITY_BTC = 0.001` — keep, replace, or remove?

Session A3, worktree wt-A3, 2026-12-22. F268 / CL-1119 (`Needs a ruling: no` in its cell, owner
eng). The cap is a NUMBER on the live order path. Its own comment calls it a probe-era cap to be
raised *"deliberately once execution is validated"*. Changing it is a kept kind (FIX_DRILL step 6;
`provisional_build` refuses live-order rows), so it goes to Hussain READY by the four steps and is
not built first.

**The row.** `adaptive_apex/execution/live_kraken_adapter.py` `submit_order`:
`MAX_QUANTITY_BTC = 0.001`; `if quantity > MAX_QUANTITY_BTC: raise ValueError(...)`, for every pair,
in base units (audit V-204).

## 1. Step 1: each option broken alone on our stores

**Four-step: step 1 of 4**

**Measured on our stores** (live tree, 2026-12-22):
* `data/cache/BTC-USD_CC_daily.csv`, last 365 closes (2025-12-23 to 2026-12-22): the cap is worth
  0.001 x price = **43.02 to 96.93 USD per order, median 72.71**.
* `data/tester/t2_envelope_v1.json` (ruled 2026-09-03, addendum 183): pilot notional GBP 25, 40
  pilots, ceiling GBP 1,000. At the year's lowest close, a GBP 25 pilot is 0.000581 BTC (at the 1:1
  a priori both senders use). That is under the cap with a margin of 1.7x; the cap would refuse the
  pilot only below a price of 25,000.
* `_ALLOWED_SYMBOLS = {"BTC-USD", "BTC-GBP"}`: no non-BTC pair can reach the cap. The allowlist
  refuses it first.
* The weekly probe sends GBP 10 (`crypto_probe_run.NOTIONAL_GBP`), under the cap.
* **So today the cap binds no ruled order.** It binds only an order above roughly 43-97 USD, which
  no ruled path sends. The row's "refuses every pair priced below 25,000" and "at GBP 10,000 it
  refuses BTC" are true, but of sizes and pairs nothing is ruled to send.

**The options, each broken alone:**
* **O1 remove the cap.** It removes the adapter's only size bound. CL-1168's pilot book and
  CL-1501's cash check live in the two SENDERS; any other caller of `submit_order` (the probe, an
  ad hoc script) would have no size bound at all. Broken: a defence-in-depth loss with nothing
  gained today, because no ruled order is refused.
* **O2 replace it with a quote-notional cap at the envelope's ceiling (GBP 1,000 under the 1:1).**
  It adds no new number, but the ceiling is a BOOK cap. Used per order, it lets one order be 40
  pilots. It loosens today's bound about 10-23x, before any deployment size is ruled. Broken: it
  grants size no ruling has given.
* **O3 per-pair base caps.** These are new numbers, for pairs the allowlist already refuses.
  Broken: they solve nothing today and need a ruling per number.
* **O4 keep 0.001 BTC until a deployment size above the pilot is ruled, and make the refusal say
  so.** It binds no ruled order (measured above). It fails only if BTC falls below 25,000 (it fell
  to 43,020 at the year's low), or when a larger size is ruled. Survives today, with its trigger
  named.

## 2. Step 2: the sources, graded and quoted from full text

**Four-step: step 2 of 4**

| Grade | Source | Quote | Bears on |
|---|---|---|---|
| B | Kraken, "Get Tradable Asset Pairs" (`/public/AssetPairs`), docs.kraken.com/api-reference/market-data/get-tradable-asset-pairs.md (Kraken sells the exchange service) | `ordermin`: *"Minimum order size (in terms of base currency)"*; `costmin`: *"Minimum order cost (in terms of quote currency)"*; `long_position_limit`: *"Maximum long margin position size (in terms of base currency)"*; the example `XXBTZUSD` carries `ordermin: '0.0001'`, `costmin: '0.5'` | the venue publishes a FLOOR per pair and a ceiling only for MARGIN positions; a spot order has no venue ceiling, so any spot cap is ours alone |
| B | Kraken, "Error messages", docs.kraken.com/exchange/guides/general/errors.md (same seller) | `EOrder:Insufficient funds`: *"The account does not have enough available balance to place this order (for the quote currency on buys, base currency on sells)"* | ARGUES THE OTHER WAY (for O1): the venue itself bounds a spot order by funds, and CL-1501 now checks cash before the send |

**Read depth (addendum 1833):** both read WHOLE by this session, 2026-12-22, from the raw
markdown the docs serve (curl). AssetPairs: 15,293 bytes, sha256 prefix `7f999be9fe94`. Errors:
12,429 bytes, `ac8a12125222`. Every quote above was found verbatim. The `ordermin` and `costmin`
values are the page's EXAMPLE response, not a live read of our pairs, and no figure rests on
them.

**What the sources change in step 1.** Nothing breaks O4. They confirm that no venue limit
replaces the cap, so O1 leaves only the funds bound (the venue's, and CL-1501's). They supply no
figure for O2 or O3: a ceiling is a sizing choice, and sizing is ruled through the envelope
(addendum 183), not taken from the venue.

## 3. Step 3: the options refined, and the recommendation

**Four-step: step 3 of 4**

**Recommendation: O4, refined as O4'.** Keep `MAX_QUANTITY_BTC = 0.001` as it stands. Record its
trigger, so it is changed by a ruling and never found by a refusal:
* (i) the cap is re-ruled in the same act that rules any Kraken order size above envelope v1's
  pilot;
* (ii) until then, the refusal message names itself as the probe-era cap and points at this
  ruling, so a refused order says why and who decides.

**Why not the others, after step 2:**
* O1 leaves only the funds bound. That bound is real (the venue's and CL-1501's), but it bounds
  what the account CAN pay, not what a pilot SHOULD be.
* O2 grants a size no ruling gave.
* O3 adds numbers for pairs the allowlist refuses.

**What O4' does that the row's check does not require:** it names WHEN the cap must change (the
envelope's next version, a ruled deployment size) instead of picking a size now, and it makes a
refusal self-explaining.

**The ask for Hussain (one question):** *"Kraken's defensive cap of 0.001 BTC per order (43-97 USD
over the last year) refuses no order the ruled envelope sends (the GBP 25 pilot is at most 0.00058
BTC). Keep it as it is, and re-rule it in the same act as any larger Kraken order size?"*
Default if unanswered: keep it (today's behaviour). Nothing is built on this ruling before he
answers. The message change in (ii) is wording only, and it waits with the ruling.
