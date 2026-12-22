# FIX DRILL — how every register row is built

**The one copy.** Ratified by Hussain 2026-10-05 (ledger addenda 585–587). The
handover (`HANDOVER_2026-10-05_fix_loop_agent.md`), the register's banner and
`CLAUDE.md` POINT here; none restates it. The tools enforce the steps marked
⛔ — `scripts/fix_loop.py` refuses the act when its artefact is missing — and
the checker audits the record nightly (`HC.fixloop.drill`), never your account.

The roles: ~~**the checker opens and closes rows** (nightly, from its own
detectors);~~ **the checker opens rows** (nightly, from its own detectors);
**you build, and you mark your row finished with its evidence**; **the checker
verifies afterwards and reopens** anything that does not hold; **a blind
reader** — a different session — checks your diagnosis. ~~You have no close
verb.~~ *(Struck 2026-10-09 — Hussain's ruling 2 in the "two register
conventions" note under ledger addendum 665, verbatim "2 is ratified": the
building session marks its row finished with its evidence; the nightly checker
verifies afterwards and reopens anything that does not hold. See step 22.)*

| # | Step | The artefact (⛔ = the tool refuses without it) |
|---|---|---|
| 1 | **TAKE** the top row of `scripts/fix_loop.py queue` — exposure order, one at a time | `fix_loop.py take ROW` |
| 2 | **ROUTE** the defect claim through R4's seven steps, in order | the note's **Route** section: the claim with its FILE and QUOTE, and the step that answered ⛔ |
| 3 | **CHECK WHAT EXISTS** | `tools/capability_inventory.py --check <term>` per noun; a newest-mtime Glob before any absence claim |
| 4 | **DIFFERENTIAL** — at least two candidate gaps and the evidence that separates them (premature closure is the commonest judgement error — Graber 2005) | the note's **Differential** section ⛔; `fix_loop.py diagnose ROW --klass K.. --locus PATH --gap TEXT --alt TEXT` ⛔ |
| 5 | **NAME THE GAP** (R3): what is missing, what the system does today in its absence | the note's **Gap** section ⛔ |
| 6 | **CLASSIFY** against the delegation interval — money, a venue order, the universe or compliance, a §51/§46.3 amendment, an append-only rewrite, an external send, or a NEW NUMBER in a decision path: **STOP, park the row for the sitting** | the note's **Classification** section ⛔ |
| 7 | **PRE-MORTEM** — "assume this fix failed in a month: why?" (prospective hindsight — Mitchell, Russo & Pennington 1989) | the note's **Pre-mortem** section ⛔ |
| 8 | **RESEARCH**, graded: primary sources first; **A** peer-reviewed and replicated · **B** practitioner-measured, self-published (say what they sell) · **C** marketing or anecdote · **E** worth pre-registering. At least one source that argues the other way. Decide on A, let B shape, never lean on C | `research/R-<row>-<slug>.md` with a graded source table ⛔ |
| 9 | **RECONCILE** code (what runs), vault (what was ruled) and research (what is known); where two disagree, say WHY | the note's **Reconciliation** section ⛔ |
| 10 | **MEASURE ON OUR STORES** | the note's own-measurement leg ("measured on this tree" / "derived from data", the store named) ⛔ |
| 11 | **CONTRACT** — before the fix, write what WILL go quiet, what must NOT move, and by when; the checker scores it at closure | `fix_loop.py contract ROW --quiet QID --unmoved QID --by DATE` ⛔ |
| 12 | **PLANT FIRST** — a RED plant (the fault) and a GREEN twin (same path, healthy), written before the fix; the plant run on HEAD and seen to fail | two test nodes |
| 13 | **SIMULATE** where a figure, threshold or policy moves: `scripts/mc_<slug>.py` with an `R24` literal, plants RED, healthy green, fixed AND fresh seed; then check it misses no scenario the research covered | the note's simulation leg ⛔ |
| 14 | **BREAK-TEST BEFORE ADOPTING**: reused holdout · hindsight labels · small N per cell · uncounted trials · cost differences · a settled ruling it re-opens · an existing module it duplicates. Fix what breaks; **drop the fix if it cannot be made honest** | the note |
| 15 | **TRIANGULATE** — where the three legs agree and, above all, where they DISAGREE | the note's `**Agreement:**` line ⛔ |
| 16 | **BLIND READ** — on the top quarter of the queue, and on every row while `HC.fixloop.drift` is AMBER, a different session reads `fix_loop.py pack ROW` (it carries no diagnosis) and names the gap from one assigned perspective — `consumer`, `store` or `ruling`; a disagreement takes a second reader; two disagreements send the row to the sitting | `fix_loop.py read ROW --reader ID --perspective P --klass K.. --locus PATH --gap TEXT` (the reader's verb) ⛔ |
| 17 | **BUILD THE GAP, NOT THE CHECK** (R3) — state what the mechanism does that the check does not require | the change |
| 18 | **PROVE** — `fix_loop.py prove ROW --plant N --twin N --note research/R-…md` RUNS both tests; `scripts/fix_blast.py` (nothing else moved); ~~the FULL suite, collected and passed recorded before and after~~ *(struck 2026-11-04, CL-554, Hussain's "yes" to `research/R-SUITE-TIME-modular-tests-one-runner.md` §4:)* the CLOSURE SET of `tools/suite_time.py` `select --base <your base> --run`, collected and passed recorded before and after, with the selector's version. The full suite is the nightly promotion's, on the committed head, and a failure there is attributed by ARCH-06 §28.D. You may still run the full suite; the drill no longer owes it | ⛔ refuses without 4, 11, a conforming note (2,4,5,6,7,9,10,13,15) and — where required — an agreeing blind read |
| 19 | **RECORD** — an addendum with `RULINGS:` and `FILES.` seams, `tools/verify_citations.py` PASS, the register row's cells, `tools/register_order.py --write` | the addendum |
| 20 | **COMMIT** — ~~explicit paths; the ledger staged WHOLE after proving the disk is a line superset of HEAD (CL-103); every check INSIDE the `&&` before `git commit` (a `grep -c` cannot be a gate: it exits 1 on zero)~~ *(struck 2026-10-09, ruling 3 under addendum 665:)* ONLY through `tools/safe_commit.py --session ID -F MSG <explicit paths>`, having claimed at build start with `tools/fold_claim.py claim`; a HEAD-plus-mine `--blob PATH=FILE --base SHA` for a file a peer also has uncommitted lines in; the ledger by naming `MILESTONE_LEDGER.md` with `--mine N` (the stager's CL-103 proof runs on the exact bytes committed). Never a plain `git commit`: `HC.governance.commit_route` names every commit without the route's trailer | the commit, carrying `Commit-Route: safe_commit` |
| 21 | **LINK** | `fix_loop.py record ROW --commit SHA --addendum N` ⛔ (git must know the commit) |
| 22 | ~~**WATCH, DON'T CLOSE** — the checker closes after 3 GREEN run days and scores your contract;~~ *(struck 2026-10-09, ruling 2 under addendum 665, "2 is ratified":)* **MARK IT FINISHED, WITH ITS EVIDENCE** — you mark your row finished, citing the commit, the addendum and the proof; the nightly checker verifies afterwards, REOPENS anything that does not hold, and still scores your contract; `HC.fixloop.claimed` or `HC.fixloop.contract` AMBER on your row means your judgement was wrong: go back to step 2 | the row marked finished, its evidence cited |
| 23 | **LEARN** — a fault a HUMAN found becomes a benchmark planter class; a correction of your own names the step of this drill, or of R4, that was skipped | the addendum |

A row parked at step 6, sent to the sitting at step 16, or dropped at step 14
is a correct outcome, recorded as such. A row built with a step missing is not.

**The laws** — R1, R2, R3, R4 (verbatim in `CLAUDE.md` and in the handover),
R-24 (two-way ratchets and triangulation, addendum 549) and the standing rules —
govern every step. **What this drill cannot do, stated:** it checks that the
judgement was written, that a second reader agreed, and that the prediction
came true; it cannot make a judgement right. The floor under a wrong judgement
is a reader (research/R-DRILL-default.md §3 B5, research/R-JUDGE-audit.md).

*Dated note, 2026-10-09 (rulings 2 and 3 of the "four answers" note under
ledger addendum 665; `research/R-SITTING-K4-AND-COMMIT-ROUTE.md`).* Steps 20 and
22 and the roles paragraph were corrected by strike, the old text kept. **What
is NOT yet built, stated:** `scripts/fix_loop.py` still has no "finished" verb
and the nightly closes a fix-loop row on its own three GREEN days; until a
session builds the builder's verb and the checker's verify-and-reopen, a
session marks its register row finished through the register's own route (an
apply script that proves every other line byte-identical — no tool edits the
register, HC-39d). Folding the checker's fix items into the one register is a
separate act, scoped in that research note and not done here.

*Dated addition, 2026-10-13 (ruled by Hussain in session, verbatim "yes";
ledger addendum 700; `research/R-LEFTOVER-ROUTE.md`).* **LEFTOVERS — what a
build does with what it finds and does not finish.** Applies at steps 19 and
22 to every item a build would otherwise write as "not done", "not finished",
"honest limits" or "named and NOT done".

1. **Fix it in this session only when ALL five hold:** (a) the fix lands only
   in files this build already changes for its own row — its own diff, never
   its claim (claims are routinely widened) and never a file only the gap
   needs; (b) the act is in none of the eight HALT classes of step 6, and an
   act you cannot classify is a HALT; (c) it changes no scenario, threshold,
   criterion or gate (R3); (d) it carries its own RED plant and GREEN twin and
   runs in this build's `prove` and closure set (step 18); (e) it is still logged through
   the fault door and marked FIXED in the same commit.
2. **Everything else is a fault row, now,** through `tools/log_fault.py`. A
   leftover that needs Hussain is a row whose "Needs a ruling" cell says so —
   never only a sentence in the ledger, which the sitting can miss.
3. **The addendum and the row carry a LEFTOVERS block,** one line per item,
   each tagged exactly one of: `FIXED CL-n`, `CL-n`, `RULING CL-n`, or
   `LIMIT — <reason>` (by design, a ruled id, or a measured price). A row is
   not marked finished while any line is untagged or names an id that does
   not resolve. *(R-LEFTOVER-1, ~~self-resolved and PROVISIONAL until
   Hussain's confirm~~ RATIFIED 2026-10-13, Hussain "okay yes for both then",
   dated note under addendum 700: a fifth tag, `ROW <Seq>`, for an item an
   OPEN register row other than this build's own already carries — a fault
   row for it would only duplicate that row.)*
4. **The nightly reads the block** and reopens a finished row holding an
   untagged line or a dead id.

**What is NOT yet built, stated:** the gate in 3 waits on the builder's
"finished" verb (the 2026-10-09 note above) and the nightly read in 4 is not
written; register rows I60 and I61 carry them. Until then a session applies
1–3 by hand, and the addendum's LEFTOVERS block is the record. **The known
gap:** a `LIMIT` tag is checked for a reason, never for its truth; the line
stays in the report Hussain reads.

*Dated addition, 2026-10-15 (Hussain in session: "can we attack the root and
make it a part of each build order that gets handed to each session to pass a
message if there is a provisional ruling or a decision of any sort that needs
hussains attention for it to get handed to amos-assistant"; ledger addenda 718
and 733).* **HAND-OFF — the last step of every build, before the session
reports done.** It applies to every cluster, row or follow-up handed to a
session, by anyone.

1. **Send ONE report to Hussain's assistant session** (`amos-assistant` from
   2026-10-16; on 2026-10-15 `adaptive-apex-oneclick-prod-35`) by
   SendMessage. It goes in the same turn as the commit, never later, and never
   only as a ledger line. A session that cannot reach the assistant says so in
   its addendum's RULINGS line.
2. **The report has exactly these sections.** Each says `none` when it is
   empty, so that an empty section is a statement and not an omission:
   - **LANDED** — the repo commit, the vault commit, the addendum, and the
     claim released.
   - **FOR HUSSAIN — RULINGS:** every decision of any sort that needs him.
     That covers a fault row with "Needs a ruling" YES, a raised question, a
     blank bracket, and anything in a HALT class. Each item carries its id, a
     plain-terms line, the options, the recommendation, the break-test
     verdict and the evidence path. A recommendation that has not been
     break-tested is marked so, and the assistant will send it back to be
     tested before presenting it.
   - **FOR HUSSAIN — PROVISIONALS:** every self-resolved provisional, in the
     same form. Under addendum 718 it stands as built: IN FORCE, AWAITING
     PRESENTATION.
   - **STILL OPEN IN THIS CLUSTER:** every row of the assigned cluster that
     is not folded, with its tag (`RULING CL-n`, `CL-n`, `LIMIT`), and every
     new fault row logged.
   - **SUITE** — ~~before and after, collected / passed / failed / skipped,
     with any new failure named.~~ *(struck 2026-11-04, CL-554, as step 18:)* the
     closure set before and after, collected / passed / failed / skipped, with
     any new failure named and the selector's version; and the newest nightly
     promotion row by date and verdict, which is the one full-suite proof.
3. **DONE means all of these hold:**
   - every row the session was assigned is folded;
   - `tools/fold_clusters.py --status` shows the cluster DONE, or names only
     the rows the report lists as ruling-blocked or newly logged;
   - the cluster's own tests pass at HEAD;
   - the report has been sent.

   A fault the build DISCOVERS is logged to its own cluster. Do not hold the
   assigned cluster open to fix it, unless the LEFTOVERS rule above allows it.
4. **The assistant relays every FOR HUSSAIN item to him the same turn it
   arrives**, before any other work. It records each answer in the ledger
   verbatim, then relays the ruling back to the building session.

*Dated addition, 2026-10-17 (ruled by Hussain, ledger addendum 773, verbatim
there: "I need to hold each session, accountable for its action and its tests
and its responsibility, I dont want sessions to finish the job half done";
built as F91 / CL-305, `research/R-F91-session-accountability.md`).*
**ASSIGNMENT — a session given a task finishes it.**

1. **A hand-out is a record.** Whoever hands a cluster to a session runs
   `tools/assignments.py hand <cluster> --session <s> --by <who>`. That writes
   a dated row: the cluster, the session, its open rows at that moment, and
   who handed it.
2. **A row logged into a handed cluster belongs to that session** until the
   assignment is closed. The door (`tools/log_fault.py`) writes it inherited;
   with no OPEN assignment, the draft must name `assign_to`, or the door
   refuses the row. There are no orphan rows.
3. **DONE is verified, not declared.** Before reporting done, the session ~~runs
   tools/handoff_check.py <cluster> --close --session <s>~~ submits
   `tools/close_queue.py submit <cluster> --session <s>`, which runs that close
   *(struck and corrected 2026-11-06, Hussain, F140, addendum 1088's note)*. It checks six
   things:
   - every row is folded;
   - the board reads DONE;
   - the cluster's tests pass at HEAD;
   - the addendum and its cited commits are at HEAD;
   - every LEFTOVERS line is tagged;
   - the five-section report has been received. The assistant records it with
     `tools/assignments.py report`.

   A failing check leaves the assignment OPEN and names what is missing. The
   session finishes it. It is never left for the next session.
4. **A decision the build needs** goes to Hussain through the assistant. The
   ruling comes back to the SAME session in the SAME turn as it is given, and
   is never parked for a later assignment. While it waits, the cluster reads
   WAITING_ON_RULING, not stalled.
5. **The nightly re-verifies** every CLOSED assignment and reopens one that no
   longer holds. It also names, by session:
   - an OPEN assignment with no progress for 3 run days;
   - a row in a closed cluster with no owner;
   - a claim released with rows still open.

   This is `HC.governance.assignments`, born in shadow. The per-session
   scoreboard is `tools/assignments.py scoreboard` and the bot's `/scoreboard`.

*Dated note, 2026-10-28 (ARCH-06 §28.F, ruled by Hussain in ledger addendum
932 — ONE SESSION, ONE TREE):* before step 1 of every build, a session handed
from this date works in its OWN plain git worktree with no link onto the live
stores, claims from that tree, and lands from that tree; the hand recorded the
tree, and the commit and claim routes will refuse any other tree once their
refusals are built (until then the refusal is a duty and a refused act is
recorded in the addendum). Read §28.F in the vault's §28 note before claiming.
A worktree is removed only through the estate's one tool, never by the plain
git command. Sessions handed before 2026-10-28 finish in the shared tree, each
by name.

*Dated note, 2026-11-04 (F118 / CL-421, RULED by Hussain in ledger addendum 937, carried here as that ruling asked, session
adaptive-apex-oneclick-prod-f7):* the close's check G reruns the gates `release_gates.select` picks for the fold's changed paths, at
the fold's head and at its base. A gate RED on both is NAMED with its fault id and never blocks; a gate RED at the head and GREEN at the
base is re-run against each selecting fold commit's parent (addendum 990), and FOLD blocks, NOT_FOLD names a peer's and does not block,
UNATTRIBUTED blocks. A gate RED under a Hussain-ruled entry of `adaptive_apex/governance/accepted_reds.py` reads ACCEPTED on its ruled
clauses only (addenda 979 and 1010). A close prints one line per finished gate and one per minute of waiting for a slot, so read its log
before calling it hung; a close takes hours, and one started from a tool shell dies with that shell, so start it detached.

*Dated addition, 2026-11-06 (Hussain at the terminal, "okay let's do it then"; F140 / CL-572, CL-573; session prod-18):* **submit the close, do not hold it.** Step 3 of ASSIGNMENT still governs what DONE means; the act is now `tools/close_queue.py submit <cluster> --session <s>`, once the addendum and the hand-off report are in. It refuses what the cheap checks already fail, so fix that first; otherwise it returns at once and the session may clear and take other work. The result waits on the record: amos-assistant reads `tools/close_queue.py report`, relays it, and hands a red back to the owner, and a session sees its own at its next start. Commit to the fold after submitting and the pin is ignored, so submit last. `tools/handoff_check.py --close` still works and is what the queue runs, but one started by hand is not on the record and competes for the gate slots.

*Dated addition, 2026-11-10 (F140 / CL-599 and CL-598, session prod-6c; Hussain, 2026-11-09: "building it is okay but routing for it properly is also one thing so when i close all th tabs and launch nw sessions they should know about this"):* **the close route, as steps a new session follows without being told.** The session-start hook prints the same route (`close_queue.ENGINEERING_ROUTE` for an engineering session, `close_queue.route_lines` for the assistant), so this note and the hook cannot say different things.

1. **Work and land only from the tree the board binds you to** (section 28.F, printed at your start). A landing from it moves the working line and brings the shared tree along for every landed path: a path the commit CREATES is written there, and a path it DELETES is removed only where the shared copy equals what was deleted (`safe_commit.bring_shared_path`).
2. **Close by submitting, last:** `py -3.14 tools/close_queue.py submit <cluster> --session <name>`, after the addendum and the hand-off report. Every row of the cluster must be folded first, or the submit refuses and names the open row. The close runs in a clean worktree at the commit pinned at submission, never in the shared tree.
3. **Clear and take other work.** The result is not yours to watch: the assistant runs `py -3.14 tools/close_queue.py wait --by amos-assistant` in the background, is woken when a close finishes, relays it and records the relay with `report --ack`. A NOT CLOSED or DIED close left unrelayed for an hour pages through the alerts layer, as the backstop.
4. **Read the cause on each red before acting.** OWN: yours, fix it and submit again. PEER: another session's commit, named with its cluster, and `report` writes the exact-node fault row as a door draft for a session to complete. ENV and UNKNOWN: not yours; the evidence says why. A cause never changes a verdict: only an exact-node fault row excuses a red (R-F91-7).
5. **Claude in tests needs no precaution of yours:** a real `claude -p` is refused in code under pytest or with AMOS_NO_LIVE_CLAUDE set (CL-593); AMOS_ALLOW_LIVE_CLAUDE=1 is the one deliberate opt-in.

**What is NOT built, stated:** one automatic re-run when every red is PEER or ENV and its named cause has cleared. Only the owner may submit today (addendum 773), so it is a proposal with its break test in `research/R-CL599-close-results-reach.md`, not a behaviour.

*Dated correction, 2026-11-10, same day (F140 / CL-611; RULED by Hussain at prod-6c's terminal, "yes" then "for both", ledger addendum 1110):* the 2026-11-10 addition above says the automatic re-run is NOT built. **It is now built.** The runner re-queues a NOT CLOSED close ONCE, re-pinned to the current head, when all of these hold:
- the close failed only on its tests and gates;
- every red reads PEER or ENV;
- every red is green again at the head (a clean probe for a test, a recorded GREEN for a gate).

It never re-runs a re-run. It stops once the owner submits again, or three days after the close finished. The re-run is the runner's act under the ruling, recorded with `rerun_of`; every other submit is still the owner's (addendum 773). Step 4 above is unchanged: OWN and UNKNOWN reds are still the owner's to act on, and nothing excuses a red.

*Dated addition, 2026-11-11 (F154 / CL-646, session A6; the route RULED by Hussain in ledger addendum 1134, "yes", which is cited here and not restated):* **two things a fresh or cleared session is now told at its start.** The session-start hook prints both, from `tools/hooks/session_start.py`'s `BUILD_METHOD_LINE` and `ASK_ROUTE_LINE`, to every session but amos-assistant; the wording lives there once and this note names it.

1. **Every build begins with the `/build-method` skill**, and so does a build resumed after a compaction or a restart. The skill reads addendum 411 and this file's step table from the record at that moment (CL-635), so it is the method's one reading and no brief needs to carry it.
2. **What a session needs from Hussain goes to amos-assistant, in the CL-167 shape**, never to him at the session's own terminal. Addendum 1134 sets what that covers: a ruling, a word, a spend, a `.claude` settings, skill or agent write. It also sets what stays his own typed act. This step amends nothing in the steps above. Step 6's parking and the blank-bracket HALT are unchanged; only the door the ask goes through is named.

*Dated addition, 2026-11-13 (CL-706, session A10; RULED by Hussain, "RECOMMENDATION TAKEN", ledger 20690e1e):* **before landing, a build runs a FOCUSED set, not the closure set.** This amends step 18 and the set addendum 1079 owed, for the BUILDER only. The full closure set took hours on a busy machine and held landings back. The close is unchanged and stays the full gate.

1. **Before landing, run only:**
   - your own new and changed tests;
   - your gate and its plants;
   - `test_select.direct` of each changed path, meaning the tests one step from each file you changed.

   One line, from your own tree, with your changed paths in place of `<paths>`:

   `py -3.14 -m pytest $(py -3.14 -c "import sys; from adaptive_apex.governance import test_select as TS; print(' '.join(sorted(set(TS.direct(sys.argv[1:], TS.index_for('.'))) | {a for a in sys.argv[1:] if a.startswith('tests/')})))" <paths>) -q -p no:cacheprovider -n 12`
2. **Run no full closure set and no separate before-run** before landing. Neither is owed any more.
3. **The close is unchanged:** `handoff_check` check T runs the import closure, and it stays the full gate. A red the focused set missed is found there, and its cause is labelled there as before.
4. **The hand-off reports the focused counts**, labelled "focused" (for example "focused: 412 collected, 412 passed"), never as a closure set.

This rule changes only what a builder runs before landing. The `focused` verb in `tools/suite_time.py` and the baseline recorded once per commit are the rest of CL-706, still to be built; until they land, the line above is the way to run it.

*Dated addition, 2026-11-13 (F167 / CL-682, session A5; dispatched from batch B-2, Hussain "yes", ledger note under addendum 1206):* **research goes to `research/` and onto the record as it is done, never only into a session's scratchpad.** A scratchpad does not survive a `/clear`, and a research-only or paused hand has no build to commit with. So: write the note under `research/R-<row or cluster>-<slug>.md`, commit it, and record it on the hand with `scripts/fix_loop.py progress CLUSTER --step N --next TEXT --note research/R-....md` (the verb refuses a note that is not committed at the tree's HEAD). Every reader of a hand's progress (the session-start, pre-compact and `fix_loop.py show` blocks) lists the notes on record for the cluster, across hands and across keys withdrawn into it, or says none is. `tools/assignments.py release` and `withdraw` refuse a working session's hand with no note on record unless `--no-note WHY` states why there is nothing to carry; the WHY is written into the board row. A `/clear` itself cannot be held up (the SessionEnd hook cannot block), so the note must be on record before it.

*Dated addition, 2026-11-16 (F140 / CL-706 follow-up, session A9; RULED by Hussain, "okay approve as recommended", ledger 24e394f9):* **run the focused set with `py -3.14 tools/suite_time.py focused --paths <paths> --run`, not the one-liner of 2026-11-13.** The verb adds the loop-census tests (`tests/test_cl544_nul_tail_readers.py`, `tests/test_f98_store_writes.py`, `tests/test_cl731_loop_reach.py`) whenever a changed path is in a standing loop's reach (`store_write_census.loop_reach`, about a minute to measure). The one-liner cannot do this: no import edge and no folder scan selects those tests for the file that lets a reader into the loops. That is how three readers slipped in one week (2c408339, 7b5b0979, a993a441; research/R-CL706-scanners-or-loop-census.md). Folder scanners (`--scanners`) stay OFF by default, as ruled. The one-liner above stays as written, for the record.

*Dated addition, 2026-11-20 (F234 / CL-837, session A12; dispatched from batch B-8, Hussain "b-8 is approved"; PROVISIONAL R-CL837-1, self-resolved and routed to amos-assistant):* **the focused run now also runs the live-state tests of its own set, and the hand-off reports them as a second count.** A session's worktree runs the hermetic lane, so `py -3.14 tools/suite_time.py focused --paths <paths> --run` deselected, by name, every test of its set that `tests/live_state_tests.json` declares, and the counts read clean. Two such pins landed red that way (CL-823 at d6118f40, CL-819 at 243d1fb3), and each was in its builder's focused set. The ruled set of 2026-11-13 is unchanged: no test is added to it. The verb now runs the part of it the lane dropped, read-only, in the sealed live lane on a snapshot of your tree (`adaptive_apex/governance/live_lane_check.py`; about a minute to export, measured in research/R-CL837-live-lane-before-landing.md).

1. **Run the same line as before.** Where the set holds a live-state test, a second count follows, labelled `live lane`.
2. **Report both counts in the hand-off**, each under its own label (for example "focused: 412 collected, 412 passed; live lane: 3 collected, 3 passed"). Where the set holds no live-state test there is no second count and nothing more to report.
3. **A red in the live lane is read once more at the unchanged commit** and printed as RED WITH THIS CHANGE or RED BEFORE THIS CHANGE TOO. The first is yours to fix before landing. The second is not yours: log it through the door if no open row names the node. No label clears a red.
4. **A SKIPPED live-state test checked nothing** and is printed with its reason. It is not a pass.
5. **`--no-live` declines the leg** and prints every node it did not run. Name them in the hand-off as not run.

The close is unchanged: check T still runs the closure in its own worktree, where the same tests are recorded as not run (F155 / CL-648), and the nightly promotion's whole live lane stays the backstop.

*Dated addition, 2026-12-02 (F231 / CL-881, session A12; PROVISIONAL R-CL881-1, self-resolved under amos-assistant's correction of 2026-12-02 and routed to amos-assistant for Hussain's confirm; research/R-CL881-1-breaktest-lens-record-four-steps.md):* **step 14 also runs X24's lens, and registers it.** The seven pre-adoption items stand as ruled (addendum 411). X24's claim-typed lens (ratified, addendum 602) is a different list, sharing no item with the seven, and no break test had used it: 0 of 487 since 2026-10-06. So the record it is measured from stayed at 3 tests. At step 14 a build now does the following:

1. **Before the break test:** `py -3.14 tools/breaktest_register.py prescribe <cluster> --claim-type BUILD|ABSENCE|DOCUMENT|RULING|DEFECT --claim "<what must survive>" --session <id>`. It prints the section the note must carry.
2. **In the research note, one line per prescribed item:** `- <item> :: <artefact>`. The artefact is a backticked command or path, a file:line, or a commit. Alternatively write `NOT PERFORMED` with the reason.
3. **After the break test:** `py -3.14 tools/breaktest_register.py perform <test id> --note <note> --session <id>`. PERFORMED is READ from the artefacts and never asserted. An item with no artefact counts as skipped, and that gap is the skim rate.
4. **A catch:** `caught <test id> --by "<item>" --found in_test` for a fault your own break test caught. That row is shown and never counted. Use `--found later` for a fault anyone finds afterwards in a build that registered a test, naming what actually caught it; this is what the misclassification rate counts.

`tools/handoff_check.py` prints one advisory line per cluster, saying whether it registered a test. While PROVISIONAL it tells and never refuses.

*Dated addition, 2026-12-07 (F140 / CL-1091, session A12; PROVISIONAL R-CL1091-1, self-resolved and routed to amos-assistant, four-step note research/R-CL1091-focused-store-census.md READY):* **the focused verb now also adds every estate-wide store-write census whose OWN file walk reads a changed path.** These are listed in `STORE_CENSUS` in `tools/suite_time.py`; the first is `tests/test_f200_append_census.py`, walked by `append_census.files`. Until now no import edge and no loop reach selected that census. Two bare appends outside the loops landed with a green focused set, and each turned HEAD red on a peer's close: 867cf91e (repaired 69502641) and 245af6d6 (repaired 55858062). The gate `scripts/mc_r_cl1091_1_census_trigger.py` ran GREEN: 1,239 of 1,239 walked files are caught, no path outside the walk is touched, and the pre-build verb missed 200 of 200 sampled. The ruled set of 2026-11-16 is otherwise unchanged. Folder scanners stay OFF and the loop census is as ruled. It costs about 50 s of pool time on a set that touches code. A new estate census registers as one line. If Hussain says no, `STORE_CENSUS = {}` reverts it.

*Dated addition, 2026-12-22 (Hussain at the amos-assistant terminal, ledger addendum 1833; his words: "can we make sure if you need access to literature you ask instead of reading abstracts" and "not just these builders but make it a part of the four step method"):* **STEP 2 OF THE FOUR STEPS READS EVERY SOURCE IN FULL, OR ASKS FOR IT.** A source counts as evidence only on its full text. Where the full text cannot be read (a paywall, a PDF the reader cannot decode, a page that returns only a summary or an abstract), the session does not stand on the abstract or the summary: it sends amos-assistant the exact citation and URL of each such source in the same turn, amos-assistant asks Hussain for it, and until the full text arrives the source is marked **NOT USED** in the note and no claim, option or recommendation rests on it. Hussain's reading list is `C:\Users\info\OneDrive\READING LIST FOR EDGE\` (papers by topic folder; vendor documentation under `Vendor\`). Copyrighted texts are read locally and cited by path and sha256 prefix, never committed. **A full text that surfaces an option step 1 never broke sends the note back to step 1** for that option, in its own commit (the 2026-11-18 rule). A note whose re-fetch record still lists a source SUMMARY-ONLY or UNFETCHABLE that the note does not mark NOT USED is not READY; until `adaptive_apex/governance/ask_readiness.py` enforces this, the session and amos-assistant check it by hand before an ask is presented.
