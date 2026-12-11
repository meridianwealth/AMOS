# R-CL1439: a park was born lapsed whenever its cluster had a fold note

F160-LIVE-DISPATCHER / CL-1439, session A5, worktree wt-A5, 2026-12-11. Claim at 439d0fed. Every figure below is
"measured on this tree" (the store named) or names its source; no new number enters a decision path.

## Route

The defect claim, with its file and quote. Vault `05-build/open-items.md` row CL-1439 (A12's draft, vault
9ffa5e61): *"A park (CL-1035) never stands once any row of the cluster is fold-noted."* The writer:
`tools/assignments.py` `_open_rows`, *"live = live_open_rows()"* / *"return [f"CL-{r}" for r in c.rows if r in
live]"*, passed by `release --waits-on` as *"open_rows=_open_rows(a.cluster)"*. The reader:
`adaptive_apex/governance/dispatcher.py` `read_world`, *"open_of = open_rows_reader(table, live_rows, fc.open_in,
noted=noted, unread=unread)"*, handed to `parked_reading`, which drops the park when *"set(rows) !=
set(pk.get("rows") or [])"*.

R4's steps, in order:
1. **Our own data.** The live board (`data/governance/assignments/assignments.jsonl`, 2,710 events) and the live
   register, read by `research/data/R-CL1439/measure_parks.py` (prints only). See "Measured on this tree".
   The defect is real: 8 of the 60 clusters whose newest release carries a park read differently by the two
   readers today.
2. **The failing thing's own docstring.** `parked_reading`: the park stands while *"the cluster's open rows
   (`open_of(key)`, a set or None) are the rows recorded at the release"*. That is a contract that the writer and
   the reader read ONE notion of "open". `open_rows_reader`'s docstring says it subtracts *"the rows
   `noted(key, rows)` says its committed fold note disposes"*. The writer's `_open_rows` has no docstring and no
   subtraction. A contradiction between two owners: by clause (a) that IS the finding.
3. **Provenance and scope.** `git log -S`: the reader's subtraction landed in d0158250 (F265 / CL-1019,
   2026-12-01); the writer landed one day later in 96f4f700 (F160 / CL-1035, 2026-12-02, **this session's own
   build**) on the register's reading. Step 3 answered: the mismatch was built in at CL-1035.

## Differential

- **G1. The writer and the reader read two notions of "open".** Separating evidence: on the live board the
  writer's reading equals the recorded park rows for every one of the 8 differing clusters, and the reader's is
  exactly the writer's less the rows the cluster's committed fold note disposes (F43: fold note
  `F43-TRUSTED-PREFIX-UNENFORCED.json` disposes 957/1115/1266/1267, reader keeps 1200).
- **G2. `parked_reading` is too strict: any change in the open rows lifts a park.** Separating evidence: a
  change in open rows after the park (a row joined or folded) IS the record moving, by CL-1035's ruled design
  (research/R-CL1035-parked-release.md). Loosening it would keep a park standing on a cluster whose work changed.
  And G2 does not explain the 8 cases: none of them had a row change after its park.
- **G3. The fold notes are wrong (they dispose rows that are open).** Rejected: the notes are committed fold
  records the close runner applies (CL-676); the rows are finished work awaiting the runner, which is exactly
  what check R and the dispatcher read them as.

G1 is the gap. G2 is a design choice that stands; G3 is not a defect.

## Gap

Missing: one reading of a cluster's open rows shared by the park's writer and its reader. What the system does
today without it: the release records the register's open rows; the dispatcher compares them with its own
reading (both register copies, less the fold-noted); for any cluster with a committed but unapplied fold note the
two differ at the moment of the release, the park never stands, and the next close submit hands the cluster again
(F43 five times on 2026-12-11, F217 three times).

What the mechanism does that the check does not require: the writer now reads through the dispatcher's own tool
route reader (`dispatcher.live_open_of` with `handoff_check.noted_reader`, the reader the hand route already uses
since CL-1046), so any later change to what "open" means moves the writer and the reader together, not only the
fold-note subtraction the check names. It also reads BOTH register copies (CL-890), a second divergence the check
does not name. And a park the dispatcher's reading cannot be made for (a register copy or a fold note unreadable)
is REFUSED and named, rather than written born lapsed and silently re-handed.

## Classification

Not money, not a venue order, not the universe or compliance, not a §51 or §46.3 amendment, not an append-only
rewrite, not an external send. No new number in a decision path. The dispatcher's pick is a governance tool; this
build changes which rows a release records, not when a park lifts. Not ruling-held: the cluster holds no open
ruling on this row (`fold_claim.py claim` ran its ruling check at 439d0fed).

## Pre-mortem

Assume this fix failed in a month. Why?
1. **The dispatcher's two readers drift apart.** `read_world` reads through `open_rows_reader` and the tool routes
   through `live_open_of`. Today they compute the same rows (pinned by
   `test_twin_the_two_dispatcher_readers_answer_the_same_rows`); a future edit to one only would re-open this. The
   test is the guard.
2. **A transient unread note in `read_world`.** `open_rows_reader` subtracts nothing when a note cannot be read
   (named in `unread`), so a park written with the subtraction lapses on that one read. Stated limit: the park
   lifts only while the note is unreadable, which is itself named on the pick's `unread`.
3. **Every row of the cluster is fold-noted.** The dispatcher's reading is then empty and the store refuses a park
   with no open rows (`AS.release`, CL-1035). That is correct: the cluster waits on its close, not on a ruling,
   and the refusal says a park needs open rows. Measured: 4 of the 8 differing clusters are this case today
   (F115, F246, F281, F320).
4. **Parks already on the board stay lapsed.** The fix changes what new releases record; it does not rewrite the
   append-only board. The eight lapsed parks were already ended by later hands (`fold_parked`). Re-parking is the
   assistant's act, named in the hand-off.
5. **The writer is slow.** `noted_reader` builds the register index once (one `build_index`); a release reads it
   once. Measured in the focused run, not a concern at one release per call.

## Research

The question: when a record is written by one reader and checked by another, what keeps them agreeing?

| Grade | Source | What it says | Scope |
|---|---|---|---|
| A | POSIX.1-2017, `pthread_cond_wait` rationale (The Open Group) | a waiter must re-evaluate its predicate on wakeup, the predicate being "associated with" the condition and read under the same mutex as the signaller writes it | the park is a predicate written by one party and re-evaluated by another; both must read the same state |
| A | Lampson & Redell, "Experience with Processes and Monitors in Mesa", CACM 1980 | waits re-check their condition (`WHILE NOT ok DO WAIT`), the condition defined once in the monitor | the definition lives in one place; waiters do not carry a copy |
| B | Hunt & Thomas, *The Pragmatic Programmer* (sell the book and training) | DRY: "Every piece of knowledge must have a single, unambiguous, authoritative representation within a system" | the open-rows rule is one piece of knowledge with two representations here |
| B | **DISSENT** Sandi Metz, "The Wrong Abstraction" (sells books and courses) | "duplication is far cheaper than the wrong abstraction" | argues against forcing a shared function where two uses differ; answered below |
| E | our own: re-hand count per parked cluster before and after | worth pre-registering only if a park still lapses after this fix | not run: the plants pin the mechanism |

Sources quoted from their published text as previously read; not refetched in this session. Decide on A: the
predicate has one definition and both parties read it. B shapes the build (reuse the existing reader, do not write
a third). The dissent is answered: the two uses here do NOT differ: the park's whole contract is that writer and
reader read the same set, so a shared reader is the abstraction the contract already names.

## Reconciliation

- **Code** (what runs): two readers of "open" since 2026-12-02; the writer the register's, the reader the
  dispatcher's (both copies less the fold-noted).
- **Vault** (what was ruled): CL-1035's park was ruled to stand "until the record moves"; CL-1019 ruled that a
  fold-noted row reads as check R reads it (folded). Neither ruling says a fold note already on the record moves it.
- **Research**: one predicate, read by both sides.

Where they disagree, why: an unbuilt intent. CL-1035's writer was built one day after CL-1019 changed the reader,
and its simulation (`scripts/mc_cl1035_parked_release.py`, line 123) passed ONE planted `open_of` to both sides,
so it could not see the two shipped readers differ. The reconciled picture: the writer reads the reader's reader.

## Measured on this tree

Derived from data: `research/data/R-CL1439/measure_parks.py` over the live board
(`data/governance/assignments/assignments.jsonl`, 2,710 events, 87 releases carrying a park, 60 clusters) and the
live register, 2026-12-11. The writer's reading (HEAD `_open_rows`) against the dispatcher's (`live_open_of` +
`noted_reader`): 52 agree, **8 differ**, and every difference is exactly the cluster's fold-noted rows:

| Cluster | Writer (recorded) | Dispatcher |
|---|---|---|
| F43-TRUSTED-PREFIX-UNENFORCED | 957, 1115, 1200, 1266, 1267 | 1200 |
| F217-TIMING-LEAK-AND-ROLLING-HOLDOUT | 774, 1030, 1063, 1065 | 1063, 1065 |
| F13-BREADTH-AND-THEME | 1143, 1144, 1398, 1399 | 1398, 1399 |
| F20-HEALTH-ESTATE | 13 rows | 1214, 1273 |
| F115-BASKET-PAPER-ROUTE | 401 | none |
| F246-RULED-BEHAVIOUR-UNPLANTED | 9 rows | none |
| F281-PROVENANCE-VENUE-LABEL | 1154, 1381 | none |
| F320-T1-EQUITY-UNMARKED-STEP | 1397 | none |

This agrees with the register row's own measurement (F43 and F217 rows match it exactly) and adds F115, F246,
F281 and F320.

## Simulation

No figure, threshold or policy moves: the build changes which reader the writer calls. The simulation leg is the
planted run on the shipped path (the release CLI, `tools/assignments.main`, then `read_world`'s own
`open_rows_reader` and `parked_reading`), not a planted `open_of` shared by both sides, which is what hid this in
CL-1035's simulation.

**Simulation leg (planted run):** tests/test_cl1439_park_open_rows.py: 4 plants RED on HEAD 439d0fed (the park of
a fold-noted cluster does not stand; its rows are the register's; an unreadable note and an unreadable register
each write a born-lapsed park), 5 twins GREEN on HEAD and after. After the fix: 9 of 9 pass, with
test_cl1035_parked_release.py and test_cl1046_stale_snapshot_busy.py (39 passed).

Scenario check against the research: the research's case is a waiter whose predicate changed (a real wake). Twin
`test_twin_the_record_moving_after_the_park_still_lifts_it` keeps it: a waited row closing still lifts the park.

## Break-test before adopting

1. Reused holdout: none; no fitted figure.
2. Hindsight labels: none; the plants use the measured F43 shape, not a label chosen after the fact.
3. Small N per cell: 8 differing clusters on one board; the mechanism is structural, pinned by plants, not a rate.
4. Uncounted trials: one design, written before the fix; the HEAD run is saved
   (scratchpad `cl1439_head.txt`, 4 failed 5 passed).
5. Cost differences: none.
6. A settled ruling it re-opens: none. CL-1035 (when a park lifts) and CL-1019 (fold-noted reads folded) both stand;
   this makes the writer obey both.
7. An existing module it duplicates: none. It reuses `dispatcher.live_open_of` and `handoff_check.noted_reader`,
   both existing; no third reader is written.

**Agreement:** all three legs agree that the park's writer and reader must read one definition of "open", and the
code already held that definition in the dispatcher. Where they disagreed (the code's two readers), the cause was
an unbuilt intent in this session's own CL-1035 build, whose simulation shared one planted reader between both
sides. LEARN: drill step 13 was run on a planted path, not the shipped one.
