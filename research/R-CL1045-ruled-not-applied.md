# R-CL1045 — a ruling recorded, its act never owned: the census of ruled-not-applied (F273, CL-1045)

Session A12, worktree wt-A12, 2026-12-03. Row CL-1045 (vault 01405be4, door af74c079), `eng | no`, handed by
amos-assistant at Hussain's ask: *"if that has happened here chances are it has happened in the past as well"*.
Measured by `research/measure_cl1045_census.py` (print-only) and `tools/ruled_acts.py`, both on this tree at
78c2374d plus this build.

## Route (R4)

The claim: **a RULED option's follow-up act is owned by nobody, so it sits unapplied while the record reads done.**
File and quote: `adaptive_apex/governance/accepted_reds.py:497-498`, *"the addendum that records R-CL958-1 RULED;
set it (one literal) only when that addendum is committed"* / `CLASS_RULING_ADDENDUM: Optional[int] = None`,
beside `MILESTONE_LEDGER.md` addendum 1542 item 16, *"accepted_reds.CLASS_RULING_ADDENDUM is set to this
addendum"*.

1. Our cached data: the census (below) reads the literal None on 2026-12-03, a day after 1542. Answers that the
   act is undone; not why.
2. The failing thing's own docstring: `ruling_record.py` (record) says what it writes: the register cell, then
   `assign` hands the ROW. Nothing in it names an act a ruling owes. `alerts/rulings.ruled_build_audit` lists
   rulings that name NO row, never acts owed by a row that is named.
3. Provenance and scope: each held switch's comment says its act ("On his yes, set True and retire ...").
   The act is written down, in the code, where only a reader of that file sees it.
4. Who consumes the value: the release and the close (`accepted_reds`, `release_gates`), the live journal
   (`t2_live_run`), every daily reader (`market_data`). All still run the pre-ruling behaviour.
5. The store of what happened: the board (`tools/assignments.py status`) shows F14 (CL-979, CL-984) and F74
   (CL-958) with **closes QUEUED** while their switches read held. The act's owner is about to close.
6. The ledger: 1542 rules twenty items; 1556 (A11) applied one (FEASIBILITY_FROM) on 2026-12-03 only after
   Hussain asked. **Step 6 answers: the record has the act, the board has the owner, nothing joins them.**

Clause (a): the ledger says done, the code says held. That contradiction IS the finding.

## Differential

- **G1 (named gap): no record joins a ruling to the acts it owes**, so the act has no reader after the record.
  Predicts: switches held after their ruling in clusters that were handed (and even closed). **Observed**: 4
  switches, 3 on clusters with a close queued.
- **G2: a dispatch gap only** (the rows were never re-handed after 1542). Predicts: the owning clusters have no
  open hand. **Refuted**: F14 (A9), F74 (A6), F217 (A10), F263 (A15), F130 (A4) were all handed on 2026-12-02.
- **G3: the held tests stopped the flip** (a test pins the held value). Predicts: a session tried and was
  refused. **Refuted**: each held test's own name and comment say it retires on the ruling; no commit tried.
- **G4: the ruling text is ambiguous about the act.** Refuted for the four: 1542 names each literal by name
  (items 16-19).

## Gap (R3)

**Missing:** a declared record of the acts a ruling owes (each held switch: its literal, held value, ruled value,
ruling id, row, the test it retires), and a reader that compares it with the ledger and the code, named at the
moment the ruling is recorded and readable by whoever is about to close the row.

**What the system does today in its absence:** a ruling is recorded, the row is handed, and the held switch's
act lives only in a comment in the file that holds it. Every ledger and register reader reads the ruling done.

**What the mechanism does that the check does not require:** (1) it reads every declared switch on every run,
not only 1542's; (2) its recall guard lists any held literal citing a ruling id that is NOT declared, so a new
held switch cannot escape by not being registered; (3) it names the owner (cluster, open hand, close queued);
(4) `tools/record_ruling.py` prints the acts at record time; (5) a ratified CONDITION (R-CL856-1) is its own
state, not a false owed act.

## Classification

`eng | no`. Report-only reader and a print in the record tool: no money, no venue order, no universe, no
compliance, no amendment, no append-only rewrite, no external send, no new number in a decision path. It flips
NO switch: each act stays its row owner's (and a live-path switch still needs an adopted release).

## Pre-mortem

Assume in a month this failed. (i) A new held switch was written in a form the guard does not read ("kept off
pending ...") and no one declared it: the guard's form is words (grade D). Bound: the guard reads every one of
the nine declared comment blocks (tested), and any form it misses is a row the next audit finds. (ii) The census
printed UNAPPLIED and nobody read it, as reminders are deferred ("it's always next week", source 2 below). The
record-time print and the cluster exit code are the two places it is read; wiring it into `handoff_check` (a
close refused while its rows owe an act) is the stronger route and is a LEFTOVER here (that file is not mine).
(iii) A ruled build or move that is not a literal (1542 items 1-5, 6, 8, 10) is invisible to the census by
design; it is listed by hand in the audit below and owned by its cluster.

## Research, graded

| Grade | # | Source | Verbatim | Scope |
|---|---|---|---|---|
| A | 1 | Mahdavi-Hezaveh, Dremann, Williams, "Software Development with Feature Toggles: Practices used by Practitioners", EMSE 2021 (arXiv 1907.06157) | §5.1 M2 records *"the owner of the feature toggle"*; *"The expiration date is the latest possible date which the developers should remove the toggle from the code."*; §3 *"53% of the release toggles exist for more than 10 releases in Chrome"* | The 53% is second-hand (Rahman et al., MSR 2016, Chrome only). Counts practice use, not effect. Grade note: (peer review; not replicated here) |
| C | 2 | Same paper, practitioner quotes | *"it's always next week"*; *"Our feature flags tend to pile up and we have to occasionally have a "purge""* | Testimony. **Argues against reminders working.** |
| B | 3 | Uber Engineering, "Introducing Piranha", 2020 | stale-flag diffs are *"assigned to the author of the flag for further inspection"*; *"developers don't always prioritize flag cleanup"* | ~2,000 flags removed; stale = telemetry 100% rollout, not a decision record. Paper (ICSE-SEIP 2020) not read: PDF unreadable. Grade note: (Uber, promoting its own open-source tool) |
| C | 4 | Kästner group, Feature Flags page (CMU) | *"Feature flag removal and technical debt around unremoved feature flags seems to be a key (process) challenge."*; *"if the scope of the implementation is not well understood it is easy to make mistakes."* | **Argues the other way on flipping automatically.** Grade note: (essay) |
| B | 5 | Google, SRE Workbook ch. 10 "Postmortem Culture" | *"Without a formal tracking process, action items from postmortems are often forgotten"*; *"Actions items without clear owners are less likely to be resolved."* | Asserted, not measured. Grade note: (Google, sells cloud/SRE) |
| B | 6 | LaunchDarkly docs, "Flag statuses" | readiness *"is a recommendation inferred from the flag's evaluation status"*; *"Review the code and preserve the intended behavior when removing the flag."* | Vendor spec. **Argues for review, not auto-flip.** Grade note: (sells flag management) |

Decide on A: owners and expiry are the recorded practice (1); let B shape: hand the act to a named owner (3, 5)
and keep a human in the act (6); never lean on C, but carry 2 and 4 as the contrary: a list alone is deferred,
and flipping without understanding the scope is the risk. No source measures detection precision for
decided-but-unapplied literals: our own measurement below is the only figure (grade D).

## Reconciliation

Code: four switches held, each comment naming its own act. Vault: CL-1045's row names the same four plus
FEASIBILITY_FROM (now applied, 076131f6). Research: owners plus tracking, with a human doing the act. They
agree; the one disagreement is the vault row's "no reader compares a ruled option against the code's held
switches" against the code's per-file comments: the comments ARE the act's record, unbuilt as a reader
(**an unbuilt intent**). The build reads the declared registry, not the comments, and keeps the comments as the
guard's source.

## Measured on our stores (derived from data, the stores named)

`MILESTONE_LEDGER.md` at 78c2374d, the code at that commit, the board (`tools/assignments.py`), the close queue.

**Leg A, held switches** (module UPPER literals at None/False citing a ruling id within 10 lines): 16 found.
9 are held for a ruling (declared in `HELD_SWITCHES`); 7 are not held (a ruled value, `CROSS_DAY_REUSE` False IS
R-CL604-1; lazy module caches in `loop_background` / `loop_tester`; `UNTHEMED`; `GATES`; `HINDSIGHT_NOMINATES`
False is R-CL481-1's recommended state, ratified 1026). The recall guard reads all 9 declared and none of the 7.

**The census, 2026-12-03:**

| State | Switch | Ruling (addendum) | Owner on the board |
|---|---|---|---|
| UNAPPLIED | market_data.NON_US_ADJUSTED_DEFAULT = False | R-CL984-1 (1542) | F14 / A9, close queued |
| UNAPPLIED | accepted_reds.CLASS_RULING_ADDENDUM = None | R-CL958-1 (1542) | F74 / A6, close queued |
| UNAPPLIED | release_gates.R_CL958_2_ADDENDUM = None | R-CL958-2 (1542) | F74 / A6, close queued |
| UNAPPLIED | t2_live_run.DECISION_PRICE_TIME = False | R-CL979-1 (1542) | F14 / A9, close queued |
| ON_CONDITION | run_specifications.AUX_AVAILABILITY = False | R-CL856-1 (1554: once run 2 reads) | F14 / A9 |
| HELD | disk_watch.RESERVE_FLOOR, forward_separation.NIGHTLY_WRITES, forward_expectation.WALK_FORWARD_READMITTED | R-CL742-1, R-CL880-1, R-CL978-1 (not ruled) | F182 no hand; F230 / A9; F184 / A6 |
| APPLIED | ask_readiness.FEASIBILITY_FROM = "2026-12-03" | R-CL951-1 (1542) | applied 076131f6 (1556) |

**Leg B, every ruled ruling id since addendum 500**: 234. **Leg C**: 43 have no commit citing them on or after
their ruling day. Read by hand, by each one's ruling sentence: 36 ratify provisionals already built and in force
(R-F21-1 at 776; R-F105-2..5 and R-F107-1..3, one blanket approval at 872; R-F108-2, R-F108-3; R-CL416-1..3 "built
as ruled"; R-F121-5, R-F121-6; R-CL473-2..4 "accept all four as built"; R-F07-2, R-F07-3 "accepted as built";
the thirteen of the 1095 batch; R-CL611-2, R-CL611-3; R-F92-1 "built here"; R-CL914-1 "S7 as built", R-CL914-2
"the bar is kept"), and none of their ids is cited by a held switch, so leg A finds no act of theirs held.
R-F97-1 / CL-726 was applied (`alerts/rules.py:422`). R-LAW-5 deferred §28.H to a draft (a deferral, not an
act). R-CL286-1 and R-CL856-1 are conditional (a live feed; run 2). R-CL814-2 is 1542 item 19's (r2), owed.
The "as built" reading of the blanket batches is the ruling sentence's, not a re-check of each build. **The past shows no held switch left after its ruling**: the shape began with the
held-switch PROVISIONAL builds of 2026-12-02 (ledger 0766b79b's "only the live act waits", 2026-11-20, and the
2026-12-01 "a ruling never parks a build"), which is why 1542 was the first batch to leave four.

**Audit: addendum 1542's twenty, each act** (code, ledger 1543-1556, commits since):

| Item | Ruling | Act owed | State 2026-12-03 | Owner |
|---|---|---|---|---|
| build | 1 | R-CL1017-1 | not built | F72 POOLED (no hand) Grade note: the occasion reader's wiring onto the DEFERRED list |
| 2-5 | R-CL790-1/2, R-CL794-1, R-CL795-1 | build D5; five scenarios to BLOCKED; four id spaces in id_registry; §51 gap recorded | not done | F203 / A2, handed 2026-12-03 |
| the | 6 | R-CL989-1 | not done | F263 / A15, close queued Grade note: two repairs (LEAD reading; WRONG/STALE lines read) |
| 7, 9, 12, 13 | R-CL994-1, R-CL881-1, R-CL816-1, R-CL691-1 | none (as built / stands) | applied | - |
| accepted-reds | 8 | R-CL516-1 | not done | F130 / A4, close queued Grade note: entry, `_f59_print`, test_cl474 GF59 move with the gate |
| 10 | R-CL774-1 | Rd-1 retry block and the test_cl140 pin change | not done | F217 / A10, close queued |
| 11 | R-CL951-1 | FEASIBILITY_FROM | APPLIED 076131f6 | F259 / A11 |
| 14 | R-CL729-1 | a release running fh\|300, adopted | his act (adoption) | F208 / A15, close queued |
| 15 | R-CL1006-1 | quote-sampling day for ATEYY, AIQUY | his act | F10 / A13 |
| 16-17 | R-CL958-1/2 | the two literals | UNAPPLIED | F74 / A6, close queued |
| 18 | R-CL979-1 | DECISION_PRICE_TIME, retire held test | UNAPPLIED | F14 / A9, close queued |
| 19 | R-CL984-1 (+ R-CL814-2 r2) | NON_US_ADJUSTED_DEFAULT, retire held test; re-check three HOLDs | UNAPPLIED | F14 / A9, close queued |

Rulings-tickets' "closed with ruling still owed" rows (`alerts/rulings.closed_row_audit`) are a different shape
(a ruling never GIVEN on a closed row) and are out of this row's mechanism; they stay on that list.

**Simulation leg (planted run):** tests/test_cl1045_ruled_acts.py

No figure, threshold or policy moves: the census is a reading and flips nothing. Plants: a switch held after
its ruling (UNAPPLIED), an undeclared held switch (the guard), an id the addendum says is "Not ruled" (the plant
caught a real defect in the first build: `Not ruled` with a capital N was read as ruled, which 1542's own
"Not ruled here:" list would have tripped). Twins: flipped (APPLIED), unruled (HELD), condition (ON_CONDITION),
gone (MISSING), "held at" a stage (not the held form). On HEAD before the build the module does not exist: every
node fails at import.

## Break-test before adopting

- Reused holdout: none; no fit.
- Hindsight labels: the registry was written from 2026-12-03's comments; the guard is the forward check that a
  later switch is declared.
- Small N per cell: nine switches. The census claims nothing statistical; its limit is recall of the guard's
  word form, tested on the nine.
- Uncounted trials: one regex revision (the HELD form's `re.I` read "held at"; the capital-N "Not ruled"),
  both recorded here.
- Cost differences: none.
- A settled ruling it re-opens: none. It applies no ruling and re-asks none (R2): it reads the ledger's.
- An existing module it duplicates: `alerts/rulings.ruled_build_audit` (rulings naming NO row), `provisionals`
  (a provisional's settlement), `health/ruled_behaviour` (is enforcement proven by a plant). None reads a ruled
  switch's value. `ruled_acts` reuses `ruling_record.split_top` / `is_ruled_segment` / `cluster_of` and
  `assignments.open_owner` / `close_jobs`; it adds no second reader of rulings segments.

**Agreement:** the three legs agree: the code holds the act, the ledger rules it, the research says an act with
no owner and no tracker is forgotten; they DISAGREE only on whether a list suffices (the contrary sources say it
is deferred), which is why the close-time refusal is named as the stronger route and left as a LEFTOVER.

## LEFTOVERS

- `tools/handoff_check.py`: refuse a close while `tools/ruled_acts.py --cluster K` exits 1 (not this claim's file).
- The four UNAPPLIED acts and 1542's unbuilt items above belong to their clusters' owners; amos-assistant routes.
