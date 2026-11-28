# Pre-registration — break-test of R-F66b-5 (FOLDER_RENAME_DELAYS_S, ~5.1 s)

Written 2026-10-14 BEFORE any measurement. Not edited after a run.

## What the constant does (read from `adaptive_apex/governance/gate_report.py`)
`write_record_set` sleeps delays (0, .001, .01, .02, .04, .08, .16, .32, .64, 1.28,
2.56) before each of 11 os.rename attempts of a freshly written exclusive sibling
temp folder; a sharing refusal (WinError 5/32) on every attempt sends the set to
scratch ("unpublished": the record is not published, the run is kept). Attempt
times (cumulative): 0, .001, .011, .031, .071, .151, .311, .631, 1.271, 2.551, 5.111 s.

## Measurement (all in my scratch dir, same volume C: as artifacts/)
For each HOLDER condition, N trials: write a fresh temp folder of files
(rows.jsonl ~2 MB and ~20 MB, summary.json), start/keep the holder, then poll
os.rename every 1 ms (fine grid) until success or 60 s; record T_release = time of
first success after the files were closed (0 if first try succeeds).
Holder conditions:
 H0 none (Defender on-access scan + search indexer + whatever the machine does)
 H1 a second python process looping over the folder's files with plain open()
    reads (no FILE_SHARE_DELETE) — the note's 7/300 condition; reproduce it with
    the shipped schedule run directly (300 trials).
 H2 `git status` looped in a scratch git repo containing the folder.
 H3 `git hash-object` on files inside, looped (note: 0/300).
 H4 a second python process that os.walk's / os.stat's the folder.
 H5 a long reader: a process that opens rows.jsonl and reads it slowly (worst
    case: a session tool reading a large record).
Seeds: holder start offsets drawn from random.Random(20261014).

## Metric
For each budget B in {0.5, 1, 2, 5.1, 10, 30} s, with the schedule = Git's seven
then doublings until the cumulative attempt time reaches B (last delay clipped):
 FAIL(B) = fraction of trials whose T_release exceeds the last attempt time at or
          below B, AND whose release does not coincide with an attempt (computed
          exactly from the attempt times: success iff some attempt time >= T_release).
 WAIT(B) = mean and max seconds the run spends in the retry loop.
Validated by running the SHIPPED schedule directly under H1 (300 trials).

## Refutation rule (fixed in advance)
R-F66b-5 is REFUTED if, on THIS machine:
 (a) under the realistic holders H0, H2, H3, H4, FAIL(5.1) > 1% while FAIL(10) or
     FAIL(30) <= 1% — the budget is too short for a hold the machine actually
     produces; or
 (b) FAIL(B) for some B < 5.1 equals FAIL(5.1) (0 difference over all holder
     conditions with >= 300 trials) AND the 2.56 s doubling never rescues a trial —
     the budget pays wait for nothing (then the wording, not the safety, is refuted:
     "on-access scan holds far longer than 2 ms" is false).
 (c) the claim "an on-access scan of a large rows file holds its handle far longer
     than the 2 ms reader" is tested directly in H0 with 20 MB files: if the max
     H0 hold is < 0.1 s, the stated GROUND is refuted even if the value is harmless.
HOLDS WITH LIMIT if not refuted but a holder condition exists (H5) whose holds exceed
5.1 s — that's the stated scratch-fallback by design; the limit names it.
Note: a failure here never LOSES data (it goes to scratch), so (a) is about
records not published, not about loss.
