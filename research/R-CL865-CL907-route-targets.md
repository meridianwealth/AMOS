# R-CL865-CL907 — the commit route reads its target by the argument's presence, and its import check reads its own blind spot as an inherited failure (F21, CL-865, CL-907)

Session A5, worktree wt-A5, 2026-11-20. Base 3d7fcd36. Two rows of F21-GOVERNANCE-TOOLING,
dispatched under batch B-1 (Hussain, 2026-11-12: "approved and keep f85"). Written before
the code (FIX_DRILL step 12: plants first); the plants for CL-865 were run on HEAD before
any fix and read 5 RED, 2 twins GREEN (`tests/test_cl865_route_target.py`).

## Route (R4)

**CL-865, the claim with its file and quote.** `tools/safe_commit.py` main, at 3d7fcd36:

    estate = a.repo is None
    repo = str(Path(a.repo).expanduser().resolve()) if a.repo else str(repo or REPO)

The first line reads an empty string as "another repository" (the estate's guards OFF); the
second reads it as "no repository given" (the estate repository). Python's truth rule (A,
docs.python.org, Truth Value Testing): "empty sequences and collections: '', (), [], {}"
are false, while `is None` is true only for None.

1. our own cached data: the row's measurement, 8b5f61f6 (vault files committed into the code
   tree from an unset `V`), repaired forward at 68381a0e. Confirms the claim; does not explain it.
2. the failing thing's own docstring: `tools/safe_commit.py` says "`--repo PATH` commits
   another repository (the vault) through the same route ... the live-store classes (this
   tree's `data/`) do not apply there." The intent is ANOTHER repository. Nothing in the
   docstring admits an empty path, or the estate named through `--repo`.
3. provenance and scope: CL-241 added `--repo` for the vault. Its scope was the vault.
4. who consumes the value: `estate` gates six things in `_land` and `main`: the 28.F(ii)
   session binding (`session_binding.route_refusal`), `safe_commit.plan`'s live-store classes,
   CL-678's fault order, F118's promotion carry, F74's R-24 conformance, CL-533's landed-tree
   import check, and F119's worktree landing. `repo` decides where the commit goes.
   **Clause (a): the two owners contradict each other on the same argument. That is the
   finding.**
5. the store that records what happened: 8b5f61f6 itself, read in the row.
6. the ledger: no ruling on an empty `--repo`, nor on `--repo` naming the estate.

The step that answered: **4** (two consumers of one argument disagree).

A wider reading the row does not state, found at step 4 and measured by the plants:
**`--repo` naming the estate itself, or a worktree of it, also turns the estate's guards OFF**,
because `estate` is decided by the flag's presence, not by the target. `session_binding.
route_refusal` already decides "this estate's repository" by common git dir, so the route
has two definitions of the estate, and the tool's is the wrong one.

**CL-907, the claim with its file and quote.** `adaptive_apex/governance/landed_imports.py`:

    CODE_ROOTS = ("adaptive_apex", "tools", "scripts")
    EXPORT_ROOTS = CODE_ROOTS + ("config",)

and in `check`: `if before.get(r, "OK") != "OK": reading.inherited.append((r, why))`.

1. cached data: the row's measurement (A6, b42fee28): `inherited (fails at HEAD too, not
   refused): scripts/mc_fault_intake.py (FileNotFoundError ...landed_imports_...`.
2. the docstring: "It reads the code roots and `config/`; a module that reads another tracked
   file at import reads it from the export only if it is under those roots." **The gap is
   declared**, and by clause (c) a declared gap explains the ABSENCE of a measurement, never
   the VALUE of one: the route prints this module under `inherited`, which is a value (it
   says the module fails at HEAD as a fact of the code), when it is an absence (the check
   could not see it).
3. provenance: CL-533 (research/R-F21-governance-tooling-ninth.md §9) chose the roots;
   CL-764 split TIMED_OUT from NO_READING but kept per-module failures binary.
4. consumer: the session reading the landing's output, and `reasons` (refuses only `refused`).
5. store: the landing output in the row.
6. ledger: no ruling on what the check exports.

The step that answered: **2**, read under clause (c).

## Differential

CL-865:
- **G1 (taken): the target's identity decides the guards, and an empty or blank target is
  refused.** Evidence: the plants: `--repo` naming the estate and naming a worktree of it run
  no session binding on HEAD (RED), an empty and a blank `--repo` commit to the estate (RED).
- G2: only the empty string is wrong (refuse `""`, keep `estate = a.repo is None`). Separated
  by the estate-naming plant: G2 leaves `--repo <the estate>` landing with the guards off.
- G3: the caller's shell is wrong (`${V:?}`, `set -u`); the tool is right. Separated by the
  record: the route exists so a session's slip cannot land (CLAUDE.md W4); and POSIX `set -u`
  fails only on UNSET, not on a variable set to empty (source table), so the shell fix does
  not cover the case at all unless every caller writes `:?`.

CL-907:
- **H1: the export lacks a file the module reads at import (here `tests/`).** Evidence: the
  measurement below (route roots vs route roots plus `tests/`).
- H2: the gate is broken at HEAD for a reason of its own. Separated by importing it in the
  full checkout (it imports) and in the export plus `tests/` (measured below).
- H3: the reading is right and the row is a wording issue. Separated by `reasons`: a module
  in `inherited` is never refused, so a real break of this module after a landing reads the
  same and lands. That is a protection gap, not wording.

## Gap (R3)

CL-865: **missing: one definition of "this estate's repository" that the commit route's
guards and its target agree on.** Today the tool decides the guards by whether `--repo` was
typed and the target by whether it was non-empty, so an empty `--repo` lands in the estate
with its guards off, and `--repo` naming the estate (or a worktree of it) does the same.

CL-907: **missing: a reading that tells "the check could not see this module" from "this
module fails at HEAD too".** Today a module that reads at import a tracked file the export
does not carry fails in both trees and is printed as `inherited`, never refused, so a real
break of it lands.

## Classification

Neither row touches money, a venue order, the universe or compliance, a §51 or §46.3
amendment, an append-only rewrite, or an external send. CL-865 adds no number. CL-907 adds
no number in a decision path: which roots are exported is a scope, and the existing
BUDGET_S (120 s, chosen a priori in research §10 of CL-533) is unchanged. Engineering,
inside the delegation interval.

## Pre-mortem

*Assume the fix failed in a month. Why?*

CL-865:
- a caller passes `--repo` with a relative path that resolves into the estate from a vault
  shell: covered, the identity is the resolved common dir, not the spelling;
- a test harness passes `repo=` a scratch with `--repo` the same scratch and expects the
  vault path (estate guards OFF): the identity is compared with the ESTATE (`REPO`), not with
  the `repo` parameter, so a scratch stays "another repository" — the existing tests of
  `--repo` (test_cl874, test_cl304, others) are in the focused set to prove it;
- a separate CLONE of the estate is named: it has another common dir, so it is "another
  repository", which is `route_refusal`'s own documented scope (R-GIT-4 §4). Kept, not
  widened: a clone's commit does not reach the estate repository.

CL-907: see the CL-907 sections below the measurement.

## Research, graded

| Grade | Source | What it says (verbatim, fetched 2026-11-20) | How it bears here |
|---|---|---|---|
| A | git documentation, `git -C` (git-scm.com/docs/git; the tool's own normative docs) | "If <path> is present but empty, e.g. -C "", then the current working directory is left unchanged." | **argues the other way**: git treats an empty path as "no change". The answer: git's `-C` changes only where git looks, and runs every one of git's own checks wherever it lands; our empty path changes which CHECKS run. Leniency there costs nothing; here it switched guards off |
| A | Python docs, Truth Value Testing (docs.python.org/3/library/stdtypes.html) | false values include "empty sequences and collections: '', (), [], {}" | the mechanism of the contradiction: `if a.repo` and `a.repo is None` disagree only on `""` |
| A | Python docs, argparse | "The default keyword argument of add_argument() specifies what value should be used if the command-line argument is not present." | a given `""` is PRESENT: the default does not apply, so the tool must decide what a present empty value means |
| A | GNU Bash manual, Shell Parameter Expansion | `${parameter:?word}`: "If parameter is null or unset, the shell writes the expansion of word ... to the standard error and ... exits with a non-zero status." | the caller-side counter-position (G3): it guards only callers who write it |
| A | POSIX Shell Command Language §2.6.2 | "If parameter is unset and set -u is in effect, the expansion shall fail." | `set -u` covers UNSET only; a variable set to empty passes it. The shell route does not close this case |
| A | MITRE CWE-20, Improper Input Validation | "does not validate or incorrectly validates that the input has the properties that are required to process the data safely and correctly" | an empty `--repo` lacks the property the route needs (a target repository) |
| A | IETF RFC 9413 (2023), *Maintaining Robust Protocols* | quotes "Be strict when sending and tolerant when receiving", then argues "a flaw can become entrenched as a de facto standard" | the robustness principle is the lenient position; RFC 9413 argues against tolerating faulty input. Network protocols, applied by analogy |
| A | Python docs, importlib.resources | "Resources and packages do not have to exist as physical files and directories on the file system" | CL-907: a module that opens a path at import binds itself to a layout; an export of part of the tree is such a layout |
| A | JUnit 4 `Assume` javadoc | "A failed assumption does not mean the code is broken, but that the test provides no useful information." | CL-907: the third outcome. A check that could not see a module says so, it does not report a failure |
| A | packaging.python.org, *src layout vs flat layout* | misconfiguration "could result in files not being included in a distribution" | CL-907: checking from a partial copy finds missing-file faults the full checkout hides; the price is false alarms from files deliberately left out |
| A | check-manifest (github.com/mgedmin/check-manifest, the tool's own docs) | "Tool to check the completeness of MANIFEST.in for Python packages" | the established practice: say what the copy lacks, against version control |
| B | Hynek Schlawack, *Testing & Packaging* (hynek.me, 2015/2021; sells nothing on the page, donation-funded) | "your tests do not run against the package as it will be installed by its users ... They run against whatever the situation in your project directory is." | shapes CL-907: the export and the checkout are different situations; the reading must name which one it measured |
| A | pytest docs, *Good Integration Practices* | tests "can run against the local copy with an editable install"; also "you want to test the *installed* version of your package" | **partly the other way** for CL-907: run against the full checkout to avoid false alarms. Answered in the CL-907 design: the export gains what modules read, it is not replaced by the checkout (the checkout holds every session's uncommitted code, CL-533's own reason) |

No source was found that argues an import gate should run on the full checkout (one search,
recorded as the research leg's own limit).

## Measured on our stores (derived from data, the stores named)

**CL-907**, `research/measure_cl907_export_import_failures.py` on commit 3d7fcd36 (the tree,
exported exactly as the route exports it; every library module by `landed_imports.is_library`
imported in batches of 120 through `landed_imports.run_importer`):

| | route roots | route roots + `tests/` |
|---|---|---|
| library modules | 1,653 | 1,653 |
| export | 8.7 s, 126.2 MB | 19.9 s, 145.1 MB |
| failing at import | 6 | 5 |

The six, and what each is:

- `scripts/mc_fault_intake.py`: FileNotFoundError, `tests/test_fault_intake.py`. **Tracked,
  outside the export.** Imports with `tests/` exported. The row's case.
- `scripts/mc_cl65_sesoi_v2.py`: FileNotFoundError, `data/cache/GBPUSD_FOREX_daily.csv`.
  **Untracked** (a live cache; CL-167 took live stores out of git): no export of any commit
  can carry it. Today printed `inherited`, which is the same misreading.
- `adaptive_apex/runtime/attribution.py`: `ImportError: cannot import name 'OpenPosition'
  from 'adaptive_apex.runtime.trade_lifecycle'`. **A real HEAD break**, reproduced in the full
  checkout; the file is unchanged since the initial commit 49b3b1c1 and nothing imports it.
  Correctly inherited. Not this row's: drafted through the door as its own fault.
- `adaptive_apex/research/design_sims/{archsim,checker_v6_ext,testsim2}.py`:
  UnicodeEncodeError (`−`, `→`) — they print at import, and the importer's stdout
  is a pipe in the locale code page. They fail the same way under any piped run, so
  `inherited` is a true reading of a piped import. Not changed here; named in the residue.

So the blind spot is **two** modules at HEAD, of two kinds: a tracked file outside the
roots (1) and an untracked store (1). Exporting `tests/` whole would cover the first kind
only, at +11 s on every export (the route exports twice when anything fails), and would
miss the next tracked file outside `tests/` too.

## The CL-907 design

**Carry what a module reads, when it reads it; say when nothing can.** On the new side, a
module failing with an OSError whose `filename` lies under the export root is examined:

- the path is TRACKED in the tree being landed: it is exported into the scratch tree (a
  `git archive` of that one path) and the module is imported again; repeated until no new
  tracked path is named (each round adds at least one new path, so it ends; inside the
  existing BUDGET_S, no new number). The HEAD side is given the same paths from HEAD before
  it is read, so a file the commit itself adds is not mistaken for a HEAD failure;
- the path is NOT tracked: the module goes to a new list, `unmeasured`, printed `not
  measured (reads <path> at import, which no commit carries)`. Never refused, never
  `inherited`.

The importer records `e.filename` beside each failure (a separate map in its reading file),
so the path is read from the exception, not parsed from its text.

**What the mechanism does that the check does not require (R3):** it covers any tracked
file outside the roots, not `tests/` only (the plants use `tests/`); it reports untracked
reads as unmeasured (the row asked for either remedy, this does both, by kind); it costs
nothing on a landing where no module reads outside the roots (today's every landing but
these two modules).

## CL-907 pre-mortem

- a module reads a tracked DIRECTORY (`glob` under a path): the OSError names no file, the
  module stays as today (`inherited`), and the residue says so. Measured: none at HEAD;
- a module reads a file the commit DELETES: the new tree does not track it, so a naive
  carry would read `unmeasured` when it is a real break. Answered: a path untracked in the
  new tree but tracked at HEAD is a deletion; the module is compared at HEAD as before, with
  the path carried from HEAD there, so it is REFUSED. A plant pins it;
- the extra export is slow: one `git archive` of named paths, measured in the replay.

## Pre-registration (replay, written before the code it evaluates)

`research/replay_cl907_landings.py` replays the landed-tree check, old code against new
code, on the newest 20 commits of the estate that touched a `.py` under the code roots,
each as the landing of its own diff onto its parent. Criteria, fixed now:

- **R1** every module whose reading moves from `inherited` to anything else names a
  carried tracked path or an untracked path in its old reason;
- **R2** no commit moves from CLEAN to REFUSED unless R1 explains the refused module;
- **R3** report, per commit, both check times; no bound is set (a priori: the carry runs
  only on failure, so most commits must read the same seconds within noise).

A failure of R1 or R2 stops the build and goes in this note as the finding.

## Reconciliation

- **Code (what runs):** `estate = a.repo is None` beside a truthiness test (CL-865);
  EXPORT_ROOTS fixed and every per-module failure binary (CL-907).
- **Vault (what was ruled):** CL-241 scoped `--repo` to the vault; CL-533's research named
  the export's limit in its docstring; no ruling on either reading.
- **Research (what is known):** reject a present-but-empty value (CWE-20; argparse's
  "present"), with git's `-C ""` the lenient exception explained by what it changes; a check
  that could not observe says "no information" (JUnit `Assume`), and a partial copy needs its
  missing files named (check-manifest).

Where they disagree, why: the code and the vault disagree on CL-865 because `--repo` was
written for one target (the vault) and its guard flag was written for that target only — an
**unbuilt intent** (the estate's own definition of itself already existed in
`session_binding.route_refusal`, unused by the tool). CL-907's code and the research
disagree because the docstring declared the limit and the output never did — a **stale
document** relative to its own reading.

**Agreement:** all three legs agree that the target, not the argument's presence, must decide
the route's guards, and that an unmeasured module is a third reading; they DISAGREE on
leniency for an empty path (git's own `-C ""` is lenient), answered above by what the empty
value changes here (which checks run, not where git looks).

## Simulation leg

No figure, threshold or decision-path policy moves in either row (no `R24` literal owed):
CL-865 changes which existing guards run; CL-907 changes what the existing check can see.
The replay above stands in for a simulation on the shipped path, on real landings.

## Break-test before adopting

- reused holdout / hindsight labels: the plants were written before the code and run RED on
  3d7fcd36; the replay criteria are fixed above before the new code exists;
- small N per cell: the measurement covers all 1,653 library modules, not a sample; the replay
  N is 20 landings, enough to see a slowdown or a new refusal, not to estimate a rate;
- uncounted trials: one design per row; G2, G3, H2, H3 are recorded with their evidence;
- cost differences: CL-907's carry costs a second export only on a failing module; the
  `tests/`-whole alternative costs +11 s on every export and was dropped for that;
- a settled ruling it re-opens: none (CL-241's scope is kept; CL-533's regressions-only rule is
  kept: nothing inherited becomes refused unless it is measurable now);
- an existing module it duplicates: CL-865 REUSES `session_binding`'s estate definition rather
  than adding a third; CL-907 extends `landed_imports`, it adds no module.

## Results of the pre-registered replay (run 2026-11-20 against the pre-registration at 8e0e58e5)

`research/replay_cl907_landings.py 8e0e58e5 20`, old check = `landed_imports.py` at 8e0e58e5,
new check = the build. The first run crashed in the harness before any landing was read
(`load_old` did not register the module in `sys.modules`, which `dataclasses` reads); the
harness was fixed in place, with a comment saying so, and **no criterion changed**.

- N = 20 landings (the newest 20 commits touching a `.py` under the code roots, 8583d8cd back).
- **R1 PASS.** Three landings (8583d8cd, 585d9643, 5edab15f) moved `scripts/mc_fault_intake.py`
  out of `inherited`; each old reason is the `FileNotFoundError` on `tests/test_fault_intake.py`.
  In the new reading the module is carried and IMPORTS: it is checked and clean, not merely
  re-labelled.
- **R2 PASS.** Every landing reads CLEAN under both checks; no landing moves to REFUSED.
- **R3 (report only).** Median check time 16.3 s old, 15.8 s new; max 26.0 s old, 23.7 s new
  (one process, sequential, a loaded machine): no cost measurable at this N.
- Not exercised by the replay: the untracked-store reading (`unmeasured`) — none of the 20
  landings reached `scripts/mc_cl65_sesoi_v2.py`. It is pinned by the plant
  `test_plant_a_module_reading_an_untracked_file_is_not_measured_not_inherited` only.
