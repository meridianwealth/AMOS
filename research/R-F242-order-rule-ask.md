# R-F242 — the register's order rule: which row does a named row HOLD? (CL-902, second half; ask R-CL902-2)

Session A1, worktree wt-A1, 2026-11-20 (date -u). Cluster F242-REGISTER-ORDER-STARTABLE-BLOCKER, row CL-902. The first half of the row, naming a declared cycle, is built (89ef7ccc, `research/R-F242-register-order-cycle-naming.md`). This note is the half that is Hussain's: it moves the Order column his dispatch reads and the `frees` figure his rulings sitting shows.

**Nothing is changed by this note.** `tools/register_order.py` `ready` and `blockers_of`, and every register cell, stay as they are until he rules.

**Four-step: step 2 of 4**

## The question

`tools/register_order.py` has two readings of one cell and they disagree.

- `ready`: *"return row.startable or not live_blockers.get(row.seq)"*. A cell that opens with a not-blocked literal ("nothing", "none", a dash) makes the row ready.
- `blockers_of`, by its docstring *"The rows this row DECLARES as holding it. Declared, not inferred"*, reads EVERY row id anywhere in the cell, and `analyse` records each as a blocker. The order test (`tests/test_register_order_is_derived.py` `test_a_row_comes_AFTER_every_live_row_it_declares_as_a_blocker`) reads those.

So a cell that says "nothing blocks it" and later names a live row is ready by one rule and blocked by the other. Which is it?

## Step 1: each option broken alone on our stores

**Method.** `research/measure_f242_order_rule.py`, read-only: each option is applied to an in-memory copy of the two rules and run on (i) the live vault register, (ii) a plant on the live bytes with no cycle (one live row id appended to the first-ordered row's cell: L01 gains " see X14"), (iii) the vault bytes of 2c59517e, on which the order test failed on 2026-11-20, and (iv) the register's own history, the newest 400 vault commits of the file since 2026-10-20. Derived from data: vault `05-build/open-items.md` at f08e0ea (276 rows, 46 live, 32 opening with a not-blocked literal), tree a59ce4ec. Records: `artifacts/f242_order_rule/step1_run1.json` (five options) and `step1_run2.json` (C3 added; the five agree between the two).

**The options.**

| | The rule it would put in the tool |
|---|---|
| T | today: ready on the literal OR on naming no live row; every id in the cell is a declared blocker |
| A | a named live row HOLDS, whatever the literal says; ids read anywhere, as today |
| B | the literal WINS: a cell that opens with a not-blocked literal declares no blocker; its ids are prose |
| C1 | the FIRST SENTENCE declares: only ids in the cell's first sentence are blockers |
| C2 | a MARKER WORD declares: only ids after "blocked on", "waits on", "needs", "after", "until" and four more, in the same sentence |
| C3 | a FIXED TOKEN declares: only ids after the literal `BLOCKED-BY:`; everything else is a mention |

**What each does, measured.**

| | Order cells that move (of 46) | Pairs of rows whose order flips (of 1,035) | Rows held at the start | Live edges in the graph | The plant: declared / held / order test fails | Bytes 2c59517e: order test fails / cycle | History: commits where the order test fails (of 400) | Sitting `frees` figures that change |
|---|---|---|---|---|---|---|---|---|
| T | 0 | 0 | 0 | 5 | yes / no / **FAILS** | fails / L28 and L32 | 94 | 0 |
| A | 0 | 0 | 5 | 5 | yes / yes / passes | fails / L28 and L32 | 94 | 0 |
| B | 40 | 93 | 0 | 0 | no / no / passes | passes / none | 0 | 2 (L32 and X17, 1 to 0) |
| C1 | 40 | not measured | 0 | 0 | no / no / passes | passes / none | 0 | 2 |
| C2 | 25 | 32 | 3 | 3 | no / no / passes | passes / none | 0 | 1 (L32) |
| C3 | 40 | not measured | 0 | 0 | no / no / passes | passes / none | 0 | 2 |

All 94 failing commits are one event: `L28 -> L32 -> L28`, from vault f3d4271 to 2c59517. No commit in the 400 fails without a declared cycle, under any option.

**The fact every option has to answer.** The live register has 5 live edges, and all 5 come from cells that open with a not-blocked literal. The 14 live rows that do NOT open with one name 7 distinct rows between them, every one settled. So today no row on the register is held by a declared live blocker, and the five edges below are the whole graph:

| Row | Names | The words around the name | Reading |
|---|---|---|---|
| Y07 | X17 | "the second-largest cost lever after `X17`, and it compounds with it" | a comparison |
| L04 | L31 | "(a) is BUILT SINCE by L31 CR-TRUSTED-PREFIX (addendum 648 ..." | work L31 already did |
| L09 | L01 | "its own act with its own before-and-after, on the L01/L02 precedent" | a precedent |
| L14 | I51 | "(e) CL-92's two unreached parts, on I51" | where other work lives |
| L28 | L32 | "(b) DONE SINCE: CL-140 was folded as CR-HOLDOUT-DISCIPLINE (addendum 649, 63f614e)" | work L32 already did |

The readings in the last column are mine, from the words quoted; the full cells are in the record under `named_ids`. By those readings none of the five is a blocker.

**And those five mentions set the head of the build order.** Rule 1 of the tool is "unblock first": a row other rows name goes ahead of them. Today's first five positions are L01, L32, L31, I51, X17, exactly the five rows named above. X17 is a tier 3 row owned by Hussain; it stands fifth of 46 because Y07's cell compares a cost to it. Under B it stands 40th; L31 goes 3rd to 30th, I51 4th to 24th, L32 2nd to 10th, L01 1st to 3rd.

**Each option's breaks.**

**T, today.**
1. The plant is declared and not held, and the order test fails. This is the defect CL-902 logs: one appended word reddens a shared test.
2. It cannot tell a mention from a blocker in either direction.

**A, a named live row holds.**
1. It holds 5 rows (L04, L09, L14, L28, Y07) behind rows their cells only mention. Each of those cells opens by saying nothing blocks it.
2. It creates a third disagreement. `tools/register.py --startable` lists a row on its literal alone (`_is_startable`); all 5 held rows are on that list. A session reading "startable now" and a session reading the Order would be told opposite things.
3. It does not cure the one real event: under A the 2c59517e bytes still fail the order test, on all 94 commits. A mutual mention becomes a deadlock that only the `Seq` fallback breaks. (Since 89ef7ccc the cycle is at least named.)
4. It keeps the head of the order set by prose.
5. Its strength, stated: it moves 0 cells today, and the plant is held and passes.

**B, the literal wins.**
1. 40 of 46 Order cells move and 93 of 1,035 pairs flip. The dispatcher's list changes on the day of adoption.
2. The graph goes to 0 live edges. "Unblock first" does nothing until some cell declares a blocker, and the order falls to tier, workstream, owner, `Seq`.
3. Two figures Hussain's sitting shows change: L32 and X17 each read "frees 1" today and would read 0.
4. A cell that opens "nothing" can no longer declare a blocker in its later words at all. On today's register no cell needs to (the table above). The plant's " see X14" is silently a mention.
5. Its strength, stated: the order test passes on every one of the 400 history commits and on the plant, and it follows each cell's own first word.

**C1, the first sentence declares.**
1. Today it is B: every not-blocked cell's first sentence carries no id. Same 40 cells.
2. It also drops ids from the later sentences of BLOCKED cells: 15 unblock counts change against B's 14.
3. It rests on finding the end of a sentence in cells that carry "addendum 672.", version numbers and file names. Not measured further; stated as a fragility.

**C2, a marker word declares.**
1. It declares 3 edges (Y07 to X17, L04 to L31, L09 to L01) and holds those 3 rows. By the quoted words all 3 are mentions: "lever **after** `X17`" is the plainest. On this register a marker word in English prose does not separate a blocker from a mention: 3 of 3 wrong.
2. It moves 25 cells for that result.
3. The marker list was chosen a priori from how blocked cells are worded; no list was tried and discarded.

**C3, a fixed token declares.**
1. 0 cells carry `BLOCKED-BY:` today, so on the day it is adopted it is B with every blocked cell's ids dropped as well: 40 cells move, 21 unblock counts change.
2. `--freed`, the report of rows blocked only on finished work, goes quiet until the 14 blocked cells are reworded. That is 14 register cell edits by the rows' owners, not by this tool.
3. It needs a writer-side check, or the token is one more convention a cell can miss. Not built, not measured.
4. Its strength, stated: it is the only option under which a cell can say "nothing blocks the research; BLOCKED-BY: X17 for the build" and be read correctly, and the only one where a mention can never become an edge.

**What step 1 does not settle.** Whether the five readings above are right is a judgement on five cells, and they are the entire evidence that prose is being read as blockers. Thirty-two not-blocked cells is a small register to rule on. The measurement cannot say how often a future cell will need to open "nothing" and still declare a blocker; it can only say none does today.

## Step 1, continued: option D broken alone on our stores

Added 2026-11-20, before any source is read and before any recommendation. B and C3 each fail where the other holds (B cannot declare a blocker in a not-blocked cell; C3 drops every blocked cell's ids on day one), so their combination is a candidate, and a candidate is broken on the stores before it is named in a recommendation.

**D, the literal wins AND a fixed token declares.** A cell that opens with a not-blocked literal declares no blocker by its prose. A cell that does not is read as today. In either kind of cell an id after `BLOCKED-BY:` is a declared blocker. A row is ready when it names no live declared row.

Same script, record `artifacts/f242_order_rule/step1_run3.json` (vault 3afcd77, tree d989206e; the six earlier options read the same as in run 2). A second plant was added for every option: the same row gains ` BLOCKED-BY: X14.` in place of ` see X14`.

| | Order cells that move | Rows held at the start | Live edges | Mention plant: declared / held / order test fails | Token plant: declared / held / order test fails | History: order test fails (of 400) | Sitting `frees` that change |
|---|---|---|---|---|---|---|---|
| T | 0 | 0 | 5 | yes / no / **FAILS** | yes / no / **FAILS** | 94 | 0 |
| A | 0 | 5 | 5 | yes / yes / passes | yes / yes / passes | 94 | 0 |
| B | 40 | 0 | 0 | no / no / passes | **no / no** / passes | 0 | 2 |
| C3 | 40 | 0 | 0 | no / no / passes | yes / yes / passes | 0 | 2 |
| D | 40 | 0 | 0 | no / no / passes | yes / yes / passes | 0 | 2 |

**D's breaks.**
1. On today's register D is B, cell for cell: the same 40 Order cells move, the same 14 unblock counts change, L32 and X17 lose "frees 1" at the sitting. Every cost of B on the day of adoption is a cost of D.
2. Its one difference from B cannot be seen on the stores: 0 cells carry the token, so the token leg is measured only on a plant.
3. A blocked cell is still read as today, so a mention inside a BLOCKED cell is still an edge. Measured: the 14 blocked live rows name 7 rows, all settled, so no such edge is live today. The exposure is real and currently empty.
4. Two ways to declare (wording a cell as blocked, or the token) is one more than one. Nothing checks a writer used the token when they meant a blocker.
5. Its strength, stated: against B, the token plant is declared and held (B reads it as prose and holds nothing); against C3, no blocked cell loses its ids and `--freed` keeps reporting; against A, no row is held on a mention.

## Step 2: the sources, fetched and quoted from full text

**How they were read, and the limit of it.** A research leg fetched each source's full-text page on 2026-11-20 (the two papers' PDFs could not be rendered, so the HTML renderings were read). A second, separate fetch then checked each quote against the page. "Twice" below means the second read found the words verbatim in the page text. "Once" means the second read reached that part of the page only through the fetch tool's extract, so the words rest on one reading. **Only quotes read twice are used in step 3.** Quotes read once are listed and marked NOT USED.

**What no source measures.** No study was found that measures the error of treating a bare id in free text as a blocking edge, which is the exact rule our tool applies today. Searched: missing or mistyped "blocks" links in Jira with precision and recall; requirement-dependency detection on tracker cross-references. Our own five cells (step 1) are the only measurement of that, and they are five.

| Grade | Source | The finding, quoted | Read | Scope and limit |
|---|---|---|---|---|
| A | Lüders, Pietz and Maalej, "Automated Detection of Typed Links in Issue Trackers", RE 2022, arXiv 2206.07182, read at ar5iv.labs.arxiv.org/html/2206.07182. Peer-reviewed, not replicated | III-A: "Overall, the model macro F1-score achieves 0.64 on a multi-class problem with a median of 7 classes per repository." III-B4: "Block links had a moderate performance with a standard deviation of 0.10 and macro F1-scored from 0.41 up to 0.70." and "Depend links' performance ranged from 0.19 to 0.75." | Twice | A BERT model on title and description, 15 public Jira repositories. It predicts the TYPE of a link already known to exist, not whether a mention is a link. The labels are the types people set, which the authors call noisy |
| A | Lüders, Bouraffa and Maalej, "Beyond Duplicates: Towards Understanding and Predicting Link Types in Issue Tracking Systems", MSR 2022, arXiv 2204.12893, read at ar5iv.labs.arxiv.org/html/2204.12893. Peer-reviewed, not replicated, same group as the row above | 3.1: "Our analysis shows that Relate is overall predominant with 35% of all links." | Twice | 607,208 links over 15 public Jira repositories. A count of how links are typed, not an error rate |
| B | Raatikainen, Motger, Lüders, Franch and others, "Improved management of issue dependencies in issue trackers of large collaborative projects", arXiv 2102.08485, read at ar5iv.labs.arxiv.org/html/2102.08485. A preprint whose peer-reviewed publication was not confirmed; the authors built the tool it evaluates | IV, Drawback 2: "Issue trackers require users to report dependencies among issues manually" | Twice | One company (Qt), interviews and counts. This is the source that argues the other way: explicit links go missing |
| B | GitHub Docs, "Creating issue dependencies", docs.github.com/en/issues/tracking-your-work-with-issues/using-issues/creating-issue-dependencies. The vendor's own documentation; it sells GitHub | "Issue dependencies let you define issues that are blocked by, or blocking, other work." | Twice | Describes a typed field. It does not say in words that a mention is not a dependency; that the two are separate mechanisms is my reading |
| B | Bugzilla documentation, "Understanding a Bug", bugzilla.readthedocs.io/en/latest/using/understanding.html. An open-source project's documentation; nothing sold | "If this bug cannot be fixed unless other bugs are fixed (depends on), or this bug stops other bugs being fixed (blocks), their numbers are recorded here." | Twice | Describes fields; says nothing about ids in comments |
| B | Org manual, "TODO dependencies", orgmode.org/manual/TODO-dependencies.html. An open-source project's documentation; nothing sold | "each of its TODO children is blocked until all earlier siblings are marked as done" (under the ORDERED property) | Twice | Blocking comes from a property and position, never from body text |
| B | **The other way.** Darif, Niu, Abdellatif, Briand and others, "Automating the Detection of Requirement Dependencies Using Large Language Models", arXiv 2602.22456, read at arxiv.org/html/2602.22456. A preprint, peer review not confirmed; two authors are in industry | Introduction: "high accuracy and F1 scores, averaging 87% and 86%, respectively, across all dependency classes" | Twice | 813 requirement pairs from three automotive systems; requirement text, not tracker cells; no "blocks" type. It says inference from text can be good enough |

**Read once, NOT USED to decide.**

- Lüders, Pietz and Maalej, V-B, that Relate links "are likely misused by stakeholders when they are uncertain". Once.
- Lüders, Bouraffa and Maalej, 4.2, "there exist a substantial amount of mislabeling and undiscovered links". Once, and it is the authors' reading, not a measured rate.
- Raatikainen and others, V-C and Table VI: reference detection by "searching for sub-strings consisting of a project acronym, a dash, and an integer", reported at precision 100.00% and recall 53.31% on 2,936 pairs. Once; the table row was not confirmed. It would not carry over in any case: the ground truth was pairs experts had marked as DUPLICATES, and the authors warn the figures "must be interpreted with this in mind".
- Darif and others, that annotator agreement was a Cohen's kappa of 0.43. Once.
- GNU Make manual, "Rule Introduction": "A prerequisite is a file that is used as input to create the target." Once, not checked a second time.

**Not opened, not cited as evidence.** Deshpande and others, RE 2020 (404). The journal extension of the RE 2022 paper (login wall). Valdivia-Garcia and Shihab on blocking bugs, MSR 2014 (search result only). The org-edna documentation (refused twice).

**What the sources say when set against step 1.**

1. Every tool read (GitHub, Bugzilla, Org) records a blocker in a typed field or property and nowhere reads one out of prose. That is the shape of C3 and of D's token, and the opposite of T and A. Grade B throughout: it is how the tools are built, not evidence that it works better.
2. Where a type must be inferred from text, a trained model reaches F1 from 0.41 to 0.70 on "Block" links (grade A, one study). Our rule is far cruder than that model, and step 1's C2 is a keyword version of the same idea: it was wrong on 3 of 3.
3. The other way has two legs. Explicit links go missing, because people must enter them by hand (Raatikainen, read twice; its 74% figure was read once and is not used). And a language model can infer requirement dependencies at 86% F1 in one domain (Darif). Both bear on C3 and D: a token nobody types protects nothing. Neither supports reading every id as a blocker.
4. **Disagreement between the legs, stated.** The research is about trackers with thousands of issues and many writers. Our register has 46 live rows and a handful of writers, all sessions under one drill. A missing-link rate measured at Qt does not transfer; whether our writers would use a token is unmeasured.
