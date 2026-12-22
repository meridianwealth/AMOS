# R-CL882 — the scenario-change record states its rule for changes outside repair two ways (F219-OUTSIDE-REPAIR-PREDICTION)

Session A14, worktree wt-A14, 2026-11-20. Dispatched from batch B-8 (Hussain, 2026-11-20: "b-8 is approved"). Base d42d89b7; the live head 90966f23 was 17 commits ahead and touched none of the three surface files (`git diff --stat HEAD 90966f23 -- adaptive_apex/scenarios tests/test_scenario_changes.py`, empty).

## Route (R4, drill step 2)

**The defect claim, with its files and quotes.** Two owners state the admission rule for an entry outside repair, and they contradict:

- `adaptive_apex/scenarios/change_ordering.py:224-233`, `ordering_verdict`: *"A change outside repair carries none by design — the module docstring is explicit that it needs "no verdict prediction" — so ordering does not apply to it."* It returns `NOT_APPLICABLE`.
- `adaptive_apex/scenarios/scenario_changes.py`, module docstring: *"no length rule, no content check, no route, no verdict prediction, no ruling."* The `prediction` field's comment: *"Optional for `HARNESS_CHANGE_OUTSIDE_REPAIR`, which this module's own docstring says needs "no verdict prediction"."*
- `tests/test_scenario_changes.py`, `test_every_declared_change_has_its_prediction_before_the_change`: `if verdict["status"] in ("ORDERED", "PENDING"): continue`, else `assert exception is not None`. `NOT_APPLICABLE` is not admitted, and `ORDERING_EXCEPTABLE = ("SAME_COMMIT",)` cannot except it.
- A second statement of the test's reading sits in `scenario_changes.py` itself: the `ORDERING_EXCEPTABLE` comment, *"ORDERED and PENDING are the clean statuses"*, and the `ordering_exception` field comment, *"`change_ordering.ordering_verdict` enforces it and admits only ORDERED and PENDING as clean."*

**Steps run, in order.**

1. Our own cached data: the record. `SCENARIO_CHANGES` at d42d89b7 holds 4 entries (introducing commits: 6be4fda/4c15a546 2026-08-18/19, dc0344ef 2026-08-19, b64b4356 2026-10-14, 7d58d6fc 2026-11-19); 2 are REPAIR, 2 are outside repair, and all 4 name a prediction. So no entry has ever reached the `NOT_APPLICABLE` branch on the committed record. Derived from data.
2. The failing thing's own docstring: the test's docstring (amended 2026-08-18) says *"ORDERED and PENDING remain the only clean statuses"*. It was written the same day the branch was added and never names `NOT_APPLICABLE`.
3. The provenance and its scope: commit 4c15a546 (2026-08-19, "Operator commits; ruling of 2026-08-18") added the branch, in its own words *"optional for HARNESS_CHANGE_OUTSIDE_REPAIR which needs no verdict prediction and returns NOT_APPLICABLE - ruled by the operator."* `git log -S NOT_APPLICABLE` on the test file returns nothing: the test was edited in that same commit (107 lines) and was not given the status.
4. Who consumes the value: `ordering_verdict` has exactly one consumer outside its own tests, the record test above (Grep of `ordering_verdict|change_ordering` across `adaptive_apex`, `scripts`, `tools`, `tests`). No health check, no gate. So the contradiction is felt only by a session landing an entry.
5. The store of what happened: ledger addendum 1331 (A12, F72 / CL-798): *"The first focused run, before the prediction landed, had 1 failure, this build's own: `tests/test_scenario_changes.py::test_every_declared_change_has_its_prediction_before_the_change` refuses an entry outside repair with no prediction, although `change_ordering` calls that NOT_APPLICABLE. That was fixed by committing the prediction first; the test was not touched."*
6. The ledger: the rule is RULED twice. Ledger "Ruling 1 — the escape hatch (Option 3)" (2026-08-12): *"`kind=HARNESS_CHANGE_OUTSIDE_REPAIR` with an **uncapped `why` that is not second-guessed** — no length rule, no content check, no route, no verdict, no ruling. The record is the control, not a bar."* And the 2026-08-18 ruling, option (b), carried in 4c15a546's message above.

**The step that answered: 6, with 3.** The ruled owner is the code and its docstring; the test is the stale statement. R4 clause (a) holds: the contradiction is itself the finding, and the question it leaves is not which owner is right (the ledger says) but why two owners exist.

## Check what exists (drill step 3)

`tools/capability_inventory.py --check "scenario change"`: one hit, `scripts/mc_cl230_kill_switch_missing_file.py`, matched on a docstring word, unrelated. No module exports an admission rule for ordering statuses; the rule lives only as the literal tuple inside the test. `tests/test_change_ordering.py` tests the git timing helpers and never names `NOT_APPLICABLE` either.

## Differential (drill step 4)

- **G1 — the test is stale.** It lacks the `NOT_APPLICABLE` admission the 2026-08-18 ruling added. Evidence for: 4c15a546's message; the test never names the status; the branch went unexercised for 93 days because no record entry reached it (step 1). Evidence against: none found.
- **G2 — the code and docstring are wrong, and an entry outside repair should need a prediction.** Evidence for: CL-798's session found the prediction cheap to write. Evidence against: two rulings say the opposite in terms; adopting G2 re-opens a settled ruling (drill step 14's sixth item), and it is not engineering's to make (S10).
- **G3 — the gap is wider than one tuple: the admission rule has no owner, so every statement of it is a restatement.** Evidence for: the rule is stated in four places (the branch's comment, the module docstring, two field comments in `scenario_changes.py`, the test literal); three agree with the ruling, one does not, and nothing compares them. Fixing only the tuple (G1) leaves the same shape: the next status added to `ordering_verdict` needs a hand edit in a test that nothing reminds anyone to make.

**Separating evidence:** G2 is excluded by the ledger. G1 versus G3 is separated by step 4: the only thing that binds the rule is a hand-restated literal, and the branch shipped without it on the day it was ruled. G3 contains G1.

## Gap (R3, drill step 5)

**What is missing:** an owner of the ADMISSION rule (which `ordering_verdict` statuses are clean for which kind of entry, and which may be excepted), and a check that compares that owner against the ruling.

**What the system does today in its absence:** the record test carries its own copy, which lacks `NOT_APPLICABLE`; an entry outside repair written as the docstring and the ruling permit fails the suite, and the only way through is to author a prediction the ruling says is not needed (CL-798 did exactly that, addendum 1331). Nothing goes red when the code's rule and the test's copy diverge until a record entry happens to exercise the difference.

**What the mechanism does that the check does not require:** the check (the record test) needs only `NOT_APPLICABLE` added to a tuple. The mechanism makes the rule a single function the record test calls, pins its whole table literally against the two rulings in one test that fails the day either moves, and refuses a status no ruling names (a REPAIR reading `NOT_APPLICABLE` from a duck-typed caller, `NO_PREDICTION` under any exception) at the function, not only in the test.

## Classification (drill step 6)

Not money, not a venue order, not the universe or compliance, not a §51 or §46.3 amendment (§46.3 governs REPAIR; this carries a ruled reading of entries OUTSIDE repair into the one test that disagreed with it), not an append-only rewrite, not an external send, and no new number in a decision path. **Not parked; no ruling asked.** One disclosure: a test that guards §46.3's record is edited. It is edited by function identity, toward the ruling, with its old text struck in place (S2, S6), and the count before and after is recorded.

## Pre-mortem (drill step 7)

"This fix failed in a month: why?"

1. *The table pin was written from the code, not from the ruling, so it pins whatever the code says* (the tautology the C-grade source warns of). Guard: the pin's literal is written from the ledger text and cites both rulings; the simulation's `pin_reads_code` plant is exactly this failure and goes RED.
2. *Someone widens the function to admit `NO_PREDICTION` for a REPAIR to get a red entry through.* Guard: the pin fails, and the function refuses `NO_PREDICTION` under any exception because `ORDERING_EXCEPTABLE` is unchanged.
3. *A new status is added to `ordering_verdict` and the function does not know it.* Guard: the function refuses an unknown status (not clean, not exceptable), and a test asserts that every status `ordering_verdict` can return is classified.
4. *The whole thing is slow and nobody runs it.* The record test already walks git per symbol; the new tests construct entries against fixed paths, as the file's other controls do. Measured below.

## Sources, graded (drill step 8)

Read by a research leg on 2026-11-20 at ABSTRACT depth for the peer-reviewed rows (full PDFs could not be rendered); quotes re-fetched from the abstract pages.

| Grade | Source | Quote (verified unless marked) | Scope |
|---|---|---|---|
| A | Barr, Harman, McMinn, Shahbaz, Yoo, "The Oracle Problem in Software Testing: A Survey", IEEE TSE 41(5):507-525, 2015, doi:10.1109/TSE.2014.2372785 | "the challenge of distinguishing the corresponding desired, correct behaviour from potentially incorrect behavior" | Defines the problem: the test must know the desired behaviour from somewhere other than the thing tested. A survey; gives no rate for test-code shared faults. Its oracle-independence sections were NOT read (UNVERIFIED, NOT USED). |
| A | Tan, Yuan, Krishna, Zhou, "/\*iComment: Bugs or Bad Comments?\*/", SOSP 2007 | "detects 60 comment-code inconsistencies, 33 new bugs and 27 bad comments" | Four C codebases. The inconsistency ran BOTH ways (code wrong 33, comment wrong 27): which owner is right cannot be assumed, it has to be read from a third record. Comments, not tests. |
| A | Wen, Nagy, Bavota, Lanza, "A Large-Scale Empirical Study on Code-Comment Inconsistencies", ICPC 2019, doi:10.1109/ICPC.2019.00019 | "comments that are not kept in sync with the code they document" | Java comment-code co-evolution at scale; shows restated statements drift as code changes. No rate for test-code drift. |
| C | Oldwood, "Tautologies in Tests", blog, 2016-11-01 (sells nothing seen) | "We duplicate work in the test for a reason, as a cross-check that we've got it right." (fetched once, not re-fetched) | **Argues the other way:** a test that imports production logic cannot catch that logic being wrong. Argument, no measurement. Shapes the design (the pin stays independent text); not leaned on. |
| E | The research leg's own proposal: plant a wrong policy in the code, and separately a stale table in the test, and see which design fails on each | — | Run below as the simulation leg. |

Not found: any peer-reviewed measure of drift between a hand-restated policy in a test and the code (searched as above only).

*Dated note, 2026-12-22 (session A14, F247 hand; ledger addendum 1833, Hussain's full-text-only rule, FIX_DRILL.md dated addition of the same day):* the three A rows above (Barr et al. 2015, Tan et al. 2007, Wen et al. 2019) were read at ABSTRACT depth only, as the line above the table says. Under addendum 1833 an abstract is not a reading: **all three are NOT USED.** Their full texts were put to Hussain by amos-assistant on 2026-12-22; none had been read when this note was written. **What still stands without them:** the build rests on the two ledger rulings (2026-08-12, 2026-08-18, 4c15a546) and the measured refusal of addendum 1331, neither of which cites these papers. The claim "restated statements drift" in the Reconciliation and the Agreement line below now rests ONLY on our own simulation's D2 row and the C-grade Oldwood argument, which is weaker than the text there reads: no peer-reviewed source read in full supports it. Every "(Tan et al.; Wen et al.)" and "Wen/Tan" below is to be read as withdrawn, not as support. If the full texts arrive, a later dated note may restore what they are read to say.

*Dated note, 2026-12-22, later the same day (session A14; full texts supplied by Hussain through amos-assistant, read locally from `C:\Users\info\OneDrive\READING LIST FOR EDGE\software rliability and testing\`, not committed):* **Wen, Nagy, Bavota & Lanza 2019 is READ IN FULL** (`A_Large-Scale_Empirical_Study_on_Code-Comment_Inconsistencies.pdf`, sha256 prefix 5c2e8af62e89156c; body through the conclusion, references not counted). **NOT USED is lifted for what it says, and only that:**
- RQ1, 1,500 Java projects, 3,323,198 commits: *"between 13% and 20% of code changes trigger comment updates. This does not imply that in the remaining ∼80% of cases code-comment inconsistencies are introduced, but they represent a possibility"*. So a restated statement usually does NOT move with the code it restates. That is drift as an opportunity measured at scale, not a rate of wrong restatements.
- §IV-B 3), Maintenance: in ApacheGroovy an outdated comment listing JDK versions was rewritten to refer to the variable `ALLOWED_JDKS` instead, which *"makes unnecessary in the future to update these comments when new versions are supported"*. §IV-C: *"as source code is often designed to isolate and minimize future changes, the same should happen for comments."* This is a practitioner example, cited by the paper, of the remedy built here: make the restatement READ its one owner, rather than copy it.
- **Scope, stated with it:** comments in Java, not tests; the authors' own threats section says the RQ2 taxonomy *"surely omits"* types they did not sample. It gives no rate for a test's literal drifting from code.
- **What it restores:** the Reconciliation's "restated statements drift" and the design choice "one owner the record test calls" now have one peer-reviewed source read in full (A, scoped to comments). The reliance on Tan et al. stays WITHDRAWN until read. **Barr et al. 2015 and Tan et al. 2007** (`The_Oracle_Problem_in_Software_Testing_A_Survey.pdf`, sha256 prefix 8128cbc2dd7c3832; `__icomment.pdf`, a scan, sha256 prefix 4183af2f36285f53) are in hand and NOT YET READ. They stay NOT USED until a later dated note.

## Reconciliation (drill step 9)

- **Code (what runs):** `ordering_verdict` returns `NOT_APPLICABLE`; the record test refuses it. Two runtime owners disagree.
- **Vault and ledger (what was ruled):** both rulings say an entry outside repair needs no prediction. The vault row CL-882 states the contradiction and assigns it no side.
- **Research (what is known):** restated statements drift, and the right owner is found from a third record, not assumed (Tan et al.; Wen et al.). A test that only re-reads the code cannot catch the code (Oldwood, C).
- **Why they disagree:** an UNBUILT INTENT. The 2026-08-18 ruling was built into the code and the docstring and not into the test's literal, in the same commit, because no entry exercised it. Not a stale document and not an overturned assumption.
- **Reconciled picture:** the code is right; the rule needs one owner the record test calls (Wen/Tan: restatements drift), and that owner needs an independent literal pin written from the ruling (Oldwood: do not let the check read only the thing it checks).

## Own measurement (drill step 10)

Measured on this tree (d42d89b7):

- `SCENARIO_CHANGES`: 4 entries in 93 days, 2 outside repair, 4 of 4 naming a prediction (derived from data, each entry's introducing commit above).
- CL-798's entry was written without a prediction and refused by the suite (addendum 1331): 1 of the 2 entries outside repair was first written the way the ruling permits, and the test forced the other way.
- Each entry's `ordering_verdict` on this tree, measured 2026-11-20: `2026-08-18-declared-overrides` (outside repair, prediction named) SAME_COMMIT with its declared exception; `2026-08-19-e1-3-explicit-alpha` (REPAIR) ORDERED; `2026-10-14-f4-switch-leg` (REPAIR) ORDERED; `2026-11-19-e2-4-reads-the-record` (outside repair) ORDERED. The same last entry with its prediction removed (the CL-798 shape as first written) reads **NOT_APPLICABLE**, the status the record test refuses.
- The two surface test files before any edit: `tests/test_scenario_changes.py` and `tests/test_change_ordering.py`, **33 collected, 33 passed** in 35.1 s; the record test itself 15.8 s.

## Simulation leg (drill step 13)

`scripts/mc_f219_admission_owners.py`, R24 literal in the script: 2,000 worlds per (Q, fault, design) cell over a 365-day Poisson stream of entries at the record's rate (4 in 93 days, 2 of 4 outside repair; Q, the share outside repair written without a prediction, derived from data at 1 of 2 and swept 0.1/0.5/1.0 because N=2 bounds nothing; R, the share of REPAIRs reaching the verdict with none, chosen a priori 0.1). Designs: D1 code only, D2 inline test copy (today), H hybrid (module owns, record test calls, one literal pin). Faults planted at day 0: TEST_STALE (CL-882 itself), CODE_ADMITS, CODE_DROPS, and SHARED (every owner wrong alike).

One criterion was corrected before any run was recorded and is disclosed in the script: K3 was first written as "no design is red in a healthy world", which counted the healthy suite refusing an invalid prediction-less REPAIR as a false alarm. Its stated meaning is no valid entry refused and no invalid one admitted, and that is what it now checks.

**Results** (records `artifacts/f219_admission/gate_*.json`): GREEN 5 of 5 on fixed seeds 20261120 and 882 and fresh seed 1171991446. Plants RED on their own criterion on both fixed seeds: `pin_reads_code` breaks K1, `record_inline` breaks K2. At Q = 0.5, seed 20261120:

| Fault | D1 code only | D2 inline (today) | H hybrid |
|---|---|---|---|
| TEST_STALE (CL-882) | no fault exists in D1 | valid entry refused in 97.75% of worlds, median day 52.5 | red at day 0 in 100%; 0% refused |
| CODE_ADMITS | invalid REPAIR admitted silently in 53.45%; never red | red at a REPAIR in 53.45%, median day 149.4 | red at day 0 in 100% |
| CODE_DROPS | valid refused 98.1%, median day 55.4 | same as D1 | red at day 0 in 100%, naming the code |
| SHARED | missed, 0% | missed, 0% | missed, 0% |

What it says: D2, today's design, finds a test-side fault only by refusing a valid entry, which is CL-882's cost, and finds a code-side weakening only if a bad REPAIR happens to arrive. D1 never sees a code-side weakening. H goes red the day either owner moves, before any entry arrives. **Honest limit:** a misreading shared by every owner (SHARED) is caught by no design; only the ruling text catches it, which is why the pin cites the ledger and is written from it. H's 53% "admitted" under CODE_ADMITS is the record test alone; the day-0 pin red stops the landing.

## Break-test before adopting (drill step 14)

- **Reused holdout / hindsight labels:** the plants are faults of the rule, defined from the two rulings before any run; the only real-world label is CL-798's refusal, recorded by A12 before this row existed.
- **Small N per cell:** 4 real entries. The simulation's rates rest on N=4 and N=2, and Q is swept for that reason; the design ranking holds at every Q (H day 0 everywhere).
- **Uncounted trials:** one criterion corrected before recording (K3, disclosed); no design dropped after a run.
- **Cost differences:** none; no cost figure is read.
- **A settled ruling it re-opens:** none. It carries the 2026-08-12 and 2026-08-18 rulings into the one statement that missed them. G2 would re-open them and is not taken.
- **An existing module it duplicates:** none (step 3); `ORDERING_EXCEPTABLE` stays the one statement of what may be excepted and is read, not copied.

**Agreement:** the three legs agree that the code and docstring are the ruled owner and the test's copy is stale (ledger rulings, 4c15a546, addendum 1331's measured refusal), and that restated rules drift (Tan, Wen; the simulation's D2 row). They DISAGREE on how far to trust a single owner: the C-grade source says a test reading production logic cannot catch it, and the simulation agrees (D1 never sees CODE_ADMITS); the hybrid is the design that answers both, and no leg catches a misreading every owner shares.

## Contract (drill step 11)

This row is not a health work order (no `fix_loop.py` queue entry), so the contract is written here and recorded with `progress`:

- **Goes quiet:** an entry outside repair with no prediction lands without a red (the CL-798 shape); by the build commit.
- **Must not move:** a REPAIR with no prediction is still refused at construction and at the verdict; a SAME_COMMIT prediction still needs its declared exception; `ORDERING_EXCEPTABLE` unchanged; the four live entries read as they read today.
- **By:** 2026-11-27.

# THE BUILD (2026-11-20, session A14)

Claim granted at 5be2a4eb after a stale WAITING row on A5/F21 was released (the CL-930 shape: a wait is never re-read; amos-assistant read the board and said A5 held nothing). Every surface file unchanged since the research.

## What was built (drill step 17)

- `adaptive_apex/scenarios/change_ordering.py`: `CLEAN_STATUSES` (clean statuses by `ChangeKind` name, the two rulings cited beside it), `ALL_STATUSES` (the six statuses `ordering_verdict` returns), and `ordering_admission(change, verdict)` returning `admitted`, `how` (CLEAN, EXCEPTED or REFUSED) and `detail`. `ORDERING_EXCEPTABLE` is read from `scenario_changes.py`, not copied.
- `tests/test_scenario_changes.py`: the record test calls `ordering_admission`; its old body is kept struck as comments and a dated note explains why (S2, S6). Five new tests: the RED plant and GREEN twin below, `test_the_admission_table_is_the_ruling` (the literal written from the ledger, not from the module), `test_every_status_ordering_verdict_returns_is_classified`, `test_admission_refuses_what_no_ruling_names`.
- `adaptive_apex/scenarios/scenario_changes.py`: two dated notes on the comments that said "ORDERED and PENDING" without saying "for a REPAIR". No code line changed there.

**What it does that the check does not require (R3):** it refuses a REPAIR reading NOT_APPLICABLE, NO_PREDICTION under any exception, an exception naming another status, and a status `ordering_verdict` does not return; and the table is pinned against the ruling, so the day either owner moves the suite goes red on that owner (the simulation's H row) instead of waiting for an entry to be refused.

## Plants (drill step 12)

- RED plant `test_red_plant_an_entry_outside_repair_with_no_prediction_is_admitted`: run on the unfixed code (d42d89b7 surface, 5be2a4eb tree) it FAILED with "e2-3-spread-buckets: NOT_APPLICABLE refused for a change outside repair, which the 2026-08-18 ruling says needs no prediction". It reads the same path as the record test: where the module has no `ordering_admission` it applies the record test's old rule verbatim. Green after the build.
- GREEN twin `test_green_twin_a_repair_with_no_prediction_is_still_refused`: passed on the unfixed code and after.
- `scripts/fix_loop.py prove` refused: "CL-882 is not a live row in the queue (state absent); only the checker opens rows". This register row is not a health work order; the plant and twin were run by hand, as above.

## Proof (drill step 18)

- Surface files: 33 collected, 33 passed before; **38 collected, 38 passed** after (the five new tests are the only change to the count).
- Focused (`tools/suite_time.py focused --paths ... --run`, test-select-4 direct, 3 test files for 4 changed paths): **focused: 71 collected, 71 passed**. Not a closure set; no full suite run. An `atexit` PermissionError from pytest's own temp cleanup (`pytest-current`) printed after the counts; it is the environment's, not a test result.
- No Monte Carlo re-run: the gate's designs are unchanged by the build, and H is what was built.

*Dated note, 2026-12-22, later again (session A14):* **Tan, Yuan, Krishna & Zhou 2007, read from the supplied scan** (`__icomment.pdf`, sha256 prefix 4183af2f36285f53). The file holds **10 pages, printed pp. 145-154, and ends partway through §7.2**. §§7.3-9 (accuracy, cross-software training, discussion, related work) are NOT in it and were NOT read. The pages it holds were read in full, as page images. **NOT USED is lifted for these claims only, each read on those pages:**
- §1.3 and Table 6: *"detected 60 comment-code inconsistencies, including 33 new bugs and 27 bad comments"* (Linux, Mozilla, Wine, Apache; 19 confirmed by developers, *"12 bugs and 7 bad comments"*). The inconsistency ran BOTH ways.
- Footnote 1: *"we are not 100% sure, except for the 12 bugs and 7 bad comments that have already been confirmed by the developers. But in either case, there is an inconsistency between the code and the comment, so one of them is wrong."*
- §4.4: *"it is hard to be sure whether a mismatch is a bug or a bad comment without developers' confirmation"*. Which owner is right was settled by a third party (the developers), not assumed.
- §1.1: *"comments cannot be tested to see if they are still valid"*.
- **Scope, stated with it:** lock- and call-related rules in four C codebases; comments, not tests; *"38.8% false positive rate"*. It gives no drift rate.
- **What it restores:** the Scope cell above (*"which owner is right cannot be assumed, it has to be read from a third record"*) and the Reconciliation's "the right owner is found from a third record, not assumed" are now supported by a source read on the pages that carry them (A, scoped as stated). In this note that third record is the ledger rulings.
- **Still open:** the missing pages. amos-assistant is asked for them; the claims above do not depend on them. **Barr et al. 2015** (sha256 prefix 8128cbc2dd7c3832) is in hand and NOT YET READ, so it stays NOT USED.
