# R-CL732 — three standing-loop row readers read through `jsonl_rows.lines` (F98, CL-732)

Session A2, worktree wt-A2, 2026-11-16, researched and built at 266a429c. Row logged
by A10 through the door (vault cd65560, door lines 49249c3f), inherited by A2.

## Route (R4, the defect claim with its file and quote)

**Claim:** row readers the standing loops reach parse a JSON-lines store line by line
outside `jsonl_rows.lines`, so a row a restarted writer appended onto a hard stop's NUL
run is raised on or dropped.

- `adaptive_apex/governance/dispatcher.py` `read_rows`, at 266a429c:
  `line = line.strip().strip("\x00")` then `raise DispatchRefused(f"{p}: row {i + 1} is not JSON ({exc})")`.
  `strip("\x00")` removes only END runs; a line `fragment NUL... row` keeps the inner run
  and refuses.
- `adaptive_apex/prospecting/focus_allocator.py` `pending_promotion`: `except ValueError: continue`
  at both parses (lines 144 and 154): the whole line is skipped, the glued row with it.
- `adaptive_apex/health/nightly_task.py` `_rows` (found after the sync, not in the row):
  `except ValueError: continue  # a torn tail is not a record`.

**Step that answered:** step 2, the failing thing's own pin. `tests/test_cl544_nul_tail_readers.py`
`test_no_standing_loop_reads_a_row_store_unguarded` docstring: *"Every per-line `json.loads`
any member of LOOPS reaches survives a bad line or is declared"*, and the census's own rule
(`store_read_census.py` header, CL-672): *"A `try` alone"* is not guarded. Step 3 (provenance):
`dispatcher.read_rows` came with F160 (2c408339), `pending_promotion` with F170 (7b5b0979), both
after CL-672's census pin; `nightly_task._rows` is older (d81aee7e) and entered the loops' reach
through `alerts/rules.py` `nightly_task_failing` (a993a441, CL-726 part 2, landed 16:47Z today).

## Differential

1. **The readers are outside the guard (the row's reading).** Evidence for: the plants below are
   RED on 266a429c with exactly the predicted failure (DispatchRefused; `None` instead of the
   promotion; the stale promotion kept; one run row instead of two).
2. **The census over-reaches: these sites do not read a store a hard stop can damage**, and the
   fix is a `DECLARED_SITES` entry. Evidence against: all three read append-only stores written
   by loops (`data/governance/dispatch/batches.jsonl`, `data/prospecting/fabric_ledger.jsonl`,
   `data/health/nightly_task/task_results.jsonl`), the kind CL-544's 2026-11-04 crash loop damaged.
3. **The writers, not the readers, are the gap** (a write that cannot leave residue). Evidence
   against as the fix HERE: F98's own record (CL-544 / CL-672) already ruled readers survive
   residue because a hard stop's zero-fill is the filesystem's, not the writer's (Pillai 2014).

Separated by the plants (1 vs 2) and by the cluster's existing ruling (1 vs 3). **Chosen: 1.**

## Gap (R3)

**What is missing:** the NUL-run split on three readers in the loops' reach.
**What the system does today in its absence:** on a residue line, the dispatcher refuses to
dispatch (a stopped loop, the crash-loop shape of addendum 1069); the focus allocator returns no
promotion or a superseded one (applies a stale SHADOW_PROMOTION); the P1 nightly page reads a run
row as missing (a false MISSING page, or a FAILED night hidden). And the census test is red on
every close's T leg, so every cluster's close reads red.

## Classification

No money, venue order, universe, compliance, §51 / §46.3 amendment, append-only rewrite or
external send. **No new number:** no figure, threshold or policy changes; on an undamaged store
the readers return identical results (measured below). Engineering, no ruling.

## Pre-mortem — "this fix failed in a month: why?"

- A FOURTH reader enters the loops' reach in someone else's build and the census goes red again.
  This happened twice in a week (F160, F170) and a third time today (CL-726). The guard against it
  exists: `tools/suite_time.py focused --scanners` runs the scanners, and the drill's one-line
  focused command does not. Stated in the hand-off, not built here (it is CL-706's).
- `errors="replace"` hides a non-UTF-8 byte as U+FFFD instead of raising. Mirrors A10's
  `clear_rule._read` (3077a2e2); a garbage line still refuses (dispatcher) or is skipped
  (allocator, nightly) as each reader's policy was.
- Cost on the 80 MB ledger: measured below, +~12 ms per allocation.

## Research, graded

No new external research: R-CL544 and R-CL672 graded the sources this fix rests on
(Pillai et al. OSDI 2014 **A**; LevelDB `log_format.md` **B**, Google, nothing sold; RFC 8259 §7
**B**; RFC 9413 §4.2 **B**, the source arguing the other way). Read in
`research/R-CL672-guarded-line-readers.md` §"Research, graded". What they decide here: a reader
that skips the damaged line is not crash-correct merely because it survives (A); resync at the
end of the NUL run, not the next newline (B); the split never cuts a row (B); and, from the
contrary source, each reader keeps its own garbage policy, not widened (the twins pin it).

## Reconciliation (code, vault, research)

Code: `jsonl_rows.lines` is the estate's one implementation, and `clear_rule._read` (A10) the
model. Vault: CL-732's row names three sites; the fourth (`nightly_task._rows`) arrived after A10
measured at 3077a2e2, which is why the row does not name it: a stale-by-hours document, not a
disagreement. Research: as above. The three agree.

## Own measurement (on this tree's stores)

Measured 2026-11-16 on the live tree's stores (C:/dev/AdaptiveApex/Adaptive_Apex_OneClick_Prod):

| store | bytes | lines | lines with NUL | old == new | old s | new s |
|---|---|---|---|---|---|---|
| `data/governance/dispatch/batches.jsonl` | 4,916 | 6 | 0 | yes | 0.000 | 0.000 |
| `data/prospecting/fabric_ledger.jsonl` | 80,373,195 | 118,155 | 0 | yes (by fields: 2026-11-16, crypto/global/lookthrough-admitted displacing equity/DE/unclassified) | 0.105 / 0.101 | 0.119 / 0.112 |
| `data/health/nightly_task/task_results.jsonl` | 3,759 | 20 | 0 | yes | 0.000 | 0.000 |

**Derived from data:** the defect is LATENT today (no residue on any of the three), and the fix
is the identity on all three. (The first comparison of `pending_promotion` read `False`: two
copies of the `PendingPromotion` dataclass from two module loads compare unequal; by fields they
are identical.)

## Simulation

**No Monte Carlo is owed** (drill step 13): no figure, threshold or policy moves.

## Break-test before adopting (the seven items)

Reused holdout, hindsight labels, small N per cell, uncounted trials: none (no statistic).
Cost differences: +~12 ms per allocation read, measured. A settled ruling it re-opens: none; it
applies CL-672's. An existing module it duplicates: none; it CALLS `jsonl_rows.lines`.

## What the mechanism does that the check does not require (R3)

The census would go green on a `DECLARED_SITES` entry for each site. The build instead makes each
reader KEEP the glued row and resync after the run, which the plants pin by behaviour: the
dispatcher reads both batches, the allocator applies the promotion (and drops a superseded one),
and the nightly page sees the failed run.

**Agreement:** the three legs agree (code: the one splitter exists and is the model; vault: the
row, stale by one site; research: resync at the run's end, keep the reader's garbage policy).
They DISAGREE only on scope, and the code wins: the census names four sites at 266a429c, not three.

## Tests

`tests/test_cl732_loop_readers_through_lines.py`: 9 nodes. On 266a429c code the 4 plants are RED
and the 5 twins GREEN; built, 9/9 pass. `tests/test_cl544_nul_tail_readers.py`: 14/14, the
census test green. Focused (`tools/suite_time.py focused --scanners`, 49 files): 947 collected,
947 passed.
