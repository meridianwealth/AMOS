# R-CL652: a screening approval names the ruling that covers it

F156-DISCOVERED-BASIS-MISATTRIBUTED, row CL-652. Session A8, worktree wt-A8,
2026-11-11. Found by A5 in the F133 build (addendum 1138) and logged under the
leftovers rule.

## 1. Route (R4)

**The claim, with its file and its quote.** `adaptive_apex/prospecting/screening_gate.py`
`hand_ruled_screener`, at 6ccff80d, stamps every PASS with
*"hand-ruled screening (addenda 136-137, ratified): {note}"*. `scripts/run_prospecting.py`
`main` feeds it `_notes`, built *"for cls in ("commodities", "forex", "equities_singles")
for s in _merged.get(cls, [])"*: the MERGED hand and discovered files. So an
instrument that catalogue discovery admitted is recorded as ratified at 136-137.

Each step of the routing:

1. **Our own data.** `data/prospecting/screen_buckets.json` holds 1,279 verdicts,
   read 2026-11-11. 151 APPROVED rows carry the ratified prefix for an
   instrument addenda 136-137 never named:
   - 55 current-quarter discovered rows: 51 forex, 4 watchlist metals;
   - 22 hand-file rows admitted at addendum 230: 18 forex, 4 metals;
   - 74 September rows of an earlier discovery pass, expired 2026-09-30.
2. **Docstring.** The docstring says *"The twenty commodity/forex instruments were
   screened and RATIFIED at addenda 136-137"*. Twenty was true when it was
   written (addendum 228). The hand file now holds 45 and the discovered file
   55 more. A stale document.
3. **Provenance and its scope.** Addendum 229 (RULED) says *"Admissions executed
   under this ruling carry 'delegated admission (addendum 229)' in their basis so
   the record shows which entries entered this way."* That intent was never
   built into the screener: an unbuilt intent.
4. **Consumers.** Nothing parses the basis to decide. A grep of `adaptive_apex/`
   and `scripts/` finds only `prospecting/emission.py`, which copies it into
   `screen_ref`, and the creation passes' `screening_note`, which
   `health/grounded_live.py` checks for a leading PASS and which comes from the
   universe file, not this register.
5. **Store of what happened.** See step 1.
6. **Ledger.** Addendum 137 ratified ten forex pairs; `instrument_screening.ratify`
   wrote them as the register's ten `kind: ratification` rows. It named ten
   commodity trade instruments and four spot series. Addendum 230 admitted 18
   forex and 7 commodities under 229. Addendum 231 admitted the discovered file.

The defect claim SURVIVES. Clause (b): silence explains nothing.

**R4 (a), a contradiction between two owners, recorded as the finding.**
Addendum 137 names PSLV, SPPP and GLTR as PASS. Their hand-file notes say
*"register-named; delegated admission 229"* (addendum 230). Both are true, of
different things: 137 made the screen verdict, and 230 made the hand-file
membership. The screen basis follows the verdict, so the three stay in the
ratified set. GLD, SLV and the four spot series are named at 136-137 but have no
row in the screening register. So the register alone cannot be the owner of
"named at 136-137" for commodities (§5).

## 2. Check what exists

`tools/capability_inventory.py` with `--check` for ratif, screening, basis and rebase was run.
What they found:
- `compliance/instrument_screening.py` owns the ratification register.
- `prospecting/catalogue_discovery.py` `withdraw_refused` (F133) is the sibling
  act that MOVES an approval to pending.
- `discovered_aware` is the equities' discovery-basis wrapper.

Nothing corrects a standing basis without moving its bucket. Nothing derives the
forex and commodity basis per instrument.

## 3. Differential, gap, classification, pre-mortem

**Differential.**
- (i) The approvals themselves are wrong: discovered and delegated instruments
  should be PENDING until ratified. Refuted by addendum 229 (RULED): *"you don't
  need a review or a ruling from me before adding any instruments"*, with the
  screens deciding. The class rule of addendum 137 (bay al-sarf; allocated
  physical) decides each one.
- (ii) Only the record is wrong: the approval is ruled, the stated ruling is
  not. Separated by reading 229's own words. It asks the basis to say
  "delegated admission (addendum 229)", which is a requirement on the label,
  not the verdict. (ii) holds.

**Gap (R3).** Missing: a basis derived per instrument from the record that
actually covers it, and a correction of the standing approvals. In its absence:
- every forex and commodity PASS reads "ratified at 136-137" — 100 instruments
  in the universe files today, 23 of them named there;
- an APPROVED row is returned from cache until its window closes (lookup order
  step 2), so even a fixed screener leaves the false text standing until
  2026-12-31.

**Classification.** No bucket, screening date or validity window moves, so this
is not a universe or compliance decision. The approvals are exactly as ruled,
measured as 0 of 1,279 decision fields moved (§6). No new number enters a
decision path. The register is a JSON state store rewritten by `put`, not an
append-only file, and the correction keeps the prior text inside the new basis.
This is within delegation. R-CL652-1 records the in-place correction as a
provisional, because the module's own docstring says verdicts are written
"forever".

**Pre-mortem: it failed in a month. Why?**
- (a) A later ratification is not added to `RATIFIED_136_137`, so its
  instruments under-claim (read "delegated"). This is the conservative
  direction. The set is named for the addenda it copies, so a new ratification
  needs a new name and its own test.
- (b) A caller feeds merged notes again. The default branch now says
  "delegated admission (addendum 229)", which is true for any PASS note outside
  the set, so it cannot stamp a ratification.
- (c) The release is not adopted, so the loops run the old tick. The fix is live
  only from the adopting release.
- (d) A new universe class carries PASS notes. `UNIVERSE_NOTE_CLASSES` names
  the two read.

## 4. Research, graded

| Source | Grade | Finding |
|---|---|---|
| Buneman, Khanna & Tan, "Why and Where: A Characterization of Data Provenance", ICDT 2001 (LNCS 1973) | A | A datum's provenance has two parts. *Why*-provenance is the source records that justify it; *where*-provenance is the location it was copied from. Our basis gave the *where* of the note (the universe files) as though it were the *why* (a ratification). |
| W3C PROV-DM / PROV-N, W3C Recommendation, 30 April 2013 | A (standards body, consensus-reviewed) | Attribution (`wasAttributedTo`) and derivation (`wasDerivedFrom`) are separate relations. A derived entity is attributed to the agent that produced IT, not to the agent behind its source. A discovered approval is derived under 229 and 231, not attributed to the 137 ratification. |
| IFSB-10, Guiding Principles on Shariah Governance Systems, Dec 2009 (§ Part I; FAQ ¶5) | A (standard-setter) | Shariah governance covers the issuance of pronouncements AND an internal compliance review that checks operations against them. A review can only check what the record says was pronounced. A false "ratified" defeats the review. |
| AAOIFI Shari'ah Standard No. 1, Trading in Currencies | A, ARGUING THE OTHER WAY | Permissibility of a spot currency exchange is a CLASS rule (spot, taqabud, no forward). On this reading, every pair satisfying the conditions is permissible without a per-pair pronouncement, so the label is immaterial. Reconciled in §5: it makes the APPROVALS right (differential (ii)), not the record's claim of who ruled. |
| Ledger addenda 136, 137, 228, 229, 230, 231 | record | §1 step 6. |

No B or C source was needed; nothing here is sold. E: none. No figure is
estimated.

## 5. Reconciliation (code, vault, research)

- **The code** stamped one string for every PASS.
- **The record** names 23 instruments at 136-137 and asks delegated admissions
  to say 229.
- **The research** separates *why* from *where* and attribution from
  derivation. AAOIFI SS 1 says the class rule decides permissibility.

Why they disagreed: a stale document (the docstring's "twenty") and an unbuilt
intent (229's labelling sentence). No assumption has been overturned.

**Reconciled picture.** Keep every approval (SS 1 and 229 agree). Attribute
each approval to the record that produced it:
- 136-137 for the 23 it named;
- 229 for the hand file's later admissions;
- 231 under 229 for discovery, carrying the discovered entry's own note, which
  is its *where* (currency set, issuer documents).

**Rejected alternative: read the ratification register at tick time.** It owns
the ten forex ratifications, but it carries no row for GLD, SLV or the four spot
series, which 136-137 named. Used alone it would have mislabelled six ratified
instruments as delegated: a correction that introduces the defect's mirror. The
set is therefore a frozen copy of the ledger's two entries, held against them
by a test that reads the ledger, and against the register's ten ratification
rows for forex.

## 6. Own measurement (derived from data; measured on this tree)

Script: the scratchpad `measure.py` of this session, run 2026-11-11 against a
COPY of `data/prospecting/screen_buckets.json` with the live `config/instrument_universe.yaml` and the
discovered universe file under `data/prospecting/`. Read only; nothing was
written.

- Rows: 1,279. Decision fields (bucket, valid_until, screened_on) moved:
  **0**. Bases rewritten: 151.
- Corrected:
  - 55 to "catalogue discovery (addendum 231) under delegated admission
    (addendum 229)...";
  - 22 to "delegated admission (addendum 229)...";
  - 74 expired September rows to "approved ... in neither universe file
    today".
- After: the ratified prefix stands on exactly 23 rows, the set. No other row
  carries it.
- A fresh screen of every forex and commodity symbol in the two files:
  - 23 ratified (10 forex, 13 commodities);
  - 22 delegated (18 forex, 4 commodities);
  - 55 discovered (51 forex, 4 commodities);
  - all 100 APPROVED, as before.
- A second pass corrects nothing (idempotent).

## 7. Simulation

None owed. Step 13 applies where a figure, threshold or policy moves, and none
does here. The policy that decides (the bucket) is unchanged, measured in §6 on
every live row. The plants carry the scenarios: discovered, delegated,
ratified, collision, fail-closed, expired-and-absent, idempotence, round trip.

## 8. Break test before adopting (the seven items)

- **Reused holdout, hindsight labels, small N per cell, uncounted trials:** none
  apply. No statistic and no selection.
- **Cost differences:** none. No cost path reads a basis.
- **A settled ruling it re-opens:** none. 229, 231 and 137 stand. Every
  approval stays. F133's withdrawal is untouched and runs before or after
  without interaction: it moves APPROVED to PENDING, and the rebase skips
  non-APPROVED rows.
- **An existing module it duplicates:** `withdraw_refused` is the sibling for a
  withdrawal and moves the bucket. The rebase never does, and it lives beside
  the gate whose basis it corrects. `discovered_aware` is the equities' wrapper
  and is left as it is. Merging the two routes would change the equity basis,
  which is not in this row's scope.
- **Consumer breaks:**
  - `emission.screen_ref` copies the longer text, and no reader bounds its
    length.
  - `grounded_live` reads the universe file's note, not this basis.
  - The old `hand_ruled_screener(notes, valid_until)` call shape still works
    (the existing pins in `tests/test_commodity_forex_universe.py` and
    `tests/test_catalogue_discovery.py` pass unchanged).

Nothing breaks.

**R-CL652-1, SELF-RESOLVED, PROVISIONAL (in force, awaiting presentation).** The
question: correct the standing approvals' basis in place, or let them stand until
their windows close.
- (a) Correct in place, keeping bucket, screening date and window and quoting
  the prior basis inside the new one. Recommended: the register stops stating a
  false ratification now rather than on 2027-01-01.
- (b) Leave the 77 current-quarter rows false until 2026-12-31.

Break test: 0 of 1,279 decision fields moved, a second pass is a no-op, and the
store round-trips.

**R-CL652-2, SELF-RESOLVED, PROVISIONAL.** The question is R4 (a)'s
contradiction: PSLV, SPPP and GLTR are named at addendum 137, while their
hand-file notes say they entered the file by delegated admission 229.
Resolution: the screen basis follows the verdict (137), so they read ratified;
the hand-file note stays as the operator's file wrote it.
Options:
- (a) As built.
- (b) Read them as delegated, which would understate a ratification the ledger
  records.

## 9. Agreement

**Agreement:** all three legs agree that the approvals stand: the code's
buckets are unchanged, the record's 229 delegates them, and SS 1 makes the class
rule decide. They also agree that the basis must name the record that produced
each approval. The one disagreement is between two owners inside the record: the
register owns the forex ratifications but no commodity's. It is resolved by
holding the set against the ledger, which owns both, and against the register
where the register speaks.

*Dated addition, 2026-11-18 (session A6, F74 / CL-322; a restatement, not new research):* this note grades
its sources in a table whose grade sits in a later column, and `tools/r24_conformance.py` reads a grade only in a
table's FIRST column. The rows below copy this note's OWN grades, unchanged, each citing the line it restates.
No source is added and none is regraded.

| Grade | Source, as graded in this note |
|---|---|
| A | Buneman, Khanna & Tan, "Why and Where: A Characterization of Data Provenance", ICDT 2001 (LNCS 1973) (line 113) |
| A | W3C PROV-DM / PROV-N, W3C Recommendation, 30 April 2013 (line 114) |
| A | IFSB-10, Guiding Principles on Shariah Governance Systems, Dec 2009 (§ Part I; FAQ ¶5) (line 115) |
