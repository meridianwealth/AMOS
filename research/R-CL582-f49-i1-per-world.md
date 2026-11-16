# R-CL582 — the F49 gate's I1 read red on a healthy input one run day in ten (F49)

Session A6, 2026-11-16. Row CL-582 (vault `05-build/open-items.md`). Every
measurement below was taken on this machine on 2026-11-16 between 17:00Z and
17:40Z, on code at `eb5515b4` (HEAD of `s/A6`) unless a line says otherwise.
The sweep scripts are not committed (scratch); each figure names the function
it called, all of them in `scripts/mc_f49_windowed_rho.py` at `eb5515b4`.

## Route (R4)

**The claim, with its file and quote.** The row: *"The F49 gate's
discrimination invariant fails on a healthy world on one run day's fresh seed
... the windowed co-movement input does not beat its false-alarm threshold in
the `idio_const` variant of seed 2084593852001"*, and *"Not yet routed to a
cause: whether the invariant is too strict for one world in eight or the
windowed input lacks power when idiosyncratic volatility is constant."*

1. **Our own cached data.** HEAD's `inv_discrimination(w, rows,
   derive_shipped)` on the eight worlds of `_seed_of("2026-11-06")` (world seed
   `s*1000+k`, as `main` builds it) fails on exactly
   `2084593852001/idio_const`, and on none of 2026-11-09's. The row reproduces.
   In that world the shipped statistic and the same-day ratio fire on the SAME
   number of co-moving days (margin 0): the strict `>` reads a tie as RED.
2. **The failing thing's own docstring** (`scripts/mc_f49_windowed_rho.py`,
   head): *"I2 first compared shock-firing at a FIXED 5% false-alarm rate, per
   world ... with ~9 shock days a world it is noise ... Restated at the
   consumer's threshold and pooled per seed"*. The gate already found that a
   per-world comparison of two noisy counts is graded too finely, and fixed
   it for I2 only. I1 was left per world.
3. **Provenance and its scope.** I1's claim comes from
   `research/R-F49-windowed-rho.md` §5: *"MR-5 beats ... on BOTH delay and
   power in 8 of 8 worlds"*, measured on **three seeds**. Its scope is three
   draws per variant, not a per-world guarantee. `FALSE_ALARM = 0.05` is
   chosen a priori and is not in question.
4. **Who consumes the value.** One reader: `tests/test_f49_windowed_rho.py`
   `test_the_gate_artifact_is_green_with_every_plant_red` reads the tracked
   artifact the gate rewrites on every run. Nothing in a decision path reads
   I1. The cross-asset loop reads `derive_i2`, which is untouched.
5. **The store of what happened.** The row's own record: a live-tree run on
   2026-11-06 rewrote the artifact RED. Measured here: the 302-seed sweep below.
6. **The ledger.** No disposition on CL-582. F49's ruling history (addendum
   1182's hand to A10) settles who builds, not what. No ruling governs I1's
   grading unit.

The step that answered: **1 and 2** (the reproduction and the gate's own
precedent), with the size of the effect measured at step 5.

## Differential

* **G1, the invariant is graded too finely.** If so, the shipped input beats
  the same-day ratio in every variant at the median. Per-world losses are rare,
  sit at small margins, and grow where the true margin is smallest. Pooling the
  seed's worlds removes them.
* **G2, the windowed input lacks power in some world type** (the row's
  second reading: `idio_const`). If so, some variant's median margin is near
  or below zero over many seeds, and pooling HIDES a real loss.
* **G3, a plumbing fault:** the test reads an artifact a date-seeded run
  rewrites in place, so any fresh-seed gate's test is date-dependent.

**What separates them** (302 run-day seeds, `2025-01-01 + i`, plus 7 and 11;
`inv_discrimination` at HEAD, per world, margin = power − same-day power):

| variant | worlds | per-world RED | median margin | 5th pct | min |
|---|---|---|---|---|---|
| base | 302 | 0 | 0.188 | 0.104 | 0.061 |
| idio_const | 302 | 4 (1.3%) | 0.108 | 0.036 | −0.025 |
| shock6 | 302 | 1 | 0.174 | 0.091 | −0.007 |
| narrow_gap | 302 | 18 (6.0%) | 0.062 | 0.000 | −0.049 |
| short_states | 302 | 7 (2.3%) | 0.108 | 0.023 | −0.068 |
| thin | 302 | 0 | 0.185 | 0.110 | 0.037 |
| dispersion_days | 302 | 0 | 0.184 | 0.110 | 0.043 |
| no_shocks | 302 | 0 | 0.216 | 0.148 | 0.050 |

30 of 2,416 worlds lose; **30 of 302 run days carry at least one** (a gate that
reads red about one day in ten). Every variant's median margin is positive.
The failures sit where the median margin is smallest (`narrow_gap`) or the
test half holds fewest co-moving days (`short_states`, median 248 against
~350). `idio_const`, the row's suspect, fails 1.3% with median margin +0.108.
**G2 is refuted** for the variant the row named and for every other: the
input has power, and the per-world comparison loses only a sampling lottery.
**G1 survives.** G3 is real but is not this row's harm, which is a RED verdict
on a healthy input; G3 only carries it into a test. Recorded under Limits.

## Gap (R3)

**What is missing:** I1 graded at a sample size where its false-RED rate on a
healthy input is ~10% per run day. A world's test half holds ~14 co-moving
spells (mean spell ~25 days, `world`'s `p_HL = 1/25`), so the per-world count
of days above the threshold is an autocorrelated count with few independent
spells. **What the system does today in its absence:** on about one fresh seed
in ten the gate writes a RED artifact and every close whose selection holds
`test_f49_windowed_rho.py` reads red for a reason that is not a fault.

**What the mechanism does that the check does not require:** it records each
world's counts in the artifact (`I1_recorded`, and `worlds_behind` per seed),
so a variant that starts losing systematically stays visible without grading
it. It also adds a plant that is not red by identity: P8, the shipped
statistic read `STALE_ROWS` = 40 rows late. Before this, I1's only plant was
P1 (the same-day ratio compared with itself), which is red under any grading
at all, so it could not show whether I1 can still fail.

## Classification

Not in the delegation interval's stop list. No money, venue order, universe
or compliance. Not a §51 amendment, and not §46.3: that section registers
SCENARIOS in the vault, and this is an engineering gate's own invariant, the
kind this gate's docstring records being restated twice in session. No
append-only text is rewritten (`R-F49-windowed-rho.md` gains a dated note).
Nothing is sent outside. **One new number, `STALE_ROWS = 40`, and it is in a
plant, not a decision path.** Its R1 basis is in the code: chosen a priori as
longer than a mean co-moving spell, then derived from data (below).
`FALSE_ALARM` and the I2 grading are unchanged.

Is changing the check honest, or is it R3's forbidden *"changing the check to
accommodate the build"*? There is no build in this act: `derive_i2` and the
five-row window are untouched. The check itself is the defect, and the
restatement makes I1 claim what was measured (three seeds, pooled per variant)
rather than something stronger. I surface it as a self-resolved provisional
with this break test (addendum 718), not as a ruling.

## Pre-mortem

*Assume this fix failed in a month. Why?*

1. **Pooling hid a real loss.** A future change to `derive_i2` weakens the
   input in one world type only, and the other seven carry the pool. Guard: P8
   shows the pooled invariant still fails a statistic that cannot see the state
   (102 of 102 seeds). `I1_recorded` and `worlds_behind` keep the per-world
   figures in every artifact. **Residual:** a loss confined to one variant,
   small enough that the other seven outweigh it, would pass. Recorded under
   Limits as E1.
2. **The pooled invariant still flickers.** Measured: 0 of 300 fresh seeds RED.
   A rule-of-three bound puts the per-day false-RED rate below ~1% at 95%.
3. **P8 is not reliably red** on some future seed: measured RED on 102 of 102
   at 40 rows. At 10 rows it was 97 of 102, which is why 40 was kept and not
   the shortest.
4. **The live tree's artifact stays red** from its 2026-11-06 run until a run
   on new code rewrites it. The tracked artifact in this commit is GREEN.
   Whether the live tree's working copy differs from it is the close's reading
   (`handoff_check` check T), not this note's.

## Research (graded)

Read from memory of the published texts; nothing was fetched this session, so
every row is **CITED AND NOT QUOTED**.

| Grade | Source | Implication |
|---|---|---|
| A | Holm (1979), *Scand. J. Statist.* 6(2), "A simple sequentially rejective multiple test procedure" | Many separate comparisons, each with a small false-failure rate, compound per run. Eight fresh per-world comparisons at ~1.25% each give ~10% per run day, which is what was measured. |
| A | Luo, Hariri, Eloussi & Marinov (2014), FSE, "An empirical analysis of flaky tests" | Randomness is a named root-cause category of flaky tests. A test whose verdict depends on a draw, with no stated tolerance, is the defect class. |
| A | Parry, Kapfhammer, Hilton & McMinn (2021), *ACM TOSEM* 31(1), "A Survey of Flaky Tests" | The repair for a randomness-dependent assertion is to restate it at a sample size where its error rate is controlled, not to pin the seed. Pinning would delete the fresh seed this estate requires (drill step 13). |
| A | **Arguing the other way:** Simpson (1951), *JRSS B* 13(2), and Higgins & Thompson (2002), *Stat. Med.* 21(11), heterogeneity in pooled estimates | A pooled comparison can reverse or hide a within-group effect. This is the pre-mortem's item 1. Answered by measuring per variant over 302 seeds (no variant's median margin is ≤ 0) and by keeping the per-world counts on the record. It is not answered for a FUTURE one-variant loss (E1). |
| A | Basseville & Nikiforov (1993), already graded in `R-F49-windowed-rho.md` §6 | I1's criterion (power at a fixed false-alarm rate) is unchanged. Only its grading unit moves. |
| E | An offline per-variant audit: the 302-seed sweep re-run when `derive_i2` changes, grading each variant's median margin | Pre-registered as E1, not built. |

## Reconciliation

* **Code** graded I1 per world and I2 per seed. **Vault** has no ruling on
  either grading unit; the register row asks which reading holds. **Research**
  says a randomness-dependent assertion with no controlled error rate is a
  flaky test, and that pooling has a known cost (heterogeneity).
* **Where they disagree, and why.** Code against research: the gate's
  docstring already applied the research's repair to I2 and not to I1. That is
  an **unbuilt intent**: the same session found the defect class once and did
  not carry it to the sibling invariant. The research note's "8 of 8 worlds"
  is a **stale document**, in scope rather than in date: three seeds read as
  "every world". A dated note on `R-F49-windowed-rho.md` corrects it.

## Measured on this tree

* **Reproduction**, HEAD `eb5515b4` code in a scratch `git archive`: per-world
  I1 failures `['2084593852001/idio_const']` on `--seed 2026-11-06`, `[]` on
  2026-11-09.
* **Sweep**, 2,416 worlds: the table under Differential. Measured with
  `inv_discrimination` at HEAD in a `ProcessPoolExecutor`.
* **Pooling choices**, the same 300 fresh seeds:
  - (A) per seed, pooled over its eight worlds: **0 of 300 RED**.
  - (B) per variant, pooled over {7, 11, fresh}: 0 of 300. **Rejected**
    because the two fixed seeds are the same every day and cushion the fresh
    draw: two-thirds of each variant's pool never changes.
* **Plants under (A)**, 102 seeds (`2025-01-01 + i` for i < 100, plus 7 and
  11):

  | plant | pooled-per-seed RED |
  |---|---|
  | shipped statistic lagged 10 rows | 97 of 102 |
  | lagged 20 rows | 102 of 102 |
  | **lagged 40 rows (P8)** | **102 of 102** |
  | lagged 60 rows | 102 of 102 |
  | same-day ratio (P1) | red by identity |

* **What (A) does NOT pin**, 42 seeds: the window LENGTH.
  - Mean-of-ratios windows of 21, 42, 63 and 126 rows read RED on 0, 2, 9 and
    30 of 42 seeds; pooled power is 0.407, 0.302, 0.243 and 0.184.
  - The shipped 5-row window: 0.368. The same-day ratio: 0.212.
  - I1 claims "a window beats one day", not "this window". The research note
    already says length is not identified by any criterion it ran.

## Simulation

The gate is the simulation: `scripts/mc_f49_windowed_rho.py` after the change.

* **Run on copies** of the three live `data/loop_state` cross-asset files, in a
  scratch tree, fresh seed from 2026-11-16: **GREEN, 24 worlds, 129 of 129
  plant runs RED, 0 healthy-invariant failures, byte-identical on re-run.**
* **Plant count moved 147 → 129, and that is not a loss:** P1 is now graded
  per seed (24 per-world runs become 3) and P8 adds 3.
* **Pooled I1 per seed:**

  | seed | hits | same-day hits | worlds behind |
  |---|---|---|---|
  | 7 | 1123 | 659 | 0 |
  | 11 | 946 | 527 | 0 |
  | fresh | 1053 | 617 | 0 |

* **2026-11-06's seed**, the fault: pooled 1070 against 667, GREEN, with one
  world behind (`idio_const`, margin 0) recorded.
* **Real-data record** (recorded, not graded): the panel grew from 3,958 to
  3,985 I1 rows, built through 2026-11-13.
  - Held-out dislocation flips on the grown panel: still 42 → 18.
  - Recorded-call comparison unchanged at 18 of 1,303 declared regimes changed.
* **Plant and twin tests** in `tests/test_f49_windowed_rho.py`, same path,
  same seed (2026-11-06):
  - `test_i1_is_green_pooled_on_the_run_day_a_single_world_read_red` (the
    fault: the tied world, and pooled GREEN).
  - `test_i1_pooled_still_reads_the_same_day_ratio_and_a_stale_input_red`
    (the twin: P1 and P8 RED).
  - On HEAD the plant fails, since HEAD has no pooled grading. HEAD's per-world
    grading of that seed is RED, as reproduced above.

## Break test (before adopting)

* **Reused holdout:** none. The worlds are synthetic, and the real panel's fit
  pin (2020-05-13) is untouched.
* **Hindsight labels:** none. The state is known by construction.
* **Small N per cell:** this IS the defect: per world, ~14 spells. Fixed by
  pooling per seed, about 110 spells.
* **Uncounted trials:** counted here.
  - Two pooling choices (A, B).
  - Four lags for P8.
  - Four window lengths in the scope check.
  - One 302-seed sweep.
* **Cost differences:** none; nothing trades on I1.
* **A settled ruling re-opened:** none. F49's window choice (MR-5), I2's
  grading and the fixed+fresh seed rule all stand.
* **An existing module duplicated:** `tools/capability_inventory.py` on "fresh
  seed", "per seed", "binomial" and "gate tolerance". No shared gate-tolerance
  helper exists. I2's pooling in this file is the precedent followed, so
  I1's grading copies `inv_form`'s shape rather than a new helper.

**Agreement:** the reproduction, the 302-seed sweep and the gate's own I2
precedent agree that I1's red was a per-world sampling lottery on a healthy
input (G1), not a weakness of the windowed input (G2, refuted in every variant
by its median margin). They DISAGREE on one thing: pooling has a cost
(Simpson; Higgins & Thompson), and nothing here fully answers it for a future
change that weakens one world type only. P8 and the recorded per-world counts
narrow it; E1 is the rest.

## Limits

* **E1, not built:** a per-variant audit over many seeds when `derive_i2`
  changes. The pooled I1 would miss a loss confined to one variant that the
  other seven outweigh.
* **G3, not built and not this row's:** a test reading a tracked artifact
  that a date-seeded run rewrites in place makes every fresh-seed gate's test
  depend on the day the gate was last run. This change brings this gate's
  false-RED rate to ~0. The pattern itself is estate-wide and is offered to
  the assistant as a candidate fault, not logged here.
* The per-world sweep scripts lived in the session scratchpad. They are
  described exactly enough above, each by the gate function it called, to
  re-run.
