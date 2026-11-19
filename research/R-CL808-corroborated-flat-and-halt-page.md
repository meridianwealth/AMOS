# R-CL808 — a zero fill is confirmed FLAT only when the trade ledger agrees, and a live halt pages a person

F16-PAPER-AND-FORWARD-EVIDENCE / CL-808, which carries register L12 (b) and (c)
(`CR-FORWARD-EXPOSURE`; its (a) was done as CL-116, addendum 625). Session A2,
worktree wt-A2. Researched and built 2026-11-18 at base 12399568 (the claim's
research base b17a74b7, synced to 12399568 before the build; every surface
file was unchanged in between).

## Route (R4)

**The claim (b).** `adaptive_apex/runtime/live_lifecycle.py`, `on_entry_ended`
docstring: *"ENDED_FLAT once a second identical observation confirms it"*. The
observation is the order's OWN status: `adaptive_apex/execution/live_kraken_adapter.py`
`get_order_status` reads `QueryOrders` only (`vol_exec`), and nothing in the
live path asks the venue's trade ledger (grep `TradesHistory|QueryTrades|ownTrades`
over `live_bot.py` and `live_kraken_adapter.py`: none, at 12399568).

**The claim (c).** `adaptive_apex/alerts/rules.py` `stuck_entry`:
*"if life.get("state") != "ENTRY_SUBMITTED": return [], []"*. It is the only rule
that reads `data/live_state.json`. `live_lifecycle.mark_error` sets state
`ERROR` (a HALT after three unfilled entries, a short fill below the minimum,
an unsupported partial), and `live_bot._refused` sets `refusal_halt`. Both are
persisted by `snapshot_state` (`"last_error"`, `"refusal_halt"`) and read by no
rule (grep `ERROR|refusal_halt` over `adaptive_apex/alerts`: none).

Steps, in order:
1. Our cached data: `data/live_state.json` in the live root was last saved
   2026-05-01 (FLAT); there is no `data/live/order_events.jsonl`. **Latent**:
   the live loop has not run since, so neither defect has fired.
2. The failing thing's own docstring states the two-read rule plainly and
   cites FIX OrdStatus; it makes no claim of independence.
3. Provenance and scope: addendum 613 §6 sent the drop copy to *"account/position
   sync (CL-71, F23)"*; CL-71 built `account_sync`, which reads BALANCES, not
   fills (below). The register row CL-177 records the hand-off lost it.
4. Consumers: the lifecycle's FLAT gates `process_symbol`'s next entry; ERROR
   and `refusal_halt` block entries and are read by nobody who can act.
5. The store of what happened: none (latent, step 1).
6. The ledger: L12 reopened by addendum 665 (a session finishes its row's full
   scope); CL-771 gave the residue this CL id. No ruling is open on it.
7. External research: below.

**Answered at step 6: both defect claims SURVIVE** (clause (b): nothing on the
record explains them).

## Check what exists

`tools/capability_inventory.py --check` for `trades_history`, `query_trades`,
`drop_copy`, `lifecycle_error`, `live_halt`: no module. A Grep then found what
the inventory did not name:
* `adaptive_apex/connectors/venue_telemetry.py` `fetch_kraken_fills`: a paged
  TradesHistory reader for the fill capture, with its own credentials and no
  order filter. It is a capture, not a per-order read, so it is not reused here;
  its pagination shape is followed.
* `adaptive_apex/execution/live_ibkr_adapter.py` `fill_executions(order_id)`:
  `(rows, outcome)`, a failed read reported as `lookup_failed`, never as empty.
  **This is the contract the Kraken adapter now meets**; the bot reads both.
* `adaptive_apex/runtime/account_sync.py` + `live_bot.reconcile`: every
  `RECONCILE_EVERY_CYCLES` (12 cycles of 5 s) the venue BALANCE is compared with
  the lifecycle; after `K_MISSES = 2` a venue position is ADOPTED. This is the
  existing backstop, and the reason the plant's harm is "an entry on top" rather
  than "a position never seen".

## Differential

1. **The two-read rule is the gap** (an order record wrong once is wrong twice;
   only a different record can contradict it). Evidence for: the harness plant
   below enters on top of a held position on HEAD and does not with the fix.
2. **The balance reconcile already closes it** (CL-71's drop copy). Evidence
   against: it runs every 60 s and needs two disagreeing passes, and the bot
   re-enters on the next 5 s tick after a FLAT confirm; worse, a re-entry on top
   is later adopted by `TAKE_VENUE_QTY` at double size, silently. It bounds the
   duration of a wrong picture; it does not stop the second order.
3. **The lost-submit resolver is a second path of the same gap.** Not in the row
   as written; FOUND by the gate (4 Kraken worlds at length 5 still entering on
   top after fixing path 1): `live_bot._adopt_unknown` closed a found lost submit
   `RESOLVED_ABSENT` on the order record's "CANCELLED, 0 filled" alone.
4. For (c): **the page exists elsewhere** (the kill switch pages). Against: the
   lifecycle HALT and `refusal_halt` do not trip the kill switch; they latch
   inside the bot's state only.

Separating evidence: the gate's L1 (1 vs 2) and its Kraken lost-submit worlds (3).

## Gap (R3)

**(b)** Missing: an independent execution record consulted before a zero fill
becomes FLAT, on every path that concludes "nothing filled" from the order
record (the lifecycle's confirming read, and the lost-submit resolver). Today:
two identical reads of `vol_exec` are taken as proof; a venue whose order record
is wrong goes FLAT and the bot sends the next entry on top of the held position.

**(c)** Missing: a page for a live halt. Today: a halted engine (lifecycle ERROR
or `refusal_halt`) waits for "an authorised person" whom nothing tells, and to
every consumer it reads as a quiet strategy (CL-63).

**What the mechanism does that the check does not require:** the ledger read is
asked only on the confirming read (no counter cost on the first); an unanswered
read HOLDS the confirmation and retries rather than guessing either way; an
adapter with no ledger read cannot confirm FLAT at all (ERROR, paged); the FLAT
outcome records what corroborated it (`corroborated_by`), and a direct caller
that supplies nothing is recorded `None`, so a reader can tell; the lost-submit
path is held to the same rule; the page key carries a digest of the reason, so a
new halt is a new page and a standing one is not repeated.

## Classification

Engineering. No money figure, no venue ORDER (the ledger read is a query that
cannot place or cancel), no universe or compliance change, no amendment, no
append-only rewrite. The page is a new P0 condition on an existing channel
(an existing route; the health-checker-upgrade ruling of 2026-10-05 covers
it). Two numbers are new, both outside any decision a strategy makes and both
chosen a priori: `LEDGER_START_BEFORE_OPEN_S = 1` (from TradesHistory's
*"(exclusive)"* `start`) and `LEDGER_MAX_PAGES = 10` (a bound past which the
read is UNANSWERED, never "none"). The behaviour change is fail-closed only:
the fix can stop a FLAT or a lost-submit ABSENT, never cause one that HEAD did
not. **PROVISIONAL, surfaced:** an adapter with no ledger read now ERRORs on
an unfilled entry instead of going FLAT (Binance is the only such adapter;
it is not on the live loop).

## Pre-mortem

Assume it failed in a month:
* **The ledger lagged its order record** at the confirming read, answered empty,
  and the lifecycle went FLAT as before. The gate's L3 shows this exactly: with a
  lag of one ask, the fix gives no protection. The balance reconcile remains the
  backstop. Measuring Kraken's order-close-to-ledger gap is an **E** below.
* **TradesHistory rate-limited the bot**: it is asked once per unfilled entry on
  daily bars; a refused read is `lookup_failed`, which holds and retries.
* **A paged window** (more than 1,000 trades since the order opened) reads
  UNANSWERED forever: the stuck-entry page fires at 4 h (existing).
* **The ERROR page floods**: the key is per reason; one page per new reason.
* **A healthy venue that ends entries unfilled often** now costs one ledger read
  each; HALT_AFTER_UNFILLED still stops it at three.

## Research (graded)

Fetched by a research leg on 2026-11-18; quotes verbatim; UNFETCHED sources are
not quoted (FIA 2024 body, the SEC Knight order PDF, CFTC Reg AT).

| Source | Grade | Verbatim | Supports | Scope |
|---|---|---|---|---|
| ESMA RTS 6, Reg. (EU) 2017/589 Art 17 and Art 16, eur-lex CELEX:32017R0589 | B (regulation, no measurement) | *"reconcile its own electronic trading logs with information about its outstanding orders"*; *"Real-time alerts shall be generated within five seconds after the relevant event."* | reconcile against an external record; alerts reach staff | EU investment firms; "drop copy" not named |
| FIA 2024 Best Practices, via posttrade360 (second-hand) | B (FIA represents futures brokers and exchanges) | drop copy *"details a participant's execution activity on a trading venue"*; reconciliation to drop copy *"can serve as an early warning for potential problems"* | an independent execution record | fragments; futures |
| SEC Rule 15c3-5(c)(2)(iv), law.cornell.edu | B (regulation) | *"Assure that appropriate surveillance personnel receive immediate post-trade execution reports"* | execution reports reach people | US broker-dealers |
| SEC press release 2013-222 (Knight Capital) | B (regulator) | *"an internal Knight Capital system generated 97 automated emails that went to a group of personnel"*; *"Knight Capital did not act upon them"* | a halt that reaches nobody who acts is not a control (c) | press release, not the order |
| Kraken TradesHistory, docs.kraken.com | B (the venue's own spec) | `ordertxid`: *"Order responsible for execution of trade"*; `start`: *"Starting unix timestamp or trade tx ID of results (exclusive)"*; limit *"(1–100)"* | the per-order filter and window used here | `ordertxid` not marked required; silent on lag |
| Kraken spot REST rate limits | B | *"Ledger/trade history calls increase the counter by `2`."* | cost of the read | `venue_call_counter` charges 4 (support centre); kept, it over-charges |
| **Against:** NautilusTrader reconciliation docs | B (open-source platform with a commercial offering) | *"Infers `OrderFilled` events for missing trade reports unless the client requires authoritative fills."*; *"REST requests and stream delivery can overlap during recovery."* | the order status is often treated as enough; queries race | one framework, not a measurement |
| **Against (lag):** Deribit docs | B (exchange) | *"there may be a short delay for indexing before historical records become available."* | a history read can lag | Deribit, not Kraken |
| FIX Trading forum, cancel/fill race | C (anecdote) | *"An unexplained jump in CumQty on a Cancelled message indicates that a partial fill may be missing."* | a terminal record can understate fills | anecdote; not Kraken |
| E: Kraken's order-close-to-TradesHistory gap | E | (no Kraken statement found) | how often L3's residual is real | pre-register when live trading resumes |

Decided on: the B regulators and the venue's spec (no A exists for this
question); shaped by the contrary B sources (lag), which is why an empty ledger
never causes a FLAT and only a non-empty one stops it. The C anecdote is not
leaned on.

## Reconciliation

* **Code vs vault**: the vault (L12 (b), CL-177) says no independent record
  corroborates a zero fill; the code agreed at 12399568. Addendum 613 §6 assigned
  it to CL-71's account sync, and the code shows why that did not close it:
  account sync reads balances on a 60 s cadence, which bounds the duration of a
  wrong picture and does not stop the next order. **Cause: an unbuilt intent**
  (the drop copy was named and handed to a module built for a different read).
* **Code vs research**: the research wants an independent record; the code had
  IBKR's `fill_executions` built (for the delay measurer) and unread by the
  lifecycle. **Cause: an unbuilt intent** (built, unwired for this purpose).
* **Research vs research**: the regulators say reconcile; Nautilus and Deribit
  say the second record can lag. Reconciled by making the ledger able only to
  STOP a FLAT.

## Measurement (own, on our stores)

Measured on this tree (12399568) and the live root:
* `data/live_state.json` saved 2026-05-01, lifecycle FLAT, `last_error` None, no
  `refusal_halt`; no `data/live/order_events.jsonl`; no `data/paper_live_state.json`.
  Derived from data: both defects are latent; nothing has halted unpaged.
* `data/forward/fills_unattributed.jsonl`: 11 real Kraken fills, all captured
  through TradesHistory; the held rows drop `ordertxid` (`normalise_kraken`
  keeps the trade id only), so our stores cannot confirm the field. The venue
  spec (B) is the only evidence of it; the adapter's read records `trade_id` and
  filters on `ordertxid`, and a trade without it is not counted as this order's.
* The harness, honest worlds, exhaustive: HEAD and the fix give identical
  outcome-by-state tallies at length 5 (14,762 per venue) and length 6 (132,860
  per venue): no-echo CLEAN 115,011 / BLOCKED_FOREVER 17,849; Kraken CLEAN 132,860.

## Simulation leg

`scripts/mc_cl808_corroborated_flat.py` (R24 literal in the script), artifact
`artifacts/mc_cl808_corroborated_flat.json`. World: the first fill is
misreported by the order record (CANCELLED, 0 filled) while the ledger and the
balance hold it. Same path: the real LiveBot and lifecycle on the harness's two
venues; the plant swaps only `LiveBot._ledger_executions` (it answers "no
execution" without asking, i.e. HEAD's rule).

Length 5 (5,400 misreport worlds per venue): plant RED on both venues
(accepts on top of exposure: no-echo 1, Kraken 5); fix: 0 on top, 0 FLAT while
the venue holds; honest worlds unmoved. Length 6 (57,962 misreport worlds per
venue): plant 35 (no-echo) and 176 (Kraken) accepts on top of exposure, fix 0
and 0, FLAT while the venue holds 0; honest-world tallies identical. Seeded
(4,000 drawn schedules, lengths 6-12, those with a fill scored), seeds
20261014 and 20260930 fixed and 20261118 the run day: plant no-echo 5 / 8 / 11
and Kraken 33 / 41 / 45, fix 0 on every seed. Verdict GREEN. L3 (ledger lag 1, 2, 3 asks): identical to the plant: **the fix adds
nothing when the ledger lags at the confirming read** (stated as the limit).

The harness UNDER-counts the live harm: it settles with reconciles quickly,
while the live loop ticks every 5 s and reconciles every 60 s, so a wrong FLAT
there meets about twelve entry chances before the first balance read.

Scenarios the research covered and the gate checks: a terminal record
understating fills (FIX forum), the ledger lag (Deribit/Nautilus), a lost submit
resolved by client id (found by the gate). Not covered: a ledger that reports
a trade that did not happen (no source describes it; the response is ERROR plus
a page, which fails safe).

## Break-test before adopting

* Reused holdout / hindsight labels / small N per cell: not applicable (no
  statistic is fitted; the gate enumerates exhaustively).
* Uncounted trials: one design built; the lost-submit extension is the same rule
  on a second path, found by the gate, not a second design tried.
* Cost differences: one TradesHistory read (+2 by the docs, +4 charged) per
  unfilled entry's confirming read; none on fills.
* A settled ruling it re-opens: R-F16-1..3 (ratified 2026-10-07) set the two-read
  confirmation and the HALT after three; both are kept, the ledger is an added
  condition on the second read. Addendum 613's hand-off of the drop copy to
  CL-71 is completed, not reversed.
* An existing module it duplicates: no; IBKR's `fill_executions` contract is
  reused, `fetch_kraken_fills` is a capture with another job.

## Plants

`tests/test_cl808_corroborated_flat.py::test_a_zero_fill_the_trade_ledger_contradicts_is_never_flat`
(RED on HEAD: FLAT), twin `test_an_honest_unfilled_end_still_confirms_flat_on_its_second_read`
(GREEN on both). `tests/test_cl808_live_halt_page.py::test_a_lifecycle_halt_pages_p0`
(RED on HEAD: no candidate), twin `test_a_flat_book_with_no_halt_pages_nothing`.
Run against HEAD's code (a `git archive` of 12399568): 13 failed, 4 passed; on
the fix: 17 passed.

**Agreement:** the three legs agree that the order record alone is not proof of
no fill and that a halt must reach a person. They DISAGREE on how much the ledger
read buys: the regulators treat reconciliation as the control, while the
contrary sources and our own L3 show a lagging ledger buys nothing. The build
takes the narrow reading (the ledger can only stop a FLAT), keeps the balance
reconcile as the backstop, and names the lag as an E to measure when live
trading resumes.

*Dated note, 2026-11-19 (A2, at CL-863's request; R-24 (c)):* this note's source
table puts the grade in its SECOND column, and the R-24 (c) reader
(`tools/r24_conformance.py`, `_GRADE_ROW`) reads it from the FIRST. The same rows,
restated grade-first, with nothing added or changed:

| Grade | Source | Bears on |
|---|---|---|
| B | ESMA RTS 6, Reg. (EU) 2017/589 Arts 16-17 (regulation, no measurement) | reconcile logs with outstanding orders; real-time alerts |
| B | FIA 2024 Best Practices, via posttrade360 (FIA represents brokers and exchanges; second-hand) | drop-copy reconciliation |
| B | SEC Rule 15c3-5(c)(2)(iv) (regulation) | execution reports reach people |
| B | SEC press release 2013-222, Knight Capital (regulator) | a halt that reaches no one |
| B | Kraken TradesHistory docs (the venue's own spec) | the ledger read's fields and `start` exclusivity |
| B | Kraken spot REST rate limits (the venue) | the read's cost |
| B | AGAINST: NautilusTrader reconciliation docs (open source with a commercial offering) | inferring fills without the venue's record |
| B | AGAINST (lag): Deribit docs (exchange) | a history read can lag |
