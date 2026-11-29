# R-CL992 (2026-11-29): a live fill reaches the execution record E2-4 reads

F72-FILL-CAPTURE-UNSCHEDULED, row CL-992. Session A12, worktree wt-A12. Handed
by amos-assistant, 2026-11-29: *"Go on CL-992 under F72 via /build-method:
journal the quote with the fill, and append the measured execution to
execution_record from the live bot. No live order, and it reaches the running
bot only through a release."*

## 1. Route (R4)

The claim, with its file and quote. `adaptive_apex/runtime/live_bot.py`
`execution_quality` (:792 at 62034ac0) builds
`Quote(bid=order.quote_bid, ask=order.quote_ask, ...)` and hands each fill to
`self.execution_quality_monitor.observe(...)`, an in-memory monitor.

- **Step 2, the owner's docstring.** `adaptive_apex/runtime/execution_record.py`
  says: *"This module is the route: an append-only store, one row per
  execution, carrying the quote the execution was judged against, written by
  whoever measured it, and read by E2-4."* Its only writer is
  `scripts/run_execution_probe.py:45` (grep of `adaptive_apex/` and `scripts/`).
- **Step 4, who consumes.** `scenarios/apex_harness.py` `e2_4` reads
  `execution_record.read_executions`. The live bot writes nothing it reads.
- **Step 6, the ledger.** Addendum 1331's LEFTOVER: *"the live bot holds each
  order's quote in memory only (LiveOrder.quote_bid), and its order-event
  journal does not carry it, so a live fill would not reach the record"*,
  tagged `LIMIT — no live order is placed at Stage 0 and the probe is the only
  producer`.

**The claim survives.** The LIMIT explains why no live fill exists today. It
does not make the route exist (R4 (c)).

## 2. Check what exists

`tools/capability_inventory.py --check` was not re-run for "execution record",
because the module and its one writer were found by grep and are named above,
both built by this session at 7d58d6fc (CL-798). Read for this build:

- `runtime/live_order_state.py` `LiveOrder.quote_bid/quote_ask/quote_ts`: the
  quote, captured at submission from the market event (`live_bot.py` ~:656).
- `LiveBot._journal_fill`: one FILL row per (order, leg), carrying price and
  quantity and no quote.
- `LiveBot._snapshot_orders`: carries `fill_ts` and drops the three quote fields.
  `_restore_orders` restores dicts.
- `run_live_loop._run`: builds the only production LiveBot, `validate_only=True`,
  with the journal wired and **no** `execution_quality_monitor`. So production
  does not make even the in-memory measurement.
- No code places an exit order (`on_exit_submitted` has no caller), so only
  entry orders carry a quote.

## 3. Differential

- **G1: no writer from the live path to the record.** Evidence: the grep in §1;
  `_journal_fill` writes the journal only.
- **G2: the quote is lost before the fill.** `_snapshot_orders` drops the
  quote, so an order restored after a restart is a dict with no quote, and
  `execution_quality` skips dict-form orders (*"dict-form orders carry no
  quote fields"*).
- **G3: the journal cannot be measured after the fact.** The FILL row has no
  quote, so not even a later reader of the journal could rebuild the
  execution.

**All three stand and are independent.** Building G1 alone would record every
fill after a restart as UNMEASURABLE (G2) and leave the journal blind (G3).

## 4. Gap (R3)

What is missing: a durable route from each live fill, with the quote its order
was placed against, to the record E2-4 reads, which survives a restart. What
the system does today in its absence: it measures nothing in production (no
monitor wired), would measure in memory only if one were wired, and loses the
quote across a restart.

**What the mechanism does that the check does not require:**
- it records every fill, quoted or not (an unquoted one as UNMEASURABLE,
  never as clean);
- it carries the quote on the journal's FILL row, so the journal alone can
  measure;
- it keeps the quote across a restart;
- it journals a failed write rather than dropping it.

## 5. Classification

No money, no venue order, no universe or compliance act, no new number in a
decision path. The record is evidence; nothing reads it to decide. It reaches
the running bot only through a release (CL-244). **Not parked.**

## 6. Pre-mortem: assume it failed in a month. Why?

1. The write ran under a worktree or release root that is not the live store.
   It is wired as `execution_record.default_path(mp.root)`, the same root as the
   journal (`money_path.paths("live")`), not the code root.
2. A clock-less bot dated rows with nothing. It falls back to the fill's venue
   time; with neither, it writes nothing rather than invent a day.
3. A record write failed and the fill handling stopped. The write is wrapped,
   and a failure is journaled as a VENUE_GUARD row.
4. The same fill was recorded twice on a second reading. The store dedupes by
   (venue, order_id, side) (`append_executions`), which a test pins.

## 7. Sources, graded (carried from `research/R-CL798-e2-4-reads-the-record.md`, not re-read here)

| Grade | Source | What it bears on | Depth |
|---|---|---|---|
| A | SEC Regulation NMS Rule 600, definition of average effective spread (17 CFR 242.600) | effective spread against the NBBO midpoint *at the time of order receipt*: the quote belongs to the order, not to the fill | regulatory definition, carried |
| A | Holden & Jacobsen, "Liquidity Measurement Problems in Fast, Competitive Markets", JF 69(4), 2014. **Argues the other way:** a mistimed quote distorts the measure | why each row carries `contemporaneous` rather than treating a decision-time quote as the fill's | abstract and listing, carried |
| B | SEC 2024 Rule 605 amendments (FR 2024-05556), summary; a regulator, sells nothing | receipt and execution times in milliseconds: the quote's timing is part of the measurement | summary only, carried |

## 8. Reconciliation

- **Code against ledger.** The ledger's LIMIT tag (*"no live order is placed at
  Stage 0"*) is true and explains the empty store. It does not excuse the
  absent route: the first live fill after Stage 0 would have been lost.
  Cause: **an unbuilt intent**, declared at the CL-798 build.
- **Code against code.** `execution_quality` already pairs fill and quote. The
  record already has the row shape. Only the wire between them was missing,
  so this build adds no new measure and no new store: it reuses
  `execution_record.append_executions` and the `Execution`/`Quote` types.

## 9. Measured on our stores

Measured 2026-11-29 on the live tree (derived from data):
`data/forward/execution_quotes.jsonl` is absent, so E2-4 reads HISTORICAL only
(two ISUS legs). The live journal `data/live/order_events.jsonl` was not read
for fills; the production bot is `validate_only=True`, so it places none.

**Simulation leg (planted run):** tests/test_cl992_live_fills_reach_record.py

No figure, threshold or policy moves, so no Monte Carlo is owed. There are 3
plants (record write, journal quote, restart) and 7 twins, run on HEAD
62034ac0: 9 of 10 red, and 10 of 10 green after the build.

**Agreement:** the code, the ledger and the measurement agree. The route was
absent (code), declared as a leftover (ledger 1331), and the store is empty
(measured). They disagree on nothing. The one tension is the ledger's LIMIT
tag, which explains the empty store and not the missing route, and that is
resolved above.
