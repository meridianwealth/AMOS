# R-CL151 — the generated-column writer and the shared register's bytes

*F51 `REGISTER-ORDER-EOL`, fault CL-151. Written 2026-10-08 by session -63.
Three legs: graded sources, a measurement on our own stores, a simulation.*

## The gap (R3), named before the build

**Missing:** a way to regenerate the `Order` column that changes the bytes of
the cells that move and nothing else. **Today, in its absence:**
`tools/register_order.py --write` reads the register with universal newlines,
rebuilds EVERY row from its stripped cells, and writes with `write_text`, which
translates `\n` to `os.linesep`. On this machine that rewrote every line, and
because both trees run `core.autocrlf=true`, `git diff` showed none of it.

**What the mechanism does that the row's check does not require:** the row
asks for "one argument" and "a byte-identity test on a Windows write". The
build also (1) keeps each line's OWN ending in either direction, (2) leaves
padding and every other cell untouched, (3) writes nothing when nothing moves,
(4) refuses a register that moved between its read and its write, and (5)
splits lines on `\n` alone, so a line-break character inside a cell cannot
shift the table.

## Station 1 — the row re-verified, and restated twice

| What the row says | What was measured, 2026-10-08 |
|---|---|
| one `--write` turns every line CRLF, 0 content lines differ | **Reproduced** on a copy of the live register: 920 of 920 lines CRLF after, 0 of 921 differing once endings are normalised |
| the column's update "arrives as a 907-line diff of the shared register" | **RESTATED.** In a git repo with `core.autocrlf=true`, which is this machine's setting in BOTH the vault and the code tree, `git diff` of the flipped file prints **0 lines** and `git status` shows `M`. The rewrite is not a large diff; it is an INVISIBLE one. Only a byte comparison sees it, which is exactly what the fold protocol's apply scripts do |
| "The register is committed LF-only", so write LF | **RESTATED.** True of the BLOB. Not of the file a writer meets: `git checkout` of the register here writes **920 of 920 lines CRLF** (measured in a scratch repo), and the fault door's own comment (`adaptive_apex/governance/fault_intake.py`, `insert_row`) records the working copy as *"CRLF (879 of 880 lines, measured 2026-10-07)"*. Today it is 0 CRLF. The ending has changed between days |

## Leg 1 — graded sources

| Grade | Source | What it says (quoted from source) | What it decides |
|---|---|---|---|
| A | Pillai, Chidambaram, Alagappan, Al-Kiswany, Arpaci-Dusseau & Arpaci-Dusseau, *All File Systems Are Not Created Equal: On the Complexity of Crafting Crash-Consistent Applications*, OSDI 2014 (read in full text, extracted from the USENIX PDF) | *"the correctness of these protocols is highly dependent on subtle behaviors of the underlying file system"*; across eleven widely used systems they *"find a total of 60 vulnerabilities"* | Writing a shared file safely is a known-hard problem even for mature systems; an in-place rewrite of the whole file is the vulnerable pattern. Shapes the STATED LIMIT, below. Replicated in kind by Bornholt et al., ASPLOS 2016 (CITED AND NOT QUOTED; shapes nothing) |
| A | Kung & Robinson, *On Optimistic Methods for Concurrency Control*, ACM TODS 6(2), 1981 (read in full text) | the methods are *"'optimistic' in the sense that they rely for efficiency on the hope that conflicts between transactions will not occur"*; read, **validation**, write phases | The re-read before the write is the validation phase: a writer that took no lock is detected, and the write is BACKED OUT (refused), never applied over it |
| A | Same paper — **the source arguing the other way** | *"Applications for which these methods should be more efficient than locking are discussed"* — optimism pays only when conflict is RARE | This register has five or more concurrent writers on 2026-10-08, so validation ALONE would refuse often. Hence the build takes the fault door's existing LOCK as well: the lock orders the writers that cooperate, and validation catches the ones that do not. Agrawal, Carey & Livny (TODS 1987) measure locking beating optimism under contention — CITED AND NOT QUOTED; shapes nothing |
| B | Python Software Foundation, *Built-in Functions*, `open()` (normative documentation; the PSF sells nothing) | *"When writing output to the stream, if newline is None, any '\n' characters written are translated to the system default line separator, os.linesep. If newline is '' or '\n', no translation takes place."* | The mechanism of the defect, exactly: `write_text` without `newline` is `None` |
| B | The git project, `gitattributes(5)` (practitioner documentation; sells nothing) | with `core.autocrlf`, files *"have their line endings normalized to LF when they are added"*; *"when the file is copied from the index to the working directory, its line endings may be converted from LF to CRLF"* | Why `git diff` hides the flip (normalised on the way in), and why the working copy can legitimately be CRLF (checkout). **It also argues for a different fix**: declare `* text=auto` / `eol=lf` in a `.gitattributes` and let git normalise. Rejected below |
| B | Microsoft, `CreateFileW` / `MoveFileExW` reference, as quoted in `research/R-CL61-cache-pair-write.md` (vendor documentation) | *"CreateFile would fail and the GetLastError function would return ERROR_SHARING_VIOLATION"* | Why the write is NOT rename-based: CL-61 measured `os.replace` failing **1,302 of 1,315** writes on this machine while a reader held the file |

**Decided on A, shaped by B.** The A sources decide the concurrency design
(lock plus validation, never blind overwrite) and the stated limit (a torn write
on crash). The B sources supply the mechanism of the defect and the reason the
remedy the row proposes is direction-specific.

## Reconciling the three sources

* **The code** writes with `os.linesep` and rebuilds every row.
* **The vault** (the row) says the file is LF and asks for LF. That is a
  statement about the git blob, and it was true of the blob.
* **The research** (git's own documentation) says the working copy on an
  `autocrlf=true` machine is CRLF after any checkout.

They disagree because the row measured ONE day's working copy and generalised
it, and the door's comment measured ANOTHER day's. Neither is stale; the file's
ending is not a constant. Hence the reconciled design: **the writer takes the
ending from the file, line by line**, as the door already does for the row it
inserts. It does not assume an ending for the platform or the repo.

## Rejected alternatives, each break-tested

1. **The row's remedy, `newline=""`.** Simulated (`scripts/mc_f51_register_order_eol.py`,
   writer REMEDY): green on **2 of 8** world shapes. On the CRLF world, the one
   `git checkout` produces here, it flips **922 of 922** lines to LF, which is
   the same defect in reverse. It also normalises padded cells (12 lines),
   loses a racing peer's edit, and misaligns 850+ lines when a cell carries
   U+2028. **Refuted.**
2. **`.gitattributes` with `eol=lf`.** It normalises the BLOB, which is
   already LF. It does not change what the apply scripts and peer sessions read,
   which is the working copy. It is also a vault-wide config act, and the vault
   is reference, not this tool's to reconfigure. **Not adopted.**
3. **Temp file plus `os.replace`.** Refuted on this machine by CL-61's
   measurement, cited above. **Not adopted**; the in-place write is the stated
   limit.

## Leg 2 — measured on our own stores

* The live register, 2026-10-08: 922 lines, 0 CRLF, no `\x0b \x0c \x1c-\x1e
  \x85 U+2028 U+2029` characters (so `splitlines` and a `\n` split agree on
  TODAY's file, by measurement rather than by assumption). The new writer plans
  **0 changes** on it, because the column is current, and writes nothing.
* The same register in CRLF with one stale cell: one line changed (`A06`),
  920 CRLF endings kept, the result byte-identical to the CRLF original.

## Leg 3 — simulation

`scripts/mc_f51_register_order_eol.py`: three writers (HEAD's real writer
loaded from git at `8b758ef`, the row's remedy, the new writer) over 8 world
shapes x 2 fixed seeds, derived from the real register with 5 stale cells
each. **NEW green on 16 of 16; 4 of 4 plants RED; two runs byte-identical; a
fresh seed (4242) green on 8 of 8.**

**The gate's own first draft was blind, and planting found it.** Four defects
were planted INTO the new writer: forcing LF, stripping the rewritten cell's
padding, skipping the validation re-read, and rewriting when nothing moved.
Three went RED. **Stripping the padding passed GREEN**, because the formatter
world padded rows drawn independently of the stale ones, so a padded row was
almost never rewritten. The world now pads every stale row. All four plants go
RED, and the healthy control stays GREEN.

**Agreement:** the three legs agree on the mechanism (a newline translation
plus a whole-row rebuild) and on the remedy's direction-specificity (git's
documentation predicts a CRLF working copy, the scratch repo measures it, and
the simulation shows the row's remedy flipping it). They disagree with the
ROW on two points, and the measurement decides both: the rewrite is invisible
to `git diff` rather than a large diff, and the file's ending is not constant.

## Pre-adoption checks

| Check | Here |
|---|---|
| reused holdout / hindsight labels / small N per cell / uncounted trials | not applicable: no statistical judgement is made |
| cost differences | none |
| a settled ruling it re-opens | none. The fold protocol's rule (`Order` is GENERATED, run `--write` LAST) is kept; the build makes it safe to obey |
| an existing module it duplicates | none. It REUSES the fault door's `door_lock` rather than adding a second lock on the same file, and follows the door's own per-row-ending rule |

## Stated limits (each pinned or simulated)

1. **A crash mid-write can tear the file.** The write is in place (see
   alternative 3). Not simulated. The git history and the pre-write bytes a
   session's apply script keeps are the recovery.
2. **The validation window is not zero.** A writer that takes no lock and
   lands in the microseconds between the re-read and the write is not caught.
   The lock removes this for the door; nothing removes it for a writer that
   skips every lock.
3. **A row whose `Order` cell cannot be located refuses the WHOLE write**
   (`tests/test_f51_register_order_eol.py`), deliberately: a partial
   regeneration would leave the column half-generated.
