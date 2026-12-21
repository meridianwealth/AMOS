# R-F268 batch 2 — the bar loop's live position, exit size, restart and missed bars (F268 / CL-1188, CL-1180, CL-1249, CL-1191)

Session A3, worktree wt-A3, 2026-12-21. Hand: F268-LIVE-ORDER-PATH-RESIDUE (batch
B-2026-12-18, Hussain "approved"). All four rows read `Needs a ruling: no`, owner eng.
Surface: `scripts/loop_bars.py` (`order_step`, `one_pass`, `_live_sender`), with the outcome
row of `adaptive_apex/runtime/bar_orders.py`. Builds on batch 1
(`research/R-F268-bar-order-lifecycle.md`). CL-1260 (FX and pence sizing in `_live_sender`)
is NOT in this batch: it is the same defect as CL-1118 in T2 and is built with it.

## 1. Route (R4)

**The claims, each with its file and quote** (vault `05-build/open-items.md`, re-read today):

* CL-1188 — `scripts/loop_bars.py` `order_step`: `held[it.strategy_id] = 1 if it.kind ==
  bo.ENTRY else 0` under *"the shadow position follows the DECISION, so the next intent is a
  change from what the strategy decided, not from what it never held"*, run for every intent
  whatever its preflight or send outcome, and under `--live` too.
* CL-1180 — `_live_sender`: `bo.order_request(it, float(notional) / float(px), sess)` for
  every intent, entry and exit: the exit is never sized from the filled entry.
* CL-1249 — `one_pass` saves `last_bar` and the position only after `order_step` (the send and
  its poll), and `main` reads no order journal at start; ARCH-06 §30's restart discipline.
* CL-1191 — `one_pass`: `last_bar[f.holder.strategy_id] = f.bar_close` for every firing,
  whatever `run_firing` returned, including `MISSING: ...`.

**The step that answered: step 2, the failing thing's own comment.** The comment at the
position line states the rule for a SHADOW book; the same line runs for a live one. The
docstring of `_live_sender` says *"Quantity is T2's own pilot notional over the broker close"*,
which is an entry rule applied to exits. For 1249, step 6 (the ledger: ARCH-06 §30 is the
governing restart discipline). For 1191, step 4: the consumers of `last_bar` (`bs.due`) take
it as "consumed", while the tick row says MISSING: two owners of "was this bar used"
disagree (clause (a)).

## 2. Differential

* **G1 — a sizing bug only** (exit uses the wrong formula): explains 1180 but not 1188 (a
  refused entry booked as held, so an exit is sent for nothing at all) nor 1249.
* **G2 — the shadow book and the live book are one variable.** A shadow book must follow the
  decision (it measures the strategy); a live book must follow the venue (it is what is held).
  The loop keeps one `position` and applies the shadow rule to both. This explains 1188 (refusal
  and part fill booked as decision), 1180 (no live quantity exists to size an exit from) and
  half of 1249 (no live record of what was sent and is unanswered). Chosen.
* **G3 — the cursor conflates attempted, observed and expired** (1191): an independent defect
  of the same state file; `last_bar` is "attempted" and nothing records "observed" or
  "expired".

Evidence separating G1 from G2: `test_plant_cl1188_a_refused_live_entry_is_not_booked_held`
fails on HEAD with no sizing involved at all.

## 3. Gap (R3)

**Missing:** a live position that follows the venue's answers (with the filled quantity),
a write-ahead pending mark for an order in flight, and a cursor for an expired bar. **Today:**
under `--live` the loop's position follows the decision, an exit sells pilot/close, a crash
between the venue's acceptance and the state save re-fires the bar on restart, and a given-up
bar reads as consumed.

**What the mechanism does that the check does not require:** the live book keeps the
filled base quantity (`state["live_qty"]`), so a part-filled exit keeps the remainder held and
a later exit sells exactly that; an order whose answer is not in holds every later order of
that strategy until the journal shows it ended; the pending mark is reconciled against the ONE
order journal at the start of every live pass (`_pending_on_record`), so a mark is dropped only
on evidence (never sent, refused, proven absent); the observed cursor `last_observed` is kept
apart from the attempted `last_bar`, and the missed bar is in `state["missed"]` and an
`expired_opportunity` row.

## 4. Classification

The change decides WHEN the bar loop may send and HOW MUCH an exit sells. It sends no order
that HEAD would not send; every change is a refusal or a smaller quantity: an exit is held
unless a filled quantity is on record, and a strategy with an unanswered order is held. **New
numbers in a decision path:** `_QTY_EPS = 1e-12` base units, chosen a priori, far below any
venue's lot, absorbing float residue only (a fill at or below it is no fill). It cannot change
a decision any venue would accept. No money, universe, compliance, §51/§46.3 or append-only
change. **Not parked.** The loop has never sent a live order (batch 1 §8: 782 heartbeat rows,
no live journal).

## 5. Pre-mortem

* A strategy stays held forever on an order the journal never answers (a venue lookup that
  never runs for bar-loop intents). Accepted as the fail-closed cost and recorded in the HELD
  reason; resolution by client id across runs for bar-loop intents (as
  `t2_unknown_orders` does for T2) is the named follow-on, logged as a LEFTOVER of this batch.
* A FILLED answer with no quantity books held=1 with no live quantity, so the exit is held
  ("no filled quantity on record"). Fail-closed; the adapters return `filled_quantity` on a
  fill (Kraken `vol_exec`, IBKR `normalize_ibkr_order`), so this is the rare case.
* An exit sized from a filled quantity larger than the account holds (another sender sold the
  units). The venue refuses (spot); batch 1 journals that as SUBMIT_REFUSED.
* A restart that loses `bar_loop_state.json` entirely loses the pending marks. The journal
  still holds the unanswered SUBMIT_INTENT rows; reading the journal's unanswered bar-loop
  intents at start regardless of state is the same LEFTOVER.

## 6. Research, graded

| Grade | Source | What it carries here |
|---|---|---|
| A | ARCH-06 §30 (the architecture; governs, G1) | restart discipline: what was sent is recorded before the send and read back at start |
| A | Mohan, Lindsay & Obermarck 1986, *ACM TODS* 11(4), as quoted in R-CL536 | write-ahead: the intent is forced to stable storage before the action, and recovery reads it |
| A | Gray & Lamport 2006, *ACM TODS* 31(1), as quoted in R-CL536 | an in-doubt participant blocks until the coordinator's answer is known (the hold on a pending order) |
| B | Kraken AddOrder / QueryOrders documentation (Kraken sells exchange services), as read in R-CL778 / R-CL536 | `vol_exec` is the executed volume of an order; an IOC may fill in part |
| B | ARGUES THE OTHER WAY: NautilusTrader's "position follows order events, reconcile at start" design (sells a trading platform) treats the venue's position report as the truth, not the order events | not taken here: neither adapter exposes a per-strategy position, only the account's; per-strategy attribution must come from our own orders' fills, and the reconciler (`account_sync`) remains the account-level check |

## 7. Reconciliation

* **Code**: one `position` variable serves the shadow measurement and the live book; the
  live bot (`live_bot.py`) keeps its book from journaled fills, as this build now does.
* **Vault**: R-CL521-1 (i) makes this loop the one live sub-day path, and ARCH-06 §30 rules the
  restart discipline it does not follow: an unbuilt intent.
* **Research**: write-ahead and block-while-in-doubt are the standard (A); the counter-source
  (B) argues for venue position truth, which the estate already keeps at the account level.

## 8. Own measurement

Measured on the live root, 2026-12-21: `data/loop_state/bar_loop_state.json` holds no
`position`, `pending`, `live_qty` or `missed` entry (75 bytes); the tick store's 782 rows are
all heartbeats. No live or shadow order has passed through `order_step` with a decision
change yet, so no position on record is affected by this change and no state migration is
needed.

## 9. Simulation leg

**Simulation leg (planted run):** tests/test_f268_bar_loop_position.py — 13 nodes, a fake
sender per venue answer and a stepped clock; all 13 RED on HEAD a3675087's `loop_bars.py`
(plants: refused and unfilled entries booked held, an exit sized pilot/close and sent with
nothing filled, a part-filled exit clearing the position, no write-ahead mark, a held strategy
re-sent, the restart reading; the 1191 pair). Twins: a filled entry held with its quantity;
the shadow position still follows the decision; an unreadable journal keeps every mark.

## 10. Break-test (drill step 14)

reused holdout, hindsight labels, small N, uncounted trials — none (a bookkeeping rule, no
fitted figure); cost differences — none (no order sized larger; an exit sized from the fill);
**a settled ruling it re-opens** — none: CL-521's IOC and the pilot notional for entries are
kept; R-F28-1's "a part fill held at what filled" is now what the live book does; **an existing
module it duplicates** — the live bot's own fill book (`live_bot.py`) is the pattern, not a
module the bar loop can call (it is a class over one symbol's market events); the order
journal and `money_path` are reused.

**Agreement:** code (the live bot books fills, the bar loop did not), vault (§30, R-CL521-1,
R-F28-1) and research (write-ahead, block while in doubt) agree on the gap; they disagree only
on where per-strategy position truth lives (the counter-source says the venue), which the
estate answers with account-level reconciliation plus per-order fills.
