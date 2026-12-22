# R-CL1416-3: the three readings G3 rests on (unread phase, settle rule, fabric-ledger log): four steps


Session A5, worktree wt-A5, 2026-12-22. Cluster F336-CREATION-OFF-TABLE-SOURCE, row CL-1416. The build is 303ea795
(ledger addendum 1876, note `research/R-CL1416-g3-comparison.md`). It was built PROVISIONAL on three self-resolved
readings of the 2026-09-01 pre-registration (`data/prospecting/cutover_preregistration.md`). This note runs the four
steps for each reading, so the readings can be confirmed or re-ruled. Q1 (1757) and Q2 (1834) are RULED and are not
re-asked (R2).

- **P1:** what a phase that cannot be read by the words counts as, under *"Otherwise: shadow continues one more
  phase; a second consecutive miss is a finding recorded against the fabric's v1 ranking"*.
- **P2:** when a closed phase's read is final, given that rows dated inside the phase keep arriving after it (1807's
  L1).
- **P3:** where the comparison is logged, given *"The comparison and any cutover are logged as a research-lane
  phase-boundary event in the fabric ledger and this file's directory"*.

**Four-step: step 1 of 4**

## 1. Step 1 — break EVERY option alone, on our stores

### P1, the options

- **O1 (built): UNREAD is not a miss.** Shadow continues, and the phase is recorded UNREAD. Break: an estate that
  never records can never accumulate a miss, so the finding clause never fires. Measured: 2026-Q3 and 2026-Q4 are
  both UNREAD (`research/data/R-CL1416/g3_live_measure_2026-12-22.txt`), so under O1 the fabric's ranking is never
  judged for either. That is true of the ranking, but it is a cost: two phases pass with no verdict.
- **O2: UNREAD counts as a miss.** Break: on 2027-01-02, 2026-Q4 reads UNREAD and 2026-Q3 already reads UNREAD, so
  O2 records *"a second consecutive miss ... a finding recorded against the fabric's v1 ranking"* on 2026-Q4's FINAL
  with no comparison ever run. The finding would rest on a recording gap, not on the table's record. R4 clause (c):
  a declared gap explains the absence of a measurement, never the value of one.
- **O3: an UNREAD phase is escalated** (recorded and surfaced to the sitting) and counts neither way. Break: it
  adds a human step to a mechanical rule, and the pre-registration names no such step. O1 already surfaces UNREAD
  through the record, and the coverage reason names the first unrecorded tick.

### P2, the options (the measurement every option is broken against)

`py -3.14 research/data/R-CL1416/r3_step1_pool_lag.py`, output `research/data/R-CL1416/r3_step1_pool_lag_2026-12-22.txt`
(derived from data). The script reads 30 capture days of `data/trials/kc4_pool.jsonl` on `evidence/live-stores`
(2026-10-12 to 2026-12-22) and places 12,413 RESOLVED screen rows by the snapshot pair they first appear in. Each
row's arrival lag after its own `date`, as a lower bound:
- 45.9% arrive on day 0;
- 89.8% by day 1;
- 98.7% by day 2;
- 98.8% by day 3;
- 99.98% by day 4;
- the last, 2 rows, by day 7.

The upper bounds are wider, because snapshots are days apart, up to 14 days.

- **S1 (built): FINAL once two consecutive daily reads agree to the count.** Break: a quiet day, such as the
  creation loop down for a day, makes two reads agree early. Rows that arrive after that land as REFINE rows. They
  never act, but the FINAL then rests on a read that is not complete. How often that changes the verdict is the
  step-4 question.
- **S2: FINAL at the boundary tick, one read.** Break: by the lower bound, about 54% of the last day's rows and
  about 10% of the day before's are not there yet. Near a tie, that can decide the verdict.
- **S3: FINAL a fixed number of days after the boundary** (for example 8, the measured maximum lag plus one).
  Break: the number is new, and it enters a decision path, which the drill's step 6 classes as a STOP for the
  sitting. It is also fitted to 30 capture days of one quarter. A slower vendor or a loop outage makes it too fast,
  and nothing would then say so.
- **S4: a write-time watermark** (the pool records when each row was written, and the read waits until no row
  dated inside the phase has been written for a stated time). Break: the pool keeps no write time, so S4 is a
  change to a store every creation path appends to, outside this cluster. It also still needs a stated time, as
  S3 does.

### P3, the options

- **L1 (built): log in the pre-registration's directory only** (`data/prospecting/cutover_comparisons.jsonl`).
  Break: the words name two places, *"in the fabric ledger and this file's directory"*, and L1 meets one.
- **L2: add an eighth `FabricEvent` kind.** Break: `adaptive_apex/prospecting/fabric_ledger.py` says of the enum,
  *"An eighth kind is a governance act, not a new member here."* It also cannot be self-resolved.
- **L3: write the comparison as an existing kind,** for example `LEVEL_MOVE` or `BUDGET_REALLOCATION`. Break:
  every reader of those kinds would count it as that act. `budget_governor.spend_from_ledger` sums every entry's
  `cost_vector` whatever its kind. Measured: 11 modules under `adaptive_apex/` and `scripts/` name `FabricEvent`
  members or `BUDGET_REALLOCATION` (grep, 2026-12-22). This is a mislabelled event in a ledger those modules fold.

**Four-step: step 2 of 4**

## 2. Step 2 — research at each break, graded, quoted

| Grade | Source | Verbatim | Bears on |
|---|---|---|---|
| A | Akidau, Bradshaw, Chambers, Chernyak, Fernández-Moctezuma, Lax, McVeety, Mills, Perry, Schmidt, Whittle, "The Dataflow Model", PVLDB 8(12), 2015, https://www.vldb.org/pvldb/vol8/p1792-Akidau.pdf (Google; full text extracted with pypdf, 12 pages; read 1.3, 2.3, 3.2, 3.3.3, 3.3.4) | section 1.3, footnote 6: *"For most real-world distributed data sets, the system lacks sufficient knowledge to establish a 100% correct watermark."* | S2, S3, S4: no rule can know a phase is complete. Each is a heuristic, and S3 and S4 put a number on one |
| A | Akidau et al. 2015, https://www.vldb.org/pvldb/vol8/p1792-Akidau.pdf, section 2.3 | *"They are sometimes too fast , meaning there may be late data that arrives behind the watermark."* | S1's break (a quiet day settles early) and S2's break (the boundary read is early) |
| A | Akidau et al. 2015, https://www.vldb.org/pvldb/vol8/p1792-Akidau.pdf, section 2.3, Accumulating mode | *"later results become a reﬁnement of previous results."* | S1 keeps late rows as REFINE beside the FINAL, never overwriting it |
| A, argues the other way | Akidau et al. 2015, https://www.vldb.org/pvldb/vol8/p1792-Akidau.pdf, sections 2.3 and 3.3.4 | *"They are sometimes too slow ."*; *"processing a majority of the data quickly is much more useful than processing 100% of the data more slowly."* | against waiting at all (S3, S4). S1 waits one quiet tick. The cost of a delay here is a phase of shadow, not a wrong flip |
| A | Akidau et al. 2015, https://www.vldb.org/pvldb/vol8/p1792-Akidau.pdf, section 3.2 | *"Never rely on any notion of completeness."* | the design stance: decide on a settled read, and record what arrives after it |
| NOT USED | Nosek, Ebersole, DeHaven, Mellor, "The preregistration revolution", PNAS 2018, https://pmc.ncbi.nlm.nih.gov/articles/PMC5856500/ | (not read: the fetch returned a browser-check page, 2026-12-22; addendum 1833, full text or not used) | P1, how a deviation from a pre-registered plan is reported. Asked for through amos-assistant |

**At each break, what the research says.**
- **P1, O2's break:** no external source is leaned on. The governing text is the estate's own R4 clause (c),
  ratified in ledger addendum 408: *"a declared gap explains the ABSENCE of a measurement, NEVER THE VALUE of
  one."* Counting UNREAD as a miss gives a recording gap the value of a verdict.
- **P2:** the paper's footnote 6 rules out S4's premise that a write-time watermark makes the read complete. Its
  section 2.3 names the two failure modes S1 and S2 trade between. Accumulating mode is the shape S1 already has.
  The other-way passages bound how long S1 should wait: one tick, not a fitted lag.
- **P3:** no external source. The constraint is the enum's own text (step 1, L2).

**Four-step: step 3 of 4**

## 3. Step 3 — refine, and the recommendation

- **P1: O1, as built.** UNREAD is recorded, is not a miss, and keeps shadow. O1's own break (two phases pass with
  no verdict) is answered by the act surfaced in addendum 1876, not by the reading: a release carrying 303ea795
  before 2027-01-01 makes 2027-Q1 the first readable phase.
- **P2: S1', a refinement of S1.** S1's break is a quiet tick. When the creation loop does not run between two
  reads, nothing new can arrive, so the reads agree and the phase settles while rows from the loop's earlier
  sweeps are still to be written. **S1':** a closed phase is FINAL once two consecutive reads agree to the count
  AND the creation loop wrote at least one progress row (`data/loop_state/bg_progress.jsonl`, `t`) ~~on a day after
  the earlier read and on or before the later one.~~ *(Dated correction, 2026-12-22, same day, before the build: off by one day against the gate, whose condition is that the day of the earlier read was an up day. A fabric tick runs just after midnight, so the loop's run between two reads falls on the earlier read's own day. As built and as simulated: a progress day on or after the earlier read's day and before the later read's day.)* It adds no number: the condition is "the source of late rows
  ran in between". S2 is not recommended (the boundary read misses most of the last day). S3 and S4 are not
  recommended (each needs a new number in a decision path, and S4 also needs a change to a store outside this
  cluster). The REFINE rows stay, so a verdict a late row would change is recorded, never acted on.
- **P3: L1, as built.** Log beside the pre-registration, and add no eighth kind. Whether the pre-registration's
  words *"in the fabric ledger"* need L2 is a governance act, and it is put to Hussain as the one question here
  that is his alone.

**Deciding inputs:**
- `research/data/R-CL1416/r3_step1_pool_lag_2026-12-22.txt`
- the creation loop's progress days in 2026-Q4 (`data/loop_state/bg_progress.jsonl`)

**Four-step: step 4 of 4**

## 4. Step 4 — pre-registration

Written and committed BEFORE the gate is written or run. The gate, `scripts/mc_r_cl1416_3_settle.py`, is committed
alone after this, then run, and the results cite this commit. It tests P2 only. P1 and P3 are readings of words,
with no figure to simulate; their breaks are in step 1.

**Question.** At the scale and lateness our stores show, does S1' settle a closed phase on the same (b) verdict a
complete read would give, at least as often as S1 and S2?

**Inputs, measured by the gate at run time (derived from data):**
- the arrival-lag distribution: the lower-bound histogram in
  `research/data/R-CL1416/r3_step1_pool_lag_2026-12-22.txt`, with the upper-bound histogram run as a sensitivity;
- the creation loop's down-day rate q: the share of days from 2026-10-13 (the first day `bg_progress.jsonl` rows
  carry `t`) to 2026-12-21 with no progress row, read from the live store.

**Inputs, fixed now (derived from data, 1807's live measure, window 2026-10-01..2026-12-21, 82 days):**
- 13,185 incumbent screen episodes, about 161 a day;
- the table's share is 1,212 of 11,461 sign episodes, 0.106;
- the incumbent's sign yield is 8,643/11,461, 0.754.

**Simulation (chosen a priori).**
- One phase is 92 days. Rows dated in its first 84 days have all arrived by the boundary, so only their counts
  enter. Each row dated in its last 8 days arrives at its date plus a lag drawn from the distribution.
- An arrival that falls on a down day (probability q, independently per day after the boundary) moves to the
  next up day.
- The read at tick k (k = 0 at the boundary) includes arrivals up to day k-1.
- The table's true rate is 0.754 × (1 + d) and the off-table rate keeps the incumbent's rate at 0.754, for d in
  {-0.02, -0.01, 0, +0.01, +0.02}. Near a tie is where lateness can decide.
- Verdict: the table's yield is at least the incumbent's (ties pass), the pre-registration's (b) on one stratum.
- 2,000 phases per (seed, d). Seeds: fixed 1416 and 1876, plus a fresh seed, the run day as YYYYMMDD.
- Rules:
  - S2 = read 0;
  - S1 = the first k ≥ 1 whose read equals read k-1;
  - S1' = S1 and day k-1 was an up day.
  A rule that has not settled by k = 30 is recorded as unsettled and counted as a mismatch.

**Criteria, fixed now (chosen a priori):**
- **C1:** P(S1' FINAL verdict differs from the complete verdict) ≤ 0.01 at every d, on every seed, on the
  lower-bound lags. 0.01 is the smallest rate this run can resolve against 2,000 phases, and it is NOT a number
  the build carries.
- **C2:** P(mismatch) for S1' ≤ that for S2 at every d, on every seed.
- **C3, reported with no threshold:** the mean settle delay of each rule; the upper-bound sensitivity; and S1
  against S1'.
- **PASS** = C1 and C2 on every seed. The **RED plant** `--plant-coinflip` (S1' replaced by a fair coin) must fail
  C1 on at least one seed. If it does not, the gate is void.

**What each outcome means, stated before the run.**
- **PASS:** the recommendation stays S1', and S1' is built (one condition in `cutover_comparison.tick`).
- **FAIL on C1 alone:** the recommendation stays S1', since no rule without a number does better. The residual
  mismatch rate goes to Hussain with the ask as the cost, and REFINE records every case.
- **FAIL on C2:** S2 settles truer than S1', which would mean waiting hurts, so the recommendation is re-opened in
  a dated note. Nothing is rebuilt on the same reading.

## 5. Results of the pre-registered gate (pre-registration 9308d0af, gate 8e4c41bd)

**Simulation leg:** scripts/mc_r_cl1416_3_settle.py

Run 2026-12-22.
- Commands: `py -3.14 scripts/mc_r_cl1416_3_settle.py --live <live root> --fresh 20261222`, and the same with
  `--plant-coinflip`.
- Records: `artifacts/gates/r_cl1416_3_settle_2026-12-22.json` and `artifacts/gates/r_cl1416_3_settle_red_2026-12-22.json`.
- Printed: `research/data/R-CL1416/r3_gate_run_2026-12-22.txt` and `research/data/R-CL1416/r3_gate_red_2026-12-22.txt`.

**Outcome: PASS. C1 and C2 hold on every seed. The RED plant reads RED-AS-EXPECTED (S1' as a coin, mismatch
0.48-0.53), so the gate is live.**

Measured input: the creation loop had 2 down days in 70 (q = 0.0286, 2026-10-13..2026-12-21, live
`bg_progress.jsonl`).

| P(final verdict differs from the complete read), 2,000 phases, lower-bound lags | d = -0.02 | -0.01 | 0 | +0.01 | +0.02 |
|---|---|---|---|---|---|
| S2, seeds 1416 / 1876 / 20261222 | 0.0075 / 0.0085 / 0.0125 | 0.019 / 0.023 / 0.0225 | 0.0275 / 0.0275 / 0.026 | 0.0235 / 0.027 / 0.023 | 0.006 / 0.009 / 0.0095 |
| S1 | 0.0 / 0.0005 / 0.0 | 0.001 / 0.001 / 0.0025 | 0.0035 / 0.003 / 0.0005 | 0.003 / 0.001 / 0.0015 | 0.0005 / 0.0015 / 0.001 |
| S1' | 0.0 / 0.0 / 0.0 | 0.0 / 0.0 / 0.0005 | 0.001 / 0.001 / 0.0005 | 0.0005 / 0.0 / 0.0005 | 0.0005 / 0.0005 / 0.0005 |

- **C1 holds:** S1' is at most 0.001 everywhere (≤ 0.01).
- **C2 holds:** S1' is at or below S2 at every d, on every seed.
- **C3, reported:**
  - S1' settles a mean of 4.71-4.76 days after the boundary;
  - on the upper-bound lags, S1' is at most 0.0005 and S2 reaches 0.0595;
  - S1 is up to 0.0035, so the creation-ran condition removes most of S1's residual.

**What this does to the recommendation, as section 4 said before the run.** The recommendation stays S1', and S1'
is built in `cutover_comparison.tick`. P1 (O1) and P3 (L1) stand on step 1's breaks. P3's alternative, an eighth
FabricEvent kind, is Hussain's.
