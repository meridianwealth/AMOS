# R-CL689: the close queue's record keeps the gates that blocked a close

Session A9, worktree wt-A9, 2026-11-13. Cluster F140-CLOSE-COST, row CL-689, handed A10 to A9 on Hussain's "yes".
Grades: D is our own measurement or simulation, E is chosen a priori. External sources are graded A/B/C/E per addendum 411.

## Route (R4)

**The claim:** the close queue's record drops the reason a close failed G.
- FILE `adaptive_apex/governance/close_queue.py`, QUOTE `keep = [ln.strip()[:LINE_ROOM] for ln in text.splitlines()`, with `LINE_ROOM = 900`.
- FILE `adaptive_apex/governance/handoff_check.py` (`read_fold_gates`), QUOTE `+ (f"; the FOLD'S OWN regression: {'; '.join(blocks)}" if blocks else ""))`. This is the LAST clause of `why`.

Step 1, our own data, answered it. On `data/governance/close_queue.jsonl` (read only, 2026-11-13 ~20:10Z) there were 76 finished closes holding 166 stored lines. **9 lines were cut at 900**: 7 BAD G and 2 BAD T. Each cut line was compared with its whole line in the close's own output file under `data/governance/close_runs/`. **The blocking clause sat past character 900 in all 7 of the 7 cut G lines.** Those were F102-...-4, F145-...-12, F10-...-11, F140-...-13, F140-...-24, F142-...-73 and F160-...-85. The whole lines ran 1,417 to 3,762 characters. Step 2 confirms it is not intent: the constant's own comment says "the output file has the rest". The record's consumers (step 4) never read that file:
- `close_queue.report_lines` relays the stored line to amos-assistant;
- `status` prints it;
- `rerun_eligible` reads only the line's second word.

## Differential

1. **The record cuts lines** (storage). It is general: it also cut 2 T lines. It explains every one of the 7 G cases.
2. **G orders its decisive clause last** (wording). It is specific to G, and it is harmless on its own: a line kept whole loses nothing whatever its order.

What separates them: the 2 cut T lines carry no blocking clause, and they were still cut. So the cut is the gap, and the order only decides WHAT a cut loses. Both are real. The build closes (1) now. (2) touches `handoff_check.py`, which A3 holds whole for F137. It is carried as a LEFTOVER, because the tail-keeping cut below already makes (2) non-blocking.

## Gap

**Missing:** a record that keeps the part of a failing check's line that a reader acts on, and that says when it has cut anything.
**Today:** every line is cut at 900 characters without a mark. G's blocking gates are the line's END, so the relay shows the named pre-existing reds and drops the gates that failed the close. amos-assistant read F142-...-73 that way (the register row's evidence).

## Classification

This is engineering. It moves no money, places no venue order and touches neither the universe nor compliance. It amends neither §51 nor §46.3 and rewrites no append-only record. `LINE_ROOM` and `LINE_TAIL` are not in a decision path: they bound a display record, and no verdict reads them (`rerun_eligible` reads only the check letter, pinned by `test_the_rerun_reader_still_reads_the_check_letter`).

## Pre-mortem

Assume this fix failed within a month. The likely reasons, and what answers each:
- **A line grows past 8,000, and its blocking clause grows past 2,500.** That is about 12 or more blocking gates with run notes. The simulation states this as the limit. The marker says the output file holds the rest, so the cut is never silent.
- **Long lines bloat the relay's tokens** (F140's own complaint). The longest line measured is 3,762 characters, about 1k tokens, and it shows once per failed close. That is less than one re-read of the output file it replaces.
- **G's wording changes.** The plant builds its line with the real `read_fold_gates`, so a wording change breaks the test, not the record.

## Research, graded

| Grade | Source | Finding | Bearing |
|---|---|---|---|
| A | IETF RFC 5424, *The Syslog Protocol* (2009), §6.1 (standards-track, reviewed in the IETF process) | Receivers SHOULD accept 2,048 octets and MAY truncate longer messages | **Argues the other way**: cutting a record line is accepted practice. It does not say where. This build keeps the cut and moves it so the conclusion survives. |
| B | Nielsen Norman Group, K. Moran, *Inverted Pyramid: Writing for Comprehension* (2020). NN/g sells UX training and consulting | Readers act on the first part; put the conclusion first | Shapes the LEFTOVER: G's blocking clause belongs first. |
| E | Keep head and tail with an explicit elision marker | (worth pre-registering) | Simulated below. |

## Reconciliation

- **Code:** cut at 900 with no mark.
- **Vault:** the CL-689 row asks that the reason be readable on the record.
- **Research:** cutting is acceptable (A, RFC 5424), but the conclusion must survive (B).

Why they disagree: the 900 was **chosen a priori** before check G grew its named, peer and attribution clauses (CL-441, CL-450, CL-474). An unbuilt intent ("the output file has the rest") stood in for a reader who never opens that file. The reconciled design keeps a bound and keeps the end.

## Own measurement (measured on the live record, read only)

- 166 stored lines, 9 cut at 900, 7 of 7 cut G lines lost the blocking clause.
- Whole lengths of the cut lines: G 1,417 to 3,762, T 1,048 and 1,314.
- **After the fix**, `fit_line` keeps all 9 whole, since every one is under 8,000. Blocking clauses hidden: 0 of 7.

## Simulation

The script is `scripts/mc_cl689_line_room.py`. It writes 400 worlds per seed with the real `read_fold_gates`: 0 to 160 named reds, 1 to 12 blocking gates, and random run notes. It was run on seeds 7, 11 and 739933 (the run day's ordinal):
- **built** (`fit_line`): 0 errors in 1,200 worlds. The longest line was 31,102 characters, and 294 to 301 worlds per seed went past the room.
- **--plant-900:** 395 to 400 errors per seed. RED, exit 1.
- **--plant-no-tail** (the room raised alone): 294 to 301 errors per seed. Exactly the worlds past the room fail. RED, exit 1.
- **Limit:** the most blocks a kept tail held was 12, the worlds' maximum. Beyond about 12 blocking gates with full run notes, the tail cuts inside the blocking clause, and the marker says so.

The simulation covers every case the research raised: cutting (RFC 5424) and the conclusion-first order (NN/g), the latter via the no-tail plant.

## Break-test before adopting

Each of the seven checks:
- **Reused holdout:** none; worlds are fresh per seed.
- **Hindsight labels:** the truth is constructed, not read back.
- **Small N per cell:** 1,200 worlds.
- **Uncounted trials:** three rules, all reported.
- **Cost differences:** tokens, covered in the pre-mortem.
- **A settled ruling it re-opens:** none. Addendum 937's reading of G is untouched: the change is display only, and no verdict reads the line past its check letter.
- **An existing module it duplicates:** `tools/capability_inventory.py --check truncat` and `--check clip`, run 2026-11-13, return no line-fitting helper (their matches are unrelated scripts). `_run_record` keeps a tail of a gate's output (`RUN_TAIL_CHARS`), the same idea at a different seat.

## Build

`close_queue.fit_line(line, room=LINE_ROOM, tail=LINE_TAIL)` keeps a line whole up to `LINE_ROOM = 8000`. Past that it keeps the head, the marker `[... N characters more in the output file ...]` and the last `LINE_TAIL = 2500` characters.
- **LINE_ROOM is chosen a priori** at about twice the measured longest line, 3,762.
- **LINE_TAIL is chosen a priori.** The simulation measured it holding 12 blocking gates.
- The old constant is struck in place.

**What the mechanism does that the check does not require (R3):**
- it marks every cut on every check's line, not only G's;
- it keeps the end of any long line, so a T line's last failing tests also survive;
- it bounds the record against a 30k-character line.

The plant needs only that F142's blocks survive.

**Agreement:** all three legs agree that the cut, not G's order, is the gap. The live record measured it: 7 of 7 cut G lines lost their blocks, and 2 T lines were cut with no blocks to lose. The simulation's no-tail plant shows that raising the room alone fails on long lines. RFC 5424 (A) accepts a cut, which the build keeps. NN/g (B) says the conclusion goes first, which the build gets by keeping the tail. **Disagreement:** NN/g's order would put G's blocks first at the source. That is the LEFTOVER on `handoff_check.py` (held by A3), not needed for the record to keep them.

## Part 2, 2026-11-16 (session A9): G writes its decisive clause first

*Dated addition.* The LEFTOVER above is built now, because A9 holds `handoff_check.py` for F140. `read_fold_gates` keeps its count first and puts `the FOLD'S OWN regression` straight after it. Every other clause follows in its old order. No clause's words changed, and nothing reads the clauses' order: a search for each clause's words outside `handoff_check.py` found only the CL-689 test, the CL-689 gate and `test_fold_close_gates.py`, and all three test for containment. `red_cause.py` reads G's `detail`, not its line.

**What it does that the record's tail does not:**
- The blocks clause now survives up to about 8,000 characters in the head, against 2,500 in the tail.
- Any reader that keeps a line's head (a terminal, a relay preview, a person) sees the verdict first, which is NN/g's order (B).

**Plant and twin** (`tests/test_cl689_close_line_room.py`):
- The plant is a 160-named, 3-blocking G line past `LINE_ROOM`. It must name all three blocks in its head. It was RED on 4016f166.
- The twin is a G line with nothing blocking, which must read exactly as before. It was GREEN before and after.
- File count: 28 collected and 28 passed before; 30 and 30 after.

**Gate** (`scripts/mc_cl689_line_room.py`, seeds 7, 11, 739933 and 739936, 400 worlds each):

| Rule | Before part 2 | After part 2 | Exit |
|---|---|---|---|
| built | 0 errors | 0 errors | 0 |
| `--plant-900` | 395–400 errors a seed | 214–243 errors a seed | RED |
| `--plant-no-tail` | 294–301 errors a seed | 0 errors | GREEN on G lines |

- The no-tail plant's GREEN is the reorder's own evidence. The criterion is untouched; the gate's docstring carries the dated note.
- `clause_len` is now read from G's `detail`, so the limit it reports does not depend on where the clause sits.

**Focused set** (`tools/suite_time.py focused`, three paths): 554 collected, 554 passed.
