# R-CL1506 — MXNZAR.FOREX's daily cache changes unit at 2025-05-02: who reads across it

Session A8, worktree wt-A8, F03 hand #11 (CL-1506 joined after the hand), 2026-12-22. Base 99d3cc2d.
Live tree read-only: `C:/dev/AdaptiveApex/Adaptive_Apex_OneClick_Prod`.

## Route (R4, in order; the claim with its FILE and QUOTE)

**The claim** (vault `05-build/open-items.md`, row CL-1506): *"nothing in the cache or its readers marks or
corrects the step, so any return read across it is a x1000 move"*, naming
`adaptive_apex/research/data_gate.py` (*"the gate admits the series whole: no check reads a unit step"*),
`adaptive_apex/series/adjusted_breaks.py`, `data/cache/MXNZAR_FOREX_daily.csv` and `scripts/t2_live_run.py`
(*"F284's benchmark read through it gives S-BG-7900 an exposure-matched intercept of +38.47 a step"*).

1. **Our own cached data.** The step is real: 9,639 rows, one seam, 2025-05-01 0.0009 to 2025-05-02 0.9459,
   |log return| 6.96 (`research/data/R-CL1506/census_live_2026-12-22.txt`, and `data_defects.worst_jump`).
   Pre-seam zero-return share is above 0.5, so CL-40's repair returns `REFUSED:resolution`.
2. **The failing thing's own docstring.** `research/data_defects.py` names this series itself:
   *"QUANTISED (MXNZAR's pre-2025 history: 11 distinct values, 95.5% zero)"*. `SEAM_LOG_RETURN = 3.0` catches a
   x1000 step (6.96 > 3.0). `research/held_book.py` (CL-308): *"station 1 and T2's dial both refuse
   MXNZAR.FOREX"* and the held-book loader drops its seam and quantised windows.
3. **Provenance and scope.** `config/data_gate_checks.yaml`: `splice_seam` is `state: GATING`, `intervals: [all]`,
   `gap: DEFECT_REPAIRABLE`; `quantised` is GATING on `1d`.
4. **Who consumes the value.** Four readers of this cache:
   - creation (`research/creation_gate._gate_instrument`): seam found, repair run, `dg.decide` refuses on
     `splice_seam` and parks. **Guarded.**
   - the held book (`research/held_book.member_data`, CL-308): seam step and quantised windows dropped; S-BG-7900
     and S-BG-7903 are also void (`config/void_evidence.yaml` line 10). **Guarded.**
   - the sentinel (`prospecting/sentinel.py`, reads `data_defects`): flags it daily. **Guarded.**
   - F284's benchmark (`scripts/t2_live_run._budget_for` -> `testing/evidence_sizing.benchmark_over_bars`):
     reads the cached closes on the path's bar dates with **no defect reading**. **Unguarded.**
5. **The store that records what happened.** `data/loop_state/bg_parked.jsonl`: MXNZAR.FOREX `1d` parked 7 times
   on `splice_seam`, measured *"largest single-bar |log return| 6.96; 1 seam(s) above 3.0; repair
   REFUSED:resolution"* (last 2026-10-20). `data/prospecting/fabric_ledger.jsonl`: sentinel LOOK rows 2026-12-21
   and 2026-12-22, *"probable series splice/ticker collision"*.
   S-BG-7900's T1 bar path (`data/tester/t1_state.jsonl`) runs 2026-09-12 to 2026-10-12. Its equity goes
   0.958 -> 959.10 on 2026-10-10: **the +38.47 intercept is the strategy's own x1001 path step**, already
   logged as CL-1397 and built under F320 (addendum 1728: the T1 engines now hold a close on another scale rather
than book it). The book-level ES reader already leaves such a path out (`UNMARKED_RESCALE`, addendum 1688), and
the strategy is void. The benchmark over the same 26 steps is
   clean: max +0.0074, min -0.0172 (no step).
6. **The ledger.** CL-308 (held book), CL-39/CL-40 (gate, repair), CL-1397 (the path step), addendum 665
   (the void), addendum 1834 (F284's benchmark: *"a hole in any leg's closes leaves the benchmark UNMEASURED"*).

**Step 5 answered.** Clause (a) applies twice: the row and the store disagree about creation and the held book
(both guarded), and the row attributes the +38.47 to the benchmark where the path store shows the strategy's own
step. What survives is one reader: the benchmark leg reads a cached close with no defect reading. Today its
windows do not cross the seam. The vendor overwrites history with no versioning (Research, S1), so a step can enter
a window later.

**Found on the way (a contradiction between two owners, clause (a)):** `scripts/t2_live_run.py` line 1400 says
an UNMEASURED benchmark is one *"which `evidence_sizing` sizes zero on a timing route"*. The owner,
`evidence_sizing._against_the_hold`, says the opposite: *"timing edge UNMEASURED: ... the record stands as sized
against cash (R-CL1135-1, addendum 1834)"*, as its docstring and the ruling say. The code is right and the
comment is wrong. That is reported, not edited here, because `t2_live_run.py` is another cluster's file.

## Differential

- **G1. The cache carries no mark, and readers need one.** Separating evidence: every guarded reader
  re-measures on each read through `data_defects`, and the vendor overwrites with no versioning, so a stored
  mark would go stale on the next refetch. G1 is not the gap.
- **G2. Creation and the held book read across the step.** Refuted by the store (step 5) and by the code
  (step 4).
- **G3. One reader of a cached daily close has no defect reading: F284's benchmark.** Code: `benchmark_over_bars`
  checks for a hole and a non-positive close, and nothing else. A seam inside a window would enter as a return of
  about +999 or -0.999. **Chosen.**
- **G4. `adjusted_breaks` should read FX dailies for a scale step.** It judges adjusted equity dailies at split
  records. A unit step is caught one level down, by `data_defects.seam_indices`, which every gate reader shares.
  Widening `adjusted_breaks` would create a second seam implementation, which F03's own ruling forbids
  (*"a series cannot be bad in one loop and good in the other"*).

## Gap (R3)

**Missing:** a defect reading on the benchmark leg of the timing sizer. **Today, without it:** a vendor unit step
inside a strategy's bar-path window enters the benchmark as a return. An up-step inflates the instrument mean,
which drives the intercept negative and gives a spurious NO_TIMING_EDGE (size 0). A down-step deflates it,
which inflates the intercept up to the cash ceiling. In both cases the number is wrong while the record says it
was measured.

**What the mechanism does that the check does not require:** it guards every leg of every timing strategy
against a step on any instrument, not only MXNZAR. It uses the estate's one seam line, so a later change to that
line moves this reader with the rest.

## Classification (drill step 6)

There is no new number. `SEAM_LOG_RETURN` is read, not restated. Money, venue, universe and compliance are not
touched, and no append-only file is rewritten. The build reads an unmeasurable step as UNMEASURED, which is the
consequence ruling 1834 already gives a hole. **Engineering.** One point is surfaced as a provisional, not
resolved here. On a timing route, UNMEASURED keeps the cash-sized record (ruled). An up-step today gives a
spurious size 0, so this build can, in that case, restore the cash-sized record. That restores the ruled outcome.
It does not raise a size above it. Recommendation: keep it. Break-test: the census below moves 0 of 49.

## Pre-mortem — "this was built and failed within a month: why?"

- **A real move above e^3 in one bar** (about 20x) reads as UNMEASURED. The CL-39 break-test found none among
  real passes at 3.0, and the cost is the ruled cash-sized record, not a zero.
- **A step spread over several bars**, each below the line, passes. That is the same limit every gate reader
  shares, and it is named rather than fixed here.
- **A path whose bar dates skip the step's date** still reads across it, because the ratio spans the gap. The
  plants cover a step between two adjacent path bars, and the ratio is the same either way.
- **Another reader of a held cache appears** without the reading. The census script lists every held leg's
  whole-span seams, so the next session can re-run it.

## Measured on our stores (derived from data, live tree, read-only, 2026-12-22)

`research/data/R-CL1506/census_benchmark.py` covers every T1 strategy (49). It compares HEAD's
`benchmark_over_bars` (from `git show HEAD:`) with this tree's, and gives each the sizing record:
**0 moved**. Of all held legs' cached dailies, **one** carries a seam over its whole span: MXNZAR.FOREX,
2025-05-02, 0.0009 -> 0.9459. It is outside every path window. Output:
`research/data/R-CL1506/census_live_2026-12-22.txt`.

## Research, graded

| Grade | Source (what it sells) | Quote | Bears on |
|---|---|---|---|
| B | EODHD methodology, local copy `READING LIST FOR EDGE/Vendor/eodhd_methodology_2026-12-22.txt` (sha256 f00775687d934053), read in full (sells the data) | *"A correction overwrites the existing record, and change timestamps are not stored."* / *"there is no fixed correction window"* | a step can enter any window on a later refetch; a reader must measure on each read, and a stored mark cannot be trusted |
| D | CL-39 break-test, `artifacts/cl39_data_gate_2026-10-09/` (own) | planted x1000 seam *"caught 19 of 19"* at 3.0 | the line catches a unit step |
| D | **Argues the other way.** The same break-test, carried in `data_defects.SEAM_LOG_RETURN`'s basis (own) | *"at 2.0 a real move (MCK 1.89) starts dying"* | a seam line can discard a genuine move. At 3.0 none died among real passes, and here the cost of a false read is the ruled cash-sized record |
| — | NOT USED: the literature on vendor return errors (e.g. Ince & Porter 2006 on Datastream). Not read in full (addendum 1833), and not needed: no figure is proposed | — | — |

## Reconciliation

- **Code:** three readers guarded and one, the benchmark leg, not.
- **Vault:** F03's ruling says one defect implementation for every reader. Ruling 1834 says a benchmark that
  cannot be measured is UNMEASURED.
- **Research:** the vendor rewrites history silently.

They disagree because of an **unbuilt intent**. F03 meant every reader to share the defect reading, and F284
added a new reader after F03 was built, so it never got one. The row was also partly a **stale document**: it
read the gate from `data_gate.evaluate` and missed `creation_gate`'s seam route and CL-308.

## Simulation leg and agreement

No figure, threshold or policy moves. An existing line is wired to one more reader, and the census stands in for
a Monte Carlo.

**Simulation leg (planted run):** tests/test_cl1506_benchmark_seam.py

Plants on HEAD 99d3cc2d: 5 failed and 4 twins passed (`research/data/R-CL1506/plants_on_head_99d3cc2d.txt`).
After the fix, 9 of 9 pass, and with `tests/test_cl1135_edge_benchmark.py` the total is 19 of 19.

**Agreement:** All three legs agree that a unit step is not a return. The code shares one seam reading, the vault
rules UNMEASURED for an unmeasurable benchmark, and the vendor says history is overwritten silently. They
**disagree** with the row about who is exposed. The store shows creation parked and the held book dropping, and
the +38.47 is the strategy's own path step (CL-1397, addendum 1728), not the benchmark. The census agrees that nothing moves today.
