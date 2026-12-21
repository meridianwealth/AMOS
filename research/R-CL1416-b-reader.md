# R-CL1416 build: criterion (b) of the cutover comparison, read by its words, per screen version, standardised to the incumbent's mix (F336 / CL-1416, the (b) reader, PROVISIONAL R-CL1416-1 Q2)

Session A11, worktree wt-A11, 2026-12-21. Cluster F336-CREATION-OFF-TABLE-SOURCE, row CL-1416, re-handed by
amos-assistant on 2026-12-21. Built PROVISIONAL on the READY four-step note
`research/R-CL1416-2-cutover-power.md` (recommendation Q-4; prereg fca84d24, gate 41e118d1, results 50f2a29a,
R1/V1 records f5d13a1d), under ledger 0766b79b and the relay of 2026-12-18 in that note's header: *"Build the O-B
reader, then build Q2's recommendation PROVISIONAL once its four steps read READY, then submit the F336 close."*
R-CL1416-1 Q2 is put to Hussain and NOT ruled; nothing here is a ruling.

## Route (R4)

The claim: the cutover comparison has no reader for criterion (b). Its file and quote:
`data/prospecting/cutover_preregistration.md` (2026-09-01): *"Edge-screen episodes on each source's candidates
that found edge concentration meeting the screen's own recorded threshold, divided by episodes run. Measured from
the trial registry + edge-screen records."* Step 3 (the provenance and its scope) answered it: the only
operationalisation was gate d4d10c95's judge reading, withdrawn in `research/R-CL1416-2-cutover-power.md` section
1 as an undeclared departure. Step 4 (who consumes the value): the boundary comparison, G3 of
`research/R-CL1416-ob-reader.md`, which is not built and has nothing to read (b) with.

## Differential

- **D1, an unbuilt reader (chosen).** No module turns the trial registry into (b). `capability_inventory --check
  "screen verdict"` names only `health/grounded_live.py` (a docstring match). `--check cutover` names
  `targeting_table.py` (the write side) and no reader. The two copies of the verdict words are research scripts:
  `research/data/R-CL1416/q2_step1_measure.py` and `scripts/mc_r_cl1416_2_b_reading.py`.
- **D2, a reader that exists but pools.** If the comparison were built on the step-1 script's shape, (b) would
  be pooled across versions. Gate 41e118d1's C4 separates D1 from D2: pooled, an EQUAL table passes the (b) leg
  0.895-0.910 of the time, and standardised 0.494-0.519. So a reader is not enough. It must stratify, or the
  screen change hands the table its leg.
- **D3, the verdict words drift.** `long_leg.screen_legs` and `loop_background` read the verdict by substring.
  A third copy could drift from the writer. Separated by a test that reads `screen_core.ScreenOutcome.result_summary`'s
  own source (`test_verdict_reads_the_calibrated_writers_own_line`).

## Gap

**Missing:** a reader of criterion (b) by the pre-registration's words, which survives the mid-phase screen
change. **Today, in its absence:** nothing reads (b). The comparison that writes the flip (G3) cannot be built
without re-deriving one, and the nearest shape to copy (the step-1 script) pools.

## Classification

No money, venue order, universe or compliance change. It is a pure reader that decides nothing on its own, and
no caller exists yet (G3 is not built). No §51 or §46.3 amendment. No new number: the weights are the phase's
own episode counts, and the tie policy is the pre-registration's. The stratified read is a KC4-counted
clarification of "divided by episodes run", PROVISIONAL on R-CL1416-1 Q2, which is with Hussain.

## Pre-mortem

"This reader failed in a month: why?"
- A third screen version shipped, and its episodes were silently dropped. **Guarded:** an unclassified line
  refuses the read.
- The table ran no episode under a version, and the absent rate read as 0, failing the table, or was skipped,
  passing it. **Guarded:** it refuses.
- The comparison read (b) at 00:00 on the boundary, before rows dated inside the phase had landed. **Not
  guarded here, carried as LIMIT L1.** The measurement below shows rows dated 2026-12-18 still arriving after
  the 12-18 gate read.
- Hussain rules Q-0 (pooled), and the reader's verdict is the wrong read. **Guarded:** every read carries
  `b_passes_pooled` and the pooled rates beside the standardised ones.

## Research

The research is the four-step note's (`research/R-CL1416-2-cutover-power.md` section 2: T1 the reporting
standard, A; T2 Baker and Kramer 2003, A, which argues the other way, the surrogate objection; T3 SAS direct
standardisation, B, a vendor documenting software it sells). Nothing is re-researched. The method is T3's
definition: *"the weighted average of stratum-specific rates in the study population"*, the study population
being the incumbent. The rows bearing on the reader, copied from that note's table (depth and sellers as it
states them):

| Grade | Source | Seller / funder | Verbatim | Bears on |
|---|---|---|---|---|
| B | T3: SAS Institute, SAS/STAT User's Guide, "The STDRATE Procedure: Direct Standardization", https://support.sas.com/documentation/cdl/en/statug/66859/HTML/default/statug_stdrate_details14.htm | SAS Institute, documenting the software it sells | *"the standardized rate of a study group as the weighted average of stratum-specific rates in the study population"* | the reader's arithmetic: one shared mix, the incumbent's, weighting both sources |
| A | T1: Goldacre B, Drysdale H, Dale A, et al., "COMPare", Trials 2019;20:118, https://pmc.ncbi.nlm.nih.gov/articles/PMC6375128/ | Laura and John Arnold Foundation | *"these outcomes were classified as correctly reported"* (an openly declared switch) | the reader carries the pooled read beside the standardised one, so the clarification stays declared |
| A, ARGUES THE OTHER WAY | T2: Baker SG, Kramer BS, "A perfect correlate does not a surrogate make", BMC Med Res Methodol 2003;3:16, https://pmc.ncbi.nlm.nih.gov/articles/PMC212489/ | none stated | *"one cannot rely on the potential surrogate endpoint for valid inference about the true endpoint"* | a screen pass is upstream of a final pass; carried, not solved |

**Simulation leg:** scripts/mc_r_cl1416_2_b_reading.py (gate 41e118d1, run 2026-12-18; R-std is this reader's
arithmetic). No figure, threshold or policy moves in this build.

## Reconciliation

- **Code:** nothing reads (b). The loop reads a screen verdict by substring (`scripts/loop_background.py`,
  `present = "edge present" in (row.result_summary or "")`), and the calibrated writer's words are in
  `adaptive_apex/research/screen_core.py` `result_summary`.
- **Vault and ledger:** Q3 (addendum 163) names both criteria; Q1 = B (addendum 1757); Q2 is open.
- **Research:** the four-step note recommends Q-4. They agree. The one disagreement is T2's surrogate objection,
  which is a property of the ruled (b) and is carried, not solved.

## Measurement (measured on this tree, against the live stores, 2026-12-21)

`py -3.14 research/data/R-CL1416/b_reader_live_measure.py --live <live root> --end 2026-12-18` and `--end
2026-12-21`. Output: `research/data/R-CL1416/b_reader_live_measure_2026-12-21.txt` (derived from data,
`data/trials/kc4_pool.jsonl` and `data/prospecting/targeting_table.json`, 120 rows today):
- window to 2026-12-21: sign incumbent 8,643/11,461, table 1,027/1,212; calibrated incumbent 378/1,724, table
  30/134; 0 unclassified. Standardised: table 0.7658 against incumbent 0.6842, (b) PASSES on today's proxy. Pooled:
  0.7853 against 0.6842.
- **The reader agrees with the gate's own measure on the same store.** `mc_r_cl1416_2_b_reading.measure` over
  2026-10-01..2026-12-18, run today, gives sign 8,643/11,461 and 1,027/1,212, calibrated 367/1,659 and 26/123:
  the reader's figures exactly. The 2026-12-18 gate record read calibrated 284/1,256 and the table at 101 rows.
  The difference is the store, not the reader: rows dated on or before 12-18 were appended after the gate read
  (378 calibrated rows are dated 12-18), and the pool keeps no write time, so the 403 cannot be split by when they
  landed. This is LIMIT L1.
- This is the proxy read (today's table for each tick's), NOT the cutover read. (a) is not this reader's.

## Plants

- RED plant: `tests/test_cl1416_b_reader.py::test_plant_mix_effect_pooled_passes_a_table_the_standardised_read_fails`.
  A table worse within the calibrated screen and level within sign, carrying fewer calibrated episodes. Pooled
  passes it; standardised fails it.
- GREEN twin: `tests/test_cl1416_b_reader.py::test_twin_equal_within_each_version_ties_and_ties_pass`, on the same
  path, equal within each version and in the same mix: a tie, which passes.
- On HEAD f87fd94a, before the build, the file errors at collection (no `cutover_yield` module): all RED. With
  the build: 11 collected, 11 passed. The eleventh,
  `test_an_episode_naming_no_instrument_refuses_and_is_never_dropped`, was written after break test #4 item 1
  found the case. It was RED on the first build and GREEN after the fix.

## Break-test before adopting

- **Reused holdout, hindsight labels, small N per cell, uncounted trials:** the reader decides nothing
  statistical. The hindsight of the READING (chosen after the look) is the four-step note's stated limit,
  carried to the ask. Small N per cell is real for the table's calibrated stratum (30 today), and every read
  carries its cells in `notes`.
- **Cost differences:** none.
- **A settled ruling it re-opens:** none. It keeps Q3's two criteria, 1757's B, and the pre-registration's tie
  policy. The stratification is put to Hussain as a clarification, not slipped in.
- **An existing module it duplicates:** none in the library (Differential D1). `long_leg.screen_legs` reads
  presence and legs for a different consumer, and its words agree with `screen_verdict` on every line form
  (break test item 1).

## What the mechanism does that the check does not require (R3)

C4 of gate 41e118d1 asks only that a standardised read land near 0.5 at equality. The reader also:
- refuses, with the reason, on an unclassified line, an episode naming no instrument, a stratum the table never
  ran, or an empty window, so a new screen version or a fabric gap cannot pass or fail the table silently;
- carries the pooled read beside the standardised one, so either answer to Q2 reads from the same record;
- takes `on_table` and `on_incumbent` predicates, so G3 can attribute by each tick's membership when it has
  it, instead of today's proxy.

**Agreement:** the store measurement, the gate's own `measure` and the reader agree to the episode on today's
store, and the gate's arithmetic (R-std) is the reader's. They DISAGREE with the 2026-12-18 gate record on the
calibrated counts. The cause is measured above (late-landing rows dated inside the window), not a reader
difference, and it is carried as L1 for G3.

**LIMITS.**
- **L1:** the pool's `date` is not its write time, and rows dated inside a window keep arriving after it. The
  boundary comparison (G3) must read (b) only once the phase's rows have settled, and must say how it knows.
  This reader cannot.
- **L2:** today's table stands in for each tick's (stated proxy, R1), until G3 supplies per-tick membership.

**STILL OPEN:** G3, the comparison that writes the flip, built on this reader and the O-B reader. R-CL1416-1 Q2
is with Hussain.

### Break test F336-CREATION-OFF-TABLE-SOURCE#4
- attack the check's own claim :: `py -3.14 research/data/R-CL1416/breaktest_b.py --live <live root>` item 1: ten adversarial rows (summary None, a leading space, a calibrated line with no verdict words, instrument missing or blank, an ISO datetime date, a None date, an OPENED row, a later RESOLVED of the same trial, a legs clause). The first build FOUND a defect: an episode naming no instrument was dropped from both sources silently. It now refuses, and `tests/test_cl1416_b_reader.py::test_an_episode_naming_no_instrument_refuses_and_is_never_dropped` pins it. Output `research/data/R-CL1416/breaktest_b_2026-12-21_run2.txt`
- include files I did not write :: `py -3.14 tools/suite_time.py focused --paths adaptive_apex/prospecting/cutover_yield.py tests/test_cl1416_b_reader.py --run`, which adds the store-write census `tests/test_f200_append_census.py` (A-authored, its walk reads the new module): focused 22 collected, 22 passed
- vary the world size :: `research/data/R-CL1416/breaktest_b.py` item 3: 0 rows (refuses), 1 row (a tie, passes), 1,000,000 rows (1.08 s)
- try the obvious fix and show it is wrong :: `research/data/R-CL1416/breaktest_b.py` item 4. The pooled read (Q-0, the literal words) passes a table worse within the calibrated stratum. An unweighted mean of version rates is not even the incumbent's own rate (0.518 against 0.430)
- run it where I did not write the tests :: `py -3.14 research/data/R-CL1416/b_reader_live_measure.py --live <live root> --end 2026-12-21` on the LIVE pool and table; and `breaktest_b.py` item 5 on the live pool (13,185 incumbent episodes classified, 0 unclassified)
- reproduce on the unchanged code first :: `py -3.14 -m pytest tests/test_cl1416_b_reader.py` with the module absent, as on HEAD f87fd94a: 1 error at collection
- walk it on the AST, not on a string :: `research/data/R-CL1416/breaktest_b.py` item 7: it imports no clock, randomness or os, makes no open() call, and every return of read_yield builds a YieldRead or calls refused(). Run 1 FAILED this item on a wrong check of my own (ast.walk counted the nested return); the check was corrected in run 2 and the run-1 output is kept as `research/data/R-CL1416/breaktest_b_2026-12-21_run1.txt`
