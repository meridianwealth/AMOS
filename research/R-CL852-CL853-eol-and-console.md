# R-CL852-CL853 — the note tool's line endings, and the tools' console encoding (F21)

Session A5, worktree wt-A5, 2026-11-18. Cluster F21-GOVERNANCE-TOOLING, rows
CL-852 and CL-853 (both door rows, vault `05-build/open-items.md` at HEAD).
Base 09227420.

## Route (R4)

**CL-852.** The claim: `tools/fold_pending/note_under_addendum.py` `build`
ends inserted lines with the file's majority ending. Quote (HEAD):
`eol = "\r\n" if before.count("\r\n") * 2 > before.count("\n") else "\n"`.
Step 2 (its own docstring) says *"Line endings follow the ledger's own: a CRLF
ledger gets CRLF lines"*: the docstring states the majority rule as intended,
so the defect is not a drift from its own contract; the contract itself is
wrong for a mixed file. Step 4 (who consumes the value): the commit route,
`adaptive_apex/governance/safe_commit.py` `byte_change`, which counts *"a line
both sides end ... whose text is kept and whose terminator differs"* as an EOL
rewrite and refuses it (CL-755). Step 5 (the store): the ledger itself,
measured below. **Answered at step 5**: a contradiction between two owners
(clause (a)) — the tool's contract and the route's guard disagree on the
ledger as it is.

**CL-853.** The claim: tools print through a cp1252 pipe and die. Quote
(reproduced on HEAD 40c5067e, this session): `tools/log_fault.py --help` ->
*"UnicodeEncodeError: 'charmap' codec can't encode character '∪' in
position 1788"*. Step 2: `log_fault.py` does call
`sys.stdout.reconfigure(encoding="utf-8")`, but at line 249, AFTER
`ap.parse_args(argv)` at 248, so argparse prints `--help` before it runs.
Step 7 (external): the Python docs, quoted below. Answered at step 7.

## Check what exists

`tools/capability_inventory.py --check` for "reconfigure", "utf8 stdout",
"console encoding": no module. Grep across `adaptive_apex/`, `tools/`,
`scripts/` for a `def ...(utf8|stdio|console|stdout)...(`: none. 23 of 59
`tools/*.py` carry their own inline reconfigure (12 stdout strict, 7 stdout
`replace`, 2 stdout with `line_buffering`, 2 both streams at import time:
`id_namespace.py`, `verify_citations.py`). For line endings, "eol" / "line
ending" name `fold_apply.eol` (whole-text "any CRLF" rule), `live_stores._newline_of`
(the existing block's own first line, else majority — the neighbour rule this
fix generalises), `commit_guard._encode_preserving` (CL-820: each line's own
ending). No shared "ending of the neighbour" helper exists; the fix is local
to the tool, and the guard it reuses is `safe_commit.byte_change`, imported,
not copied.

## Differential

CL-852:
1. **The ending rule is wrong** (majority instead of neighbour). Evidence for:
   the 4 route-refused targets below are all LF or mixed blocks; 0 CRLF blocks.
2. **The route's aligner is wrong** (it pairs an inserted blank line with an
   existing one and calls that a re-termination). Evidence: the row's example
   is a blank line (*"line 106246 '' ended b'\n', now b'\r\n'"*), so the
   aligner IS pairing blanks. But the byte proof in `build` shows only inserted
   bytes differ, and with neighbour endings the same aligner reports 0 on all
   42 targets, so (2) is real but harmless once (1) is fixed; the aligner is
   CL-755's ratified guard and is not changed here. Recorded as a scope note,
   not a gap.

CL-853:
1. **No tool sets its streams before printing** (36 tools set nothing).
2. **Tools set it too late, or only on stdout** (log_fault after argparse; 21
   tools stdout only, so an argparse error on stderr still dies).
3. **The environment should set it** (PYTHONUTF8 / PYTHONIOENCODING). Evidence
   against as the gap: the estate already sets PYTHONIOENCODING for its own
   subprocesses (`command_executor.py:598`, `sealed_suite.py:201`,
   `release_gates.py:398`, `close_queue.py:350`), but a session or the
   assistant running a tool from a shell inherits no such variable, and PEP
   686 makes UTF-8 mode the default only from 3.15. Both (1) and (2) are the
   gap; (3) is the workaround the row names.

## Gap (R3)

**CL-852**: missing — an ending rule for inserted lines that matches the block
they enter, and any check in the tool that its output is one the route will
land. Today: every note under an LF block (every block from 1304 to 1315) is
built CRLF and refused at the route, and the only way through is a hand-built
blob or `--allow-eol-rewrite`.
**CL-853**: missing — a rule that a tool's streams are UTF-8 before its first
print, applied to every tool and held for tools not yet written. Today: 36
tools die at the first non-ASCII character through a pipe, and the output
before the crash reads as a short, complete listing.

**What the mechanism does that the check does not require.** CL-852: the tool
runs the route's own `byte_change` on what it built and refuses to write a
ledger the route would refuse, whatever ending rule produced it (planted by
forcing the old ending: `test_plant_the_tool_refuses_a_result_the_route_would_refuse`).
CL-853: stderr as well as stdout; the `backslashreplace` handler so a lone
surrogate prints as an escape instead of killing the tool; a census over
EVERY `tools/*.py` read from source, so a tool added later is held the day it
lands, not only the two the row names.

## Classification

Neither touches money, a venue order, the universe or compliance, an
amendment, an append-only rewrite (CL-852 makes the append-only insertion
*land*; it rewrites nothing), an external send, or a NEW NUMBER in a decision
path. Engineering, inside the delegation interval.

## Pre-mortem

Assume this failed in a month. Why?
- A block whose last non-blank line ends differently from the rest (a mixed
  block): the note follows the last line. The guard below covers the 12 mixed
  blocks' shape (`test_guard_mixed_block_...`) and the tool refuses rather
  than writes if the aligner still disagrees.
- A test calls a tool's `main()` under pytest capture: `utf8_stdio` would
  reconfigure the capture stream. Handled: it only re-encodes a stream with
  `reconfigure` (CaptureIO is UTF-8 already) and skips one without. The
  focused set is the proof.
- A stdlib-only tool cannot import the helper (7 tools put no package root on
  their path; `gen_build_orders.py` points at the live tree's path, which would
  import the LIVE package, not this commit's). Handled: those 7 carry the same
  two-stream reconfigure inline, and the census allows the inline form only
  where the module imports nothing from the package.
- A consumer that decodes a tool's pipe as cp1252 now sees UTF-8 bytes as
  mojibake. Checked, and bounded rather than ruled out: the assistant's
  pre-runs (`alerts/ask.py` `run_preruns`) and the four sites above set
  PYTHONIOENCODING=utf-8, so they already receive UTF-8. A caller I did not
  find that decodes with `text=True` and no encoding would, for a non-ASCII
  character, get mojibake where BEFORE this build the tool itself died on the
  same character; for ASCII output nothing changes. Not exhaustively searched
  (24 files under `adaptive_apex/` and `scripts/` name a `tools/*.py` path;
  the ones read run git, not tools).

## Research, graded

| Grade | # | Source | Finding (quoted) | Scope |
|---|---|---|---|---|
| A (the language's own specification) | 1 | Python docs, `sys.stdout` (docs.python.org/3/library/sys.html) | *"On Windows, UTF-8 is used for the console device. Non-character devices such as disk files and pipes use the system locale encoding (i.e. the ANSI codepage)."* | the mechanism of CL-853: sessions run tools through a pipe |
| A | 2 | Same page | *"you can override the character encoding by setting the PYTHONIOENCODING environment variable before starting Python or by using the new -X utf8 command line option and PYTHONUTF8 environment variable"* | the environment route (differential 3) |
| A | 3 | PEP 528, Windows console encoding | the UTF-8 console class is used only *"when ... the stream is a console buffer rather than a redirected file. Otherwise, _io.FileIO will be used as it is today."* | why the crash is pipe-only and never seen at an interactive prompt |
| A | 4 | PEP 686, UTF-8 mode default | *"Python will enable UTF-8 mode by default from Python 3.15."* | this estate is 3.14, so nothing makes it the default yet |
| A | 5 | PEP 686 — **the other way** | *"When a Python program depends on the default encoding, this change may cause UnicodeError, mojibake, or even silent data corruption."* *"So this change mostly affects Windows users."* | the argument against forcing UTF-8: a consumer that expects the ANSI page. Answered in the pre-mortem: bounded, not ruled out |
| A | 6 | git docs, gitattributes | *"Line endings are normalized to LF in the index every time the file is checked in, even if the file was previously added to Git with CRLF line endings."* | **the other way for CL-852**: normalise the whole file instead of preserving mixed endings. Not taken: it is a whole-ledger re-termination, the exact change CL-755 refuses, and which form the ledger should carry is an open LIMIT already parked for Hussain (A5's F21 leftovers, 2026-11-17) |

No B or C source is leaned on. E: none needed (no figure moves).

## Reconciliation

Code (what runs): `build` uses the majority; 23 tools reconfigure, one too
late. Vault (what was ruled): CL-755 ruled that the route refuses re-terminated
kept lines; CL-820 fixed the same majority mechanism in the merge-forward
(`commit_guard._encode_preserving`, each line's own ending). Research: the
language docs make the pipe encoding the ANSI page until 3.15. **Where two
disagree, and why:** the note tool's docstring (*"a CRLF ledger gets CRLF
lines"*) and the route (CL-755) disagree because the ledger stopped being
single-ended: the appenders write LF and the old body is CRLF (an assumption
the tool was written under that has since changed, the "stale document" cause).
The fix takes CL-820's ruled principle (keep each line's own ending) to the
one inserter it had not reached.

## Own measurement (measured on this tree)

- Ledger at 40c5067e (`git cat-file blob HEAD:MILESTONE_LEDGER.md`), per
  addendum block: 1,250 blocks, 1,200 all-CRLF, 38 all-LF, 12 mixed; 93,823
  CRLF and 2,207 LF lines. Blocks 1304 to 1312, 1314 and 1315 are LF; 1313
  mixed.
- A note built under 42 targets (1313, 1314 and 40 sampled with seed 852 from
  the uniquely numbered headings; 36 headings are duplicate-numbered and are
  refused by `build` by design), read with the route's `byte_change`:
  **HEAD's build: 4 of 42 route-refused (1261, 1307, 1313, 1314). This build:
  0 of 42.**
- `tools/order_keys.py --health <live data/health> --unkeyed-only` through a
  cp1252 pipe (read-only): **HEAD: exit 1 after 39 lines, UnicodeEncodeError
  on '→'. This build: exit 0, 608 lines, 2 arrows printed.**
- `--help` through a cp1252 pipe for the 55 tools whose `main` reaches argparse
  without side effects: 55 of 55 exit 0 with no error.

## Simulation

No figure, threshold or policy moves (an ending rule chosen by the bytes next
to it, and an encoding), so drill step 13 owes no `mc_` gate. The 42-target
replay on the real ledger is the measurement in its place.

## Break-test (seven items)

reused holdout: none (no fitted figure). Hindsight labels: none. Small N per
cell: the replay is 42 of 1,214 targets, every recent LF block included; the
mixed shape is a dedicated test. Uncounted trials: one ending rule tried, the
neighbour rule CL-820 already ratified. Cost differences: none. **A settled
ruling it re-opens:** none — CL-755's guard is reused, not changed, and the
ledger EOL-form question stays parked. **An existing module it duplicates:**
CL-853's helper replaces nothing (no shared helper existed); the 23 inline
reconfigures are left in place (harmless after the first call) rather than
rewritten, to keep the diff to each `main`'s first lines. The 7 inline copies
are a deliberate duplication, made because those tools cannot import the
package; the census names that form and where it may be used.

## Triangulate

**Agreement:** code, the ruled CL-755/CL-820 principle and the measurement agree
that inserted lines must end as their neighbours do; the docs and the measured
crash agree on the pipe encoding. **Disagreement:** PEP 686's compatibility
warning argues against forcing UTF-8; it binds weakly here, because the only
output it changes is non-ASCII output that crashed the tool before (see the
pre-mortem's bounded check), and git's normalisation argues
for one ending, which is the parked ledger-form question, not this build.

## LIMITS

- `scripts/` (654 files, 88 reconfigure) and `tools/fold_pending/` are not
  covered by the census; the row scopes `tools/*.py`. Not measured for
  crashes; reported, not logged, until measured.
- The route's aligner pairs blank lines ambiguously (differential 2). Harmless
  with neighbour endings; the tool now refuses if it ever is not.
