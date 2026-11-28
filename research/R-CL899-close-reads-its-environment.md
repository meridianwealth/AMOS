# R-CL899 — a close's verdict turned on where it ran: the command-line limit and the linked tree's stores (F241 / CL-899, CL-900)

Session A13, worktree wt-A13, 2026-11-20. Drill: FIX_DRILL.md. Asked for by amos-assistant the same day
("tooling and health fixes need no ruling"). Both rows logged through `tools/log_fault.py` into the new cluster
F241-CLOSE-READS-ITS-ENVIRONMENT (vault rows 4e5417a0, door lines 07c05c82). `scripts/fix_loop.py take CL-899`
REFUSED ("not a live row in the queue (state absent); only the checker opens rows"): a door-logged row is taken by
its hand, as CL-878 was.

## Route (R4)

**Claim 1 (CL-899), with its file and quote.** `data/governance/close_runs/F161-20261117T004837Z-208-run3.txt`:
*"FileNotFoundError: [WinError 206] The filename or extension is too long"*, raised from
`adaptive_apex/governance/handoff_check.py` line 396, `run_pytest`:
*"r = subprocess.run([sys.executable, "-m", "pytest", "-v", "-rfE", "-p", "no:cacheprovider", \*TDL.PLUGIN_ARGS,
\*(par or []), \*tests], ..."*. Runs 1 and 2 of the same close end the same way.

**Claim 2 (CL-900), with its file and quote.** `data/governance/close_runs/F48-20261117T004812Z-205-run1.txt`
line 6 lists `tests/test_health_receipt_findings.py::test_no_receipts_reads_not_graded_and_says_nothing_ran` among
the reds, and line 26 reads *"not located: over the 4-red budget"*. The test:
*"report = run_full_assurance("2026-09-17", root=".", health_root=str(tmp_path))"* then
*"assert report["checker_words"]["CORRECT"] == "not graded""*.

1. Own cached data. The close-run files answer claim 1 (three runs, one traceback). For claim 2 the close's own
   words, relayed by amos-assistant: *"red in the close's linked tree and green in an unlinked clean tree at the
   same commits: the layout (data/ and artifacts/ joined onto the live stores) causes it, not a commit"*.
2. The failing thing's own docstring. `run_pytest`'s docstring says nothing of a selection's size: silence, so
   the claim survives (R4 (b)). `run_full_assurance`'s docstring: *"a standalone run reads the ledger for
   ``run_on``"* and *""not graded" with zero mechanical receipts reads as "nothing ran""*. The test relies on the
   second sentence; the code grades `night + receipts`, the run's own section receipts included.
3. Provenance and scope. `git log -S` names 52cb439c (F201 / CL-114, session A14, 2026-11-19) as the commit that
   moved `item3.shadow_proposals` and `item11.size_by_evidence` from a CAPABILITY receipt to a CORRECT one. Both
   read `<root>/data/`. Item 10 was moved the same way on 2026-10-03 (I07) but reads the run's HEALTH root, which
   is why it never did this.
4. Consumers. Claim 1: every caller of `run_pytest` (the close's first run, its re-runs by node id,
   `red_cause_probe.py`, `assignment_health.py`). Claim 2: every close whose selection holds the file.
5. The store that records what happened: as 1.
6. The ledger: no row for either. The vault was searched whole for "WinError 206" and for the test's name: no hit.
   Ledger line 97009 (*"WinError 206 killed the first two review runs before any model ran. The runner now uses
   stdin."*) is the blind-read runner's own case, fixed there for a prompt, not for a pytest selection.
7. External research: below.

Both claims hold. Neither routed away.

## Measured (own stores and this machine, 2026-11-20)

| What | Figure | Basis |
|---|---|---|
| `tests/test_*.py` files in the tree at 20e09eec | 1028 | derived from data: `ls tests/test_*.py` |
| those paths joined by spaces | 35,206 characters | derived from data: the same listing |
| longest command line this machine launches | 32,768 characters by `list2cmdline`, found by bisection (an argument of 32,693 launches, 32,694 raises WinError 206) | measured here; agrees with Microsoft's 32,767 including the terminating null, to the character or one off depending on what is counted |
| the plant on the code before the fix | a 108,000-character selection: `FileNotFoundError [WinError 206]` | measured here |
| `pytest @sel.txt` on pytest 9.0.3 | 1 passed | measured here |
| the assurance over `root="."` in this unlinked worktree | CORRECT "not graded", 0 mechanical receipts | measured here |
| the same over an EMPTY root | "not graded", limitations none; the file's 12 tests take 26 s, where one run over the real root took over 2 minutes | measured here |
| the same over a root holding an empty `data/loop_state/bg_proposals.jsonl` | CORRECT "fine", one GREEN `item3.shadow_proposals` receipt, 0 mechanical receipts | measured here: the linked tree's reading, reproduced |
| `tests/test_health_receipt_findings.py` | 12 collected, 12 passed before; 12 collected, 12 passed after; 26 s after | measured here |

## Differential

Claim 1:
- **G1: the selection is passed as arguments, and the platform bounds a command line.** For it: the traceback is
  in `CreateProcess`, before pytest starts; the measured limit; the plant.
- **G2: one over-long PATH (MAX_PATH), not the whole line.** WinError 206 is the same error for both. Against it:
  the close's tree is `%TEMP%\handoff_head_v6iqk9iy\wt`, and its paths are short; a 14-character node id repeated
  to 108,000 characters raises the same error. Separated by the plant.
- **G3: F161's selection is wrong (too wide).** Not what failed: a wide selection is the selector's honest answer
  for a change that most tests reach, and a close must be able to run it. Whether F161's selection could be
  narrower is the selector's question (F139), and it does not explain a launch that dies.

Claim 2:
- **H1: the test hands the run the current directory as its estate.** For it: the three measured runs above.
- **H2: 52cb439c is wrong to grade those two sections under CORRECT.** Against it: R-4 (2026-10-03) rules that a
  section which can go RED reports under a checker that may; F201 finished that ruling at two sites. The product
  is doing what was ruled.
- **H3: the close's linked tree should not join `data/`.** Against it: the join is how a close reads live state
  for the tests that are about live state (the live lane). Unjoining is a change to ARCH-06 §28.F's layout.

What separates them: the plant (G1 from G2), the empty-root and planted-root runs (H1), and the R-4 ruling (H2).

## Gap (R3)

**Missing (1):** any way for a launcher to hand pytest a selection that does not grow the command line. **Today,
without it:** a selection over about 32,700 characters cannot be launched at all, the close dies three runs of
three, and the same is true of the builder's own runs in `tools/suite_time.py`.

**Missing (2):** an estate of its own for a test that plants "nothing ran". **Today, without it:** the test reads
whatever `data/` the working directory holds, so its verdict is the tree's, not the commits'.

**What the mechanism does that the check does not require.** The check is "F161's close runs" and "one test goes
green in a linked tree". Beyond it: (a) every launcher that passes a selection goes through one helper (the
close, `tools/suite_time.py`'s three runs, `tools/known_failures.py`, `scripts/run_build_replay.py`), though only
the close has died so far; (b) a census names any new pytest command line that splats a selection, with the
bounded ones declared and their reasons; (c) the helper refuses an entry pytest would read as an option, a second
file or an empty argument; (d) all five runs in the health file own their estate, though one was red; (e) the
five runs take seconds, not minutes.

## Classification

Governance tooling and a test's fixture. No money, venue order, universe, compliance, amendment, append-only
rewrite or external send. `WINDOWS_COMMAND_LINE_LIMIT = 32767` is in no decision path: the helper always passes
by file, whatever the size, and the constant is read only by the tests that build an over-long plant. No ruling.

## Pre-mortem: "this failed in a month: why?"

1. A pool worker could not read the file. Guarded: the file is in the run's own temporary folder, which lives
   until `subprocess.run` returns; `test_a_long_selection_runs_under_the_pool_too` runs it with two workers.
2. A node id with a space or a bracket was split or mangled. Guarded: one entry per line, written as bytes;
   `test_a_node_id_with_a_space_in_it_survives_the_file`.
3. A selection entry was read as an option (`-k foo` in the file is an option, by pytest's own design).
   Guarded: `selection_args` refuses an entry starting with `-` or `@`, an empty one, and one with a line break.
4. A reader of the launch line (a test's stand-in, a log reader) lost the selection. One did:
   `tests/test_cl554_suite_time.py::test_the_test_that_only_runs_serially_is_deselected_and_run_after` read the
   node id off the line. It now reads the file through `pytest_launch.selection_of` and asserts the WHOLE
   selection of both runs, which is more than it asserted before.
5. A launch built in pieces escapes the census. True, and stated in the module: the census reads a list literal
   holding the word `pytest`.
6. pytest drops or changes `@file`. It is pytest's documented interface since 8.2; the environment is pinned
   (`adaptive_apex/governance/environment.py`), and the plant fails loudly if it goes.
7. The health file's tests now prove less, having left the real repository. Checked: none of the five asserts
   anything about the repository's code; they assert words, counts and the page from planted receipts. The tests
   that are ABOUT the real root (`tests/test_health_full_assurance.py`, "Against the real repo root the run
   raises real findings") are not touched.

## Research (graded)

Read by a research leg this session; quotes are from the pages as fetched. No grade A source exists for this
question.

| Grade | Source | What it says here |
|---|---|---|
| B | Microsoft Learn, CreateProcessW, `lpCommandLine` (the vendor documenting its own API; Microsoft sells Windows) | *"The maximum length of this string is 32,767 characters, including the Unicode terminating null character."* The limit our measurement meets |
| B | Raymond Chen, The Old New Thing, 2003-12-10, "What is the command line length limit?" (a Microsoft employee on Microsoft's blog) | *"Okay, but what if you want to pass more than 32767 characters of information to a process?"* ... *"You'll have to find something other than the command line."* Fetched in fragments only |
| B | Microsoft KB 830473, "Command prompt line string limitation" (the vendor, which sells Windows) | first workaround: *"Modify programs that require long command lines so that they use a file that contains the parameter information, and then include the name of the file in the command line."* Its 8191 figure is cmd.exe's and does not apply: we launch by CreateProcess, with no shell |
| B | pytest docs, "Read arguments from file"; changelog 8.2.0 (2024-04-27), #11871 (the project documenting its own tool; nothing sold) | *"Added support for reading command line arguments from a file using the prefix character `@`"* and *"The file must have one argument per line."* The interface used |
| B | Python docs, argparse `fromfile_prefix_chars` (the project documenting its own library; nothing sold) | *"Each line is treated as a single argument, so an empty line is read as an empty string"*; from 3.12 the file is read in the filesystem encoding, UTF-8 on Windows. Shaped the helper: bytes, UTF-8, no empty entry |
| B | pytest PR #12085 review (maintainers' thread; B for the observed behaviour, C for the opinions; nothing sold) | *"`-k foo` in the file is treated as a `-k`-argument."* A line is parsed as an option. Shaped the refusal of an entry starting with `-` |
| B | xargs(1), GNU findutils (GNU documenting its own tool; nothing sold): **argues the other way** | the classical answer is to SPLIT: *"executes the command ... one or more times"*, each fitted under the limit. Considered and not built, below |
| C | pytest issue #11871, maintainers' thread: **argues the other way** | one maintainer recommended *"using a collect_ignore hook"* instead of a file. Not built: it needs a conftest edit per run and collects everything first |

Searched and not found: a known defect of `@file` with pytest-xdist, rootdir discovery or node ids with spaces
(three web searches, not a search of the tracker itself). Our own runs cover xdist and a spaced node id.

## Reconciliation

- **Code:** six launchers pass a selection as arguments; the assurance grades its own section receipts with the
  night's; two sections read `<root>/data/` and report under CORRECT since 52cb439c.
- **Vault/record:** R-F91-3 rules that a run which verifies nothing fails, and a close that dies gives no verdict
  at all, which no ruling covers. R-4 rules a RED-capable section reports under a checker that may. §28.F joins
  the close's tree onto the live stores by design.
- **Research:** the vendor's own advice for an over-long command line is a file; pytest ships that interface.
- **Why they disagree:** an unbuilt intent on both counts. The close was written when a selection was a handful
  of files; the health test was written (2026-09-17) when no section read the estate root under a graded
  checker. Nothing ruled is re-opened: the product's reading of a linked tree is the ruled one.

## Simulation leg

No figure, threshold or policy moves, so no `scripts/mc_*.py` is owed. The plants stand in its place: RED on the
code before the fix (WinError 206 at 108,000 characters), GREEN after; the planted estate reads "fine" and the
own estate reads "not graded" from inside it. Scenarios the research covers and the tests run: an option-shaped
entry, an empty entry, a spaced node id, the pool.

## Break-test (seven items)

- Reused holdout, hindsight labels, small N per cell, uncounted trials, cost differences: none apply; nothing is
  estimated or judged.
- **A settled ruling it re-opens:** none. R-4 and §28.F stand as they are. CL-648's rule that a node-id run
  stays serial reads the selection list, not the launch line, and is unchanged.
- **An existing module it duplicates:** `tools/capability_inventory.py --check argfile` found none, and a grep of
  `adaptive_apex/governance` and `tools` for `fromfile`, `argfile` and `WinError 206` found only the blind-read
  runner, which passes a PROMPT on stdin. `test_deadline.PLUGIN_ARGS` holds constant options, not a selection.
- **The split alternative (xargs).** Dropped: several runs give several summary lines and several verdicts, the
  pool is rebuilt per chunk, and the SERIAL_ONLY tail and the lane report are per run. One run, one verdict.

## Limits

- The census does not see a command line assembled in pieces.
- Five other test files still run the assurance over `root="."` on purpose (they are about the real repository).
  If one of them asserts a word that a live record can move, it will red in a linked tree as this one did. None
  was red in the closes read here.
- F161's close has not been re-run by this session; the close queue runs it.

**Agreement:** the three legs agree. The code launched by arguments and the platform bounds them (measured to the
character); the vendor's own advice and pytest's own interface are the file; the record held no ruling either
way. They disagree on one point only, and it is settled against a change: the product grading a linked tree's
live records under CORRECT is the ruled behaviour (R-4), so the fix is the test's estate and not the sections.
