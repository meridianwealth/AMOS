# R-CL1331 — T2 reads a fill as the order's whole fill only when the venue says the order will not trade again (F268 / CL-1331)

Session A3, worktree wt-A3, 2026-12-23. Hand: F268-LIVE-ORDER-PATH-RESIDUE (batch
B-2026-12-18, Hussain "approved"). The row reads `Needs a ruling: no`, owner eng. Base 830becc2c.

## 1. Route (R4)

**The claim, with its file and quote.** `scripts/t2_live_run.py` `_fill_block` (at base, line 274):
`filled = bool(st.get("filled")) or float(st.get("filled_quantity") or 0) > 0`; `_await_fill` returns
at the first block (`if blk: return blk, "from the venue's order status"`); `_unsettled`
(line 914) `if r.get("settles") or r.get("fill"): continue`; `_settle_held` writes
`outcome = "FILLED"` for any block. So the first part of a fill read is the order's fill for good.

1. *Our own cached data:* `data/forward/fills_unattributed.jsonl` holds the one order that filled in
   two trades (§8). Answered nothing about intent; it is the world the fault happens in.
2. *The failing thing's own docstring:* `_fill_block` says "The fill a venue status carries" and
   makes no claim it is the whole fill; `_settle_held`'s docstring (CL-493) says "An order the
   venue still holds ... writes nothing and is read again next cycle". The code contradicts its
   own docstring for an order the venue holds part-filled: it is booked, not read again.
   **This step answered: a contradiction between the docstring and the code (clause (a)).**
3. Provenance and scope: CL-493 (addendum 1028) scoped the re-read to rows with no fill; it did
   not consider a row with part of one. No declared gap covers partial fills.

## 2. Differential

* **G1 (taken): no notion of a final fill.** Nothing distinguishes "the venue has filled some of
  it" from "the order is done". Evidence for: every reader (`_await_fill`, `_unsettled`,
  `_settle_held`) branches on `filled_quantity > 0` alone; the status word rides on the block
  unread. Evidence that separates it from G2: the Kraken answer is cumulative (§6), so reading
  again later yields the whole fill without summing trades.
* **G2 (rejected): fills should be summed trade by trade (TradesHistory), not read from the
  order.** Would need a second venue read per order and a de-duplication key per trade; Kraken's
  QueryOrders already reports "Volume executed" and "Total fee" for the order (§6), and IBKR's
  status read is the same shape (`normalize_ibkr_order`). Rejected: the cumulative field answers
  the question with the read T2 already makes.
* **G3 (rejected): the wait is too short.** A longer `FILL_WAIT_S` only narrows the window: a
  resting order or an auction partial outlives any wait. And it is a number on the order path.

`fix_loop.py diagnose` recorded: K09, locus `scripts/t2_live_run.py`.

## 3. Gap (R3)

**Missing:** a reading of whether a fill is the order's WHOLE fill, i.e. whether the venue will
let the order trade again. **Today, in its absence:** the first non-zero quantity read is final;
the order row is never read again; a still-open partial is booked FILLED; the remainder's
quantity and fee are never recorded, and the order journal never gets an ended row, so the pilot
book (`runtime/pilot_book.orders`) holds the order WORKING for ever.

**What the mechanism does that the check does not require:** `_fill_complete` is one rule for
every reader (the wait, the unsettled list, the settlement pass and a row written before this
build), keyed to each venue's own branch (`lifecycle`) or word; an order that ENDED short of its
volume (cancelled, expired, or Kraken 'closed' with `vol_exec` below `vol`) is recorded as part
filled and says so; the journal's last FILL carries the whole cumulative quantity and the end
word, so the pilot book sees the order end.

## 4. Classification

Not money, not a venue order (no send added, no send changed: the same status read, read again),
not the universe or compliance, no §51/§46.3 amendment, no append-only rewrite (the order row is
still never rewritten; a settlement row is appended as CL-493 ruled), no external send, **no new
number** (the wait stays `FILL_WAIT_S` / `FILL_POLL_S`; `_WORKING` is a vocabulary of the
adapters' own words, not a figure). Proceed.

## 5. Pre-mortem

*Assume this failed in a month — why?*
* A venue word outside `_WORKING` for a working order (a new IBKR word) reads as final. Mitigated:
  IBKR's `get_order_status` gives `lifecycle`, which decides first; Kraken's words are mapped by
  the adapter and an unmapped one reads `UNKNOWN`, which is in `_WORKING`.
* An order part-filled and never ended at the venue is re-read every cycle. That is the CL-493
  design for a held order (one read per cycle, pending listed with its reason).
* A test world that answers a bespoke word (mc_f132's `CLOSED`, its plant's `X`) — kept final, as
  every fill was read before this build, so no existing world changes meaning.

## 6. Research, graded

| Grade | Source | What it says | Bears on |
|---|---|---|---|
| B | Kraken, "Query Orders Info" (`/private/QueryOrders`), https://docs.kraken.com/api-reference/account-data/query-orders-info.md (Kraken sells the exchange service), read in full 2026-12-23, 833 lines, sha256 4f031883c1c0 | `status`: *"pending = order pending book entry · open = open order · closed = closed order · canceled = order canceled · expired = order expired"*; `vol_exec`: *"Volume executed (base currency)"*; `fee`: *"Total fee (quote currency)"*; `misc`: *"`partial` partial fill"*; `closetm`: *"Unix timestamp of when order was closed"* | the fill is read from the order's own totals, final only once the order is no longer open; 'closed' is NOT defined as wholly filled for an ordinary order, so a closed order short of its volume is recorded as part filled |

**The source that argues the other way:** the same page, in its Algo Trading section, defines
`closed` for a TWAP strategy as *"the full `volume` was filled before `expiretm`"* — read alone,
that would make 'closed' mean "wholly filled" and the volume check unnecessary. For an ordinary
order the schema says only "closed order", and offers `misc` "partial fill"; the build therefore
keys final-ness to the word and part-filled-ness to the quantities, and never infers one from the
other.

No A source: venue order-status semantics are each venue's own documentation.

## 7. Reconciliation

* **Code** (what runs): reads the first quantity as final; the adapters already deliver the
  cumulative figure and the venue word (`live_kraken_adapter._normalize_order`: `requested_quantity`,
  `filled_quantity` from `vol_exec`, `status` OPEN/FILLED/...; `live_ibkr_adapter.get_order_status`:
  `lifecycle` live/terminal).
* **Vault** (what was ruled): CL-493 (addendum 1028) — an order the venue still holds writes
  nothing and is read again. The code broke that for a part-filled order.
* **Research**: the venue reports totals, final when the order is no longer open.
* They agree once the code reads the word; the disagreement was an **unbuilt intent** (CL-493's
  rule not extended to a part fill).

## 8. Own measurement

**Measured on this tree, store named:** `data/forward/fills_unattributed.jsonl` (live tree,
sha256 2cfd3b1a78a4, 14 Kraken fills): one BTC-GBP sell order in two trades, TO5R5G 0.00013389 at
1795191748.535 and TCEZRQ 0.00002081 at 1795191750.705 — **2.17 s apart**, against T2's
`FILL_POLL_S` of 2.0 s, so a poll between the two trades is the expected case, not an edge.
Sum 0.0001547 BTC, fees 0.02423 + 0.00377 = 0.02800 GBP. The test world is exactly this order.
`data/tester/live_orders.jsonl` does not exist in the live tree (searched: `find` over
`data/` and `releases/current/data/`, name `live_orders*`, none): no T2 order row has been
written, so no recorded row is mis-booked and there is nothing to restate.

## 9. Simulation leg

**Simulation leg (planted run):** tests/test_cl1331_partial_fill.py, 12 nodes. On HEAD 830becc2c,
8 plants RED and 4 twins GREEN (`research/data/R-CL1331/plants_on_head.txt`); after the build, 12
passed. No figure, threshold or policy moves, so no `mc_` gate is owed; the existing gate
`scripts/mc_f132_t2_reads_and_journal.py` was re-run through its tests (its J6 clause sets the new
`complete` key aside as it sets the F132 venue times aside, by dated note). Focused set (every test
file naming `t2_live_run`, `fold_settlements` or `live_costs`, plus `tests/test_artifact_records.py`):
924 collected, 924 passed, 1 deselected.

## 10. Break-test

* Reused holdout, hindsight labels, small N per cell, uncounted trials, cost differences: none —
  no figure is fitted or chosen. The cost rate is unchanged in form; it is now computed on the
  whole fill (40.674 bps on the whole against 40.668 on the part, per the cell).
* A settled ruling it re-opens: none — it carries CL-493's rule to the case it missed.
* An existing module it duplicates: none — `pilot_book.ENDED` and the IBKR adapter's
  `_TERMINAL_WORDS` are per-reader vocabularies; `_fill_complete` reads the adapter's own
  `lifecycle` first and keeps T2's `_ENDED_UNFILLED`.

**Agreement:** the venue's page, the store's two-trade order and CL-493's ruling agree that a
fill is final only once the order is no longer open; they DISAGREE only on what 'closed' means
(TWAP section: wholly filled; order schema: closed), and the build reads the quantities for that.
