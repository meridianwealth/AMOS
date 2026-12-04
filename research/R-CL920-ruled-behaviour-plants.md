# R-CL920 — a ruling's enforcement is graded by citation, never by a plant (F246 / CL-920, with CL-925)

Session A13, worktree wt-A13, 2026-11-20. Claim taken at 31d02c64 for the note, the new module, its
driver, its tests and `checkers/architecture.py`.

## Route (R4)

**The claim, with its file and quote.** `adaptive_apex/health/checkers/architecture.py`,
`enforcement_gaps`, whole body of the decision: *"return sorted(r for r in binding_ruling_ids if r not in
corpus)"*, where `corpus` is the concatenated text of `tests/*.py`. A binding ruling is read as enforced
when its id is a substring of any test file.

1. Our own data: the register and the test files (measured below).
2. The failing thing's own docstring: *"Binding rulings with no citation in any test file are GAPS."* and
   the module's: *"every BINDING ruling in governance/ruling_register.py must be cited by at least one
   test file"*. The check declares that it reads a CITATION. It does not claim the test asserts anything.
3. Provenance and scope: the receipt `ARCH.gaps` says of itself *"scan=test-citations-only"* and
   *"refusal/pin enforcement not yet scanned"*. Clause (c): the declaration explains why no measurement of
   assertion exists; it places no bound on how many citing tests assert nothing about the ruling.
4. Consumer: `scripts/run_health_checker.py` `run_weekly_heavy`, one AMBER/GREEN receipt. Nothing else
   reads the 75.
5. The store: no record of any plant against an enforcement test exists (`artifacts/aimed_plants/` holds
   CL-812's two health-question families only).
6. The ledger: CL-92's fold and vault I51 name *"BEHAVIOUR contradicting a ruled section"* open; no ruling
   settles how it is to be read.

The claim survives every step. Step 7 (external research) is the graded table below.

**A second defect found on the way (CL-925, logged through the door the same hour).** The substring test
passes R-COV-1 on every mention of R-COV-10 to R-COV-18: no test file holds R-COV-1 as a whole id.

## Check what exists (S3)

`tools/capability_inventory.py --check` on `aimed_plant`, `mutation`, `enforcement`, `ruling_test`,
`pseudo_tested` (2026-11-20):

- `health/aimed_plants.py` + `scripts/run_aimed_plants.py` (CL-812): a plant aimed at a HEALTH QUESTION
  family, run through the real nightly on an estate copy beside an unplanted control, scored target
  flipped / others flipped / control alarms. The same shape (plant, healthy twin, a history record a lens
  reads) is what an enforcement test needs; its unit is a health question, not a test node.
- `health/ruled_figures.py` (CL-92, A8, 2026-11-20): the declared ruling-to-site binding for ruled FIGURES.
  Its docstring: *"It does not read BEHAVIOUR against a ruled section: that part of CL-92 is a plant
  question and stays open"*.
- `health/drill_real.py` (I14): the mutation drill for the data gate; one gate, hand-written mutants.
- `governance/release.py` `export`: one commit exported byte for byte to a folder; the sealed suite's copy.
- No module matches `ruling_test` or `pseudo_tested`: nothing links a ruling to the test NODES that cite
  it, and nothing breaks code under a citing test.

## Own measurement, part 1: where the citations sit (drill step 10)

Derived from data: this tree at 31d02c64, `governance/ruling_register.RULINGS` and `tests/*.py`, read by
`ast` (a scratch script; the same reading is `ruled_behaviour.links` once built).

| Count | What |
|---|---|
| 116 | rulings in the register; 109 binding (all IN_FORCE), 5 PENDING_TRIGGER, 2 SUPERSEDED |
| 34 | named by `enforcement_gaps` as cited by no test (A8's figure at 316b1b65, reproduced) |
| 75 | passed by it |
| 1 | of the 75 passed on a prefix collision only: R-COV-1 (CL-925). Whole-id match: 74 cited, 35 not |
| 40 | of the 74: the id appears in the CODE of at least one test function (a string, an assert message) |
| 23 | of the 74: best citation is a test function's DOCSTRING only |
| 4 | of the 74: best citation is a COMMENT inside a test function |
| 7 | of the 74: cited only at module level (a module docstring or comment): NO test node is linked at all |
| 238 | distinct test nodes cite at least one binding ruling |

Code side, the same reading over `adaptive_apex/`, `scripts/`, `tools/` (the register itself excluded):

| Count (of the 74) | Citing test node? | Citing code? |
|---|---|---|
| 46 | yes | a FUNCTION whose own lines cite the id (295 ruling-function pairs) |
| 16 | yes | module-level citation only (no function names itself the ruling's) |
| 5 | yes | no code cites the id |
| 6 | no | a function |
| 1 | no | module level only |

Hand-read of the 74 texts: nearly all constrain behaviour. Five are the ruled FIGURES `ruled_figures`
binds (R-EST-10, R-EST-11, R-REG-2, R-REG-3, R-COV-9); about eight are dispositions of the scenario
register (R-CER-1, R-CER-6, R-CER-7, R-REG-1, R-COV-13, R-COV-16, R-COV-18) whose "behaviour" is the state
of a register; two are about where code lives (R-PS-2, R-PS-3).

## Differential (drill step 4)

- **G1, the tests do not REACH the code.** A citing test never executes the function that carries the
  ruling (it cites the id in prose and tests something else). Evidence that would show it: gut the citing
  function and every citing test still passes.
- **G2, the tests reach the code and assert nothing the ruling requires.** The function runs under the
  test but no assertion depends on the ruled behaviour. Evidence: gutting kills the test (it crashes or a
  generic assert fails) while a behaviour-specific break survives.
- **G3, the LINK is missing, not the test.** The ruling is enforced by a test that does not cite it, or the
  citing code is not where the behaviour lives; the grader has no record of which node enforces which
  ruling at which site, so nothing can be planted. Evidence: the 28 of 74 with no citing function or no
  citing node.
- **G4, the grader is wrong on its own terms.** CL-925's prefix collision; module-level prose counted as a
  test citation.

G1 and G2 are separated by the pilot below (extreme mutation: the weakest possible break). G3 and G4 are
measured above and stand whatever the pilot shows.

## Research, graded (drill step 8; research leg, 2026-11-20)

Depth is stated per row. PDFs were unreadable to the leg and ACM refused it, so full text means the ar5iv
HTML; a source reached at abstract depth is NOT graded A whatever its venue (the 2026-11-19 lesson) and is
not leaned on. `research/R-CL896-copy-baseline.md` already carries the first two rows at full text.

| Grade | Source | Depth | Finding | Bearing |
|---|---|---|---|---|
| A | Niedermayr, Juergens & Wagner (2016), "Will my tests tell me if I break this code?", CSED@ICSE, arXiv:1611.07163 | full text | 14 Java projects; covered methods whose body can be removed with no test failing: *"The mean ratio was 11.41% for unit tests and 35.48% for system tests"*; a kill may be an exception: tests *"can reveal faults that cause an exception to be thrown"*; *"some methods considered pseudo-tested might actually result in equivalent mutants"* | the base rate of covered-but-unenforced; a kill by gutting is not proof of an assertion |
| A | Vera-Pérez, Danglot, Monperrus & Baudry (2019), "A comprehensive study of pseudo-tested methods", EMSE, arXiv:1807.05030 (replicates the row above) | full text | 21 Java projects: *"The PS_RATE varies from 1% to 46%"*, 9% overall (2,540 of 28,808); of 101 shown to developers, *"30 methods (30%) were considered worth of additional testing actions"*; killed mutants can be *"trivially detected with an exception, not by an assertion"* | a survivor needs a reader: 70% were not acted on. A kill does not prove the ruled behaviour is asserted |
| B | Petrović, Ivanković, Fraser & Just (2021), "Practical Mutation Testing at Scale", arXiv:2102.11378 (Google staff and two academics: they built and run the system they evaluate) | full text (first 76%) | *"at most a single mutant per line"*; *"Arid nodes are not considered for mutation"*; developers *"initially classified 85% of reported mutants as unproductive"*; equivalent mutants *"cannot generally be detected automatically"* | unfiltered statement-level mutants are mostly noise to the people who must read them |
| B | Petrović et al. (2021), "Does mutation testing improve testing practices?", ICSE, arXiv:2103.07189 (same interest) | full text | *"for 1043 (70%) of the bugs, mutation testing would have reported a fault-coupled mutant"* of 1,502; one company, not randomised | mutants couple to most real faults, not all (30% uncoupled) |
| E | Just, Jalali, Inozemtseva, Ernst, Holmes & Fraser (2014), FSE, doi 10.1145/2635868.2635929 | abstract | 357 real faults in 5 applications; *"statistically significant correlation between mutant detection and real fault detection"* | not leaned on until read |
| E — **argues the other way** | Papadakis, Shin, Yoo & Bae (2018), ICSE, doi 10.1145/3180155.3180183 | NOT REACHED (second-hand) | second-hand, no quote: the correlation of mutation score with real-fault detection is weak once suite size is controlled | a mutation SCORE per ruling would be a weak ranking signal; not used as a grade |
| E — **partly the other way** | Chekam, Papadakis, Le Traon & Harman (2017), ICSE | abstract | *"we present evidence that the Clean Program Assumption does not always hold"*; fault revelation rises only at high coverage levels | a partial kill ratio buys little |
| E | Schuler & Zeller (2013), STVR 23(5) | abstract | *"about 45% of all undetected mutants turned out to be equivalent"* (140 hand-classified mutants, about 15 minutes each) | a SURVIVED verdict must not read as "the test does not enforce" without a reader |
| C | rapitasystems.com pages on DO-178C and ISO 26262 (Rapita sells coverage and verification tools; SECONDARY, the standards' text not read) | full page | DO-178C: *"you must demonstrate the trace-ability of your test cases to requirements"*, plus structural coverage and robustness testing; ISO 26262-6 as reproduced: fault injection recommended, highly at ASIL D | context only: the standards pair a trace link with coverage and, at the top, injected faults |

No source measures tests linked to a requirement by ID CITATION, Python, a run restricted to the citing
tests, or a hand-declared fault per requirement against extreme mutation. Each is our own experiment (E).

**What the two A rows decide.** (1) Gutting a covered function and seeing no test fail is a real,
replicated class (1% to 46% of covered methods), so the pilot's SURVIVED count is expected to be non-zero
and is the finding. (2) A KILL by gutting is the weakest evidence: it shows the citing test DEPENDS on the
function, possibly by crashing, never that it asserts the ruled behaviour. The mechanism must therefore
report a kill as REACHED and never as ENFORCED, and must say whether the kill was an assertion or an
exception. (3) A survivor is a candidate, read by a person before it is called a hole.

## Own measurement, part 2: the pilot (drill step 10) — measured on this tree, commit 31d02c64

Derived from data: `governance/release.export` of 31d02c64 to a scratch folder (tracked files only, no
link to any live store); the 238 citing nodes run there untouched first (236 passed, 2 skipped, 0 failed:
the healthy twin). Then, for each of the 295 ruling-function pairs whose ruling has a passing citing node,
the function's body was replaced by `return None` (docstring kept) and ONLY that ruling's citing nodes were
run; the file was restored after each run. The pilot was a scratch script; the built driver
`scripts/run_ruled_behaviour.py` repeats it and records it. 3,582 s of test time over four copies.

| Count | What |
|---|---|
| 295 | plants run: 88 KILLED (at least one citing node failed), 207 SURVIVED (every citing node still passed) |
| 37 / 51 | of the 88 kills: at least one failure was an ASSERTION / every failure was an exception (TypeError or AttributeError on the `None`) |
| 46 | rulings planted |
| 25 | of them: some citing test fails BY ASSERTION when some citing function is gutted |
| 6 | of them: killed only by a crash (R-CER-1, R-CL-17, R-CL-19, R-EST-1, R-EST-9, R-TB-3) |
| 15 | of them: NO citing test fails whichever citing function is gutted (R-CL-12, R-CL-15, R-CL-22, R-CL-30, R-COV-14, R-ECON-1, R-ECON-2, R-EST-2, R-EST-5, R-EST-14, R-GIT-4, R-GOV-1, R-KILL-1, R-OM-4, R-VOC-4) |

So of the 75 rulings `ARCH.gaps` passes, **25 have even the weakest evidence that a citing test asserts
on the citing code**; 21 were planted and show none; 28 cannot be planted from citations at all (no
citing function, or no citing node); 1 is not cited (CL-925).

**Two survivors read by hand, and they are different objects (the Vera-Pérez finding, here):**

- R-ECON-1 (17 citing functions, 13 citing nodes, 0 kills). The citing nodes test the REGISTER and the
  citation lenses (`test_the_registered_text_is_byte_equal_to_what_was_ratified`, `test_cited_values...`);
  none exercises `capital_framework.econ_rule`. If the four-times-cost rule is enforced by a test, that
  test does not cite the ruling. This is G3: the link is missing, and the grader read prose as enforcement.
- R-EST-2 (2 functions, 2 nodes, 0 kills). `test_computed_at_is_required_and_has_no_default` asserts on the
  SIGNATURE, which gutting the body does not change. The test enforces the ruling; the plant was the wrong
  break. A survivor is a candidate, never a verdict.

**Where the pilot separates the differential.** G1 (no reach) is real for at least the R-ECON-1 class; G2
(reach without assertion) is the 6 crash-only rulings; G3 (no link) is the 28 plus the R-ECON-1 class; G4 is
CL-925. No single cause: the common root is that the estate keeps no RECORD of which node enforces which
ruling at which site with what break, so each night's "75 enforced" is re-derived from spelling.

## Gap (R3)

**Missing:** a record, per binding ruling, of a PLANT (a named break of the code that carries the ruling)
and of what the tests that cite the ruling did under it, beside a healthy twin; and a reader of that record.
**Today, in its absence:** `ARCH.gaps` reads a ruling as enforced when its id is spelled in a test file,
counts 75 so, and 50 of them have no evidence that any citing test would notice the ruled code vanishing.

**What the mechanism does that the check does not require.** The check is "a plant shows the citing test
fails". The mechanism (a) links by WHOLE id to test NODES and to code FUNCTIONS, so module prose and a
prefix are no longer enforcement (the fix for CL-925 is the same reading applied to `enforcement_gaps`); (b)
grades a kill by its kind, ASSERTED or CRASHED, and never calls either "enforced"; (c) carries DECLARED
plants (an exact text edit quoting the ruling's own words) for rulings where gutting is the wrong break or
no function cites the ruling, so the R-EST-2 class can be proven and the R-ECON-1 class can be linked; (d)
fingerprints the planted site and the citing test files, so a proof goes STALE when either changes, and
names a REGRESSION (a plant once killed that now survives): the decay the tracing sources describe; (e)
reports its own coverage nightly: unplanted, unreached, no-node and no-site rulings by id, never invisible.

## Classification (drill step 6)

Not a HALT class. A health lens born in SHADOW that reads test files, code and a record, and a driver that
breaks code only in an export of a commit: no money, venue, universe or compliance; no amendment; no
append-only rewrite; no external send. **No new number in a decision path:** the lens grades on states
(regressed, stale), not on a threshold; counts are reported and not graded. Self-resolved under Hussain's
2026-10-05 word on health-checker upgrades; carried to the sitting as provisional **R-CL920-1**:
"engineering declares plants, each quoting the ruling's own words; a kill is recorded as ASSERTED or
CRASHED and never as enforced; the question stays in shadow until the detector gate adopts it".

## Pre-mortem (drill step 7)

Assume this failed in a month:
1. The receipt lists 21 unreached rulings every night and nobody reads it. Mitigation: unreached is NOT the
   alarm (it is a hunt list with ids); the alarm is a REGRESSION or a STALE proof, which are rare and
   checkable. The residue is a register row with an owner, not a nightly amber.
2. A survivor is read as "this ruling is unenforced" and a correct test is rewritten. Mitigation: the
   state is named UNREACHED (by this plant), and the note carries R-EST-2 as the worked counter-example.
3. A crash kill is read as enforcement. Mitigation: (b); CRASHED is its own state and count.
4. The driver is never re-run, so every proof goes STALE. Mitigation: STALE is the alarm, and the driver
   re-runs only the rulings named to it (the whole pilot was one hour of test time).
5. A declared plant's `old` text no longer matches the site. Reported as PLANT_UNAPPLICABLE, never a pass.
6. It duplicates `aimed_plants`. Checked: that unit is a health question run through the nightly on an
   estate copy; this unit is a test node run by pytest in a commit export. The record-and-reader shape is
   shared; no code path is.

## Reconciliation (drill step 9)

- **Code:** `enforcement_gaps` is a substring test over test-file text; 74 whole-id citations, 67 of them in
  a test node, 46 with a citing function.
- **Vault:** I51 and the fold of CL-92 name behaviour against a ruled section OPEN; the row for CL-920 asks
  for the behaviour broken in a copy and the citing test seen to fail.
- **Research:** body removal survives in 1% to 46% of covered methods (two A rows); a kill may be only an
  exception; survivors need a reader; statement-level mutants are mostly unproductive unfiltered (B).

**Where they disagree, and why.** The vault's row assumes the citing test is the enforcing test; the pilot
shows that is false in both directions (R-ECON-1: cited, not enforcing; R-EST-2: enforcing, not killed by
the generic break). An unbuilt intent: the citation was meant as a pointer to the enforcement point and
nothing ever checked that it points at one. Statement-level mutation is NOT built: its survivors are
45% equivalent in the one sample read at abstract depth and 85% unproductive unfiltered at Google, and a
score is a weak signal (Papadakis, second-hand); at 46 rulings a reader per survivor is cheaper than a
filter nobody here has measured.

## Simulation leg (drill step 13) and pre-registration (2026-11-20, A13; before any mechanism code)

No figure, threshold or policy moves, so no `mc_` gate with an R24 literal is owed. What is owed is proof
that the mechanism tells the cases apart. Pre-registered here, before `ruled_behaviour.py` is written:

- **World:** a synthetic repository in a temporary folder (never the live tree): a small register of
  rulings, code functions citing them, test files citing them. The whole population, no sample, no seed.
- **Plants (each must be named by its own state and no other):**
  p1 a ruling whose citing test asserts on the citing function's result: gut, expect ASSERTED;
  p2 a ruling whose citing test only calls the function: gut, expect CRASHED;
  p3 a ruling whose citing test never reaches the citing function: gut, expect UNREACHED;
  p4 a ruling cited only in a test module's docstring: expect NO_NODE, no plant run;
  p5 a ruling whose id is only the prefix of another cited id: expect UNCITED (and `enforcement_gaps` names it);
  p6 a ruling enforced on a signature: the gut SURVIVES, a declared edit plant is ASSERTED;
  p7 a recorded ASSERTED proof whose site file then changes: STALE; whose plant is re-run and survives:
  REGRESSED; a declared plant whose `old` text is gone: PLANT_UNAPPLICABLE; a declared plant whose quote is
  not in the ruling's text: refused.
- **Twins (must be silent):** t1 the untouched copy: baseline green, no node fails; t2 a proof whose
  fingerprints still match reads as recorded; t3 a ruling no longer binding drops out of every count; t4 a
  test file that changes for a ruling it does not cite leaves that ruling's proof un-stale.
- **Pass, chosen a priori:** every plant in its own state, every twin silent, 7 of 7 and 4 of 4. Anything
  less is a FAIL and the lens is not wired.
- **The receipt, chosen a priori (states, not thresholds):** AMBER when any ruling is REGRESSED or STALE or
  a declared plant is PLANT_UNAPPLICABLE; GREEN otherwise, with the counts and ids of UNREACHED, CRASHED,
  UNPLANTED, NO_NODE, NO_SITE reported in the detail and not graded.
- **Scenario check against the research:** the exception-kill (Niedermayr; Vera-Pérez) is p2; the survivor
  that is not a defect (the 70% of Vera-Pérez) is p6; link decay (Rahimi & Cleland-Huang, in R-CL92) is p7.
  Equivalent mutants do not arise as a grade: a gutted body that changes nothing observable reads
  UNREACHED, which is reported and not graded.
- N per cell is 1 by construction: this proves the mechanism on these cases. The live measurement is the
  pilot above, re-run through the built driver and recorded.

**Agreement:** the code (a substring test), the vault (behaviour against a ruled section named open) and
the research with our pilot (body removal survives under covered code; 21 of 46 planted rulings show no
assertion kill) agree that a citation is not evidence of enforcement and that a recorded plant with a
healthy twin is. They DISAGREE on what a kill proves: the row for CL-920 reads a failing citing test as
proof, the two A sources and the pilot (51 of 88 kills were exceptions only; R-EST-2 enforced yet not
killed) say a kill shows reach and a survivor shows a candidate. Decided on the A rows: kills are graded
by kind and never called enforced, and survivors are reported for a reader and not graded.

## Build (2026-11-20, session A13; pre-registration 4b1e4cd8)

`adaptive_apex/health/ruled_behaviour.py` (new): `test_links` and `code_sites` (whole-id links to test nodes
and code functions), `gut`, `DECLARED` (two declared plants, each quoting its ruling), `refused`, `grade`
(ASSERTED / CRASHED / SURVIVED against the untouched baseline), `status` (one state per binding ruling, from
the record and the tree as it stands), `receipt_from`, `ruled_behaviour_receipt`. `scripts/run_ruled_behaviour.py`
(new): exports one commit, runs the untouched citing nodes, then each plant with only its ruling's nodes, puts
the file back after each, and appends one row per plant to `artifacts/ruled_behaviour/history.jsonl`.
Wired at step 6t-c of `scripts/run_health_checker.py`, registered in `detector_changes.CHANGES` (born in
SHADOW), named in `amos_health_checker_v10.yaml`'s closure section. CL-925: `enforcement_gaps` matches a whole id.

**Result of the pre-registered plants (`tests/test_cl920_ruled_behaviour.py`, 15 nodes, 15 passed):**
p1 ASSERTED, p2 CRASHED, p3 UNREACHED, p4 NO_NODE with no plant run, p5 UNCITED (and `enforcement_gaps` names
it: that node was RED on HEAD before the CL-925 fix and GREEN after), p6 the gut SURVIVED and the declared plant
ASSERTED, p7 STALE, REGRESSED, PLANT_UNAPPLICABLE and a false quote refused, each turning the receipt AMBER.
Twins t1 to t4 silent. 7 of 7 and 4 of 4: PASS.

**The live run, recorded (commit 4b1e4cd8 exported, `--prereg 4b1e4cd8`, 297 rows):** baseline 211 citing
nodes, 209 passed, 0 not green. Plants: 38 ASSERTED, 51 CRASHED, 208 SURVIVED. Per binding ruling: ASSERTED 26,
CRASHED 6, UNREACHED 14, NO_NODE 7, NO_SITE 21, UNCITED 35. The receipt reads GREEN (no recorded proof stale,
regressed or unapplicable). R-EST-2 moved from UNREACHED (pilot) to ASSERTED through its declared plant, as p6
predicted on the synthetic world.

**R-ECON-1's declared plant SURVIVED, and that is a finding, not a plant error (CL-934).** Routed: on an export
of 22f4b985 the 9 test files that touch the economics rule (210 nodes) read 1 failed / 209 passed untouched and
the same under the plant (the one failure fails untouched too). With the owner's figures (2.0, haircut 0.5, net
bar 25 bps) the four-times conjunct binds for any cost above about 17 bps, so the plant is not an equivalent
mutant. Logged through the door as CL-934, K01, in this cluster. Its test, `tests/test_cl934_econ_four_times_cost.py`
(7 nodes, every figure read through `econ_rule()`), passes untouched and fails 3 of 7 under the declared plant on
an export with the file added; the driver is re-run for R-ECON-1 after the commit and the row recorded.

**Limits, stated.** A kill shows reach, not enforcement (the A rows). The 14 UNREACHED and 6 CRASHED are
candidates for a reader, one by one, as R-ECON-1 was; only R-ECON-1 is routed to a verdict here. The 21 NO_SITE
and 7 NO_NODE rulings are not planted by this mechanism at all (a figure, a register disposition, a location
rule, or prose); `ruled_figures` reads five of the figures. N per cell is 1: one run of one commit.

**Agreement (build):** the pre-registered plants (7 of 7, 4 of 4), the live run (26 asserted, a declared plant
converting the signature case as predicted) and the A rows agree that a recorded plant separates reach from
citation. They disagree once, and usefully: the row for CL-920 expected a citing test to fail on a broken rule,
and for R-ECON-1 no test in the estate does (CL-934).

*Dated addition, 2026-11-20 (A13, after the build landed at 1f8a5816):* (1) the declared plants moved to
`adaptive_apex/governance/declared_plants.py` before landing: held in the health package they spelled an economics
ruling id inside the scope `tests/test_cl115_cited_rulings.py` measures as blind to it (that test read RED). (2) The
CL-934 test named its ruling only in its module docstring, so the lens did not link its nodes and a re-run on
1f8a5816 recorded 18 SURVIVED rows. Each test now names the ruling in its own docstring (4b817d1d), and the re-run on
that commit recorded the declared plant ASSERTED. The live reading is ASSERTED 27, CRASHED 6, UNREACHED 13, NO_NODE 7,
NO_SITE 21, UNCITED 35, receipt GREEN, over 333 recorded rows. Ledger addendum 1399.

## Step 1 — R-CL920-1: each option broken ALONE, on our stores (session A15, 2026-12-03)

*Why this section exists.* R-CL920-1 was self-resolved on 2026-11-20 and carried to the sitting as a
provisional, but this note held only a pre-registration (4b1e4cd8): no step 1, 2 or 3, so no note reads it
READY and F246's close cannot stand on it (ledger addendum 1565 leg; amos-assistant, 2026-12-03, handed the
four steps to A15). Nothing above is rewritten. The steps below are new work, measured today.

**The ask, as provisional (section Classification above):** *"engineering declares plants, each quoting
the ruling's own words; a kill is recorded as ASSERTED or CRASHED and never as enforced; the question stays
in shadow until the detector gate adopts it"*. Its authority was Hussain's 2026-10-05 word, ledger addendum
590 section 1: *"dont wait for my rulings on any health checker upgrade that we will do in this session"*.

**The stores read (derived from data, read-only, on the live tree at 2026-12-03 ~12:30Z):**
`artifacts/ruled_behaviour/history.jsonl` (459 rows, session runs) and
`data/health/ruled_behaviour/reruns.jsonl` (795 rows, the nightly renewal), merged by
`ruled_behaviour.records`: 1,254 rows over 8 run days (11-20 459, 11-21 204, 11-27 117, 11-28 204, 11-30 34,
12-01 23, 12-02 7, 12-03 206). Newest outcome by kind: gut 845 SURVIVED, 200 CRASHED, 146 ASSERTED; declared
edit 61 ASSERTED, 2 SURVIVED. `ruled_behaviour.ruled_behaviour_receipt("2026-12-03", repo=<live tree>)`
over 110 binding rulings: ASSERTED 41, CRASHED 0, UNREACHED 1, READ_NO_BEHAVIOUR 2, NO_NODE 7, NO_SITE 22,
UNCITED 34, REGRESSED 1 (R-COV-13), STALE 2 (R-CL-05, R-CL-23); DUE 24 plants of 14 rulings. The nightly
receipts in `data/health/harness_ledger.jsonl`: 15 rows for `HC.arch.ruled_behaviour`, 11-21 to 12-03.
`detector_changes.CHANGES` entry CL-920; `data/health/findings.jsonl` and `work_orders.jsonl`.

The options, each taken ALONE (the provisional is split into its three clauses so each can break alone):

| Option | What it is |
|---|---|
| O0 | no lens: `ARCH.gaps`'s citation reading stays the only reading of enforcement (the state before CL-920) |
| O1a | engineering DECLARES plants, each quoting the ruling's own words (the provisional's first clause) |
| O1b | a kill is graded ASSERTED or CRASHED and never read as "enforced" (second clause) |
| O1c | the question stays in SHADOW until the detector gate adopts it (third clause) |
| O2 | each declared plant counts only once Hussain signs it |
| O3 | gut-only: no declared plants at all |
| O4 | any kill reads ENFORCED (ASSERTED and CRASHED collapsed) |
| O5 | no shadow: the receipt raises AMBER now |

**O0 breaks.** Of 110 binding rulings, 76 are cited by whole id (110 less 34 UNCITED); of those, 41 carry an
ASSERTED proof today. Citation calls 35 rulings enforced that no recorded plant shows any citing test
noticing (7 NO_NODE, 22 NO_SITE, 1 UNREACHED, 2 READ_NO_BEHAVIOUR, 3 alarmed). Break stands: a citation is
not evidence of enforcement (the pilot's finding, re-measured).

**O1a breaks (declared plants).** (i) *Self-grading.* A session that declares a plant could also write the
test that kills it. Measured: of the 25 entries in `declared_plants.DECLARED` (19 rulings), the newest
ASSERTED row's killing test file was first committed BEFORE the plant (1f8a5816 and 245af6d6, both
2026-11-20) for 23; for 2 the killing file landed the same day as the plant: R-ECON-1
(`tests/test_cl934_econ_four_times_cost.py`, 1f8a5816, the plant's own commit) and one of R-CL-22's two
(`tests/test_cl937_gate_round_trip_prior.py`, 363ca9e4). So 2 of 25 are open to the circularity; 23 are
killed by tests 23 to 98 days older than the plant. (ii) *The quote proves the words, not the break.*
`ruled_behaviour.refused` checks only that the quote is a substring of the register text; whether the edit
contradicts THOSE words is a reader's judgement, and nothing records that anyone read it. (iii) *Weight
carried.* 17 of the 41 ASSERTED rulings are ASSERTED only through a declared edit (R-CER-1, R-CL-12, R-CL-15,
R-CL-17, R-CL-19, R-CL-22, R-CL-30, R-ECON-2, R-EST-1, R-EST-14, R-EST-2, R-EST-5, R-GIT-4, R-KILL-1, R-OM-4,
R-TB-3, R-VOC-4): the clause carries 41% of the lens's positive evidence, so (i) and (ii) are not marginal.

**O1b breaks (graded, never enforced).** (i) Today it shows CRASHED 0, so the grading looks idle; but
R-COV-13 is now crash-only (its one ASSERTED gut plant, `apex_harness_m11.py::_applicability_kind`, read
ASSERTED on 11-20, 11-21 and 11-28 and SURVIVED on 12-03 at 781c8397; its other two plants CRASHED
throughout). The grading is what keeps that from reading as still enforced. (ii) A reader is still owed:
the R-COV-13 regression followed a RULED test rewrite (934635d0, CL-794, R-CL794-1 ratified in addendum 1542
item 3, which replaced the asserting test's J1-1 / A5-3 / B3-1 / G2-4 fixture with C4-1 / C4-2). The lens
cannot tell a ruled move of the enforcement point from a lost one. No break of the clause itself was found.

**O1c breaks (shadow until the gate adopts).** (i) *No exit.* The entry's fifth check is typed by hand:
`prospective_by_hand=(False, "every plant was written with the lens: no unseen instance yet — shadow until
one is caught")`. Nothing raises it when the lens catches one. On 12-03 the lens read REGRESSED on a change
it was not written with (above): a candidate unseen instance, and the flag is still False. This is CL-989's
shape (an experiment with no exit step; `research/R-CL989-experiment-exit.md`). (ii) *Shadow misread
downstream.* The nightly writes a shadowed question as SKIPPED; the findings lens read three SKIPPED days
(11-21, 11-27, 11-30) as *"a lens that cannot measure is not a pass"* and opened
WO-2026-11-30-f45fa692 (OPEN, DIAGNOSED, awaiting ROOT_CAUSE_ESTABLISHED via owner_page_D), so the shadow
produced a work order that names the wrong cause. (iii) *Nobody reads the would-be alarm.* Would-be AMBER on
4 of 12 run days with a receipt (11-21, 11-27, 11-30: "renewal stopped"; 12-03: 10 proofs no longer standing
at the nightly, 3 at my read), and no addendum, door row or message reads any of them.

**O2 breaks (Hussain signs each plant).** (i) It re-opens a settled word: addendum 590's *"dont wait for my
rulings on any health checker upgrade"*, though that word's scope (*"that we will do in this session"*) is
narrower than the use made of it, and the provisional is exactly a request that he confirm the use. (ii)
Load: 25 plants on one day (2026-11-20); every declared plant whose site moves is re-run (19 of today's 24
due plants are due on `site`), so a sign-off pinned to the bytes would be re-asked weekly. (iii) What he
would sign is (ii) of O1a, a code reading; nothing in the record shows the sitting reads code diffs.

**O3 breaks (gut-only).** The 17 rulings ASSERTED only through a declared edit fall to SURVIVED or CRASHED;
R-EST-2 is the worked case (a ruled signature, which gutting a body cannot break). ASSERTED would read 24
instead of 41. Break stands.

**O4 breaks (any kill = enforced).** Over the record, 200 gut rows CRASHED against 146 ASSERTED; at the build,
6 rulings were crash-only. Today R-COV-13 would read enforced through two CRASHED plants after its asserting
test stopped asserting on it: the regression the lens exists to show becomes invisible. Break stands.

**O5 breaks (no shadow).** Would-be AMBER on 4 of 12 receipt days. Three were "renewal stopped" (the nightly
renewal did not run; a true state, but an operational one: `start_due_rerun` held off), one a stale wave after
a ruled rewrite. Raised, each needs a reader the same day, and the lens has no record of a reader. The
alarm-cost check in `detector_changes` (*"one receipt a night"*) was argued, not counted; this is the first
count: 4 in 12.

**What step 1 leaves standing.** O0, O3 and O4 break on the store outright. O2 breaks on authority and load.
The provisional's three clauses split: O1b holds (no break found; R-COV-13 shows why it is needed); O1a holds
with two measured weaknesses (2 of 25 circular; the quote-to-break reading is unrecorded); O1c breaks on its
exit (a hand-typed flag that nothing raises, while the lens has now read a candidate unseen instance) and
on its downstream reading (a shadow read as an unmeasured lens). Step 2 researches each break; step 3
refines.

## Step 2 — R-CL920-1: research at each break, sources quoted from full text (session A15, 2026-12-03)

Every row below was fetched again today by a research leg (none carried over from the table above unread).
Depth is stated per row. A source not reached in full text is marked NOT USED and nothing leans on it.

| Grade | Source | Depth | Verbatim quote | Bears on |
|---|---|---|---|---|
| A | Niedermayr, Juergens & Wagner (2016), "Will my tests tell me if I break this code?", CSED@ICSE, arXiv:1611.07163 (ar5iv HTML) | full text | *"test cases can reveal faults that cause an exception to be thrown, even in pseudo-tested methods"*; *"some methods considered pseudo-tested might actually result in equivalent mutants"* | O1b, O4: an exception kill is real detection of SOMETHING, so CRASHED is kept as a state, not discarded; it argues partly the other way on reading CRASHED as weak |
| A | Vera-Pérez, Danglot, Monperrus & Baudry (2019), "A comprehensive study of pseudo-tested methods", EMSE, arXiv:1807.05030 (replicates the row above) | full text (~97%) | *"It means that those mutants are trivially detected with an exception, not by an assertion."*; *"In a sample of 101 pseudo-tested methods, systematically analyzed by the lead developers of 3 mature projects, 30 methods (30%) were considered worth of additional testing actions."* | O1b, O4: exception-only kills are trivial detection, so ASSERTED and CRASHED must stay apart; O3, O5: 70% of survivors were not worth acting on, so a survivor is a candidate for a reader, never an alarm |
| B | Petrović, Ivanković, Fraser & Just (2021), "Does mutation testing improve testing practices?", ICSE, arXiv:2103.07189 (two authors are Google staff evaluating a system they built and run; nothing sold) | full text | *"tests added by developers in response to mutants indeed succeed at killing these mutants"*; *"We found that for 1043 (70%) of the bugs, mutation testing would have reported a fault-coupled mutant in the bug-introducing change."* | O1a(i): tests written to a known mutant also raised detection beyond it, which argues the other way on self-grading being worthless; it does not test author independence |
| B | Petrović et al. (2021), "Practical Mutation Testing at Scale: A view from Google", arXiv:2102.11378 (same interest) | partial (~76%) | the fetched fragments are under twelve words; support only, no line leans on it | O3, O5: unfiltered survivors are mostly noise to their readers |
| A for the undecidability statement only | Tian et al. (2024), "Large Language Models for Equivalent Mutant Detection: How Far Are We?", ISSTA, arXiv:2408.01760 | full text (~96%) | *"Detecting equivalent mutants in practice is challenging since in code mutation, program equivalence is undecidable"* | O3, O5: no automatic exit from the reader; its 4% to 39% equivalent-rate figure is second-hand (Madeyski 2013, not fetched) and NOT USED |
| C | Beyer et al. (2016), Google SRE Book, "Monitoring Distributed Systems" (practitioner text, no measurement) | full chapter | *"I can only react with a sense of urgency a few times a day before I become fatigued."*; *"Pages should be about a novel problem or an event that hasn't been seen before."* | O5: why 4 would-be alarms in 12 nights is a cost; shapes only |
| C | Google SRE Workbook, "Canarying Releases" (practitioner text) | full chapter | *"We define canarying as a partial and time-limited deployment of a change in a service and its evaluation."* | O1c: the nearest primary text on a staged rollout makes it time-limited and passed on stated metrics; shapes only |
| C | Shankar, Garcia, Hellerstein & Parameswaran (2022), "Operationalizing Machine Learning: An Interview Study", arXiv:2209.09125 (about 18 interviews) | partial (~80%) | *"some of these alerts have been rather noisy and not necessarily reflective of events that we care about triaging and fixing"* | O1c, O5: shadow is used as a validation stage with no exit rule given; never leaned on |
| E | Bonafide et al. (2015), "Association between exposure to nonactionable physiologic monitor alarms and response time in a children's hospital", J Hosp Med 10(6):345-351 (single site, not replicated) | full text | *"significant incremental increases in the modeled response time as the number of preceding nonactionable alarms increased."* | O5: response slowed with prior non-actionable alarms (36 nurses, 5,070 alarms); an analogy, worth no more than E |
| C | Antoniol, Cleland-Huang, Hayes & Vierhauser (eds.) (2017), "Grand Challenges of Traceability", arXiv:1710.03129 (position papers) | partial (~65%) | *"quality of existing trace links in a software-intensive system can dramatically degrade over time as the system evolves."* | O1b(ii), O1c: a ruled test rewrite moving the enforcement point is link decay, a named problem with no rate here |
| C | NASA SWEHB SWE-141, "Software Independent Verification and Validation" (agency handbook, normative) | full page | *"The key parameters for independence are:  technical independence, managerial independence and financial independence."* | O1a(i), O2: names independence axes; gives no evidence that self-verification fails |
| NOT USED | Papadakis, Shin, Yoo & Bae (2018), ICSE (argues the other way: mutation score weakly correlated with real faults once suite size is controlled) | not reached (403, empty) | none | not leaned on |
| NOT USED | Bonafide et al. (2017), JAMA Pediatrics (reported as NOT finding the 2015 link; would argue the other way on O5) | not reached (captcha) | none | not leaned on |
| NOT USED | Schuler & Zeller (2013), STVR (the 45% equivalent figure in the table above) | not reached; the earlier row was at abstract depth | none | not leaned on |

**What the sources say at each break.**
- *O1b, O4 (grading):* the two A rows decide it. An exception kill is real but trivial detection; ASSERTED
  and CRASHED must be kept apart, and neither is "enforced". O4 is refuted; O1b is confirmed.
- *O3, O5 (survivors and alarms):* the A row's 70% and the undecidability statement say a survivor needs a
  reader and cannot be an automatic alarm. The SRE text (C) and Bonafide (E) shape the cost of alarming on
  every night's state; the other-way 2017 result was not reached, so the fatigue reading stays E.
- *O1a (self-declared plants):* no full-text source on oracle independence was reached (Salman, Turhan &
  Vegas 2019 and Enoiu et al. not readable). Petrović (B) argues the other way: a test written to a mutant
  still widens detection. So the 2 of 25 same-day cases are not a defect of the clause; what is missing is a
  RECORD of who declared a plant and whether its killing test predates it, which our own measurement shows
  is cheap to read from git.
- *O1c (shadow exit):* no source found sets exit criteria for a shadow stage or names a shadow with no
  exit as a known failure; the nearest primary text (the canary chapter, C) makes a staged rollout
  time-limited by definition. The decisive evidence is our own: CL-989's measured lapse and step 1's hand-typed
  flag. Grade E: the exit mechanism is our own experiment, to be pre-registered.
- *O1b(ii) (a ruled rewrite reads REGRESSED):* trace-link decay is named (C, no rate); the lens cannot
  separate a moved enforcement point from a lost one without a reader, which agrees with the A rows.
- *O2 (Hussain signs plants):* no source bears; the break was authority and load, measured in step 1.

## Step 1, returned to — the options step 2 added, each broken alone on the stores (A15, 2026-12-03)

Step 2 found no source that sets a shadow exit, and step 1 left O1c broken. Three replacement options
appeared while refining; each is broken here, alone, before step 3 recommends.

| Option | What it is |
|---|---|
| E-A | declare CL-920's shadow in CL-989's experiment-exit register (`governance/experiment_exits.EXPERIMENTS`) with a window, so the exit is raised when the window ends |
| E-B | an EVENT exit: when the lens records a proof alarm (REGRESSED or PLANT_UNAPPLICABLE) on a commit after its registration, the change's prospective check reads CANDIDATE and one line goes to a reader; a reader's "caught" adopts it, "false" keeps the shadow and is counted |
| E-C | a declarer record for O1a: for each declared plant, whether its killing test predates it, read from git and reported in the receipt detail, never graded |

**E-A breaks.** (i) The register declares experiments *Hussain rules for a fixed window*; CL-920's shadow
has no ruled window, so one would be a new number chosen by engineering. (ii) Its exit clears only on
*"<id> RULED"*, a word of Hussain's, so every shadowed question would become a ruling ask: O2's break
(addendum 590's word) at 29 questions (`detector_changes.refused_questions()`, measured today). (iii) A
window says nothing about whether the lens caught anything; adopting on a date is the "adopted for
catching nothing" H68 forbids. Breaks.

**E-B breaks.** Replayed on the 15 nightly receipts: it fires once, on 2026-12-03 (R-COV-13 REGRESSED at
781c8397, the first proof alarm on a change the lens was not written with). It would NOT fire on the three
"renewal stopped" days (those are renewal states, not proof alarms) nor on a STALE wave (bytes moved is not
a kill lost). (i) The one firing is not yet known to be a real catch: the regression followed a RULED
rewrite (934635d0); a reader must say whether R-COV-13 lost its enforcement or the enforcement moved. E-B
does not decide that; it routes it. (ii) A reader who never answers leaves the line standing: the CL-989
lapse again, unless the line repeats each session start until answered (as `experiment_exits.lines` does).
(iii) It covers CL-920 only; the 24 other changes with a hand-typed False flag are CL-1054's, logged today.
No break of the mechanism found on the store.

**E-C breaks.** Measured in step 1: 23 of 25 declared plants are killed by test files first committed
before the plant; 2 are not (R-ECON-1, one of R-CL-22's). (i) The reading is by FILE: a new killing test
function added to an old file reads as predating the plant, so the count can only under-report. (ii) Step 2
(Petrović, B) says a test written to a mutant still widens detection, so a same-day kill is a fact to show,
not a defect to grade. Holds as a reported fact, with (i) stated.

## Step 3 — R-CL920-1 refined, and the recommendation (A15, 2026-12-03)

**RECOMMENDATION: keep O1a and O1b as built; replace O1c's hand-typed exit with E-B; add E-C as a reported
fact.** Restated, the provisional reads:

> engineering declares plants, each quoting the ruling's own words, and the receipt reports for each
> whether its killing test predates it; a kill is recorded as ASSERTED or CRASHED and never as enforced; the
> question stays in shadow until a proof alarm (REGRESSED or PLANT_UNAPPLICABLE) on a commit after its
> registration is READ by a reader: "caught" adopts it, "false" keeps the shadow and is counted, and the
> line repeats at each session start until it is answered.

**Why, from steps 1 and 2.**
- O1b stands on the two A rows (an exception kill is real but trivial detection) and on our store (R-COV-13
  would read enforced under O4 after losing its only asserting plant). Unchanged.
- O1a stands: no full-text source shows self-declared plants fail, Petrović (B) argues the other way, and
  our store shows 23 of 25 killed by older tests. What was missing is VISIBILITY of the 2, which E-C adds
  without grading them (O2's sign-off breaks on authority and load).
- O1c breaks on its exit. E-A breaks (a window is a new number, its disposition is a ruling, and a date
  adopts nothing caught). E-B is the event H68's prospective check already asks for (*"caught on at least
  one unseen instance"*), raised instead of remembered; its one replayed firing (R-COV-13, 12-03) is exactly
  the case a reader must judge (a ruled rewrite or a lost enforcement), and no source decides that for us.
- O5 (raise now) breaks on alarm cost: 4 would-be alarms in 12 nights, 3 of them operational; the A row's
  70% says survivors and states need a reader, not a page.

**What is NOT recommended here, and where it goes.** The 24 other changes with a hand-typed False flag are
CL-1054 (logged today, F263); the eight work orders filed on shadow skips are CL-1055. Extending E-B to
them is that row's build, not this ruling's.

**Pre-adoption checklist (addendum 411) on the refined set.**
- *Reused holdout:* the replay uses the 15 receipts that showed the break; step 4 therefore scores the
  mechanism on planted worlds and reports the replay as a prediction, not as the pass.
- *Hindsight labels:* R-COV-13 is not labelled a true catch; the exit routes it to a reader.
- *Small N per cell:* one live firing; stated, and the pass rests on the planted worlds.
- *Uncounted trials:* this is trial 1 of the exit rule; any amendment is counted in the note.
- *Cost differences:* none (no money path; one line per unanswered alarm).
- *A settled ruling it re-opens:* none. It keeps addendum 590's word (no sign-off per plant) and H68's
  prospective check; it changes who RAISES the check, not what passes it.
- *An existing module it duplicates:* the repeat-until-answered line is `experiment_exits.lines`'s pattern;
  the build reuses its rendering, not a second register (E-A's breaks are why it is not a declared entry).

**What step 4 will pre-register (fixed here, before any gate code).** A gate
`scripts/mc_cl920_shadow_exit.py` over planted nightly-receipt worlds on two declared seeds: the exit fires
exactly on a proof alarm after registration (plant), never on renewal-stopped days, STALE waves, or an
alarm on the commit the lens was written with (twins); a "false" answer is counted and stops that proof's
line while a NEW alarm fires again; "caught" adopts; an unanswered line repeats; E-C counts a killing file
born on or after its plant. Pass: every plant fires and every twin is silent, exact, on both seeds. Live
prediction: on the 15 real receipts it fires once, on 2026-12-03, for R-COV-13.

## Step 4 — pre-registration of the shadow exit (A15, 2026-12-03; committed alone, before any gate code or run)

**Gate:** `scripts/mc_cl920_shadow_exit.py`, committed ALONE after this commit and before any scored run. The
candidate exit rule lives in the gate as a pure function of a receipt sequence and a reader's answers; the
build is later proved against the same worlds through `--module`.

**Worlds.** Seeds 920 and 20261203, 400 worlds each. A world is a sequence of 10 to 40 nightly receipts for
one shadowed lens, each carrying a run day, the commit, and the per-ruling proof states; a registration
commit; and a reader who answers a raised line "caught", "false" or not at all. Events are drawn at random
into each world: proof alarms (REGRESSED, PLANT_UNAPPLICABLE) on commits after registration, alarms on the
registration commit itself, renewal-stopped days, STALE waves, and GREEN days. Planted truth is computed
from the events as drawn, before the rule runs.

**Plants (each must be read exactly):**
- C1 a proof alarm on a commit after registration raises exactly one line for that (ruling, plant) proof;
- C2 an unanswered line is raised again at every later session start until answered;
- C3 a "false" answer stops that proof's line, is counted, and a NEW alarm on another proof raises again;
- C4 a "caught" answer marks the change adopted, and no line is raised after it;
- C5 a declared plant whose killing test file was first committed on or after the plant is counted (E-C).

**Twins (must be silent, exact):** T1 renewal-stopped days raise nothing; T2 STALE-only days raise nothing;
T3 an alarm on the registration commit itself raises nothing; T4 all-GREEN worlds raise nothing and adopt
nothing; T5 a killing file older than its plant is not counted.

**Pass, chosen a priori:** every plant and twin read exactly on every world of both seeds (no tolerance: the
rule is deterministic and the truth is computed from the drawn events). Anything less is a FAIL and the exit
is not built as specified.

**Live prediction (reported, not the pass; the replay reuses the receipts that showed the break):** L1 on
the 15 real `HC.arch.ruled_behaviour` receipts in `data/health/harness_ledger.jsonl` the rule raises once, on
2026-12-03, for R-COV-13; L2 on today's `declared_plants.DECLARED`, E-C counts 2 of 25.

**Record:** `artifacts/mc_cl920_shadow_exit/run1.json`, written by the gate, carrying per-seed counts of
worlds, plants read, twins silent, and the live replay. Trial 1 of this rule; any amendment is counted here.

## Step 4 — results against the pre-registration c0d5ecb7 (A15, 2026-12-03)

Gate `scripts/mc_cl920_shadow_exit.py` as committed alone at a43f0f31, run once; record
`artifacts/mc_cl920_shadow_exit/run1.json`. **GREEN on both seeds** (920 and 20261203, 400 worlds each):
C1-C5 and T1-T5 each read exactly on every world (rate 1.0 for all ten, on both seeds).

**Live predictions.** L2 held: E-C counts 2 of 25 declared plants (25 read). **L1 FAILED, and the reason is
mine:** on the 12 `HC.arch.ruled_behaviour` receipts (the other three rows in the 15 were the work order's
chain rows) the rule raises nothing. The nightly receipt of 2026-12-03 reads R-COV-13 as STALE, not
REGRESSED: the renewal's REGRESSED row (781c8397, recorded 03:08:24Z) landed after that night's receipt was
written. Step 1 read the STORE through `ruled_behaviour_receipt` later the same day, not the receipt, and I
predicted from that reading. The rule is right to raise nothing on the receipts as they stand: no receipt
yet carries a proof alarm. Prediction for the next nightly (2026-12-04), recorded here before it runs: it
reads R-COV-13 REGRESSED and the exit raises one line for `R-COV-13 gut:adaptive_apex/scenarios/apex_harness_m11.py::_applicability_kind`.

**What the result decides.** The exit rule reads its plants and twins exactly; on the real record it would
have stayed silent through 12 nights of renewal-stopped and STALE states (T1, T2 on live data), which O5's
alarm-on-state would not. The refined R-CL920-1 of step 3 stands, built PROVISIONAL: the rule as
`ruled_behaviour.shadow_exit_lines` and `self_killed_count`, proved by `--module` against the same worlds.

**Agreement:** the code (a shadow whose exit is a hand-typed flag), the vault (H68's prospective check; CL-989's
lapse; CL-1054 and CL-1055 logged today) and the research (A rows: a kill is reach not enforcement, a survivor
needs a reader; no source sets a shadow exit, so ours is pre-registered E) agree that the exit must be raised
by an event and judged by a reader. They disagree on one point: our own live prediction said the event had
already happened, and the receipts say it has not yet; decided on the receipts.

## Build — R-CL920-1 E-B and E-C as RULED (addendum 1591), extended to CL-1054 and CL-1055 (A15, 2026-12-04; base 1eb1feb7)

**The live prediction of step 4 HELD.** Recorded before it ran: the 2026-12-04 nightly reads R-COV-13
REGRESSED and the exit raises one line for `R-COV-13 gut:adaptive_apex/scenarios/apex_harness_m11.py::_applicability_kind`.
Measured on the live store (`data/health/harness_ledger.jsonl`, 13 `HC.arch.ruled_behaviour` receipts):
`scripts/mc_cl920_shadow_exit.py --live` raises exactly that key, first on 2026-12-04, and nothing else.

**Built.**
- `ruled_behaviour.shadow_exit_lines` and `self_killed_count`: the gate's candidate, copied. Proof:
  `py -3.14 scripts/mc_cl920_shadow_exit.py --module adaptive_apex.health.ruled_behaviour` GREEN, C1-C5 and
  T1-T5 at rate 1.0 on seeds 920 and 20261203. `alarms` is a widening parameter that defaults to the gate's.
- E-C on the receipt: `self_killed_pairs` reads the two days from git (read-only `log`, scrubbed env), the
  nightly passes `self_killed=True`, and the receipt tail reads "E-C: k of n declared plant(s) killed only by a
  test file born on or after the plant (keys)". Reported, never graded.
- `health/shadow_exit.py` (new): the live layer. Receipts per run day; today's empty receipt appended so an
  answer given today is read; the answer store `data/health/shadow_exit_answers.jsonl` (E, registered in
  `governance/live_stores.py`); the door `tools/shadow_exit.py answer`, which refuses a key not raised.
- `detector_changes.by_exit` / `gate_all(answers=)`: a "caught" on a raised key PASSES a hand-typed False
  prospective check, quoting who read it, when, and why. Nothing sets a flag False. Answers are read under
  the root the gate runs from (the live tree for the nightly; none in a worktree).
- `tools/hooks/session_start.shadow_exit_lines`: for `EXIT_READER` (amos-assistant) only, each session start.
- CL-1055: `receipt_findings` files a SKIPPED group whose every receipt the gate capped (`SHADOW` head) with fix
  class G and a cause naming the exit as the open act; a plain SKIPPED keeps `_RUNBOOK_SKIP` and class D.

**CL-1054's extension, and three refinements measured on the live store before landing.** For the 24 other
hand-flagged shadows an event is a would-be-alarm EPISODE per question id (sub-questions their own), keyed
"<id> since <day>". The first reading raised **574 lines on 2026-12-04, 559 of them `HC.governance.assignments`
sub-questions** — the alarm cost step 1 broke O5 on. Three causes, each fixed and each pinned by a test:
1. a sub-question's receipt exists only while it alarms, so its episode never ended: an episode now ends on a
   run day its id does not would-alarm;
2. an episode on the lens's own first nights is the standing condition it was written against, first
   measured: an episode is UNSEEN only when the family ran on an earlier day on or after registration without
   that id alarming (the live analogue of the gate's T3);
3. one line per KEY floods the reader, while one "caught" adopts the whole question (C4): the reader sees one
   line per QUESTION, its oldest open key and how many more wait.
Measured after (live store, `tools/shadow_exit.py lines --on 2026-12-04`): **6 lines**: `HC.arch.ruled_behaviour`
(R-COV-13, 2026-12-04), `HC.arch.artifact_records` (since 2026-10-23), `HC.governance.assignments` (an ORPHAN
since 2026-10-20, 701 more keys), `HC.nightly.task_result` (since 2026-11-17, 1 more), `HC.release.authority`
(since 2026-11-20), `HC.release.promotion` (since 2026-10-30). Registration days are derived from data: the
first commit of `detector_changes.py` carrying each change's `_c("<id>"` (`git log --reverse -S`, at 1eb1feb7),
held in `shadow_exit.REGISTERED_ON` and pinned to the gate's own list by a test.

**What the mechanism does that the check does not require (R3).** The gate scores a pure rule on worlds; the
build reads the real receipts (two shapes, proof alarms and episodes), refuses an answer on a key not raised,
makes "caught" pass H68's prospective check at the gate with its reader and reason quoted, puts the line in
front of the reader until answered, and stops eight work orders (CL-1055) naming a missing input that exists.

**Pre-adoption checklist on the extension.** *Reused holdout:* the rule's pass is the gate's worlds; the live
counts are reported, not the pass. *Hindsight labels:* none of the 6 is labelled a catch; each goes to the
reader. *Small N:* one ruled-behaviour firing, stated. *Uncounted trials:* the extension's three refinements
are counted here (trial 1 of the episode reading: 574; trial 2: 13 lines with first-night episodes; trial 3:
6); none touches the gate's rule. *Cost:* none (no money path). *A settled ruling it re-opens:* none; 1591
named CL-1054 as the place this extension is built. *An existing module it duplicates:* the reader and the
repeat-at-start pattern are `experiment_exits`'s; the rule is the gate's; no second register.

**Limits.** An episode sees a NEW condition only after a night its id read healthy: a new instance inside a
standing would-be alarm is invisible (`LIMIT`). A family with many sub-questions offers one key at a time: 702
wait on `HC.governance.assignments`, so a run of "false" answers there is long (`LIMIT`). The door trusts its
own refusal: the gate reads "caught" from the store and does not re-read the receipts.

**Simulation leg (planted run):** `tests/test_cl1054_shadow_exit.py` (20 tests; 17 RED on HEAD 1eb1feb7 where
the module or names were absent, the 2 twins on the gate's candidate and a plain skip GREEN; 20 of 20 built),
and the gate's `--module` run above.

**Agreement:** the code (a hand-typed flag the only exit; a shadow skip filed as an unmeasured lens), the vault
(1591's ruling, CL-1054 and CL-1055 as logged) and the research (a survivor or an alarm needs a reader, not a
page; reminders fail with their number) agree on an event-raised, reader-judged exit. They DISAGREED once, on
the live store: the extension as first read raised 574 lines, which the research says a reader ignores; decided
on the research and the store (one line per question, unseen episodes only), the gate's rule untouched.

### Break test F246-RULED-BEHAVIOUR-UNPLANTED#1
- attack the check's own claim :: `py -3.14 tools/shadow_exit.py lines --on 2026-12-04` on the live store: the extension as first built raised 574 lines, then 6 after the three refinements in section Build (faf8cb11)
- include files I did not write :: the nightly's own receipts, `data/health/harness_ledger.jsonl` (evidence@731e55f35aaf), read by `adaptive_apex/health/shadow_exit.py` in both shapes
- vary the world size :: `py -3.14 scripts/mc_cl920_shadow_exit.py --module adaptive_apex.health.ruled_behaviour`, seeds 920 and 20261203, 400 worlds of 10 to 40 receipts each, GREEN
- try the obvious fix and show it is wrong :: one line per key, with an episode from a question's first receipt, raised 574 lines on 2026-12-04 (section Build, refinements 1-3, faf8cb11)
- run it where I did not write the tests :: `tools/suite_time.py focused --run` at base 1eb1feb7: 2,123 collected over 128 files of others' tests, 2,121 passed, the one failure CL-1064 red on the base
- reproduce on the unchanged code first :: `tests/test_cl1054_shadow_exit.py` on 1eb1feb7: 17 RED where the module or names were absent
- walk it on the AST, not on a string :: NOT PERFORMED (the rule reads the receipts' recorded text, which is the receipt's own format, not code)
