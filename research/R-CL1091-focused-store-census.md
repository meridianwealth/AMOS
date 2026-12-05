# R-CL1091 — the builder's focused set selects no estate-wide store-write census (F140, session A12, 2026-12-05)

Row: CL-1091 (vault `05-build/open-items.md`, logged by A9 under F257, measured 2026-12-05). Base 667fad23
(wt-A12 synced 2026-12-05 ~12:45Z).

**Four-step: step 2 of 4**

**Why this note has four steps.** The row is engineering. But the fix adds a test to the builder's focused set,
and Hussain RULED that set's shape (FIX_DRILL.md dated addition 2026-11-16, ledger 24e394f9: the one-liner plus
the loop census, with scanners off). The precedent of F234 / CL-837 (FIX_DRILL.md dated addition 2026-11-20)
reads "The ruled set of 2026-11-13 is unchanged: no test is added to it", which treats adding a test as ruled
ground. So the reading is self-resolved as **R-CL1091-1** and built PROVISIONAL (ledger 0766b79b's route), not
taken as settled. **Disclosed:** the selector change and its plant were drafted on this tree, and the plant was
run, BEFORE that was recognised (a focused run turned up `tests/test_cl706_focused_verb.py`, which pins the ruled
shape). Nothing of the build is committed before the pre-registration and the results below. The gate (step 4)
does not reuse the plant: it tests every file the census walks, not one path.

## 1. Route (R4)

**The claim, with its file and quote.** `tools/suite_time.py` `focused` builds the builder's set from three
sources only: `TS.direct(...)` (import edges), the changed test files, and `LOOP_CENSUS` "when a changed path is
in a standing loop's reach" (its docstring). The append census `tests/test_f200_append_census.py` reads every
`.py` under `append_census.ROOTS = ("adaptive_apex", "scripts", "tools")` in
`test_the_estate_has_no_bare_store_append`. None of the three sources selects it for a file it scans but does not
import.

1. *Our own cached data.* Reproduced on 667fad23: `py -3.14 tools/suite_time.py focused --paths
   scripts/run_health_checker.py` lists 39 test files and none of test_f200, test_f98, test_cl544 or test_cl731,
   which matches A9's measurement.
2. *The failing thing's own docstring.* `focused` says "the loop census (`LOOP_CENSUS`) when a changed path is in
   a standing loop's reach". It promises nothing for an estate-wide census.
3. *Provenance and its scope.* The 2026-11-16 ruling's scope is loop reach. It is silent on estate-wide censuses.
   That silence is the gap, not an explanation of it (clause (b)).
4. *Who consumes the value.* The builder, before landing. The full suite runs only at the nightly promotion and
   in queued closes, so the red lands on a PEER's close: F06 came back NOT_CLOSED on 867cf91e's red, per the row.
5. *The store of what happened.* Git records two slips of exactly this shape:
   - 867cf91e (A9): `scripts/run_health_checker.py` gained `_bfh = open(_blog, "a", ...)`. Repaired at 69502641.
   - 245af6d6 (A1): `adaptive_apex/health/ruled_behaviour.py` gained a detached log. Repaired at 55858062, whose
     message says "a test my focused set did not select".

   Both build commits report a green focused set.
6. *The ledger.* No disposition of CL-1091 exists (the row is OPEN, Status `—`).

The claim survives the routing: step 5 answers it with two recorded slips.

## 2. Step 1: each option broken alone on our stores

Measured on 667fad23, 2026-12-05. The store is this repository's git history, and the selector is run as shipped.

- **O0, keep it as it is: the post-submit gate catches it.** Broken on the record. In both slips it did catch the
  red, but on a PEER's queued close (F06 NOT_CLOSED) and with an S1 repair commit each (69502641, 55858062).
  Detection was not lost, only delayed, and someone else paid for the delay.
- **O1, a census trigger: add each estate-wide census whose OWN file walk reads a changed path.** For
  test_f200 the walk is `append_census.files`: 1,239 files, all `.py` under the three ROOTS except
  `scripts/mc_*.py` and `__pycache__`. Attack: does it catch both slips? Measured, it selects test_f200 for both.
  For 867cf91e it was selected by 3 of the 4 changed paths, and for 245af6d6 by 6 of the 9. Attack on its cost:
  test_f200 alone takes ~51 s (`pytest tests/test_f200_append_census.py`, 11 tests). It would join nearly every
  code build's set, because nearly every code path is walked. Attack on its blind spot: a deleted path is not
  walked, but a deletion cannot add a bare append. A NEW file is walked as soon as it is on disk, and the builder
  runs `focused` on its working tree.
- **O2, put the nightly health checker into "a standing loop's reach".** Broken: the loop censuses read the same
  list (`store_write_census.loop_scripts`, from `scripts/daemon_manager.py` LOOPS: 15 loops, without
  `run_health_checker.py`; `tests/test_f98_store_writes.py:37`, `tests/test_cl731_loop_reach.py:52`). Selecting
  them for the nightly would run three tests that cannot see it. On the record they passed alongside the repair
  (69502641's message: test_f200, test_f98, test_cl544, test_cl731, 65 collected, 65 passed). And test_f200, the
  red that actually landed, is not among them, so O2 catches 0 of the 2 slips. Making the nightly a loop under
  the F98 census widens a check, which R3 bars in the same act as a build.
- **O3, turn `--scanners` on by default.** It catches test_f200 for `scripts/run_health_checker.py` (measured: 79
  test files with scanners, against 39 without). Broken: it reverses "Folder scanners (`--scanners`) stay OFF by
  default, as ruled" (24e394f9), a settled ruling. It also roughly doubles the set for this one path.

## 3. Gap (R3)

**Missing:** a rule that selects a census by what the census READS. `focused` selects by import edge or by loop
reach, and an estate-wide census reaches files by neither. **What the system does today in its absence:** a bare
store append outside the loops lands with a green focused set, and HEAD goes red. The next peer close or the
nightly promotion pays for it.

## 4. Classification

Nothing in the delegation interval: no money, venue order, universe, compliance, §51 or §46.3 amendment,
append-only rewrite, external send, or new number in a decision path. It is developer tooling. It does touch a
RULED procedure (the focused set), hence R-CL1091-1 PROVISIONAL.

## 5. Pre-mortem: this fix failed in a month, why?

- A NEW estate-wide census was added and nobody registered it, so the same slip happened through a different
  census.
- A walker became slow or heavy, so `focused` slowed down for every code change.
- The added ~51 s pushed builders back to the bare one-liner, so the set ran less, not more.

## 6. Step 2: sources, fetched and quoted from full text

A research leg (research-leg agent, 2026-12-05) read the three PRIMARY rows in full. The two abstract-only rows are marked NOT USED. Ekstazi is already cited A in research/R-CL706-per-commit-baseline.md, but no earlier note covers tests that read files as data.

| Grade | Source | Finding | Scope |
|---|---|---|---|
| A | Gligoric, Eloussi, Marinov, "Practical Regression Test Selection with Dynamic File Dependencies", ISSTA 2015, 211-222. https://users.ece.utexas.edu/~gligoric/papers/GligoricETAL15Ekstazi.pdf (PRIMARY, full text) | "when tests depend not only on the code under test but also on external files [17, 43], collecting only the classes is not safe, and hence Ekstazi uses files as dependencies." Also: "Ekstazi tracks even files that were attempted to be accessed but did not exist; if those files are added later, the behavior can change." | Java/JUnit only, with dependencies recorded at run time. The authors argue safety and do not prove it ("We leave it as a future work to formally prove that Ekstazi is safe"). |
| A | Celik, Vasic, Milicevic, Gligoric, "Regression Test Selection Across JVM Boundaries", ESEC/FSE 2017, 809-820, doi 10.1145/3106237.3106297. https://par.nsf.gov/servlets/purl/10055460 (PRIMARY, full text) | "several tests in IO (e.g., DirectoryFileComparatorTest) traverse all files from the root of the project; whenever any of these files change RTSLinux selects tests for the execution, while Ekstazi misses to select these tests." This is our case exactly: a test that walks the whole repository and is missed by a selector that follows only code edges. | Mostly Java, 21 projects and 420 revisions. It counts dependencies missed, not failures missed. Single study from the same research group. |
| A (argues the other way) | Elbaum, Rothermel, Penix, "Techniques for Improving Regression Testing in Continuous Integration Development Environments", FSE 2014, 235-245. https://cs.uwaterloo.ca/~m2nagapp/courses/CS846/1171/papers/elbaum_fse14.pdf (PRIMARY, full text) | "Since delayed test suites are eventually executed during post-submit testing, delayed faults are still detected later; thus, this process offers potential cost-benefit tradeoffs that can be beneficial when pre-submit testing is acting as a bottleneck." Deferring 20-30% of failing suites to post-submit is acceptable when pre-submit is a bottleneck. | Selection by history, not dependency, on one company's data ("only a small section of one industrial setting"). Delayed-detection costs were "not considered". Here those costs are the ones the row records: a peer's NOT_CLOSED and an S1 repair. |
| A, NOT USED (abstract only) | Shi, Hadzi-Tanovic, Zhang, Marinov, Legunsen, "Reflection-Aware Static Regression Test Selection", OOPSLA 2019. https://2019.splashcon.org/details/splash-2019-oopsla/68/Reflection-Aware-Static-Regression-Test-Selection | Abstract: static RTS "can be unsafe". | Reflection, not file reads. NOT USED. |
| ungraded, NOT USED (abstract only) | Memon et al., "Taming Google-Scale Continuous Testing", ICSE-SEIP 2017. https://research.google/pubs/taming-google-scale-continuous-testing/ | Not read in full. | Silent on file-reading tests. NOT USED. |

**Decided on A:** a selector that follows only code edges is unsafe for a test that reads files. The safe rule is to select the test when a file it reads has changed (Ekstazi, Celik). That rule is O1, worked out from the census's own walk instead of watched at run time. **Both papers also track files that do not yet exist.** O1's walk reads the working tree on disk, so an ADDED file is walked as soon as it exists. **The opposing source** is about cost, not safety. Its trade-off assumes delayed detection is cheap. Here delayed detection lands on a peer's close (O0, broken above).
