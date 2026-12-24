# R-CL1284 — the closure chain's fresh-seed re-probe re-ran nothing

F294-CLOSURE-REPROBE-UNEXECUTED, row CL-1284; session A10, worktree wt-A10, 2026-12-24. Dispatched from
batch B-2026-12-24a (Hussain, 2026-12-24: "so lets tell the dispatcher group B is done and have a batch
of 33 approved?"). Built on 10d039ce4 (synced from bdbdb1e24; the three files this build touches are
unchanged between them).

**Fix-loop verbs.** `scripts/fix_loop.py take CL-1284` refused: *"CL-1284 is not a live row in the queue
(state absent); only the checker opens rows"*. It is a door row, as CL-1314 was, so this note carries
every section the `diagnose`, `contract` and `prove` verbs would read; the plants and twins were run
directly.

## 1. Route (R4, the defect claim with its file and its quote)

- **The claim (the row):** on a CLOSE act `advance_all` passes a re-probe that ignores its seed, so a
  closure can record a seeded re-probe that never executed a seeded test.
- **File and quote:** `adaptive_apex/health/closure_chain.py` (base 10d039ce4), CLOSE branch:
  `fresh_seed = int(run_on[:10].replace("-", ""))` and
  `reprobe=lambda _seed, g=green: g, fresh_seed=fresh_seed,`, then on CLOSED
  `order.closure_record["probe"] = ("seedless probe: ..." if seedless else f"fresh seed {fresh_seed}")`.
- **Step 1, our cached data:** `research/data/R-CL1284/live_store_measure.txt` (section 9). Seeded
  receipts exist (Q17.C1.drill and Q50.C1, 116 each), and one finding is seeded.
- **Step 2, the failing thing's own docstring:** it DECLARES the design: *"THE RE-PROBE IS TONIGHT'S
  FRESH RUN. Mechanical findings come from record checks with seed None; H39's 'fresh seed' is honoured
  as a fresh RUN ... and the closure record says 'seedless probe' in words."* For a SEEDLESS order that
  answers the claim: there is no seed to vary, and the record says so.
- **Step 3, the provenance and its scope:** the docstring's premise, "record checks with seed None",
  was true on 2026-09-19 when the module was built. It stopped being true on 2026-10-03, when I14
  HC-DRILL-REAL made component 17's drill a seeded receipt (`scripts/run_health_checker.py` step 5,
  `real_drill_receipt(run_on, seed)`). The very next night produced the seeded finding
  F-MECH-CORRECT-Q17.C1.drill (seed 1791250201, 2026-10-04). Clause (c): the declaration explains why
  no seed was varied for record checks. It says nothing about a seeded order, and for one the record
  reads "fresh seed 20261225", a seed no test ran on.
- **The step that answered:** 3. The claim SURVIVES for seeded orders and is answered for seedless
  ones. The row is right about the line and narrower than it reads.

## 2. Check what exists (drill step 3)

- `capability_inventory.py --check reprobe`: only `research/design_sims/remediation_authority_sim.py`
  matches (a design sim, not a re-probe runner).
- `--check "fresh seed"`: 160 modules. The ones that touch this path are `remediation_controller.py`
  (`ChainedOrder.close`, which refuses `fresh_seed == original_seed` by raising `ControllerMisuse`),
  `remediation_v9.close_with_certificate` (passes the callback through), `closure_migration.py` (takes
  an `original_reprobe` callable from its caller) and `governance/r24_seeds.py` (gate seeds, not health
  receipts).
- Grep of `reprobe` across `adaptive_apex/`, `scripts/` and `tools/`: one producer of the callback, the
  line above. There is no registry from a question id to a runnable seeded probe.
- **What does exist and is the seam:** tonight's receipts. `full_assurance._closure_chain` hands
  `advance_all` the history plus `night`, which are CheckReceipt objects carrying `.seed`. The nightly
  already re-runs every seeded probe on a fresh seed (`run_health_checker.py`:
  `seed = args.seed if args.seed is not None else int(now) % (2**31)`) and logs it. So nothing new has
  to execute: the re-probe already ran, and its seed was dropped on the floor.
- **Related row, not this build:** CL-294 (work-order ids not unique). It is why the one seeded order
  is invisible today (section 9).

## 3. Differential (drill step 4)

- **G1 (taken): the seed tonight's receipt ran on is dropped.** The CLOSE branch reads only the
  outcome (`question_days` keeps outcome, not seed). It invents a seed from the run day, and the
  controller's H9 check compares the original against that invented number.
  Evidence: on the base, plant 1 records "fresh seed 20260923" while the receipt ran on 1798079402.
  Plant 2 (tonight's seed equals the original) closes. Plant 4 (an original seed equal to the run-day
  integer) raises `ControllerMisuse` and stops the whole chain section for the night.
- **G2 (rejected as the gap): no seeded probe can be re-executed on demand at close time.**
  True (section 2), but not what H39(a) needs. The nightly has already re-run the original failing probe
  on a fresh logged seed (H9_freshness: *"regenerated with fresh logged seeds every run"*). A second,
  close-time execution would duplicate the nightly's own probe and need a qid-to-callable registry for
  two questions. What separates G1 from G2: tonight's receipt carries the seed, so under G1 the
  re-probe can be honest without running anything new.
- **G3 (rejected): the docstring is wrong for seedless orders too.** The seedless record says
  "seedless probe" in words, and the twin `test_twin_a_seedless_order_closes_on_tonights_fresh_run`
  holds on the base and after the fix. A record check has no seed to make fresh.

## 4. Gap (R3, named before the build)

**Missing:** a SEEDED order's close does not read the seed its re-probe ran on.

**What the system does today in its absence:**
- (a) It writes "fresh seed <run day>" into the closure record, a seed no test used.
- (b) It closes an order whose nightly re-ran the ORIGINAL seed (a pinned `--seed`, or the repeated
  seed 20260907 measured in section 9). That is a memorised fix certified as re-probed.
- (c) It closes a seeded order on a night whose receipt carried no seed.
- (d) When the original seed is the run-day integer (September's seeds were date-shaped: 20260904,
  20260907), it raises inside `advance_all`, and every order loses the night's chain run.

## 5. Classification (drill step 6)

- Health-checker code only. No money, no venue order, no universe or compliance change, no §51 or
  §46.3 amendment, no append-only rewrite, no external send.
- **No new number in a decision path.** The fix reads seeds the receipts already carry, and adds a
  refusal that H39(a) and H9 already state.
- Engineering; no ruling needed (health-checker upgrades need no ruling wait, Hussain 2026-10-05).

## 6. Pre-mortem (drill step 7)

"Assume this fix failed in a month: why?"
- **(i) A GOOD fix never closes because the nightly is pinned to one seed.** The AMBER
  `H39.reprobe_unexecuted.<order>` names it every night. The gate measures it: 0 of 44 and 0 of 50
  GOOD worlds close under a FIXED regime. That is by design (H9), and stated.
- **(ii) Questions with different seeds on one order.** Each question's own seed is named, every one
  must be fresh, and the callback accepts only a seed some receipt carried.
- **(iii) A seedless re-run of a seeded question is GREEN while the seeded probe would be RED.** It
  waits; it does not close.
- **(iv) The chain row's `original_seed` stays None for the live seeded order (CL-294 shadows it).**
  Then the order is treated as seedless. That is CL-294's to fix, stated as residual.
- **(v) A pending CLOSE repeats its AMBER inside the per-order retry loop.** Deduplicated per act per
  night, and pinned (`len(amber) == 1`).

## 7. Research, graded (drill step 8)

A research leg read the sources on 2026-12-24 under addendum 1833's rule: full text, or NOT USED.
It read HTML text through the web-fetch extractor, the first 100,000 characters of each long page.
The quotes are the leg's.

| Grade | Source | Passage | What it says |
|---|---|---|---|
| A | Yu, Martinez, Danglot, Durieux, Monperrus, "Alleviating Patch Overfitting with Automatic Test Generation", arXiv 1810.10614 (ar5iv HTML) [peer review not checked; the text calls itself a major revision of a preprint; read partially] | §3.2, §4.5 | A patch can fix the bug *"only for the input point specified in this specific failing test"*; overfitting was observed for *"26"* of 42 buggy versions. The scope is one repair tool (Nopol) on Java Defects4J, with machine patches |
| A | Ahmed et al., "Is the Cure Still Worse Than the Disease?", arXiv 2511.16858 [preprint; read partially] | §2 | *"Test overfitting happens when an APR workflow generates code that passes white-box tests but fails held-out black-box tests"*; 21.8% (Claude-3.7-Sonnet) and 33.0% (GPT-4o) on TDD-Bench Verified. Its account of Smith 2015 is second-hand |
| A | Gruber, Lukasczyk, Kroiß, Fraser, "An Empirical Study of Flaky Tests in Python", arXiv 2101.09077 [venue not checked; read partially] | §IV-B, §IV-C | Non-order-dependent flakiness is caused *"mostly and to equal degrees by the use of networking and randomness APIs"*; to be 95% sure a test is not flaky takes *"at least"* 170 runs. The scope is PyPI projects |
| B | Hypothesis API reference, hypothesis.readthedocs.io [the maintainers' specification of their own open-source tool; whether they sell support was not checked] **(argues the other way)** | `derandomize`, `@example` | Derandomize is *"designed to enable deterministic CI tests"* and defaults to True on CI; pin a failing input with `@example`; *"running quick deterministic tests on every commit, and a longer non-deterministic nightly testing run"* |
| NOT USED | Smith, Barr, Le Goues, Brun, FSE 2015 (H39's own cited source) | — | the PDF did not decode in the leg's environment; a search-snippet figure was seen and not used |
| NOT USED | Claessen & Hughes, ICFP 2000 (QuickCheck) | — | the PDF did not decode |
| NOT USED | Luo, Hariri, Eloussi, Marinov, FSE 2014 | — | the PDF did not decode |
| E | how many fresh seeds a fix must pass to count as general | — | no source measures it (Gruber's 170 counts runs needed to detect flakiness, not seeds needed to generalise). This build adds no count: one fresh seed per night, as H39(a) says |

### 7a. What the sources change

- **For the design (Yu, Ahmed).** A fix can pass the very input that found the fault and still be wrong.
  That is the memorised-seed case. It is why a receipt that re-ran the original seed is not a re-probe.
- **Against it (Hypothesis).** Keep the original failing input as a PINNED deterministic test, and run
  fresh randomness separately, nightly. The two halves do not conflict here:
  - The pinned half is the chain's own PREVENTION_ESTABLISHED act (a named pinning test, verified to
    exist) and the REGRESSION_PASSED verification lines.
  - The fresh half is H39(a), which this fix makes honest.
  - The "must differ" rule refuses the original seed only as the CLOSURE re-probe. It does not stop the
    original being kept as a test. Taken; no change to the build.
- **Gruber.** One green run proves little. The chain already asks for three GREEN run days with no
  non-green day after the apply (`RESOLVED_GREEN_DAYS`) before the close, so the fresh-seed close sits
  on top of a persistence test, not alone. No change.
- **Not found.** No source names "a record of a seed never run on" as a failure mode. It rests on H39's
  text and on our own plants.
- **Literature ask.** Decodable full text of Smith 2015, Claessen & Hughes 2000 and Luo 2014, asked
  through amos-assistant. None is load-bearing for this build: the decision rests on the ruled H39(a)
  and H9 text and the code.

## 8. Reconciliation (drill step 9): code, vault, research

- **Code:** the nightly re-runs seeded probes on fresh logged seeds and records the seed. The close
  ignored that seed and made one up.
- **Vault and ruled spec:** H39(a) (`amos_health_checker_v10.yaml`, RATIFIED 2026-09-08): *"re-run of
  the original failing probe on a FRESH seed (H9 applied to closure)"*. H9_freshness: *"fresh logged
  seeds every run; no fixed golden set"*.
- **Where code and spec disagreed, and WHY:** a stale document. The module's premise (*"record checks
  with seed None"*) was overtaken by I14 HC-DRILL-REAL on 2026-10-03, and nobody revisited the CLOSE
  branch. The fix carries a dated correction in the docstring and leaves the original text standing.
- **Research:** section 7.

## 9. Own measurement (drill step 10)

Measured on this tree's code over the live tree's stores, 2026-12-24, read only:
`research/data/R-CL1284/live_store_measure.txt`.

- **findings.jsonl:** 1,563 rows; 1 seeded, F-MECH-CORRECT-Q17.C1.drill (seed 1791250201,
  2026-10-04).
- **closure_chain.jsonl:** 1,524 orders (DIAGNOSED 1,521, REMEDIATION_DETERMINED 2, CLOSED 1). None
  carries `original_seed`. The seeded finding's order id WO-2026-10-04-0010 was minted twice; the
  latest-row reader keeps the other finding (F-CAP-...order_freshness.py), so the seeded order is
  hidden (CL-294: 76 of 1,525 ids carry more than one finding set).
- **harness_ledger.jsonl:** 93,894 rows.
  - Seeded receipts: Q17.C1.drill 116, Q50.C1 116, and H39.close.WO-2026-09-05-0004 1.
  - Q17.C1.drill has 116 receipts on 115 distinct seeds. **Seed 20260907 ran on both 2026-09-05 and
    2026-09-07**: a repeated seed in the live record. Early seeds are date-shaped (first: 2026-09-04,
    seed 20260904). The last is 2026-12-24, seed 1798079402, RED.
- **closure_acts.jsonl:** 16 acts (ADVANCE 12, RECLASSIFY 3, CLOSE 1). The only close,
  WO-2026-09-05-0004, is seedless. Its record reads *"seedless probe: the re-probe is tonight's fresh
  run of ['Q31.C1'] (all GREEN on 2026-09-22)"*, which is honest, and unchanged by this fix.
- **Exposure today:** dormant (0 seeded orders visible to the chain). Two seeded questions run
  nightly, so the next seeded order that CL-294 does not shadow takes the CLOSE path.

## 10. Contract (drill step 11)

- **Will go quiet:** a seeded order's closure record naming a seed no receipt ran on; a close on a
  memorised or seedless re-probe; the `ControllerMisuse` crash on a run-day-shaped original seed.
- **Must NOT move:** seedless closes (record "seedless probe", unchanged); a fresh-seeded RED and a
  silent night still reopen at ROOT_CAUSE_ESTABLISHED; `tests/test_closure_chain.py` 22/22.
- **By:** the first nightly after the release carrying this commit.
- The `fix_loop.py` verbs refuse a door row (see the head of this note); this is the contract.

## 11. Plants and twins (drill step 12)

`tests/test_f294_closure_reprobe.py`, 7 tests. On the base 10d039ce4
(`research/data/R-CL1284/plants_on_10d039ce4.txt`): 4 plants FAILED, 3 twins passed. After the fix:
7 passed.

- **Plants:**
  - `test_plant_the_closure_record_names_the_seed_tonights_receipt_ran_on`
  - `test_plant_a_memorised_seed_does_not_close`
  - `test_plant_a_seedless_receipt_does_not_close_a_seeded_order` (and the next fresh-seeded night
    closes it)
  - `test_plant_an_original_seed_equal_to_the_run_day_does_not_crash_the_night`
- **Twins:**
  - `test_twin_a_seedless_order_closes_on_tonights_fresh_run`
  - `test_twin_a_fresh_seeded_red_is_a_false_closure_caught`
  - `test_twin_a_silent_night_is_a_false_closure_caught`

## 12. Simulation (drill step 13)

**Simulation leg:** scripts/mc_cl1284_closure_reprobe.py

`scripts/mc_cl1284_closure_reprobe.py`, on the shipped `advance_all`, one temporary health root per world.
300 worlds per seed. The world is in the script's docstring (chosen a priori).

| Arm | Seed | I1 memo closed | I2 honest record | I3 crash | I4 GOOD closed | FIXED-regime GOOD closed |
|---|---|---|---|---|---|---|
| shipped | 1284 | 0 / 143 GREEN | 87 / 87 GREEN | 0 GREEN | 113 / 113 GREEN | 0 / 44 |
| shipped | 20261224 | 0 / 145 GREEN | 73 / 73 GREEN | 0 GREEN | 105 / 105 GREEN | 0 / 50 |
| shipped, fresh | 77125 | 0 / 163 GREEN | 74 / 74 GREEN | 0 GREEN | 102 / 102 GREEN | 0 / 35 |
| --plant-blind (the base) | 1284 | 45 / 134 RED | 0 / 152 RED | 33 RED | 101 / 101 | 32 / 32 |
| --plant-blind | 20261224 | 23 / 134 RED | 0 / 128 RED | 29 RED | 94 / 94 | 43 / 43 |
| --plant-unchecked | 1284 | 54 / 143 RED | 139 / 185 RED | 0 | 113 / 113 | 44 / 44 |
| --plant-unchecked | 20261224 | 34 / 145 RED | 119 / 157 RED | 0 | 105 / 105 | 50 / 50 |

Files: `research/data/R-CL1284/gate_fixed.txt`, `gate_fresh_77125.txt`, `plant_blind.txt`,
`plant_unchecked.txt`.

**Disclosed, run 1 (`run1_*.txt`).** Shipped I2 read RED: 78/87, 66/73, 62/74. The cause was the
gate's own honesty reading, not the mechanism. It counted the run-day integer appearing ANYWHERE in the
record as dishonest. So it failed every world whose ORIGINAL seed is 20260922, which the record names
truly, as the original. The reading was narrowed to the fresh-seed field before any figure was
recorded, and the invariant's words were unchanged. Both plants stay RED under the narrowed reading.
The base plant's records name no receipt seed at all.

**Scenarios the research covers that the sim must not miss:**
- a memorised seed (I1, FIXED regime);
- a seedless re-run (GAPPY);
- a genuine fix that must still close (I4);
- the collision crash (I3).

The sim does NOT cover several questions with different seeds on one order. The test suite covers
that path only through the code reading; no world has two seeded questions. Stated as a limit.

## 13. Break-test before adopting (drill step 14)

- **Reused holdout:** none. The gate's worlds are drawn per seed and the fresh seed is independent.
- **Hindsight labels:** none. GOOD and MEMO are set before the nights are drawn.
- **Small N per cell:** the FIXED-regime GOOD cell has 35–50 worlds per seed, and its result is a
  structural 0 (the code refuses every such close), not a rate. The I2 cell has 73–87.
- **Uncounted trials:** one gate reading revised (run 1, disclosed above). No invariant or threshold
  moved.
- **Cost differences:** none; no money path.
- **A settled ruling it re-opens:** none. H39(a) and H9 are applied as written, and the seedless
  route is unchanged.
- **An existing module it duplicates:** none. It reads the receipts the nightly already writes, and
  adds no second probe runner (G2 rejected for that reason).

## 14. Triangulation (drill step 15)

**Agreement:** all three legs say the same:
- the code showed the seed reaching no test;
- the ruled spec says the close re-runs the original probe on a fresh seed;
- the store shows the nightly does re-run seeded probes on fresh logged seeds.

So the honest re-probe is the receipt's own seed, and its absence or repetition means the close waits.

**Disagreement:**
- (1) The row reads as if every close is affected. Seedless closes, the only kind that has ever
  happened, were already honest by declaration.
- (2) The store has no seeded order today, only because CL-294 shadows it. The fix is exercised only
  by plants and the gate until CL-294 lands.

## 15. Build (drill step 17)

- `adaptive_apex/health/closure_chain.py`: `receipt_seeds` (the seed each question's last receipt of
  the night carried) and `reprobe_of`, the H39(a) re-probe:
  - a seedless order is unchanged;
  - a seeded order's fresh seed is the receipt's;
  - a seedless or memorised receipt seed returns a reason, and the close waits PENDING with an AMBER
    `H39.reprobe_unexecuted.<order>` receipt, one per act per night.

  Also in this file: the CLOSE branch uses both functions, and the docstring carries a dated
  correction.
- `tests/test_f294_closure_reprobe.py`, `scripts/mc_cl1284_closure_reprobe.py`.

**What the mechanism does that the check does not require.** The row asks that the seed reach a test.
The mechanism also:
- names every question's seed in the record, beside the original;
- refuses a memorised seed BEFORE the controller can raise, so one bad order no longer costs every
  order its night;
- makes an unexecuted re-probe a recorded wait, never a close and never a false reopen (no probe ran
  to fail);
- accepts in its callback only a seed a receipt carried.

**Residual (stated, not built):**
- (a) CL-294 hides the one seeded order.
- (b) `full_assurance.py`'s comment still says "the seedless re-probe". It is in a file this build did
  not claim, and the correction is in `closure_chain.py`'s docstring.
- (c) No world has two seeded questions on one order.
