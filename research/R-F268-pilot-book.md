# R-F268 batch 3a — one live pilot book both senders read before a send (F268 / CL-1187, CL-1168)

Session A3, worktree wt-A3, 2026-12-21. Hand: F268-LIVE-ORDER-PATH-RESIDUE (batch
B-2026-12-18, Hussain "approved"). Both rows read `Needs a ruling: no`, owner eng. Researched
at HEAD b5efecca. **Sequencing is ruled:** ledger addendum 1653, Ruling 1, Hussain *"yes"*:
CL-1117's fix (the adapter config that blocks every real-order sender) is HELD until CL-1187
and CL-1168 are fixed, because *"Fixing CL-1117 first would turn every manual `--live` run
into new GBP 25 buys per READY strategy with no aggregate cap."* This note is those two.

## 1. Route (R4)

**The claims, each with its file and quote** (vault `05-build/open-items.md`):

* CL-1187 — `scripts/t2_live_run.py` `_live_order_held`: the only per-strategy guard before
  the send is `_tuo.pending(_oel.read(_jp).rows, strategy_id=strategy_id)`, which holds only
  an order whose answer is UNKNOWN; `_order_identity(strategy_id, bar_close, send_epoch)`
  digests the send time, so an acknowledged or filled pilot never stops the next BUY.
* CL-1168 — `adaptive_apex/testing/t2_live_gate.py` `net_book_check` has no caller
  (Grep of non-test code: only its definition); `data/tester/t2_envelope_v1.json`'s
  `max_concurrent_pilots` 40 and `pilot_capital_ceiling_gbp` 1000 are read only by
  `adaptive_apex/health/monitors.py` (lines 1824-1828, a check of the file's values).

**The step that answered: step 3 (the provenance and its scope) and step 4 (who consumes).**
The envelope's own `basis` says *"concurrent pilots <= floor(1000/25) = 40, chosen by the slot
allocator in T2-gate order"*: the ruled figures exist and are consumed by no sender. Clause (a):
the ruled file and the order path disagree, which is the finding.

## 2. Differential

* **G1 — a per-run guard in T2 only** (refuse a second BUY for a strategy in the same run):
  T2 sends at most once per strategy per run already; the defect is ACROSS runs and across
  senders (the bar loop sends T2's pilot notional for the same strategies). Rejected.
* **G2 — no record of what is live, so neither a per-strategy hold nor a book cap can be
  computed.** The ONE order journal (`order_event_log`, CL-524) already carries every intent,
  answer, status and fill from both senders, with `strategy_id`, `side` and (T2) `notional_gbp`.
  Nothing READS it as a book. Explains both rows. **Chosen.**
* **G3 — enforce through `scheduler.allocate`** (the slot allocator the envelope names): that is
  CL-1338's row (pilot slots from evidence), a different question (WHICH strategies get the 40
  slots), and it reads no live state. The cap here is the envelope's limit on what is LIVE.
  Kept apart; CL-1338 is its own row.

## 3. Gap (R3)

**Missing:** one reading of the live pilot book from the order journal, consulted by every
sender before an entry. **Today:** T2 sends a fresh BUY to every gate-passing daily strategy on
every `--live` run whatever it already holds, and no sender sums live exposure, so once CL-1117
lets an adapter build, each run adds GBP 25 per READY strategy without limit.

**What the mechanism does that the check does not require:** the book is one module
(`adaptive_apex/runtime/pilot_book.py`) read by BOTH senders, so a pilot the bar loop holds
stops T2 re-buying the same strategy and the reverse; an order whose answer is not in counts as
live (working), so a lost answer never frees a slot; an unreadable envelope or journal refuses
(fail-closed), never sends uncapped.

## 4. Classification

Delegation interval: this REFUSES orders; it sends none and sizes none. It enforces figures
already ruled (envelope v1, ledger addendum 183: 40 concurrent pilots, GBP 1,000 ceiling) and
adds **no new number**. An order whose recorded notional is absent (the bar loop's intents carry
none) is counted at the envelope's `pilot_notional_gbp`, which is the ceiling of what any sender
can send today (`order_notional_gbp` caps both senders at the pilot, CL-1165). No money moves,
no venue order is added, no universe or compliance rule changes, nothing under §51/§46.3, no
append-only rewrite. **Not parked.** No live order has ever been sent by either path (§8).

## 5. Pre-mortem

"Assume this failed in a month — why?"
* A filled pilot that was closed by hand outside AMOS stays "held" forever (no exit on the
  journal), so that strategy never pilots again. Fail-closed; the reason names the client id, so
  a reconcile or a person can see it. T2 has no exit path today (BUY only), so its pilots are
  held by design until an exit exists.
* An ORDER_STATUS word a venue uses for an unfilled end that the book does not list, so an
  ended order counts as working. Fail-closed (a slot held); the word set is the one T2 already
  uses (`_ENDED_UNFILLED`) plus the bar loop's terminal set.
* The bar loop and T2 racing: both take the venue account lock (CL-122) for the send; the book
  is read inside the send path, after the lock, in each.

## 6. Research, graded

| Grade | Source | What it carries here |
|---|---|---|
| A | FINRA Rule 15c3-5 (SEC Market Access Rule, 17 CFR 240.15c3-5) | pre-trade controls must reject orders that exceed pre-set credit or capital thresholds, in the aggregate, BEFORE entry, and a broker may not rely on downstream checks |
| A | ESMA RTS 6 (Commission Delegated Regulation (EU) 2017/589), Art. 15 | pre-trade controls on order entry include maximum order value and maximum position limits, applied by the firm itself |
| B | FIA, "Best Practices for Automated Trading Risk Controls and System Safeguards" (2024; FIA represents the trading firms it writes for) | position and exposure limits are checked against working AND filled orders, not fills alone |
| B | ARGUES THE OTHER WAY: venue-side funds checks as the only bound (Kraken's own `EOrder:Insufficient funds`; Kraken sells the venue) | the venue refuses an unaffordable order, so a client cap is redundant; refuted for this estate: the venue's check bounds cash, not the ruled pilot count or GBP 1,000 ceiling, and 15c3-5 forbids relying on it |

Stated honestly: these sources were NOT fetched in this session; they are cited from the
regulations' known text, and no figure here rests on them (the figures are the envelope's,
ruled). A reader who needs the quote fetches it before leaning on it.

Decide on A: a pre-trade aggregate cap in the sender, counting working orders. B shapes the
counting (working + filled). The counter-source is answered by the ruling's scope.

## 7. Reconciliation

* **Code** (what runs): no sender reads the envelope's caps; T2's only per-strategy guard is
  for UNKNOWN orders.
* **Vault** (what was ruled): envelope v1 (addendum 183) sets 40 pilots and GBP 1,000 *"netted
  per instrument (T-R9)"*; addendum 1653 holds CL-1117 behind exactly these two rows.
* **Research**: aggregate pre-trade limits in the sender, over working and filled orders.
  The ruling and the research agree; the code is the unbuilt intent.

## 8. Own measurement

Measured on the live root `C:/dev/AdaptiveApex/Adaptive_Apex_OneClick_Prod`, 2026-12-21:
`data/live/order_events.jsonl` does not exist (evidence@5494ba5a3edb records it ABSENT), and
CL-1117 refuses every live adapter, so no pilot is live and the book is empty. The stakes are
the first `--live` run after CL-1117.

## 9. Simulation leg

**Simulation leg (planted run):** tests/test_f268_pilot_book.py — a real `OrderEventLog` on a
tmp path, a fake venue, and T2's `_live_order_held` and the bar loop's `order_step` driven
directly. Plants: a filled T2 pilot does not stop the next T2 BUY (CL-1187); a pilot the bar
loop holds does not stop a T2 BUY of the same strategy; an acknowledged, unfilled-yet order does
not stop the next BUY; 40 open pilots do not stop a 41st (CL-1168); GBP 1,000 open does not stop
GBP 25 more; the bar loop's entry passes with 40 pilots open; an unreadable envelope sends
uncapped. Twins: an empty book sends; a pilot ended unfilled or refused frees its strategy; a
bar-loop exit is never capped. No figure, threshold or policy moves (the caps are ruled), so no
`scripts/mc_` gate is owed.

## 10. Break-test (drill step 14)

reused holdout, hindsight labels, small N, uncounted trials — none, no fitted figure; cost
differences — none, nothing sized; **a settled ruling it re-opens** — none: it applies envelope
v1 as ruled, and addendum 1653's sequencing is followed (CL-1117 untouched here); CL-536's
UNKNOWN hold is kept and runs first; **an existing module it duplicates** — `net_book_check`
(T-R9) covers no-short and borrowed exposure per instrument and needs positions and cash; the
book here is the envelope's count and ceiling, and an entry BUY cannot net short. One existing
test asserts the defect (`tests/test_cl536_t2_unknown_order.py`
`test_plant_an_order_that_reached_the_venue_is_adopted_booked_and_not_sent_twice` expects a
second BUY after a FILLED pilot is adopted); it is amended by function identity with a dated
note, keeping every CL-536 assertion (adoption, booking, no double send) and changing only the
second send's expectation to CL-1187's refusal.

**Agreement:** code, vault and research agree on the gap; they disagree only with the senders'
code, and with one test that encoded the defect.

## 11. Proof, and two worlds that needed the ruled file (added after the focused run)

Plants on HEAD b5efecca's senders (`research/data/R-F268-pilot-book/plants_on_head_b5efecca.txt`):
8 plants RED, 4 twins GREEN; the bar-loop exit twin errors on HEAD only because HEAD's
`order_step` takes no `book`. After the build, `tests/test_f268_pilot_book.py` 13 collected,
13 passed.

The focused run (110 files) found two of mine, each a world, not a criterion:
* `tests/test_cl796_kill_scope_consumers.py` builds a tmp live root with no envelope; a live
  entry now refuses there (fail-closed, by design). `_root` now writes the ruled envelope into
  its root, as a real root carries it (dated note in the test; 26 collected before and after).
* `scripts/mc_f132_t2_reads_and_journal.py`'s `double-send` plant removed only CL-536's
  UNKNOWN hold; the book also counts that unanswered order as WORKING, so J7 has two guards and
  the plant planted nothing. The plant now removes both (dated note); J7's criterion is
  unchanged. The ten census test files after the gate edit: 127 collected, 127 passed.

The rest of that run's reds are not this build's: 10 in `tests/test_cl1481_cl1482_gate_reach.py`
and 1 in `tests/test_decline_staleness.py` fail identically on HEAD without it (PEER), and
`tests/test_f91_session_accountability.py`'s one red passed on re-run (ENV).

## Dated note, 2026-12-22: sources NOT USED under Hussain's full-text rule (addendum 1833)

Hussain's standing rule of 2026-12-22 (addendum 1833) is that a source counts only on its full text. None of section 6's rows was read in full in this session, and none is in the reading list (`C:/Users/info/OneDrive/READING LIST FOR EDGE/`, listed 2026-12-22). All four rows are therefore **NOT USED**: FINRA Rule 15c3-5 (17 CFR 240.15c3-5); ESMA RTS 6, Commission Delegated Regulation (EU) 2017/589, Art. 15; FIA, *Best Practices for Automated Trading Risk Controls and System Safeguards*; and the venue funds-check counter-source. Their citations have been sent to amos-assistant to request from Hussain.

What the build stands on without them: the ruled envelope v1 (ledger addendum 183) and addendum 1653's ruling, which are the estate's own record. The fix enforces ruled figures and adds none. No claim, option or recommendation rests on the struck rows. The section 6 sentence *"Decide on A: a pre-trade aggregate cap in the sender"* is withdrawn as a basis.
