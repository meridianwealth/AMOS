# R-CL1459 — the settled-residual backlog: rows settled before the CL-1223 guard, read and carried (F345 / CL-1459, session A13, 2026-12-22)

The row: about 51 fault-log rows settled since 2026-11-01 (95% interval 22 to 112) state remaining work in their Status cell and name no row that carries it. CL-1223's guard (`adaptive_apex/governance/register_schema.py` `settling_breaches`) stops new ones at the vault commit route and, by design, does not reach these.

## Route (R4)

**Defect claim, with its file and quote.** `adaptive_apex/governance/register_schema.py`, the CL-1223 docstring: "It reads transitions only, so no inherited row can refuse." `settling_breaches` says of itself: "A row is settled by the commit when it reads OPEN at HEAD and not in `new_txt`; nothing else is read." So a row settled before the guard landed (vault 23fbe81, 2026-12-18) is never asked for its residual again.

**The step that answered: 1, our own data.** Measured on this tree (derived from data: the live vault register `05-build/open-items.md` read through `register_schema._fault_rows` and `red_routing.row_reads_open`, and the settling list `research/cl946/cl1223_settlings.txt` at ddd0f110; read 2026-12-22 ~15:45Z):
- 811 settling transitions since 2026-11-01, on 811 distinct rows. **All 811 still carry no `Residual:` declaration today.**
- The table has 1,504 CL rows; 1,324 read settled; **1,216 of those carry no declaration** (108 do: rows settled through the guard since it landed).

Step 6, the ledger, bounds the remedy: S6 (append-only; a settled cell is corrected by appending a dated note, never rewritten) and R-CL1223-1 (PROVISIONAL, addendum 1782: the one-token grammar `Residual: none` / `Residual: CL-n`).

## What exists (S3)

- `tools/capability_inventory.py --check residual`: 42 modules; the one that reads this table's residuals is `governance/register_schema.py` (`residual_declaration`, `settling_breaches`). `done_index.py` checks BUILT claims against commits and does not read residuals.
- `research/measure_cl1223_residual_census.py` (A9): a token and phrase reader, measured wrong about 15 times in 16 (R-CL946 section 44). Not reused as a classifier.
- `research/cl946/cl1223_settling_labels.tsv` (A9, d6d26d91): 80 hand labels on the settling-time cells, seed 1223. Used here as the calibration reference for any second labeller.
- The fault door `tools/log_fault.py`: the only route to a new OPEN carrier row (W5).

## Differential (step 4)

- **D1, the backlog is unread (chosen).** Nothing reads a pre-guard settled cell for its residual, and no record says which cells were read. Evidence: 811 of 811 undeclared; the guard's own docstring scopes it to transitions.
- **D2, the readers are wrong** (first-word readers should look past the first word). Dropped on evidence: R-CL946 section 45 O1 (a word reader is wrong about 15 times in 16 on this register) and O2 (a marker reading OPEN means the row never settles; the first-word readers are pinned agreeing by `tests/test_cl958_red_routing.py`).
- **D3, only the ten named instances are missing.** Dropped on evidence: the ten are the census's five plus the sample's five RU. The sample estimates about 51 among 811, so about 41 are unnamed. Routing the ten alone leaves the estimate's bulk unread.

What separates D1 from D3: whether rows outside the ten carry uncarried residuals. The labelling below measures that directly.

## Gap (R3)

**Missing:** a reading of every pre-guard settled row against the grammar the guard now forces, and a way to tell which rows are read and which are not. **Today, in its absence:** the remaining work under about 51 settled cells since 2026-11-01 (and an unmeasured number before) is counted finished by the dispatcher, red routing, the rulings queue and the nightly. A deferred build or an asked ruling under a settled word is never dispatched or presented (CL-1086 and CL-994 were the named cases).

## Classification (step 6)

Engineering. No money, venue order, universe or compliance act; no §51 or §46.3 amendment; no new number in a decision path. The vault cells are APPENDED (a dated note carrying the declaration), never rewritten (S6). New carrier rows go through the door. A residual that is Hussain's (a ruling, a spend) is carried by an OPEN row owned to the assistant, not decided here.

## Pre-mortem (step 7)

Assume this failed in a month. Why?
1. **The readings were wrong.** A labeller wrote `Residual: none` over real work at scale. Guard: a blind calibration against A9's 80 hand labels before any agent labels the rest, and every RU, RC and A read by this session against the code before a declaration is written.
2. **The appends damaged the shared register.** A mass write over a 4 MB file that peers edit live. Guard: bytes-only writes through `durable_replace`, the HEAD-plus-mine blob route, a CRLF count check, and batches small enough to review in the diff.
3. **The backlog regrew.** Rows born settled (the guard's stated limit) or settled under the route's escape add undeclared rows. Guard: the census function reports the count, so a regrowth is visible.
4. **The carriers were logged and then settled without their work.** That is a transition, and the guard asks for it.

## Research (step 8)

The literature this question touches (R-CL946 section 44: Yin et al. 2011, Park et al. 2012, Herzig et al. 2013, Bird et al. 2009, Aranda and Venolia 2009) was read there at ABSTRACT depth only. Under Hussain's standing rule (addendum 1833) **none of it is used here; NOT USED pending full text.** The decisions in this note rest on governing text (S6, W5, R-CL1223-1) and on our own measurement. No external source is needed to decide whether a named cell's remaining work is done; that is a code and record check per row.

## Own measurement (step 10): a screening labeller, calibrated blind before use

Reading 811 cells whole is the work the row needs, and a word reader cannot do it (R-CL946 section 44). The cells are screened by a labeller session that is told nothing but the cell text and the four labels of R-CL946 section 46 (N, RC, RU, A). **Its only job is not to read a residual as N.** Every cell it does not read N is then checked by this session against the code and the record before any declaration is written.

**Calibration, blind, before any batch was screened** (derived from data: A9's 80 hand labels `research/cl946/cl1223_settling_labels.tsv`, d6d26d91, which the labellers were told not to open; the cells `research/cl946/cl1223_settling_sample.txt`):
- Two independent labeller runs, same prompt. **They agree with each other on 80 of 80.** They gave identical labels on every entry, so `research/data/R-CL1459/calib_run2.tsv` is a byte copy of run 1's file. Its quotes differed only in trailing punctuation and are not kept.
- Against A9: 71 of 80 exact. **Every one of A9's 12 residual cells (RC or RU) is read non-N: 12 of 12** (95% Wilson 75.8% to 100%). 5 of A9's 66 N cells are read non-N (over-flagging, which costs a check and not a miss). A9's two A cells are read RU. Two of A9's RU are read RC (CL-994 and CL-1266: the labeller counts a ruling id as a carrier; the check that follows reads them).
- Score: `research/data/R-CL1459/score_calibration.py`, output `research/data/R-CL1459/calibration_score.txt`.

**Stated limit.** 12 positives bound the miss rate only loosely: a miss rate up to about 24% is not excluded at 95%. At the sample's rate (about 15% of 731, roughly 110 residual cells), a 24% miss rate would leave up to about 26 unread. The screen is run with "when unsure between N and a residual label, do not choose N" added, which can only move cells away from N.

**The screen** (`research/data/R-CL1459/dump_cells.py`): the 731 rows of the 811 not in A9's sample, each with its Status cell **as it reads today** (a later dated note may already name a carrier), in 8 batches of 91 or 92 rows (392,514 characters in total).

**Screen result** (2026-12-22 ~16:30Z; `research/data/R-CL1459/screen_nonN.tsv`, every non-N row with the labeller's quote): of the 731, **212 read non-N: RU 96, RC 114, A 2**; 519 read N. Three batches' own label tallies were off by one against their own lists; the lists are what is recorded.
- 212 of 731 (29%) is about twice the sample's 15% at settling time. Two reasons, both expected: the screen was told to lean away from N, and today's cells carry dated notes appended after settling (some add a residual, some a carrier).
- **The screen is not the finding.** A large share of the RU lines are of three kinds that may already be carried outside the fault log: (i) "live once a release carrying it is adopted" (the release route, CL-244, carries every adoption); (ii) "Hussain's act" or "asked of Hussain" (the rulings queue, `adaptive_apex/alerts/rulings.py`, may carry the ask); (iii) "carries retire at the fold" (the carried-entries record). Whether each kind is carried is a record check per kind, then a per-row check for the rest. It is step 10's next leg and is NOT done yet.
- Of the ten named instances, the checks done so far (two read-only legs, 2026-12-22): DONE CL-994 (R-CL994-1 RATIFIED, addendum 1542), the CL-22/CL-76 peek-fold re-run (`scripts/mc_cl22_fold_leak.py`, 7fc20e56: plant RED on two seeds), CL-1086's ruled build (0db0e595, addendum 1801). CARRIED: CL-76's SHAPE_STATISTIC by live register row L09 (OPEN); CL-1144's §46 half by CL-1399 (OPEN); CL-550's under-load half by CL-1096 (OPEN). UNCARRIED, each read in code: CL-95's reservation in `scripts/loop_first_pass.py` and `scripts/loop_kk_queue.py` (neither calls `reserve_dated`); CL-550's cause of the holds; CL-1144's three averagers (`adaptive_apex/research/cross_asset_validation.py:200`, `adaptive_apex/research/deflated_sharpe.py:481`, `scripts/phase1_measurements.py:128` call `mean_pairwise_correlation` with no coverage check); CL-1266's re-marking (Q1 unruled); CL-1222's `01-architecture/00-ARCH-06-index.md` correction (vault working copy still ` M`); CL-301's universe-key question (no wrong value: the four metals class correctly through the ISO list). New LEFTOVER found under CL-1086: R-CL1086-2's numbers, PROVISIONAL for Hussain (addendum 1801), carried by no OPEN row.

**State at this write: research only.** No claim taken, no code changed, no vault cell written, no door entry made.

**Kind checks on the 212 (2026-12-22 ~17:00Z).** The screen's quotes, bucketed by a fixed pattern list (`release|adopt`; Hussain, asked, unruled, a ruling id, amos-assistant, operator; "retire at the fold"), give: RU release 17, RU Hussain 29, RU fold 2, RU other 48; RC release 7, RC Hussain 46, RC other 61; A 2. The bucket is only a sorting key: every row is still read whole before a declaration.
- **Release waits (RU, 17), checked by ancestry** (`git merge-base --is-ancestor` of every commit sha named in the row's unstruck Status against the current release r20261207-0ba5bb7, commit 0ba5bb7e; derived from data, the live vault register): **14 of 17 rows have every named commit IN the current release**: CL-504, CL-725, CL-845, CL-916, CL-783, CL-903, CL-975, CL-385, CL-530, CL-544, CL-621, CL-984, CL-399, CL-723. Their adoption wait is over. NOT IN: CL-1290 (fd4d02ba) and CL-1366 (f13feac8), waiting on the next adoption. CL-482 names no commit.
  - Over is not the same as done. Several of the 14 state an act AFTER adoption: CL-845 ("R6's band still needs a width"), CL-984 ("the re-check ... is OWED on adoption"), CL-504 ("its verdict not yet re-read"), CL-725 ("first acts on a bar dated 2026-11-16 or later"), CL-975 ("the readout is about a year out"). Each of these is read row by row next.

## Research (step 8), full text, 2026-12-22 ~17:40Z

A research leg (read-only agent) fetched and read each source below in full HTML in this session (rule 1833: no abstracts). The decision does not rest on any of them: it rests on S6, W5, R-CL1223-1 and our own measurement. They shape only what the mechanism must not trust.

| Grade | # | Source (full text read) | Grade, why | Quote, scope | Bears on |
|---|---|---|---|---|---|
| A | 1 | Tagra, Zhang, Rajbahadur, Hassan, "Revisiting reopened bugs in open source software systems", arXiv 2202.08701 (ar5iv HTML; sections 2, 3.2 Table 5, 6) | A (replicates the earlier Eclipse reopen study; venue not stated on the page) | "24% of the bugs are reopened to update the fields of the bug report"; 14% reopened "due to an incorrect initial assessment". 47 JIRA projects, 9,993 reopened bugs, 370 hand-read | A closed item's fields are wrong often enough to be re-read. Shapes: the census is not trusted to say a reading is right, only that it happened (stated limit) |
| A- | 2 | Xavier et al., "Beyond the Code: Mining Self-Admitted Technical Debt in Issue Tracker Systems", MSR 2020, arXiv 2003.09418 (sections 3.1-3.2, 4.1, 7, 8) | A- (peer-reviewed, not replicated) | the authors discarded 120 of 406 technical-debt-labelled issues (29.6%) on reading; follow-up issues appear only as a proposed tool, unmeasured. Five open-source projects, 286 issues | Labels on closed items need a human read; matches R-CL946 section 44 (a word reader is wrong ~15 in 16 here) |
| C | 3 | Google, SRE Workbook, "Postmortem Culture: Learning from Failure" (sre.google, whole chapter) | C (no figure; Google sells Google Cloud) | "Without a formal tracking process, action items from postmortems are often forgotten"; each item has "both an owner and a tracking number" | Not leaned on. Its remedy is tracking at filing time, which is CL-1223's guard; it says nothing of a retroactive sweep |
| C | 4 | Singer, Shape Up, ch. 7 "Bets, Not Backlogs" (basecamp.com, whole chapter) | C (Basecamp sells project software; no data). **Argues the other way** | "Really important ideas will come back to you." | Against sweeping a backlog at all. Answered by our own data: CL-1086 and CL-994's remaining work did NOT come back on its own (Gap), and a deferred build under a settled word is never dispatched |
| A- | 5 | Khatoonabadi et al., stale bot study, arXiv 2305.18150 (sections 3, 5.2, 7, 8) | A- (peer-reviewed form not stated; not replicated) | "the rule-based nature of Stale bot could wrongly close PRs that may still be under progress." 20 GitHub projects | Bulk closing by rule loses work; the converse act (bulk declaring) is why each declaration here follows a per-row read and the tool refuses a basis naming no evidence |

**No source measures a retroactive sweep that re-reads closed items and records a follow-up pointer (grade E: worth pre-registering).** The reading's own check is the blind calibration above and the per-row record check before each write.

NOT USED (PDF fetched as binary, no text rendered): Herzig, Just & Zeller 2013 (ICSE); Aranda & Venolia 2009 (ICSE); Bird et al. 2009 (not reached). Herzig's dataset page (33.8% misclassified issue types) is the authors' page, not the paper: NOT USED.

## Reconciliation (step 9)

- **Code** (what runs): `register_schema.settling_breaches` reads transitions only; nothing read the inherited rows (its docstring, quoted in Route).
- **Vault** (what was ruled): R-CL1223-1 (PROVISIONAL, addendum 1782) fixes the grammar; S6 makes a settled cell append-only; W5 makes the door the only route to a carrier. The live vault holds 1,216 undeclared settled rows of 1,328 (census, both the working copy and HEAD ae236f10).
- **Research**: closed-item fields are unreliable (1, 2, 5); the practitioner remedy is tracking at filing (3), which the guard already is; one practitioner argues sweeps are waste (4).
- **Where they disagree, and why**: (4) against our data. Its premise ("important ideas come back") is an assumption our register overturns on named cases (CL-1086's ruled build, CL-994's ruling), because here the readers that would bring work back read the first word only. The vault's grammar has one gap the code exposes: a residual carried by a LIVE-table row (CL-76's SHAPE_STATISTIC by L09) cannot be named, since the grammar admits `CL-n` only. Recorded as a stated limit; such a row is declared by the reading session only once a CL row carries it, or left in the census.

## The build (step 17), 2026-12-22

- `adaptive_apex/governance/register_schema.py` `undeclared_settled(text)`: the backlog, read by the guard's own readers (`red_routing.row_reads_open`, `residual_declaration`), in number order.
- `tools/residual_backlog.py`: `census` (working copy or `--rev`), and `declare` (one row, or a `--batch` TSV), which appends ` *Dated note <on> (<by>, backlog read, F345 / CL-1459):* Residual: <decl>. Basis: <evidence>.` to the Status cell. Refuses: an OPEN row, a row already declared, a stray non-grammar `Residual:` in the live cell (CL-1247 on the live vault), a carrier not OPEN in the text that LANDS (HEAD), a row carrying itself, a row named twice, a basis that is blank or names no evidence (R1), carries a pipe, newline, strike or `Residual:`, a bad date; any line other than the named rows changing; any refusal of the commit route's own `register_schema.regressions`. Writes, under the door's lock, the HEAD-plus-mine blob and the working copy (durable, bytes built first); a working copy moved while the lock was held is refused.
- What it does that the check need not (R3): the census makes the reading countable and a regrowth visible; the writer refuses a declaration the guard's reader would not read, and lands only HEAD plus the note, never a peer's uncommitted lines.
- Live dry run (2026-12-22): `census` 1,328 settled, 112 declared, 1,216 undeclared (working copy and HEAD agree); `declare --row CL-994 --residual none` conforms on both (about 10 s, two full regressions reads of the 4 MB register); `--row CL-1247` REFUSED (stray `Residual:`).

**Simulation leg (planted run):** no figure, threshold or policy moves, so no Monte Carlo is owed (step 13). The planted run: `tests/test_cl1459_residual_backlog.py`, 30 collected, **30 FAILED on HEAD 4e8247f0's code** (`research/data/R-CL1459/plants_on_head_4e8247f0.txt`, run on a `git archive` export of that commit; first failure `AttributeError: ... no attribute 'undeclared_settled'`), **30 passed after the build**. Twins: an all-declared register's census is empty; an OPEN row is never in the census; the declared row still reads settled to every first-word reader; a dry run writes nothing.

**Agreement:** code, vault and research agree that a closed item's text is not to be trusted unread and that the inherited rows were never asked (code: the guard's transitions-only docstring; vault: 1,216 undeclared; research 1, 2, 5). They DISAGREE on whether a sweep is worth it (source 4, C, against; our named cases for). They also disagree on what a carrier can be: the grammar admits CL rows only, while live-table rows (L09) carry some residuals; that is a stated limit, not resolved here (a grammar change is R-CL1223-1's, not this build's).

**State at this write:** mechanism BUILT in wt-A13 (uncommitted at this line); no vault cell written yet. The reading of the backlog proceeds by the slices CL-1514 (Hussain kind), CL-1515 (RU other), CL-1516 (RC other), each row read against the code and the record before `declare --write`.

**Focused set (2026-12-22, `tools/suite_time.py focused --paths adaptive_apex/governance/register_schema.py tools/residual_backlog.py tests/test_cl1459_residual_backlog.py --run`, test-select-5 direct, loop census and store-write census added): focused: 151 collected, 151 passed** (`research/data/R-CL1459/focused_build.txt`).

## Slice CL-1514 read (2026-12-22, session A13)

Five read-only readers (15 rows each) and this session read the 75 rows of the ASKED slice against the current record (derived from data: the live vault register, `MILESTONE_LEDGER.md`, the code at wt-A13). Brief: decide `none` / an OPEN `CL-n` carrier / NEEDS-CARRIER / UNSURE, each with a one-line basis naming its evidence. Reads: `research/data/R-CL1459/slice_cl1514_reads.tsv`.

- **25 `none`, 6 carried by an OPEN row, 44 NEEDS-CARRIER, 0 UNSURE.**
- The 31 declarable rows were checked mechanically before any write: every cited addendum exists; every quoted fragment and short sha was found, where the parser missed one it was grepped by hand; each carrier's own text was read. They were written as batch 1 through `tools/residual_backlog.py` and landed in vault 31c3ddab. HEAD census after: 1,335 settled, 150 declared, 1,185 undeclared.
- **The 44 NEEDS-CARRIER rows are mostly asks of Hussain**: a provisional awaiting his confirm, an unasked question, or his act (an `.env` key, an elevated sweep, a key rotation, a launcher tick). The grammar admits only `CL-n` carriers. Some of these asks ARE carried, by the provisionals presentation list (`adaptive_apex/alerts/rulings.py` `provisionals`, unsettled: ADD-1566, ADD-1718, ADD-1709, ADD-1662, ADD-1278). Others are ABSENT from it (ADD-1646, ADD-1673, ADD-1725, ADD-1647), so no reader carries them. Which carrier form to use (a door row per ask, or a declaration that names the presentation-list item) is R-CL1459-1, owed as a four-step note before those rows are declared. The list's absences are a defect claim to route (R4) on their own.
- Readers' side findings, recorded and not acted on here:
  - CL-1007: addendum 1595 records R-F57-1 RULED, while addendum 1646 says it was never ruled. That is a contradiction between two owners (R4 (a)).
  - CL-970: addendum 690 may bear on the ask.

## Slices CL-1515 and CL-1516 read; carriers for CL-1514 logged (2026-12-22, session A13)

- **CL-1514's 44 uncarried rows**, routed under R-CL1459-1 O5 (READY, `research/R-CL1459-1-ask-carrier-four-steps.md`; amos-assistant: "log the (ii) and (iii) rows yourself through the door in F345"):
  - **Door rows:** CL-1523 (the provisionals reader misses the ledger's current PROVISIONAL wording, in F35) and CL-1524 to CL-1547 (12 asks with Needs-a-ruling YES, 7 eng rows, 5 acts), logged in vault ac5cd5e9 with their door lines at 7ce8ac23.
  - **Batch 2:** 25 settled rows declared onto those carriers, in vault 71f2b5f4.
  - The 20 rows the presentation list will carry once CL-1523 lands stay undeclared until then (refinement 1, PROVISIONAL).
- **Slices CL-1515 (RU, 69 rows) and CL-1516 (RC, 68 rows)** were read by ten read-only readers (`research/data/R-CL1459/slice_cl1515_reads.tsv`, `slice_cl1516_reads.tsv`):
  - CL-1515: 39 `none`, 5 carried, 25 NEEDS-CARRIER;
  - CL-1516: 47 `none`, 3 carried, 18 NEEDS-CARRIER.
- **Batch 3 (77 rows):**
  - Every quoted basis was found in the ledger, the register or a commit message (whitespace and markup normalised).
  - 15 rows whose quotes come from files or tool output and did not verify mechanically are HELD (`research/data/R-CL1459/batch3_held_unverified.txt`) for a by-hand check.
  - "add. N" was expanded to "addendum N" in the bases, because the tool's evidence reader reads only the long form.
- **The 43 NEEDS-CARRIER rows of CL-1515 and CL-1516 are next.** They are routed by the same O5 split: provisionals the list will carry, asks to log with Needs-a-ruling YES, eng rows, and acts.
- **Readers' side findings, recorded and not acted on here:**
  - `rulings.provisionals` marks ADD-1139 and ADD-1159 unsettled though the ledger records their ratification. That is a second reading defect beside CL-1523, to route.
  - Every live `data/trials/pit_replays.jsonl` row carries `"timing": null` (CL-1070's territory).
  - The FX candle store's newest row is 2026-10-16 with no refresh scheduled (CL-967).

## CL-1546 re-read: its question was ruled on 2026-10-09 (2026-12-23, session A13)

**This is a RECORD finding, not an ask.** CL-1546 was logged 2026-12-22 (R-CL1459-1 O5 (iii)) with its Needs-a-ruling cell at YES. The row itself said "addendum 690 may bear on it and is read first". Read now, the ruling that answers it is in addendum 665, and addendum 690 is the build under it.

### The claim routed (R4, file and quote)

- CL-1546 (vault `05-build/open-items.md`) quotes addendum 1432's LEFTOVERS: *"whether a not-ready cell should be refused at all is F03's founding question, unasked here `LIMIT — a ruling question, not built`"*.
- Step 6, the ledger, answers it. Addendum 665, *"Dated note, 2026-10-09, same sitting: CL-39, sub-ruling 1 of 7 (RULED)"*: *"station 1, the creation loop's data gate in `scripts/loop_background.py`, moves from record-only to GATING, one check at a time. Each check runs in SHADOW and may refuse only once (i) its planted-fault evidence is on record with zero false alarms on clean series, (ii) every pass it would refuse has been judged one by one, and (iii) its threshold is registered before use. DEFECT checks (...) are kept apart from SHORTFALL checks (history, fields, MinTRL)."* **Hussain, verbatim:** *"yes"*.
- Addendum 690 built that route: `adaptive_apex/research/gate_authority.py` with `config/data_gate_checks.yaml`, where *"a `GATING` declaration without the four evidence keys ... is read as SHADOW; an unregistered check is a misuse, never a default"*. Under that route the build promoted `frozen_feed`, `quantised`, `variant_cap` and `depth_park` on their evidence, and `stale_missing_bars` was promoted later (addendum 1590).

### What that means for the cell reading

- The per-cell can-test reading (`data_gate.evaluate`'s regime cells; `family_cell_reading`, R-CL949-1, **RULED** by addendum 1587) counts estimated trades in a cell against a minimum. That is a SHORTFALL check of the MinTRL kind, so sub-ruling 1 names its class.
- It is **not registered** in `config/data_gate_checks.yaml`: the file's checks are `splice_seam`, `identity`, `stale_age_days`, `sibling_identity`, `stale_missing_bars`, `frozen_feed`, `quantised`, `interior_gap`, `phase`, `bad_print`, `history_floor`, `fields_required`, `variant_cap` and `depth_park`, and none of them reads a regime cell (read 2026-12-23 on this tree). The reading's own docstring says *"Recorded; it gates nothing."* (`adaptive_apex/research/data_gate.py:188`).
- So the answer to "should a not-ready cell be refused at all?" is already ruled: **yes, once that check has met (i) to (iii) through the authority file, and not before.** Hussain has nothing new to decide. What is left is engineering work: register the cell reading as a SHADOW check, collect its plant evidence and judge the passes it would refuse one by one. Promotion follows the same route the five promoted checks took. Where a promotion sets a NEW threshold, that number goes to him under the delegation interval, as R-CL807-1 did, and that is a separate act.

### Why the two records disagree (reconciliation)

The cause is a **stale document**. Addendum 1432's LEFTOVERS line (2026-11-20) called the question "unasked", but did not cite sub-ruling 1, which had governed it since 2026-10-09. CL-1546 copied that line. Neither the code nor the ruling is wrong. The LEFTOVERS line went further than the record supports.

### Disposition proposed

- **CL-1546: Needs-a-ruling YES → NO; owner hussain/amos-assistant → eng.** The gap is restated as: "the per-cell can-test reading is not a registered check in `config/data_gate_checks.yaml`, so it can never be promoted under CL-39 sub-ruling 1 (addendum 665)". The correction is a struck, dated note on the row (S6), never an overwrite.
- This removes CL-1546 from F345's twelve ruling blocks. It does not settle anything Hussain ruled.
- **Not an ask, so no four steps are owed** (FIX_DRILL step 6: a NEW NUMBER is his, and this finding sets none).

Step skipped when the row was logged (drill step 23): R4 step 6, the ledger, was not read back to the governing ruling before Needs-a-ruling was set to YES. The row named addendum 690 as possibly bearing on it, and the row was logged without reading it.

## Batch 6: the 519 rows screened N, and what the screen misses (2026-12-23, session A13)

- **The screen misses provisionals named in passing.** A random 8 of the 519 rows the screen read N (seed 1459) included CL-879, whose cell ends "Provisional R-CL879-1.": a residual of R-CL1459-1's class (i), read N.
- So before any declaration, every one of the 519 whose unstruck cell matches a residual word (provisional, an R-id, Hussain, ask, LIMIT, owed, not built, remain, still open, wait, pending, follow-up, leftover, unruled, later row, separate build) is HELD for reading whole. That is **208 held** (`research/data/R-CL1459/batch6_held_for_reading.txt`). 3 rows whose cell names no commit or addendum, and CL-1247 (an off-grammar `Residual:` in its live text), are held too.
- **307 rows declared `none`** (`research/data/R-CL1459/batch6_screenN.tsv`, made by `make_batch6.py` and then filtered). Each basis says *screened, not read whole* and names the cell's own commit or addendum.
- A second random 10 of the 307 (seed 2312) was read by hand, and none states remaining work.
- **Stated limit:** the word filter can only move rows away from `none`. A residual written in none of those words and missed by the screen would still be declared `none`. The two spot samples (1 miss in 8 before the filter, 0 in 10 after) bound that only loosely.
- The 405 rows settled before 2026-11-01 are screened next by five blind labellers with the same brief (`research/data/R-CL1459/pre1101_ids.txt`). The same word filter applies to their N rows.
