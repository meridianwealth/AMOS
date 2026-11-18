# R-CL708 — the write-before-read trap under two names (F150 / CL-708)

Session A2, worktree wt-A2, 2026-11-13. Base 8ab86023. Row CL-708 (vault 317baed7, class K00:design,
F150-SHARED-FILE-INTEGRITY line at 11c1b6bb). `scripts/fix_loop.py take CL-708` refused ("not a live row in
the queue (state absent); only the checker opens rows"): CL-708 is a door row, not a checker-opened one, so the
fix-loop verbs (diagnose, contract, prove, record) have no row to act on. This note carries their sections.

## Route

**Claim (file and quote):** `adaptive_apex/governance/write_trap.py` `_key` at 8ab86023,
`return ast.dump(_unwrap(node), annotate_fields=False, include_attributes=False)`. An open is keyed by its path
expression as written, so the statement that emptied the vault register at 15:23 on 2026-11-13,
`for src, dst in ((h, m), (wc, wc)): open(dst, "wb").write(f(open(src, "rb").read()))`, gives 0 traps. The
inline form gives 1. Reproduced on HEAD 8ab86023 through `scan_python` and `scan_call("Bash", ...)`.

Step 1 (our own data): the incident is in the transcripts (2026-11-13T15:24:11Z, a Bash heredoc); F150's
`shared_watch` copy recovered the register (ledger addendum 1191). Step 2 (the module's own docstring) answers
with a DECLARED limit: "neither can an alias (`q = p`)". Step 3 (the provenance and its scope):
`research/R-F150-shared-file-integrity.md` line 39 (G4) measures the 902 unrefusable writes as the `build()`
form `open(p,"w").write(f())` only. It counted no aliases. Line 63, pre-mortem item 2, predicted this failure by
name: "The trap ran anyway in a form the parser does not see (an alias `q = p`, a helper that reads) → stated
limit". **Clause (c):** a declared gap explains the absence of a check, never its value. The docstring joined a
kind the text cannot settle (`build()`) to a kind it can (a name with one binding to a determined value). The
second kind is the defect, and it survives the routing.

## Differential

1. **The key reads the path as written (chosen).** If so, every shape where one file is reached under two
   determined names is missed. Measured: the loop, a named literal, a `with` in a loop, `q = p`,
   `s, d = p, p` and two names bound to one constant all give 0 traps on HEAD, and the two-file loop gives 0
   as it should.
2. **The heredoc carrier lost the body.** Rejected: the inline form in the same heredoc gives 1 trap, and
   `shell_python` returned the body.
3. **The `rb` / `wb` modes are not read.** Rejected: `_truncates("wb")` is true, and the inline `wb` form is
   refused.

## Gap

**What is missing:** a resolution of names whose value the text determines. **What the system does today
without it:** it compares path expressions as written. Two names for one file read as two files. The hook
passes the call, the file is truncated before it is read, and only the `shared_watch` snapshot (CL-621) stands
between the call and a lost file.

**What the mechanism does that the check does not require (R3):** it resolves names in general, not only the
incident's `for` loop. Single-binding aliases are resolved, including chains (`q2 = q1 = p`). So are tuple
assignments, a named literal used as a loop's iterable, and two names bound to one constant. Loop targets are
resolved PER ELEMENT, so a loop's names stay paired. It works the same for the `call` and the `with` forms,
and it reaches every carrier the hook reads (heredoc, `-c`, here-string, Write, and Edit on the whole file
after the edit).

## Classification

Inside the delegation interval. This is a governance tool's detection rule. It touches no money, venue order,
universe or compliance, and no §51 or §46.3 amendment. It rewrites no append-only record and sends nothing
outside. It adds no number to a decision path: `_MAX_ENVS` (256) and `_MAX_DEPTH` (8) bound the reading's
work, were chosen a priori, and are stated with their basis in the code. A refusal costs one rewritten
command, and a miss costs a file.

## Pre-mortem

Assume the fix failed within a month. Why?
1. **It refused ordinary work.** That would happen if two names bound to calls (`a = g(); b = g()`), or crossed
   pairs, were read as one file. Answered: calls are pure only from a stated list of path builders, loop
   pairs are resolved per element, and the replay shows no new false refusal.
2. **The trap ran in a shape still not read.** The candidates are a function called with one path twice,
   `zip(paths, paths)`, a comprehension, and a name rebound once. These are stated in the module docstring as
   still not read, and `shared_watch` stays their backstop.
3. **The hook became slow.** Measured: at most +57 ms on the largest source in the repository
   (`scripts/loop_background.py`, 258 KB, 66 ms to 123 ms), against the hook's own 478 to 857 ms per call
   (R-CLAUDE-CODE-FEATURES section 9, T3).

## Research (graded)

The sources below were cited from prior reading and **were not re-fetched this session**. Their grades are as
I hold them.

| Source | Grade | Finding used |
|---|---|---|
| Livshits et al., "In Defense of Soundiness: A Manifesto", CACM 58(2), 2015 | A | Every practical whole-language analysis is deliberately unsound, and the honest form states what it does not handle. This is the shape here: strict, with a written list of what is not read. |
| Salis et al., "PyCG: Practical Call Graph Generation in Python", ICSE 2021 | A | Name resolution through assignments is standard and precise within one scope for Python. Resolution across calls is where precision is lost, which is why parameters stay unread. |
| Bessey et al., "A Few Billion Lines of Code Later", CACM 53(2), 2010 | B (Coverity, which sells static analysis) | Users abandon a checker over false positives faster than over misses. For a REFUSING hook, precision comes before recall. |
| **Contrary:** Hind, "Pointer analysis: haven't we solved this problem yet?", PASTE 2001; Andersen's may-alias analysis (1994) | A | Argues for a sound may-alias over-approximation. Applied here, it would refuse crossed pairs and call-bound names. That is right for a verifier and wrong for a hook that blocks a session's call. The gate's `--plant-unpaired` and `--plant-calls-pure` measure exactly that cost: about 360 and about 200 false refusals in 2,000. |

Decided on A (soundiness, intraprocedural resolution). B shapes the precision-first bar. The contrary source is
measured, not dismissed.

## Reconciliation

- **Code** (what runs): the key is the path as written (`_key`).
- **Vault and record** (what was ruled): CL-620 ruled refusal of the STRICT form. R-F150 G4's 902 figure
  supports "not refusable" only for `build()`.
- **Research** (what is known): resolving determined names within one scope is precise.

**Where they disagree, and why:** the docstring is a **stale reading of its own evidence**. It extended G4's
measured `build()` limit to aliases, which G4 never counted. The ruling (strict form only) stands. A name
resolved only where the text determines its value is still the strict form, read through its bindings.

## Own measurement

**Derived from data:** replay over every Bash, PowerShell, Write, Edit and MultiEdit `tool_use` in the Claude
Code project transcripts on this machine (`~/.claude/projects/*/*.jsonl` and subagent transcripts: 8,932 files,
56,921 calls: Bash 49,527, PowerShell 310, Write 3,539, Edit 3,545). `write_trap.py` at 8ab86023 was compared
with this build through `scan_call`, without the Edit pre-image, so Edits were read as fragments.

- Old: 7 calls refused. New: 8. **Exactly one disagreement:** 2026-11-13T15:24:11Z, Bash,
  `open(d, "wb").write(apply(open(s, "rb").read().decode("utf-8")).encode("utf-8"))`. That is the register
  incident. There is no new false refusal.
- CL-620's replay read 69,273 calls. This one reads 56,921, because the transcript store holds fewer files
  today. The three CL-620 incidents are still refused (the old 7 are a subset of the new 8).

Scratch: `replay708.py` and `write_trap_old.py` in the session scratchpad, from `git show 8ab86023:...`.

## Simulation

`scripts/mc_cl708_write_trap_alias.py` (R24 literal; fixed seeds 20261113 and 20261114, N = 2,000 each).
- GREEN on both fixed seeds and on fresh seeds 7 and 31337: 0 missed, 0 false refusals.
- `--plant-written` (no resolution): I1 RED, 2,000 of 2,000 missed on each seed.
- `--plant-unpaired` (loop names read independently): I2 RED, 368 and 352 false.
- `--plant-calls-pure` (any call pure): I2 RED, 206 and 188 false.
- The first run was RED on I2 (23 and 25), because of a **world** defect: a "distinct" twin could pair one name
  with itself. It was fixed in the generator (stated in its comment). The rule was not changed.
- The CL-620 gate `scripts/mc_f150_write_trap.py` is unchanged and GREEN on both of its seeds (0 of 4,000
  missed or falsely refused), and its three plants are still RED.
- Scenario coverage against the research: every carrier the CL-620 note required (heredoc, Write, Edit, and
  the call and `with` forms) is covered by the unit plants and the gate. Parameters and `zip` are not covered
  by design and are listed as unread.

## Break-test before adopting

- Reused holdout: the replay is the same transcript store CL-620 used. The incident is the only new hit and was
  not used to tune anything; the rule was written before the replay ran.
- Hindsight labels: the only label is "this call truncated a file it read", and the record confirms it (ledger
  1191).
- Small N per cell: one real incident. The gate supplies the shapes it did not use.
- Uncounted trials: one design, one world fix, both recorded here.
- Cost differences: +57 ms worst case on a 258 KB Write. No new process.
- A settled ruling it re-opens: none. CL-620's strict-form ruling is kept, and the docstring's limit is
  corrected by a dated note, not struck silently.
- An existing module it duplicates: `tools/capability_inventory.py --check write_trap` finds only
  `write_trap.py` and its gate. This extends the module in place.

**Agreement:** all three legs agree. The measurement shows the incident as the only new refusal and no new
false one. The simulation refuses every determined alias and no twin. The research supports a strict
resolution within one scope. They also agree on what stays out, which is parameters and calls: the research
says precision is lost there, the gate's plants show the false-refusal cost of reading it, and the replay holds
no case of it.

## Tests

`tests/test_cl708_write_trap_alias.py`: 7 plants RED on 8ab86023 and 7 twins GREEN before and after. The twins
are distinct pairs, crossed pairs, call-bound names, a rebound name, a mutated list, a loop target bound
elsewhere, and the incident quoted in a string. Focused (CL-706): `tests/test_cl620_write_trap.py` and
`tests/test_cl708_write_trap_alias.py`, 23 collected, 23 passed.

*Dated addition, 2026-11-18 (session A6, F74 / CL-322; a restatement, not new research):* this note grades
its sources in a table whose grade sits in a later column, and `tools/r24_conformance.py` reads a grade only in a
table's FIRST column. The rows below copy this note's OWN grades, unchanged, each citing the line it restates.
No source is added and none is regraded.

| Grade | Source, as graded in this note |
|---|---|
| A | Livshits et al., "In Defense of Soundiness: A Manifesto", CACM 58(2), 2015 (line 79) |
| A | Salis et al., "PyCG: Practical Call Graph Generation in Python", ICSE 2021 (line 80) |
| B | Bessey et al., "A Few Billion Lines of Code Later", CACM 53(2), 2010 (line 81) |
| A | **Contrary:** Hind, "Pointer analysis: haven't we solved this problem yet?", PASTE 2001; Andersen's may-alias analysis (1994) (line 82) |
