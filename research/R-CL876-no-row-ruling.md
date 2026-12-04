# R-CL876 — recording a ruling on a row logged `no` (F35, CL-876)

Session A2, worktree wt-A2, 2026-12-04. Base `1aea57af`.

## Route (R4)

The claim, with its file and quote. Vault `05-build/open-items.md`, CL-876: *"`record_ruling` cannot
record a ruling that arose AFTER its row was logged: it records only a row whose Needs-a-ruling cell
leads `**YES** — ...`"*. The code is `ruling_record.py` `recover_lead`: *"raise RulingRefused("the
cell's `**YES** — ...` lead is gone and neither its own `- was:` tail nor the vault's history holds
it")"*.

- Step 2, the docstring: `tools/record_ruling.py` lists *"the cell's original lead cannot be recovered"*
  as a designed refusal. The design assumed every ruled row was logged YES. Step 2 answered.
- Step 1, our data:
  - Reproduced 2026-11-19 (1339, CL-850 and CL-854).
  - Reproduced again today for 1609's CL-1057, CL-781, CL-748 and CL-1021, whose cells read `no`
    (vault HEAD, read 2026-12-04).

## Differential

1. **The writer requires a YES lead** (confirmed: the refusal text is the row's).
2. **The sitting would mis-route a `no` row carrying a RULED note** (checked, and rejected).
   `rulings.ruling_cell` classes a `no` lead from the lead and its head clauses. A dated disposition is
   a separate part, so the cell reads NOT_OWED before and after the write
   (`test_twin_a_no_row_reads_not_owed_with_or_without_the_note`).
3. **The ruling has a home elsewhere** (partial). `ruled_rows` reads it from the ledger. But the cell,
   which the claim check, the close check and the sitting's contradiction list read, says nothing of
   it. The Status cell was carried by hand in the fold turn, which is the row's evidence.

## Gap (R3)

**Missing:** a record route for a ruling on a `no` row. **Today, in its absence:** the writer refuses,
the ruling lives in the ledger only, and the fold turn carries it into the register by hand.

**What the mechanism does that the check does not require:**
- It keeps the row's own lead and does not walk the vault history for a lead it never had. That is
  CL-999's cost, avoided.
- It proves the write by what it must achieve, the cell CITES N (`_cited`), and the sitting still reads
  NOT_OWED.
- A cell that leads with neither YES nor `no` still refuses.

## Classification

Engineering, `Needs a ruling: no`. It moves no money, venue, universe, compliance or amendment, does no
append-only rewrite, sends nothing external, and adds no number. Queue membership is unchanged by
construction, since a `no` row is never asked.

## Pre-mortem

Assume this failed within a month. The likely causes:
- A row whose `**YES**` lead was EDITED to `no` by a session and then ruled. The ruling is recorded
  under the `no` lead, and the original YES is not restored. The sitting reads it the same either way
  (not asked). The cost is a cell whose lead understates that a ruling was once owed. Acceptable, and
  recorded.
- A `no` row carrying a ruling note that a later reader expects to read RULED. No such reader exists:
  the ledger route (`rulings` line 345) and `_cited` both match `addendum N`.

## Research, graded

| Grade | Source | Finding used |
|---|---|---|
| A | Snodgrass & Ahn, *A Taxonomy of Time in Databases*, SIGMOD 1985 | A later fact is appended and the earlier one is kept. The `no` lead (true when logged) stays, and the ruling (true since) is appended. |
| A | Buneman, Khanna, Tan, *Why and Where*, ICDT 2001 | Where-provenance: the cell names the record that holds the ruling, so a reader can follow it. **Argues the other way:** provenance attached to the wrong granule misleads, which is why the write proves `_cited` on N and not merely that a note was appended. |

## Reconciliation

- **Code** (what runs): a YES lead or a refusal.
- **Vault** (what was ruled): FIX_DRILL step 6 makes a `no` row his to rule, and CL-307 says a ruling is
  recorded once, from the ledger, everywhere it must be read.
- **Research**: append, and cite the source.

They disagree because of **unbuilt intent**. Step 6 created a class of ruled `no` rows after the writer
was designed.

## Measured on this tree

Derived from data: the live ledger and vault, dry run (no `--write`) of `tools/record_ruling.py
--addendum 1609 --rows CL-1057,CL-1021 --by amos-assistant --on 2026-12-04 --unassigned`:
- CL-1057 binds "recommendation taken" and CL-1021 binds "yes", both WILL WRITE, each with its own quote.
- With CL-748 and CL-781 added, the run REFUSES: "the ruled sentence naming CL-748 carries 2 distinct
  quotes" (CL-1066). Those two need one-row notes.

**Simulation leg (planted run):** tests/test_cl876_ruling_on_a_no_row.py, 2 plants (RED on 1aea57af with
the row's own refusal text) and 3 twins (GREEN on both). No figure, threshold or policy moves, so no
Monte Carlo is owed.

## Break-test before adopting (addendum 411's seven)

- **Reused holdout, hindsight labels, small N, uncounted trials:** nothing fitted.
- **Cost differences:** none.
- **A settled ruling it re-opens:**
  - None. CL-641's lead contract (`yes_lead`) is unchanged for YES rows.
  - CL-638's and CL-968's paths do not apply to a `no` row: a `--still-open` or `--deferred-to` write on
    one still fails its OWED or DEFERRED proof and refuses, because the sitting never asks a `no` row.
    That is fail-closed.
- **An existing module it duplicates:** none. `no_lead` reads the sitting's own `_lead_parts`, the one
  normalisation (CL-641).

## Agreement

**Agreement:** code, vault and research agree once a `no` row can carry its ruling, cited and appended.
They DISAGREE on one point. The research's provenance would want the cell to say the ruling made the row
his to rule after it was logged. The cell keeps `no` as its lead, so a reader learns that only from the
dated note. Recorded, not smoothed.
