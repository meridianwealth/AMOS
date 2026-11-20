# R-CL902-1 — should `register_order.py --check` read RED on a declared cycle? (CL-902, provisional sent back)

Session A1, worktree wt-A1, 2026-11-20 (date -u). Cluster F242-REGISTER-ORDER-STARTABLE-BLOCKER, row CL-902 (FOLDED fa9d52ad). This is the provisional R-CL902-1, built at 89ef7ccc and IN FORCE, which Hussain sent back on 2026-11-20 with the other provisionals that had not run the four steps (ledger dated note, amos-assistant, *"ones which are not please send them back to finish the four step method"*). It stays in force as built while this runs (addendum 718).

**Nothing is changed by this note.** `tools/register_order.py` and every register cell stay as they are until he rules.

## 0. The question

`tools/register_order.py` `check_column`, as built at 89ef7ccc:

> *"# F242 / CL-902: a declared cycle reads RED here even when the column is current. The order test is already red on one (some row of a cycle must precede its blocker), and before this it was the only signal, with a message that named a symptom."*

and `_say_cycles`, which `--write` calls:

> *"`--write` is NOT refused on one: the column it writes is still the computed order, and a refusal would leave the register stale as well as knotted. `--check` is where a cycle reads red."*

The basis given so far was chosen a priori: *the order test is already red on any cycle*. The question is what `--check`'s exit code should mean when the register declares a cycle.

## 1. Step 1: each option broken alone on our stores

**Method.** `research/measure_cl902_1_check_on_cycle.py`, read-only. The two order rules are applied through `research/measure_f242_order_rule.py`'s `rule()` (T = the rule before R-CL902-2 option D, frozen there; D = the rule shipped at a366f96e); the tool on disk is not touched, the vault is read through `git show`. Derived from data: vault `05-build/open-items.md`, every commit of it since 2026-10-20 (874 commits, 4bd62ff to bb66093), the live register at vault bb66093, tree 984cff1d. Record: `artifacts/cl902_1_check_on_cycle/step1_run1.json`.

**The options.**

| | What `--check` and `--write` do on a declared cycle |
|---|---|
| i | `--check` RED, column current or not; `--write` writes and prints the cycle (AS BUILT, 89ef7ccc) |
| ii | `--check` GREEN when the column is current; the cycle is PRINTED as a warning; `--write` as i |
| iii | as i, AND `--write` REFUSED on a cycle, the column left as it was |
| iv | `--check` RED on a cycle only when a cycle row is ordered BEFORE its live blocker (the order test's own failure); else as ii |

**Who consumes the exit code** (grep of `adaptive_apex/`, `scripts/`, `tools/`, `tests/` for `check_column` and `register_order` with `--check`, 2026-11-20; no `.yaml`, `.ps1` or nightly config names it):

1. `tests/test_register_order_is_derived.py` `test_the_written_column_matches_what_the_register_implies`, the anti-drift pin: *"assert check_column(REGISTER) == 0"*, docstring *"If this fails, the column was hand-edited or the register moved under it: re-run `tools/register_order.py --write`."*
2. `tools/fold_pending/F46_fix_order_cell.py` (a one-off fold tool of 3ac1d958): *"if RO.check_column(probe) != 0: raise SystemExit("REFUSED: the check does not read OK after the fix")"*.
3. `tests/test_register_order_cycles.py`, my own 89ef7ccc pins of option i (`test_check_reads_RED_on_a_cycle_and_prints_it` and the LIVE-BYTES plant).
4. Nothing else. `adaptive_apex/alerts/ask.py` pre-runs the plan (`tools/register_order.py` with no flag, exit always 0), not `--check`. None of the order tests is in `tests/live_state_tests.json`.

Two other signals already fire on a cycle, independent of `--check`: the order test `test_a_row_comes_AFTER_every_live_row_it_declares_as_a_blocker`, and `test_the_LIVE_register_declares_no_cycle` (89ef7ccc).

### What the stores show

**The register's history.** In 874 commits, a declared cycle stood in **94**, all ONE episode: `L28 -> L32 -> L28`, from f3d4271 (2026-11-18 19:13Z) to 2c59517 (2026-11-20 10:59Z), **39.8 hours**, ended at 99a4e93 when a session reworded L28's cell after the order test failed. The order test was red on **94 of 94** cycle commits and on **0** commits with no cycle (under the rule of each commit's day: T for 868, D for the 6 since the regeneration at 27ed3e9). So on this record the order test and "a cycle is declared" are the same event.

**A limit, measured and not used.** Re-reading the stored Order column of an old commit with today's tool calls 868 of 868 T-era commits stale. That is today's parser, not the column of its day: CL-928 (90966f23) now reads the one-digit handles D9 and D10, which the tool of those days could not, and they head every sample's stale list (2c59517: 43 stale, D10 and D9 first). So history cannot say on how many cycle commits the column was current; that question is answered by the plant below, where the column is regenerated first.

**The live register now** (vault bb66093, rule D): no cycle, no order-test failure, column current. All four options read 0.

**The plant on live bytes, a scratch copy.** The first two free live rows by Seq, D10 and D9, each given `BLOCKED-BY:` the other, then the column REGENERATED, so only the cycle can make `--check` red. The twin gives only D10 the token.

| World | Option | `--check` | `--write` | Tests red |
|---|---|---|---|---|
| plant: D10 <-> D9 | i | 1 | writes | order test, live no-cycle test, anti-drift pin |
| | ii | 0 (cycle printed) | writes | order test, live no-cycle test |
| | iii | 1 | REFUSED | order test, live no-cycle test, anti-drift pin |
| | iv | 1 | writes | order test, live no-cycle test, anti-drift pin |
| twin: D10 -> D9 only | all four | 0 | writes | none |

### Each option, broken alone

**i, as built.**
- *What it gets right.* Anyone who runs `--check` alone, outside the suite, sees the cycle and a non-zero exit.
- *Where it breaks.* (a) The anti-drift pin goes red on a cycle with a CURRENT column, and its own words then send the reader the wrong way: *"the column was hand-edited or the register moved under it: re-run --write"*. `--write` changes nothing (the plant: 0 stale after the write) and the pin stays red. One cycle reds three tests, two of which already say it in its own words. (b) `F46_fix_order_cell.py` REFUSES a correct one-cell fix whenever any unrelated cycle stands anywhere in the register (*"the check does not read OK after the fix"*); for the 39.8 hours of L28/L32 it would have refused every fix. (c) Earlier detection: none. Nothing runs `--check` on a schedule of its own; the pin runs it inside the same suite as the order test, so the cycle is seen at the same moment either way. On 2026-11-20 the order test alone found it.

**ii, green with a printed warning.**
- *What it gets right.* The exit code answers one question, the one the pin and F46 ask: is the stored column the computed order. The cycle is still printed by `--check`, the plan and `--write`, and still read red by two tests (the order test and the live no-cycle test), each with the rows named.
- *Where it breaks.* (a) A person or script running `--check` alone and reading only the exit code is not told. No such consumer exists today (the grep above), but a future one would have to read the printed lines. (b) It reverses a pin of my own: `tests/test_register_order_cycles.py` `test_check_reads_RED_on_a_cycle_and_prints_it` would change to assert 0 (a pin of the provisional, not an S1 regression, but it must be named).

**iii, red and `--write` refused.**
- *What it gets right.* Nobody can write a column that carries an arbitrary order for the knotted rows.
- *Where it breaks.* (a) The column ALSO goes stale for every other row while the cycle stands: in the L28/L32 episode, 94 commits and 39.8 hours in which rows were added and closed, and the Order column Hussain's dispatch reads could not be regenerated. (b) The anti-drift pin then says *"re-run --write"* and `--write` refuses: the pin's own remedy is forbidden. (c) Only two rows' order is arbitrary in a cycle; refusing the write freezes all 276. This breaks hardest of the four.

**iv, red only when a cycle row precedes its blocker.**
- *Where it breaks.* It is option i under another name. The planner must emit some row of a cycle first, and that row precedes the row it waits on, so the order test fails on EVERY cycle: 94 of 94 in history, the plant included, under both T and D. It has no world in which it differs from i, and carries i's breaks.

**Step 1 finding.** The exit code under i, iii and iv carries a second question (is there a cycle) that two tests already answer with the rows named, and in doing so makes the pin and the fold tool give wrong advice or refuse correct work. ii keeps the exit code to one question and loses nothing measured on our stores; its one break is a consumer that does not exist today.

## 2. Step 2: the sources, fetched and quoted from full text

**How they were read, and the limit of it.** A research leg fetched each source's full page on 2026-11-20, then made a SECOND, separate fetch asking whether each quoted string is on the page. "Twice" means the second read found the words; "once" means it did not confirm them. The fetch tool passes each page through a small model, so "verbatim" means the words that read returned. **Only quotes read twice are used in step 3.** A source read only as an abstract or snippet is NOT USED.

**What no source measures.** No source covers the exact case here: a check whose exit code would report a condition that two OTHER tests in the same suite already report, naming the rows. Each source below speaks to one half: how a dependency tool treats a cycle, or what one check's exit code means.

| Grade | Source | The finding, quoted | Read | Scope and limit |
|---|---|---|---|---|
| B | Python `graphlib` documentation, docs.python.org/3/library/graphlib.html. CPython's own documentation; nothing sold | `static_order()`: "If any cycle is detected, CycleError will be raised." Class: "A complete topological ordering is possible if and only if the graph has no directed cycles" | Twice | A library exception, not a CLI exit. **Argues for a hard failure (i)** |
| B | POSIX `tsort`, Issue 8, pubs.opengroup.org/onlinepubs/9799919799/utilities/tsort.html. The standard; nothing sold | "If a cycle is found in the input, diagnostic or warning messages shall be written to standard error"; "If the -w option is specified, these messages shall be diagnostic messages."; "If a diagnostic message is written, the final exit status shall be non-zero." RATIONALE: "applications cannot distinguish, from the exit status, errors caused by cycles from other errors" | Twice | Without `-w` a cycle may be a WARNING only; with `-w` it must fail. **Both ways at once**: the hard failure is opt-in, and the rationale concedes a plain non-zero exit cannot say which condition fired |
| B | GNU coreutils `tsort` manual, gnu.org/software/coreutils/manual/html_node/tsort-invocation.html. Nothing sold | "tsort detects any cycles in the input and writes the first cycle encountered to standard error." | Twice | The manual does not say which exit a cycle gives (a snippet said 1; the test file was 404, so that is NOT USED) |
| B | GNU make manual, "Error Messages", gnu.org/software/make/manual/html_node/Error-Messages.html. Nothing sold | "Circular xxx <- yyy dependency dropped."; "This means that make detected a loop in the dependency graph"; "Errors that are fatal are prefixed with the string ***" | Twice | The Circular entry carries no `***`: make drops the edge and goes on. **The other way: a warning (ii)** |
| B | `git diff` documentation, git-scm.com/docs/git-diff. Nothing sold | `--exit-code`: "it exits with 1 if there were differences and 0 means no differences" | Twice | A check exit that answers one question |
| B | GNU diffutils manual, "Invoking diff", gnu.org/software/diffutils/manual/html_node/Invoking-diff.html. Nothing sold | "An exit status of 0 means no differences were found, 1 means some differences were found, and 2 means trouble." | Twice | One question per code; trouble gets its own |
| B | Black documentation, black.readthedocs.io/en/stable/usage_and_configuration/the_basics.html. An open-source project; nothing sold | `--check`: "Don’t write the files back, just return the status."; "code 1 if some files would be reformatted"; "code 123 if there was an internal error" | Twice | The nearest analogue to our `--check`: is the stored artefact what the tool would write |
| B | Terraform `plan`, developer.hashicorp.com/terraform/cli/commands/plan. HashiCorp sells Terraform Cloud and Enterprise | "0 = Succeeded with empty diff (no changes)"; "1 = Error"; "2 = Succeeded with non-empty diff (changes present)" | Twice | Separates "the answer is yes" from "error" |
| A (a review, not a replication) | Chromik and others, systematic review of computational approaches to alarm fatigue in intensive care, Frontiers in Digital Health 2022, frontiersin.org/journals/digital-health/articles/10.3389/fdgth.2022.843747/full. Peer-reviewed PRISMA review | "large amounts of technically false or clinically irrelevant alarms provoke alarm fatigue in staff"; "leading to desensitisation towards critical alarms"; "ICU staff experiencing alarm fatigue might delay or dismiss alarms" | Twice | ICU alarms that are FALSE or IRRELEVANT. Silent on two TRUE alarms for one condition (the second read confirmed it). Bears on a red whose remedy is wrong (step 1, i's break (a)), not on duplicates |
| A (a position paper, not replicated) | **The other way.** Kudrjavets, Kumar, Nagappan and Rastogi, "The Unexplored Terrain of Compiler Warnings", ICSE-SEIP 2022, read at ar5iv.labs.arxiv.org/html/2201.10599. Peer-reviewed | §1: "Google takes a somewhat contrarian approach by aiming to never issue compiler warnings" … "because they find that developers ignore them." §3: "we rarely observe projects treating warnings as errors and triggering build breaks as a result." §3: "The main reason is the lack of empirical evidence to show either correlation or causal relationship between fixing compiler warnings and decrease in defect density." | Twice | Industry experience, not a measurement; the Google finding is second-hand (Winters and others 2020, not fetched). **Argues that a printed warning (ii) is ignored**, and admits the evidence is thin |
| B | GCC "Warning Options", gcc.gnu.org/onlinedocs/gcc/Warning-Options.html. Nothing sold | "Warnings are diagnostic messages that report constructions that are not inherently erroneous but that are risky or suggest there may have been an error."; `-Werror`: "Turn all warnings into errors." | Twice | The split and the opt-in escalation exist; no evidence either works |

**Read once, NOT USED to decide.** Gradle's guide, that a "should run after" rule "will be ignored if it introduces an ordering cycle" (once; soft ordering only).

**Not opened in full, NOT USED.** Johnson and others, ICSE 2013 (abstract-only; full text 404 or DNS failure). Sadowski and others, CACM 2018 (403; the PDF could not be rendered). Meszaros, xUnit Test Patterns, "Assertion Roulette" and "Eager Test" (refused, 403). A scoping review at PMC12181921 (a browser check). The GNU `tsort` test file (404). systemd.unit and the Bazel glossary were opened and say nothing on cycles.

**What the sources say when set against step 1.**

1. **The check tools agree: one exit code answers one question** (git diff, GNU diff, Black, Terraform, all read twice). Black's `--check` has our `--check`'s exact shape: is the stored artefact what the tool would write. None folds a second condition into the same code, and POSIX's rationale says why that hurts: a plain non-zero exit "cannot distinguish" which condition fired. That is step 1's break (a) of option i: the pin reads `--check`'s 1 as "stale" and prescribes `--write`.
2. **Dependency tools split.** graphlib fails hard; POSIX tsort fails only under `-w` and otherwise may warn; GNU make warns and drops the edge. A cycle fails hard where the tool's OUTPUT is the order. Our tool's order outputs are the plan and `--write`, and option i fails neither; it fails the CHECK, which none of these tools has.
3. **The other way, taken seriously.** Kudrjavets and others: warnings are ignored. Against step 1, this bears on whoever runs `--check` by hand and reads only its exit. On our stores the cycle is NOT left to a warning under ii: two tests go red on it, rows named, in every suite run (94 of 94 commits). The finding argues that a cycle must make SOMETHING red, which it does under every option; not that the column check must be the thing.
4. **Disagreement between the legs, stated.** The research is general (compilers, ICU wards, CLI conventions); none measures redundant true alarms, and our suite is run by sessions under a drill that reads every red. Whether an exit-only consumer appears later is unmeasured; it is ii's named limit from step 1.

## 3. Step 1, continued: options v and vi, raised by the sources, broken alone on our stores

Two options came out of step 2 and are broken here BEFORE any recommendation names them. Same script, extended (`research/measure_cl902_1_check_on_cycle.py`, options v and vi added, and a column for `F46_fix_order_cell.py`'s refusal, which run 1 described in prose and did not tabulate). Record: `artifacts/cl902_1_check_on_cycle/step1_run2.json`, vault df3eb49, tree 6eab69e1 (877 commits; the four options of run 1 read as they did, and the history base is unchanged: 94 cycle commits, order test red on 94, on 0 without a cycle).

| | What `--check` does on a declared cycle |
|---|---|
| v | a DISTINCT exit: 0 current, 1 stale, 2 a cycle with the column current (GNU diff's and Terraform's convention, step 2) |
| vi | as ii by default; RED on a cycle only under an opt-in `--strict` (POSIX tsort's `-w`, step 2) |

| World | Option | `--check` | Tests red / consumers refused |
|---|---|---|---|
| plant: D10 <-> D9, column regenerated | i, iii, iv | 1 | order test, live no-cycle test, anti-drift pin, F46 refuses a correct fix |
| | ii | 0 | order test, live no-cycle test |
| | v | **2** | order test, live no-cycle test, anti-drift pin, F46 refuses a correct fix |
| | vi | 0 (`--strict`: 1) | order test, live no-cycle test |
| twin, and the live register | all six | 0 | none |

**v, a distinct exit.**
- *What it gets right.* The code no longer lies about which question failed: 2 is not "stale", so a reader of the code alone can tell.
- *Where it breaks.* Every consumer we have tests `== 0` or `!= 0` (the pin: *"assert check_column(REGISTER) == 0"*; F46: *"if RO.check_column(probe) != 0"*). Both read 2 exactly as they read 1, so on our stores v breaks in every place i breaks. It helps only once each consumer is rewritten to read the code, which is a change to the pin, a check, and not this ask's to make (R3: nothing about the check is changed to accommodate a build).

**vi, ii with an opt-in strict flag.**
- *What it gets right.* Every consumer today reads the default, so on our stores it is ii exactly. A future exit-only consumer (ii's one named break) can opt in, as tsort's `-w` lets it.
- *Where it breaks.* (a) A flag with no consumer: nothing passes `--strict` today, and step 1's grep found no exit-only reader to give it to. (b) A future consumer that reads only the exit code but does not know to pass the flag is in ii's position anyway. So vi buys the exit-only reader's protection only for a reader who already knows about cycles.

## 4. Step 3: the options refined, and the recommendation

**What the six options come to, on our stores and against the sources.**

| | Cycle still reds the suite? | Pin red with a current column (wrong remedy) | F46 refuses a correct fix | Column frozen while a cycle stands | An exit-only reader told | Verdict |
|---|---|---|---|---|---|---|
| i (as built) | yes, 3 tests | yes | yes | no | yes | breaks (a), (b) |
| ii | yes, 2 tests, rows named | no | no | no | no, printed only | one named limit |
| iii | yes, 3 tests | yes, and its remedy is refused | yes | **yes, 39.8 h on the record** | yes | worst |
| iv | identical to i on every world measured | | | | | is i |
| v | yes, 3 tests | yes (pin tests `== 0`) | yes (F46 tests `!= 0`) | no | yes, with its own code | is i on today's consumers |
| vi | yes, 2 tests | no | no | no | only if it passes `--strict` | ii plus an unused flag |

**Refinement.** The question in step 0 was "should `--check` read red on a cycle". The stores reframe it: a cycle ALREADY reads red, in every option, through the order test and the live no-cycle test, each naming the rows (94 of 94 cycle commits). What the options actually decide is whether the COLUMN check's exit code carries that second question too. Step 2's check tools (git diff, GNU diff, Black, Terraform, read twice) each give one question one code; POSIX's rationale names the cost of folding two: *"applications cannot distinguish, from the exit status, errors caused by cycles from other errors"*. On our stores that cost is concrete: the pin reads the 1 as stale and prescribes `--write`, which cures nothing, and the fold tool refuses correct work.

The other way (Kudrjavets and others, read twice: warnings are ignored) is answered by the stores, not set aside: under ii a cycle is never only a warning, because two tests fail on it. If the order test or the live no-cycle test were ever removed, that answer would go, and the recommendation with it; that is why the recommendation names them as the condition.

**RECOMMENDATION: A = ii.** `--check`'s exit answers one question, is the stored column the computed order; on a declared cycle it still PRINTS the `CYCLE:` lines and the rows, and exits 0 when the column is current. The cycle's red lives in the two tests that already carry it. Reason: on our stores it is the only option under which no consumer of the exit is misled or refuses correct work (step 1 and its continuation), it keeps the column regenerable through a cycle (against iii), and it is the check-tool convention the sources read twice agree on. Its named limit: a future reader of `--check`'s exit ALONE is not told of a cycle; none exists today (step 1's grep).

Then, in order: **B = vi** (ii plus an opt-in `--strict`; worth it only if an exit-only consumer is ever named, and then that consumer should pass it), **C = i as built** (in force today; correct about the cycle, wrong for the pin and F46), **D = v** (honest code, but every consumer reads it as i). iii and iv are not offered: iii freezes the whole column and forbids the pin's own remedy, and iv is i.

**What adopting A would change, stated now so the ruling is on the change itself.** One clause in `check_column` (the exit ignores `knots`; the lines are still printed). `tests/test_register_order_cycles.py` `test_check_reads_RED_on_a_cycle_and_prints_it` and the LIVE-BYTES plant `test_LIVE_BYTES_a_planted_two_row_cycle_is_named_and_reads_red` would assert 0 with the cycle printed: these are pins of the provisional itself, written at 89ef7ccc, so changing them on a ruling is the ruling's act, not an S1 regression. The docstrings of the module, `check_column` and `_say_cycles` would say where a cycle reads red. Nothing in the order test, the live no-cycle test or the anti-drift pin changes.

**Break-test of A before adopting it (build-method's seven items).**
- *Reused holdout.* The history (874 and 877 commits) was read once in step 1 and is not re-scored for the recommendation; the gate in step 4 runs on worlds it draws itself.
- *Hindsight labels.* The L28/L32 episode is known to be a cycle by construction; it is reported as a replay, and the planted cycle on live bytes carries the forward evidence.
- *Small N per cell.* One cycle episode in 877 commits. Nothing here estimates a rate from it; the claims are structural (which consumer reads which code), and the gate must show them on many drawn registers.
- *Uncounted trials.* Six options, all reported; none dropped after measuring.
- *Cost differences.* None: no money path.
- *A settled ruling it re-opens.* R-CL902-2 option D (RATIFIED, ledger 6d451fde) decides what a cell DECLARES; A leaves it untouched. R-CL902-1 itself is a provisional, sent back, not ruled.
- *An existing module it duplicates.* None; A removes a clause.

## 5. Step 4: pre-registration (written before the gate or any run of it)

No gate code exists when this is committed. `scripts/mc_cl902_1_check_on_cycle.py` is committed ALONE after it, unrun, and its records and results in a later commit. Nothing below has been run. Step 1's script read the stores; it draws no world and scores no criterion. This changes nothing in `tools/register_order.py` and no register cell.

**What the gate is.** Seeded worlds of registers whose truth is known by construction: whether a cycle is declared, and whether the stored column is current. Every check runs on the SHIPPED path: the register is written to a scratch file, the column by `RO.plan_write`, and `RO.check_column` is run on it with its printed lines captured. The as-built exit IS option i. The other options are read from the same run: STALE = the shipped output carries `STALE:`; CYCLE = it carries `CYCLE:`; then ii = 1 if STALE else 0; iii = i's exit, and `--write` refused when CYCLE; iv = 1 if STALE or (CYCLE and the order test fails); v = 1 if STALE, else 2 if CYCLE, else 0; vi = ii (no consumer passes `--strict`). The order test is `RO.plan`'s order checked against `analyse`'s live blockers, as `test_a_row_comes_AFTER_every_live_row_it_declares_as_a_blocker` reads it; the live no-cycle test is `RO.declared_cycles` non-empty.

**A world's register.** Live rows drawn uniformly from 20 to 60 (chosen a priori around the live register's 46 to 48 live rows, step 1), and settled rows from 0 to twice that (chosen a priori; settled rows only exercise the parser). Seq handles `A1` to `A99`, so one- and two-digit handles both appear. Each live row's `Blocked on` cell is "nothing." with probability 0.7, else it declares one or two earlier live rows by `BLOCKED-BY:` (chosen a priori; the declared graph is drawn acyclic, the shape D reads). Tiers 1 to 3 and four workstreams drawn evenly. Four kinds of world from each drawn register, each scored:

- **H** healthy: no cycle, column regenerated.
- **S** stale: no cycle, column regenerated, then ONE live row's Order cell changed to a wrong value.
- **C** cycle: a two-row or three-row cycle (even odds) planted among live rows by adding `BLOCKED-BY:` to their cells, then the column regenerated, so only the cycle can make the check red.
- **CS** cycle and stale: C, then one Order cell changed.

**The consumers, as they read the exit today.**

- PIN: red when the exit is not 0 (`test_the_written_column_matches_what_the_register_implies`). MISLEADING when red and the column is current.
- FIXER: as `tools/fold_pending/F46_fix_order_cell.py` does: one live row's Order cell is blanked, the correct value is written back, and the fix is REFUSED when the exit after the fix is not 0. Every fix here is correct, so every refusal is wrong.
- WRITER: one new live row is appended (cell "nothing."), then `--write` runs; under iii it is refused on a cycle. STALE AFTER WRITE when the column then differs from the computed order.
- EXIT-ONLY READER: told of a cycle when the exit is not 0 on a C world. No such consumer exists today; it is ii's named limit.

**The criteria. N = 300 registers per seed, each scored as H, S, C and CS. All must hold on every seed.**

- G1. In every C and CS world, the order test or the live no-cycle test is red (share 1.0). The cycle reds the suite whatever `--check` does.
- G2, THE DECIDING ONE. Under ii: the PIN is red on 0 of the C worlds and on 0 of the H worlds, and on every S and CS world (share 1.0). The pin keeps its meaning and still catches a stale column.
- G3. Under ii, the FIXER refuses a correct fix on 0 of the C worlds and 0 of the H worlds.
- G4. Under ii, STALE AFTER WRITE on 0 of the C worlds.
- G5, the gate's own power. Under i, the PIN is red on every C world and the FIXER refuses on every C world (share 1.0 each). Under iii, STALE AFTER WRITE is above 0 of the C worlds. A gate that cannot see i's and iii's breaks cannot be trusted when ii passes.
- G6, ii's named limit, shown. On every C world the EXIT-ONLY READER is told under i and is NOT told under ii. If ii told it, the gate would be modelling something other than the option.
- G7. Under ii, the check's printed output names every member of the planted cycle on every C world (the cycle is still SAID).
- G8. iv's exit equals i's on every world; vi's equals ii's; under v the PIN is red on every C world.

**Plants, each RED on its own criterion.**

- `ii_reads_cycle`: ii is given i's exit. G2, G3 and G6 red.
- `ii_refuses_write`: ii refuses `--write` on a cycle as iii does. G4 red.
- `ii_silent`: the `CYCLE:` lines are dropped from the captured output. G7 red.

**Seeds.** Fixed 9021 and 20261121. One fresh seed drawn from the operating system at the run, printed and written into its record.

**Decision fixed now.**

- G1 to G8 GREEN on the three seeds and all three plants RED: the ask is presented with ii recommended, as in step 3.
- G2, G3 or G4 fails on any seed: the recommendation of ii is WITHDRAWN in the results, and the ask is presented with C (i as built) recommended and the figures.
- G5 fails: the gate cannot see the breaks step 1 found on the stores; said in the results, and the ask then rests on step 1 alone, recommended as in step 3 but marked as resting on one plant and two consumers.
- G1 or G6 fails: the gate is modelling something else; nothing is presented until it is understood, and the criterion is not reworded.
- A plant reads GREEN: the gate has no power on that criterion; said, and the ask does not rest on it.

**What would make this wrong, written first.**

1. The worlds are mine, and the consumers are the two that exist today. A future consumer that reads the exit alone is ii's limit by construction (G6 shows it, it does not price it).
2. The gate shows STRUCTURE (which consumer reads which code on which world), not frequency. How often a cycle stands is step 1's one episode in 877 commits; nothing here estimates a rate.
3. Every check runs on the shipped `check_column` and derives the other options from its printed lines. If the shipped words `STALE:` or `CYCLE:` change, the derivation breaks; the gate must refuse rather than guess when neither line nor `OK:` appears.
4. The order test and the live no-cycle test are the condition of the recommendation (step 3). The gate assumes both stay in the suite; it cannot show that they will.

## 6. Step 4 results against the pre-registration at 95fbd116

**Order on the record.** Step 1 at d7f79035, and for options v and vi at 725f0a9e; step 2 at 6eab69e1; step 3 with the recommendation at e1693e92; the pre-registration at 95fbd116; the gate ALONE at 4acb0d5f, compiled and its helpers exercised on one drawn register before freezing (its commit message says so), no criterion scored, not edited since; this commit carries the records and these results. Nothing in `tools/register_order.py` or the register is changed.

**Records.** `artifacts/cl902_1_check_on_cycle/`: `gate_seed9021.json` (digest fe5df8b8a90f17d3), `gate_seed20261121.json` (e1d72e7c3d281504), `gate_seed73105.json` (the fresh seed, drawn by the operating system at the run; 43276bf0e0a0b844), and the three plants on seed 9021.

| Run | G1 | G2 | G3 | G4 | G5 | G6 | G7 | G8 | Verdict |
|---|---|---|---|---|---|---|---|---|---|
| seed 9021 | pass | pass | pass | pass | pass | pass | pass | pass | GREEN 8 of 8 |
| seed 20261121 | pass | pass | pass | pass | pass | pass | pass | pass | GREEN 8 of 8 |
| fresh seed 73105 | pass | pass | pass | pass | pass | pass | pass | pass | GREEN 8 of 8 |
| plant `ii_reads_cycle` | pass | **fail** | **fail** | pass | pass | **fail** | pass | **fail** | RED, on G2, G3 and G6 as pre-registered |
| plant `ii_refuses_write` | pass | pass | pass | **fail** | pass | pass | pass | pass | RED, on G4 as pre-registered |
| plant `ii_silent` | pass | pass | pass | pass | pass | pass | **fail** | pass | RED, on G7 as pre-registered |

`ii_reads_cycle` also fails G8, which the pre-registration did not name: G8 checks that vi's exit equals ii's, and the plant changes ii only. It is the plant working, not a second finding.

**Seed 9021, per world kind (300 registers each).**

| | i | ii | iii | iv | v | vi |
|---|---|---|---|---|---|---|
| C: pin red, all MISLEADING (column current) | 300 | **0** | 300 | 300 | 300 | 0 |
| C: fixer refuses a correct fix | 300 | **0** | 300 | 300 | 300 | 0 |
| C: column stale after `--write` of a new row | 0 | 0 | **300** | 0 | 0 | 0 |
| C: an exit-only reader told of the cycle | 300 | **0** | 300 | 300 | 300 | 0 |
| S and CS: pin red (column really stale) | 300, 300 | 300, 300 | 300, 300 | 300, 300 | 300, 300 | 300, 300 |
| C and CS: the suite red (order test or no-cycle test) | 300, 300 under every option | | | | | |

The FIXER's refusals on S (293 of 300 under every option) and CS (289 under ii and vi, 300 under the rest) are correct refusals, not scored by any criterion: the register is still stale after a fix of a DIFFERENT row; where the fixer happened to pick the stale row itself the check reads 0.

**The decision, as fixed in the pre-registration.** G1 to G8 GREEN on all three seeds and all three plants RED on their criteria: **the ask is presented with ii recommended, as in step 3.** The gate saw i's and iii's breaks (G5), so ii's pass is not the gate's blindness. ii's named limit is shown, not priced: an exit-only reader is told of a cycle on 0 of 300 C worlds under ii, against 300 under i (G6).

**Simulation leg:** scripts/mc_cl902_1_check_on_cycle.py

**Agreement:** the three legs agree. The stores (step 1: the pin's wrong remedy and the F46 refusal on a planted cycle, iii's 39.8-hour frozen column), the sources (step 2, read twice: a check's exit answers one question, and a folded code "cannot distinguish" which condition fired), and the gate (ii misleads no consumer and refuses no correct fix on any of 900 cycle worlds over three seeds, while i, iii, iv and v mislead the pin on every one) all point to ii. **Where they disagree:** the other-way source (Kudrjavets and others: printed warnings are ignored) is answered only because the order test and the live no-cycle test go red on every cycle (G1, 1,800 of 1,800 cycle worlds); the recommendation holds only while those two tests stay in the suite. And the gate shows structure, not frequency: one cycle episode in 877 commits is the only rate on record.

## 7. The ask, R-CL902-1

**Question.** When the register declares a cycle and the Order column is current, should `tools/register_order.py --check` exit red?

**Recommendation: A = ii.** No: exit 0, and keep printing the `CYCLE:` lines with the rows. The cycle stays red in the suite through the order test and `test_the_LIVE_register_declares_no_cycle`. As built (C = i, in force since 89ef7ccc) a cycle also reds the anti-drift pin, whose message prescribes a `--write` that cannot cure it, and makes the one-cell fold tool refuse correct fixes. B = vi (ii plus an opt-in `--strict`) only if an exit-only consumer is ever named; D = v (exit 2) is i for every consumer we have.

**On a yes, the build** (one clause and its own pins): `check_column`'s exit ignores the cycle lines it prints; `tests/test_register_order_cycles.py` `test_check_reads_RED_on_a_cycle_and_prints_it` and `test_LIVE_BYTES_a_planted_two_row_cycle_is_named_and_reads_red` re-pinned to exit 0 with the cycle printed; the docstrings of the module, `check_column` and `_say_cycles` say where a cycle reads red. Nothing in the order test, the live no-cycle test or the anti-drift pin changes.
