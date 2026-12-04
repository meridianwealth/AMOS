# R-CL1060 — ask_readiness G1 could not tell an existing gate UNDER TEST from the test's own gate, so a break-test of a pinned gate, run by a wrapper committed alone, read NOT READY with no cure (F249)

Session A6, worktree wt-A6, 2026-12-04. Row CL-1060 was logged by A7 into F249-ASK-READINESS-UNREADABLE-NO-CURE
(owner A6; vault bdeffa0f, door lines f14b12bc) on 2026-12-03, after that cluster's close
F249-20261203T124620Z-453 was submitted. The row came from the register, not the checker, so
`scripts/fix_loop.py take` refuses it, and the drill's sections are kept here, as for CL-1042
(`research/R-CL1042-g1-heading.md`, the same G1 code).

## Route (R4)

**The claim, with its file and quote.** `adaptive_apex/governance/ask_readiness.py`, G1 in `judge` (at 1eb1feb7):

    # the gate under test is the one the pre-registration AND the results name; a gate the
    # pre-registration cites only as context (F168 names CL-683's) is not this run's
    paths = sorted(named_p & named_r or named_p)

and every path in `paths` is then held to *"committed after the pre-registration"* and *"the gate is committed
alone"*. A gate the test RUNS but did not write (an existing gate, fixed before the pre-registration) is named by
both, so it is held to the order of a gate written for the test.

1. **Our own cached data.** The row's own measurement (A7, 2026-12-03, F118 / CL-1021), reproduced on this tree
   at 1eb1feb7 before the build: `py -3.14 tools/ask_readiness.py research/R-CL1021-1-f12-s1-four-steps.md` reads
   *"NOT READY ... gates scripts/mc_f12_station.py, scripts/mc_r_cl1021_1_s1_break.py"* with exactly two
   findings: *"G1: the gate scripts/mc_f12_station.py as run (6fcc8534) was not committed after the
   pre-registration ee11e772"* and *"G1: the gate scripts/mc_f12_station.py's commit 6fcc8534 also carries
   research/R-CL990-1-breach-cures-four-steps.md, research/measure_cl1021_f12_s1.py,
   tests/test_cl1021_f12_s1_constant_mix.py; the gate is committed alone"*. The test's own gate,
   `scripts/mc_r_cl1021_1_s1_break.py`, was committed alone at f745cede between the pre-registration ee11e772 and
   the results 7ca39deb, and passes G1.
2. **The failing thing's own docstring.** The module docstring's G1: *"each gate was first committed strictly
   after the pre-registration ... in a commit carrying nothing but gate scripts"*. The code's own comment names
   the thing it then fails to distinguish: *"the gate under test is the one the pre-registration AND the results
   name"*. A gate under test that EXISTED before the pre-registration cannot be first committed after it.
3. **Provenance and its scope.** G1 was built for CL-769 (`research/R-CL769-ask-readiness.md`) against asks whose
   step-4 gate was written for the ask. The intersection was added for F168, where the pre-registration cites
   another row's gate as CONTEXT. Neither scope covers a test whose subject is an existing gate. **Clause (a):**
   the comment calls the doubly-named gate *"the gate under test"*, and the checks that follow treat it as a gate
   the test wrote. **Clause (b):** nothing on the record says a break-test of an existing gate may not name it.

Step 3 answered: the defect claim SURVIVES, the file and quote above.

## Differential

- **(i) G1 has no notion of an existing gate under test** (the row's reading). Evidence: the plant below, a
  wrapper committed alone around a gate the pre-registration pins by blob, reads G1 on the gate it wraps.
- **(ii) The note was wrongly ordered and G1 was right**: the wrapped gate was edited for this test. Separated
  by git: `scripts/mc_f12_station.py`'s newest commit by the results is 6fcc8534 (before the pre-registration
  ee11e772), and its blob at the results commit 7ca39deb is 16ec6346f2b8..., the blob the pre-registration pins.
  The gate was not touched between the pre-registration and the results.
- **(iii) The pin is a claim of the note only and should not be trusted.** Separated by reading the blob from
  git at the results commit (`git rev-parse 7ca39deb:scripts/mc_f12_station.py`), not from the note: a pin that
  does not match fails the excuse and adds a G1 finding of its own (third test).

(i) stands; (ii) and (iii) are refuted by the measurement in "Measured on this tree".

## Gap (R3)

- **Missing:** a reading, from git, of WHICH named gate is an existing gate under test, fixed before the
  pre-registration and identified by it.
- **What the system does today in its absence:** a correctly ordered break-test of an existing gate reads NOT
  READY on the wrapped gate's older, mixed commit. No cure exists: the pre-registration and results cannot be
  amended without breaking O4/G1's order, and the only route to READY is to stop naming the gate under test,
  which hides the subject of the ask and which R3 forbids. A NOT READY note fails its cluster's close on check A
  (CL-1043). Today it blocks A7's R-CL1021-1 and F118's close.

**What the mechanism does that the check does not require.**
- It reads the pin from the PRE-REGISTRATION AS COMMITTED AT ITS OWN COMMIT (so a blob named later, in the
  results or under a level-1 pre-registration heading whose section runs on into them, is not a pin), and the
  blob from GIT at the results commit, so a note cannot excuse a gate by saying so; a pin that does not match is itself a G1 finding.
- It still requires a gate of the test's own (the wrapper), held to every G1 check; a pre-registration that
  pins every gate it names reads *"the test has no gate of its own"*.
- A line naming two gates pins neither (ambiguous), and a hex that does not follow the word "blob" is a commit,
  not a pin (`pins`).
- Without a blob reader (any caller of `judge` that does not pass one), G1 reads exactly as before: fails closed.
- The verdict names the excused gate and its blob (`under_test`), so the assistant sees what was not held to the
  order.

## Classification

Tooling of the ruling-ask route (governance readers). Not money, a venue order, the universe or compliance; no
§51/§46.3 amendment; no append-only rewrite; no external send; **no new number in a decision path** (the 7-hex
minimum is `_SHA`'s existing minimum, reused). Within the delegation interval: build.

## Pre-mortem

*Assume this fix failed in a month: why?*
1. **A gate tuned for the test is excused** because its author pinned the tuned blob. Guarded: the pin is read
   from the pre-registration, so the blob it names existed when the pre-registration was committed, and the
   results must run that same blob. A gate edited after the pre-registration has a different blob at the results
   (third test). A gate tuned BEFORE the pre-registration was fixed before the plan was registered, which is
   exactly what the order checks protect, so excusing it is correct.
2. **A note pins the gate in another section** (step 3, results) and expects the excuse. Not read: the pin must
   be in the pre-registration's heading or body as committed at the pre-registration's commit (the seventh and
   eighth tests). *This item OCCURRED in the first census run and is why the reading is as-committed:* see
   "Measured on this tree".
3. **A verdict flips READY -> NOT READY** because a pin that does not match adds a finding. Measured below: the
   census of every note.
4. **The wrapped gate's runtime dependencies changed** (modules it imports) between the pre-registration and the
   results. A blob pins one file, not its imports. Stated as a limit; G1 never read a gate's imports for the
   test's own gate either.

## Research (graded)

The research leg ran 2026-12-04 and fetched each source in that run (research-leg agent; quotes as it returned
them).

| # | Source | Grade | Finding and scope |
|---|---|---|---|
| 1 | Pro Git, "Git Objects", https://git-scm.com/book/en/v2/Git-Internals-Git-Objects | C (the tool's own docs) | *"Git concatenates the header and the original content and then calculates the SHA-1 checksum of that new content."* A blob id is the file's content and nothing else: not its name, imports, inputs or environment, and not when it was written. |
| 2 | git-hash-object manual, https://git-scm.com/docs/git-hash-object | C | *"Computes the object ID value for an object with specified type with the contents of the named file"*. Content identity only. |
| 3 | **AGAINST (strength):** git hash-function-transition, https://git-scm.com/docs/hash-function-transition | C | *"SHA-1 is still weak."* (after SHAttered). Git uses hardened SHA-1 by default. A deliberate collision against our own gate is out of this check's threat model (it reads form and order, never adversaries). |
| 4 | **AGAINST (coverage):** pip "Secure installs", https://pip.pypa.io/en/stable/topics/secure-installs/ | C (PyPA sells nothing) | *"hash-checking is an all-or-nothing proposition."* A pin of one artefact holds only if every dependency is pinned. |
| 5 | **AGAINST (coverage):** Reproducible Builds, definition, https://reproducible-builds.org/docs/definition/ | C (non-profit project) | *"given the same source code, build environment and build instructions"*. Pinning the source alone does not fix the result. |
| 6 | OSF Help, Registrations, https://help.osf.io/article/330-welcome-to-registrations | C (OSF runs the registry it describes) | *"A registration is a frozen version of your project that can never be edited or deleted."* A time-stamped record freezes what it carries; nothing on code written before registration. |
| 7 | COS Preregistration Initiative, https://www.cos.io/initiatives/prereg | C (COS runs OSF) | *"Standards for effective preregistration using existing data do not yet exist."* Silent on analysis code. |
| 9 | Ram 2013, "Git can facilitate greater reproducibility and increased transparency in science", Source Code for Biology and Medicine 8:7, full text read via https://www.ebi.ac.uk/europepmc/webservices/rest/PMC3639880/fullTextXML | A for peer review; a methods paper, not an empirical study, not replicated | *"the Git history maintains a complete provenance that can be reviewed at any time"*; commits *"allow authors to point out commits where certain key decisions were made"*. Scope: it claims a logged history and an audit trail, NOT tamper-evidence or proof of when code existed, and it never mentions hash identity; its own caution: *"one should be careful not to view Git as a one stop solution to all the problems facing reproducibility in science"*. |
| 8 | Our own census of every note, old reading against new (below) | E (our own measurement, pre-stated as the pre-mortem's item 3) | Which verdicts move. |

NOT USED, not read at full depth: Peikert & Brandmaier 2021, QCMB (abstract-only: both PDF fetches unreadable;
it argues version control alone is "not sufficient" for reproducibility, the same point as #4 and #5); Nosek et al.
2018 PNAS (403); Peikert, van Lissa & Brandmaier 2021 Psych (403); Simmons, Nelson & Simonsohn 2021 (PDF
unreadable); bioRxiv 213439 (429); the Preregistration-as-Code README (paper not read).

| Grade | Rows | Seller named |
|---|---|---|
| A | #9 (peer-reviewed methods paper, not replicated) | none |
| C | #1-#7 | git's own docs (#1-#3); PyPA, nothing sold (#4); a non-profit project (#5); OSF/COS describe their own registry (#6, #7) |
| E | #8 | none: our own census |

**Decision basis.** No A-grade source decides this; none was found on the narrow question (the leg found the
pre-registration guidance silent, #7). The one peer-reviewed source (#9, fetched separately on 2026-12-04 after
the first leg) supports reading the git history as the provenance of when a decision was made, which is what G1
already does; it does not speak to hashes, and its caution matches #4 and #5. The build rests on the primary-source FACT (#1, #2) that a blob id is the
file's content, recorded in a pre-registration whose commit time git fixes (the role #6 gives a registry), and
on the reconciliation below. The three sources against (#3, #4, #5) SHAPE it: (#4, #5) a blob pins one file, so
the excuse is given only to the named gate file and the test's own wrapper is held to every G1 check; the
imports gap is a stated limit. (#3) is answered by scope: G1 checks the order a builder followed, not an
adversary's forgery.

## Reconciliation

- **Code** (what runs): G1 held every doubly-named gate to the order of a gate written for the test; its own
  comment calls that gate "the gate under test".
- **Vault / record** (what was ruled): the four-step method (CL-769; addendum 1542's route) asks that the gate
  is committed alone after the pre-registration so that the gate cannot have been fitted to the results. Nothing
  ruled that a test may not run an existing gate; R-CL1021-1's pre-registration (ee11e772) pins the gate it runs
  and its wrapper refuses any other blob (K4).
- **Research:** see the table.
- **Why they disagreed:** an unbuilt intent. G1 was built for asks whose gate was written for the ask; the case
  of a test whose subject is an existing gate arrived with R-CL1021-1 and had no reading.

## Measured on this tree

Derived from data: every `research/R-*.md` note in this tree at 1eb1feb7 plus this build, each read by
`AR.judge` on its git history twice, once without a blob reader (the old reading: G1 exactly as it was) and once
with `AR.blob_reader(ROOT)`. Script `C:/t/a6h/census.py`, outputs `C:/t/a6h/census.json`,
`C:/t/a6h/census_diff.txt` (final), `C:/t/a6h/census_diff_r1.txt` (first run).

**First run (pin read from the note's HEAD text): 701 notes, 0 errors; 84 READY old, 84 READY new; 2 moved.**
- `research/R-CL1021-1-f12-s1-four-steps.md` NOT READY -> READY (the row's case).
- `research/R-CL910-section18-registration.md` **READY -> NOT READY** (*"G1: the pre-registration (4e7372ee)
  pins every gate it names as under test (scripts/mc_cl910_registration_options.py); the test has no gate of
  its own"*). Cause: its pre-registration heading is LEVEL 1 (`# STEP 4 — PRE-REGISTRATION`, line 421), so its
  section runs on to the end of the note, and the RESULTS (`## 17.`, line 519: *"committed alone at 55f8d03c
  (blob f75146c2)"*) were read as a pin. That blob was written after the gate, not pinned before it. Pre-mortem
  item 2, occurred. Fixed: the pin is read from the pre-registration as committed at its own commit
  (`commits[p].text`; `git show 4e7372ee:research/R-CL910-section18-registration.md` carries no "f75146c2"), and
  the eighth test plants this shape.

**Final run: 702 notes, 0 errors; 84 READY old, 85 READY new; exactly 1 verdict moved, none READY -> NOT
READY.** `research/R-CL1021-1-f12-s1-four-steps.md` NOT READY -> READY, its two G1 findings on
`scripts/mc_f12_station.py` gone; `tools/ask_readiness.py` reads *"READY ... under_test
scripts/mc_f12_station.py @16ec6346, gates scripts/mc_r_cl1021_1_s1_break.py"*. R-CL910 reads READY, as before.
Git confirms the reading: `scripts/mc_f12_station.py`'s newest commit by the results is 6fcc8534, before ee11e772,
and `git rev-parse 7ca39deb:scripts/mc_f12_station.py` is 16ec6346f2b8..., the blob ee11e772 pins.

## Simulation

**None.** No figure, threshold or policy moves: the fix reads which gate is under test from git; it changes no
bar. Drill step 13 applies "where a figure, threshold or policy moves".

**Simulation leg (planted run):** tests/test_cl1060_g1_wrapper_gate.py — the RED plant (a wrapper committed
alone around a gate the pre-registration pins, whose blob as run is the pin: READY), its GREEN twin (the same
gate named but not pinned: both G1 findings stay), a pin the gate as run does not match (G1 finding), every gate
pinned (no gate of its own), the wrapper itself committed before the pre-registration (held), no blob reader
(fails closed), a pin outside the pre-registration (not read), and the per-line pin reader.

## Break test (before adopting)

- **Reused holdout / hindsight labels / small N per cell / uncounted trials / cost differences:** not
  applicable: no estimate, no trial, no cost.
- **A settled ruling it re-opens:** none. The four-step rule's gate-after-pre-registration and gate-alone checks
  run unchanged on the test's own gate; only an existing gate fixed before the pre-registration (by its own
  record) is read as under test.
- **An existing module it duplicates:** none. `capability_inventory --check "pinned blob"` finds only
  `research/stepping_view.py` (unrelated: series handed to a rule) and R-CL1021-1's own wrapper, which checks the
  blob at run time (K4); this reads it at judgement time from git. `prereg_text` and `_GATE` are reused.

### Break test F249-ASK-READINESS-UNREADABLE-NO-CURE#2
- attack the check's own claim :: `tests/test_cl1060_g1_wrapper_gate.py::test_a_pin_the_gate_as_run_does_not_match_is_not_an_excuse_cl1060` and `::test_the_wrapper_itself_is_still_held_to_the_order_cl1060`: a mismatched pin is a G1 finding, and the wrapper is still held to the order
- include files I did not write :: `C:/t/a6h/census.py` over all 702 `research/R-*.md` notes; first run `C:/t/a6h/census_diff_r1.txt` CAUGHT R-CL910 READY -> NOT READY (a pin read from its results), fixed; final `C:/t/a6h/census_diff.txt`: 1 moved, none READY -> NOT READY
- vary the world size :: NOT PERFORMED: no simulated world; the census reads every real note, from the smallest to the largest
- try the obvious fix and show it is wrong :: `C:/t/a6h/obvious_fix.txt`: excusing every named gate that already existed, pin or not, turns the GREEN twin (gate named, NOT pinned) READY
- run it where I did not write the tests :: `C:/t/a6h/focused.txt`: the focused set, 8 test files selected by `tools/suite_time.py focused` (test-select-4), 105 passed
- reproduce on the unchanged code first :: `C:/t/a6h/plants_before.txt` at 1eb1feb7: 7 failed, 1 passed; and R-CL1021-1 read the two G1 findings at 1eb1feb7 (Route, step 1)
- walk it on the AST, not on a string :: NOT PERFORMED: the reader reads Markdown lines and git blobs, not Python source; no AST applies

**Agreement:** the code's own comment (*"the gate under test is the one the pre-registration AND the results
name"*), the record (R-CL1021-1's pre-registration ee11e772 pins the gate's blob, and its wrapper refuses any
other, K4) and git (the blob at the results commit is the pinned one; the gate's last commit precedes the
pre-registration) agree that `scripts/mc_f12_station.py` is the gate under test, fixed before the plan. The
research DISAGREES on coverage: a blob pins one file, not its dependencies or environment (#4, #5), and SHA-1 is
weak (#3). Those shape the build (the excuse covers the pinned file only; the wrapper keeps every check) and are
stated limits; they do not stop it, because G1 never read a gate's imports for any gate. The census agrees: one
false NOT READY cured, none newly held, after the first run's catch was fixed.

## Limits

- A blob pins ONE file. A gate under test whose imports changed between the pre-registration and the results is
  not caught by G1; the test's own wrapper should refuse (R-CL1021-1's K4 checks the gate file only).
- A blob id is SHA-1 (source #3): a deliberate collision is outside what G1 reads (order and form, never an
  adversary).
- Only a pin written as the gate's path and "blob <hex>" on one line is read. A pin by commit ("as of 6fcc8534")
  is not a pin: a commit names the tree, and the file's blob at it is what would have to be compared.

## RULINGS

RULINGS: none yet; none needed.
