# R-CL1518: R-24 (c) admits a note on any A/B row, while addendum 1833 admits a source only on its full text (F236-R24-SIM-LEG-FROM-WORDS)

**Four-step: step 1 of 4**

- **Session:** A6, worktree wt-A6, 2026-12-22.
- **Row:** CL-1518 (F236, joined by mechanism), logged 2026-12-22 by A3 (door lines 90405cca, vault ed2d8e7b). Needs a ruling: R-CL1518-1, *which rule governs a build note whose external leg is honestly empty: R-24 (c)'s three-leg admission or addendum 1833's full-text rule, and whether a NOT USED row may count as a leg.*
- **Read at:** HEAD 4e8247f0 (tools/r24_conformance.py unchanged since).

## 1. Step 1 — the claim routed, then every option broken alone on our stores

### 1.0 Route (R4)

**The claim:** the landing check for R-24 (c) counts a graded leg from any table line that begins with an `A` or `B` cell. Addendum 1833 says a source counts only on its full text. So a note whose one external source cannot be read in full either cannot land or lands on a row that says the source was not used.

**File and quote:** `tools/r24_conformance.py`: `_GRADE_ROW = re.compile(r"^\|\s*(A|B)\s*\|", re.M)`, and `note_legs` sets `"graded_source": bool(_GRADE_ROW.search(text))`. `note_conforms` names the miss `"no graded (A/B) source row"`. `tools/safe_commit.py` (F74 / CL-863) refuses a NEW note that R-24 (c) does not admit. The row's text is never read.

**Step 1 (our own data):** measured on this tree, `research/data/R-CL1518/measure_rows.py` (output `measure_rows.json`), over all 953 `research/R-*.md`:
- 857 notes carry at least one A/B row, and 96 carry none.
- **5 notes meet the graded leg ONLY with rows that say NOT USED, SUMMARY-ONLY, UNFETCHABLE, abstract only or paywalled:** R-CL1007-1-negated-provisional-cue.md, R-CL1044-1-e2-3-instrument-four-steps.md, R-CL1179-weekly-monthly-arms.md, R-CL1458-router-two-records.md, R-CL616-7-deferred-ask-tracker.md. Each is admitted by the regex on rows that record no read.
- 84 further notes carry at least one such row beside a read one.
- The row's own case: A3's research/R-F268-quote-grade-and-collar.md was refused (`Nothing committed`). Its one external source (IBKR Client Portal API v1) returned HTTP 403.

**Step 2 (the failing thing's own docstring):** `note_legs`: *"Which of the three legs a research note carries ... a graded A/B source, a D measurement on our own stores, a simulation — three legs that share a source are one leg."* The leg is defined as a SOURCE graded A or B. A row that records the source as not read is not one. The regex reads the grade cell only.

**Step 6 (the record):** addendum 1833 (Hussain, 2026-12-22): a source counts only on its FULL text, and an unread one is marked NOT USED until it arrives. R-24 (c) (the three legs) is ruled, and F236 / CL-888's R-CL888-1 (ii) and -2 (f) are RATIFIED (ledger 6d451fde): the simulation leg is read from a declared FILE, not from words. Clause (a) of R4 applies: two owners disagree, and the disagreement IS the finding.

**The step that answered:** step 6 with step 2. The check reads a leg from words, as CL-888 found for the simulation leg, and the two rulings have since diverged on what a source is.

### 1.1 R-CL1518-1, the options, each broken alone

- **O1 — status quo:** any A/B row counts. *Breaks:* certifies research addendum 1833 says did not happen. Measured: 5 notes are admitted on unread rows alone. It also teaches padding: the cheapest way past a 403 is a NOT USED row.
- **O2 — a row counts only when it is read:** an A/B row whose text says NOT USED, SUMMARY-ONLY or UNFETCHABLE is not a leg. No escape is offered. *Breaks:* A3's note, and any build whose only source is unreachable, can never land. That stalls a build on evidence, and the ruled "never block a build on evidence" (re-ruled; feedback on record) forbids it. It also re-grades 5 landed notes as non-conforming. The ratchet reads that as a regression, so the census must take them by name.
- **O3 — O2 plus an honest empty leg, declared and listed:** an unread row is not a leg, AND a note may declare `**Graded leg: none read in full** (<why>, the asks <ids>)`. It is then admitted at landing, LISTED BY NAME wherever the ratchet or the landing report reads it (the F74 / CL-863 pattern for the four-step line), and its addendum must carry the open literature ask. *Breaks to test:* the declaration becomes the new padding, because it costs one line. The counter is that it is named in every report and must cite an ask id that exists. Is that enough? To be measured in step 2 against how CL-863's four-step line has been used.
- **O4 — read the refetch record instead of the note's words:** the graded leg is met when the note's `.refetch.json` (refetch_check) shows at least one A/B source fetched in full. *Breaks:* most build notes carry no refetch record (refetch runs where a note asks Hussain). It ties every build note to a paid or network step. It is also not offline-checkable at landing when the record is absent.
- **O5 — drop the graded leg for build notes:** R-24 (c) applies to proposals only. *Breaks:* it re-opens a settled ruling (R-24 (c)), which is the break-test's named failure. Dropped.

**Leaning after step 1 (not a recommendation yet):** O3, with O4's record read where it exists. To be broken against graded sources in step 2: graded evidence on checklists that certify on presence (Goodhart / Campbell) and the one that argues the other way (a declared exception becomes a routine bypass).
