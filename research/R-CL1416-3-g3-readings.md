# R-CL1416-3: the three readings G3 rests on (unread phase, settle rule, fabric-ledger log): four steps

**Four-step: step 2 of 4**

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

## 2. Step 2 — research at each break, graded, quoted

| Grade | Source | Verbatim | Bears on |
|---|---|---|---|
| A | Akidau, Bradshaw, Chambers, Chernyak, Fernández-Moctezuma, Lax, McVeety, Mills, Perry, Schmidt, Whittle, "The Dataflow Model", PVLDB 8(12), 2015, https://www.vldb.org/pvldb/vol8/p1792-Akidau.pdf (Google; full text extracted with pypdf, 12 pages; read 1.3, 2.3, 3.2, 3.3.3, 3.3.4) | section 1.3, footnote 6: *"For most real-world distributed data sets, the system lacks sufficient knowledge to establish a 100% correct watermark."* | S2, S3, S4: no rule can know a phase is complete. Each is a heuristic, and S3 and S4 put a number on one |
| A | the same paper, section 2.3 | *"They are sometimes too fast , meaning there may be late data that arrives behind the watermark."* | S1's break (a quiet day settles early) and S2's break (the boundary read is early) |
| A | the same paper, section 2.3, Accumulating mode | *"later results become a reﬁnement of previous results."* | S1 keeps late rows as REFINE beside the FINAL, never overwriting it |
| A, argues the other way | the same paper, sections 2.3 and 3.3.4 | *"They are sometimes too slow ."*; *"processing a majority of the data quickly is much more useful than processing 100% of the data more slowly."* | against waiting at all (S3, S4). S1 waits one quiet tick. The cost of a delay here is a phase of shadow, not a wrong flip |
| A | the same paper, section 3.2 | *"Never rely on any notion of completeness."* | the design stance: decide on a settled read, and record what arrives after it |
| NOT USED | Nosek, Ebersole, DeHaven, Mellor, "The preregistration revolution", PNAS 2018, https://pmc.ncbi.nlm.nih.gov/articles/PMC5856500/ | (not read: the fetch returned a browser-check page, 2026-12-22; addendum 1833, full text or not used) | P1, how a deviation from a pre-registered plan is reported. Asked for through amos-assistant |

**At each break, what the research says.**
- **P1, O2's break:** no external source is leaned on. The governing text is the estate's own R4 clause (c),
  ratified in ledger addendum 408: *"a declared gap explains the ABSENCE of a measurement, NEVER THE VALUE of
  one."* Counting UNREAD as a miss gives a recording gap the value of a verdict.
- **P2:** the paper's footnote 6 rules out S4's premise that a write-time watermark makes the read complete. Its
  section 2.3 names the two failure modes S1 and S2 trade between. Accumulating mode is the shape S1 already has.
  The other-way passages bound how long S1 should wait: one tick, not a fitted lag.
- **P3:** no external source. The constraint is the enum's own text (step 1, L2).
