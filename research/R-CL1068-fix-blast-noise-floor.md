# R-CL1068: why every fix_blast since 2026-12-02 moves the same 111 questions (F20 / CL-1068, session A8, 2026-12-04)

*Session A8, worktree wt-A8. Built the same day on Hussain's word at this terminal ("fix it"), under F20's claim. The row was logged by amos-assistant (vault 7a586a05).
Its cause was stated as an INFERENCE (CL-1011's estate-copy change); this note measures it.*

## Route (R4, in order)

**The claim, with its file and quote.** `scripts/fix_blast.py` *"reported the SAME 111 'moved' questions on every
blast since 2026-12-02, whatever the change"* (vault row CL-1068): 110 `ARCH.append_only.*` SKIPPED → GREEN and
`WATCH.heartbeat` GREEN → RED.

1. **Our own cached data — answered here.** Every blast record in the live tree's `artifacts/fix_blast/`, read
   2026-12-04 (derived from data):

| record | base | moved | of which ARCH.append_only | questions before / after | nightly rc |
|---|---|---|---|---|---|
| cl780_2026-12-03 | 861e4949 | 111 | 110 | 605 / 607 | 0 / 0 |
| cl1042_2026-12-03_r2 | 49bb0279 | 111 | 110 | 605 / 605 | 0 / 0 |
| cl1029_2026-12-02 | 0400e60f | 111 | 110 | 622 / 623 | 0 / 0 |
| cl958_2026-12-02 | fe00af58 | 111 | 110 | 610 / 609 | 0 / 0 |
| cl1001_2026-11-30 | fe071ea5 | 0 | 0 | **0 / 0** | **1 / 1** |
| cl741_2026-11-29 | ac8dccde | 0 | 0 | 283 / 283 | 0 / 0 |
| cl977_2026-11-29 | e6aa1f07 | 0 | 0 | 283 / 283 | 0 / 0 |
| cl986, cl834, cl936, cl939, cl942 (11-20) | — | 0 | 0 | 271 / 271 | 0 / 0 |

   cl780's nightly ran 6,885 s (before), 6,915 s (after) and 7,432 s (after, again), about 5.8 hours in total.

2. **The failing thing's own docstring.** `fix_blast.make_before`: *"A copy whose code is the revision's and whose
   stores — and config, unless asked — are tonight's"*. `benchmark.make_estate_copy` (the AFTER copy) does two
   things more, each with its own docstring:
   * `_seed_tamper_baseline` (F20 / CL-896, session A8, 2026-11-20): *"The copier now carries the live baseline
     into the copy's own tree, where the copy's nightly looks for it."* Without it, *"the nightly therefore read
     about 100 watched stores as first sight"*.
   * `_write_births(stores, dest)`.

   **`make_before` calls neither.** That is the 110: BEFORE reads every watched store as first sight (SKIPPED),
   while AFTER reads them against the seeded live baseline (GREEN). The after-copy is run twice and both runs are
   GREEN, so the noise pair cannot catch it.

3. **The provenance and its scope.** `_seed_tamper_baseline` reads the out-of-tree baseline of whatever root it
   is given as `stores`. Before 72805209 (F20 / CL-993, 2026-11-30 20:32Z), a blast run from a worktree took
   `stores` from the worktree, which has no out-of-tree baseline, so the AFTER copy was seeded with nothing,
   exactly like BEFORE. CL-993 made `stores` the live tree in both copies. From then on the AFTER copy was
   seeded and BEFORE was not. **The asymmetry is CL-896's, dormant since 11-20; CL-993 woke it.** It is not
   CL-1011's, which the row inferred. Both builds are mine (A8).

   `WATCH.heartbeat` (`scripts/run_health_checker.py` step 7) computes the copy's frozen
   `watcher_heartbeat.json` age against the run's wall clock `now`: *"GREEN" if hb_age_min <= 15 else "RED"*.
   BEFORE runs right after the copy is made; AFTER runs about 1.9 hours later. The age crosses 15 minutes
   between the two runs whatever the code is. Both after-runs are RED, so the noise pair cannot catch it
   either. `fix_blast`'s own `STATE_COUPLED` docstring already names this class: *"a liveness age crosses a
   day boundary between runs a minute apart"*. Before 12-02, store-less worktree copies held no heartbeat
   file, so both runs took the same branch.

**R4 clause (c), a second finding the row did not raise:** every 0-move blast before 2026-12-02 was run on a
copy that answered **266 to 283** questions, against **605 to 623** since. The pre-CL-993 blasts were empty of
more than half the questions the nightly asks, so their "0 moved" said nothing about those. cl1001_2026-11-30
answered **0** questions, with both nightlies at rc 1, and was read as "moved 0". **The blasts cited as clean
before 12-02 were partly blind, and one was blind outright.**

## Differential

* **G1, the BEFORE copy is built differently from the AFTER copy.** It lacks the seeded append-only baseline
  and the births. Evidence for: the 110 are all `ARCH.append_only`, SKIPPED in BEFORE and GREEN in both
  afters. *Separates from G2:* a no-op blast (base = HEAD, clean tree) would still move the 110 under G1, but
  not under a code cause.
* **G2, a code change moved the lens.** Against: the same 110 appear across four different bases and builds.
* **G3, a clock-coupled question not declared STATE_COUPLED.** `WATCH.heartbeat` only, as above.
* **G4 (the row's inference), CL-1011's live-stores-in-copies fix.** Not supported: the code path that differs
  is CL-896's seeding, made live by CL-993's `stores` root.

## Gap (R3), and what the build must do

**Missing:** one copy builder for both sides of a blast. Today `make_before` re-implements the copy, and every
later fix to `make_estate_copy` (CL-896's baseline, CL-993's births, CL-931's copy scope) skips the BEFORE side
silently. **What the system does today in its absence:** a fixed floor of 111 moves on every blast, a real
unintended move hidden among them, and 5.8-hour runs that builders wait on and then explain by hand.

The build, PROVISIONAL, under F20's own claim:
* `make_before` becomes `make_estate_copy` with the code overlaid at the revision, so the BEFORE copy carries
  the same baseline, births and scope by construction rather than by copy;
* `WATCH.heartbeat` goes into `STATE_COUPLED` (its own docstring's class), or the copy's heartbeat is read
  against the copy's own birth time. The choice is step 3's;
* a blast that answers 0 questions, or fewer than a stated share of the live nightly's, says so and is not
  written as "moved 0" (the cl1001 case);
* plant: a real cross-lens move still shows. Twin: a no-op blast (base HEAD, clean tree) reads 0 moved.

The drill question the row raises separately (should a hand-off wait on a 5.8-hour blast or cite it as
running, FIX_DRILL step 18) is the cluster's to raise as a ruling, not this build's.

## Source, reconciliation and the build's proof

| Grade | Source | Read | What it settles here |
|---|---|---|---|
| A | Juergens, Deissenboeck, Hummel & Wagner 2009, "Do code clones matter?", ICSE 2009 | CITED, NOT QUOTED (not re-read this session) | a hand-kept copy of a procedure diverges when only one side is changed; here `make_before` is the clone and CL-896, CL-931 and CL-993 changed only `make_estate_copy` |
| D | `artifacts/fix_blast/*.json` in the live tree, the table above | derived from data | the floor of 111 since 2026-12-02 and the 266-283-question blasts before it |

**Reconciliation.** The code said the two copies were built by two functions. The vault row inferred CL-1011
as the cause. The records show the floor starting with the first blast after CL-993. They disagree because the
row was written from the dates alone, and the code path that differs is CL-896's seeding (a stale inference,
not a defect in the row's figures).

**Built** (F20 / CL-1068, PROVISIONAL on the remedy's shape, no ruling needed: it moves no figure in a decision
path):
* `scripts/fix_blast.py` `make_before`: `benchmark.make_estate_copy` (one builder), the working tree's code
  removed, and the revision's code laid over it (`tracked_at`; root `*.md` records now come from the working
  tree in both copies), then `scrub_copy` again;
* `STATE_COUPLED` += `WATCH.heartbeat`;
* `reading()`: a blast where a side answered 0 questions or a nightly failed prints NOT A READING and exits 1.

**Simulation leg (planted run):** tests/test_cl1068_fix_blast_copies.py

7 tests: on HEAD 9db14cab all 7 RED (the before-copy reads SKIPPED where the after-copy reads GREEN, the
floor in miniature); on the build 7 passed. Focused set (`tools/suite_time.py focused`, 5 files): 116
collected, 116 passed.

**Agreement:** the store reading (110 append-only moves, all SKIPPED to GREEN), the code reading (`make_before`
calls none of the seeding) and the planted run (SKIPPED vs GREEN on a two-store tree, gone on the build) agree.
They DISAGREE with the vault row's inferred cause (CL-1011), recorded above. Not yet measured: a real blast on
the build. It runs about 5.8 hours, and per Hussain's 2026-12-04 word nobody waits on it; its record will be
cited when it lands.
