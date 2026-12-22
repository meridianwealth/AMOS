# R-CL1522 — the F70 gate pairs an applied series with the clean walk by POSITION

*Session A7, F70-DATA-GAP-OPEN-ITEMS, 2026-12-22. Found while scoring R-CL1520-1's pre-registration 2
(`research/R-CL1520-s9-plant-two-defences.md` section 9). CL-1522 (K05, F70; vault ee3b9a6, door lines
b832884a). This note is step 1 of four for R-CL1522-1, a §46.3 repair of the gate's exactness. It
changes no check. The ruled switch (R-CL1114-1, ledger addendum 1845) stays parked at
`research/data/R-CL1520/switch_unlanded.patch`.*

## Route (R4)

Claim: `scripts/mc_f70_data_acts.py` `part_s` reads an application's exactness as
`max(abs(math.log(p / c)) for (_, p), c in zip(a.series, clean)) < 1e-6`, pairing the served series with
the clean walk BY POSITION. Once a bar is deleted from the served series (`RecordReading.dropped`,
`misplaced_prints`), every later bar is compared with the wrong clean bar. With LOCATED_STEP on and
nothing planted, the gate reads *"VERDICT RED (10 of 11 invariants; seed 20270303; plant none"*, S4
False, on one row (world k=377).

Step 2 (the failing thing's own docstring) answers part of it. S1's text is *"every APPLICATION equals
the clean walk (max |log diff| < 1e-6)"*: a statement about the series, which the positional zip
measures only while no bar is missing. S7 already compares BY DATE (`part_s7`, dated 2026-10-15: *"a
print the adjustment deletes is absent, never shifted. Only the stale bar may be absent; every other bar
up to the last served is present"*). `part_s9` pairs positionally too (`zip(served, clean)`). So the
claim stands: a measuring defect in S1/S4/S6 (via `part_s`) and S9. Clause (b): nothing on the record
explains it away.

## The measurement behind step 1

**On the gate's own worlds.** `research/cl1522/measure_step1.py` re-reads every RAW APPLIED row of
`part_s` three ways — positional (today), by date over the bars served, and the bars missing up to the
last served bar against the reading's declared `dropped` — and counts `part_s9` applications that
declared a deletion. Records `research/cl1522/s1_<seed>_<on|off>.json`. Seeds: every seed already seen
by the F70 work (20261013, 71, 739972, 20270301 to 20270306); none is fresh.

| Seed | step | part_s RAW applied | positional inexact | by-date inexact | rows with a deletion | part_s9 applied with a deletion |
|---|---|---|---|---|---|---|
| 20261013 | off / on | 669 / 772 | 0 / 0 | 0 / 0 | 0 / 0 | 0 / 0 |
| 71 | off / on | 653 / 756 | 1 / 1 | 1 / 1 | 0 / 0 | 0 / 0 |
| 739972 | off / on | 625 / 724 | 0 / 0 | 0 / 0 | 0 / 0 | 0 / **12** |
| 20270301 | off / on | 643 / 740 | 0 / 0 | 0 / 0 | 0 / 0 | 0 / 0 |
| 20270302 | off / on | 636 / 740 | 0 / 0 | 0 / 0 | 0 / 0 | 0 / 0 |
| 20270303 | off / on | 655 / 756 | 0 / **1** | 0 / 0 | 0 / **1** | 0 / 0 |
| 20270304 | off / on | 642 / 744 | 0 / 0 | 0 / 0 | 0 / 0 | 0 / 0 |
| 20270305 | off / on | 655 / 756 | 0 / 0 | 0 / 0 | 0 / 0 | 0 / 0 |
| 20270306 | off / on | 635 / 736 | 0 / 0 | 0 / 0 | 0 / 0 | 0 / 0 |

- **The CL-1522 row** (20270303, k=377: intraday, ratio 1.1, sigma 0.02, nominal z 1.59, APPLIED by
  `witness_step` at its own bar): by date the application is exact (2.2e-16); two bars are missing
  (2000-03-07 18:30 and 19:30) and both are DECLARED in `dropped`. The world plants NO print from the
  other side: the two bars are real.
- **Seed 71's one inexact row is not a positional artefact**: k=440 (intraday, ratio 1.25, sigma 0.04,
  z 1.86, `by` witness) is inexact both ways (0.223 = log 1.25: applied at the wrong bar), with the step
  off and on. It lies outside S1's and S6's scopes (the gate reads GREEN on 71). Reported; it shows a
  by-date reading does not hide a wrong application.
- **S9 on 739972**: 12 applications (one world read at several n and u) declare two deletions
  (2000-05-15 18:30 and 19:30), again in a world with nothing stale planted. The gate reads S9 True, so
  none of them fell in a judged row; the positional defect there is latent.
- **Missing equals declared on every row of every seed**: no undeclared loss.
- **With the step off, no `part_s` or `part_s9` application deletes anything.** Every deletion above is
  new with the step.

**On our stores.** `research/cl1522/measure_live_drops.py` (record `research/cl1522/live_drops.out.json`)
reads all 738 live intraday series with split records and a witness, step off and on, read-only.

| Series | step | Record | Deleted |
|---|---|---|---|
| VWDRY.US 1h / 15m | off and on | 2021-05-07, `witness` | 1 bar each: the known stale print (S7's variant) |
| 068270.KO 1h | **on only** | 2025-06-09, factor 0.9615, `witness_step` | 3 bars |
| 068270.KO 15m | **on only** | 2025-06-09, `witness_step` | 11 bars |
| CNQ.TO 15m | **on only** | 2022-08-22, factor 0.9794, `witness_step` | 4 bars |

Declared equals missing on all seven. `research/cl1522/peek_live.py` shows what the step-only deletions
are: CNQ.TO's four deleted 2022-08-23 prints (72.389999, 72.400001, 72.419998, 72.68) each EQUAL a raw
print of 2022-08-18 or 2022-08-19, and 068270.KO's (160900, 161300) equal prints of 2025-06-02 and
2025-06-04. These are ordinary prices on a tick grid, not stale prints: with a 2 to 4% factor the
post-split level sits beside the pre-split one, so `misplaced_prints`' stale-repeat identity (*"a bar
whose price IS a pre-split raw price from the MISPLACED_SESSIONS sessions before bj (to 1e-9)"*) fires
by coincidence. HEAD never applied these records, so the rule never ran on them.

**So two things are true, and they must not be confused.**
1. CL-1522 as logged holds: the positional pairing misreads.
2. Its 20270303 RED was not wholly a false alarm. In a world with nothing stale, the step's application
   deleted two real bars, and on our stores the step deletes 18 real bars on three series. S1's own text
   ("every application equals the clean walk") is broken by a lost real bar. That is a code defect of the
   switch (the step newly exposes `misplaced_prints` to small factors), and it is logged as its own row.

## Step 1: every option broken alone

- **E1 — keep the positional pairing.** Break: it reds a correct application wherever a deletion is
  right (a world that plants a stale print), and where a deletion is wrong it reds by the wrong
  measurement (1,031 bars "off" on k=377), so it cannot say which. A check that is right only by accident
  is a measuring defect.
- **E2 — by date over the bars served; a missing bar is not judged.** Break: it reads k=377 GREEN while
  two real bars are gone, and would read GREEN on a silent loss of any size. It loosens S1 to accommodate
  the switch: R3 forbids exactly that.
- **E3 — by date over the bars served, and the missing bars must equal the reading's declared
  `dropped`** (S7's 2026-10-15 shape). Break: k=377 reads GREEN, because the deletion is declared; it
  catches a silent loss but blesses a declared loss of real bars. `part_s` and `part_s9` plant no print
  from the other side, so in them every declared deletion is a real bar lost. Loosens S1 for the same
  reason as E2.
- **E4 — by date over the bars served, and, in worlds that plant no print from the other side, no bar
  up to the last served may be missing** (declared or not). This is S1's text measured correctly, and
  S8(b)'s own standard (*"the twin - nothing stale (c = 0) - loses no bar to a deletion"*). Break:
  20270303 still reads RED with the step on — now for the true reason (two real bars deleted). The
  switch stays blocked until the new row is fixed. That is a cost to the schedule, not to honesty.
  A second break: a later gate world that does plant a stale print in `part_s` would need E3's
  declared-equals-missing rule for that bar alone (S7's form). None does today.

Leaning, not a recommendation until steps 2 to 4: **E4**, applied to every positional exactness in the
gate (`part_s` for S1, S4, S6; `part_s9` for S9; and `part_s9`'s positional `changed`), with the
declared deletions reported. Scope, thresholds and plants do not move.

**Four-step: step 1 of 4**
