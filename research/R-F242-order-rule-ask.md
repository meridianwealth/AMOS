# R-F242 — the register's order rule: which row does a named row HOLD? (CL-902, second half; ask R-CL902-2)

Session A1, worktree wt-A1, 2026-11-20 (date -u). Cluster F242-REGISTER-ORDER-STARTABLE-BLOCKER, row CL-902. The first half of the row, naming a declared cycle, is built (89ef7ccc, `research/R-F242-register-order-cycle-naming.md`). This note is the half that is Hussain's: it moves the Order column his dispatch reads and the `frees` figure his rulings sitting shows.

**Nothing is changed by this note.** `tools/register_order.py` `ready` and `blockers_of`, and every register cell, stay as they are until he rules.

All four steps are on the record, each in its own commit (2026-11-20); the order is given under the results.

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

## Step 3: the options refined, and the recommendation

Written from steps 1 and 2 only, before any pre-registration and before any simulation code exists.

**Dropped, each for a break measured in step 1.**

- **C1, the first sentence declares.** Today it is B, plus it drops ids from the later sentences of blocked cells, and it rests on finding a sentence end in cells full of "addendum 672." and file names. It buys nothing B does not.
- **C2, a marker word declares.** 3 edges declared, 3 of 3 mentions by their own words. Step 2 agrees: even a trained model types "Block" links at F1 0.41 to 0.70.
- **C3, a fixed token alone.** It drops every blocked cell's ids on day one and silences `--freed` until 14 cells are reworded by their owners. D keeps its one strength without that cost.
- **B, the literal wins, alone.** D is B cell for cell on today's register and differs only where B is broken: under B a not-blocked cell cannot declare a blocker at all.

**Carried to step 4: T, A and D.** T is today and is the baseline. No option was added in this step, so nothing goes back to step 1.

**THE RECOMMENDATION: D.** A cell that opens with a not-blocked literal declares no blocker by its prose. A cell that does not is read as today. In either, an id after `BLOCKED-BY:` is a declared blocker. A row is ready when it names no live declared row.

**Why, from steps 1 and 2.**

1. The whole live graph is 5 edges, and by their own words all 5 are mentions (step 1). Today those mentions do two things nobody chose: they put the five mentioned rows at Order positions 1 to 5, a tier 3 row among them, and they leave the order test one appended word from red. A keeps both and adds a third, holding 5 rows whose cells say nothing blocks them, against `tools/register.py --startable`, which lists all 5.
2. Every tool read in step 2 takes a blocker from a typed field and never from prose (grade B, three tools). The one peer-reviewed measurement of inferring a blocking type from text is moderate at best (grade A, not replicated). T and A are inference from prose with no model at all.
3. D follows each cell's own first word, which is what `ready` already does and what a session reading the cell does.
4. On the register's own history the order test fails on 0 of 400 commits under D, against 94 under T and A.

**What D costs, and it is not small.**

1. 40 of 46 Order cells move on the day it is adopted, and 93 of 1,035 pairs of rows swap. The assistant would regenerate the column once. My reading is that this is the correction and not a side effect, because what moves is the five mentioned rows falling back to where their tier puts them. That reading is mine.
2. Two rows lose "frees 1" at Hussain's sitting: L32 and X17.
3. D's protection for a real blocker in a not-blocked cell is a token someone has to type. Step 2's other-way source says hand-entered links go missing. On our register the case has never occurred (0 of 32 cells), so the size of this risk is unmeasured. Step 4 simulates it at the worst case, where nobody ever types the token.
4. The register's own conventions would need one sentence saying how a blocker is declared. That text is in the vault and is not mine to write.

**What would make me recommend A instead.** If real blockers in not-blocked cells were commoner than mentions, A's false holds would cost less than D's missed blockers. On the stores it is 0 real against 5 mentions in 32 cells. Step 4 finds the rate at which the two cross.

**What is fixed here, before the pre-registration, so it cannot be chosen with a result in view.**

- The harm counted is the sum of two errors per register, with equal weight, chosen a priori because nothing on the stores prices one against the other: a MISSED BLOCKER (a row ordered before a row that really blocks it) and a FALSE HOLD (a row not ready at the start although nothing real blocks it). Weights of 2 to 1 each way are reported and do not gate.
- Every criterion is read POOLED over all registers of a world, per seed, and must hold on every seed. Not per register.
- The stores' rates the worlds use: a mention of a live row in a not-blocked cell, 5 of 32 (derived from data, step 1). A real blocker in a not-blocked cell, 0 of 32 on the stores; the world uses 3 of 32, the rule-of-three upper bound for zero events in 32, chosen a priori as the case least kind to D.
- The share of real blockers a writer marks with the token is unknown. Three values are run, 0, 0.5 and 0.9, chosen a priori, and the deciding criterion is read at 0.

**If Hussain rules D, what is built (not before):** `blockers_of` and `ready` in `tools/register_order.py`, their tests, the tool's docstring, and one planter. The assistant runs the regeneration. CL-928 (one-digit handles) is a separate row in this cluster and is built on its own. **If he rules A:** `ready` loses its literal clause, 0 cells move, and the five cells are his or their owners' to reword. **If he rules neither:** today stands, with the cycle now named (89ef7ccc).

## Step 4: pre-registration (written before the gate or any run of it)

No gate code exists when this is committed. `scripts/mc_f242_order_rule.py` is committed alone after it, unrun, and its results in a third commit. Nothing below has been run. Step 1's script `research/measure_f242_order_rule.py` read the stores; it draws no world and scores no criterion. This changes no rule in `tools/register_order.py` and no register cell.

**What the gate is.** Seeded worlds of registers in which the TRUTH is known: which rows really block which, and which ids in a cell are only mentions. Each of T, A and D reads the same cells through the SHIPPED planner (`tools.register_order.plan`, with only `ready` and `blockers_of` swapped), and is scored against the truth.

**A world's register.** 46 live rows, 32 opening with a not-blocked literal and 14 not, the live register's shape at f08e0ea (derived from data, step 1). Tiers 1 to 3 and six workstreams drawn evenly (chosen a priori; the order's tie-breaks must be exercised and nothing rests on their mix). The real blocker graph is drawn acyclic.

- A not-blocked cell MENTIONS a live row that does not block it with probability m = 5/32 (derived from data, step 1).
- A not-blocked cell has a REAL live blocker with probability q. The stores' world uses q = 3/32, the rule-of-three upper bound on 0 events in 32 (chosen a priori as the case least kind to D).
- A writer marks a real blocker in a not-blocked cell with the token with probability u, and otherwise writes it as prose. u is 0, 0.5 or 0.9 (chosen a priori; unmeasured on the stores).
- A blocked cell names a real live blocker with probability 0.5 (chosen a priori: the stores show 0 of 14, which would leave that path unexercised) and mentions a live non-blocker with probability m.

**What is scored, per register and option.**

- MISSED BLOCKERS: pairs (row, a row that really blocks it) with the row ordered first.
- FALSE HOLDS: rows not ready at the start that nothing real blocks.
- HARM: missed blockers plus false holds, equal weights (fixed in step 3).
- ORDER TEST FAILS: the option's own declared graph has a row ordered before a live row it declares.
- HEAD TAKEN BY MENTIONS: of the first five positions, how many are rows that really block nothing.

**The criteria, each read pooled over the 2,000 registers of a world, per seed. All must hold on every seed.**

- K1. In every world, D has 0 false holds among rows whose cell opens with a not-blocked literal and carries no token.
- K2. In the stores' world (q = 3/32) at u = 0, the share of registers where the order test fails is above 0 under T, and under D it is no higher than under A.
- K3, THE DECIDING ONE. In the stores' world at u = 0, the worst case for D, pooled HARM under D is strictly below pooled HARM under A.
- K4. In the stores' world, D's pooled missed blockers at u = 0.9 are strictly below those at u = 0. The token has to do something.
- K5. In the stores' world at u = 0, the mean HEAD TAKEN BY MENTIONS under D is strictly below that under A and under T.
- K6, the gate's own power. With q swept over 0, 3/32, 5/32, 8/32 and 16/32 at u = 0: D's harm is below A's at 0 and at 3/32, and A's harm is below D's at 16/32. A gate that cannot prefer A anywhere cannot be trusted when it prefers D. The first q in the sweep at which A's harm is at or below D's is REPORTED as the crossing; my prediction, written now, is 8/32 or 16/32.

**Plants, each RED on its own criterion and nowhere required to be red elsewhere.**

- `d_reads_prose`: D reads prose ids in not-blocked cells. K1.
- `no_token`: D ignores the token. K4.
- `a_is_d`: A is given D's rules. K3 (the strict inequality) and K6 (A never wins).

**Seeds.** Fixed 20261120 and 902. One fresh seed drawn from the operating system at the run, printed and written into its record.

**Decision fixed now.**

- All six GREEN on the three seeds, all three plants RED: the ask is presented with D recommended.
- K3 fails on any seed: the recommendation of D is WITHDRAWN in the results, and the ask is presented with the figures and no option recommended above A.
- K6's A-wins leg fails: the gate has no power to prefer A; said in the results, and K3 is then not offered as support for D.
- Any other K fails: reported as it fell; the criterion is not reworded and the worlds are not redrawn.
- A plant reads GREEN: the gate has no power on that criterion; said, and the ask is not presented on it.
- The 2 to 1 weightings each way and the u = 0.5 world are reported and gate nothing.

**What would make this wrong, written first.**

1. The worlds are mine. The truth in them is drawn independently of how a cell is worded; on a real register a writer who knows a row is blocked may be likelier to say so in the opening words, which favours D beyond what is simulated, or to bury it, which favours A.
2. Equal weights for a missed blocker and a false hold are a choice. A missed blocker sends a session to work that cannot finish; a false hold delays work that could start. Nothing on the stores prices them.
3. m and q come from 32 cells, and q from zero events. The crossing K6 reports is the honest summary: it says how common real blockers in not-blocked cells must be before A is the better rule.
4. The gate proves which rule orders rows better in drawn worlds. It cannot show that sessions will type the token, nor that the 40 cells that move on adoption move to a better place on the real register; that rests on step 1's five cells.

## Step 4 results against the pre-registration at 8e66c64f

**Order on the record.** Step 1 at d989206e and, for option D, 1220a651; step 2 at 27b34850; step 3 with the recommendation at 1c6ebc1a; the pre-registration at 8e66c64f; the gate alone at 8741d14f (blob 6035a462), unrun when committed and not edited since; this commit carries the records and these results. Nothing in `tools/register_order.py` or the register is changed.

**Simulation, `scripts/mc_f242_order_rule.py`.** GREEN, 6 of 6, on fixed seeds 20261120 and 902 and on fresh seed 447371 (drawn from the operating system at the run). Records `artifacts/f242_order_rule/gate_seed20261120.json`, `gate_seed902.json`, `gate_seed447371.json`. Every figure below is pooled over 2,000 registers; the three seeds are given in that order.

| Criterion | Result | The figures |
|---|---|---|
| K1 | holds | D's false holds among not-blocked cells with no token: 0 in all 8 worlds, on all 3 seeds |
| K2 | holds | registers where the order test fails, stores' world, nobody typing the token: T 1,294 / 1,295 / 1,319; A 123 / 100 / 100; D 14 / 7 / 19 |
| K3, the deciding one | holds | harm under D 4,892 / 4,950 / 4,890 against A 11,365 / 11,300 / 11,422 |
| K4 | holds | D's missed blockers with the token used 9 times in 10: 277 / 277 / 306, against 2,600 / 2,717 / 2,639 with it never used |
| K5 | holds | of the first five positions, rows that really block nothing: D 1.06 / 1.05 / 1.06; T 1.50 / 1.50 / 1.50; A 1.59 / 1.60 / 1.58 |
| K6, the gate's power | holds | D below A where real blockers in not-blocked cells are absent or at 3 in 32; A below D at 16 in 32 (A 7,664 / 7,881 / 7,860 against D 16,230 / 16,165 / 16,184) |

The crossing K6 reports is at 16 in 32, the last point of the sweep; at 8 in 32 D is still below A (9,298 against 10,126 on the first seed). My prediction was 8 or 16 in 32. So A becomes the better rule only when between a quarter and a half of not-blocked cells hide a real blocker. On the stores it is 0 of 32.

**Plants, on both fixed seeds, each RED on its own criterion.** `d_reads_prose`: K1 red (and K3, K4, K5, K6, not required). `no_token`: K4 red, the other five green. `a_is_d`: K3 and K6 red (and K5). No plant read GREEN.

**Reported, gating nothing, as pre-registered.** With a missed blocker counted twice: D 7,492 against A 11,453 (first seed). With a false hold counted twice: D 7,184 against A 22,642. With the token used half the time: D's harm 3,541 against A's 11,365. D is below A under each.

**A FINDING THE PRE-REGISTRATION DID NOT ASK FOR, and it cuts against D.** T was the baseline and no criterion compared its harm with D's. The records show it:

| Stores' world, first seed | Harm | Missed blockers | False holds | Order test fails (of 2,000) |
|---|---|---|---|---|
| T, today | 2,992 | 700 | 2,292 | 1,294 |
| D, token never used | 4,892 | 2,600 | 2,292 | 14 |
| D, token used half the time | 3,541 | 1,249 | 2,292 | 20 |
| D, token used 9 times in 10 | 2,569 | 277 | 2,292 | 24 |
| A | 11,365 | 88 | 11,277 | 123 |

Today's rule has LOWER harm than D unless most real blockers carry the token. The reason is in the planner: T never holds a not-blocked row, but it still counts every named row for "unblock first", so a blocker written in prose is usually ordered ahead of the row it blocks. T treats a name as a soft preference. Where no not-blocked cell hides a real blocker (the stores' own rate, 0 of 32) T and D tie exactly: 2,349 each on the first seed.

What T pays for that is the defect this row logs: its own order test fails on about 65 registers in 100 in these worlds, and mentions take more of the head (1.50 against 1.06).

This comparison was not pre-registered, so it is reported as an observation and does not gate. It is stated here because leaving it out would make D look better than the records show.

**What it means for the choice, in plain terms.**

- A is the worst rule of the three on every figure but missed blockers. Not recommended.
- D is the pre-registered recommendation and met every criterion. It makes the order test true by construction and stops prose steering the head of the order. Its price is 40 Order cells moving on adoption, and real blockers in not-blocked cells being missed unless typed with the token.
- A third route exists that this ask did not test and cannot take: keep today's ordering and change the ORDER TEST so it checks only rows that are actually held. On the simulation's harm figure that route would score as T does. It moves 0 Order cells. But it changes a check, and by this estate's rule a check is changed only through its own route with its own evidence, never in the same act as a build (R3; §46.3). It also leaves the five mentioned rows at positions 1 to 5. If Hussain wants it weighed, it is a separate ask with its own four steps.

**The recommendation after the results: D, as pre-registered, with the finding above stated beside it.** The decision rule fixed before the run says all six green presents D as recommended, and I hold to it. My own weighing, labelled as mine: on the stores no not-blocked cell hides a real blocker, so D and today tie on harm there, and D alone fixes the two things step 1 measured on the real register, the test one word from red and a tier 3 row standing fifth on a comparison. If Hussain puts more weight on the simulated harm at the pessimistic rate than on those two, the third route is the one to open, and A is not.

**Agreement:** the store leg (5 of 5 live edges are mentions, and they set positions 1 to 5), the research leg (every tool read takes a blocker from a typed field; inferring one from text is moderate at best) and the simulation leg (D below A on every criterion, on three seeds) agree that A is wrong and that prose should not bind. **Where they disagree:** the simulation says today's soft reading of prose protects real blockers better than D does when nobody types the token, which neither the stores (no such blocker exists there) nor the research (no source measures it) can confirm or deny; and the research's other-way source says hand-typed links go missing, which is exactly the condition under which the simulation favours today over D.

**Measured on this tree / derived from data:** step 1's tables, from vault `05-build/open-items.md` at f08e0ea and 3afcd77, records `artifacts/f242_order_rule/step1_run1.json` to `step1_run3.json`.

**Limits, carried from the pre-registration.** The worlds are mine; the weights are a choice; the rates come from 32 cells and one of them from zero events; the gate cannot show that sessions will type a token.

## The ask, R-CL902-2

Which rule does the register's order generator apply to a `Blocked on` cell that opens with a not-blocked literal and names a live row?

- **D (recommended).** The literal wins; a blocker in any cell can be declared with `BLOCKED-BY:`. 40 of 46 Order cells move once; L32 and X17 lose "frees 1" at the sitting.
- **A.** A named live row holds, whatever the literal says. 0 cells move; 5 rows are held on mentions.
- **Neither.** Today stands, with a declared cycle now named (89ef7ccc). The order test stays one appended word from red. The third route above can then be opened as its own ask.
