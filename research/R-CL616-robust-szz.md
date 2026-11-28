# R-CL616 robust SZZ — why the spot-check failed, and an SZZ that cannot fail that way silently

Session A1, 2026-11-12, worktree wt-A1. The hand comes from amos-assistant, relaying Hussain's ruling (dated note
under ledger addendum 1162). The spot-check of 8 ids (seed 616) held 3 of 4 named introducers. CL-403 failed: the
fix 4791ffc8's removed lines in the account-conversion module were written by 6763ef7b, which the bulk filter
dropped (21 files against BULK_FILES 17), and the hand-check picked edd65fbd instead, whose own message names the
fault as deliberately deferred ("pending CL-403"). Hussain: *"dropping it doesnt solve the problem ... let's do a
thorough research on the missing bits and how we can improve on it. use proper research, simulation and break
testing to create a robust SZZ"*.

Sections 1 to 7 are the PRE-REGISTRATION, committed before the gate's first run.

## 1. Route (R4) and the gap

**The claim, with its file and quote.** In `adaptive_apex/governance/role_cases.py`, `szz` drops a bulk
candidate and keeps the rest (*"if size > BULK_FILES: bulk.append((sha, size)) else: kept.append((sha, n))"*). Its
docstring says *"The filter ranks; it never decides"*. In fact the filter decides what the hand-check sees FIRST:
the ranked `candidates` exclude the bulk commit, and only `bulk` names it. The hand-checker (a model) chose from
`candidates`.

- Step 1 (our data). `artifacts/cl616_role_replays/reviewer_szz_cases_2026-11-11.json` holds 50 hand-checks
  (17 accepted, 33 rejected) and a reviewer set of 38 commits. Hussain's spot-check found 1 wrong of 4.
- Step 3 (provenance and scope). BULK_FILES is derived from data (Tukey's far-out fence over 2,297 commits). Its
  SCOPE is "a sync, a re-render or a WIP dump". It was never shown that a 21-file commit is one of those, and
  6763ef7b is a feature commit.
- Clause (b): the steps return no explanation of why a deferring commit was ranked as an introducer. The defect
  claim survives.

**The gap (R3).** Four mechanisms are missing, and the system's behaviour today without each:
(1) a bulk commit that wrote the removed lines is moved out of the ranked list, so a person checking the case is
shown the wrong commit first, and a case whose only candidates are bulk reads NONE;
(2) nothing compares a candidate's date with the date the fault was logged, so a commit written after the fault
was known, such as a deferral or a partial fix, ranks as its introducer;
(3) nothing reads the candidate's own message, so a commit that says it is keeping the fault on purpose ranks
as its cause;
(4) blame stops at the last commit to touch a line, so a cosmetic re-touch (a comment, a quote style or a
re-indent with other edits) or a move between files is blamed in place of the author.

What the mechanism does that a check would not require: every case carries the evidence each rule read, so a
spot-check reads the reason for the attribution and not only the attribution.

## 2. Differential

- **D1, the bulk filter alone.** Remove it, and 6763ef7b ranks first on CL-403. Separating evidence: whether the
  dropped commit holds the plurality of the blamed lines.
- **D2, the hand-check alone.** The model picked a kept candidate when the bulk one was listed separately.
  Separating evidence: whether an unaided reader of the ranked list would pick 6763ef7b. It could not, because it
  was not in the ranked list.
- **D3, blame itself.** Whether blame named the right commit for every removed line. Separating evidence: the
  spot-check says the removed lines were written by 6763ef7b, so blame was right.

**Reading: D1, with D2 as its consequence.** The fix must make a bulk top VISIBLE and never silently replaced,
and must also remove the commit that should never have ranked at all (the deferral).

## 3. Research, graded

| Grade | Source | Finding | Weight here |
|---|---|---|---|
| A | Sliwerski, Zimmermann & Zeller 2005, "When do changes induce fixes?", MSR | B-SZZ: blame the lines a fix removes. Candidates after the bug's report date are "suspicious" | The base. The date rule is in the original paper |
| A | Kim, Zimmermann, Pan & Whitehead 2006, "Automatic identification of bug-introducing changes", ASE (AG-SZZ) | Follow lines through an annotation graph, and skip cosmetic changes (comments, whitespace, formatting) | The cosmetic-recursion rule |
| A | da Costa, McIntosh, Shang, Kulesza, Coelho & Hassan 2017, "A framework for evaluating the results of the SZZ approach", IEEE TSE (MA-SZZ) | Meta-changes (merges, branch and property changes) are flagged as introducers wrongly. Earliest-appearance and future-impact checks expose them | Why a bulk commit is SUSPECT, not wrong |
| A | Neto, da Costa & Kulesza 2018, "The impact of refactoring changes on the SZZ algorithm", SANER (RA-SZZ, and RA-SZZ* 2019) | Refactorings (moves, renames) cause false positives. Refactoring-aware tracing cuts them | The move rule: blame across files with -C |
| A | Rosa, Pascarella, Scalabrino, Tufano, Bavota, Lanza & Oliveto 2021, "Evaluating SZZ Implementations Through a Developer-informed Oracle", ICSE | Nine variants against developer-confirmed introducers. No variant is precise and complete, and the variants are complementary | Expect abstention, and combine rules rather than trust one |
| A | Rodríguez-Pérez, Robles & González-Barahona 2020, "How bugs are born", EMSE | **Against**: many bugs have NO bug-introducing change (extrinsic causes, missing features) | A NONE or abstain answer is correct, not a failure. 3 of our 8 spot-check ids are "a missing mechanism" |
| A | Herbold, Trautsch, Trautsch & Ledel 2022, "Problems with SZZ and features", EMSE | **Against**: SZZ labels carry substantial noise, and a large share of attributions are wrong | Never auto-admit a case without a check; measure precision, not a count |
| A | Rezk, Kamei & McIntosh 2022, "The ghost commit problem when identifying fix-inducing changes", EMSE | Fixes that only add lines have nothing to blame | Supports NO_REMOVAL, and names an E-grade extension (blame the context) not built here |
| B | Lyu et al. 2024, "Evaluating SZZ implementations: an empirical study on the Linux kernel" (arXiv preprint; the authors build an SZZ variant) | Developer-tagged introducers in the kernel. Simple variants are often competitive | Shapes: no complex variant is assumed better without measuring it |
| E | Our own signals: the fault door's logging date, a commit id named in the row, a deferral marker naming the fault | Untested | Pre-registered below |

## 4. Classification (step 6)

No money path, no venue order, no universe change, and no §51 or §46.3 amendment. The reviewer's qualification
cases are a governance artefact: the spend that uses them is Hussain's, and the fresh spot-check is his. Three
existing numbers are re-used, not changed: BULK_FILES (17) still FLAGS a bulk commit, and it now never REMOVES
one; the turn and cost caps are unchanged.

## 5. Pre-mortem

1. **The date rule drops a true introducer** because the fault was logged late, after a later commit re-touched
   the line. Mitigation: the rule applies to a candidate's own date only, and the true introducer predates any
   logging by construction. The real-data break test counts how many hand-accepted introducers it would drop.
2. **Cosmetic recursion walks past the real introducer** when the change it reads as cosmetic was semantic (a
   quote style inside a regular expression). Mitigation: only whitespace, comment-only and quote-only changes
   count as cosmetic. The simulation plants a semantic change that looks cosmetic (the near-miss kind).
3. **A bulk top is accepted blindly by the next hand-check.** Mitigation: BULK_BLOCKED requires the line-match
   evidence to be shown, and the case enters only through a recorded hand-check, as today.
4. **The deferral marker matches a commit that also introduced the fault** (it keeps the fault AND adds to it).
   Mitigation: a deferral excludes only when the marker names THIS fault's id. The simulation plants a deferral
   commit that also adds a new faulty line.

## 6. The rules (the method, `role_cases.szz_robust`)

1. **Blame through moves.** `git blame -w -M -C -C` (RA-SZZ's concern, git's own copy detection).
2. **Cosmetic recursion** (AG-SZZ). When the blamed commit replaced a line whose normalised form (whitespace,
   a trailing comment and quote characters removed) equals the blamed line's, re-blame at its parent. Depth cap 5.
3. **LATE.** A candidate committed after the fault's logging date (the first vault commit carrying the row) is
   excluded, with its reason recorded.
4. **DEFERRED.** A candidate whose message names this fault's id beside a deferral word (pending, defer, kept,
   keep, deliberately, until) is excluded, with its reason recorded.
5. **NAMED.** A commit id written in the fault row's own text that is one of the candidates is ranked first and
   marked NAMED.
6. **Bulk is flagged, never dropped.** A bulk candidate stays in the ranked list. When it holds the most blamed
   lines, the case is BULK_BLOCKED: a person reads it, never a silent second choice.
7. **Line-match on every attribution.** The attributed commit's own diff must ADD the normalised text of every
   removed line blamed on it. A failure demotes the case to HAND_CHECK with the reason.
8. **Status.** NO_REMOVAL, NONE (nothing left after the exclusions), SINGLE (one candidate, line-match
   verified), NAMED (as 5, line-match verified), BULK_BLOCKED, or HAND_CHECK.

## 7. Pre-registration (fixed before the gate's first run)

Gate `scripts/mc_cl616_robust_szz.py`. Planted repositories, seeds 6161 (fixed) and 6162 (fresh), 12 cases per
kind. The kinds are: CLEAN; BULK (the introducer changes 21 files); DEFER (a later commit re-writes the faulty
line, message "pending CL-n", after the logging date); DEFER_AND_ADD (the deferral also adds a new faulty line
the fix removes); COSMETIC (a later quote or comment re-touch); NEAR_MISS (a later quote change inside a string
that changes behaviour, so it IS the introducer); MOVE (the function moves file); LATE (a partial fix after
logging); NAMED (the row names the introducer); TWO_AUTHOR (two commits each write half the faulty lines,
with no truth for one introducer).

"Automatic" means SINGLE or NAMED for the robust method, and SINGLE for the as-built `szz`.

- **S1, precision.** The robust method's automatic attributions have pooled precision of at least 0.95, with a
  Wilson 95% lower bound of at least 0.90, on both seeds.
- **S2, materiality.** The robust method's pooled precision exceeds the as-built method's by more than 4
  standard errors of the difference. Otherwise the improvement is reported as not material.
- **S3, no hidden loss.** On every kind with one true introducer, the robust method's CORRECT automatic
  attributions are at least the as-built's, minus 1 case.
- **S4, abstention.** On TWO_AUTHOR the robust method makes no automatic attribution.
- **S5, the real cases.** On the 4 spot-checked ids, the robust method never attributes CL-403 to edd65fbd, and
  agrees with the 3 that held or abstains. Over the 50 hand-checked cases, every disagreement with the
  hand-check is listed by id and reason.
- **S6, break test of each rule.** In the simulation, the number of true introducers each rule excludes or
  demotes is reported by kind. Any rule that excludes a true introducer on a kind where it should not, outside
  DEFER_AND_ADD (pre-mortem 4, expected), FAILS. On the real cases, the number of hand-accepted introducers each
  rule excludes is reported.

**The fresh spot-check** is drawn after the re-derivation: 8 ids from the cases the robust method attributes
(automatic, plus BULK_BLOCKED and HAND_CHECK with a recorded hand-check), seed **61612**, by
`random.Random(61612).sample(sorted(ids), 8)`.

A clause passes only as written. A failed clause is reported failed, not re-worded.

## 8. Results, and two amendments the real-data break test forced (written after the gate's first run)

**Run 1, as pre-registered** (`artifacts/cl616_robust_szz/run1_pre_amendment/`). Every clause HOLDS on both seeds:
- **S1:** robust precision 96 of 96, Wilson lower bound 0.962.
- **S2:** the as-built method scores 24 of 84 (0.286), so the gap is 14.5 standard errors.
- **S3:** the robust method is correct on every kind with one true introducer.
- **S4:** TWO_AUTHOR is never attributed.
- **S6:** no true introducer is excluded.
- **S5:** on the real cases, CL-403 reads BULK_BLOCKED with 6763ef7b on top, line-match verified. edd65fbd and 6f199556 are walked past as LATE.

Two fixes to the planter and the method came before the first complete run; neither moves a criterion.
(1) The planted functions were lengthened, because `git blame -C` needs a moved block of 40 alphanumeric
characters (git's documented default).
(2) `_blame_lines` blames BLAME_CONTEXT = 5 lines either side of each removed line and keeps only the asked
line's answer. Asked about one line, copy detection sees a one-line chunk and never follows a short line
through a move. That holds for real code, not only the toy.

**The real-data break test then failed two rules, and both are amended.**
- **A1. NAMED cannot be made honest.** A row names a commit as evidence ("landed at", "measured at", "(commit
  X)") as often as it names the cause: 3 of the 13 NAMED readings (CL-450, CL-577, CL-625) were commits the
  hand-check had rejected as introducers. A cue-word list fitted to these same rows would be a hindsight
  label. So a named commit now RANKS FIRST and never attributes on its own authority. The pre-registered
  NAMED status is removed, and the NAMED kind now reads HAND_CHECK.
- **A2. Blame only the named module.** CL-560's SINGLE attribution rested on lines the fix removed outside
  the module its row names. The hand-check's reason: *"the fault is in release_gates; the fix's removed lines
  are test_select's"*. `szz_robust` now blames only removed lines in the row's Where modules, and a fix that
  removes nothing there reads NO_REMOVAL.
- **Both were found on the same real cases they now read**, which is a hindsight risk. The fresh spot-check
  below is their out-of-sample test.

**Run 2, with the amendments** (`artifacts/cl616_robust_szz/mc_6161.json`, `mc_6162.json`, `real_6161.json`).
Every clause HOLDS on both seeds:
- **S1:** 84 of 84, Wilson lower bound 0.956.
- **S2:** 14.5 standard errors.
- **S3, S4 and S6** hold.
- **S5:** CL-589 now reads SINGLE 110bc400 and CL-590 SINGLE dff146e4, the introducers Hussain verified.
  CL-617 abstains (HAND_CHECK), and CL-403 is BULK_BLOCKED on 6763ef7b.

**Real cases, run 2.** 93 cases read: 42 SINGLE, 24 BULK_BLOCKED, 18 HAND_CHECK, 8 NO_REMOVAL, 1 NONE.

**S6 on real cases, per rule.**
- LATE excluded 11 commits. The ONLY hand-accepted introducer among them is edd65fbd, the one Hussain's
  spot-check refuted.
- DEFERRED excluded none. A deferral that names the fault's id comes after the id exists, so LATE catches
  it first. DEFERRED stays as the backstop for a deferral written between the id's issue and the row's
  vault commit.
- Six cases walked past at least one commit.

**What the method still misses (stated, not hidden).**
- A fault whose cause is an ABSENCE has no introducing change (Rodríguez-Pérez 2020). The method reads it
  NONE or NO_REMOVAL only when the fix removes nothing in the module the row names. A fix that rewrites
  surrounding code still yields a candidate. The hand-check and the spot-check are the guard.
- The simulation's worlds differ between seeds only in constants and order, so seed 6162 repeats 6161's
  numbers exactly. It shows the result is not an accident of one draw of constants, not that it holds across
  different histories.

## 9. The re-derivation and the fresh spot-check (step 5)

`scripts/run_robust_szz_rederive.py --on 2026-11-12`, writing
`artifacts/cl616_robust_szz/reviewer_cases_robust_2026-11-12.json` through `role_cases.robust_reviewer_set`.

- **ADMITTED 41:** 37 automatic (SINGLE, line-match verified, no prior hand-check against it) and 4 where the
  prior hand-check named the robust top candidate.
- **HELD 43**, each needing a NEW hand-check: 24 BULK_BLOCKED, 14 HAND_CHECK, and 5 SINGLE cases a prior
  hand-check had rejected.
- **OUT 9.**
- **34 distinct introducing commits** in the reviewer set (38 before).
- **The fresh spot-check, seed 61612 as pre-registered:** CL-542 (98c35a96), CL-590 (dff146e4), CL-435
  (83ce489c), CL-245 (b7ff7f92), CL-471 (35e0f1c5), CL-431 (aa920f55), CL-436 (7372335b, hand agrees),
  CL-583 (650adf9e, hand agrees). CL-590 was in the first spot-check as well; the draw is kept as
  pre-registered and not redrawn.
- The result is Hussain's.
