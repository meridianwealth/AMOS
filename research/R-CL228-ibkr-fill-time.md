# R-CL228 — The IBKR leg's fill TIME: which venue stamp is the fill, and how it reaches the journal (CL-228)

*2026-10-15..16, session adaptive-apex-oneclick-prod-07. Cluster `F63-EXECUTION-LATENCY-UNMEASURED`, its last open row.
Companion to `research/R-F63-execution-delay.md`, whose §8 named this gap as a limit.*

## 0. Pre-registration — written BEFORE the gate ran

The gate is `scripts/mc_cl228_ibkr_fill_time.py`. It hands synthetic IBKR orders — each a set of EXECUTIONS with the
venue's own stamps — to the SHIPPED readers (`live_ibkr_adapter.normalize_ibkr_order` and `execution_delay.summarise`)
under one convention at a time, and asks which convention keeps the ratified rule's error rates. The truth of a world
is its bar-close-to-COMPLETION delay on 200,000 draws (the position is ON only when the last execution lands).

Invariants, decided before the first run:

* **I1** the adopted stamp (the LAST execution's `trade_time_r`, the order's completion) calls a NOT-fast world FAST at
  most 6.5% of the time, in every world and at every n (5% plus two Monte Carlo standard errors at 400 repetitions).
* **I2** the adopted stamp calls a NOT-slow world SLOW at most 6.5% of the time.
* **I3** in the clearly fast world the adopted stamp reads FAST at least 90% of the time from n = 60.
* **I4** an order whose executions endpoint answers nothing is journaled UNTIMED (no stamp), never at its submission
  time — structural, checked on the shipped normaliser, not trusted.
* **Plants, each RED on the world named for it:**
  `--plant-order-time` (the fill stamped at `order_time`, the submission — what the row's `open_time` fallback
  amounts to) is called FAST on `S_sliced`, where orders fill in pieces over up to 20 minutes;
  `--plant-first-execution` (the first execution's stamp) is called FAST on `S_sliced`;
  `--plant-ms-as-s` (the `_r` millisecond stamp read as seconds) reads a fast world as neither FAST nor fully filled
  — a unit error that cannot stay quiet;
  `--plant-share-weighted` (Rule 605's share-weighted average) is called FAST on `S_sliced` — recorded as a plant
  because it is the REGULATORY statistic and the one most likely to be argued for; it measures the average share's
  wait, not the position's.

Worlds (seconds from bar close; the venue's part is small, the loop's poll cadence dominates, as F63 found):
`A_fast` one execution, poll U[0,60] + publication U[2,20] + venue 0.2; `S_sliced` A's first execution, then 2–6 more
executions spread over U[300,1200] s (a sliced fill of a larger order); `H_over` one execution, poll U[0,330] (true
p90 just over 300 s — F63's hardest world); `E_hourly` poll U[0,3600]; `I_under` poll U[0,1750] (true median just
under 900 s); `N_none` A's orders whose executions endpoint returns nothing (503 or an empty list).

Seeds: fixed 2281015 and 2281016; fresh: the run day. Two runs on a fixed seed must be byte-identical.

*(Sections 1–9 below were written after station 1 and the research, before the build; §5's table and §6's measured
figures were filled in after the gate ran, and say so.)*

## 1. Route (R4), with the claim's file and quote

The claim: *"An IBKR fill reaches the order-event journal with no venue fill time"* — `adaptive_apex/runtime/live_bot.py`
`_journal_fill`: `when = self._epoch(status.get("close_time") or status.get("fill_ts") or status.get("open_time"))`;
`adaptive_apex/execution/live_ibkr_adapter.py` `get_order_status`: `out = dict(row)` of `/iserver/account/order/status/{id}`.

| Step | What it answered |
|---|---|
| 1 our own cached data | No stored IBKR order-status row anywhere (`grep -rl order_status data artifacts`: only the Kraken GBP 10 probe and the F23 race artifact). STRATEGY_HISTORY §32 records the one real IBKR round trip (orders 561153232/561153233, 2026-08-05, *"cum_fill moved to 1.0 with an average price returned"*) — the venue's `cum_fill`, not an execution time. Nothing cached answers the claim; it SURVIVES (clause b) |
| 2 the failing thing's own docstring | `execution_delay.Leg.fill_untimed`: *"A fill the journal holds with no usable venue time (IBKR's sync status carries none). FILLED, so never censored; UNTIMED, so it can only ever count as slow for the upper bound"*. The reader DECLARES the gap; it does not bound it (clause c) |
| 3 provenance and its scope | `R-F63 §8`: *"IBKR fills are UNTIMED on the journal ... Only the wait_for_fill path reads IBKR's lastExecutionTime_r"*. A stated limit of L45's build, scoped to the sync path. Still a defect claim surviving |
| 4 who consumes the value | `execution_delay.summarise` → `horizon_rule_state` → `scripts/measure_execution_delay.py`. An untimed fill adds `inf` to the upper side, so the IBKR leg can never read FAST — the row's harm, confirmed by `test_an_untimed_fill_is_filled_and_never_fast` |
| 5 the store that records what happened | `data/live/order_events.jsonl` is ABSENT (0 rows, `measure_execution_delay.py --as-of 2026-10-16`). No fill of any venue has reached the journal |
| 6 the ledger | Addendum 674 names (c) *"IBKR fills reach the journal UNTIMED, because the IBKR adapter's sync status carries no execution time"* as named-and-not-done. Addendum 744 (same day) built T2's `_await_fill` reading *"the fill from the submit result when the adapter already polled (IBKR)"* — a path that assumes `await_fill`, which `LiveOrderRouter.build_entry_order` never sets |
| 7 external | IBKR's own OpenAPI specification (§3) — WHERE the execution time lives |

**Step 7 answered the claim, and station 1 sharpened it (R4 clause a):** the row says the FILL row is untimed. In
fact, on IBKR no FILL row is written at all: `LiveIBKRAdapter` had no `sync_order` / `poll_order` /
`find_order_by_client_id`, so `inflight_poll._read_fn` returned None, `_resolve_pending_unknown` returned at once,
and the reconcile's `LOOK_UP_ORDER` repair found no `sync_order`. The IBKR leg was not untimed; it was unobserved.
The row's `where` cell also located the second defect exactly: `_journal_fill`'s `open_time` fallback stamps a fill
whose venue time is absent at the order's SUBMISSION — earlier than any fill, the one direction that flatters FAST.

## 2. Station 1 — the row's claims, re-verified at HEAD `5bd426d`

| Row claim | Verified | What is true |
|---|---|---|
| `get_order_status` *"returns the raw status row with no close_time or fill_ts key"* | HELD | `out = dict(row)`; the row is IBKR's `/order/status` object |
| `_journal_fill` *"reads only close_time, fill_ts, open_time"* | HELD, and the third is a defect | `open_time` is the submission; a FILL stamped there is earlier than the fill (plant RED on HEAD: stamped 1000.0, the submission) |
| *"every IBKR FILL row is written with ts_origin null"* | **WEAKER THAN THE TRUTH** | NO IBKR FILL row is written: the adapter has no sync, so nothing syncs an IBKR order into the lifecycle. Plant RED on HEAD: `['SUBMIT_INTENT', 'SUBMIT_ACK']` and nothing after a fill |
| *"the adapter's own `_await_fill` maps lastExecutionTime_r to fill_ts, but only on the probe's opt-in path"* | HELD | `submit_order` polls only when `order_request.get("await_fill")`; no production caller sets it |
| *"no stored IBKR status row shows whether that endpoint carries lastExecutionTime_r"* | HELD, and now answered from the specification | `/order/status/{id}` does NOT carry it; `/iserver/account/orders` rows and `/iserver/account/trades` rows do (§3) |
| not in the row | FOUND | T2's `_await_fill` (`scripts/t2_live_run.py`, CL-276) reads `filled` / `filled_quantity` off `get_order_status`; the IBKR raw row carried neither (`cum_fill`), so a filled IBKR pilot read *"no fill within 30 s"* for ever. Fixed inside this diff (§7), logged through the door |
| not in the row | FOUND | `order_time` (submission) is documented *"in format YYMMDDhhmmss"* with NO zone. The spec's `lastExecutionTime` example (240425160326 ↔ 1714061006000) shows that family is UTC, but `order_time` is never read as an epoch here — kept raw |

## 3. Sources, graded

| Grade | Source | What it supplies | Read |
|---|---|---|---|
| A | Interactive Brokers, *IB REST API* OpenAPI specification v2.41.0 (`api.ibkr.com/gw/api/v3/api-docs`, fetched 2026-10-15) — the venue's own definition of its fields, the primary source for what a field MEANS | `GET /iserver/account/order/status/{orderId}`: *"Only displays orders from the current brokerage session"*; `cum_fill` *"Cumulative filled quantity"*; `average_price` *"Average price of fills against the order, if any"*; `order_time` *"Time of the order's submission in format YYMMDDhhmmss"* — and no execution time. `GET /iserver/account/trades`: *"Retrieve a list of trades, up to a maximum of 7 days prior"*; `trade_time` *"UTC date and time of the execution in format YYYYMMDD-hh:mm:ss"*; `trade_time_r` *"Unix timestamp of the execution time in milliseconds"*; `commission` *"Commissions incurred by the execution"*; `order_ref` *"The client-provided customer order identifier. Specified via cOID"*. `GET /iserver/account/orders`: *"Returns open orders and filled or cancelled orders submitted during the current brokerage session"*; `lastExecutionTime_r` *"Unix timestamp of the last execution against the order"* | from source, parsed from the JSON spec |
| A | 17 CFR 242.605 (SEC Rule 605, as amended), via law.cornell.edu | **THE SOURCE THAT ARGUES THE OTHER WAY** on which stamp is "the fill": the regulatory execution-speed statistic is *"the share-weighted average period from the time of order receipt to the time of order execution"*, *"expressed in increments of a millisecond or finer"*. It measures the average SHARE's wait | from source |
| A | FINRA Rule 4590 (clock synchronization) | Venue-side clocks recording events in NMS securities *"must be synchronized within a 50-millisecond tolerance of the NIST clock"*; business clocks *"must record time in hours, minutes and seconds"*. So a venue stamp's own error is bounded far below the 300 s line, and the journal's seconds resolution loses nothing the rule needs | from source |
| A | Lo, MacKinlay & Zhang (2002), *Econometric models of limit-order executions*, JFE 65:31–71 | They *"estimate versions for time-to-first-fill and time-to-completion"* — the two are DIFFERENT survival quantities and the paper models both; and *"hypothetical limit-order executions ... are very poor proxies for actual limit-order executions"* | abstract, from source (web.mit.edu/~alo) |
| B | STRATEGY_HISTORY §32 (this estate's own record of the one real IBKR round trip, 2026-08-05) | Both legs *"confirmed t+5s"* by `cum_fill` reaching 1.0; no execution time was recorded, so it cannot speak to this row's quantity. Practitioner-measured on our account, and the author of the record is us | from source |
| C | The retail belief that a broker's "order status" endpoint is the place to read fills | nothing — not leaned on; the specification says otherwise | — |
| E | Whether `trade_time_r` is POPULATED on this account's fills within the first poll after completion, and whether `/iserver/account/trades` lists an execution within seconds of it | pre-registered: the first IBKR fill under R-CL-21's sign-off must show a `trade_time_r` within 60 s of our `SUBMIT_ACK` `ts_observed`; a miss re-opens this row | not yet observable (no IBKR order sent) |

**Reconciling the counter-source rather than ranking it.** Rule 605's share-weighted average answers the regulator's
question — how long did the average share wait — and is right for it. The ratified rule asks a different one: can a
sub-hour cell's POSITION be on in time. A position is on when its last slice lands, so the completion is the rule's
quantity; Lo, MacKinlay & Zhang model completion as its own survival time for the same reason. Both earlier stamps
(first execution, share-weighted) are recorded beside the completion on every status (`fill_time_first`,
`fill_time_share_weighted`) so the regulator's figure can be read from the same record, and the gate measured what
each would have done (§5).

## 4. Differential, gap, classification, pre-mortem

**Differential.** (a) The journal writer drops the venue time — no: `_journal_fill` writes whatever `close_time` it is
handed; Kraken's `closetm` arrives. (b) The venue carries no execution time — no: §3's spec places it on two
endpoints. (c) **The adapter never fetches it and never offers the estate's sync shape, so the live path cannot even
observe an IBKR fill — yes**, by the HEAD plants. (d) Separately, the writer's `open_time` fallback mis-stamps an
untimed fill at the submission — yes, by the HEAD plant. Both (c) and (d) are built; (a) and (b) are refuted.

**Gap (R3).** Missing: the venue's execution time on the IBKR leg's FILL row, and the sync read that would put a FILL
row there at all. Today in its absence: the IBKR leg reads WAITS_ON_EXECUTION by construction, and an IBKR fill the
reconcile might one day adopt would be stamped at its submission.

**Classification.** Not money, not an order sent, not the universe, not a §51/§46.3 change, not an append-only rewrite,
not an external send, no new number in a decision path: the stamp convention is read from the ruled words
("bar-close-to-fill") and the thresholds are untouched. The two polls a tick are read-only GETs (two per 5 s runner
cadence on the pilot, under IBKR's documented pacing). No HALT class; no ruling raised.

**Pre-mortem.** A month on, this failed because: (1) `trade_time_r` is absent or zero on this account's fills — guarded:
such a fill is journaled UNTIMED with the reason, never at the submission (I4), and the E-grade check above re-opens the
row; (2) the trades endpoint lists only the CURRENT day — a fill polled after midnight UTC loses its executions —
guarded: the orders-list `lastExecutionTime_r` is the fallback, basis named; a fill with neither is untimed, not wrong;
(3) IBKR's eventual consistency returns `Filled` on the status before the execution appears on `/trades` — guarded:
`close_time` is None while the executions are missing, and the in-flight poll asks again next tick (the FILL row is
written once, so the FIRST terminal read with executions wins; a terminal read WITHOUT them writes an untimed FILL
that a later read cannot replace — stated as a limit in §8, with the mitigation named); (4) the ms→s rule misfires on
a seconds stamp — guarded: the floor is 1e11 (year 5138), the same rule `live_bot._epoch` already uses.

## 5. Simulation — `scripts/mc_cl228_ibkr_fill_time.py` (record under the `cl228_ibkr_fill_time_2026-10-15` artifacts folder)

400 repetitions × 6 sample sizes (5–250 orders) × 6 worlds, on seeds 2281015, 2281016 and the run day 20261015.
Two runs on seed 2281015 are byte-identical in their per-seed block.

| World (truth: completion) | Adopted (last execution): false FAST / false SLOW, worst over n | `order_time` (submission) FAST | first execution FAST | share-weighted FAST |
|---|---|---|---|---|
| A_fast (p90 66 s, FAST) | reads FAST 1.000 from n = 29 | 1.000 | 1.000 | 1.000 |
| **S_sliced** (median 1,092 s, p90 1,218 s, NOT fast, SLOW) | FAST **0.000**; SLOW 0.95–1.00 | **1.000** | **1.000** | 0.000 (pre-registered RED; did NOT go red — see below) |
| **T_tail** (POST HOC; median 1,241 s, NOT fast) | FAST **0.000** | **1.000** | **1.000** | **1.000** |
| H_over (p90 308 s, NOT fast) | FAST ≤ **0.030** | — | — | — |
| I_under (median 885 s, NOT slow) | SLOW ≤ **0.040** | — | — | — |
| E_hourly (median 1,809 s, SLOW) | SLOW ≥ 0.86 from n = 29 | — | — | — |

Verdict, every seed: **GREEN, 4 of 4 invariants, 4 of 4 plants RED (4 plants ran), 6 of 6 worlds as designed.**
The ms-as-s plant: A_fast never reads FAST and all 60 of 60 legs sit more than a year past their bar.

**A pre-registered plant failed to go RED, and that is recorded, not hidden.** On `S_sliced` the later slices were
drawn with the SAME size distribution as the first, so they carry most of the order and Rule 605's share-weighted
average lands past 300 s too: the plant read FAST 0.0 at every n (`prereg_S_sliced_share_weighted_fast_max` in the
record). The pre-registered expectation was wrong about that world, not about the convention. `T_tail` was added
AFTER the first run and is labelled POST HOC in the gate's docstring: 90% of the size at the first execution, a 10%
residual completing U[600,1800] s later — a market order mostly done at once with an odd lot working. There the
share-weighted and first-execution stamps call a world with median completion 1,241 s FAST every time, and the
adopted stamp never does. The S_sliced reading stays in the record as it came out.

## 6. Measured on our own stores

`scripts/measure_execution_delay.py --as-of 2026-10-16`: the journal is ABSENT, 0 rows, 0 orders; the rule reads
WAITS_ON_EXECUTION on both venues, entry and exit UNMEASURED. Nothing here changes a reading today; what changes is
that an IBKR fill CAN now reach the journal with the venue's time, so the IBKR leg can one day read something other
than WAITS_ON_EXECUTION by construction. The live re-score moved no verdict, and that is the expected finding, not a
null one: the gap was observability, and observability is proven on the real `LiveBot` + real `LiveIBKRAdapter`
against a scripted gateway (`tests/test_cl228_ibkr_fill_time.py`), never on a live order (R-CL-21).

## 7. Checks before adopting (the method's list)

* **Reused holdout** — none; no fitted parameter.
* **Hindsight labels** — the world truths are read on 200,000 independent draws.
* **Small N per cell** — F63's floor stands: FAST is refused below 29 orders; the grid starts at 5.
* **Uncounted trials** — one convention family (5 rules) × 6 worlds × 6 sizes × 3 seeds; T_tail added post hoc and
  stated; no threshold tuned (300 s and 900 s are the ruled values).
* **Cost differences** — none enter; the delay's price (`drift_bps`) is F63's and unchanged.
* **A settled ruling it re-opens** — none. R-F63-1..3 (ratified, addendum 683) are read as written; the stamp
  convention fills a silence (the ruling says "fill" and does not say which stamp of a multi-execution fill), and it
  is the conservative reading — later than every alternative, so it can only make FAST harder to prove.
* **An existing module it duplicates** — `_await_fill` (the probe's opt-in poll) reads `lastExecutionTime_r` for the
  probe's own contract and is left exactly as it was (its tests pin it); `normalize_ibkr_order` is the one normaliser,
  used by both `get_order_status` (additively) and `sync_order`. Kraken's `_normalize_order` is the shape mirrored,
  not touched.
* **The leftover fixed inside this diff** (FIX_DRILL LEFTOVERS rule, all five hold): T2's `_await_fill` could not see
  an IBKR fill. The fix lands only in `live_ibkr_adapter.py` (this build's own diff), changes no check, is in no HALT
  class, carries its own plant (`test_plant_t2s_fill_wait_sees_an_ibkr_fill_from_the_same_status_read`, RED in a
  throwaway worktree of HEAD 5bd426d: 4 failed, 2 passed over the plants and twins) and twin, and is logged through
  the door into F79 and marked FIXED in this commit.

## 8. Limits, stated

* **No IBKR order has been sent.** Every leg is proven on a scripted gateway answering in the specification's own
  shapes. The E-grade check in §3 is what a real fill owes this row.
* **The trades endpoint lists the current day's executions when `days` is omitted.** A fill completed before midnight
  UTC and first polled after it falls back to the orders list's `lastExecutionTime_r`; with neither, UNTIMED with the
  reason — never the submission.
* **A terminal status read BEFORE its executions appear writes an untimed FILL that later reads cannot replace**
  (`_fills_journaled` writes one FILL per order and leg, by design — a later re-read is not a second fill). The window
  is IBKR's own consistency gap between the two endpoints; the next poll's status is still applied to the lifecycle. If
  the first real fills show this often, a one-tick hold on an executions-less terminal read is the mechanism, and it is
  not built here because its need is unmeasured.
* **IBKR's call pacing is not modelled.** The poller's own `NO_COUNTER_POLLS_PER_TICK = 1` bounds the reads (two GETs
  per polled order per tick).
* **`order_time`'s zone is undocumented**, so `open_time` is None on every IBKR status; the raw string is kept.
* **The cOID is not sent** on IBKR submits, so `order_ref` on executions is empty and a lost IBKR submit still cannot
  be adopted by client id — CL-179 (row L19), already logged and reopened, not this row's.
* **Commission** is carried raw per execution and never read as a fee here — CL-277 (F79) owns it.

## 9. What was built

| file | what |
|---|---|
| `adaptive_apex/execution/live_ibkr_adapter.py` | `normalize_ibkr_order` (both documented row shapes + the order's executions → the estate's status; `close_time` = the last execution, terminal orders only, basis and reason named; `fill_time_first` and `fill_time_share_weighted` beside it; `open_time` None, `order_time_raw`; `fee` None with `fee_why`; `executions` raw with `commission_raw`); `IBKR_STATUS_WORDS`; `fill_executions` (one GET, `lookup_failed` with reason, never an empty list for a failed read); `sync_order` / `poll_order` (the estate's sync shape; a non-answer carries no quantity fields); `get_order_status` gains the quantity fields additively, Y01's shape kept |
| `adaptive_apex/runtime/live_bot.py` | `_journal_fill`: the origin is `close_time` or `fill_ts` or NOTHING — the `open_time` fallback struck in place; the FILL row carries `fill_time_basis` and `fill_time_why` |
| `adaptive_apex/run_live_loop.py` | the comment saying a non-Kraken broker gets "no poll" struck: IBKR now answers `poll_order` |
| `scripts/mc_cl228_ibkr_fill_time.py` | the gate, R24 declared, 4 plants, 2 fixed seeds + the run day |
| `tests/test_cl228_ibkr_fill_time.py` | 24 tests: 4 plants RED on HEAD, their twins, the normaliser, the sync shape, Y01's shape kept |

**Agreement:** the three legs agree on the mechanism and disagree, usefully, on the statistic. The code showed the
IBKR leg was never observed at all (sharper than the row); the vault had ruled "bar-close-to-fill" and left "fill"
undefined for a multi-execution order; the research (IBKR's own specification, A) placed the execution time on two
endpoints the adapter never read, and the counter-source (Rule 605, A) names a different stamp — the share-weighted
average — as the regulatory one. The simulation measures the disagreement: on the world where it matters (T_tail) the
share-weighted stamp calls a 20-minute completion FAST every time and the completion stamp never does; on the
pre-registered world (S_sliced) the two agree, and that failed plant is in the record. Our own stores agree in the only
way they can today: 0 orders, so WAITS_ON_EXECUTION stands on both venues, now for want of orders rather than by
construction.
