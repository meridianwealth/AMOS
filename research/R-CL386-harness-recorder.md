# R-CL386-harness-recorder: the M11 harness stops appending planted trades to the live paper log

*F165-M11-HARNESS-PAPER-TEST-LOG / CL-386, session A7, worktree wt-A7, 2026-11-13. Handed by
amos-assistant on the board.*

## Route (R4)

- **Claim, with its file and quote:** `adaptive_apex/scenarios/apex_harness_m11.py` `_h2_drive`
  built its paper bot with `recorder=TradeRecorder(output_dir="artifacts/paper_test")`, a path
  relative to the working directory. In the live tree that is the append-only paper log.
- **Step 1, our own data:** measured on the live tree 2026-11-13: `artifacts/paper_test/decisions.jsonl`
  reads 4,403,169,059 bytes, last written 2026-11-12 22:01 (the row's own figure on 2026-10-23 was
  3,996,233,343 bytes).
- **Step 2, the docstring:** `_h2_drive` observes the runner's warm-up gate and returns rows and the
  runner; nothing in it reads the recorder.
- **Step 4, who consumes the value:** no module reads `artifacts/paper_test/` (a search of
  `adaptive_apex/`, `scripts/` and `tools/` for the path finds only the writers). The rows are
  written and never read.
- **Answered at step 4:** the defect stands: a write nothing reads, into an append-only store.

## Differential

1. **The harness writes the live log** (the one hard-coded writer the row names). Evidence for:
   the plant below, run on the code before the fix, created `artifacts/paper_test/decisions.jsonl`
   inside a fresh working directory.
2. **Tests write the live log themselves.** Evidence for, and it is ALSO true: three tests built
   their own runner with the same relative path (`tests/test_paper_live_runner.py`,
   `tests/test_restart_recovery.py`, `tests/test_window_continuity.py`; one's comment calls it
   "the test output directory").
3. **The recorder's own default** (`TradeRecorder()` writes `artifacts/paper`, relative): ruled out
   for the suite, because every test that builds a `PaperBot` passes an explicit recorder; it
   stays reachable by production code, which is not this row.

So the gap is 1 and 2 together.

## Gap (R3)

**What is missing:** a recording destination that belongs to the scenario drive. **What the system
does today in its absence:** every suite run, and every run of the three callers outside the suite
that drive this harness (`scripts/m14_gate_score.py`, `scripts/emit_register_rows.py`,
`adaptive_apex/reporting/l_emitter.py`), appends planted scenario trades to an append-only log that
a reader cannot tell from real paper trading. The sealed suite only EXEMPTED the 41 tests by name
(`tests/live_store_exemptions.json`, R-CL378-1).

**What the mechanism does that the check does not require:** the store guard only sees writes made
under pytest. The fix also stops the gate scorer, the register emitter and the L emitter appending
planted trades when they drive the harness outside the suite.

## Classification

None of the delegation interval's stop classes: no money, order, universe or compliance path; no
section 51 or 46.3 change; no append-only file rewritten (the live log is left as it is: its
existing planted rows are a separate question, a leftover below); no external send; no new number
in a decision path.

## Pre-mortem

"It failed in a month because": (a) a later test or tool copied the old relative path. Answered:
the guard now covers those tests with no exemption, so a copy fails the suite. (b) The returned
runner is ticked after its folder is removed. Answered: every caller reads the returned runner
for its warm-up snapshot only (`_h2_record`), and the twin test shows the rows are unchanged.
(c) Temporary folders pile up. Answered: each drive removes its own folder in a `finally`.

## Research

| Grade | Source | Bears on |
|---|---|---|
| A | Python documentation, `tempfile.mkdtemp` (creates a new directory "in the most secure manner possible", the caller removes it) and `shutil.rmtree` | a drive-owned folder, removed by its owner |
| A | pytest documentation, the `tmp_path` fixture | the test-side counterpart, used where a test can take a fixture |
| B | this estate's R-CL378-sealed-suite.md and R-CL378-1 (a fix deletes its exemption entries) | how the fix is proven: by removing the exemptions and letting the guard run |

No simulation was run: no figure, threshold or policy moves in this fix, so drill step 13 does not
apply.

## Reconciliation

The code ran the harness against a live path; the vault row (CL-386) named the harness and the
41 tests; the sealed-suite ruling (R-CL378-1) says a fix deletes its exemptions. The three agree.
The row's "reached by ... and others" understated the writers: three tests constructed the same
path themselves, which only reading them showed.

## Proof

- **Plant** `tests/test_f165_harness_recorder.py::test_the_paper_drive_writes_nothing_into_the_working_directory`:
  RED on the code before the fix (the drive created `artifacts`, `paper_test` and
  `decisions.jsonl` in a fresh working directory); GREEN after.
- **Twin** `...::test_the_paper_drive_still_returns_the_same_rows_from_any_working_directory`:
  GREEN before and after.
- **The 41 exemptions deleted**, and the 41 tests run with the store guard armed and no exemption:
  together with the two new tests and the four touched files, 123 collected, 123 passed.
  Before the edit, the four touched files: 86 collected, 86 passed.

**Agreement:** the measured leg (the live log grew 407 MB between 2026-10-23 and 2026-11-12 with
rows nothing reads) and the graded sources (a drive-owned folder removed by its owner; the
estate's rule that a fix deletes its exemptions) agree on the fix. No simulation leg exists for
this row, which is why the note says so rather than claiming one.

## Leftovers

- The 4.4 GB of planted rows already in the live log stay there: the file is append-only, and
  whether to archive, mark or keep them is a governance question, logged through the door.
- `TradeRecorder`'s and `LiveBot`'s cwd-relative defaults (`artifacts/paper`, `artifacts/live`)
  remain: not reached by the suite, and a production path is not this row's.
