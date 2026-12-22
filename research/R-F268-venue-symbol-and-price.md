# R-F268 — the venue's name at the adapter edge, and a pilot sized from the quote the venue gives (F268 / CL-1166, CL-1330, CL-1375)

Session A3, worktree wt-A3, 2026-12-22. Hand: F268-LIVE-ORDER-PATH-RESIDUE (batch
B-2026-12-18, Hussain "approved"). All three rows read `Needs a ruling: no`, owner eng.
Urgent by amos-assistant's word: from CL-1117's fix (4bf588ab) until these land, a release
would refuse every T2 order at the adapter, so no release is to be adopted in that window.

## 1. Route (R4)

**The claims, with file and quote.**
* CL-1166: `scripts/t2_live_run.py` `_live_order_held`: `event = adapter.get_latest_market_event(instrument)`
  with `instrument = legs_of(s)[0]`, the vendor name (`BTC-USD.CC`, `AMD.US`, `CHFZAR.FOREX`).
  `adaptive_apex/execution/live_kraken_adapter.py`: `_ALLOWED_SYMBOLS = {"BTC-USD", "BTC-GBP"}`
  (*"Symbol ... is not in the allowlist"*). IBKR: `symbol_to_conid` keys `CHFZAR`, `ISUS`, `SGLN`
  (config/system.yaml, read 2026-12-22). The bar loop's `bar_orders.order_request` passed
  `intent.symbol` (the vendor name) to the router the same way.
* CL-1330: `price = float(event.get("last") or event.get("close") or 0)`, while the Kraken event
  carries its last trade as `"price"` (`live_kraken_adapter.get_latest_market_event`).
* CL-1375: an IBKR snapshot with bid and ask but no field 31 gives `close` None, so the order
  is refused as "no live price" although `_reference_quote` on the same event returns a mid.

**The step that answered: step 4 (who consumes).** The adapter consumes the name and the event's
keys. Its own allowlist and event shape are the authority; T2 restated neither. Clause (a): the
sender and the adapter disagree on both the name and the key.

## 2. Differential

* G1: widen the adapters' allowlists to the vendor names. That would make every adapter know
  every vendor's spelling, and Kraken's allowlist is deliberate (*"To trade a new symbol, add it
  to _ALLOWED_SYMBOLS deliberately"*). Rejected.
* G2: translate the name at the sender's call into the adapter, and keep the vendor name in
  every record (journal, `live_orders.jsonl`, kill switch, cost reader). **Chosen.**
* G3: map through `quote_coverage._key` (one spelling across the stores). That is a JOIN key
  (`BTCUSD`), not the venue's order name. Rejected.

## 3. Gap (R3)

**Missing:** the venue's name for a vendor instrument at the adapter edge, and a sizing price
that reads the keys the adapters actually give. **Today:** every Kraken T2 pilot is refused at
the allowlist and then at "no live price"; every IBKR quote with no last trade is refused.

**What the mechanism does that the check does not require:** one module
(`adaptive_apex/execution/venue_symbol.py`) serves both senders. A name it cannot derive is
refused BY NAME (`VenueSymbolAbsent`, CL-1166) before any connection. The record keeps the vendor
name: T2 submits `dict(order, symbol=venue name)` while `live_orders.jsonl` and the journal keep
the order as built. The sizing basis is named (`last`, `close`, `price` or `mid`).

## 4. Classification

The change reaches the venue in its own name and sizes from a price the adapter already
returns. It adds no venue, no instrument (the adapters' allowlists and conid maps are unchanged)
and no new number. The mid is the midpoint `_reference_quote` already computes, used only when
no last trade exists. No money figure, universe, compliance, §51/§46.3 or append-only change.
**Not parked.** CL-1202 (quote grade and age) and CL-1372 (a collar against the decision price)
are their own rows in this cluster, and neither is closed by this.

## 5. Pre-mortem

* A stale or delayed quote sizes the pilot: CL-1202, open, unchanged by this build.
* A wrong mid on a crossed book: `_reference_quote` refuses a crossed quote (`ask >= bid`).
* An IBKR US name (`AMD.US` -> `AMD`) with no conid: refused by the adapter's own map, as
  before, with the venue's own reason.

## 6. Research, graded

| Grade | Source | What it carries here |
|---|---|---|
| B | Kraken REST API documentation, AddOrder `pair` and Ticker `c` (last trade) (Kraken sells the venue) | the order names Kraken's own pair; the last trade is a distinct field |
| B | IBKR Client Portal Web API, market-data snapshot fields 31 (last), 84 (bid), 86 (ask) (IBKR sells the brokerage) | a snapshot may carry bid and ask without a last trade |
| C | ARGUES THE OTHER WAY: practice of sizing only from a last trade (no source measured) | a mid is not a traded price; answered by using the mid only when no trade exists, with the basis named |

Not fetched this session; carried from the adapters' own code, which implements them. No figure rests on them.

## 7. Reconciliation

Code: the adapters define the names and keys, and the senders restated them wrongly. Vault: the
three rows. Research: the venue's own schema. All three agree.

## 8. Own measurement

Derived from data, 2026-12-22: `config/system.yaml`'s IBKR `symbol_to_conid` keys are `CHFZAR`,
`ISUS` and `SGLN`. No live order exists (evidence@5494ba5a3edb).

## 9. Simulation leg

**Simulation leg (planted run):** tests/test_f268_venue_symbol_and_price.py, with a fake venue
that knows instruments only by its own names. On HEAD, 4 plants RED and 3 twins GREEN, with
every file this build added removed for the run (`research/data/R-F268-venue-symbol/`). After
the build, 7 passed. No figure moves, so no `scripts/mc_` gate is owed.

## 10. Break-test

No fitted figure, holdout, label or trial; no cost difference. No settled ruling re-opened (the
adapters' allowlists stand). No module duplicated: `quote_coverage._key` is a join key, a
different question. One gate stays green by design: `scripts/mc_f132_t2_reads_and_journal.py`
J6 compares the `live_orders.jsonl` row with a frozen T2. The row is unchanged because the
record keeps the vendor name, and that is the reason for submitting a copy.

**Agreement:** the code's adapters, the rows and the venue schemas agree. Only the senders'
code disagreed.

## Dated note, 2026-12-22: sources NOT USED under Hussain's full-text rule (addendum 1833)

Hussain's standing rule of 2026-12-22 (addendum 1833) is that a source counts only on its full text. Section 6's rows were not read in full in this session, and both are **NOT USED**: the Kraken REST API documentation (AddOrder `pair`, Ticker `c`; https://docs.kraken.com/api/), the IBKR Client Portal Web API market-data snapshot fields 31, 84 and 86 (https://www.interactivebrokers.com/campus/ibkr-api-page/cpapi-v1/), and the C counter-row. Both citations have been sent to amos-assistant.

The build stands on the adapters' own code in this repository: `live_kraken_adapter._ALLOWED_SYMBOLS` and its event's `price` key, and `live_ibkr_adapter.get_latest_market_event`'s `close` = field 31 with top-level bid and ask. These were read in full, and no claim rests on the struck rows.
