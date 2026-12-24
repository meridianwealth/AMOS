# R-CL1576 — the close reads the acts a ruling owes on its rows

Session A13, 2026-12-24, F345 / CL-1576 (eng). Carrier of CL-1045's leftover.

## 1. Route (R4)

**The claim, with its file and quote.** Addendum 1557 LEFTOVERS (F273 / CL-1045): "LIMIT — tools/handoff_check.py
does not yet refuse a close while tools/ruled_acts.py --cluster exits 1, as that file is not in this claim
(amos-assistant routes it as a new row)". Answered at step 2 (the failing thing's own docstring):
`adaptive_apex/governance/ruled_acts.py` says "WHAT IT DOES NOT DO. It flips nothing and refuses nothing: every
state is a reading, and the act stays with the row's owner". `git grep ruled_acts` over tools, adaptive_apex and
scripts: only `tools/ruled_acts.py` and `tools/record_ruling.py` (which prints the acts at record time). Neither
`governance/handoff_check.py` nor `tools/close_queue.py` reads it. The defect claim survives.

## 2. Check what exists

`ruled_acts.owed_by_rows(rows, root, ledger_text)` already reads the declared switches on given rows: the
reading exists, only its consumer at the close is missing. `handoff_check.check_rows` is check R; CL-890 and
CL-961 already extend R with legs read over R's own rows, and set the convention for an unreadable leg (said on
the line, never a refusal by itself). No duplicate module.

## 3. Measure on our stores

Measured on the live tree 2026-12-24 (`tools/ruled_acts.py`, run in the shared tree): "RULED, NOT APPLIED: 0 of 9
declared switches owe an act or are missing" (5 APPLIED, 3 HELD, 1 ON_CONDITION). So the build refuses no close
queued today; it closes the window CL-1045 measured on 2026-12-03, when four ruled switches still read held while
closes were queued on three of their clusters.

## 4. Differential

- **G1 (taken): the close never reads the census.** Separates from G2 by the grep in section 1: no reader.
- **G2: the census exists but is wrong about what is owed.** Rejected: CL-1045's own tests pin its states, and
  today's reading agrees with the files (each APPLIED literal reads its ruled value).
- **G3: the act belongs to the row's later owner, not the closing hand.** Rejected for the close: a switch's row
  is on this hand (board or hand rows), so the act is this hand's; a row moved away leaves the hand's rows and is
  not read here.

## 5. Gap (R3)

**Missing:** a refusal at the close for a ruled act still owed on the hand's rows. **Today:** check R reads only
whether rows are folded; a cluster closes with the act undone and the census then lists it under "NO OPEN HAND".

**What the mechanism does that the check does not require:** it names the act itself on R's line (file::literal,
the ruled value, the held test to retire), refuses on a MISSING literal (a stale registry, which the row never
mentioned), reads the board's rows and the hand's rows alike (a row moved in is read), and says an unreadable
census rather than reading it as none owed.

## 6. Classification

Engineering. No money, venue order, universe, compliance, amendment, append-only rewrite, external send, or new
number in a decision path: a close-route reading of an existing census over its existing states.

## 7. Pre-mortem

Assume it failed in a month: (a) a ruling recorded after a hand's build makes its close fail for an act the
builder could not have known; that is the intended outcome, the act is owed and R names it. (b) The registry
names a row that sits on a cluster unrelated to the switch; R fails the wrong close; the line names the row and
ruling so the registry is corrected (CL-1045's to own). (c) The census raises on every close (a broken
registry); closes pass with "ruled acts UNREAD" said, which the nightly re-verify and `tools/ruled_acts.py` still
show. (d) The ledger the close reads is HEAD's while the files are the tree's; the same pair
`tools/ruled_acts.py` reads.

## 8. Research, graded

| Grade | # | Source | Finding |
|---|---|---|---|
| D | S1 | `tools/ruled_acts.py` on the live tree, 2026-12-24 | 0 of 9 owed; the reading the close now consumes. |
| D | S2 (argues the other way) | `ruled_acts.py`'s own docstring: "It flips nothing and refuses nothing" | a census was built as a reading on purpose; this build keeps it one (it still writes and flips nothing) and puts the refusal in the close, which owns refusals. |
| A | S3 | Reason, J. (1990), *Human Error*, Cambridge University Press: latent conditions and the defence-in-depth view of closure checks | NOT USED: not read in full here; nothing rests on it |

**Graded leg: none read in full**

This wires an existing reading of our own record into our own close; no external source bears on it.

## 9. Reconciliation

Code: the census is built and the close does not read it. Vault/ledger: CL-1045's addendum names the wiring as
owed (an unbuilt intent, its claim did not hold the file). Research: none. They agree once the intent is built.

## 10. Simulation leg

**Simulation leg (planted run):** tests/test_cl1576_close_reads_ruled_acts.py

No figure, threshold or policy moves; the leg is the plants.

## 11. Break-test before adopting

Reused holdout / hindsight labels: none fitted. Small N: 9 declared switches, all read. Uncounted trials: one
design. Cost: one AST read per declared switch on the hand's rows per close. A settled ruling re-opened: none
(addendum 773's six checks stand; R is extended as CL-890 and CL-961 extended it). A duplicate module: none,
`owed_by_rows` is reused.

## 12. Plants

On HEAD 176680d6 (`research/cl1576/plants_on_head_176680d6.txt`): 5 collected, 4 failed (the unapplied act, the
missing switch, the unread census, the rows read), 1 passed (the twin: APPLIED, HELD, ON_CONDITION pass).

## 13. Agreement

**Agreement:** the ledger's leftover, the census's own docstring and the grep agree on one missing consumer, and
the build adds only that consumer. Disagreement, stated: a ruled BUILD (not a literal) still has no byte the
census can read, so the close cannot refuse on it; that stays CL-1045's stated limit.
