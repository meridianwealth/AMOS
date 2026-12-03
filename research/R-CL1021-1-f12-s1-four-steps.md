# R-CL1021-1 — what f12's S1 asserts after CL-362: the four steps (F118 / CL-1021, session A7)

Opened 2026-12-03, session A7, worktree wt-A7, at amos-assistant's request. The ask had been self-resolved
in research/R-CL990-1-breach-cures-four-steps.md section 9 (build 6fcc8534, addendum 1563), and that note's
four steps answer R-CL990-1, not this id.

**Four-step: step 1 of 4**
*(2026-12-03, at step 2:)* **Four-step: step 2 of 4**

**The ask.** `scripts/mc_f12_station.py` checks the ensemble station. Its invariant S1 was pre-registered
(`research/R-F12-station-build.md` 0.2) as *"S1 gross, the station equals `average_streams` of the members'
gross streams exactly (the identity 803 relied on)"*. CL-362 (RATIFIED, ledger 8e7c4dc9; built 2a3f3a9c,
addendum 1291) made the station earn the constant mix ln(1 + p̄(e^r − 1)). Between 0 and 1 that is not the
weighted sum. What should S1 assert now?

**The options.**
- **(a)** restate S1 as built at 6fcc8534. On every bar the station's gross equals the constant mix of the
  previous p̄, computed from the gate's own formula, and is never below the weighted sum of the members'
  gross (concavity of the log). Tolerance 1e-12, as pre-registered. Plant `--plant-linear-mix`.
- **(b)** revert to the old identity (the gate as it stood before 6fcc8534).
- **(c)** drop S1. The other invariants stand.

## 1. Step 1 — each option broken alone, on the stores

**Measured on this tree (derived from data).** `research/measure_r_cl1021_1_options.py`:
- every real cell of the gate (`real_cells`, run-on 2026-12-03, the live cache): 150 cells, 145 of them
  multi-member;
- each station built twice: as shipped (constant mix), and under `--plant-linear-mix` (the station earns p̄ · r
  again);
- 4,468 s, at 67bacae0.

Cells where each check fails:

| Check | Shipped (ruled) station | Planted (reverted) station |
|---|---|---|
| (a) S1 restated | **0** | **124** |
| (b) the old identity | **124** | **0** |
| S0 (one-member station = single_returns) | 0 | 0 |
| S2 (net never below the members' average net) | 0 | 0 |
| S2b, the gate's pooled form: RED only if NO cell is strictly cheaper | 124 cheaper, GREEN | 56 cheaper, GREEN |

The cells the shipped station fails under (b) are exactly the cells the plant fails under (a) (150 of 150
agree).

**Breaks.**
- **(a)**
  - (a-1) **Blind where members agree.** 21 of the 145 multi-member cells (`vrp_timing`, `low_vol_rank`,
    `intraday_momentum` and `abnormal_day_momentum` on all five series, plus EURUSD `dead_cat`) never hold
    0 < p̄ < 1. There the two forms are identical by construction, and no form check can see a reverted
    form. This also holds for (b). It is a limit of any S1, not of (a).
  - (a-2) **Tolerance.** It carries 0.2's 1e-12. On the shipped station: 0 false bars on 150 cells. A8's
    unit test uses 1e-15 on toy data. Not a break on our stores.
  - (a-3) **The pin.** The plant pins this one form. A future ruled change of form must restate S1 again,
    and nothing forces it. That is the gap that produced this ask: 2a3f3a9c restated the unit test, not the
    gate.
  - (a-4) **The prediction it makes.** It treats the concavity bound as a property. The form equality is
    the full oracle; the inequality is redundant with it on every bar the equality passes. It earns its
    place only if the form check is ever loosened. Stated, not a break.
- **(b)**
  - (b-1) **Permanently RED on the ruled code.** It fails 124 of 150 cells. Every finished run reads RED: 7
    of 7 RED commits since 2026-11-17 contain 2a3f3a9c, and 0 of 12 GREEN commits do (`gate_verdicts.jsonl`,
    R-CL990-1 section 9). A gate that is always red tests nothing, and a red there is charged to whatever
    close selects it.
  - (b-2) **Reads the reverted station GREEN** on all 150 cells. It certifies exactly the arithmetic CL-362
    struck.
  - (b-3) **Re-opens a settled ruling.** It asserts the form CL-362 ratified away.
- **(c)**
  - (c-1) **Nothing else catches the revert.** Under the plant, S0 and S2 fail 0 cells, and S2b stays GREEN
    with 56 cells still strictly cheaper. With S1 dropped, a station that silently reverts to p̄ · r passes
    the whole gate. S3 to S5, D0 and G1 read bets, linkage, clusters, the ledger and the hold, not the
    station's return, so they cannot see it either. S5's inputs (member net maps) are not the station's
    gross.
  - (c-2) **Loses the identity 803 relied on.** No invariant would tie the station's gross to its members
    any more.
  - (c-3) **Removes a pre-registered invariant** with no replacement. That is a change to the check, which R3
    forbids taking alongside a build.

**Carried from earlier notes.** R-CL990-1 section 9 holds the route, the differential (G1 stale check, G2
station mis-built, G3 data), the gap and the pre-mortem. This step does not repeat them.

## 2. Step 2 — the sources, read in full text and graded

A research leg ran the reading on 2026-12-03. Its fetches went through a text proxy (r.jina.ai) for PDFs. Quotes
are as the leg returned them. Where the leg flagged one as a fragment, it is marked.

| # | Source | Read | Grade | Bears on |
|---|---|---|---|---|
| S1 | Barr, Harman, McMinn, Shahbaz, Yoo (2015), "The Oracle Problem in Software Testing: A Survey", IEEE TSE 41(5):507-525 | FULL body through section 9 (references cut at [67]) | **A** for its definitions (peer-reviewed survey; no measured claim) | (b), (a) |
| S2 | Jia, Harman (2011), "An Analysis and Survey of the Development of Mutation Testing", IEEE TSE 37(5) | through section IX.C, NOT READ IN FULL (conclusion not reached) | **A** | the plant in (a) |
| S3 | Papadakis, Kintis, Zhang, Jia, Le Traon, Harman (2019), "Mutation Testing Advances", Advances in Computers 112 | about the first third, NOT READ IN FULL | **A** | the plant's scope |
| S4 | Winters, Manshreck, Wright (eds.) (2020), *Software Engineering at Google*, ch. 12 "Unit Testing" | FULL chapter | **C** (practitioner experience, no measurement; nothing sold) | (b), (c) |
| S5 | Fu, Sun, Zhang, Liu (2024), "Test Adequacy for Metamorphic Testing", arXiv:2412.20692 | about 84%, not to the end | **E** (preprint, not replicated) | (a)'s inequality |

**What each says, quoted.**
- **S1, section 5.3**, on regression oracles: *"It rests on the implicit assumption that the previous version
  can serve as an oracle for existing functionality."* Of changed requirements: *"the new test oracle cannot
  simply union the new behavior with the old test oracle"*. Section 2.3: *"test oracles cannot, in general, be
  both sound and complete"* and *"we can, nevertheless, define and use partially correct test oracles"*.
  - Against (b): once the specified behaviour changes (CL-362), the old version stops being the oracle.
  - For (a)'s inequality: it is a partial oracle, which S1 admits as legitimate but partial.
- **S2, II-B:** *"then the mutant p′ is said to be 'killed', otherwise it is said to have 'survived'."* I:
  *"The mutation adequacy score can be used to measure the effectiveness of a test set."*
  - `--plant-linear-mix` is a hand-written mutant, and a check that cannot kill it is not effective against
    that fault. Step 1 measured (b) and (c) letting it survive on every cell.
- **S3, section 1:** *"Mutation analysis answers these questions by checking the ability of our tests to
  reveal some artificial defects."* Section 2: *"the accuracy of the score metric is questionable."*
  - Scope: a killed plant shows the check can fail on THAT defect, and nothing about others. This is
    (a-3)'s limit, from the other side.
- **S4:** *"the ideal test is unchanging: after it's written, it never needs to change unless the requirements
  of the system under test change."* And: *"Changing a system's existing behavior is the one case when we
  expect to have to make updates to the system's existing tests."* And, describing what happens rather than
  advising it: *"In the worst case, these obscure tests just end up getting deleted when engineers can't figure
  out how to fix them."*
  - Against (b): a ruled behaviour change is the case where the test changes.
  - On (c): deletion is named as the failure mode of brittle tests, not as a remedy. Grade C, so it shapes
    nothing here.
- **S5, II-A:** *"If some MRs are violated, then the SUT is faulty; otherwise, the SUT passes the test."* V-B:
  suites *"almost revealed all faulty versions that can be revealed by the set of all identified MRs."*
  (fragment)
  - The reading that argues the other way: a relation (here, the concavity inequality) reveals only the
    faults it can reveal. It is weaker than an exact oracle. That is why (a) keeps the exact form, with the
    inequality as an addition, not a replacement. Grade E: worth pre-registering, not deciding on.

**Not read, so cited by nothing:**
- Chen et al. 2018 (ACM CSUR): every copy was blocked.
- Liu, Kuo, Towey, Chen 2014 (TSE 40(1)): a search snippet only.
- "Change-Detector Tests Considered Harmful" (Google Testing Blog, 2015): the body did not load.

**The estate's own record.**
- `research/R-CL585-586-pinned-oracles.md` already cites S1 at grade A.
- `research/R-CL920-ruled-behaviour-plants.md` (F246 / CL-920) and `research/R-F256-ruled-behaviour-residue.md`
  carry the estate's mechanism for "a ruling's enforcement is graded by citation, never by a plant":
  `adaptive_apex/health/ruled_behaviour.py` and its declared plants (`governance/declared_plants.py`).
- (a-3)'s gap, a ruled change that misses its gate, is the kind of thing that mechanism exists for. Step 3
  weighs it.

**The other way, in one line.** No source was found that measures an exact oracle against an inequality. S1
and S5 say a relation is partial. That argues against an inequality ALONE, and for (a)'s exact form plus a
plant. None of the sources covers a floating-point identity at 1e-12, or concavity bounds specifically.

## 3. Step 3 — the options refined from the sources and the breaks, and the recommendation

*(2026-12-03, at step 3:)* **Four-step: step 3 of 4**

**Refinement considered, and why no new option enters.**
- (a-3), the pin, asks for a guard that makes a ruled change of form reach the gate. The estate's mechanism
  for ruled behaviour, `adaptive_apex/health/ruled_behaviour.py` with `governance/declared_plants.py`, runs a
  declared break of a ruling against its enforcing TEST nodes. It holds no plant for CL-362, and its nodes
  are tests, not release gates.
- Extending it to gates is a change to that mechanism, with its own gap and its own owner (F246 / CL-920). It
  would not change which S1 this ask chooses.
- So it is carried as a LEFTOVER (`fix_blast.py` names tests, not gates; addendum 1563), not as an option
  (d). No option was added, so step 1 needs no further break.
- An inequality-only S1 (the concavity bound without the form) was also considered. S1 and S5 of step 2 say a
  relation is a partial oracle, and step 1's plant is exactly a fault such a bound passes: p̄ · r sits ON the
  bound, never below it. Under the plant, `b_bad` = 0 means the gross EQUALS the weighted sum, so a
  bound-only check reads GREEN. It is therefore dominated by (a) and is not carried.

**The recommendation: (a), S1 restated as built at 6fcc8534. Reasons, from steps 1 and 2:**
1. It is the only option that reads the ruled station GREEN (0 of 150 cells) AND kills the revert (124 of 150
   cells). (b) does the reverse on both counts, and (c) kills nothing (step 1, c-1).
2. It is the restatement the ruled build itself wrote into `tests/test_f12_station.py` (*"S1 becomes an
   inequality plus the form"*), carried to the gate. It re-opens no ruling.
3. It keeps an exact oracle (the form) and adds the partial one (the bound) on top, which is what step 2's A
   sources support. It does not replace exact with partial.
4. Its limits are stated and do not change the choice:
   - (a-1) 21 cells blind to any form check;
   - (a-3) the pin, a LEFTOVER.

**The pre-registration's form, fixed here before any prediction is made:**
- S1 is read as the gate reads it: per cell (a cell is bad if ANY bar fails), and the gate is RED if ANY cell
  is bad. No pooled or averaged form is used.
- The step-4 gate is the gate itself, `scripts/mc_f12_station.py`, at its committed blob, run with
  `--all-plants`:
  - the clean run must be GREEN;
  - every plant must be RED;
    *(Dated note, 2026-12-03 ~20:30Z, session A7, appended after the results at 7ca39deb, on amos-assistant's routing; the line above is NOT edited:)* that line is the criterion as stated at step 3, not a claim that every plant read RED. One did not: `--plant-overcharged` CRASHED ("TypeError: _plant_overcharged() got an unexpected keyword argument 'charge'") instead of reading RED, because CL-361 (a+) (2a3f3a9c) added `charge` to `spec_ensemble.ensemble` and the plant was never given it. Logged as CL-1059. What decides this ask is K1-K4 as pre-registered at ee11e772 (section 4), and section 5 reads each of them.
  - `--plant-linear-mix` must be RED on S1.
- The counts each run prints are recorded beside the verdict.

## 4. Step 4 — pre-registration of the R-CL1021-1 break-test (committed before the gate script exists)

**Simulation leg (planted run):** scripts/mc_r_cl1021_1_s1_break.py

**Gate.** `scripts/mc_r_cl1021_1_s1_break.py`. It does not exist at this commit. It is committed ALONE, in a
commit carrying nothing but itself, after this pre-registration and before any scored run, and it is not
edited again before the results. It runs `scripts/mc_f12_station.py` as subprocesses and judges the criteria
below. It edits nothing in the gate it runs.

**What it runs, fixed now:**
- **The gate under test:** `scripts/mc_f12_station.py` at blob `16ec6346f2b85645970f3ad6acd7f2cbd3005774` (as of
  6fcc8534, unchanged at 7385aefb). The wrapper REFUSES to score if the file's blob is anything else.
- **Inputs:** `--run-on 2026-12-03`, the live cache `C:\dev\AdaptiveApex\Adaptive_Apex_OneClick_Prod\data\cache`
  (read-only), the code at the commit HEAD names at run time, recorded in the result.
- **Runs:**
  - at the FIXED seed 20261020 (the gate's R24 fixed seed): the clean run and each of the gate's six plants,
    alone (`--plant-overcharged`, `--plant-merge-on-holdout`, `--plant-single-linkage`,
    `--plant-ledger-drops-exit-cost`, `--plant-intake-blind`, `--plant-linear-mix`);
  - at the FRESH seed 20261203 (chosen a priori: the run date): the clean run and `--plant-linear-mix`.
  - 9 runs in all. They may run concurrently. A run's verdict and counts do not depend on concurrency; only
    its time does.
- **Read per run:** the exit code, the final verdict line (`GREEN: ...` or `RED: <failed invariants>`), and the
  printed counts line (`cells N ...; S0 n, S1 n, ...`).

**Criteria. Each is a pass or fail; the break-test PASSES only if all hold:**
- **K1:** both clean runs exit 0 and read GREEN, with S1 = 0.
- **K2:** both `--plant-linear-mix` runs exit non-zero, and their failed list includes **S1**.
- **K3:** each of the other five plants exits non-zero (the gate's own R24 red list), at the fixed seed.
- **K4:** the wrapper's blob check passes (the gate scored is the gate the ask is about).
- **Materiality:** K1 and K2 are the ask. A failure of either withdraws recommendation (a), and the ask goes
  back to step 1. A K3 failure is a fault in a plant this ask did not touch: it is logged through the door,
  and K1/K2 stand on their own.

**Predictions, written before any run, from step 1's measurement on the same cells:**
- Clean: GREEN, cells 150, **S1 0**.
- `--plant-linear-mix`: RED, **S1 124** (step 1: 124 cells fail (a) under the plant). S0 and S2 0, S2b not
  failed (56 cells strictly cheaper).
- The five other plants: RED on their own invariants, as the gate's R24 states (S2b, S3, S4, D0, G1
  respectively).
- The fresh seed changes nothing in S1 or S2: the seed feeds only S3's holdout noise.

**Not counted.** The f12 solo re-score of the bollinger build, started 2026-12-03 15:18Z at 67bacae0 (before
this pre-registration), is CL-1021's growth re-score, a different question. It is not a run of this test.

## 5. Step 4 — results, against the pre-registration at ee11e772, gate f745cede

**Runs.** `scripts/mc_r_cl1021_1_s1_break.py` at head f745cede (committed alone after ee11e772, not edited
since). The gate under test was `scripts/mc_f12_station.py` at the pinned blob 16ec6346 (K4 checked by the
wrapper). Inputs: run-on 2026-12-03, the live cache, read-only. Records:
`artifacts/mc_r_cl1021_1_s1_break_2026-12-03/` (`summary_fixed.json`, `summary_fresh.json`, and each run's own
gate record). Started about 16:50Z; the fresh seed finished 18:30Z, the fixed seed 19:39Z.

| Run | Exit | Verdict | Failed | S1 cells | Prediction | Held |
|---|---|---|---|---|---|---|
| seed 20261020, clean | 0 | GREEN | none | **0** | GREEN, S1 0 | yes |
| seed 20261020, `--plant-linear-mix` | 1 | RED | **S1** | **124** | RED, S1 124 | yes |
| seed 20261020, `--plant-merge-on-holdout` | 1 | RED | S3, S4 | 0 | RED (S3) | yes (S4 also fires) |
| seed 20261020, `--plant-single-linkage` | 1 | RED | S4 | 0 | RED (S4) | yes |
| seed 20261020, `--plant-ledger-drops-exit-cost` | 1 | RED | D0 | 0 | RED (D0) | yes |
| seed 20261020, `--plant-intake-blind` | 1 | RED | G1 | 0 | RED (G1) | yes |
| seed 20261020, `--plant-overcharged` | 1 | **none: CRASHED** | — | — | RED (S2b) | **NO** |
| seed 20261203, clean | 0 | GREEN | none | **0** | GREEN, S1 0 | yes |
| seed 20261203, `--plant-linear-mix` | 1 | RED | **S1** | **124** | RED, S1 124 | yes |

**Criteria, as registered:**
- K1 PASS: both clean runs are GREEN with S1 0.
- K2 PASS: both linear-mix runs are RED on S1, at 124 cells each, exactly step 1's count.
- K3 PASS as registered (each other plant exits non-zero).
- K4 PASS.
- **The break-test PASSES, and recommendation (a) stands.**

**The prediction that failed, and what it is.** `--plant-overcharged` did not read RED on S2b. It exited 1 with
no verdict line. Reproduced the same day, its traceback ends at `station_doors.build`, `se.ensemble(...,
charge=charge)`:

*"TypeError: _plant_overcharged() got an unexpected keyword argument 'charge'"*

- CL-361 (a+) (2a3f3a9c) added `charge` to `spec_ensemble.ensemble`, and the gate's plant was not given it. So
  since 2026-11-17 that plant has been "caught" by crashing.
- K3 counts exit codes, as the gate's own `--all-plants` does, which is why K3 passes. The registered
  materiality applies: a K3 fault in a plant this ask did not touch is logged through the door, and K1/K2
  stand on their own.
- Logged **CL-1059** (K12, F118, owner A7; vault f08a7099, door lines 87bdee59). The same ruled build that left
  S1 stale left this plant's signature behind.

**Agreement:** the three legs agree:
- step 1's store measurement (124 cells);
- the sources (the old version is not the oracle after a specified change; the plant must be killed);
- this gate (K1, K2 at two seeds).

They disagree in one place: the gate's own `--all-plants` would have reported all plants caught, while the
records show one crashed. That disagreement is CL-1059.

**Not run, stated.** S2b's own plant could not be read here. S2b is not part of this ask.
