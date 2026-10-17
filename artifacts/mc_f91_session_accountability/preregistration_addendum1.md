# F91 / R-F91-7 — pre-registration addendum 1, written before its code

Written 2026-10-17 by adaptive-apex-oneclick-prod-18, before any of the code
below exists. Its SHA-1 goes into `prereg_addendum1_sha1.txt` beside it.

## Three findings in use, and the design for each

1. **A missing declared test** (amos-assistant, F21's receipt). A test file
   named by the report or by the FILES line that does not exist FAILS T and
   NAMES the file. One bad name never becomes "no tests ran". A defect fix.
2. **Another session's uncommitted lines** (prod-07, F10's close). A selected
   TEST file that differs from HEAD is run at its HEAD version: the blob is
   written beside the tests under a name pytest's default collection never
   matches, and is removed afterwards. A CLUSTER file that differs from HEAD
   still fails T, because that difference is the closing session's own. A
   defect fix.
3. **A red owned by another open fault** (R-F91-7, PROVISIONAL, for Hussain).
   A failing test is EXCLUDED from T only when ALL of these hold:
   - its exact pytest node id appears verbatim in a fault-log row's text;
   - that row is OPEN (no disposition);
   - that row is not one of this cluster's rows.

   Every exclusion is named in the verdict. A red that no row names, a red
   named only by a folded row, or a red named by this cluster's own row still
   fails T. Chosen a priori: a red another session already owns is that
   session's work, and holding this cluster open for it is the "unfinished
   for the next session" harm in reverse. The node-id match is exact, so no
   test is excused by a passing mention of its file.

## Plants (each with a twin)

| Plant | Must read | Twin must read |
|---|---|---|
| Q1 a declared test file that does not exist | T FAIL naming it | the file exists: no such failure |
| Q2 a selected test file differs from HEAD by a peer's line | T run at HEAD's version (the plant's HEAD version passes) | a cluster FILE differs from HEAD: T FAIL, not a reading at HEAD |
| Q3 a failing test whose node id is in another cluster's OPEN row | excluded and named; T PASS | the same row FOLDED: T FAIL |
| Q3b the node id in THIS cluster's open row | T FAIL | — |
| Q3c only the FILE name, not the node id, in another open row | T FAIL | — |

## Refutation

Any plant or twin reading other than stated.
