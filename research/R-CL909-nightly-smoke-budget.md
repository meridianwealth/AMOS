# R-CL909 — the nightly smoke test outran its budget: one check started a git process per blob (F118, session A7, 2026-11-20)

The row: CL-909 (F118), logged by A10. Its claim: `NIGHTLY_BUDGET_S = 1105` in
`tests/test_health_nightly_smoke.py` "was derived as 3x a solo run of 368 s (2026-11-16). On 2026-11-20
the same test took 893.77 s alone, so the budget is 1.24x a solo run, not 3x", and "nothing states why a
solo run went from 368 s to 894 s in four days". Two faults found on the way were logged through the door:
CL-931 (F251, the copy's uncopied artifact records) and CL-932 (F118, the budget's single-measurement base).

## Route (R4)

The defect claim: the nightly that the smoke test runs became slow enough to outrun its budget, and the
budget's own basis no longer holds.

1. **Our own cached data.** The live durations store, `data/governance/test_durations.jsonl` (written by
   `tools/suite_time.py`), holds 475 rows for this test since 2026-11-04. It answered half the question
   (see Measurement): the 368 s base was the day's fastest row, not a typical run.
2. **The failing thing's own docstring.** The test file says: "one nightly (~50 s measured 2026-10-03)"
   and "this test measured 368 s solo on 2026-11-16 (other sessions' work running)". The first figure is
   stale by an order of magnitude, and nothing in the file says what the nightly spends its time on.
3. **The provenance and its scope.** Addendum 984 (CL-423): "each declared budget becomes THREE times its
   measured solo runtime", with its own LEFTOVERS: "the factor three is a ceiling read from two loaded
   measurements — `LIMIT — the first TIMEOUT under a three-times budget re-opens this`". The rule governs
   `release_gates.GATE_BUDGETS_S`. CL-597 (addendum 1255) carried it to this test by analogy. Clause (c)
   applies: the rule says how a budget is derived and places no bound on whether the one measurement it
   multiplied was representative.
4. **Who consumes it.** The close (`adaptive_apex/governance/handoff_check.py`), the release gate and the
   nightly promotion all run this test. F120's close -214 run 2 read
   `subprocess.TimeoutExpired: Command '[...python.exe', '...\scripts\run_health_checker.py', '--run-on',
   '2026-10-03',...` and its localisation labelled it ENV: "red in the close's linked tree and green in an
   unlinked clean tree at the same commits: the layout (data/ and artifacts/ joined onto the live stores)
   causes it, not a commit". The excuse was refused "CL-909 NO_HOLDER".
5. **The store that records what happened.** The nightly writes no per-step timing; its stdout prints nine
   lines. So the steps returned nothing on WHERE the time goes. By clause (b) that is the claim surviving,
   not answered, and it was measured (step 10 below).

The step that answered: 1 for the base, and the own measurement for the cause.

## Differential

1. **The nightly's code got slower** (a check added or grown). Evidence for it: the stage timing and the
   profile (Measurement) put 551 of 1,092 s in ONE check.
2. **The linked layout reads the live stores** (the close's ENV label). The close's tree joins `data/`
   onto the live stores (8.3 GB against 32 MB tracked in this worktree), so the copy and every store read
   are larger. Evidence: the localisation's two probes. It is real, but it cannot explain A10's 893.77 s,
   which was measured in a worktree (unlinked).
3. **Load alone.** The durations store shows the same test at 455-907 s on 2026-11-04, before any of the
   suspect commits, so load moves it by 2x. It explains the spread, not a level.
4. **The base was never typical.** The 368 s row is 2026-11-16's single fastest (that day: 368 / 531 / 771 s).

What separated them: the profile. Option 1 is the cause. Option 3 is the amplifier: a process start
costs more the busier the machine is, and option 1 is a process start per blob. Option 4 is CL-932's.
Option 2 is measured below rather than assumed.

## Gap (R3)

What is missing: `HC.arch.artifact_records` (`adaptive_apex/health/artifact_records.py`) read every blob
through its own `git show` process. On this tree's history that is two processes for each of 2,406
committed changes. In an estate copy it adds one for each of the 2,524 records the copy never took, which
is CL-931.

What the system does today in its absence: the nightly spends about half its time starting git, and its
run time follows the machine's load. The 02:30 task pays it too, and so does every close that selects
the smoke test.

What the mechanism does that the check does not require:
- one `git cat-file --batch` process per pass, which answers one request at a time, so no more than one
  blob is held at once, as before;
- a reader whose git has gone RAISES. The per-blob read turned every failure into None, which the callers
  read as an EMPTY record, and an empty old record makes any new record an APPEND, a silent green;
- a missing or ambiguous object, or a non-blob, still reads None, as before.

## Classification

Health-checker code; no money, venue, universe or compliance path; no append-only rewrite; no external
send. No number moves in a decision path. The budget (`NIGHTLY_BUDGET_S`) is not changed by this build:
whether it stands is decided from the measurement below, under addendum 984's rule as ruled, and any new
figure goes through the four steps first. Inside the delegation interval.

## Pre-mortem

Assume this failed in a month. Why?
- **The batch process hangs on a path git cannot parse** (a newline in a path). Git's `--batch` takes
  one request per line; a path with a newline would be split. Git paths under the artifacts folder come
  from `git log --name-status`, which quotes such names, and the old reader had the same exposure through
  `git show`. Not seen: no tracked path under the folder holds a newline (`git ls-files artifacts`).
- **A large record overflows a pipe.** The reader writes one request and reads its whole answer before
  the next, so the pipes never fill both ways. A 3 MB record is in the tests.
- **The nightly is still too slow under load.** Other time remains: import-closure 175 s,
  spec requirements 101 s, the capability light pass about 110 s (profile below). They are LEFTOVERS, not
  this build.
- **The budget is then re-derived from this one run, and CL-932 repeats.** That is why the budget is not
  re-set here from a single run.

## Research (graded)

Read by a research-leg agent on 2026-11-20. Full text where marked. Its quotes were extracted by the fetch
tool, about 125 characters each; each one used below was carried as the agent returned it.

| Grade | Source | Finding | Bearing |
|---|---|---|---|
| A | Luo, Hariri, Eloussi, Marinov, "An Empirical Analysis of Flaky Tests", FSE 2014 (full text) | 201 fix commits in 51 Apache projects; Async Wait is the largest category (74 of 161 categorised); of 20 sleep fixes, 60% only lengthened the sleep: "running tests on different machines may make the sleep calls time out and trigger the flaky failures again." | a wait raised to pass a run returns; Java unit tests, seconds-long waits |
| A | Eck, Palomba, Castelluccio, Bacchelli, "Understanding Flaky Tests: The Developer's Perspective", ESEC/FSE 2019 (full text) | 200 Mozilla flaky tests; test-case timeouts 8%, fixed by raising the limit in 85%; the cause named: "the size of a single test grew over time without adjusting the max runtime value." | names our shape (growth, unadjusted budget); no sizing method |
| B | Berndt, Baltes, Bach, "Taming Timeout Flakiness: An Empirical Study of SAP HANA", ICSE-SEIP 2024 (full text; SAP sells the database under test) | about 11 million runs of about 800 Python system tests; timeouts were 70% of flaky failures; a budget from the mean and variance of past runs cut timeout flakes by 80% while LOWERING the median timeout by 25%; "the execution time distribution of a test might change over time" | the closest case; sizes from a distribution, never from one run (CL-932's point) |
| B | Daly et al., "The Use of Change Point Detection to Identify Software Performance Regressions in a CI System", ICPE 2020 (full text; MongoDB Inc. sells a database) | a static per-test performance threshold "would either miss real changes that were less than the threshold" | AGAINST using the budget to detect slowing: a generous budget hides a regression, a tight one flakes |
| C | Fowler, "Eradicating Non-Determinism in Tests", 2011 (practitioner opinion; Thoughtworks sells consulting) | a hang guard "you can set that timeout to be pretty high, which minimizes the chances of that biting you." | AGAINST a tight budget; no data |
| C | pytest-timeout README (volunteer tool) | "not designed for precise timings or performance regressions" | the hang-guard / performance split, as design intent only |

Decided on A, shaped by B: the budget is a hang guard, so raising it to pass a run is the pattern Luo and
Eck record as returning. The run time itself had to come down where it was spent, and Berndt's finding is
that a budget sized from one run is the weak link (CL-932). Nothing graded A or B tests "3x one solo
run"; addendum 984's factor is a ruling and stands as ruled.

## Reconciliation

- **Code** (what runs): the check started a process per blob; the test's budget is 1105 s.
- **Vault** (what was ruled): addendum 984's 3x rule for gate budgets, carried to this test by CL-597, and
  CL-909's row ("Nothing re-derives the budget when the nightly's own run time moves").
- **Research**: budgets from distributions, not single runs; raising a budget to pass returns.

Where they disagree, and why: the vault's base figure (368 s) is a stale document of a load-sensitive
test, taken at its fast end (an assumption the durations store overturns), and the test file's own
docstring (~50 s) is stale by an order of magnitude. Neither is a code defect; CL-932 carries the first.

## Measurement (on our stores)

All measured 2026-11-20 by session A7. Scratch scripts were run from `C:/t/a7cl909` and are not committed;
each figure names the tree it was read on.

**The base** (live `data/governance/test_durations.jsonl`, read-only, whole-test seconds per row): fastest /
median / slowest per day: 11-04 455/862/907; 11-10 365/847/885; 11-13 374/615/901; 11-14 440/456/529;
11-15 443/513/720; 11-16 368/531/771; 11-17 361/567/827; 11-19 583/986/1208; 11-20 648/951/1337.

**Where the nightly spends its time** (wt-A7 at 5363ecf1, unlinked: `make_estate_copy` + `private_clone`,
then `scripts/run_health_checker.py --run-on 2026-10-03 --seed 7`, stdout stamped):
copy 13.1 s, clone 13.7 s, nightly 782.7 s, rc 0. 634.5 s of it passed between the line "backfilled 2
baselines" and "PROMOTION ATTEMPT", which is the monitor bank and steps 6b to 6zi.

**The profile** (same, under cProfile, 1,092.5 s): `artifact_records_receipt` 551.4 s cumulative, of which
`_blob` 540.6 s over 4,973 calls, `committed_changes` 265.7 s, `working_changes` 285.7 s;
`_winapi.CreateProcess` 5,072 calls. Next: `full_assurance.run_full_assurance` 177.0 s,
`import_closure.closure` 175.1 s (20 calls), `spec_requirements.requirements_report` 100.8 s.

**The fix, on the real history** (wt-A7, the module at HEAD against the working tree's, one process each):
committed changes 2,406 in 199.5 s (per blob) against 2.6 s (one batch); every Change equal (where, day,
path, verdict, detail, census); working changes 0 and 0. Verdicts: APPEND 25, REWRITE 31, DELETED 2,350
(the 2,350 deletions are fb81af0c "base" and its repair dd25f057, 2026-10-22, CL-358's recorded history).

**The nightly with the fix** (wt-A7 at 7da0dda9 plus the fix, unlinked): copy 16.3 s, clone 15.3 s,
nightly 351 s, rc 0; the silent stretch went from 634.5 s to 218.5 s.

**The linked layout, before and after** (a copy of the LIVE tree, as a close's linked tree copies it;
the live tree at 04187c83, copied at 13:36Z, before the build landed at 13:41Z): without the fix, copy
60.9 s (28,169 files, 2,636 MB), clone 12.4 s, nightly **1,135.0 s**, which is over the 1,105 s budget on
its own, as F120's close read it. With the fixed module laid over the copy, copy 76.9 s, clone 15.2 s,
nightly **605.6 s**, rc 0. So the close's ENV label was right about the layout (606 s against 351 s
unlinked) and the per-blob reader was the larger part (1,135 s to 606 s in the same layout).
1,105 s is 1.8x the fixed nightly there, so it does not hold addendum 984's 3x in the close's layout; that
is CL-932's to settle through the four steps, not this build's.

**Plant and twin** (`tests/test_cl909_artifact_blob_reads.py`): on HEAD the process-count plant read
"14 git processes for 8 changes and 41 for 26: the question starts a process per record" (RED); the
equal-verdict twin, the large-record test and the dying-reader test pass on both. With the fix, the
four tests and `tests/test_artifact_records.py` read 27 collected, 27 passed.

## Simulation and break-test

No figure, threshold or policy moves, so no MC gate is owed: the change replaces a reader and the twin
proves equal verdicts on the estate's whole history (2,406 changes). The simulation leg is that replay.
Break-test, the seven items: no holdout or labels (none used); N is the full history, not a sample; no
uncounted trials (one design, one replay); no cost figure; no settled ruling re-opened (addendum 984
stands, the budget is not changed here); it duplicates nothing it could reuse — `commit_guard._tree_sources`
and `mc_cl167_live_stores.blob_texts` batch-read a known list in one `communicate`, which would hold every
blob of 2,406 changes in memory at once, so the reader here streams one at a time.

**Agreement:** the three legs agree that the budget is a hang guard and that the run time had to come down
where it was spent. They disagree on the base: the vault records 368 s as a solo run, and the durations
store shows it was that day's fastest, the stale-document case; CL-932 carries it.
