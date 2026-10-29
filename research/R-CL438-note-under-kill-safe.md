# R-CL438: the in-block ledger note writer writes kill-safe

Session adaptive-apex-oneclick-prod-49, 2026-10-29. F98 / CL-438, built on
Hussain's "yes" to "prod-49 builds F98 now, yes or no?" (relayed by
amos-assistant). The build is `tools/fold_pending/note_under_addendum.py`
(`build`, `insert_note`, `_publish`), and the tests are
`tests/test_cl438_note_under_kill_safe.py`.

## Gap (R3, named before the build)

**Missing:** a kill-safe write. To put a dated note INSIDE a closed addendum
block, the tool must write the whole ledger. It did that with `write_text`
on the live `MILESTONE_LEDGER.md`, which truncates the file and then writes
about 7.3 MB.

**What the system did without it:**
- A kill, a full disk or an error after the open left a truncated ledger.
- The working copy routinely carries other sessions' uncommitted addenda,
  so git could not restore them.
- The tool's two proofs (only inserted lines added, heading order kept)
  read the bytes BEFORE the write, so they could not see the write.

**What the mechanism does that a check would not require:**
- Line endings are carried through untouched (`newline=""` both ways). The
  old write turned any CRLF ledger into LF, so every line would change.
- A rename a reader refuses is retried as a WHOLE write, still inside the
  append lock. A spent budget writes NOTHING. It never falls back to
  writing in place, unlike `durable_replace`'s `if_refused="in_place"`
  route, which exists for a kill switch and is not used here.
- After the rename, the tool reads the ledger back and requires exactly the
  bytes it built. That proves the write itself.

## Sources, graded

| Grade | Source | What it says | Used for |
|---|---|---|---|
| A | Pillai et al., "All File Systems Are Not Created Equal: On the Complexity of Crafting Crash-Consistent Applications", OSDI 2014, paraphrased | applications that overwrite a file in place lose or tear it on a crash; the portable update protocol writes a temporary file, flushes it, renames it over the target, and flushes the directory | the design: temp, fsync, rename, directory flush, which `durable_replace._write_whole` already does |
| A | Microsoft, `MoveFileExW` documentation (MOVEFILE_REPLACE_EXISTING), paraphrased | the rename replaces an existing file, and fails while another handle holds the target without delete sharing | why a reader can refuse the rename on Windows, and why the refusal is retried rather than falling back to an in-place write |
| B, **THE OPPOSING SOURCE** | the same OSDI 2014 paper's file-system survey, paraphrased | rename atomicity across a power loss depends on the file system and its mount options; a rename without a directory flush may not survive | the limit below: the guarantee measured here is against a process KILL, not a power cut. The directory flush is best-effort in `durable_replace._flush_dir` |

## Measurement on our own stores

- **The ledger at HEAD 5c6827bc:** 7,314,694 bytes. Every line ending is
  LF (0 CRLF), which `build` preserves either way.
- **One real insertion** into addendum 977 of a copy took 0.18 s. A diff
  against HEAD shows exactly two added lines (the note and its blank
  separator), placed after the block's FILES line and before addendum 979.
- **The incident behind the row** (2026-10-28): the tool's first call for
  the CL-430 note raised `OSError: [Errno 22]` at the open of the live
  ledger, because a reader held it. That was before truncation, so the
  ledger survived (7,222,722 bytes, 907 headings). Under the old write, the
  same error raised AFTER the open would have emptied it.

## Simulation

A kill simulation in 200 worlds per arm, seed 438. Each world copies the real
HEAD ledger, runs the tool in a child process, and kills it with
TerminateProcess after a delay drawn uniformly from 0.05 to 0.45 s, a span
that covers start-up, the read and the write. It then reads the ledger and
classes it as BEFORE, AFTER or TORN.

| Arm | BEFORE | AFTER | TORN |
|---|---|---|---|
| D: this build (temp + rename) | 116 | 84 | **0** |
| P: the twin, the pre-CL-438 in-place write | 91 | 90 | **19** (every one 0 bytes) |

- The twin's 19 torn worlds are the defect, reproduced: a kill inside the
  write window empties the ledger.
- Zero of 200 for this build puts the tear rate below 1.5% a kill at 95%
  (the rule of three). By construction it is zero, because the live file
  is touched only by the rename.

The fault plants in the tests break-test the build. With the in-place write
swapped back in, 3 of the 10 tests fail: the kill before the rename, the full
disk half way through the write, and the reader that refuses every rename.
The full-disk plant first passed against the in-place write because it
injected its own writer. It was rewritten to fault every file the DEFAULT
route opens for writing.

The simulation script is a scratch harness, not a committed gate (see
Limits).

## Limits

- A killed run leaves its temp (`MILESTONE_LEDGER.md.<pid>.tmp`, about
  7 MB) beside the ledger. It is untracked and never read, and the next run
  writes a temp of its own name, so it never collides.
- The guarantee is against a process kill, an error and a full disk. It is
  not against a power cut on a file system that reorders a rename: see the
  opposing source.
- `commit_guard.sync_worktree`, the merge-forward after a ledger blob
  commit, already replaces the ledger by rename. It does not take the
  append lock, and its RACED re-read narrows but does not close the window
  between that re-read and the rename. That is outside this row.

**Agreement:**
- The graded source, the measurement and the simulation agree that an
  in-place rewrite of the ledger can empty it: 19 of 200 kills did.
- They also agree that temp-then-rename leaves it either as it was or
  wholly written: 0 of 200 tore.
- The opposing source bounds the claim to process failure, not power loss.
