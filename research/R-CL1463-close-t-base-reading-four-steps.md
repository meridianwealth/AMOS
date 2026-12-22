# R-CL1463-1 — the close's T check has no base reading

F347-CLOSE-T-BASE-READING, row CL-1463. Session A12, worktree wt-A12,
2026-12-22. Four steps, one commit each. Researched at 9fbd3b36.

**Four-step: step 1 of 4**

**Why this note exists.** CL-1463 was split out of CL-1223 (F257, session A9,
vault 23fbe81, `Residual: CL-1463`). Its own ruling cell: *"YES — re-opens
R-F91-7 (RATIFIED) and CL-706's terms; four steps to READY, then ask through
amos-assistant; never built provisionally"*. The dispatcher handed it to A12 on
2026-12-22 (batch B-2026-12-22) with the standing ruling-held text, *"build the
recommendation PROVISIONAL ... only a kept kind waits at the ask"*. The two
disagree. By R4 clause (a) that disagreement is itself a finding: it is put to
amos-assistant with this note, and nothing is built until it is answered.

## The question

The code, `adaptive_apex/governance/handoff_check.py` `_judge_reds`: *"R-F91-7
(RATIFIED, E0-E6): each red is excused only by an OPEN fault row that passes
`judge_excuse`"*. `_check_tests` fails T on every red at the run's head that
`_judge_reds` leaves unowned. G, by contrast (CL-421, RULED at addendum 937):
*"RED on both is NAMED with its fault id and never blocks; RED on the fold and
GREEN on the base blocks the close as the fold's own regression."*

**The question for Hussain:** should T go on failing a close on every red no
exact-node OPEN row owns (R-F91-7, as ratified), or should T, like G, read
where a red stood before and after the fold, and block only on a red the fold
is the cause of?

Not in question: R-F91-7's exact-node excuse itself (kept in every option),
red_cause's labels (CL-599, never a verdict), CL-1457's door drafts (F74),
CL-946's batched close (shadow, gates only).

## 1. Step 1 — each option broken alone on the stores

### Route (R4)

Defect claim, with its file and quote: `adaptive_apex/governance/handoff_check.py`
`_check_tests` returns *"N failing test(s) of this cluster's selection"* for
every red `_judge_reds` leaves unowned. Step 1 (our own data) answered:
`data/governance/close_queue.jsonl` in the live tree, read by
`research/measure_cl1223_close_yield.py` and this note's
`research/measure_cl1463_base_reading.py`. Step 2 (the failing thing's own
docstring) bounds it: `red_cause.py` says *"A rule that excused a red because
it is 'red at HEAD as well' would have passed F142 wrongly"* (F142's own VAULT
row turned the red), so any base reading must hold the vault at the base too.
Step 6 (the ledger): R-F91-7 RATIFIED 2026-10-19 under addendum 785
(*"A red that no row names ... still fails"*, `research/R-F91-session-accountability.md`);
CL-861 FIXED 2026-11-19 (addendum 1341): every run starts at the working-line
tip.

### What exists (S3)

`tools/capability_inventory.py --check` on "base reading", "red at base",
"culprit", "rerun at head":
- `adaptive_apex/governance/red_cause.py` + `red_cause_probe.py` (CL-599): a
  per-red bisection from the hand-out day to the run's head, over code AND
  vault, in a clean `HeadWorktree`; labels OWN / PEER / ENV / UNKNOWN; at most
  `MAX_REDS = 4` reds a close; *"It never changes a verdict"*.
- `handoff_check.rerun_at_head` (CL-325): reds re-run at HEAD in a worktree;
  a red green there is dropped as LIVE_ONLY. **The one place T already drops a
  red no row owns**, on the ground that the code at HEAD is green.
- G's base reading (CL-421) and attribution by (parent, commit) pairs (CL-441).
- `adaptive_apex/governance/batch_close.py` (CL-946, SHADOW): a night's gate
  reds against the previous night; *gates only*, closes nothing.
- `adaptive_apex/governance/red_routing.py` (CL-958) and CL-1457's drafts:
  name and draft unowned standing reds for the door; excuse nothing.
- `adaptive_apex/governance/suite_lanes.py` (CL-378): the live-state manifest
  `tests/live_state_tests.json` (138 entries).

### Measured on this tree

Derived from data: the live `close_queue.jsonl` (2,536 rows),
`promotion_acts.jsonl` (42 nights, from 2026-12-07) and
`assignments/assignments.jsonl` (hand dates), read 2026-12-22 ~20:30Z.
Outputs: `research/cl1463/base_reading_since_2026-11-25.txt`,
`research/cl1463/base_reading_since_2026-12-14.txt`.

- Since 2026-11-25: 112 finished, **CLOSED 2**, NOT_CLOSED 93, DIED 16,
  REFUSED 1. 3 of 93 name an OWN red. T is the only failing check in 60.
- Since 2026-12-14 (CL-1463's own measurement date): 40 finished, **CLOSED 0**,
  NOT_CLOSED 36 (T alone 28, 1 with an OWN red). Submit to finish median 24.3
  days (p90 29.2).
- The test reds of the 60 T-only closes, by class: ENV 119 · first seen in a
  nightly only ON OR AFTER the submit 111 · in no nightly 110 · PEER 18 · red in
  a nightly BEFORE the hand 14 · located red at the hand-out day 5.
- Located causes over all NOT_CLOSED since 11-25: 226 "not located: over the
  4-red budget", 161 ENV, 31 over the probe budget, 11 "probe at the window's
  start could not run", 5 "already red at the window's start".
- The reds concentrate: `tests/test_health_freshness_wire.py` (two nodes) ENV
  in 28 closes each, and in **no** register row and not in the live-state
  manifest; `tests/test_cl1104_scheduled_store_writes.py::test_no_scheduled_process_gains_an_in_place_write`
  unlocated in 24 (rows CL-1104, CL-1418, CL-1475 name the file).

### The options, each broken alone

| | Option | What it would clear (upper bound: G, A, R never ran on a T-failed close) | Breaks |
|---|---|---|---|
| K | As ratified: only an exact-node OPEN row excuses; CL-1457's drafts feed the door | nothing by itself; 0 of 40 CLOSED since 12-14 | needs a row per standing red: 79 distinct ENV nodes and 143 distinct unlocated ones since 11-25; a row the closer logs is refused (LOGGER_IS_CLOSER), so no close can unblock itself |
| B | The row's own proposal, G's pattern: re-run each red at the fold's BASE; red at both is named, never blocks; green at base blocks | 3 of 60 (since 11-25), 2 of 28 (since 12-14) | the run is at the TIP (CL-861), 20+ days after the fold; a red a peer landed after the submit reads GREEN at the fold's base and so BLOCKS as "the fold's own": in 24 of 60 closes every red not cleared by B (or ENV) is one first seen after the submit |
| S | Read T at the head the session submitted (undo CL-861 for T only) | the post-submit reds (24 of 60 alone) | brings back CL-861's measured defect: reds fixed between submit and run fail the close (F125-…-200: 7 reds already fixed at HEAD); and G, A, R would read a different commit from T |
| W | Three points: re-run each red at the fold's base and at the submitted head (code and vault, clean worktree); block only a red that is red at the submitted head AND green at the base; every other red is NAMED with its reading | 29 of 60 (since 11-25), 21 of 28 (since 12-14): every red ENV, red before the hand, or first seen after the submit | two extra probes per red (about 35 s each plus the node, CL-878); excuses a red no row owns, which R-F91-7 refuses; a fold's own red turned by a VAULT edit must be read with the vault at base and head, or it passes (F142) |
| O | OWN-only: block only a red red_cause locates OWN | at most 57 of 60 | 221 reds since 11-25 were never located (over the 4-red budget); an unlocated red of the fold's own would PASS. Fails open on an unknown. **Refused here: cannot be made honest without locating every red.** |

**What the breaks say.** The row's own option B is the wrong reading for this
queue: the close does not read the fold's head, it reads the tip weeks later,
so "red at base" misses the reds that dominate the failures, which arrived
AFTER the fold. Only W separates the three times a red can begin (before the
hand, inside the fold, after the submit). ENV reds (119) are reds the code
does not have at the same commits; W reads them green at the submitted head in
a clean worktree, so they never block, by the same ground CL-325 already uses.

### Differential (step 4 of the drill)

- **D1. T reads one point in time** (the tip) and has no reading of when a red
  began. Separates from D2 by: the post-submit class (111 reds) is present in
  closes with no unowned standing red at all.
- **D2. Standing reds have no row** (CL-1457's gap, F74). Real, and K's only
  route; but a row cannot reach a red that arrived after the submit and before
  the run, which is most of them.
- **D3. The close reads a live-linked tree** (ENV: 119 reds; 67 of the ENV
  causes since 11-25 are *"red in the close's linked tree and green in an
  unlinked clean tree"*), and the live-state manifest misses
  `test_health_freshness_wire.py`. Real; a separate gap; logged through the
  door, not built here.

### Gap (R3), named

What is missing: a reading of WHEN each T red began relative to the fold
(before the hand, inside the fold, after the submit). What the system does
today in its absence: it reads one point, the tip at the run's start, and
fails the close on every red there that no exact-node row owns, whoever
caused it; red_cause measures who did, and is barred from the verdict.

### Classification (step 6)

The remedy changes the close's verdict and re-opens R-F91-7 (RATIFIED) and
the terms CL-706's per-commit record was built on. It adds no money, order,
universe or compliance path and no number in a trading decision path. By the
row's ruling cell it is Hussain's word, asked with these four steps READY.

### Pre-mortem (step 7)

Assume W was built and failed in a month. Why?
1. A fold's own red was turned by its VAULT commit and read red at base with
   the live vault: it passed (F142's case). *Answer:* both probes read the
   vault at that point's commit, as red_cause's already do.
2. A flaky red read green at the submitted head and passed. *Answer:* a red
   green at the submitted head is re-run once more there and must stay green
   (red_cause's confirming re-run).
3. The extra probes doubled the close's run time and the queue grew. *Answer:*
   measure probe seconds per red on the record before the build (CL-878's
   `Cause.seconds`); cap by count, and a red over the cap BLOCKS (fails closed),
   never passes.

FILES. `research/R-CL1463-close-t-base-reading-four-steps.md` (this note),
`research/measure_cl1463_base_reading.py`, `research/cl1463/base_reading_since_2026-11-25.txt`,
`research/cl1463/base_reading_since_2026-12-14.txt`.
