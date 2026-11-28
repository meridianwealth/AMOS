# R-CL646 — two routing lines at session start (F154, CL-646)

Session A6, worktree wt-A6, 2026-11-11. Handed by amos-assistant on Hussain's "yes" to giving A6 the routing fix.

## Route (R4)

The defect claim: a fresh session is never told to start a build with the method skill, nor that its asks of Hussain go to amos-assistant.
FILE `tools/hooks/session_start.py`, QUOTE (before this build): `parts += CQ.route_lines(session, _LR.live_root(cwd))   # F140 / CL-599: the route, from the system`. That is the only routing the hook printed to an engineering session. `close_queue.ENGINEERING_ROUTE` holds the close route, the close's result and the CL-593 line, and nothing about the method or the ask route.
Step 1 (our own data) answered: the hook's output for a fresh session A9 on this tree, measured at c2ed46ae, is 9,500 characters with no line naming `/build-method` or amos-assistant as the door for asks. FIX_DRILL.md held no note of addendum 1134 (`grep -n 1134 FIX_DRILL.md` returned nothing). My own F152 hand-off left (a) as a LEFTOVER (addendum 1132).

## Differential

1. **The lines are missing from the hook** (the start text never carries them). Evidence that separates it: the measured output above.
2. **The lines exist but are cut by the budget.** `fit` cuts the tail at the budget, so a line placed after the rules could be lost. Ruled out: no such line exists anywhere in the hook's sources (`grep -rn "build-method" tools/hooks` empty before this build).
3. **The route reaches sessions another way** (a brief, CLAUDE.md). CLAUDE.md's 2026-10-15 correction names amos-assistant for provisionals only, not for every ask, and 1134 is newer than every CLAUDE.md pointer. Briefs do not survive a cleared tab (Hussain, 2026-11-09, quoted in FIX_DRILL.md's 2026-11-10 addition). So (1) stands.

## Gap (R3)

Missing: a start-time statement, printed by the system, of (a) the method skill and (b) addendum 1134's ask route. Today a session learns either only if amos-assistant's brief happens to say it. A fresh session that a person launches, or one cleared mid-programme, learns neither.
What the mechanism does that the check does not require: the lines are suppressed for amos-assistant, which IS the route, and they are placed before the standing rules, so a budget cut never reaches them. The check (a test that the lines appear) needs neither.

## Classification

None of the parking classes: no money, venue order, universe, compliance, amendment, append-only rewrite or external send, and no number in a decision path. The FIX_DRILL.md note is an append. The route is RULED (addendum 1134), so no ruling is raised.

## Pre-mortem

Assume this failed in a month. Possible causes:
- (i) The text grew past the cap and the lines were cut. Answered: they come before the rules, and `fit` drops section 28 clauses before it cuts the tail, which a test pins.
- (ii) A session read the ask line as permission to skip a HALT. Answered: the note says step 6 and the blank-bracket HALT are unchanged.
- (iii) The wording drifted between the hook and FIX_DRILL.md. Answered: the note names the constants and does not copy them.
- (iv) Every session now loses more of section 28. This one is TRUE and measured below. It is the price of the build.

## Research, graded

| Source | Grade | Finding |
|---|---|---|
| Claude Code hooks reference, SessionStart (as cited in the hook's own docstring, read 2026-10-28) | A (the vendor's specification of its product) | plain-text stdout becomes context; capped at 10,000 characters, beyond which it is saved to a file and replaced by a path and a preview |
| Addendum 940's reading (the hook's charter) | D (our own ruling record) | the text is clauses, never commands; a command-framed text can trip the model's injection defences. The two lines are worded as clauses |
| The other way: section 28's clauses are what a session must not miss (28.F binds its acts), and every added character costs them | D | the strongest argument against the build. Met by measurement: 28.F and 28.D, the last two in `DROP_ORDER`, are never dropped at the sizes measured |

## Reconciliation

Code: the hook prints only the close route. Vault and ledger: addendum 1134 rules the ask route, and CL-635's skill is the method's one reading. Research: the cap is the platform's. The three disagree only because the code is behind the ruling (an unbuilt intent, cause two of addendum 411's three). The build closes that gap.

## Measured on this tree

`tools/hooks/session_start.py` `compose`, in process, at wt-A6 over c2ed46ae; characters are the length of the start text:

| Session | Before | After |
|---|---|---|
| A9 (fresh, no hands) | 9,472, 28.G not shown | 9,597, 28.G and 28.E not shown |
| A6 (bound, two open hands) | 9,603, 28.G and 28.E | 9,634, 28.G, 28.E and 28.C |
| unnamed | 9,631, 28.G | 9,348, 28.G, 28.E and 28.C, every kept clause whole |
| amos-assistant | unchanged (no lines) | unchanged |

The lines are 161 and 276 characters.

**LEFTOVER found and fixed here.** The first after-run on the unnamed session read 9,774 characters and ended "cut at the hook's budget". `fit` judged the text to fit without the "clauses … not shown" notice it appends afterwards. 10,424 raw characters came to 9,680 after two clauses were dropped, and the notice pushed that past the 9,700 budget. The final cut then took the notice and the tail of 28.F, the clause the docstring says goes last and is never cut mid-sentence.

That defect predates this build (any text landing within the notice's length of the budget hit it). My lines made it fire. Fixed inside this diff: the notice is now counted before the text is said to fit. Plant `test_a_dropped_clause_notice_is_counted_before_the_text_is_said_to_fit`, which fails on HEAD's hook. Twin `test_twin_a_text_under_the_budget_carries_no_notice`.

## Break-test before adopting (addendum 411's seven)

Reused holdout, hindsight labels, small N, uncounted trials, cost differences: not applicable (no statistic, no decision path).
A settled ruling it re-opens: none. It prints 1134 and amends nothing; the note says HALT is unchanged.
An existing module it duplicates: none. `close_queue.ENGINEERING_ROUTE` is the close route and stays that, so the new lines sit in the hook beside it, not in it. The only other mention of these lines is the cluster's own definition in `tools/fold_clusters.py` and the fault registry.

## Agreement

**Agreement:** code, record and platform agree that the lines belong in the start text and that the budget is the constraint. They disagree only on cost: every added character is paid for in section 28 clauses, which 28.E and, for a session with open hands, 28.C now lose. Recorded rather than resolved: the remedy is a larger budget or shorter clauses, and both are outside this row.

*Dated addition, 2026-11-18 (session A6, F74 / CL-322; a restatement, not new research):* this note grades
its sources in a table whose grade sits in a later column, and `tools/r24_conformance.py` reads a grade only in a
table's FIRST column. The rows below copy this note's OWN grades, unchanged, each citing the line it restates.
No source is added and none is regraded.

| Grade | Source, as graded in this note |
|---|---|
| A | Claude Code hooks reference, SessionStart (as cited in the hook's own docstring, read 2026-10-28) (line 38) |
