# Pre-registration: role 4, decision 2 (the caller's re-fetch duty), scored on 22 citations

F149 / CL-616, session A1, 2026-11-17. **Committed BEFORE the re-fetch results were read.** A re-fetch checker
(a separate agent, with no shell) was started on the 22 source rows of
`research/R-CL616-role-7-release-operator.md` sections 3 and 10.2 (S1-S10, A1-A6, B1-B6). Its per-row verdict is
one of VERIFIED, PARTIAL, ABSENT, MISATTRIBUTED or UNFETCHABLE. Nothing of its output has been read when this
file is committed.

## The options, as rules over the checker's verdicts

- **D2(b), no duty.** Every non-VERIFIED row goes into the note as it stands. Score: the number of rows that pass
  in DEFECTIVE (PARTIAL + ABSENT + MISATTRIBUTED).
- **D2(a), the caller re-fetches every load-bearing citation and reads it.** Score: it catches every PARTIAL,
  ABSENT and MISATTRIBUTED row. UNFETCHABLE rows are reported as UNCHECKED and counted against nothing. Cost: the
  checker's fetch count, and its token count where the harness reports one.
- **D2(e), a code check only.** It fetches the page and string-matches the normalised quote, with no reader.
  Score: it catches ABSENT rows. It misses MISATTRIBUTED rows, which need a reader for metadata and meaning, and
  PARTIAL rows whose quote is present but whose figure is absent. UNFETCHABLE rows are its blind spot, as they are
  for (a).
- **The fact already on record**, stated here so it is not mistaken for a result: on 2026-11-17 the caller (A1)
  put all 22 rows into a note bound for Hussain without re-fetching any of them. That is an observation of D2(a)
  being SKIPPED on its first occasion. It is not part of the score.

## Reporting

- Counts per verdict, and each option's catch count and miss count, with n = 22 stated.
- The Wilson 95% interval for the defective share.
- **No rate is claimed beyond this draw:** 22 citations, from two legs on one question, on one day.
- The draw is NOT random. It is every row the two legs produced, so it is a census of today's output and a
  sample of nothing else.
