# R-CL883 — the start hook calls a parked viewer a collision that the route does not refuse

Session A10, worktree wt-A10, 2026-11-20. F119-S28-RELEASE-FLOW, row CL-883 (K00:design), logged by
A1 at e7e78eba on amos-assistant's report. The companion of CL-767 (`research/R-CL767-parked-viewer.md`,
build b26aa65e, addendum 1315).

## 1. Route (R4)

The claim, with its file and quote: `tools/hooks/session_start.py` `collision_lines` counts every live
namesake, *"others = SI.namesakes(session, entries, besides=own[0] if own else None)"*, with no parked
filter, and prints *"NAME COLLISION: N other live session(s) also run as <name> ... close or /rename
one (CL-643, 28.F(iii))"*. The route, `adaptive_apex/governance/session_identity.py` `reading`, leaves
a parked viewer out: *"viewers = [] if o.parked else namesakes(o.name, entries, alive_f, besides=o,
parked=True)"*.

- Step 1 (our cached data): `~/.claude/sessions/*.json`, read 2026-11-20 13:50Z (section 5): 17 live
  entries, none parked. No live instance today; the row's 2026-11-19 measurement is the instance.
- Step 2 (the failing thing's own docstring): *"one line when ANOTHER live Claude Code session runs
  under this session's declared name (two windows, or two resumes, under one name)"*. Its subject is a
  second session, the same subject as the route's refusal.
- Step 4 (who consumes it): the operator and amos-assistant, who read the start text and act on it.
  On 2026-11-19 the line sent Hussain to close a terminal that blocked nothing (the row).
- Step 6 (the ledger): addendum 1315 (CL-767) changed the route only. Its FILES line names
  `session_identity.py` and the test, not the hook.

R4 clause (a): two owners of one question contradict each other. That IS the finding. The defect claim
survives.

## 2. Check what exists (S3, S4)

- `tools/capability_inventory.py --check namesake` returns `scripts/mc_cl643_session_identity.py` and
  `scripts/mc_cl767.py`, both gates over `reading`; neither reads the hook.
- Callers of `namesakes` (grep across `adaptive_apex/`, `scripts/`, `tools/`, `tests/`):
  `session_identity.reading` (three calls) and `tools/hooks/session_start.py:156`. Nothing else.
- Callers of `collision_lines`: `compose` only (session_start.py:253). Tests:
  `tests/test_session_start_hook.py` (two, neither with a parked entry).

## 3. Differential (step 4)

- **G-a. The counting rule has two copies.** CL-767 taught one (the route) about viewers; the hook
  keeps its own unfiltered call to `namesakes`. Prediction: with a parked entry beside an unparked
  actor, the hook names it and the route does not. Confirmed on HEAD by the plants (section 12).
- **G-b. The hook cannot see its own entry at start.** If the starting session's registry file were
  not yet written, `besides` is None and the hook would count ITSELF. Separated by the row's own
  measurement: the line named pid 14088 (the viewer), not 22324 (the actor). G-b is not the row's
  cause; the build still defines the case (twin "own entry not yet registered").
- **G-c. The route is wrong, not the hook.** If a viewer should count, the hook is right and CL-767
  is the defect. Separated by the record: CL-767's reading of addendum 1147 stands IN FORCE as built
  (amos-assistant, 2026-11-18, ledger 1324 RULINGS). Re-opening it here would re-open a settled
  reading (break-test item 6). G-c is rejected for this build; the exposure CL-767 carries is stated
  in section 7.

G-a stands.

## 4. Gap (R3)

**What is missing:** one owner of "who counts as another live session under this name". The rule
exists twice, and a fix to one copy (CL-767) left the other copy wrong.

**What the system does today in its absence:** the start text tells a session it collides when the
route lets it act, and names a viewer as something to close. A session or operator that learns the
line is false ignores the next true one.

## 5. Measured on our stores

- 2026-11-19 ~15:10Z (the row, session A1, wt-A1 at 325428af): bg A1 pid 22324; interactive A1 pid
  14088 with `parkedJobId` 025363e5. `live_reading('A1', refuse_namesakes=True)`: DETECTED, refusal
  None, *"1 terminal(s) named 'A1' parked on a background job (pid 14088 on job 025363e5): a viewer,
  not counted as a second session (CL-767)"*. `collision_lines` on the same registry named pid 14088.
- 2026-11-20 13:50Z (this build, `~/.claude/sessions/`): 18 files, 17 live, one unread
  (*"80652.json: bytes after its object, the object read"*). All 17 interactive, none parked, 17
  distinct declared names. Through HEAD and through the build alike: no collision line for any of
  them. The build changes nothing on today's registry.

## 6. Classification (step 6)

No money, venue order, universe, compliance, §51 or §46.3 amendment, append-only rewrite, external
send, or new number. It makes the hook READ the route's rule; it adds no reading of a ruling beyond
CL-767's, which is in force. No ruling is needed; no provisional is taken.

## 7. Pre-mortem (step 7)

"A month from now the fix has failed. Why?"

- **(i) A third reader copies the rule again.** The rule now lives in `counted_namesakes`, and both
  readers call it; its docstring names both. A new reader that calls `namesakes` directly repeats the
  defect. Mitigation: `test_the_hook_agrees_with_the_route_on_every_cell` fails on any divergence
  between the two readers that exist.
- **(ii) World K (CL-767 note §17, unresolved).** If a terminal that detaches KEEPS `parkedJobId` and
  then works, the route does not refuse the bg session, and the hook now names that terminal a viewer
  instead of a collision. That exposure is CL-767's, not new; the hook now shares it instead of
  contradicting the route. The terminal acting is still refused (twin 3), and the hook printed to that
  terminal still shows the collision (twin "the viewer itself starting").
- **(iii) The viewer line is read as a collision anyway.** It says *"not counted as a second session,
  nothing to close"*, and begins NAME VIEWER, not NAME COLLISION.
- **(iv) Budget.** One more line, only when a viewer exists; the start text's `fit` cuts from the
  tail, and the line sits where the collision line sat.

## 8. Research (step 8)

Fetched 2026-11-20 by a research-leg agent; quotes are verbatim from the pages named. The leg read
no store of ours (section 5 is the store leg).

| Grade | Source | Verbatim | Scope |
|---|---|---|---|
| A | (peer-reviewed, ICSE 2009; no replication found in this run) Juergens, Deissenboeck, Hummel, Wagner, "Do code clones matter?", abstract at arxiv.org/abs/1701.05472 | "inconsistent changes to clones are very frequent"; "identified a significant number of faults induced by such changes" | Clone groups in industrial and open code. The abstract gives no figure; the "107 faults" figure seen in a search summary is second-hand, unread, and NOT leaned on. |
| A | (peer-reviewed, WCRE 2006; argues the other way) Kapser & Godfrey, "'Cloning Considered Harmful' Considered Harmful", abstract at swag.uwaterloo.ca | "we have found several situations where code duplication seems to be a reasonable or even beneficial design option." | Deliberate cloning patterns whose copies are meant to diverge. Not two copies of one policy rule. |
| C | (a maxim from a book, read secondary) Hunt & Thomas, *The Pragmatic Programmer* (1999), via en.wikipedia.org/wiki/Don%27t_repeat_yourself | "Every piece of knowledge must have a single, unambiguous, authoritative representation within a system." | Knowledge, not text that looks alike. No measurement. |
| C | (practitioner interview; sells the book) Dave Thomas, artima.com "Orthogonality and the DRY Principle" | "at some point the two or three different representations will most likely fall out of step with each other." | Exactly this failure, asserted, not measured. |
| C | (argues the other way; Metz sells training and books) Sandi Metz, "The Wrong Abstraction", sandimetz.com | "duplication is far cheaper than the wrong abstraction"; "If you find yourself passing parameters and adding conditional paths through shared code, the abstraction is incorrect." | Shared code whose callers' needs differ. |

**Decided on A, shaped by the counter-sources.** Juergens et al. (A) say inconsistent change to
copies is frequent and faulty; this row is one such change. Kapser & Godfrey (A) and Metz (C) say
sharing is wrong when callers' needs DIVERGE. The test here is whether they do: the route and the
hook must give the SAME answer to the same question (R4 clause a), so the counter-sources' condition
does not hold. Metz's warning sign, conditionals added per caller, is checked in the build:
`counted_namesakes` has no caller-specific branch; the hook's only extra is the session-id filter it
already had, applied to both lists.

## 9. Reconciliation (step 9)

- **Code** (what runs): two counting rules, one with CL-767's viewer filter and one without.
- **Vault** (what was ruled): addendum 1147 refuses "two windows under one name"; CL-767's reading
  (a viewer is not a window doing work) is in force as built.
- **Research:** inconsistent changes to duplicated logic are a measured fault source (A); sharing is
  wrong only where callers diverge (A, against), which these two do not.

Why code and vault disagree: an unbuilt intent. CL-767's intent covered every reader of the question;
its build reached one.

## 10. Simulation leg (step 13)

No figure, threshold or policy moves; the hook takes the route's existing policy. The space is
exhaustively enumerable: actor kind (bg, interactive) x actor parked (no, yes) x other kind x other
parked = 16 cells, each a parametrised case of `test_the_hook_agrees_with_the_route_on_every_cell`,
asserting the hook's collision line exists exactly when the route refuses. There is no sampling to
Monte Carlo.

## 11. Build (step 17)

- `session_identity.counted_namesakes(name, entries, alive_f, *, actor)` returns `(viewers, others)`:
  CL-767's rule, moved out of `reading` without change. An actor not found reads as not parked.
- `reading` calls it.
- `collision_lines` calls it. It prints NAME COLLISION for `others` only, and a NAME VIEWER line
  naming each viewer with its parked job.

**What the mechanism does that the check does not require (R3):**

- one rule for both readers, so the next change to the rule reaches both (the check only asks that
  the hook stop naming the viewer);
- it still NAMES the viewer at start, with pid and job, so the operator sees it without being told to
  close it;
- it defines the start where the session's own file is not yet written.

## 12. Proof

- Plants on HEAD 4edd3ee3 (the test file alone): 8 failed, 17 passed. RED: the 3 plants, the
  viewer-naming twin, the unregistered-own twin, and the 3 agreement cells with an unparked actor and
  a parked interactive other. The healthy twins were green on HEAD.
- On the build: `tests/test_cl883_hook_parked_viewer.py` 25 passed; with
  `tests/test_cl767_parked_viewer.py`, `tests/test_session_identity.py` and
  `tests/test_session_start_hook.py`: 91 collected, 91 passed (the three files were 66 collected
  before, as at CL-767, and are unedited).
- Focused (`tools/suite_time.py focused --paths <the three paths> --run`, 13 files, the loop census
  added because `session_identity.py` is in a standing loop's reach), on the tree synced to 8e0e58e5's
  successor: focused: 375 collected, 375 passed. (A PermissionError printed by pytest's atexit temp-dir
  cleanup followed the summary; it is not a test outcome.)
- The live registry read through the build, 2026-11-20 ~13:55Z: no line for any of the 17 live
  sessions, as on HEAD.

## 13. Break-test (step 14)

- Reused holdout, hindsight labels, small N per cell, uncounted trials: there is no fitted figure;
  the 16 cells are exhaustive, not sampled.
- Cost differences: none (no trading cost path).
- A settled ruling it re-opens: none. It takes CL-767's in-force reading as given and does not
  extend it (G-c rejected for that reason).
- An existing module it duplicates: none. It REMOVES a duplicate; `counted_namesakes` sits beside
  `namesakes` in the module that owns the question.

**Agreement:** code, vault and research agree that one question needs one owner: the vault's rule
(CL-767) is applied, and the A-grade evidence says divergent copies are a fault source. They disagree
only in that the code disagreed with itself, which is the defect; the counter-sources' condition
(divergent callers) was checked and does not hold.
