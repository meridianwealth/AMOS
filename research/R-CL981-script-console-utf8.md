# R-CL981 — scripts/ print through a pipe in cp1252, so a UTF-8 reader crashes on a gate's missed-plant line (F21, CL-981)

Session A5, worktree wt-A5, 2026-11-29. Row: vault `05-build/open-items.md` CL-981 (row 357c6541, door lines ccd34923, logged by A3).

**Order, stated:** the plant (`tests/test_cl981_script_console_utf8.py`) was written and seen RED on HEAD f1519d91 before any code changed. This note was written AFTER the mechanical edit was applied in the worktree, not before it. It is the same lesson recorded for CL-911 (plant and note before the code), repeated here and named, not hidden.

## Route (R4)

The claim: *a script under `scripts/` writes its standard streams in cp1252 when they are a pipe, so a reader decoding UTF-8 crashes, and a non-cp1252 character kills the script.*
FILE `scripts/mc_loop_stage_noop.py`. QUOTE (its main's missed-plant line): `GREEN — NOT CAUGHT`. Its `main()` never reconfigures a stream.

1. Own cached data: A3's capture `research/cl894_1/gate_plant_null_regime_crash.txt`: *"UnicodeDecodeError: 'utf-8' codec can't decode byte 0x97 in position 793: invalid start byte"*. Re-measured here, 2026-11-29: `PYTHONIOENCODING= PYTHONUTF8=0 py -3.14 scripts/mc_loop_stage_noop.py --help | (strict UTF-8 reader)` gives *"UnicodeDecodeError: 'utf-8' codec can't decode byte 0x97 in position 1068"* (1,148 bytes, 2 bytes 0x97). **Step 1 answers: the defect claim SURVIVES.**
2. Own docstring: `adaptive_apex/governance/console.py` says *"Every session and the assistant run the estate's tools through a pipe"* and scopes itself to `tools/*.py`. `tests/test_cl853_tool_console_utf8.py` holds `TOOLS = sorted((ROOT / "tools").glob("*.py"))` only. The scope is the gap, by its own words.
3. Provenance and scope: CL-853 (addendum 1317) fixed tools. scripts/ were never claimed fixed, so no declared gap explains the value (clause c does not apply).
4. Consumers: harnesses that run a gate as a child. The estate's own runners set `PYTHONIOENCODING=utf-8` (`release_gates.py:406`, `sealed_suite.py:206`, `tools/r24_run_gates.py:56`, `release_promotion.py:287`, `ruled_behaviour.py:701`). Session-written harnesses do not: 7 sites decode a Python child strictly as UTF-8 with no env (measured below).

## Differential

- **G1, the writer side:** scripts do not set their own stream encoding, so every reader must remember to set `PYTHONIOENCODING`. Evidence for: the named gate's `--help` is cp1252 on a pipe. One fix at the writer covers every reader, including readers not yet written.
- **G2, the reader side:** harnesses decode strictly without forcing the child's encoding. Evidence for: 7 strict no-env sites. Against G2 as the gap: a reader cannot fix the child's own death on a character outside cp1252. With `PYTHONUTF8=0` an arrow kills the script with UnicodeEncodeError before any reader sees it, which is CL-853's original failure in tools.
- **G3, an import-time fix in a shared module** (for example `gate_report`): rejected by record. CL-590 (`benchmark.py`: *"an unconditional stdout reconfigure crashed a captured caller"*) and CL-893 (six module-level stdout rebinds closed the landed-imports sweep's stdout) are this estate's own two failures of import-time stream changes.

Separating evidence: G1 explains both failure shapes (reader crash and writer death), and G2 explains only the first. **The gap is G1.**

## Gap (R3)

Missing: no rule holds `scripts/*.py` to UTF-8 standard streams. Today, a script that prints non-ASCII through a pipe writes cp1252. An em dash becomes byte 0x97 and crashes a UTF-8 reader, and an arrow or any character outside cp1252 kills the script itself. A gate's missed-plant line is exactly such a line, so the gate's most important output is the one that breaks.

What the mechanism does that the check does not require: the row names one gate. The rule covers **every** script with a non-ASCII output path (251 edited), stderr as well as stdout, the writer-death shape as well as the reader-crash shape, and every script landed later, through the AST census in the test.

## Classification

Engineering only. No money, venue order, universe, compliance, amendment, append-only rewrite, external send or new number in a decision path. `ERRORS = "backslashreplace"` is CL-853's existing constant, reused unchanged.

## Pre-mortem

Assume this failed in a month. Why?
1. **A test calls a script's `main()` in-process and the reconfigure breaks pytest's capture.** CL-853 met the same risk for 59 tools. `utf8_stdio` skips a stream without `reconfigure` and swallows ValueError/OSError. Checked by the focused set (below).
2. **A new script prints non-ASCII through a path the census does not see** (a non-ASCII f-string built at runtime from data, or logging). The census reads literals, argparse strings and docstring help, and data-borne text is not seen. Stated as a LIMIT.
3. **The close's gate selection runs every edited `mc_` gate**, 165 of them, loading gate slots that CL-946 trial E found starved. Stated as a PROVISIONAL with its cost.
4. **A stdlib-only script cannot import the helper** (its `sys.path` lacks the repo). It gets CL-853's inline form, and the test admits the inline form only where the script imports nothing from the package at module level.

## Research, graded

| Grade | Source | Finding (verbatim) |
|---|---|---|
| A | PEP 540, UTF-8 Mode (Final, Python 3.7; a normative language specification), "Encoding and error handler on Windows" | *"If stdin and/or stdout is redirected to a pipe, `sys.stdin` and/or `sys.stdout` uses `mbcs` encoding by default rather than UTF-8. But in UTF-8 Mode, `sys.stdin` and `sys.stdout` always use the UTF-8 encoding."* Also: *"For standard streams, the `PYTHONIOENCODING` environment variable has priority over UTF-8 Mode."* |
| A | PEP 686, Make UTF-8 mode default (Final, Python-Version 3.15), "Enable UTF-8 mode by default" | *"Python will enable UTF-8 mode by default from Python 3.15."* Abstract: *"With this change, Python consistently uses UTF-8 for default encoding of files, stdio, and pipes."* Backward compatibility: *"So this change mostly affects Windows users."* |
| A | Python docs, `sys.stdout` (as quoted in `console.py` from CL-853's reading) | *"Non-character devices such as disk files and pipes use the system locale encoding (i.e. the ANSI codepage)."* |
| A | **Arguing the other way:** PEP 686 itself. From 3.15 the defect disappears without any per-script code, so this edit is a 3.14-only bridge and becomes redundant on upgrade. | It does not remove the need on 3.14, which `adaptive_apex/governance/environment.py` pins for releases. On 3.15 the inserted lines are a harmless no-op (they set what is already set). |

No B or C sources were used. The decision rests on A.

## Measured on our stores (derived from data, the tree named)

Measured on wt-A5 at f1519d91 (scratchpad census scripts; figures reproduced by the test's own `prints_nonascii`):
- `scripts/*.py`: 747 at f1519d91, 759 at d2eb8a15. With a non-ASCII output path and not set by CL-853's rule: **251** on the tip d2eb8a15, 248 at f1519d91 (the rule's own count, applied), of which 165 are `mc_` gates. 554 of 747 contain non-ASCII somewhere (comments included), so the source-text count overstates the defect and the output-path count is the right one.
- Readers: 97 `subprocess` sites spawn `sys.executable` in text mode across `adaptive_apex/`, `tools/`, `scripts/` and `tests/`. 69 pass no env, and 7 decode strictly as UTF-8 with no env (`scripts/mc_cl392_store_guard_spelling.py:158`, `scripts/mc_cl464_fence_roots.py:167`, `scripts/mc_cl894_world_inputs.py:85`, `tests/test_build_method_skill.py:109`, `tests/test_cl686_vintage_residue.py:47`, `tests/test_environment_pins.py:337`, `tests/test_f164_pointer_file.py:89`).
- A finding off the row: the named gate's FULL run (`--plant-drop-an-exit`, about 10 min) wrote UTF-8 (35,213 bytes, 28 UTF-8 em dashes, 0 bytes 0x97). Something on its run path re-encodes stdout after argparse (an imported script's module-level reconfigure, the CL-893 kind, not located). So the run path's encoding depends on what it happens to import. `--help` and anything printed before that import stay cp1252. The row's own crash came through A3's `-c` loader, a different path again. The writer-side rule removes the dependence.
- After the edit: of the 248 scripts edited at f1519d91, 126 build their parser within the first statements of `main()`. Run with `--help` through a cp1252 pipe, all 126 exit 0 and decode as strict UTF-8.

## Reconciliation

- Code (what runs): tools are held, scripts are not, and estate runners force UTF-8 on their children.
- Vault (what was ruled): CL-853 ruled the tools half. The row records scripts as *"left out"*.
- Research: PEP 540 and the sys docs say a pipe on Windows is the ANSI code page unless UTF-8 mode or PYTHONIOENCODING is set, and PEP 686 makes that the default only from 3.15.
- Why they disagree: an **unbuilt intent**. CL-853's scope ended at `tools/`, and nothing carried it to `scripts/`.

**Agreement:** all three legs agree that the writer must set its own streams on 3.14 and that the estate's runners already cover themselves. They DISAGREE only on duration: the research says the need ends at 3.15, the code pins 3.14, and so the edit is a bridge whose redundancy on upgrade is stated, not hidden.

## Simulation leg

**Simulation leg (planted run):** tests/test_cl981_script_console_utf8.py

No figure, threshold or policy moves: the error handler is CL-853's existing constant, and no decision path reads a stream's encoding. No `mc_` gate is owed. The behavioural proof is the plant pair plus the 126-script cp1252 sweep above.

## Break-test before adopting

- Reused holdout, hindsight labels, small N, uncounted trials, cost differences: not applicable (no statistical claim).
- A settled ruling it re-opens: none. It extends CL-853's rule by the same form and does not alter it. CL-590 and CL-893 are respected: nothing changes at import.
- An existing module it duplicates: none. It reuses `governance/console.utf8_stdio` and CL-853's AST predicates, imported, not copied.
- Scripts that already reconfigure at module level (the CL-893 kind) now also set UTF-8 first in `main()`. That is a duplicate set on the same stream, idempotent. Removing the module-level copies is left alone because it is outside this row's scope.

## LIMITS

- The census reads literal text. Non-ASCII that arrives as data (a store's strings printed at runtime) is not seen, so a script printing only data-borne text is not held.
- The 7 strict no-env readers are left as they are. With the writers fixed they read UTF-8, but a reader driving a script outside `scripts/` keeps the old exposure.
- 165 `mc_` gates are edited, so F21's close selects them under G.
