# R-F150 — shared-file integrity: refuse the write-before-read trap, watch the shared records (CL-620, CL-621)

Session adaptive-apex-oneclick-prod-db, 2026-11-10, worktree `wt-adaptive-apex-oneclick-prod-db`, base 926e9213.
Handed by Hussain in the assistant session ("3 and 4 to prod-db"), relayed by amos-assistant; on the board as
F150-SHARED-FILE-INTEGRITY#1.

## Route (R4)

The defect claim: *"a session's own script can empty a shared record, and nothing stops it or snapshots it in time."*

1. Our own data: the transcripts (69,273 Bash, PowerShell, Write and Edit calls across the estate's project folders)
   and the ledger's own incident text. Addendum 1112: *"Not recoverable: any other session's uncommitted edit to that
   file between 09:58:56 and 11:15"*. Addendum 1111: *"my fold script truncated the vault WORKING COPY of
   `05-build/open-items.md` to 0 bytes. It opened the file for writing before reading it
   (`open(p, "wb").write(fix(open(p, "rb").read()))`)"*.
2. The failing thing's own docstring: `adaptive_apex/governance/shell_law.py` — *"WHAT IT CAN SEE ... the command
   TEXT ... A program that runs git itself ... evades it"*, and `_without_bodies`: heredoc bodies *"are DATA handed to
   a program ... therefore not judged"*. The law was never asked to see Python, and by its own design it cannot see a
   heredoc's body, which is where two of the three incidents were.
3. Provenance and scope: the hook matcher in `.claude/settings.json` is `"Bash|PowerShell"`; the Write tool, which
   carried the third incident, reaches no hook.
4. Who consumes: the register is read by every session's register tooling and `tools/register.py`; the ledger by
   every addendum check. A loss is a loss for every peer.
5. The store of what happened: `data/governance/register_snapshots/open-items/index.jsonl` (the alerts loop's
   per-cycle copy) — the 09:58:56 copy was the newest before 11:15. It copies SOUND registers only and never the
   ledger (`register_shape.snapshot`: *"A register that is not SOUND is never copied"*).
6. The ledger: addenda 1097, 1111, 1112 record the three incidents; two say the trap was already in the session's
   memory notes.

The steps answer the claim: it SURVIVES (clause b does not apply; the owners agree).

## Differential

| Candidate gap | Evidence for | Evidence against | Verdict |
|---|---|---|---|
| G1. Nothing refuses the strict trap at the tool call | 3 of 3 incidents were the strict form; the shell law reads seven git/kill forms and drops heredoc bodies; Write reaches no hook | — | **a gap** |
| G2. Nothing copies the shared records per change | the 76-minute window of 2026-11-10 was the alerts cycle's sound-only copy cadence plus a damaged-content refusal; the ledger has no copy at all | a per-cycle copy exists for registers | **a gap** |
| G3. The sessions do not know the trap | the memory note "Build bytes before open" names it | two incidents happened WITH the note loaded | not the gap: knowing did not stop it |
| G4. The broad form `open(p,"w").write(f())` | 902 occurrences in the transcripts | it is harmless whenever `f` does not read `p`, which the text cannot show | not refusable; G2 is its backstop |

## Gap (R3)

Missing: (a) a refusal, before code runs, of a call that opens a file for writing and reads the same file in the same
statement or `with`; (b) a copy of the ledger and the registers on every change, and an alarm on a loss. Today, in
their absence, the trap runs and destroys the file, and recovery depends on the newest per-cycle SOUND register copy
(none for the ledger).

What the mechanism does that a check would not require: it judges the Python a call will RUN (heredoc bodies, `-c`
arguments, Write content, an Edit placed in its own file), so a quotation is never refused; it sees every writer
(Obsidian, Codex, a crashed script), not only the trap; and the copy before a loss is pinned while the loss stands.

## Classification

Not money, a venue order, the universe or compliance; no §51/§46.3 amendment; no append-only rewrite; no external
send; no new number in a DECISION path (the watcher's POLL_S, SETTLE_S and KEEP govern a governance record, not a
trade). The one act that is Hussain's is the settings change that lets the hook see Write and Edit (addendum 980
precedent) — asked at this terminal, not taken.

## Pre-mortem — "this failed in a month: why?"

1. A session's ordinary script was refused → the detector reads only the strict form, parsed; replay shows 0 false
   refusals in 69,273 calls. Residual: an Edit whose file cannot be read falls back to a code-only line reading.
2. The trap ran anyway in a form the parser does not see (an alias `q = p`, a helper that reads) → stated limit;
   the watcher is the backstop and pages within one poll.
3. The watcher alarmed on a writer mid-replace → SETTLE_S re-read; plant `test_twin_a_short_read_that_settles`.
4. The watcher filled the disk with ledger copies → KEEP 20 for the ledger (~2 MB each compressed).
5. The watcher stopped and nobody knew → registered in LOOPS; `daemons_down` pages P0.
6. The Write/Edit half never ran because the settings change was never made → it is presented to Hussain with the
   measured cost; until then the shell half stands alone, and the replay shows two of three incidents were shell.

## Research (graded)

| Grade | Source | What it says | Used for |
|---|---|---|---|
| A | (primary spec) Python Library Reference, `open()` | *"'w' open for writing, truncating the file first"* | the trap always destroys the file |
| A | (primary spec) Python Language Reference, 6.15 Evaluation order | *"Python evaluates expressions from left to right"*; a call's primary is evaluated before its arguments | `open(p,"w")` truncates before the argument reads |
| A | (vendor primary) Claude Code hooks reference (code.claude.com/docs/en/hooks, read 2026-11-10 via the guide agent) | `if` *"Permission rule syntax to filter when this hook runs, such as ... "Edit(*.ts)". The hook command only runs if the tool call matches the pattern"*; `allowManagedHooksOnly` blocks project hooks | the matcher proposal; the managed fold |
| D | (own measurement) research/R-CLAUDE-CODE-FEATURES-2026-11-10.md §9 (amos-assistant) | T2: a regex caught 3/3 with 5 false hits; T3: a PostToolUse process per call costs 0.5–1.6 s | the incident set; the move to a watcher |
| B | Against: event-driven file watching (ReadDirectoryChangesW, inotify) | change notification is cheaper than polling and does not miss an intra-poll pair | rejected here: no watcher library is in `requirements.lock`, notification on Windows can overflow and drop events, and one stat a second of three files is negligible; the limit is stated |

## Reconciliation

Code (what runs): the shell law tokenizes command text and drops heredoc bodies as data. Vault (what was ruled):
R-LAW-2 rules six forms in shell text and a report-only week. Research: the trap lives in Python, two of three
incidents in heredoc bodies the law deliberately skips. They disagree on WHERE to look, not on whether to refuse; the
trap is read by a separate module on the Python only, so the law's own data-not-command rule for bodies stands
unchanged for its git rules.

## Measurement on our stores

- Transcript replay (`scratchpad/f150/replay.py` over 69,273 calls: Bash 59,103, PowerShell 241, Write 4,522,
  Edit 5,407): **3 of 3 incidents refused** (2026-11-06 16:01, 2026-11-10 09:50, 11:15), **0 other calls**; the
  first regex detector refused 5 quoting calls on the same corpus. Worst in-process judgement 16 ms.
- The base hook (926e9213) passes all three incidents with exit 0 (run in an export of the base commit).
- Hook process cost, measured in this worktree (8 runs each, median / max): Write .md 216 / 389 ms, Write .py
  203 / 331 ms, Bash 305 / 358 ms. With `"if": "Write(**/*.py)"` a non-Python write would start no process.
- Line losses over history: register 599 commits, 4 drops (all 2026-09-24 retirements, addendum 398); ledger 797
  commits since 2026-10-01, 1 drop (df8d333b, 134 lines, inside an unrelated I06 commit). Every loss on these
  append-only files is worth a look, so LOSS = any line lost.

## Simulation leg

`scripts/mc_f150_write_trap.py`: 2,000 generated calls a seed (traps in every carrier — heredoc, `-c`, Write, Edit
fragment — and every form — call, `with` body, `with` second item, Path read), each with a healthy twin drawn from
the same parameters (the same write done safely, or the trap's exact text quoted in a string, a comment or a
markdown heredoc). GREEN on seeds 20261110, 20261111 and a fresh 7: 0 misses, 0 false refusals. Plants: the first
regex detector refuses 525 twins and misses 667 traps (I1 and I2 RED); dropping heredoc bodies as the shell law does
misses 511 (I1 RED); judging the shell alone misses 1,353 (I1 RED).

**A correction of my own, found by running it:** the gate's first form read `Path(v)` against a write to
`os.path.join(root, v)` — two expressions — and counted the rule's stated limit as 7.5% misses. The generator now
reads the same expression it writes; the rule did not change.

The watcher's figures (POLL_S, SETTLE_S, KEEP) are a priori with their basis in `shared_watch.py`'s R1 note, and its
plants are in `tests/test_cl621_shared_watch.py`.

## Agreement

**Agreement:** the three legs agree that the strict trap is refusable at the tool call with no false refusal and that the broad form
is not. They DISAGREE on cost: the research recommended a per-call PostToolUse check first; its own T3 measured it,
and the watcher replaced it. The Write/Edit half's cost depends on the `if` filter, which is documented but UNVERIFIED
on Windows absolute paths until the settings change is made and a logging run checks it.

## Provisionals

- R-CL620-1: the write-before-read rule refuses from its landing, with no report-only week. Basis: 0 false refusals
  in the replay, and the act it stops destroys a file. Alternative: one report-only week as R-LAW-2 had.
- R-CL620-2: a trap refusal is a `shell_refusal` row like the law's others, so the sanction ladder (R-LAW-4) counts
  it. Alternative: a separate row kind the ladder does not read.
- R-CL621-1: an open loss event pages P1. Alternative: P0 (the record is the estate's history), or the digest only.

## Leftovers

- `tools/suite_time.py` select reports *"no test reaches: tools/hooks/pre_tool_use.py"* though
  `tests/test_shell_law.py` and `tests/test_cl620_write_trap.py` import it by `from tools.hooks import
  pre_tool_use` — the selector misses that import form.
