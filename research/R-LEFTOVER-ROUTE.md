# R-LEFTOVER-ROUTE — what a build does with what it finds and does not finish

*Research and break-test, 2026-10-13. Read-only on the estate: nothing in
code, the register or the fault log was changed by this note. Asked by
Hussain in session: "can we do it so serious faults get a row but small gaps
which share the scope can get fixed in that very session? ... check if its
feasible and if its better or we have a even better approach", then "yes,
research and break test and close this off cleanly."*

## 1. The problem, measured

Every fold ends with a "Named and NOT done" / "Not finished" / "Honest
limits" list. That list is written into the build's register row, and the row
is then marked DONE. No queue reads a DONE row's text (addendum 672 §1).

**Measured on addenda 674–698** (25 builds, three independent readers, each
item searched in the fault log and the register by two or three distinctive
keywords; eight findings re-checked by hand, all eight held):

| Disposition of a leftover item | Items |
|---|---|
| held by an open fault row, an open register row, or a raised ruling | ~24 |
| done by a later act | ~21 |
| a stated limitation, not a defect | ~50 |
| **held by nothing** | **~50, about 25 distinct of them defects that are wrong today** |

Addendum 672 measured the same thing on 2026-10-09 over L03–L44 (~42 folds):
**38 distinct untracked items**. It cleared that backlog and changed nothing
about how a build closes; four days later the rate is the same, about one to
two untracked items per build. A one-off sweep does not change the rate.

Hand checks (derived from data, 2026-10-13): register row G08, named by
addendum 697 as the owner of the R6 band width, reads DONE; the creation
loop's run journal `data/loop_state/bg_events.jsonl` holds 16 `run_start`
rows and **0** judge rows (693's item 5); "lineage" appears in no fault or
register row (698); `tests/test_one_register.py` in the working tree deletes
119 lines against HEAD (691–698); `adaptive_apex/governance/live_stores.py`
classifies none of `ask_rung`, `bg_trusted_prefix`, `execution_delay` (687);
`adaptive_apex/research/backtest_costs.py` passes no `known_by` (677);
`scripts/fix_loop.py` has no finish verb (675); addendum 687's own words, "The
kill switch reading ENABLED when its file is missing is NOT ruled".

**Why the session did not fix them:** a build is scoped to one row, and
nothing obliges it either to fix an out-of-row finding or to log it.
`FIX_DRILL.md`'s 23 steps have no step for a finding outside the row;
`vault 05-build/fault-build-order.md` has none either.

## 2. Research (graded per FIX_DRILL step 8)

- **B — Google engineering practices, "Cleaning It Up Later"**
  (google.github.io/eng-practices/review/reviewer/pushback.html, read
  2026-10-13): *"experience shows that as more time passes after a developer
  writes the original CL, the less likely this clean up is to happen. In
  fact, usually unless the developer does the clean up immediately after the
  present CL, it never happens."* And: *"If the CL exposes surrounding
  problems and they can't be addressed right now, the developer should file a
  bug for the cleanup and assign it to themselves so that it doesn't get
  lost."* — Hussain's proposal, stated by a large practitioner: fix now what
  belongs to the change; otherwise file it, at once.
- **B — Google SRE Workbook, "Postmortem Culture"**
  (sre.google/workbook/postmortem-culture/, read 2026-10-13): *"Without a
  formal tracking process, action items from postmortems are often
  forgotten"*; its worked bad example: *"Only one action item was assigned a
  tracking bug."* — the free-text leftover list is that bad example.
- **B — The Scrum Guide 2020** (scrumguides.org, read 2026-10-13): *"If a
  Product Backlog item does not meet the Definition of Done, it cannot be
  released ... Instead, it returns to the Product Backlog."* — the closing
  lock: undone work is not "done with notes", it goes back on the list.
- **Own measurement (D)** — §1 above, and §4's break-test.

**Agreement:** all three sources and our own measurement agree that deferred
work which is not put on a tracked list at the moment it is found is, in
practice, lost. They differ on WHO decides what is fixed now: Google leaves it
to reviewer judgement; this estate cannot, because one session is both author
and reviewer — so the "fix now" test must be mechanical (§3.1).

## 3. The rule proposed

### 3.1 Fix in the same session — only when ALL hold
1. **Same files:** the fix lands only in files this build already changes for
   its own row (its own diff). Not the claim: 19 of 23 session×cluster claim
   histories in `data/governance/fold_claims/claims.jsonl` were extended
   mid-build, so a claim can be widened to swallow anything. Not the
   cluster's declared files either: they are too narrow — F58's and F09's
   builds created modules (`live_stores.py`, `loop_record.py`) that their
   clusters never listed.
2. **No HALT class:** the act falls in none of the eight ratified HALT classes
   (addendum 600 §3, ratified 602) — money, a venue order, universe or
   compliance, a §51/§46.3 amendment, an append-only rewrite, an external
   send, a number a decision path newly reads, a mechanical edit across
   records not individually read. Ambiguous is HALT, as that list already
   says. This is the same test drill step 6 already applies to every row —
   no new list.
3. **Not a check:** it changes no scenario, threshold, criterion or gate (R3:
   never in the same act as a build).
4. **Its own proof:** a RED plant and a GREEN twin (drill step 12), run in
   the build's own `prove` and full suite (step 18). Research and simulation
   are not owed: step 13 binds only where a figure, threshold or policy
   moves, and class 7 already excludes that.
5. **Still logged:** it goes through the fault door and is marked FIXED in the
   same commit, so the record of what was found stays whole and the health
   benchmark can still learn a class from it (drill step 23).

Anything failing any of 1–5 becomes a fault row through the door. If it
needs Hussain, the row says so in its "Needs a ruling" cell.

### 3.2 Lock 1 — the build cannot close with an unrouted leftover
A build's row may not be marked finished while its leftovers block holds an
item without one of four tags: **FIXED CL-n** (3.1), **CL-n** (a row), **a
ruling via CL-n** (a row needing a ruling), or **LIMIT** with its reason (by
design / ruled id / measured price). Every id must resolve. Ruling 2 under
addendum 665 already has the builder mark its own row finished; the verb is
not built (`scripts/fix_loop.py` has none), so the gate lands with the verb.

**A ruling is routed as a fault row, never as a ledger sentence.** Measured
2026-10-13 on `adaptive_apex/alerts/rulings.py` `queue()`: 81 items, 18 of
them fault rows needing a ruling, each read row by row. The ledger reader
held ADD-678 by its first raise only (the time leg); the second (whether a
replayed limit may stand in for the eight strategies) and 677's ISUS veto
flag and 687's kill-switch question are not in the queue at all. CL-105 is
that reader's open fault; the row route does not depend on it.

### 3.3 Lock 2 — the nightly backstop
The nightly checker reads each DONE row's leftovers block and reopens a row
holding an untagged item or a tag that no longer resolves (ruling 2 gives it
the reopen). **It reads the structured block, never free text:** addendum
672's keyword scan selected 60 settled rows of which 24 were false hits, and
26 of its 158 lines were not work. A free-text alarm would cry wolf nightly.

## 4. Break-test

| Attack | Result |
|---|---|
| Would the rule have caught today's backlog? | Yes, all of it: every one of the ~50 unheld items would have needed a tag before its row could close. |
| How many of the ~25 defects would have been FIXED in session? | **About 3**, not the ~8 first estimated in session: 693's journal intent for a kill in fetch/screen/pilot (`loop_record.py`, `loop_background.py` — both in 693's diff); 687's unclassified stores and 687's stale floor writer (`live_stores.py`, `store_floor.py` — F58's own new modules). A fourth candidate was checked and FAILS: 692's `test_decline_staleness` was already red on two other sessions' modules before F69 (addendum 692's note), F69 added `runtime/process_identity.py` as one more arrival, and re-baselining a test's arrival list is a check change under R3 — so it is a row. |
| Correction to the in-session estimate | The counterfactual fence, named three times (681, 684, 698), FAILS test 1: `scripts/counterfactual_cost_rejudge.py` was changed by no F22 commit. It is that cluster's mechanism but not its build's files, so it gets a row. The rule is narrower than "share the scope" in prose — deliberately. |
| The other ~22 | Rows: HALT class 7 (backtests pricing the refuted costs, the Kraken under-charge at USD 5,000, the unbounded equity interim, a split left raw), class 1/2 (kill-switch default, reconcile lag, IBKR fill time, fill capture in no loop), check changes under R3 (containment's missing lower side, AMD's flat fee masking a spread error, the gate-report exemption), out-of-diff or a check (the unit sniff, `frozen_stores`, ~10 standing reds including `test_decline_staleness`), another session's working copy (`test_one_register.py` — never touched by a peer), rulings (the eight strategies' replayed limit, ISUS veto). |
| Claim inflation | Closed by test 1 (the diff, not the claim). |
| Fixes skipping the drill | Closed by test 4 (plant, twin, suite) and 5 (logged). |
| Does it add load? | ~2 door rows per build at today's rate; ~3 fixes over 25 builds. |
| Concurrency | A fix inside the build's own diff is inside its own claim; `tools/safe_commit.py` already refuses edits outside it. |
| A ruling the sitting cannot see | Closed by routing rulings as fault rows (3.2). |
| Free-text backstop false alarms | Closed by the structured block (3.3). |

## 5. The known gap

A session can tag a real defect LIMIT. Neither lock can tell: the gate checks
that a reason is present, not that it is true. Of the ~50 items the readers
graded LIMIT, none was re-adjudicated here. What covers it: the LIMIT lines
stay in the build report Hussain reads, and an independent reader (the
health estate's blind read, or a sweep like this one) can grade them.

## 6. What this does NOT decide

- Logging today's ~25 untracked defects — a separate act, proposed to
  Hussain alongside, not part of the rule.
- CL-105 (the ledger reader missing self-resolved rulings) — his ruling.
- The 2026-10-08 counterfactual folder's disposition (684) — his.
