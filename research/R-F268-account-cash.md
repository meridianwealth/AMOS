# R-F268 — an entry is sent only if the account can pay for it (F268 / CL-1501)

Session A3, worktree wt-A3, 2026-12-22. Hand: F268-LIVE-ORDER-PATH-RESIDUE (batch
B-2026-12-18, Hussain "approved"). CL-1501 reads `Needs a ruling: no`, owner eng; it is the
residual of CL-1168 (addendum 1827). Base 90405cca. The tree also carries the CL-1372/CL-1202
build, held uncommitted until a source arrives (amos-assistant, route (a)). amos-assistant
directed this row next (2026-12-22): "Keep F268 and build CL-1501 now".

## 1. Route (R4)

**The claim, with file and quote.** `adaptive_apex/testing/t2_live_gate.py` `net_book_check`:
*"T-R9: the mandate gates see the BOOK, not the strategy ... net cost beyond cash is borrowed
exposure"*. A Grep for `net_book_check(` outside tests returns only its definition (re-run
2026-12-22 at 90405cca). `scripts/t2_live_run.py` `_live_order_held` and `scripts/loop_bars.py`
`_live_sender` read no account figure. `adaptive_apex/runtime/pilot_book.refusal` takes rows,
caps and a notional.

**The step that answered: step 3 (provenance and its scope).** The ruled envelope
`data/tester/t2_envelope_v1.json` (addendum 183, ruled 2026-09-03) states its basis: *"concurrent
pilots <= floor(1000/25) = 40 ... netted per instrument (T-R9)"*. The ruling names T-R9 as part of
the envelope, and nothing applies it. This is an unbuilt intent.

## 2. Differential

* G1: wire `net_book_check` at both senders against the venue's own account read (Kraken
  `BalanceEx` available, IBKR `totalcashvalue`), drawing the cash down across a batch. **Chosen.**
* G2: keep a local cash ledger (`runtime/cash_ledger.CashLedger`) and check against it. That
  ledger is seeded from the venue and books fills: it tracks what WE did, not what the account
  holds (deposits, withdrawals, trades outside AMOS). T-R9's object is the BOOK. Rejected as the
  gate. It stays the reconciler's leg.
* G3: rely on the venue's funds refusal, which is journalled SUBMIT_REFUSED (CL-1335). That is
  today's behaviour and the row's defect: the bound is the venue's, and a batch can still leave
  some orders sent and some refused in an order AMOS did not choose.

## 3. Gap (R3)

**Missing:** any read of what the account can pay for, before an entry. **Today:** an entry
inside the envelope's caps is sent whatever the cash, and the venue is the only bound.

**What the mechanism does that the check does not require:**
* One module (`adaptive_apex/runtime/account_cash.py`) serves both senders.
* The cash is read ONCE per batch and drawn down in send order, so two entries cannot together
  spend what one sees (plant `a_batch_cannot_together_spend_what_one_sees`).
* Cash held by working orders is not counted as available (`hold_trade`).
* An account that cannot be read refuses every entry BY NAME, never an unbounded send, as
  CL-1168's unreadable envelope does.
* An exit is never held by cash.

## 4. Classification

The change only REFUSES: it never sends more, never sends where it did not before, and adds no
number. The bound is the venue's own available figure and T-R9's existing rule. No venue,
instrument, universe, compliance, §51/§46.3 or append-only change. It is the same class as
CL-1187 and CL-1168 (addendum 1827). **Not parked.**

## 5. Pre-mortem

* A Kraken pair outside `_ASSETS` (BTC-USD, BTC-GBP) has no quote asset, so it is refused by
  name. Today the adapter's allowlist is the same two pairs.
* IBKR's `totalcashvalue` does not net open orders. CL-1168's pilot book bounds those (count and
  GBP), and the limit is stated in the module.
* Units: the cost is quantity x sizing price, the product both senders size to equal the GBP
  notional under their existing 1:1 a priori. An account whose cash currency differs (a GBP
  account and a USD price) is compared under that same 1:1. CL-1118 (unit and currency
  conversion) changes both sides together.
* An account read that fails transiently refuses that pass's entries. They are re-decided at the
  next cycle, as every REFUSED entry is.

## 6. Research, graded

| Grade | Source | Quote | Bears on |
|---|---|---|---|
| B | Kraken, "Get Extended Balance" (`/private/BalanceEx`), docs.kraken.com/api-reference/account-data/get-extended-balance.md (Kraken sells the exchange service) | *"Balance available for trading is calculated as: `available balance = balance + credit - credit_used - hold_trade`"*; *"Note that held amounts only include spot non margin orders."*; `hold_trade`: *"Total held amount for an asset"*; `credit`: *"Only present if the account has a credit line."* | the Kraken reading: balance less hold_trade, credit not counted (never above the venue's figure) |

**Read depth (addendum 1833):** read WHOLE by this session, 2026-12-22, from the raw markdown
the docs serve (curl, 10,580 bytes, sha256 prefix `07d7fccd110a`). Every quote above was found
verbatim in it.

**Argues the other way:** the same page. Its held amounts *"only include spot non margin
orders"*, so a margin hold would not be netted. AMOS sends spot orders only, so this does not
bind today, but it is stated. Its formula ADDS credit, so our figure can understate what Kraken
would accept. That errs toward refusing.

**NOT USED:** IBKR's `portfolio/summary` field definitions. The IBKR Client Portal API v1 page
returned HTTP 403 this session (the same page requested under CL-1372/CL-1202's route (a)). The
IBKR reading rests on `connectors/ibkr_state_provider._account_summary`, our own code, which
reads `totalcashvalue`.

## 7. Reconciliation

* Code: `net_book_check` was built and never called, an unbuilt intent.
* Vault: CL-1168's dated note records *"no order path reads any cash figure"*, and the ruled
  envelope names T-R9.
* Research: the venue's own available-balance formula.

All three agree. The disagreement was the missing caller.

## 8. Own measurement

Derived from data, live tree, 2026-12-22. `data/live/` holds no `order_events.jsonl` (no live
order has been sent), and no store holds a recorded account read (a Grep for `hold_trade` and
`totalcashvalue` under `data/` finds only the suite's duration log). The envelope reads pilot
notional GBP 25 and ceiling GBP 1,000. Population 0, so the refusal rate cannot be measured
before the first live run.

## 9. Simulation leg

**Simulation leg (planted run):** tests/test_f268_account_cash.py. With the new module removed
from the tree (base 90405cca plus the held CL-1372/CL-1202 edits, which touch neither sender's
cash path), 7 plants RED and 2 twins GREEN
(`research/data/R-F268-account-cash/plants_on_head_90405cca.txt`). After the build, 9 passed. No
figure moves, so no `scripts/mc_` gate is owed.

## 10. Break-test

* Holdout, labels, N, trials, cost differences: none apply; nothing is fitted.
* A settled ruling re-opened: none. Envelope v1's caps stand, and T-R9 is the envelope's own
  basis.
* A module duplicated: none. `net_book_check` is called, not restated. `cash_ledger` is the
  reconciler's own-bookkeeping leg, a different object (§2 G2).
* **Worlds amended, criteria unchanged.** Five fake venues had no account, and the senders now
  refuse an account they cannot read. Each was given one that covers every order, by dated note
  at the class: `tests/test_cl536_t2_unknown_order.py` Venue (20 collected before and after),
  `tests/test_f268_pilot_book.py` Venue (13), `tests/test_f268_quote_grade_and_collar.py` Venue
  (18), `tests/test_f268_venue_symbol_and_price.py` Venue (7) and
  `scripts/mc_f132_t2_reads_and_journal.py` FakeVenue (`tests/test_f132_t2_reads_and_journal.py`,
  45). All pass, every plant included.

**Agreement:** the code's unbuilt T-R9, the ruled envelope's basis and the venue's documented
available balance agree. The one leg that disagrees in detail is the venue's credit line, which
we do not count. That errs toward refusing, and it is stated.
