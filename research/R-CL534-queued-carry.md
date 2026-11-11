# R-CL534 — grading a QUEUED carry: one token per carried order

F134-QUEUED-CARRY-UNGRADED, row CL-534. Session A7, worktree wt-A7,
2026-11-11. Pre-registration committed first (91c0a6a0,
`artifacts/mc_cl534_queued_carry/preregistration.md`).

## Route

**The defect claim, with its file and quote.** `adaptive_apex/testing/pending_carry.py`
at 8dc7cfa0, `carry_events`: *"if a.get("pending") is None or not
a.get("last_date") or not b.get("last_date"): continue"*. The delayed twin
writes `"pending": None` and carries its orders in `"pending_orders"`
(`adaptive_apex/testing/t1_paper.py`, `_step_paper_delayed`'s snapshot), and its
own docstring said so: *"`pending` stays None on this path: `pending_carry`
grades one-bar carries and is not handed a queue."*

R4's steps, in order:

1. **Our own cached data.** The live state ledger (`data/tester/t1_state.jsonl`,
   30,325 rows, measured 2026-11-11) holds **no** row with a `pending_orders`
   key, and the tester registry's 49 strategies are all `1d`. The defect is
   latent: no live token is ungraded today.
2. **The failing thing's own docstring.** `pending_carry`'s LIMITS section names
   the window and calendar limits; it names no queue. The twin's docstring
   names the gap in words (quoted above).
3. **Provenance and its scope.** The CL-412 grader was written for the one-bar
   engine (2026-10-27); the queue arrived with CL-523 (2026-11-04). The
   reader's scope predates the thing it must read.
4. **Who consumes the value.** `tests/test_pending_expiry.py`'s live lane
   (`live_report`, asserting no violation and no UNVERIFIABLE); the gates
   `scripts/mc_cl412_carried_decisions.py`, `scripts/mc_cl521_per_bar_writes.py`
   and `scripts/measure_cl521_per_bar_writes.py`. None reads a queue.
5. **The store that records what happened.** The state row records each queued
   order (`decision_bar`, `due_at`, side or target); the trade rows record
   `decision_bar` and the fill bar (CL-525); the consumed-bars record holds the
   dates the engine was handed (CL-480). The record is sufficient.
6. **The ledger.** Addendum 1067 (F16 / CL-523, CL-525) built the queue and
   logged this row; R-CL523-CL525 §(d): *"`pending_carry` grades one-bar
   carries only. A queued sub-day carry is graded by nothing"*.

Step 6 answered: the claim survives as a real gap, declared by its builder.

## Differential

Three candidate gaps, and what separates them.

* **G1, the reader.** `carry_events` builds no event from `pending_orders`, so
  the queue's tokens reach no verdict. *Evidence for:* the quote above; the
  plant `test_cl534_plant_a_carried_queued_order_that_vanished_is_graded` fails
  on HEAD with zero events.
* **G2, the record.** The twin does not write enough for any reader to grade a
  queue. *Evidence against:* step 5. Every fact the token rule needs is on a
  row already.
* **G3, the close-instant reader.** `cached_series_dates` returns None for every
  non-daily interval, so even a sub-day ONE-BAR carry reads UNVERIFIABLE.
  *Evidence for:* its own code, *"Any other interval ... is None —
  UNVERIFIABLE downstream"*. This is real and is part of the same gap: a
  sub-day carry of either kind could not be graded live.

G1 and G3 are both built; G2 is refuted. A fourth, found by RUNNING the gate
rather than reading the code, is in the engine and is recorded under
**Simulation**.

## Gap

**Missing:** a verdict for each order a delayed sub-day twin carries across a
tester cycle, and the dates and close instants a live grade of a sub-day series
needs. **What the system does today in its absence:** nothing. A queue the
stale rule should have dropped, a due order left waiting and an order that
disappeared are invisible, and the live lane passes because it sees no event.
**What the build does that the check does not require:** it grades every token
in BOTH directions (a wrong drop and a missed drop, a late fill and an early
one); it reads a sub-day series' dates from the record of what the engine was
handed rather than from a cache file that 4h and 8h series are resampled from;
it grades the one-bar decision the delayed path converts on its first step;
and it attributes each fill to its token through the trade rows, falling back
to a count only where those rows cannot be read.

## Classification

Not a HALT class. No money path, no venue order, no universe or compliance act,
no amendment, no rewrite of an append-only record, no external send, and no new
number in a decision path: the reader decides nothing, and the live lane test is
its only consumer. The engine leftover (below) changes what the twin RECORDS
when it drops a decision it was already dropping; no fill, price or position
moves. No ruling is raised and none is self-resolved.

## Pre-mortem

*Assume this failed in a month. Why?*

1. A sub-day holder arrives and the live lane goes red on UNVERIFIABLE because
   its consumed-bars record is missing for bars before CL-480 landed. *Answer:*
   that is the honest reading ("said, never passed"), not a false alarm; the
   record exists for every bar consumed since 2026-11-02, and every sub-day
   holder would be admitted after that.
2. The reader and the engine share an error in the close instants. *Answer:*
   stated as a limit; both read `intraday_session.close_instant`. The gate's
   `late` and `early` plants show the reader is not merely echoing the engine's
   own timing.
3. The trade rows are 55 MB and the live lane slows. *Answer:* they are read only
   when a queued token exists, and only lines naming that strategy are parsed.
4. A target engine trades on drift when a queued target equals the booked one,
   and the reader calls the fill unowed. *Answer:* an unowed token is never
   VANISHED; the owed check only adds verdicts where a fill was due.

## Research, graded

| Grade | Source | What it says | How it is used |
|---|---|---|---|
| A | Rozinat, A. and van der Aalst, W.M.P. (2008), "Conformance checking of processes based on monitoring real behavior", *Information Systems* 33(1): 64–95 | Token replay counts produced, consumed, missing and remaining tokens; a trace conforms only when none is missing and none remains | The token rule: each carried order is a token that must be consumed (filled at its due bar), remain correctly (not yet due) or be removed by the rule (expired). STUCK is a remaining token; VANISHED a consumed one with nothing to show |
| A | Knight, J.C. and Leveson, N.G. (1986), "An experimental evaluation of the assumption of independence in multiversion programming", *IEEE TSE* 12(1): 96–109 | Independently written versions of one specification fail together far more often than independence predicts | **The source that argues the other way:** an oracle that re-applies the engine's rule shares its errors. The reader never calls `_carried_is_stale`, `_from_iso` or `_stale_queue`, and the gate finds an affected world by comparing two ENGINES, never by a second copy of the rule |
| A | Barr, E.T., Harman, M., McMinn, P., Shahbaz, M. and Yoo, S. (2015), "The Oracle Problem in Software Testing: A Survey", *IEEE TSE* 41(5): 507–525 | Where no full specification exists, a partial oracle answers for some inputs | The reader is a partial oracle: it reads UNVERIFIABLE, never a pass, where it lacks the dates, the close instants or the decision bar |
| A | Leucker, M. and Schallhart, C. (2009), "A brief account of runtime verification", *J. Logic and Algebraic Programming* 78(5): 293–303 | Runtime verification checks a property over the trace a system actually produced | The reader grades the store the engine wrote, not a re-run of the engine |

A later paper by Berti and van der Aalst on reviving token-based replay was
found only as a secondary mention; its title and year were not confirmed this
session, so it is not cited. The count fallback's limit rests on our own
reasoning instead: a trade COUNT over one boundary cannot say which owed token
lacks its fill, so a short count marks every owed token of that boundary.

No B or C source was leaned on. **E**, worth pre-registering: whether a live
sub-day holder's queue ever crosses a session closure with an exit carried
overnight AND a stale cycle gap at once; the gate's session worlds exercise it,
the live estate has never produced one.

## Reconciliation

* **Code** (what runs): the delayed twin queues and the reader reads `pending`
  only, so the two disagree about what a carry is.
* **Vault** (what was ruled): R-CL521-3 (addendum 1065) and R-CL523-1 (addendum
  1067, the queue rule, provisional) define the queue's behaviour; CL-534's
  register row names the gap. Nothing ruled that a queue need not be graded.
* **Research**: token replay says every token must be accounted for.

**Why they disagreed:** an unbuilt intent. The queue was built after the reader,
and its builder logged the gap rather than widening its own build. No document
is stale and no assumption was overturned. Reconciled picture: the reader grades
every token of the queue the twin was ruled to keep.

## Measured on this tree

Measured 2026-11-11 against the live stores, read-only:
`data/tester/t1_state.jsonl` 30,325 rows, **0** with a `pending_orders` key;
`data/tester/registry.jsonl` 49 strategies, **49** at `1d`. So no token is
ungraded today and the change moves no live verdict. Derived from data, the
same day: `data/tester/telemetry.jsonl` is 55,161,899 bytes, which is why the
reader parses it only when a queued token exists. `data/tester/consumed_bars.jsonl`
is keyed `symbol|interval` with `date` and `prev_date` on every row
(`holder_restatement.new_consumed_rows`), so a sub-day series' dates as handed
to the engine are on the record.

## Simulation

`scripts/mc_cl534_queued_carry.py`, pre-registered at 91c0a6a0, runs the REAL
delayed twin over 300 worlds a seed (fixed seeds 20261111, 534, 134): continuous
and session venues, the 0/1 and the averaged engine, delays of 600 to 7,200 s,
and worlds that switch from next-close to delayed mid-life.

**Healthy: GREEN, 24 of 24 invariant checks**, zero violations and zero
UNVERIFIABLE on all three seeds. Per seed (20261111 / 534 / 134): CARRIED_ON
7,747 / 7,684 / 7,619; queued tokens FRESH_CONSUMED 3,724 / 3,684 / 3,725;
queued tokens EXPIRED_STALE 449 / 485 / 506; conversions carrying a pending
decision 134 / 107 / 117 (I8's floor is 20). The record is
`artifacts/mc_cl534_queued_carry/run_2026-11-11.json`.

| Arm | Reads | Affected worlds, a seed | Detected |
|---|---|---|---|
| `no_guard` | RED (I1) | 150 / 154 / 172 | every one, MISSED_STALE |
| `expire_always` | RED (I1) | 300 / 294 / 296 | every one, WRONG_EXPIRY |
| `late` | RED (I1) | 300 / 293 / 295 | every one, MISTIMED or STUCK |
| `early` | RED (I1) | 237 / 219 / 229 | every one, MISTIMED |
| `vanish` | RED (I1) | 300 / 293 / 296 | every one with the trade rows; the count fallback 300 / 292 / 296 of the worlds where the count falls short, every one |
| `blind_reader` | RED (I1, I3, I5, I8) | — | it grades no queued token, and reads 96 / 67 / 83 FALSE VANISHED on conversions it judges as one-bar carries: CL-534's finding, and worse than silence |

**Two defects were found by RUNNING the gate, neither by reading it.**

1. **In the engine (logged as CL-651, fixed here under the leftovers rule).** The
   first healthy run (40 worlds, seed 534) read 2 VANISHED. Both were one-bar
   decisions carried into a strategy's FIRST delayed step whose decision bar had
   left the window. `t1_paper._load_orders` returned no order because the bar is
   not in the window's close instants, so the decision disappeared with no
   `pending_expired`. The one-bar path records the same case as a window-only
   expiry. The reader was right. The fix (`_conversion_lost`) records the drop in
   the one-bar shape on the first bar processed. Plant
   `test_plant_a_converted_decision_outside_the_window_is_expired_on_the_record`
   is RED at 91c0a6a0 and green after; its twin is green before and after. No
   fill, price or position moves.
2. **In the gate (corrected to the pre-registered text, the invariant unchanged).**
   `affected()` first excluded every expiry whose window lacked the decision bar,
   which is wider than the registered I2 ("a changed expiry counts only where
   the SERIES can grade it"). In these worlds every stale expiry is of that
   shape, because a call's window is contiguous, so `no_guard` found zero
   affected worlds on all three seeds. Corrected to CL-412's Amendment 1 test,
   the series' own successor, it finds 150 to 172 a seed and detects every one.
   The pre-registration's text did not change and is not amended.

**Scenarios the research covers that the gate must not miss.** Token replay
names two failures: a token MISSING (consumed with nothing to show: `vanish`)
and a token REMAINING (`late`, where a due order is still queued at the cycle's
end: STUCK). Both are planted and both read RED. Knight and Leveson's
coincident failure is checked by construction: the gate never asks a second
copy of the token rule which worlds a plant affected, only whether two engines
disagree.

## Break test before adopting

* **Reused holdout:** none; the reader fits nothing.
* **Hindsight labels:** the grade is computed from what the engine was handed
  (the consumed record) and the rule's own inputs, never from a later bar.
* **Small N per cell:** I5 requires at least 20 of each queued verdict arm a
  seed; I8 at least 20 conversions.
* **Uncounted trials:** the gate's arms are its pre-registered seven; nothing
  was tuned between runs. Any change after the first run is an amendment in the
  pre-registration, dated.
* **Cost differences:** none; the reader charges nothing.
* **A settled ruling it re-opens:** none. R-CL521-3 and R-CL523-1 are read, not
  changed; the engine leftover records a drop the one-bar path already records.
* **An existing module it duplicates:** none. `tools/capability_inventory.py`
  `--check` on pending_orders, queued order, order lifecycle and carried
  decision returned only `pending_carry`'s own gates and `scripts/mc_cl479_close_safety.py`,
  which grades a live order's send-to-close path, not the paper queue.

**Agreement:** all three legs agree on the mechanism. The graded sources say
every token must be accounted for. Our stores hold every fact the account
needs, and none of them is ungraded today. The simulation shows the reader
accounts for every token of the real twin and catches each planted failure.
They DISAGREE in one place, and it is the finding: the simulation found the
engine itself losing a token at conversion (CL-651), which neither the code
reading nor the live store could show, because no live sub-day holder has
ever converted.
