# R-CL945 — the writer cites the note, writes each row its own quote, and takes a later part (F35, CL-945, CL-968, CL-1066's writer half)

Session A2, worktree wt-A2, 2026-12-04. Base `bc581667` (CL-1066's reader fix). One note for three
writer defects in `adaptive_apex/governance/ruling_record.py` `plan` / `build_cell`, all reached by
`tools/record_ruling.py`.

## Route (R4)

- **CL-945**. Vault `05-build/open-items.md`, CL-945: the cell *"reads RULED (ledger addendum N) and
  cites a record that does not hold the ruling"*. The code is `build_cell`:
  `note = (f' *Dated note {on} (Hussain, via {by}):* RULED (ledger addendum {int(addendum)}): '`.
  - Step 5, the store: `ledger_rules(ledger, "CL-114", addendum=1393)` returns source `NOTE2`, and
    CL-918 returns `NOTE3`, both dated 2026-11-20 (measured at 890d20ab).
  - So the reader KNOWS the note, and `plan` drops it before `build_cell`. Step 5 answered.
- **CL-968**. The row says: *"a second dated RULED note for the same row under the same addendum is
  reported `UNCHANGED (already carries it)`"*. The code:
  - `build_cell` reads: *"if not closes_open or still_open or ... : return cell"*.
  - `ledger_rules(allow_partial=True)` binds the FIRST note.
  - Step 1, our own data: 1422's two notes for CL-910 read NOTE1 *"yes for cl99-3"* and NOTE2
    *"yes"*. The part path binds NOTE1, which the cell already carries. Step 1 answered.
- **CL-1066's writer half** (found here, not in any row). `plan` sets `quote = hits[0].quote or quote`
  inside its row loop and then writes `quote` into EVERY row's cell. So `--rows A,B` writes B's words
  into A's cell. Reproduced by
  `tests/test_cl945_note_citation_and_row_quotes.py::test_plant_the_writer_writes_each_row_its_own_quote`
  on bc581667. A's cell read `"keep it same as night"`, which is B's quote.

## Differential

1. **The writer drops what the reader knows** (CL-945, and the per-row quote). Separated: the reader
   returns NOTEk and the per-row quote, and the cell carries neither.
2. **The reader cannot name the note** (rejected): `LedgerRuling.source` carries `NOTEk` (CL-313).
3. **First-binding under one addendum** (CL-968). Separated by 1422: the second part's quote is never
   bound, whatever the cell holds.
4. **Idempotence short-circuit** (CL-968). `build_cell` returns any cited cell under `--still-open`.
   Both 3 and 4 hold: fixing either alone leaves the row UNCHANGED.

## Gap (R3)

**Missing:**
- a citation that names the dated note holding a ruling;
- a writer that keeps each row's own quote and date;
- a `--still-open` path that takes the NEWEST part ruled under the same addendum.

**Today, in its absence:**
- cells cite the wrong record;
- a many-row run writes one row's words into all;
- a part ruled later in the same sitting is appended by hand bytes. The commit route then demands
  those bytes in the working copy too.

**What the mechanism does that the check does not require:**
- The citation avoids the words "dated note", which `rulings._DISPOSITION` splits a cell at (the
  break below).
- `newest_part` takes only his MARKED words (an italic `*"..."*` or a quote in the note's head), never
  the note reader's first plain quote. That plain quote was prose on 7 of the 16 pairs where the
  newest part differs from the first binding.
- A cell its addendum already CLOSED is never reopened by a part.

## Classification

Engineering. Every row reads `Needs a ruling: no`. It moves no money, places no venue order, changes
no universe or compliance setting, and makes no amendment. It does no append-only rewrite, sends
nothing external, and adds no number. Only new writes change. No existing cell is rewritten: a cell
already citing N is left as it is unless a NEW quote arrives (CL-968) or CL-638's close applies.

## Pre-mortem

Assume this failed within a month. The likely causes:
- A reader that parses the citation `RULED (ledger addendum N)` with a closing paren right after the
  number. Searched: the readers match `addendum\s+N\b` (`_cited`, `rulings.py` line 345 and
  `plan`'s clause check), and every one of them passes on `addendum 1393, its note 2 of ...`
  (`test_plant_the_note_citation_still_reads_ruled_with_its_addendum_number`).
- The note ordinal shifts. Notes are appended at the end of their block (the 2026-12-03 trap: a note
  under an older addendum is INSERTED before the next heading), so an ordinal is fixed once written.
  The date is a second anchor.
- `--still-open` binds a part whose marked quote is still not the ruling. 665's NOTE35 marks
  *"didnt get it"* in italics: a residual, recorded. The printout names each row's quote before
  `--write`, and the assistant dry-runs first.

## Research, graded

| Grade | Source | Finding used |
|---|---|---|
| A | Buneman, Khanna, Tan, *Why and Where: A Characterization of Data Provenance*, ICDT 2001 | "Where-provenance" names the exact location a value was copied from. A citation to the enclosing container (the addendum) when the value came from a component (its note) is coarser provenance, and cannot be followed back to the source value. |
| A | Snodgrass & Ahn, *A Taxonomy of Time in Databases*, SIGMOD 1985 (as in R-CL638) | Under transaction time, a later fact is appended and the earlier one is kept. A second part is appended to the cell, never folded into the first. |
| A | Shapiro et al., *CRDTs*, SSS 2011 (as in R-CL638) | Last-writer-wins is right under a total order. Block position is one (the append lock). **It argues the other way:** LWW discards what the newer write does not restate, so the newer part must carry what is STILL open (`--still-open`'s text), never only what it rules. |
| B | The assistant's hand corrections (vault 8de1989c for CL-910; 5a087943 for CL-114 and CL-918), a practitioner workaround with nothing sold | It shaped the shape of the appended part and the citation, and decides nothing. |

Decided on A: where-provenance names the note, and the cell appends. The LWW caveat is met because
the operator states what remains open at each write.

## Reconciliation

- **Code** (what runs): the writer drops the reader's source, binds the first part, and carries one
  quote across rows.
- **Vault** (what was ruled): CL-307's design (the module docstring) is one call per ruling, with the
  quote *"from"* the record that rules the row. CL-313 made notes a ruling record. CL-638 made the
  newest whole ruling close.
- **Research**: cite the component, and append in order.

They disagree because of **unbuilt intent**. CL-313 taught the reader about notes and never taught the
writer to cite them. CL-638 built newest-wins for the CLOSE path only. The per-row quote predates
multi-row runs with different quotes, which arrived with the sitting's batch form (1609). Reconciled
picture: the writer carries the reader's per-row source, quote and date, and the part path reads
newest-by-position like the close path.

## Measured on this tree

Derived from data: live `MILESTONE_LEDGER.md` at `bc581667`.
- **CL-945:** ledger_rules gives NOTE2 and NOTE3 for CL-114 and CL-918 under 1393. Both are now cited
  `ledger addendum 1393, its note k of 2026-11-20`.
- **CL-968:** over **362** (addendum, row) pairs, `newest_part` differs from the first part binding on
  **16**:
  - 9 take a marked quote, among them 1422 CL-910 NOTE2 *"yes"* (the row's case), 1122 CL-616 *"a"*
    and 1222 CL-721 *"a"*;
  - 7 were prose and are now skipped (1162, 1169, 1179, 1182, 1184, 1185, 1209).
- **Writer per-row:** reproduced on a copy of the live register with a fixture addendum (the plant).
  On bc581667, row A's cell carried row B's quote.

**Simulation leg (planted run):** tests/test_cl945_note_citation_and_row_quotes.py and
tests/test_cl968_later_part_under_one_addendum.py, with plants RED on bc581667 and twins GREEN on both:
- `tests/test_cl945_note_citation_and_row_quotes.py`: 4 plants, 1 break test, 2 twins;
- `tests/test_cl968_later_part_under_one_addendum.py`: 2 plants, 1 break test, 3 twins.

No figure, threshold or policy moves, so no Monte Carlo is owed (drill step 13).

## Break-test before adopting (addendum 411's seven)

- **Reused holdout, hindsight labels, small N, uncounted trials:** nothing is fitted. The marked-quote
  filter was chosen from the record's own convention (CL-313: `*"..."*` is his verbatim form), and the
  16 pairs were then counted against it.
- **Cost differences:** none.
- **A settled ruling it re-opens:** none.
  - CL-638's close is unchanged: `closes_open` only, and its idempotence holds.
  - CL-382 and CL-1066 binding are untouched.
  - CL-703's DEFERRED path is untouched.
- **An existing module it duplicates:** `newest_part` sits beside `newest_ruling`, the part reading
  of the same position rule. It is named so and reads the same block order.
- **Broke, then fixed:**
  1. The first citation form, `ledger addendum N, dated note k of <date>`, made a still-open cell
     read **RULED**. `rulings._DISPOSITION` matches "Dated note" case-insensitively and split the cell
     there, so the still-open words fell into a disposition with no ruled word. The form is now
     `its note k`. Pinned by `test_break_a_note_cited_still_open_cell_still_reads_owed`.
  2. `newest_part` took prose quotes. They are now filtered, pinned by
     `test_break_a_later_note_quoting_only_prose_is_never_written_as_his_part`.
- **Broke, then fixed (3):** the first CL-968 build appended a part on ANY `--still-open` write citing
  N. CL-638's frozen twin `test_twin_a_still_open_write_never_reopens_a_cell_citing_n` went red in the
  focused set. Its owner's rule and this row's rule contradict, and by R4 clause (a) the contradiction
  is the finding. Changing CL-638's check to fit this build is barred by R3. The append is now gated
  on `adds_part`, which `plan` sets only for a row whose newer part `newest_part` FOUND. This is the
  same shape as CL-638's own `closes_open`, so a bare `build_cell` call stays a no-op and the twin
  holds. The limit: the `plan` wiring of `adds_part` is pinned at unit level only (`newest_part` plus
  `build_cell`), with no end-to-end `plan` plant for a still-open part.
- **Found, not fixed here:** 1422's two notes `CL-910 R-CL99-3 RULED` and `CL-910 R-CL99-1 RULED` each
  read as ruling CL-910 WHOLE (`partial False`). A note whose head names the row AND one of its ruling
  ids rules a part, not the row. Without `--still-open`, `newest_ruling` would close CL-910 on R-CL99-1
  alone. This is a LEFTOVER for the door. It changes what `ruled_rows` retires, which the CL-394
  gate's freeze covers, so it is not taken in this act (R3).

## Agreement

**Agreement:** code, vault and research agree once the writer carries the reader's source and reads the
newest part. All three already say the record that rules the row supplies its words, and that a
later fact is appended. They DISAGREE in one place. The research's LWW caveat says the newer write
must restate what it leaves open. The ledger's part notes do not always say it, so the operator's
`--still-open` text carries it, and that is not checked against the note. The residual is named, not
closed.
