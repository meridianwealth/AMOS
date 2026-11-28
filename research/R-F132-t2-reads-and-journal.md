# R-F132 — the T2 station's reads and its order journal (CL-522, CL-524)

*Session adaptive-apex-oneclick-prod-8a, 2026-11-04, on Hussain's hand at this terminal. The research note on the loop's cadence is `research/R-CL521-live-loop-cadence.md`; this session's blind read of it went to amos-assistant the same day. CL-521's scheduler is F131's row and his ruling, and nothing here builds it. Store readings are from the live stores on 2026-11-04, read-only; a T2 run for measurement ran under `suite_store_guard` with its output file rebound, 0 writes refused.*

## Gap (R3)

**CL-522.** T2 parsed the whole telemetry store once for every reader and strategy, so its cost is strategies times store. What the system did in its absence: re-read the same 38.6 MB about 107 times a cycle. **CL-524.** T2's order path wrote no journal row, carried no client id and recorded no decision price or bar close, so nothing it filled could reach `runtime/execution_delay`, whose 29 fills per venue and leg R-CL517-2 (iv) waits on. What the system did in its absence: wrote `live_orders.jsonl` only, and an order whose answer was lost left no record at all, so the next cycle could send it again.

**What the mechanism does that the check does not require.** The gate could be turned GREEN by passing a journal row after the fact. The build writes the intent durably BEFORE the send and refuses the order if it cannot; carries the client id to the venue so a lost answer can be looked up; records the arrival quote beside the decision price; and holds a strategy's next order while its last one's existence is unknown.

## Route (R4)

1. Own data: the registry's `verified_on` shows 15 strategies until 2026-10-29, then 49; the cProfile of one T2 run; the status file. 2. Docstrings: `order_event_log` names write-ahead as the row's purpose; `execution_delay` reads `bar_close` and `decision_price` off the intent. 3. Scope: T2 `--live` is the operator's act, so the journal path has never run with a real order, and every journal claim below is about the record's shape. 4. Consumers: `exchange_rate_wire` reads `live_orders.jsonl`, so that row stays. 5. The stores: `data/live/order_events.jsonl` and `data/tester/live_orders.jsonl` do not exist. 6. Ledger: 1057 for the bound, 1059 for the family, CL-70 and F23 for the journal. 7. External research below.

## Research, graded

| Grade | Source | What it says | What it does here |
|---|---|---|---|
| A | Perold 1988, *J. Portfolio Management* 14(3), read through Hasbrouck's NYU lecture notes and Leinweber's working paper, not the paper itself | the shortfall is paper return minus actual, and the paper portfolio trades at the price when the decision was made | the intent records the decision bar's close as the decision price |
| A | Candea & Fox 2003 and Pillai et al. 2014, via `order_event_log`'s own provenance, not re-read | recovery is the only start-up path; an append may be torn | the intent is fsynced first, and an unanswered intent is an order whose existence is unknown, so T2 does not send past it |
| B | FIX dictionary, tag 11 ClOrdID, read through OnixS and InfoReach pages (standard body; the pages sell FIX tooling) | unique within a trading day; embed the date for orders spanning days | the venue id digests the tag, the strategy and the send time |
| B — ARGUES THE OTHER WAY | Wikipedia on implementation shortfall and the arXiv paper *Effective Trade Execution*; the ITG paper *Implementation Shortfall: One Objective, Many Algorithms* (ITG sold algorithms) | the decision price is often unrecorded or unknowable, and traders care about arrival price | the case against recording only the close: a T2 pilot is sent later than its bar, so `reference_px` (the arrival quote, already taken for CL-276) goes on the intent too. I did not find Kissell's own text, so no claim is attributed to him |
| B — ARGUES THE OTHER WAY | git's `racy-git` technical note, from its documentation source, read as search excerpts | a file changed inside one timestamp tick can match its cached stat, so stat data alone can miss a change; NTFS is named among filesystems with kernel granularity trouble | the limit on a (size, mtime) memo. It does not bind here: these stores only append, so size grows on every write |

## Measurement

Derived from data on the live stores, 2026-11-04:

- Telemetry 38.6 MB, 46,010 rows. Read and split 0.14 s; a full parse 0.44 s. 49 strategies, 9 of which reach `_budget_for` (`t2_status.json`: 38 REFUSED, 2 VOID), so about 107 full parses a cycle, not 4 x 49.
- **Back to back on the same stores, the T2 run at the commit before against the build: 49.9 s and 4.8 s, and the two status files compare EQUAL** (telemetry size unchanged across both runs). Under load, profiled: 76.9 s and 9.8 s. A first attempt raised a transient MemoryError while the full suite ran on the machine; the repeat was clean, and the cause was not established.
- Memory: the parse holds 151 MB of rows, peak 221 MB, the same peak each old parse reached. T2 is a subprocess that exits each cycle.
- What stays linear: one parse per run. At the note's 11 MB a day for 90 days the store is about 1 GB, about 12 s a parse by linear scaling, inside a 15-minute tick. The row's tail read or per-strategy index would remove it and needs state across processes, because T2 exits each cycle; it is not built, and R-CL521's 19-minute projection does not apply to one parse.

## Simulation

`scripts/mc_f132_t2_reads_and_journal.py`, pre-registered in its docstring: read worlds against the verbatim pre-F132 readers, order worlds on the real `_live_order_held` with a fake venue. 3 fixed seeds and one fresh, 60 read and 120 order worlds a seed. GREEN on R1-R3 and J1-J7, and each of the twelve plants turns its clause RED.

Found by running it, recorded because a clean table would hide them:

1. **The first run read J4 RED on 95 worlds, and that was a defect of the build.** The decision bar was the newest row dated on or before the day, which on a 24/7 leg is today's bar, still forming, whose close comes AFTER the send. The build now takes the newest bar closed by the send. The defect is kept as the plant `forming-bar`.
2. The next RED was the gate's: it compared `bar_close_to_fill_s` without calling it.
3. Five clauses had no plant on the first GREEN, so nothing showed they could read RED. Each has one now.
4. Importing the live bot for its time reader put `RuntimePipeline` in the tester's closure and failed `tests/test_f98_store_writes.py`. The reading is restated, and a test pins the two equal.

Agreement: the literature, the code and the runs agree on what the journal must hold and on sharing the parse. They disagree on one thing the build does not settle: whether a pilot's delay belongs in the venue's delay record (R-CL524-1 below). The measured saving is one store on one day, and the journal has never carried a real order.

## Provisional: R-CL524-1

**A T2 pilot's fill counts in the venue's delay record, measured from the close of its decision bar.** CL-524 asks for exactly this, and without it the 29 fills can never accrue from T2. The objection: a pilot is a promotion act, not a strategy's signal, so its delay can include waiting on a sign-off rather than the loop.
**Break test.** The error runs one way. A pilot delayed by something else reads SLOWER, and `execution_delay` can then only fail to read FAST; it reads FAST only if fills really land within the bound. A daily pilot's delay does describe sub-day orders sent through the same hourly loop, which is the only path today. It stops describing them the moment CL-521 moves sub-day orders elsewhere, so every row carries `sender` and `decision_bar` and the reader can split them. **Untested on real fills: there are none.** Reversal: omit `bar_close` from the intent, and the reader counts the leg as decision to fill only.

## Reconciliation

Code against vault: CL-522's row said four parses per strategy and a 53 s median caused by them. The code does two per strategy and up to two per budgeted one, and the median was measured mostly on a 15-strategy registry; amos-assistant's dated note on the row carries the restatement (vault f533d82a). Code against research: `live_bot` already follows the write-ahead form, so the build copies its row shape rather than inventing one. Vault against research: none.

## Differential

The alternatives for CL-522: (a) one parse with a stat check, built; (b) a tail read with a saved offset, which needs state outliving the subprocess and a rule for a rewritten store; (c) an index file, a second record of the same rows; (d) pass one parse down through every signature, which reads a snapshot, so a row appended mid-run is missed where the old code saw it. (a) changes no reader's meaning. For CL-524: (a) T2 writes the journal, built; (b) route T2 through `LiveBot`, which decides for one hard-coded instrument and owns a pipeline; (c) a converter from `live_orders.jsonl` afterwards, which is reconstruction and cannot be write-ahead.

## Pre-mortem

If this fails it will be because: the journal is shared with the live bot, so a T2 hold must not read the bot's intents (filtered by `sender` and strategy, and J7 checks another strategy is not held); the hold never clears, because nothing resolves an unknown order yet, so a stuck strategy stays stuck until a person looks (fail-closed and named in the refusal; its own fault row); a row written after the send fails and turns into a refusal of a sent order (tested, it does not); IBKR's adapter does not send the client id, so an IBKR leg joins only by the venue id on the ack (stated; a lost IBKR answer cannot be looked up by client id).

## Classification

CL-522: a read pattern, K-class as logged, no decision changed (status compared EQUAL). CL-524: a record gap on a path that has sent no order. Neither changes a check, a threshold or a verdict.

## Break test before adopting

| check | result |
|---|---|
| reused holdout | none: no performance is read |
| hindsight labels | none: the worlds' outcomes are drawn, and the forming-bar defect was fixed against an oracle written independently |
| small N per cell | 720 order worlds across 6 outcomes on the fixed seeds, 80 or more a cell on the 4-seed run; a real fill count of zero, stated |
| uncounted trials | one design per row, one failed gate run per defect above, all recorded |
| cost differences | none: the cost row is compared to the code before F132 (J6), the client id and the fill's venue time aside |
| a settled ruling it re-opens | none: R-CL517-2's bound is not moved, T-R1 and T-R2 are not touched, CL-521 stays open |
| an existing module it duplicates | `_epoch` restates `LiveBot._epoch` with a pin, for the census reason above; the journal, the tag and the refusal classes are the estate's own |

## Limits, stated

The journal has carried no real order, on either venue. `clock_skew_s` is None on T2's intents, so decision-to-fill reads `skew_unmeasured`; bar close to fill is unaffected. T2 still has one parse per run. `run_live_loop.py` stays out of the lifecycle table: which runner survives is CL-521.
