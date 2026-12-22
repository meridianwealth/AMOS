# R-CL1094 D4 — a gate's `raise SystemExit("REFUSED: ...")` argument refusal read RED

F118 / CL-1094, session A4, worktree wt-A4, 2026-12-22. The D4 route of `research/R-CL1094-never-green-gates.md`
section 9 (*"cl964_1's `raise SystemExit` refusal read RED: the CL-956 shape in a form `_arg_refusals` does not
read; a harness repair of its own"*), built here. Base 7ad160f4.

## Route (R4, in order)

**The claim, with its file and quote.** `scripts/mc_cl964_1_tif_fresh_window.py` line 159-160:
`if not a.sha256: raise SystemExit("REFUSED: --sha256 (the fetch's digest) is required to score (G6)")`. The
release gate runs it bare (no `--sha256`; `signal_of` sees no `required=True`), so it exits 1 with that line and
`release_gates.read_run` reads it RED: *"return GREEN if r["rc"] == 0 else RED"*.

1. Our own data: `data/governance/gate_verdicts.jsonl` (live tree, read 2026-12-22): mc_cl964_1_tif_fresh_window
   28 RED, 1 TIMEOUT, 2026-12-02 to 2026-12-22, never GREEN. A bare run on this tree today: rc 1, the tail is
   exactly that line (`research/cl1094d4/`, measured by running it).
2. The failing thing's own docstring: `_arg_refusals` says it lists a branch whose *"body is print calls and then
   `return 2`"*: the SystemExit form is outside its stated scope, not a misread of it.
3. Provenance and scope: CL-956 (addendum 1614) was built on the five CL-697 basket gates, all `print` +
   `return 2`; its scope never covered rc 1.
4. Consumer: `run_gates` -> the promotion and the close; each RED here fails both for a run that gave no verdict.
5. Store: as step 1. **Step 1 answered**: the RED is a refusal, not a verdict.

## Differential

| Candidate gap | Evidence that separates | Verdict |
|---|---|---|
| G1. The reader misses the SystemExit idiom of an argument refusal (harness) | the condition reads only `a.sha256`; the bare run prints the REFUSED line and exits 1 | **this** |
| G2. The gate is wrong to refuse: it should score something without `--sha256` | its pre-registration (G6) makes the fetched digest the identity of the scored window; scoring without it would score an unidentified window | refuted: the refusal is the gate doing its job |
| G3. The gate should not be selected at all (CL-1218 retirement) | R-CL964-1 is still provisional (D2), so the gate is live evidence; retirement is Hussain's per gate | not this row; stays CL-1218's |

Census of the shape over every `scripts/mc_*.py` read RUN by `signal_of` (`research/cl1094/census_systemexit_refusal.py`,
output `research/cl1094/census_systemexit_refusal_2026-12-22.txt`): 15 argv-only branches ending in a non-`return 2`
exit: 12 `ap.error` (already NEEDS_ARGS through "usage:", CL-543), 1 `return 1` on `a.plant == 'leak'` (a plant
arm, not a refusal; never passed by the harness), and 2 `raise SystemExit(<str>)`: cl964_1 (fires bare) and
mc_cl1298_promotion_line (fires only on `--skip-d`, which the harness never passes).

## Gap (R3)

**Missing:** a reader for an argument refusal written as `raise SystemExit("<message>")` / `sys.exit("<message>")`.
**Today, in its absence:** such a gate reads RED on every promotion and every close that selects it, a false red
the CL-956 rule already says is NEEDS_ARGS for its `return 2` twin.

**What the mechanism does that the check does not require.** The check is cl964_1 turning NEEDS_ARGS. The
mechanism reads the idiom for every gate, present and future: literal and f-string messages, `raise SystemExit`,
`sys.exit` and `exit`, prints before the exit; it keys each list on its own exit code (rc 1 for a string exit,
rc 2 for CL-956's), so neither refusal text is read on the other code; and it names the refused line in the
result's `why`, as CL-956 does.

## Classification

Engineering, a harness reading repair in the CL-956 shape (same ruled rule, addendum 1614, a second idiom). No money,
venue order, universe or compliance; no §51/§46.3 amendment (no gate, threshold or criterion changes: the gate's
bytes are untouched); no NEW NUMBER in a decision path; not a retirement (the gate stays selected, and any output
other than its refusal line reads as before).

## Pre-mortem

Assume this fix failed in a month. Why?
- A gate exits `SystemExit("REFUSED: ...")` on an argv-only condition that is in fact an integrity check (a flag
  that names a store, read later). The condition reads only argv, so the run never got to the store; the refusal is
  still a no-verdict. Bounded by the census twin (no listed message names a hash, blob, store or labeller).
- A gate prints the refusal text inside a real failure: whole-line match only, and only on rc 1. Twin covers it.
- A future gate whose ONLY non-zero exit is the SystemExit refusal reads NO_SIGNAL at `signal_of`
  (`_main_returns_only_zero`) and is never run: found while writing the plants (the synthetic template read
  NO_SIGNAL until it was given a `return 1`). Not this row's defect and it hides no RED, but a gate with a real
  RED by `raise SystemExit(1)` only would be read NO_SIGNAL; recorded as a residual. Census on 7ad160f4
  (`research/cl1094d4/no_signal_systemexit_census_7ad160f4.txt`): 49 gates read NO_SIGNAL for "every return in main
  is 0"; in their `main` only 2 exit non-zero at all, both by a string SystemExit (mc_cl1343_held_series_rep, an R24
  ownership refusal; mc_cl1484_withholding_basis, a fresh-seed argument refusal) and none by `sys.exit`/`exit`/
  `os._exit` with a non-zero code. So no gate hides a RED verdict behind NO_SIGNAL this way today.
- Python changes the exit status of a string SystemExit: its own docstring is the contract (Research).

## Research (graded)

| Grade | Source | What it says | Scope | Bears on |
|---|---|---|---|---|
| A (the language's own contract, read in full on this machine: `sys.exit.__doc__`, CPython 3.14) | Python `sys.exit` | *"If the status is an integer, it will be used as the system exit status. If it is another kind of object, it will be printed and the system exit status will be one (i.e., failure)."* | CPython | why the refusal shows as rc 1 with its message as the tail line, and why a numeric exit is never a refusal |
| B | the sources of `research/R-CL956-gate-argument-refusal.md` (argparse docs, BSD sysexits.h) | "used incorrectly" is an outcome distinct from "ran and failed" | as there | the rule itself, unchanged |
| B (argues the other way) | POSIX exit-status convention, as cited in the CL-956 note | only zero versus non-zero is standardised | POSIX | why the code alone never decides: the fix keys on the gate's own declared message |

No new external source is leaned on (addendum 1833: the one new source is read in full, from the interpreter).

## Reconciliation

- **Code** (what runs): `read_run` read NEEDS_ARGS only for "usage:" (CL-543) and CL-956's rc-2 list.
- **Vault and ledger** (what was ruled): CL-956 FIXED (addendum 1614): *"a gate that refuses on its OWN ARGUMENTS
  ... gave no verdict"*; the ruled principle covers any argument refusal, the build covered one idiom. An unbuilt
  intent, in the drill's word: the rule's reach exceeded its first build.
- **Research**: the Python contract makes the rc-1 form exactly as recognisable as the rc-2 one, from the source.
- They agree; the only gap is the unbuilt second idiom.

## Own measurement

Measured on this tree, 2026-12-22: the bare run of cl964_1 (rc 1, the REFUSED line); the live store
`data/governance/gate_verdicts.jsonl` (28 RED, 1 TIMEOUT for it); the census above (2 hits of the form, 1 that fires
bare). After the build `signal_of` lists exit refusals for exactly those two gates
(`research/cl1094d4/exit_refusals_listed_7ad160f4.txt`).

## Simulation leg

**Simulation leg (planted run):** tests/test_cl1094_exit_refusal.py

No figure, threshold or policy moves, so no Monte Carlo: the plants are the simulation. 13 tests: 6 plants RED on
7ad160f4 (`research/cl1094d4/plants_on_head_7ad160f4.txt`), 7 twins green either way; 13/13 after, with
`tests/test_cl956_gate_argument_refusal.py` 17/17 unchanged (`research/cl1094d4/plants_after.txt`).

## Break-test (step 14)

Reused holdout, hindsight labels, small N per cell, uncounted trials, cost differences: none apply (a static reader,
no fitted figure). A settled ruling it re-opens: none; it applies CL-956's. An existing module it duplicates:
`_exit_refusals` reuses `_reads_only_arguments`, `_argv_locals`, `_module_names` and `_message_pattern`; it does
not copy CL-956's reader into a second rule, it adds the second exit idiom beside it.

**Agreement:** the store (28 false reds), the bare run (rc 1, the line) and the Python contract agree that cl964_1
gives no verdict when run bare; the plants show the reader now says so and the twins that no rc-2 refusal, computed
condition, numeric exit or quoted line changed reading. Where they disagree: none found; the NO_SIGNAL residual
(Pre-mortem) is a separate reading, recorded, not built.
