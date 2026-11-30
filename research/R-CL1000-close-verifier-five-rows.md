# R-CL1000 — five readers of the close's own records that disagree with the record's owner (F91-SESSION-ACCOUNTABILITY: CL-1000, CL-982, CL-983, CL-985, CL-908)

Session A14, worktree wt-A14, 2026-11-30. Handed from batch B-2026-11-30 (Hussain, 2026-11-30: "approved"). Five rows, one mechanism: **a reader that restates a grammar or a rule its owner already states, and restates it narrower.** Each row's reader departs from an owner that exists in this tree: the ledger's seam (`ledger_stage.FILES_SEAM`), the register's row grammar and split (`alerts/rulings._fault_rows`, `id_registry._cells`), the claim route's reservation (`fold_claims.decide`), and the report's form (`assignments.SECTIONS`). None needs a ruling: each row's Needs-a-ruling cell reads `no`, none touches money, a venue order, the universe, compliance or an append-only rewrite, and no NEW number enters a decision path.

## Route (R4, drill step 2)

Each claim is stated with its FILE and QUOTE, and with the step that answered it.

- **CL-1000.** `adaptive_apex/governance/handoff_check.py` `leftovers_lines`: *"if s.startswith(("RULINGS:", "FILES:", "*Dated", "## "))"*; FIX_DRILL.md step 19: *"an addendum with `RULINGS:` and `FILES.` seams"*. Step 2 (the function's own docstring, *"or RULINGS:/FILES:"*) states the narrow rule; step 4 (the consumer) names the second reader of the same seam, `_files_line_tests`: *"re.search(r"^FILES:(.*)$", block[2], re.M)"*. Step 5 (the record): the ledger holds 490 lines beginning `FILES. ` and 669 beginning `FILES: ` (A7's count, CL-1000's row). **Clause (a): the drill and the checker are two owners that disagree, and that is the finding.** The seam already has an owner that reads both: `adaptive_apex/governance/ledger_stage.py` *"FILES_SEAM = re.compile(r"^FILES[.:]", re.M | re.I)"*.
- **CL-982.** `handoff_check.open_fault_rows`: *"if not line.startswith("| **CL-"):"* and *"if len(c) == len(FAULT_LOG_HEADER) and cid.replace("CL-", "") not in CL_DISPOSITION:"*. Step 4 (who consumes) **narrowed the claim**: the row says *"the cluster can close past it"* through check R, but R reads `live_open_rows()` = `fold_clusters.open_rows()`, which reads the id index (`i.prefix == "CL" and i.is_active and (i.local not in CL_DISPOSITION or status_reads_open(i))`), and that index sees a mis-shaped row. So R is not bypassed. The three consumers of `open_fault_rows` are `_judge_reds` (a red is excused only by an OPEN row), `tools/promote.py` (*"open_faults = set(HC.open_fault_rows())"*: a carried red must cite an open fault) and `read_fold_gates`. Each reads a dropped OPEN row as CLOSED and refuses for a reason that is not true. The defect survives (clause (b): nothing explains the drop), with its consequence corrected.
- **CL-983.** `scripts/backfill_external_discoveries.py` `split_row`: *"if ch == "`": in_code = not in_code"* and *"if ch == "|" and not in_code:"*, with no escape handling. Step 3 (provenance) answered it: the GFM spec, carried from R-CL788 §5.2 below, says the escaped pipe is the form and a bare pipe splits even inside a code span. `id_registry._cells` implements the spec; `split_row` departs from it. Step 4 found a **second copy**: `scripts/rescore_fault_log.py` `split_row` is the same body, and its consumer reads the Where tokens, the Status and the Register row.
- **CL-985.** `adaptive_apex/governance/fold_claims.py` `check_commit`: *"if not held:"* then *"return []"*. `decide`'s docstring: *"CL-701 (F91, 2026-11-13): a WAITING ALONE claim RESERVES"* and *"F247 / CL-930 (2026-11-20): an ORDINARY waiting claim reserves too, but only the units it WANTS"*. Step 5 (the record): claims ledger row 4102 shows A3's ALONE wait wanting *"adaptive_apex/health/benchmark.py::module::FAULT_CLASS", "tools/fold_clusters.py::module::CLUSTERS"*, the two units A2 then committed at ca36d8d0. **Clause (a) again: the claim route and the commit route are two owners of one rule.**
- **CL-908.** `tools/assignments.py`: *"body = json.loads(a.file.read_text(encoding="utf-8"))"*, unguarded; the `report` parser's `--file` carries no `help`. Step 2 (the tool's own docstring) states the form: *"The file is a JSON object with the keys landed, rulings, provisionals, still_open and suite"*, but `--help` does not print it. Step 4 **refuted one clause of the row**: *"a missing key is recorded as an empty section without a word"* does not hold, because `assignments.record_handoff` refuses it (*"the report lacks section(s) {missing}: each says 'none' when empty"*). What survives: the traceback on any non-JSON file, an AttributeError on a JSON list, and a key spelled otherwise (`still open`) dropped in silence, the refusal then naming only the section it lacks.

## Check what exists (drill step 3)

`tools/capability_inventory.py --check`, run 2026-11-30 per noun:

- "FILES seam" names `tools/stage_ledger.py`, which reads the seam through `ledger_stage` and holds no grammar of its own.
- "misshaped" names `alerts/rulings.py`, the owner mirrored for CL-982.
- "split_row" names `scripts/backfill_external_discoveries.py` and `scripts/rescore_fault_log.py`, both fixed here.
- "reservation" names 15 modules, none of them the claim or commit route's reservation, which lives in `fold_claims`.
- "fault row reader" and "report form" match nothing. That is not proof of absence; the reading below found the owners.

Every owner reused here was found by reading the code named above (`ledger_stage.FILES_SEAM` and `RULINGS_SEAM`; `alerts/rulings._fault_rows` and `misshaped_fault_rows`; `id_registry._cells`; `fold_claims.overlap`, `decide` and the fold's `waiting`; `assignments.SECTIONS` and `record_handoff`'s refusal). Each build reuses its owner, and nothing new duplicates one. The one new reader, `handoff_check.misshaped_open_rows`, mirrors `rulings.misshaped_fault_rows` and does not import it. The reason: `rulings._fault_rows` re-escapes cells and skips a missing file, while the close reads its own `FAULT_LOG_REL`, which it already reads. Both now share the row grammar `^\|\s*\*\*(CL-\d+)\*\*`.

## Differential (drill step 4)

- **CL-1000.** (i) The checker's seam list is narrow (the finding). (ii) The addenda are malformed and the drill is wrong. Separated by the drill's own text (step 19 spells `FILES.`) and the ledger: 8 addenda (1339, 1368, 1419, 1431, 1432, 1441, 1446, 1447) run straight into `FILES.`, every one written by the route. Under (ii) the cure would be an append-only rewrite of eight addenda, which S6 forbids, and that is how A7's close came to be held.
- **CL-982.** (i) The reader drops rows (the finding). (ii) The register has no such rows, so this is no defect. Measured: 0 of 997 rows mis-shaped today (below), so (ii) holds for today's VALUE and says nothing of the mechanism: clause (c), a declared gap explains the absence of a measurement, never its value. The planted unpadded row (`|**CL-n**|`), Obsidian's re-render form (POINTERS, the 2026-10-08 writer), is dropped on HEAD.
- **CL-983.** (i) The splitter departs from the spec (the finding). (ii) The rows are mis-written. `_cells` reads all 997 rows at the header's width, so every row is well formed by the spec, and (ii) is refuted.
- **CL-985.** (i) The commit route lacks the reservation (the finding). (ii) A2 should have read its own WAIT and not committed: a discipline fault, not a code fault. (ii) is rejected because a reservation that binds only those who read their own output is the silent-acceptance RFC 9413 warns of, and the route already refuses peer-held units. (iii) An ALONE wait should freeze every unclaimed commit, as it freezes every new claim. Rejected below (Break-test).
- **CL-908.** (i) The verb does not name its form (the finding). (ii) The builder misread W6. W6 names five SECTIONS and no format, so the builder read it rightly, and (ii) is refuted.

## Gap (R3, drill step 5)

The close's verifier and its neighbours each restate a grammar or a rule whose owner already exists, and restate it narrower, so a record that is right by the owner reads wrong to the reader. **What the system does today in its absence:** a correctly tagged leftover reads untagged and holds a finished hand's close (CL-1000), and the 185 addenda naming tests on a `FILES.` line never put those tests into the close's selection. An OPEN fault row an editor re-renders is read as CLOSED by three consumers (CL-982). Twelve fault rows are written into the H63 ledger and the re-score from shifted cells (CL-983). A commit lands inside a reservation the claim route printed (CL-985). A report the assistant writes in the form the drill names ends in a traceback, or loses a section key in silence (CL-908).

**What each mechanism does that its check does not require:**

- CL-1000: reading the seam through its owner also fixes `_files_line_tests`. No check asked for that, and it changes which tests 185 addenda add to a close.
- CL-982: a mis-shaped OPEN row is NAMED (`misshaped_open_rows`), not only kept.
- CL-983: the second copy in `rescore_fault_log.py` is fixed too, and 11 rows beyond CL-306 are read right.
- CL-985: an ORDINARY wait's wanted units are protected from commits as well as an ALONE wait's.
- CL-908: `--help` names the form, and a key outside the form is refused by name.

## Classification (drill step 6)

Engineering. Nothing here is money, a venue order, the universe, compliance, a §51 or §46.3 amendment, an append-only rewrite or an external send, and no new number enters a decision path. One POLICY moves: the commit route refuses a unit another session's earlier waiting claim wants (CL-985). It is the commit-side reading of rules already ruled (CL-701, CL-930), not a new rule. It is stated here so the assistant can weigh it: the recommendation is that no ruling is owed. Every row's Needs-a-ruling cell reads `no`.

## Pre-mortem (drill step 7)

Assume this failed in a month. Why?

1. **CL-1000's `_files_line_tests` change put more tests into closes**, and one of them is red for a reason the cluster does not own. The close then reads a T red it did not read before. That is the mechanism working (the addendum named the test), and a red that is not the cluster's is excused through the existing E0-E6 route. Watch: the first closes after landing.
2. **`RULINGS_SEAM` and `FILES_SEAM` are case-insensitive**, so a LEFTOVERS bullet's wrapped continuation line beginning `Files: ...` would now end the block. No such line exists in the 8 blocks measured, and a wrapped bullet starting with that word is improbable. A LIMIT.
3. **CL-985 refuses a commit that would have been harmless**, for example a session landing its own research note on a path a waiting claim happens to want. The refusal names the waiter and the way out, and no live wait exists today (0 waiting claims measured). The wider ALONE reach (iii) is deliberately not taken.
4. **CL-908's unknown-key refusal blocks the assistant** if its report files carry extra keys (`cluster`, `session`). Checked before landing, in Own measurement below.
5. **CL-983's loud refusal (`fault_rows` raising on a row at another width) stops the backfill** on one bad row. It did that before too (the same SystemExit), and today no row is mis-shaped.

## Sources, graded (drill step 8)

Carried from `research/R-CL788-register-shape-confirm.md` §5 (A4, 2026-11-20), where each quote was fetched and verified. They were not re-fetched here.

| Grade | Source | Quote (verified in R-CL788 §5.2 unless marked) | Scope |
|---|---|---|---|
| A | GitHub Flavored Markdown Spec, §4.10 "Tables (extension)", https://github.github.com/gfm/ (the published normative spec) | *"Include a pipe in a cell's content by escaping it, including inside other inline spans:"* (Example 200); *"If there are greater, the excess is ignored:"* | **Decides CL-983**: the escape is the form, and a reader that splits an escaped pipe or keeps a bare one departs from the spec. The renderer's leniency is why a shifted row passes in silence (CL-982, CL-983). |
| A | RFC 9413, "Maintaining Robust Protocols" (Thomson, Schinazi, IAB, 2023) | *"Tolerating unexpected input instead conceals problems, making it harder, if not impossible, to fix them later."* (§4.2); *"negative consequences to interoperability accumulate over time if implementations silently accept faulty input."* (§2) | Shapes CL-982, CL-983 and CL-908: name or refuse loudly, never guess, never drop in silence. Network protocols, carried to internal records by our own reading. |
| A | RFC 1122 §1.2.2 "Robustness Principle" (Braden 1989), **argues the other way** | *"Be liberal in what you accept, and conservative in what you send."* | Read against CL-908 (accept headed text?) and CL-1000 (accept both spellings?). Reconciled below. |
| B | Gray and Reuter, *Transaction Processing: Concepts and Techniques*, 1993, ch. 7-8, the FIFO lock queue (cited in `fold_claims.decide` for CL-930; **not re-read here**, not quoted) | (not quoted) | Shapes CL-985: a queued lock request reserves its place against later requests on the units it wants. It says nothing of a write by a party that never asked for the lock, which is the case here. |
| E | Our own: replay A2's 2026-11-20 commit against the claims ledger's shape, and a planted fault row of each kind | — | Run as the planted run below. |

Not found: any source on a test-selection reader missing one spelling of a seam. CL-1000 rests on the drill's own text and our measurement.

## Reconciliation (drill step 9)

- **Code (what runs):** five readers, each narrower than an owner in the same tree.
- **Vault and ledger (what was ruled):** FIX_DRILL step 19 spells `FILES.`. CL-701 and CL-930 ruled the reservation for claims. CL-788 made the rulings reader name mis-shaped rows and left `open_fault_rows` and `split_row` "out of this build" (R-CL788 section 6). Addendum 733 and the 2026-10-15 addition name five sections and no format.
- **Research (what is known):** the spec makes the escape the form (A). Silently tolerated input conceals faults (A). RFC 1122 argues for liberal acceptance (A, the other way).
- **Why they disagree:** UNBUILT INTENT in every case. Each owner was built, or widened, after its reader: `FILES_SEAM` reads both spellings and `leftovers_lines` predates its use; CL-788 named the gap in `open_fault_rows` and `split_row` and scoped them out; CL-701 and CL-930 built the claim side only; the report form lives in a docstring `--help` does not print. Not a stale document and not an overturned assumption.
- **Reconciled picture:** read through the owner. RFC 1122 and RFC 9413 are reconciled by **what is documented**. Both spellings of the seam are the record's own (the drill writes one, the ledger holds both), so accepting both is accepting the form, not tolerating a fault. Headed text is not a documented form of the report, so it is refused with the form named, not guessed at.

## Own measurement (drill step 10)

Measured on this tree (ae5f5d9b) and the live stores, 2026-11-30, by `measure_f91.py`, `m983c.py` (scratchpad, read-only):

- **CL-1000:** 8 addenda whose LEFTOVERS block runs straight into a `FILES.` line (1339, 1368, 1419, 1431, 1432, 1441, 1446, 1447), and on HEAD each block's items absorb that line. 185 addenda name test files on a `FILES.` line, which `_files_line_tests` reads as none; 346 do so on a `FILES:` line. Newest such `FILES.` addenda: 1439, 1441-1444, 1446-1448.
- **CL-982:** 997 fault rows in the live log; all 997 written padded (`| **CL-`); 0 mis-shaped by `_cells`. `open_fault_rows` returns 122 open rows before and after the fix (the same set), and `misshaped_open_rows` names none.
- **CL-983:** against `_cells`, cell for cell, escapes and whitespace normalised: **12 of 997 rows read differently, not the 1 the row states**. CL-306 has its trailing cells (Owner, Needs a ruling, Register row, Status) shifted. CL-165, CL-225, CL-289, CL-620, CL-705, CL-788, CL-824, CL-847, CL-888, CL-971 and CL-996 have Fault (3 rows), Where (6) or What-happens-today (11) shifted. Those cells are what the backfill writes into H63 (`what_was_missed`, `why_missed`) and what the re-score reads its tokens and Status from. After the fix: **0 of 997** differ, for both readers.
- **CL-985:** the live claims ledger holds 494 wait rows, 22 of them ALONE. Row 4102 (A3/F21's ALONE wait) wanted exactly the two units committed at ca36d8d0. Today: 4 active holdings and 0 waiting claims, so the new refusal binds nothing at landing.
- **CL-908:** A6's refusal is reproduced by the plant (`json.decoder.JSONDecodeError: Expecting value: line 1 column 1 (char 0)` on headed text; `AttributeError: 'list' object has no attribute 'get'` on a list). The survey of real report files for extra keys is recorded in THE BUILD below.

**Simulation leg (planted run):** tests/test_cl1000_files_seam.py

No figure, threshold or rate moves in any of the five builds, so the leg is a planted run per row (CL-888's form), not a Monte Carlo: `tests/test_cl982_misshaped_open_rows.py`, `tests/test_cl983_backfill_split_row.py`, `tests/test_cl985_reserved_commit.py` and `tests/test_cl908_report_form.py` alongside the file named on the line. Each plant was run on HEAD's code and seen RED for the measured reason; each twin was green on HEAD (THE BUILD, Plants).

## Break-test before adopting (drill step 14)

- **Reused holdout / hindsight labels:** the plants are the faults as measured (addendum 1446's shape, claims row 4102's shape, A6's file), written before the fixes. The 12 CL-983 rows were found by the measurement, not chosen.
- **Small N per cell:** CL-985 rests on one observed breach (ca36d8d0) and CL-1000 on 8 addenda. Neither build estimates a rate, so N bounds no figure.
- **Uncounted trials:** one test expectation was corrected before landing (CL-982's bare-pipe row has 12 cells, not 11; `|ρ|` adds two pipes), disclosed. One test was removed before landing: a live-log reading in the CL-983 file would have been a live-state test in the code lane, so that measurement lives here instead.
- **Cost differences:** none; no cost figure is read.
- **A settled ruling it re-opens:** none. CL-985 carries CL-701 and CL-930 to the commit route and stops short of (iii), refusing every unclaimed commit during an ALONE wait. (iii) would extend a ruling's reach beyond what was ruled: `decide`'s ALONE reach orders CLAIMS, and no ruling asked to stop the estate's unclaimed commits.
- **An existing module it duplicates:** none. Each build deletes a restatement in favour of its owner (`FILES_SEAM`, `_cells`, `overlap` with the fold's `waiting`, `SECTIONS`). `misshaped_open_rows` mirrors `rulings.misshaped_fault_rows` for its own file read and shares the row grammar.

**Agreement:** the three legs agree that each reader departs from an owner that already exists (the code read above; R-CL788 §6 scoped two of them out by name; the GFM spec decides the split), and that the cure is to read through the owner and refuse loudly what no form names (RFC 9413, our measurement of 12 shifted rows and 8 absorbed seams). They DISAGREE on acceptance: RFC 1122 would accept headed text in a report. That is reconciled by documented form (both seam spellings are the record's own; headed text is no form of the report), and it stays a judgement, not a measurement. No leg measures how often CL-985's refusal will bind; the ledger's 22 ALONE waits in about a month say it will be rare.

## Contract (drill step 11)

These rows are register rows, not health work orders, so they have no `fix_loop.py` queue entry. The contract is written here and recorded with `progress`.

- **Goes quiet:** `handoff_check F243-SECTION18-REGISTRATION-UNENFORCED --no-tests` stops reading BAD L on addendum 1446's last bullet, at the first run after landing. The nightly's LEFTOVER_LOST stops naming the 8 addenda for a `FILES.` run-on. `misshaped_open_rows` stays empty while the log stays well formed.
- **Must NOT move:** check R's verdicts (it does not read `open_fault_rows`); every well-formed fault row's cells as both scripts read them (985 of 997 rows identical before and after); every existing commit-route refusal; `record_handoff`'s refusals.
- **By:** 2026-12-07.

# THE BUILD (2026-11-30, session A14)

## What was built (drill step 17)

- **CL-1000:** `handoff_check.leftovers_lines` ends a block at `ledger_stage.RULINGS_SEAM` or `FILES_SEAM` (both spellings), and `_files_line_tests` reads the FILES line through `FILES_SEAM`. Both are lazy imports, so the module's import graph does not move. Beyond the check: the tests a `FILES.` line names now reach the close's selection.
- **CL-982:** `open_fault_rows` returns every undisposed fault row, padded or not, at any width, read by the row grammar `^\|\s*\*\*(CL-\d+)\*\*` (the same as `rulings._fault_rows`). The new `misshaped_open_rows` names the ones whose cells cannot be read.
- **CL-983:** both `split_row`s read cells through `id_registry._cells`. Each old body is kept, unreachable, as `_split_row_before_cl983`, with a dated note.
- **CL-985:** `fold_claims.reserved_by_waiting` is called where `check_commit` returned `[]` for a path nobody holds. It refuses the units another session's earlier waiting claim (ALONE or ordinary) wants, names the waiter, and exempts the waiter itself, a later-queued wait, and a proven append-only record.
- **CL-908:** `tools/assignments.py` carries `REPORT_FORM`, printed by `report --help` and in every refusal. `_report_body` refuses unreadable or non-JSON text, a non-object, and a key outside the form, and writes nothing.

## Plants (drill step 12)

Each was run on HEAD's code before the fix and seen RED for the measured reason:

- CL-1000: 3 RED (the block absorbs `FILES.`; L refuses; no tests read); 4 twins green.
- CL-982: 3 RED (unpadded dropped; bare pipe dropped; no reader names it); 2 twins green.
- CL-983: 2 RED (one per reader: CL-306's shape shifts the trailing cells); 2 twins green.
- CL-985: 3 RED (ALONE wait, ordinary wait, whole-file over a reserved name); 5 twins green, including the holder granted before the wait, which must not be refused (it would deadlock the two).
- CL-908: 4 RED (`JSONDecodeError`; `AttributeError` on a list; misspelled key recorded; `--help` silent); 1 twin green.

After the fix: 29 of 29 green.

## Proof (drill step 18)

- **Focused set** (`tools/suite_time.py focused --run`, selector test-select-4 direct). Before, at HEAD ae5f5d9b with HEAD's bytes in place: **focused: 1073 collected, 1073 passed** (55 files, loop census added for `fold_claims.py`), and live lane: 1 collected, 1 passed. After: **focused: 1102 collected, 1102 passed** (60 files: the 55 plus the 5 new), and live lane: 1 collected, 1 passed. 1102 = 1073 + 29 new, so no test was lost.
- **Contract, first item, read with the fix:** `tools/handoff_check.py F243-SECTION18-REGISTRATION-UNENFORCED --no-tests` reads `ok  L  3 line(s), each tagged`, where it read BAD L on addendum 1446. Of the 8 run-on addenda, 7 now pass L. **1447 still fails, for a reason that is not this row's:** its first bullet's tag reads `RULING — R-CL973-1, with amos-assistant`, which is no tag form addendum 700 admits (`RULING CL-n`). That is the author's to correct by dated note. Named here, not touched.
- **CL-983 after:** 0 of 997 live rows read unlike `_cells`, for both readers.
- **CL-908 survey:** the 40 real report files found under the Claude temp tree (the search's cap) carry 0 keys outside the form, so the unknown-key refusal would have refused none of them.

# CL-1002, joined to the hand after the first landing (2026-11-30, session A14)

CL-1002 (A11, through the door, measured at ebb7b559, addendum 1450) joined F91 after c499d622. It is the same mechanism: a reader restating "is this row open" narrower than its owner.

- **Route.** `adaptive_apex/health/assignment_health.py` `assignments_receipts`: *"open_now = HC.live_open_rows()"*, passed whole to `assess`. The owner is check R, which subtracts `handoff_check.noted_rows` (CL-676, docstring: *"The close counts them as folded, so a cluster can PASS before its fold"*). Step 5 (the store): RELEASED_OPEN for F235-EXECUTION-DELAY-REFRESH every night from 2026-11-21 to 2026-11-30, while its fold note carries "869": "DONE". **Clause (a): two owners of one fact disagree.**
- **Differential.** (i) The nightly lacks the subtraction (the finding). (ii) F235's close is merely late, and RELEASED_OPEN is right until the runner folds it. (ii) is rejected: check R, the owner, already counts the row folded, and the question's own name says half-finished work, which a passed-and-noted cluster is not. **STALL is not in scope**, measured by a plant that first asserted it and failed: STALL reads an OPEN hand with no progress, whatever its rows read, so a hand whose rows are all disposed still owes its close (existing design, now pinned).
- **Gap.** The nightly read rows a committed fold note disposes as open, so RELEASED_OPEN, and ORPHAN for a closed cluster, named finished work as unfinished for as long as a close waits in the queue.
- **Classification.** Engineering. The question runs in shadow (SKIPPED), and nothing moves a decision path.
- **Pre-mortem.** The subtraction hides a row whose note says DONE but whose work is not done. `noted_rows` refuses that already: it never counts a row whose Status cell still reads OPEN (CL-770). A note the reader refuses counts nothing.
- **Reconciliation.** UNBUILT INTENT: CL-676 built the subtraction into check R and not into its nightly twin.
- **Own measurement** (measured 2026-11-30 on the live stores): `handoff_check.live_open_rows()` contains '869', and `noted_rows('F235-EXECUTION-DELAY-REFRESH', live)` returns {'869'}. With the fix, the nightly subtracts it, the same reading check R makes.
- **Built.** `assess` takes `noted_f(cluster, open rows)` and subtracts what it returns from the cluster's open rows; without it, nothing is subtracted, as before. The nightly passes a wrapper over `handoff_check.noted_rows` that reads ONE register index for every cluster's call (`fold_clusters.one_read`, CL-363); `noted_rows` built one per call.
- **Plants.** `tests/test_cl1002_released_open_fold_note.py`: 3 plants RED on HEAD's code (RELEASED_OPEN on a noted row; ORPHAN on a noted row; the nightly passes no reader) and 4 green (two twins, the no-reader default, and STALL unchanged). 7 of 7 after.

**Simulation leg (planted run):** tests/test_cl1002_released_open_fold_note.py
- **Proof.** Focused set (`tools/suite_time.py focused --run`): before, with HEAD f3eb38b8's bytes for `assignment_health.py`, **focused: 178 collected, 178 passed** (7 files); after, **focused: 185 collected, 185 passed** (8 files, the new one adding 7). The fold note `adaptive_apex/governance/fold_notes/F91-SESSION-ACCOUNTABILITY.json` disposes all six rows as DONE under addendum 1461, and `fold_note.check` refuses nothing.
