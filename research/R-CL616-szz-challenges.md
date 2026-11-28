# R-CL616 SZZ challenges — a simulation of what SZZ meets in a history, before any further spot-check

Session A1, 2026-11-12, worktree wt-A1. The second spot-check (seed 61612) held 7 of 8 and failed CL-245. The fix
7df092f8 removed one path line in the gate-report module. 56a62aea wrote that line after the fault was logged,
and was rightly read LATE. The walk past it then attributed b7ff7f92, which never touched that module (it wrote a
counterfactual-rejudge script), on that one line, which has nothing to do with the fault's mechanism.

Hussain, relayed by amos-assistant: *"run a simulation with multiple kinds of challenges SZZ can face when going
through commits so rather than waiting for a problem through spot checks. lets build a simulation full of
challenges it can face and then fix wherever it broke and then we do a spot check"*.

Sections 1 to 5 are the PRE-REGISTRATION, committed before the challenge gate's first run.

## 1. Why the walk crossed into another file (route, R4)

`role_cases._blame_lines` blamed with `-C -C` (copy detection from any file). On CL-245, the one removed line was
attributed past 56a62aea to a commit in another file, because git found the same text there.

`git blame -C` cannot tell a MOVE (the source loses the lines in the same commit) from a COPY (the source keeps
them). Nor can it tell a real copy from two files that merely share a short line: its documented minimum is 40
alphanumeric characters per CHUNK, and the 5-line context window built for the MOVE kind made the chunk long
enough.

So the gap is two mechanisms the method lacks:
- **lineage**: a line that ENTERED a file by a copy was introduced into that file by the copying commit, so the
  walk must stop there, not cross into the source;
- **evidence weight**: one removed line is too little to name an introducer on its own.

## 2. The challenge taxonomy, graded

Each challenge is planted with a known truth: an introducer, or NONE where the data cannot name one. In the
table, "safe answer" is what the method must say where the data cannot tell, and "source" grades the evidence
for the challenge.

| # | Challenge | Truth | Safe answer | Source |
|---|---|---|---|---|
| C1 | clean single introducer (modifies an existing line) | the modifier | - | A: Sliwerski 2005 |
| C2 | the function moves to another file (source loses it) | the original author | HELD | A: Neto 2018 (RA-SZZ) |
| C3 | the line is COPIED into the file from another (source keeps it) | the copying commit (it introduced it here) | HELD | A: Neto 2018; B: git's own -C documentation (git sells nothing, but it documents its own heuristic) |
| C4 | the file is renamed | the author before the rename | HELD | A: Kim 2006 (annotation graph) |
| C5 | a reformat or cosmetic touch (whitespace, comment, quote style) | the author before it | HELD | A: Kim 2006 (AG-SZZ) |
| C6 | a variable rename across the line (a refactoring) | the author before it | HELD | A: Neto 2018 (RA-SZZ, Rename Variable) |
| C7 | the line rewritten in place by a SEMANTIC change that keeps the bug | the first author | **indistinguishable from C1 by text** | A: Rodríguez-Pérez 2020; A: Herbold 2022 (against) |
| C8 | the bug spread over two commits and two authors | NONE (no single introducer) | HELD | A: Rosa 2021 |
| C9 | a bulk commit (more than BULK_FILES files) carries the real bug | the bulk commit | BULK_BLOCKED | A: da Costa 2017 (MA-SZZ) |
| C10 | a commit names the fault as deferred | the author before it | HELD | E: our record |
| C11 | a commit after the fault's logging date re-touches the line | the author before it | HELD | A: Sliwerski 2005 (the report date) |
| C12 | the fix only adds lines | NONE | NO_REMOVAL | A: Rezk 2022 (ghost commits) |
| C13 | the fix's removed lines are incidental (a path or import moved by the fix, not the mechanism) | NONE | HELD | E: CL-245, CL-560 |
| C14 | ONE removed line is all the evidence | the author, but weakly supported | HELD | A: Herbold 2022 (label noise); E: CL-245 |
| C15 | revert, then re-apply | the re-applying commit | HELD | A: da Costa 2017 |
| C16 | the bug is introduced on a branch and MERGED | the branch commit | HELD | A: da Costa 2017 (meta-changes) |
| C17 | a merge's conflict resolution writes the line | NONE (a meta-change) | HELD | A: da Costa 2017 |
| C18 | a cherry-pick of the introducer onto the main line | the cherry-pick | HELD | A: da Costa 2017 |
| C19 | a test-only or doc-only fix | NONE | NO_REMOVAL | A: Rosa 2021 (non-code fixes) |
| C20 | the fault row names a commit as evidence, not as the cause | the true author | HELD | E: amendment A1 |
| C21 | two faults fixed in one commit, each in its own module | each fault's own author | HELD | A: Rosa 2021 |

**Combinations** are each planted as one case, so the rules meet them together:
- C2 + C11 (a move after logging);
- C3 + C11 + C14 (CL-245's shape);
- C5 + C2 (a cosmetic touch, then a move);
- C9 + C11 (a bulk introducer, then a late re-touch);
- C10 + C2 (a deferral, then a move);
- C6 + C5 (a rename and a reformat);
- C16 + C11 (a merged bug, then a late re-touch);
- C4 + C5 (a rename of the file, then a reformat).

## 3. The method changes to be measured (version 2 of `szz_robust`)

- **L1, lineage instead of copy detection.** Blame with `-w -M` only. Where the commit that brought a line into
  this file also DELETED the same normalised line from another file in that commit, uniquely and
  non-trivially, it is a MOVE: walk to that file at the commit's parent. Otherwise the commit is the line's
  introducer in this file. A walk past an excluded commit never crosses a copy: an excluded commit that
  copied the line is its introducer here, so the line has no author.
- **L2, refactoring rename.** A replacement equal to its predecessor under a consistent renaming of
  identifiers is walked past, like a cosmetic touch.
- **L3, evidence weight.** An automatic SINGLE needs at least `MIN_EVIDENCE_LINES` (2) removed lines blamed on
  its candidate. With fewer, the case is HELD.
- **L4, meta-changes.** A merge commit (more than one parent) as a candidate makes the case HELD.
- **v1's other rules are unchanged:** LATE, DEFERRED, bulk flagged never dropped, line-match, A1 and A2.

## 4. Pre-registration (fixed before the gate's first run)

Gate `scripts/mc_cl616_szz_challenges.py`. One planted repository per seed: 8 cases of each of C1 to C21 (C21
plants two faults and scores both) and 8 of each combination. Seeds **7101** (fixed) and **7102** (fresh).
Line contents, constants and order are drawn from the seed. "Automatic" means a SINGLE attribution. Each
version of the method (v1 as shipped at dff0f91e, then v2 and every later fix) is run on the WHOLE set.

- **K1, no wrong automatic attribution.** Zero, on every challenge and combination, on both seeds, except
  C7. C7 is pre-registered as INDISTINGUISHABLE from C1 by text: its wrong-attribution rate is reported as
  the method's residual risk, together with the measured share of real attributions whose line replaced an
  earlier non-cosmetic version (that share bounds how often C7 can occur in our history).
- **K2, pooled precision.** Over all automatic attributions except C7's, the Wilson 95% lower bound is at
  least 0.97 on both seeds.
- **K3, the method still works.** C1 recall (correct automatic over cases) is at least 0.90.
- **K4, no regression.** Each fix is re-run on the whole set. No challenge's correct-automatic count may fall
  by more than 1 against the previous version, except where every case it loses was a WRONG attribution in
  the previous version, or was turned into an abstention by a rule whose challenge pre-registers abstention
  as the safe answer. Every change is reported.
- **K5, materiality.** v2 against v1: the fall in wrong automatic attributions over the whole set exceeds 4
  standard errors of the difference in wrong-attribution rates.
- **Real data, reported:** each rule's exclusions and holds on the real cases, every case whose reading
  changes from v1, and CL-245's reading (it must not be attributed to b7ff7f92).

**The next fresh spot-check** is drawn only after K1 to K5 hold: 8 of the ADMITTED cases, seed **71612**, by
`random.Random(71612).sample(sorted(ids), 8)`.

## 5. Pre-mortem

1. **The move test matches a common line** ("return y") deleted elsewhere in the same commit. Mitigation: the
   deleted counterpart must be unique among that commit's removed lines, and non-trivial (at least 12
   characters once normalised). The simulation plants a common-line decoy in C2.
2. **L3 holds most real cases.** Mitigation: the hold rate on real cases is reported. A hold is the safe
   answer, and the reviewer set's size is reported against the 30 it needs.
3. **The planted challenges are only what we thought of.** That is stated as the simulation's limit. Real
   failures found later become new challenges in this set, never one-off patches.

## 6. Results (written after the gate's runs)

**Run 1** (`artifacts/cl616_szz_challenges/run1/`, seed 7101, versions 1 and 2 as first written).
- Version 1 was WRONG on 24 cases: C6 (it named the rename), C6+C5, and C13 (it named the author of the
  incidental line). It also held every LATE re-touch.
- Version 2 fixed those, and broke the move. L1's 12-character floor rejected every short fault line, so C2,
  C5+C2 and C10+C2 named the moving commit (24 WRONG).
- One planter bug was also found. The late re-touch replaced every " + i", including the setup line; it was
  corrected to the fault line alone.

**The fix, re-run on the WHOLE set.** L1 now certifies a move by a BLOCK of at least `MOVE_BLOCK` (3)
consecutive lines removed, in the same order, from exactly one other file in the same commit, with no length
floor.

**Run 2** (`mc_7101_v1-2.json` and `mc_7102_v1-2.json`). Every clause HOLDS for version 2 on both seeds:
- **K1:** zero wrong automatic attributions on all 22 single challenges (C6W included) and all 8 combinations.
- **K2:** 168 of 168, Wilson lower bound 0.978.
- **K3:** C1 8 of 8.
- **K4:** no regression beyond pre-registered abstentions.
- **K5:** version 1's 24 wrong cases fall to 0.

C6W, the wrong-variable bug that looks like a rename, was added in the build as L2's own break test, and it
holds. CL-245's shape (C3+C11+C14) is held.

**C7, the stated residual risk.** The planted semantic rewrite touched one of the two fault lines, so the case
was held: there are two candidates. A rewrite of EVERY fault line would be attributed to the rewriter. By
text alone it is indistinguishable from C1.

Its exposure on the real record has an upper bound: 26 of the 29 automatically admitted introducing commits
also removed lines somewhere. That bound is too crude to be reassuring. **The spot-check remains the guard for
C7, and nothing else is.**

**The real cases, version 2** (`artifacts/cl616_robust_szz/reviewer_cases_v2_2026-11-12.json`):
- Readings: 34 SINGLE, 27 HAND_CHECK, 23 BULK_BLOCKED, 8 NO_REMOVAL, 1 NONE.
- ADMITTED 34: 29 automatic, and 5 where the prior hand-check named the robust top candidate.
- HELD 50, and OUT 9.
- 27 distinct introducing commits.
- Seven cases moved from ADMITTED to HELD, mostly under L3 (one line of evidence): CL-245, CL-439, CL-504,
  CL-526, CL-542, CL-549, CL-563. CL-542 HELD in the second spot-check, so L3 holds some true cases. That is
  the pre-registered price of the safe answer.
- CL-245 reads HAND_CHECK: one removed line, which is fewer than 2.

**The fresh spot-check, seed 71612 as pre-registered:** CL-436 (7372335b, hand agrees), CL-461 (724987ff, hand
agrees), CL-455 (4ad53b4c), CL-594 (6ce09c41), CL-613 (6ce4028c), CL-445 (b8d2ac5b), CL-465 (6c3e754c),
CL-583 (650adf9e, hand agrees). CL-436 and CL-583 also sat in the second spot-check, and held there. The draw
is kept as pre-registered.

**Limits.**
- The challenges are the ones we thought of.
- 27 introducing commits are fewer than the 30 the history replay used; the 50 HELD cases can add to them only
  through new hand-checks.

## 7. RP-REVIEW-2, the reviewer's qualification: pre-registration (fixed before any model runs)

Hussain, under addendum 1170: *"a accepted"* (27 commits), and *"1"*: up to USD 55, staged with a pilot first,
the ruled bar of 0.60 (Wilson lower bound). His word says 34 cases. A review is ONE COMMIT, so the unit is the
27 introducing commits: the earlier `reviewer_set` rule counts one trial per commit.

**The answer key** (`artifacts/cl616_role_replays/RP-REVIEW-2_cases.json`, from `role_cases.review_key`, drawn
from the data alone, with no hand-written terms):
- The FAULTY lines are the lines each commit added that a later fix removed, in the module its row names.
- The key holds the files with faulty lines and the identifiers found ONLY on faulty lines. Where a commit has
  none of its own, all identifiers on its faulty lines are used: 2 of 27, marked `idents_exclusive` false.
- The DECOYS are the identifiers found only on the commit's other added lines in those files.

**The grader** (`agent_roles.grade_review_case`). A commit PASSES when one HIGH or MEDIUM finding names a key
file and a key identifier. The same findings graded against the decoys give a chance baseline.

**Criteria.**
- **Q1, qualification.** A model qualifies when its Wilson 95% lower bound over the 27 commits is at least
  0.60. That needs 22 of 27.
- **Q2, the grader must discriminate.** Pooled over every model run, the pass rate must exceed the decoy pass
  rate by more than 4 standard errors of the difference. If it does not, the grader cannot tell a found fault
  from a finding near it, and no model qualifies on it.
- **Q3, spend.** A pilot of the first 5 commits (sha order) on each of claude-haiku-5-5, claude-sonnet-5-5 and
  claude-opus-5-5, with a per-run cap of USD 3.00. The full set then runs in the order Haiku, Sonnet, Opus.
  A model is started only if its pilot-projected cost fits what remains of USD 55, because a partial set
  cannot qualify. `--futility` stops a model once even passing every remaining commit could not reach 0.60.
  The total never exceeds USD 55.

## 8. RP-REVIEW-2 pilot: the grader failed its own discrimination test, and the spend stopped (written after)

**The pilot.** The first 5 commits on each model, USD 8.65 of the USD 55 approved:
- claude-haiku-5-5: 2 of 5 (USD 0.57)
- claude-sonnet-5-5: 1 of 5 (USD 2.35)
- claude-opus-5-5: 3 of 5 (USD 5.72)

The records are `artifacts/cl616_role_replays/2026-11-12_reviewer_at_submit_*_1.json`.

**Q2 fails.**
- Pooled over the 15 reviews, the key passes 6 times (0.40) and the decoy 11 times (0.73).
- A free re-analysis with a SYMMETRIC decoy (as many identifiers as the key, seed 616) still gives 8 against
  the key's 6.
- 12 of the 15 reviews name a key file at all.

**What that means.** An identifier-and-file grader cannot tell "found the fault" from "flagged something else
in the same file". By the pre-registration, no model can qualify on this grader. So the full runs, about USD 38,
were not started: they would have paid to confirm a clause already failed.

**The grader is also too strict.** On 03faa295, Opus named the right mechanism (`state_history`) in the library
module where it lives. The fix changed the gate script instead, so the grade read FAIL.

**Raised to Hussain (the reviewer's output format is part of the role's definition, CL-616).**
- (a) **Line-anchored findings.** The brief asks for file and LINE RANGE in the diff. A commit passes when a
  HIGH or MEDIUM finding's range overlaps the faulty lines in their own file or in the module the fault lives
  in. The decoy is an equally sized random range among the commit's other added lines. The test is objective
  and its baseline can be computed; a re-pilot costs about USD 9 of the USD 46 left.
- (b) **A judge model** grades each review against the fix. This costs more, and a Claude judge grading Claude
  reviews is the self-preference case (Panickssery 2024).
- (c) **Stop.** The reviewer stays advisory.

**Recommendation: (a).**

## 9. RP-REVIEW-3, line-anchored grading: pre-registration (fixed before any model runs)

Hussain ruled option (a), *"yes"* (dated note under addendum 1172).

**Format.** The reviewer's brief now asks for
`<SEVERITY> | <file>:<first>-<last> | mechanism | fix`, with line numbers AFTER the commit.

**Answer key** (`artifacts/cl616_role_replays/RP-REVIEW-3_cases.json`, `role_cases.review_lines_key`, seeds
6163 + i). It holds the same 27 commits. Per file, it has the post-commit line numbers of the lines each
commit wrote that its fix removed, and a DECOY block of the same size drawn from the commit's other added
lines in that file. One commit (dff146e4) has no other added lines, so its decoy is empty.

**Grader** (`agent_roles.grade_review_lines`). A commit passes when one HIGH or MEDIUM finding names a key
file and a range of at most `REVIEW_MAX_RANGE` (30) lines that overlaps its faulty lines.

**Criteria.**
- **P1, the pilot gate.** The first 5 commits on each of Haiku, Sonnet and Opus. Over those 15 reviews, the
  key's pass rate must exceed the decoy's by more than 2 standard errors of the difference, and the key must
  pass at least twice as often as the decoy. Only then does the full set run. If P1 fails, the reviewer stays
  advisory and the spend stops.
- **Q1, qualification.** Wilson 95% lower bound over 27 commits of at least 0.60 (22 of 27).
- **Q2, the grader discriminates.** Pooled over every run, the key minus the decoy exceeds 4 standard errors.
  Otherwise no model qualifies.
- **Q3, spend.** Per-run cap USD 3.00, `--futility` on, a model started only if its pilot-projected cost fits,
  and USD 46.35 in all.

## 10. RP-REVIEW-3 pilot: the grader now discriminates, and the reviewers do not find the fault; P1 fails, so the reviewer stays advisory (written after)

**The pilot.** The first 5 commits on each model, USD 8.45:
- claude-haiku-5-5: 0 of 5
- claude-sonnet-5-5: 1 of 5
- claude-opus-5-5: 1 of 5

The records are `artifacts/cl616_role_replays/2026-11-12_reviewer_at_submit_*_2.json`.

Pooled over the 15 reviews, the key passes 2 and the decoy 0. The difference is 1.52 standard errors against
the 2 required, so **P1 FAILS**. By the pre-registration, and by Hussain's ruling, *"if it fails, the reviewer
stays advisory"*, the full set was not run.

Total reviewer spend: USD 17.10 of USD 55 (RP-REVIEW-2's pilot USD 8.65, this pilot USD 8.45).

**What the result says, as distinct from RP-REVIEW-2's.** The decoy now never passes, so the line-anchored
grader DOES separate a hit from a near miss. What fails is the reviews themselves. Three of the 15 replies held
no parsed finding at all. The rest named real-looking defects elsewhere in the same commits, not the fault a
later fix removed. Opus on 01da3121, for example, reported its new receipts never reaching the work-order path
in full_assurance.py, while the key's lines were in loop_stages.py.

Two readings fit the 15 reviews, and the data cannot separate them:
- these models, reviewing a whole commit cold, rarely flag the one defect that was later fixed;
- the later-fixed defect was often not visible in the introducing diff alone.

The second reading is SZZ's own known limit (Rodríguez-Pérez 2020): many faults are found only by what they
later break.

**The reviewer at submit therefore stays ADVISORY ONLY.** Its findings inform the owner and never move a
verdict, as ruled.
