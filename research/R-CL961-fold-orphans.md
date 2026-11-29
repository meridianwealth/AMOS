# R-CL961 — the close refuses a hand whose fold left a register item OPEN with no open carrier (F74-STANDING-REDS-UNOWNED, CL-961)

Session A6, worktree wt-A6, 2026-11-29. Handed by amos-assistant (F74 rows CL-980, CL-961, CL-958; order confirmed
2026-11-29). Row: vault `05-build/open-items.md`, CL-961, needs-a-ruling **no**.

## Route (R4)

**The claim, with its file and quote.** Vault `05-build/open-items.md`, row CL-961: *"a fold that marks the LAST CL
row carrying a register item FIXED or FOLDED leaves the item open with no carrier: `tools/fold_clusters.py --check`
(LF13.09) read 3 unowned open items on 2026-11-18 and 11 on 2026-11-20"*; *"the fold closes a row without reading
which register items that row was the last carrier of; `--check` names the orphan afterwards, and nothing refuses,
closes or re-carries it, so the count only grows"*.

1. **Own cached data, before any literature.** `py -3.14 tools/fold_clusters.py --check` on this tree
   (HEAD ac8dccde, vault 874ce50), 2026-11-29: `UNOWNED OPEN ITEMS (13)`. The count grew AFTER the row was logged
   (11 -> 13): CP-POSTONLY (its only carrier CL-803, F206, folded DONE) and CR-DATA-GATE (CL-814, F03, and CL-815,
   F131, folded DONE). The claim survives and is still growing.
2. **The failing thing's own docstring.** `tools/fold_clusters.py` `unowned_items`: *"is owned only when some CL
   row that is itself OPEN and IN A CLUSTER carries it"* — a reader, named as one. `--check` prints *"Close it with
   evidence, or give it a CL row through tools/log_fault.py and name it in CARRIES"* and returns non-zero; nothing in
   the fold path calls it.
3. **The provenance and its scope.** CL-771 (F202, addendum 1290) built the reader and its nightly
   (`adaptive_apex/health/assignment_health.py` `unowned_findings`). Its scope was *naming* the 45 it found and
   carrying or closing each; it did not put the reading at the act that creates an orphan. So CL-771's fix is true
   of its scope and this is the next gap, not a contradiction.
4. **Who consumes the value.** The board's nightly (AMBER), `--check` (a human). The close
   (`adaptive_apex/governance/handoff_check.py`, checks R/B) read only *"every row of the cluster is folded"* —
   it never read the items a row carried.
5. **The store that records what happened.** The 13 orphans, each with its carriers (measured below). One is this
   session's own: G35 / CP-GATE-NORMALISE, left OPEN by vault 059ed25 (CL-804's Status cell, F156). F156's close
   (-308) was QUEUED on that state, and check R read *"every row folded"*.
6. **The ledger.** No ruling on CL-961; the row says needs-a-ruling *no*. CL-771's addendum 1290 is its predecessor.
   **Step 6 answered:** the defect claim survives every step, with the file and quote above.

## Check what exists

`tools/capability_inventory.py --check` for `orphan`, `carrier`, `unowned`, `last carrier` (2026-11-29): the one
reader is `fold_clusters.unowned_items`, read by `assignment_health` (nightly) and `--check`. The fold applier
(`adaptive_apex/governance/fold_apply.py`) and the close runner's fold (`fold_runner.py`) edit `CL_DISPOSITION` /
`FOLDED_CL_IDS` and read no register item. Nothing refuses at the fold or at the close. The build REUSES
`unowned_items` (one new parameter); it adds no second reader.

## Differential

- **G-a: the close never reads the items a hand's rows carried.** *Separating evidence:* `handoff_check.check_rows`
  computes `unfolded` from the cluster's rows alone; F156's queued close read R `ok` with CP-GATE-NORMALISE orphaned
  by its own row (`tools/handoff_check.py F156-DISCOVERED-BASIS-MISATTRIBUTED --no-tests`, before the build).
- **G-b: the fold applier should refuse.** *Separating evidence:* most folds are hand edits (this session's F74 fold
  f24c219f, F156's b42fee28) that never pass through `fold_apply`; a refusal there misses them. And `fold_apply` is
  pure text-in/text-out with no register read by its own contract. **Rejected as the locus**, and not needed: the
  runner folds only a cluster whose close PASSED, so a refusal at the close covers the runner too.
- **G-c: the register's item rows should be auto-closed when their last carrier closes.** *Separating evidence:* 10
  of the 13 orphans were made by rows folded INTO the item (`CL_DISPOSITION` value = the item), i.e. the residue
  was deliberately moved there and the item's work is NOT done (CL-771's "circular" shape). Auto-closing would
  record unfinished work as finished. **Rejected.**
- **G-d: the count is a reporting defect (CL-771's reader is wrong).** *Separating evidence:* each of the 13 was read
  against its carriers (table below): every one is a real OPEN Status with every carrier closed. The reader is right.

Recorded: `fix_loop.py diagnose CL-961 --klass K15 --locus adaptive_apex/governance/handoff_check.py ...`.

## Gap (R3)

**Missing:** a refusal at the act that creates an orphan. A hand's fold may close the LAST open carrier of a
register item whose Status still reads OPEN, and the close passes it.
**What the system does today in its absence:** the close reads *"every row folded"* and passes; the item is named
the next night by CL-771's reader and by nobody's hand, so the count only grows (3 -> 11 -> 13).
**What the mechanism does that the check does not require:** it reads the close's OWN live set (after the fold
note's rows are subtracted, CL-676), so a runner fold that has not landed yet is judged as the fold it will be; it
names the folded carrier rows and the two honest exits; it fails closed (an unreadable carrier reading is said as
UNVERIFIED, never read as no orphan); and `--check` now names the last carriers of every past orphan, so each has a
fold to go back to.

## Classification

Governance tooling (the close's check R and a register reader). Not money, a venue order, the universe or compliance;
not a §51 or §46.3 amendment; no append-only rewrite (a register Status cell edited the way every fold edits one, the
old reading struck); no external send; **no new number in a decision path** (the 13 is a measurement, not a
threshold). It does change which closes pass — a hand that orphans an item is now refused — which is the mechanism
the row names as missing (*"nothing refuses"*). Within the delegation interval; no ruling.

## Pre-mortem

*Assume this failed in a month — why?*
1. **Peers' closes go red for orphans they did not make.** Guarded: only orphans whose carriers include a row of THIS
   hand (`a.all_rows`) refuse; a past hand's orphan stays with `--check` and the nightly (twin
   `test_twin_an_orphan_another_hand_made_does_not_refuse_this_hand`).
2. **The reading is slow or throws inside the close.** It is the same index read `register_copy_notes` already does;
   a throw is named UNVERIFIED in R's detail, never a silent pass.
3. **A hand legitimately folds a row into an OPEN item that another OPEN row still carries.** Not an orphan: the
   reader requires every carrier closed (twin `test_twin_while_its_carrier_is_open_the_item_is_owned`).
4. **A builder "cures" the refusal by flipping the item's Status without the work.** Not preventable by code; the
   refusal names *"close it with its evidence (its Status cell, citing the build)"*, so the cure is on the record
   and reviewable.
5. **The runner fold path.** Its rows are still live at the close; `verify` subtracts the note's rows before reading
   orphans (`test_a_fold_note_row_counts_folded_for_the_orphan_reading`).

## Research (graded)

| Grade | # | Source | What it says, scoped |
|---|---|---|---|
| A | 1 | E. F. Codd, *A Relational Model of Data for Large Shared Data Banks*, CACM 13(6), 1970 | Introduces the foreign key: a reference must resolve to an existing row. Our "item carried by a row" is a reverse reference whose dangling end is the orphan. |
| A | 2 | ISO/IEC 9075:1992 (SQL-92), referential constraints: `ON DELETE RESTRICT/NO ACTION` and `DEFERRABLE INITIALLY DEFERRED` (normative standard, implemented and replicated across every major RDBMS; not a paper) | A delete that would leave a dangling reference is REFUSED; a deferred constraint is checked at COMMIT, not at each statement. Maps exactly: hand folds are intermediate statements, the close is the commit, so the check belongs at the close. |
| A | 3 | P. Helland, *Life beyond Distributed Transactions: an Apostate's Opinion*, CIDR 2007 (peer-reviewed position paper; an argument, not a measurement) | **Argues the other way:** at scale, cross-entity constraints should not be enforced synchronously; detect and compensate ("apology") instead. Scoped: his case is many independent entities with no single commit point. Ours has one — the close, serialised by the close queue — so a refusal is cheap. His point SHAPES the build: keep detection-and-compensation (`--check`, the nightly) for orphans no current hand made. |
| D | 4 | CL-771 / addendum 1290 (this estate) (own measurement) | 45 orphans read by hand; 15 were circular folds — rows folded back INTO the open item. Shapes G-c's rejection. |

Decide on A (1, 2): refuse at the commit point. Let B shape: none needed. C: none used. E: none.

## Reconciliation

- **Code (what runs):** the close checks a hand's rows are folded and nothing about the items those rows carried;
  `unowned_items` exists and is read only after the fact.
- **Vault (what was ruled):** CL-771's row and `--check`'s own words — *"Close it with evidence, or give it a CL row
  ... and name it in CARRIES"* — say an orphan has two exits. Nothing ruled that a fold may leave one.
- **Research (what is known):** refuse a dangling reference at commit (SQL-92 deferred RESTRICT); compensate where
  there is no commit point (Helland).
- **Why they disagree:** an **unbuilt intent**. CL-771 built the reading and its exits; the act that makes an orphan
  was never wired to it.

## Measured on our stores

Measured on this tree (HEAD ac8dccde, vault 874ce50, live register), 2026-11-29, derived from data:
`fold_clusters.unowned_items()` with each member's cluster and `CL_DISPOSITION`.

| Item | Last carrier(s) and how each closed |
|---|---|
| CP-GATE-NORMALISE | CL-804 (F156) DONE — **this session's fold**, vault 059ed25 |
| CP-POSTONLY | CL-803 (F206) DONE |
| CR-BARCLOSE-OWNER | CL-62, CL-83, CL-182 (F43) folded INTO the item |
| CR-BOUNDARY-OWNER | CL-95 (no cluster), CL-96, CL-184, CL-185 (F62) folded INTO |
| CR-CHECK-CAN-ANSWER | CL-20, 88, 163, 349 (F20), 118 (F31), 119, 134 (F37), 136 (F39) INTO; CL-812 (F20) DONE |
| CR-CROSS-ASSET-PANEL | CL-130 (F33) INTO; CL-811 (F14) DONE |
| CR-DATA-GATE | CL-39, 40, 41, 54, 308, 415 (F03) INTO; CL-814 (F03), CL-815 (F131) DONE |
| CR-PILOT-TRADE-UNIT | CL-37, CL-38 (F198) INTO |
| CR-TRUSTED-PREFIX | CL-142, 183, 482, 864, 873 (F43) INTO |
| HC-GOV-INTERVAL | CL-93 (F21) INTO; CL-824 (F20) DONE |
| HC-PERSIST-ASK | CL-783 (F12), CL-786 (F198) DONE |
| HC-ZERO-TOLERANCE-RAISE | CL-114 (F201) INTO |
| M14-E24 | CL-798 (F72) DONE |

**Simulation leg (planted run):** tests/test_cl961_fold_orphans.py

**The replay.** No figure, threshold or weight moves, so no `mc_` gate is owed by step 13's
trigger; the leg is a replay on the shipped path. (a) At vault 059ed25 — the commit of CL-804's fold — the reader
names CP-GATE-NORMALISE with `members == ['804']` and check R refuses F156's hand
(`test_plant_the_real_fold_of_cl804_is_refused_at_its_own_vault`). (b) The live close,
`tools/handoff_check.py F156-DISCOVERED-BASIS-MISATTRIBUTED --no-tests`, read on this build: *"BAD R register
item(s) left with no open carrier - CP-GATE-NORMALISE reads OPEN and its last open carrier(s) ['CL-804'] were folded
by this hand (CL-961)"*. (c) After the cure (G35 Status FIXED with CL-804's evidence, vault 7c547572): *"ok R every
row folded"*, and `--check` reads 12. **Scenario coverage against the research:** SQL-92's two shapes, an immediate
delete (hand fold before the close) and a deferred one (runner fold after it), are both planted.

## Break-test before adopting

- **Reused holdout / hindsight labels / small N per cell:** no model or sample; N/A, stated.
- **Uncounted trials:** one design built; G-b and G-c were rejected on evidence above, not tried and dropped.
- **Cost differences:** one extra index read per close, the same read `register_copy_notes` already makes.
- **A settled ruling it re-opens:** none. CL-771's ruling named the exits; this enforces them at the close. CL-676's
  runner fold is unchanged (its note subtraction is reused, not altered).
- **An existing module it duplicates:** none; `unowned_items` is reused with one parameter.
- **What broke while building:** a source-text test (`test_cl890_register_copies.py`
  `test_the_close_reads_the_copies_only_when_it_reads_the_live_register`) pins the call's literal
  `copy_notes=copy_notes, copies_unread=copies_unread`; the code was shaped to keep it, the test untouched.

## Residue (STILL OPEN, not this build's to resolve)

The 12 past orphans above, minus G35, each owned by the clusters named. Each needs its item read against the code
and either closed with evidence or given an open carrier (CL-771's route). Routed to amos-assistant in the W6
report with the table, not resolved here: the items are other clusters' work.

**Agreement:** code, vault and research agree on the locus (the commit point, i.e. the close) and on the two exits;
they DISAGREE only on synchronous enforcement, where Helland argues against it — reconciled by scope (one serialised
commit point here) and kept as the detection path for orphans no current hand made.
