# R-F179 — the funnel's byte tail cuts its own window (CL-709)

Session A4, worktree wt-A4, 2026-11-13. Research HEAD 874d59da (the live
tree's HEAD at the time was f9ac0f81; neither touches the files read here
since 35ef28e0).

## 1. Route (R4)

**The claim (the row):** `adaptive_apex/health/creation_funnel.py` bounds both
judgement ledgers by a byte tail: *"_TAIL_BYTES = 4_000_000"* and *"if size >
max_bytes: fh.seek(size - max_bytes)"* in `_tail_rows`, called by
`measure_creation_funnel` for `bg_passes.jsonl` and `bg_failures.jsonl`. The
function then filters by a dated window (*"p_win = [r for r in passes if
_in_window(_day(r), today, window_days)]"*).

Steps, in order:

1. **Own cached data.** `data/loop_state/bg_failures.jsonl`, read 2026-11-13:
   28,233,487 bytes, 6,303 rows, 4,479 bytes a row. The 4 MB tail holds 160
   rows, the oldest dated 2026-11-11. The 7-day window to 2026-11-13 holds
   411 rows in the full file, 160 in the tail. The 14-day window holds 502 and
   160. The earliest in-window row of the 7-day window sits 10,323,278 bytes
   from the end; of the 14-day window, 12,317,361. The claim holds.
2. **Docstring.** `_tail_rows` says *"The newest rows of a JSONL file, reading
   at most max_bytes from the end"*. That is true of the function and says
   nothing about the window its caller needs. The module docstring's
   provenance block gives every window a basis (`STARVE_WINDOW_DAYS` derived
   from data, `PASS_RATE_WINDOW_DAYS` a priori) and gives `_TAIL_BYTES` none.
   R1: a figure with no basis. The window is the decision; the byte cap
   silently overrides it.
3. **Provenance and scope.** `TAIL_CELLS = 3000` is the one count-bounded
   read, and it is on `bg_progress.jsonl` (206 bytes a row, so 4 MB holds
   16,163 rows, five times the 3,000 asked). That read is correct and stays.
   The two dated reads are the defect.
4. **Consumers.** `measure_creation_funnel` feeds `monitors.py` Q26.P1,
   `watcher.creation_starving` (via `watcher._creation_snapshot`),
   `l_emitter._loops`, `funnel_constraint`, `alerts/activity.py` `_funnel`,
   and `research/shadow_proposals.py` `state_history` (each of the last 7
   days replayed as-of, which `scripts/mc_shadow_proposals.py` already names:
   *"the store CANNOT re-read it: creation_funnel._tail_rows caps at 4 MB, so
   an as-of read drifts as the ledger grows"*). Two more readers take the same
   byte tail of the same ledgers directly: `alerts/activity.py` `_judged_rows`
   (`_created`: the newest day's count, and `_funnel`'s route split), and
   `health/watcher.py` `_creation_snapshot` (the newest judged day).
5. **The store that records what happened.** The ledger is the record; the
   funnel's own output on 2026-11-13 says *"STARVING: 0 passes in 7d / 159
   judged"*, against 411 in the file.
6. **Ledger.** Addendum 1198 (F127) found it in replay and logged it; no
   disposition exists. The F118 note under `mc_shadow_proposals.py` pinned a
   fit series *because* of this cap and did not log the cap as a fault.

Step 1 answered. Clause (a): the shadow-proposal gate's docstring and the
funnel's provenance block are two owners that disagree about whether the
store can be re-read. That is the finding, not a question of which is right.

## 2. Differential

1. **The reader is byte-bounded where its question is date-bounded** (the
   candidate built). Separating evidence: the 7-day count moves 160 → 411 when
   the whole file is read, and nothing else in the function changes.
2. **The ledger grows without rotation, and the store, not the reader, is at
   fault** (rotate or compact `bg_failures.jsonl`). Separating evidence: a
   rotated ledger is still read by a window that can span the rotation; the
   reader would still need to read across segments by date. Rotation changes
   the cost of a full read, not its necessity. Not the gap. Logged as a
   consideration, not built.
3. **Read backwards until the date falls below the window** (the narrowest
   fix). **Refuted by measurement:** `run_on` is not monotone in file order.
   303 rows sit behind a newer one; lags run from 1 day (1,985 rows behind a
   newer one by one day) to 1,696 days (a row dated 2022-01-16 written after
   one dated 2026-09-08, at byte 1,213,978). A backward reader stopping at the
   first out-of-window row would cut the window at the first replayed row it
   met, which is this defect again in a new form.

## 3. Gap (R3)

**Missing:** a read of a judgement ledger that reaches every row its dated
window asks for, however large the ledger grows and in whatever order the rows
were written.

**What the system does today in its absence:** it counts whatever rows lie in
the last 4 MB, reports that count as the window's, and states the window in
the statement (*"in 7d"*). On 2026-11-13 the hunt judged 411 in seven days and
the funnel said 159. As the ledger grows the tail shortens in days; once the
tail's judged count drops under the floor of 20 a starving hunt reads IDLE
(WAITING), and the alarm the funnel exists for goes quiet. The newest pass
date (`last_pass_on`) is read from the same tail of `bg_passes.jsonl`
(167,569 bytes today); past 4 MB a 42-day drought would read as "no pass on
record".

**What the mechanism does that the check does not require:** the row's check
is "411, not 159". The build also (a) makes `last_pass_on` and
`last_nomination_on` reach the whole passes ledger; (b) gives the as-of
replays in `shadow_proposals.state_history` the same rows on any later day
except rows actually written later; (c) moves `activity._judged_rows` and
`watcher._creation_snapshot` onto the same reader, so the activity feed's
newest-day count and route split, and the watcher's newest day, cannot cut
either; (d) pins, by a plant, that the reader does not depend on file order,
so the refuted backward-stop optimisation cannot come back silently.

## 4. Classification

Health readers counting rows. No money, no venue order, no universe or
compliance act, no §51 or §46.3 amendment, no append-only rewrite, no
external send. **No new number in a decision path:** a figure is REMOVED
(`_TAIL_BYTES` from the judgement reads); the windows, floor and tail-cells
count are untouched. The one consumer near a decision is the shadow-proposal
seam, which *"Applies nothing: the human act is scripts/proposal_decide.py"*
(`scripts/loop_background.py`, the seam's comment); its gate reads the pinned
`FIT_SERIES`, not the store, so the gate's verdict cannot move. Engineering's
to build.

## 5. Pre-mortem

Assume this failed in a month. Why?

- **Cost.** A full read is paid by every caller: 0.22 s for 28 MB today
  (measured, read and parse), 0.09 s for the whole funnel measure with the
  tail. `state_history` replays 7 days, so up to about 1.6 s per sweep. If the
  ledger grows to 280 MB the sweep pays 16 s. Mitigation: the read keeps only
  rows of the judgement ledgers, streams lines (no whole-file string held),
  and the cost is recorded in the addendum so the next reader of it can
  decide on rotation (differential 2) with a number.
- **A caller wanted the tail.** `activity._hunt` and `_cells` want "the
  newest plan" and "the newest N cells", which a tail serves. They stay on the
  tail. Only dated reads move.
- **Memory.** 6,303 dicts held for one measure, released after. No cache is
  added, so a long-running loop holds nothing between calls.

## 6. Pre-registration

Before the fix, on HEAD:
- RED plant: a failures ledger with N rows dated in-window beyond 4 MB from
  the end, then more than 4 MB of rows dated today. HEAD's funnel counts only
  the tail's rows. Expected RED.
- RED plant: same shape on the passes ledger; HEAD's `last_pass_on` is None
  (the only hunt pass lies beyond the tail). Expected RED.
- RED plant: out-of-order rows (an old-dated replay row written after the
  in-window rows begin). The fixed reader still counts every in-window row.
  RED on HEAD only through the byte cut; the plant is the guard against the
  backward-stop optimisation.
- RED plant: `activity._created` and `_funnel` on a ledger beyond 4 MB.
- GREEN twin: a small ledger (under 4 MB) reads identically on HEAD and fixed.

## 7. Research (graded)

Sources are cited from the author's reading. **Not re-read this session**: no
quote is offered as verbatim.

| Source | Grade | Finding |
|---|---|---|
| O'Neil, Cheng, Gawlick and O'Neil, *The Log-Structured Merge-Tree* (Acta Informatica, 1996) | A (peer-reviewed; the design is replicated across LevelDB, RocksDB, Cassandra) | an append log answers a key-range question through an index over its segments, not by assuming a byte offset maps to a key; without an index the honest read is a scan |
| Kreps, Narkhede and Rao, *Kafka: a Distributed Messaging System for Log Processing* (NetDB 2011), and Kafka's time-index design (KIP-33) | B (practitioner, LinkedIn/Confluent, who sell Kafka and its hosting) | a time-bounded read of an append log uses a per-segment timestamp index, and because producer timestamps arrive out of order the index records each segment's MAXIMUM timestamp, so a lookup may read a segment early, never late. Shapes the rejection of differential 3 |
| Common log-rotation practice (logrotate, size- or day-based rotation) | C (operations practice, anecdote) | **argues the other way**: keep the reader cheap by bounding the store. Not leaned on |

**Reconciling the other way:** rotation bounds cost, not correctness. A
dated window still has to reach every segment that may hold a row in the
window, and in this ledger a row's date says nothing about its position (the
measured 1,696-day lag). Kafka's answer (B) is an index keyed on the maximum
date per segment, which is exactly the property a byte tail lacks. Neither
source supports a byte cap on a dated read. At today's cost a scan is the
honest read (A: without an index, scan); an index is the upgrade if the cost
becomes material.

## 8. Reconciliation

- **Code**: the dated readers cut by bytes; the count-bounded cells read is
  sound.
- **Vault**: CL-709 describes exactly the dated cut.
- **Research**: a dated read of an unindexed, out-of-order log is a scan.

**They disagree on one point:** `scripts/mc_shadow_proposals.py` records the
cap as a property of the store (*"the store CANNOT re-read it"*) and pinned
around it. That is an unbuilt intent read as a constraint: the store could
always be re-read; the reader would not. After the fix the as-of read still
moves when rows are written later with an old `run_on` (the measured lags), so
the gate's pinned series stays the right design and is not touched (R3: the
check is not changed in the same act).

**Agreement:** *(appended 2026-11-13, session A4.)* All three legs say a dated
window must reach every row dated inside it: the code's own window constants,
the vault row's measured 159 vs 411, and the research (a dated read of an
out-of-order log is a scan). The measurement settles the one design question:
303 inversions with lags up to 1,696 days refute a backward stop at the
cutoff. They disagree in one place, the shadow gate's note, which treated the
cap as a property of the store. That is an unbuilt intent, and it is left as
designed (above). The replay (section 12) moved 33 of 43 days from IDLE to
STARVING, in one direction only.

## 9. Measured on this tree

Live stores at C:/dev/AdaptiveApex/Adaptive_Apex_OneClick_Prod, read
2026-11-13 (scripts in the session scratchpad):
- `bg_failures.jsonl`: 28,233,487 bytes, 6,303 rows; tail 160 rows from
  2026-11-11; window 7 d 411 (tail 160), 14 d 502 (tail 160); 303 order
  inversions, lag histogram from 1 day (1,985) to 1,696 days.
- `bg_passes.jsonl`: 167,569 bytes, 57 rows, 3 inversions (worst 8 days).
- `bg_progress.jsonl`: 96,926,839 bytes, 470,163 rows, no `run_on`; the
  count-bounded read of 3,000 cells is covered 5x by the tail.
- Full read and parse of `bg_failures.jsonl`: 0.22 s. Funnel measure with the
  tail: 0.09 s.

## 10. Simulation

No figure, threshold or window moves, so no Monte Carlo is owed. The
mechanism that moves is which rows a dated read reaches; it is replayed on the
real record after the build (section 12).

## 11. Break test (step 14)

- **Reused holdout, hindsight labels:** none; no label is made.
- **Small N per cell:** the floor of 20 is untouched; the fix raises the N it
  sees.
- **Uncounted trials:** none created.
- **Cost differences:** none charged; read cost measured (section 9).
- **A settled ruling it re-opens:** none. F118's ruling (addendum 1013) pinned
  the shadow gate's fit series; that stays.
- **An existing module it duplicates:** `governance/jsonl_rows.lines` is the
  one line reader and is reused; `reporting/crew_projection._tail_rows` is a
  count-bounded tail (*"rows[-n:]"*) on other stores and is not a dated read.
  No module offers a dated full read of a JSONL store
  (`tools/capability_inventory.py --check "tail read"`: *"No module matches"*;
  grep of every `seek(size -` in adaptive_apex/, scripts/ and tools/: five
  sites, the two dated ones are this cluster's).

## 12. Replay after the build

(Recorded after the build: section appended below.)

*Recorded 2026-11-13 (session A4).* HEAD's funnel (`git show HEAD:adaptive_apex/health/creation_funnel.py`,
HEAD 7c543daa, loaded as a module apart) against the fixed one, `measure_creation_funnel(root, day)`
for every day 2026-10-02 to 2026-11-13, on the live tree's ledgers as they stand on 2026-11-13
(derived from data: `data/loop_state/bg_passes.jsonl` and `bg_failures.jsonl`).

- **43 of 43 days moved** in (hunt passes, hunt failures, state). The pass figures agree on every
  day: the passes ledger is under 4 MB, so the tail read it whole.
- **33 days moved state, every one IDLE to STARVING** (2026-10-09 to 2026-11-10). HEAD's tail
  begins on 2026-11-10, so for each earlier day it saw 0 failures and called the funnel idle
  when the hunt judged 22 to 221 rows in the window and passed none. None moved the other way.
- **The last three days, both STARVING, under-counted:** 62 vs 352 (11-11), 155 vs 438 (11-12),
  159 vs 411 (11-13).
- **Limit:** this replays each past day on TODAY's files. On the day itself the ledger was
  smaller and the tail reached further back, so this measures what a replay or audit of the
  record reads now, not what the live funnel printed then. The live 2026-11-13 figure (159 vs
  411) is the one measured on its own day.

**Found by this build's neighbour run, and fixed in it (an F127 regression, mine):** F127
(35ef28e0, addendum 1198) made the funnel's figures the hunt's, but `alerts/activity._funnel`
still printed a route breakdown over ALL passes beside the hunt count. On F129's planted
world it read *"IDLE: 0 passes (hold-premium 4)"*, and `tests/test_f129_activity_feed.py`
`test_the_twin_every_line_reads_its_planted_count` failed on HEAD with *"AssertionError:
['funnel']"*. F127's focused set did not include that file, and its audit of 16 pass-ledger
readers named `_created` but not `_funnel`. The line now says "hunt passes", "hunt failures" and
"last hunt pass", and prints nominations apart, counted by `creation_route.pass_kind`, the one
owner of the split. The twin is green. No check changed. One assertion in this build's own
uncommitted plant 4 was re-worded to "30 hunt failures" (7 collected before and after).

*Dated addition, 2026-11-18 (session A6, F74 / CL-322; a restatement, not new research):* this note grades
its sources in a table whose grade sits in a later column, and `tools/r24_conformance.py` reads a grade only in a
table's FIRST column. The rows below copy this note's OWN grades, unchanged, each citing the line it restates.
No source is added and none is regraded.

| Grade | Source, as graded in this note |
|---|---|
| A | O'Neil, Cheng, Gawlick and O'Neil, *The Log-Structured Merge-Tree* (Acta Informatica, 1996) (line 152) |
| B | Kreps, Narkhede and Rao, *Kafka: a Distributed Messaging System for Log Processing* (NetDB 2011), and Kafka's time-index design (KIP-33) (line 153) |
