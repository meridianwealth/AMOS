# R-F268 — an IBKR place-order answer with no order id is never booked as a working order (F268 / CL-1254)

Session A3, worktree wt-A3, 2026-12-23. Hand: F268-LIVE-ORDER-PATH-RESIDUE (batch
B-2026-12-18, Hussain "approved"). The row reads `Needs a ruling: no`, owner eng. Base bd52486d.

## 1. Route (R4)

**The claim, with file and quote.** `adaptive_apex/execution/live_ibkr_adapter.py`
`submit_order`, on bd52486d:

    first = resp[0] if isinstance(resp, list) and resp else {}
    order_id = str(first.get("order_id") or first.get("id") or "UNKNOWN")
    "status": str(first.get("order_status") or first.get("status") or "SUBMITTED"),

`connectors/ibkr_adapter.place_order` raises only on HTTP status and returns the body as it is.

**The steps that answered.**
* Step 2, the failing thing's own docstring. `_resolve_order_confirmations` treats an item
  with `id` and no `order_id`/`orderId` as a confirmation QUESTION. So `id` is a reply id, never
  an order id. It also admits `orderId` as an answer key, which `submit_order` never reads.
* Step 4, who consumes. The two senders disagree with the adapter, and under clause (a) that
  disagreement is the finding.
  * The bar loop (`runtime/bar_orders.send_all_then_poll`) already reads `'UNKNOWN'` as "no venue
    id" and sends it to the client-id lookup (CL-1189).
  * T2 (`scripts/t2_live_run._live_order`), the only IBKR strategy sender, reads any returned
    dict as an acknowledgement. It journals `SUBMIT_ACK` with `venue_order_id` 'UNKNOWN', then
    `_await_fill` polls `get_order_status('UNKNOWN')`.
* Step 5, the store of what happened. No IBKR place-order answer is recorded anywhere in the
  live tree. `data/tester/` holds only the Kraken probe legs (probe_gbp10_result.json,
  probe_sell_leg.json, probe2_sell_leg.json), and the T2 population is 0. Under clause (b),
  silence explains nothing, so the claim survives.

## 2. Differential

* **G1: the bar loop mishandles the sentinel.** Refuted on the code: line 268,
  `if oid in (None, "", "UNKNOWN")`, already goes to SUBMIT_UNKNOWN (CL-1189, 392e9afe).
* **G2: the adapter mistranslates a non-acknowledgement into an acknowledgement.** Every caller
  that does not special-case the sentinel inherits it (T2, `live_bot`, `operator_flatten`,
  `execution_probe`). **Chosen.** The evidence that separates G1 from G2: the bar loop is right
  and T2 is wrong, on the same adapter answer.
* **G3: special-case 'UNKNOWN' in T2 as the bar loop does.** Rejected. It would leave the
  adapter's `status 'SUBMITTED'` lie for every other caller, and duplicate CL-1189's check a
  second time.

## 3. Gap (R3)

**Missing:** the IBKR adapter has no rule for an answer that is not an acknowledgement. Kraken
raises `No txid returned` (`live_kraken_adapter.py`); IBKR returned a sentinel.

**Today:** an IBKR error body, an empty body or a status-only body is returned as a SUBMITTED
order under `'UNKNOWN'`. T2 books it as acknowledged and polls an id that can never resolve. An
`orderId` answer loses a real id.

**What the mechanism does that the check does not require:**
* The id is read under the resolver's own answer keys (`order_id`, `orderId`). A question's
  `id` is no longer read as an order id.
* The raised `VenueError` names the venue, the operation and the venue's own error text, so the
  journal row carries what IBKR said.
* `await_fill` no longer needs a sentinel guard.
* Every caller, not only the two senders, now meets an exception it already routes. No clock and
  no number enter the decision (S8).

## 4. Classification

No new number, venue, instrument, universe, compliance, §51/§46.3 or append-only change. It is
on the live order path, but it moves no order. An answer the adapter cannot read is sent to the
"may exist, look it up by client id" arm that both senders already have. It is never sent to a
refusal, so nothing is re-sent and nothing is assumed absent.

## 5. Pre-mortem

*Assume this failed in a month: why?*
* IBKR answers a real acknowledgement under a third key (neither `order_id` nor `orderId`). The
  adapter would then raise on an order that exists. The fallback is safe: T2 journals
  SUBMIT_UNKNOWN, refuses further sends for that strategy until the client-id lookup resolves
  it (CL-536), and the bar loop adopts it by client id (CL-1189). The cost is a held strategy,
  never a double order. The page that would settle the keys is unread (§6).
* An IBKR error text that IS a decided refusal (for example insufficient funds) is classed
  UNCLASSIFIED, so it is looked up rather than refused. That costs one lookup per refused
  order, the cost `venue_errors` already accepts for Kraken's unnamed codes.

## 6. Research, graded

| Grade | Source | Bears on |
|---|---|---|
| — | none read in full | IBKR's place-order answer shapes (acknowledgement keys, error body) are **NOT USED**: the documentation returned HTTP 403/404 this session |
| B | Interactive Brokers, Client Portal Web API v1 documentation, `POST /iserver/account/{accountId}/orders` (https://www.interactivebrokers.com/campus/ibkr-api-page/cpapi-v1/); the broker documents its own product, which it sells | **NOT USED**: HTTP 403 to an automated fetch on 2026-12-23 (also 404 at interactivebrokers.github.io/cpwebapi/endpoints and /api/doc.html). It is already on Hussain's request file under addendum 1833 (A-REQUESTED full texts 2026-12-22, Vendor), the same page R-F268-ibkr-quote-parse.md awaits. |

**Graded leg: none read in full**

The build rests on no claim about IBKR's vocabulary. It reads only the resolver's own two
answer keys, and sends everything else to the arm that assumes nothing. The source that argues
the other way would be one showing IBKR answers a real order under a third key. That page is
the one unread, so the pre-mortem's first case is carried as a named residual, not as settled.

## 7. Reconciliation

* **Code:** the bar loop (CL-1189) and the resolver both say an id-less item is not an
  acknowledgement. The adapter said it was.
* **Vault:** the row (audit R09, group 1) says the same, and names Kraken's raise as the model.
* **Research:** empty.

The disagreement was the adapter: an unbuilt intent, because CL-1189 fixed the consumer and
left the producer.

## 8. Own measurement

Measured on this tree, 2026-12-23. The sentinel's consumers by `grep -rn "submit_order("` over
`adaptive_apex/`, `scripts/` and `tools/` (definitions excluded): 20 call sites. Two branch on the sentinel or on an
exception to the client-id lookup (bar_orders, t2_live_run). Every test fake of IBKR
`place_order` in `tests/` returns an `order_id` (test_live_ibkr_adapter, _probe_contract,
test_cl536, test_cl228, test_cl1085, test_order_session via _probe_contract) and
`scripts/mc_r_cl806_2_conid_edge.py` too, so no existing world relied on the sentinel. Live
IBKR answers recorded: 0 (§1, step 5).

## 9. Simulation leg

**Simulation leg (planted run):** tests/test_cl1254_ibkr_idless_answer.py, 14 nodes. On HEAD
bd52486d, 12 plants RED and 2 twins GREEN
(`research/data/R-F268-ibkr-idless-answer/plants_on_head_bd52486d.txt`). After the build, 14
passed. No figure, threshold or policy moves, so no `mc_` gate is owed (FIX_DRILL step 13).

## 10. Break-test

* No fitted figure, holdout, label, trial or cost difference.
* No ruling re-opened: CL-1189's and CL-536's routing is used, not changed.
* No module duplicated. The rule lives once, in the adapter's `_acknowledged_order`, and
  reuses `venue_errors.VenueError`.

**Agreement:** the resolver, the bar loop and the vault row agree that an id-less answer is not
an acknowledgement. The adapter was the one owner that disagreed, and now agrees. The external
leg is empty, and the build was made so that it does not lean on that leg.
