# R-CL832: nine red gates at the head, and the two stale carries

*Session A6, worktree wt-A6, F74-STANDING-REDS-UNOWNED / CL-832, 2026-11-18. Row logged by amos-assistant
(open-items row CL-832, FAULT_CLASS K12). Its scope grew twice (assistant, 2026-11-18): mc_cl464_fence_roots,
mc_f22_harness_hygiene, mc_f65_occasion_size and mc_cl134_salted_seeds; and the promotion's carry of
`gate:scripts/mc_spawn_provenance.py` citing CL-512, folded since 90f577ff.*

## Route

The claim: ten simulation gates read RED or time out at the working-line head, and no fault row owns them, so
every close that selects them fails on an UNKNOWN cause. File and quote: `adaptive_apex/governance/handoff_check.py`
`read_fold_gates`, *"NO fault row names it"*; close `F35-20261117T004621Z-196` run 1.

R4 step 5 (the store that records what happened) answered. Each gate was re-run at HEAD e1000271 inside wt-A6 through
the close's own runner, `release_gates.run_gates`, with a 900 s timeout. Two gates read a false RED in that first
run because my driver passed the commit where the gates take a date (`--run-on`). Both were re-run with
`--run-on 2026-11-18`. Then step 2 (each gate's own docstring and pre-registration) and step 3 (the provenance of
the code each gate reads, via `git log -L`) located each cause. Each cause is quoted below with its file.

## Measured (on this tree, HEAD e1000271, 2026-11-18)

| Gate | At HEAD | Cause, with file and quote |
|---|---|---|
| mc_cl400_live_store_head | RED, 12.7 s | `live_leg` pins `len(out) == 7 and not differ and len(files) == 10`, a count of the LIVE cluster table on the day it was written. Today: 11 data files, 1 left out (`data/loop_state/bg_data_gate.json`), `differ []`. The invariant (no ruled store reads "not at HEAD") holds. Only the snapshot moved. |
| mc_cl313_ruling_anchor | RED (L1), 84 s | `sec = out_b.split("RULED, OWNED BY NO ROW", 1)[1][:3000]`. The fixture ledger is the live ledger plus the planted text, and the board's section is now **4,922** chars. The planted `ADD-99104` and `ADD-99106` come after the live ledger's own unanchored rulings, past the cut, so `board_lists []`. The tickets tool lists both. |
| mc_f21_governance_tooling | RED, CL-101 18 errors, 78 s | `leg_survival` swaps `di.REPO_ROOT` per world and clears only `di._BLAME_CACHE`. CL-698 (edba2e4d, A5, 2026-11-13) added `_PATH_LOG_CACHE`, keyed on the rev string `"HEAD"`, so every world reads the first repository's log, and `new_verified` is 0 in all 8 events. Production clears it once per index (`_clear_caches`, *"One reading of git per index, never a stale one"*). With every cache cleared per world: **0** errors, and the plant gives **30**. |
| mc_f65_occasion_size | RED (live leg), 202 s | `live_memory` calls `RR.series_for(RR.universe())`. CL-733 (36fc351c, A4, 2026-11-16) made it `series_for(instruments, run_on)` and made it return `load_series`'s `{"series", "missing", "readings"}`. The result is `TypeError: series_for() missing 1 required positional argument: 'run_on'`. J1, J2 and the 3 plants are as registered. This is not CL-516, which is mc_f59's labeller pin. |
| mc_spawn_provenance | RED bare, GREEN `--all` | `main`: with no plant flag, *"GREEN on the clean run; NO PLANT RAN ... this run does not show the invariants can fail"*, exit 1. The close runs a gate bare (`release_gates.signal_of`), so it reads RED at every close. `--all`: GREEN, 5 of 5 plants RED. My own CL-512 fix (90f577ff) made the plants runnable and left the bare path RED. |
| mc_f22_harness_hygiene | RED (FENCE 0/3, FX), 140 s | FENCE: every world, the honest one included, is refused `%TEMP%\pit_replay_*`. CL-721 (be63db59, A2, 2026-11-16) wired `pit_replay` into `judge_survivor` with `tempfile.TemporaryDirectory(prefix="pit_replay_")`. CL-464 had removed the temp folder from the fence's roots on the measurement *"the honest judge writes nothing under the temp folder outside its own scratch"* (`own_roots`). FX: see below. |
| mc_cl464_fence_roots | RED, 2 of 7, 281 s | It drives f22's `arm_fence`, so it has the same cause. TWIN_TREE and TWIN_TEMP are refused the same `pit_replay_` write, which fails I1, I2, I3, I5 and I6. |
| mc_cl730_one_hand | RED (W1), 105 s | RED by its own pre-registration: `research/R-CL730-one-hand-per-session.md` *"W1, as pre-registered, reads RED and is recorded RED"*. The whole residual is G3, *"a red close re-busies a freed session ... the ruled CL-667 design"*. The hand route makes 0 violations. |
| mc_f91_session_accountability | TIMEOUT at 900.8 s | Run to the end with no limit (under a 120 s stack sampler): **GREEN, 936.2 s**. Every plant is as registered, every mutant is caught, and both real-record predictions hold. The samples sit in `real_record`, which calls `HC.verify` on every cluster in the live assignments ledger: 171 clusters (77 OPEN, 90 CLOSED, 4 WITHDRAWN), measured at 489.7 s for the 77 OPEN ones, 6.4 s each. The cause is time, not criterion. |
| mc_cl134_salted_seeds | GREEN with `--run-on` | 8 of 8 invariants GREEN, 7 of 7 plants RED. CLOSED by 4c58fa2d (CL-833), as the assistant measured. |

## Differential

- (a) The code under each gate regressed, so the gate is right. This holds only for f22 FENCE / cl464, in the narrow
  sense that the judge now writes outside its scratch. It is refuted for cl400, cl313, f21 and f65: each one's
  synthetic plants and twins still separate, and the RED arises in a leg that reads live state through a stale
  seam (a count, a truncation, a cache, a signature).
- (b) The gates went stale against moving code or a moving estate, and nothing ties a gate's seam to the
  code it patches. This is supported for f21 (a cache added under the gate's monkeypatch), f65 (a signature),
  cl313 (live ledger growth past a literal cut) and cl400 (a literal count of the live table).
- (c) The gate is right and RED by design. This holds for cl730: its W1 includes the ruled G3 residual. That is a
  criterion question, which goes to a ruling (R3: *"Nothing about the check may be changed to accommodate the
  build"*).
- For f22 / cl464, (a) against (b): two owners contradict, and that IS the finding (R4 (a)). The judge legitimately
  makes and removes its own temp directory, and the fence world gives it no scoped temp. The fix candidates are
  (i) harness side, where each fence world points `tempfile.tempdir` at its own scratch, as the gate runner already
  does for a gate's children (`scratch.child_env`, CL-664), or (ii) code side, where `pit_replay` takes a scratch
  from its caller. I chose (i). Under (ii), every in-process caller of the judge would have to thread a scratch, the
  production loop's temp would gain no protection, and the fence's purpose (no write to a live store) is untouched by
  a self-removed temp directory.

## Gap

The gap is NOT one mechanism. In five gates, a leg reads live state or a patched module through a seam that moved
under it: a literal count, a literal cut, a cache the gate does not clear, a call signature, and a temp folder the
fence world does not scope. Each now reads RED while its invariant holds. In one gate (spawn_provenance), the bare
invocation the close uses is RED by construction. In one (cl730), the pre-registered criterion counts a ruled
design as a violation. Today, every close that selects these gates is NOT_CLOSED on an UNKNOWN cause.

What each build does that the check does not require: f22's scoped temp makes ANY in-process temp use of the judge
fenced-hermetic, not only pit_replay's. f21 clears every done_index cache, not only the one that broke. cl400 checks
that every left-out file is ruled out of git (`live_stores.leaves_git`), which the count never did.

## Classification

Engineering. No money, venue order, universe, compliance, append-only rewrite or new number in a decision path.
Five gate legs are repaired without changing any threshold or criterion: each check asserts the same invariant over
the same plants. **cl730 is the exception and is NOT built here.** Its criterion is a ruling question and goes through
the four steps as its own ask.

## Pre-mortem

1. The cl313 fix reads to the next section header. If the board renames that header, the cut reads the rest of the
   board. Plants still have to appear, so this errs toward finding them (a missed plant would still read RED).
2. The f22 scoped temp hides a REAL leak into the system temp. The fence's job is live stores. A temp write is
   refused in the system temp only if it lands outside the scratch. CL-660's tempfile audit is unchanged.
3. f65's live leg reads EODHD through the cache. With no `--run-on` it is FAILED, named, as before. The close passes
   `--run-on` because the gate now declares it.
4. f91 is cut by a smaller world count. Refused here: f91 is measured first. It is a different defect if the time is
   in the real-record leg. *(Dated 2026-11-18, after the measurement: the time IS in the real-record leg, and the
   gate is GREEN when run to the end, so f91 is budgeted, not cut.)*

## Graded sources

| Grade | Source | Finding | Bearing |
|---|---|---|---|
| A | Luo, Hariri, Eloussi and Marinov (2014), "An Empirical Analysis of Flaky Tests", FSE | Test-order dependency and shared state are a leading root cause of tests failing without a code defect | f21's module cache kept across worlds is shared state between test worlds |
| A | Kim et al. (2021), FSE, on quarantined tests (as cited in R-CL753) | Quarantine entries outlive their reason unless something retires them | The two stale carries |
| B | Google Testing Blog (2016), "Flaky Tests at Google and How We Mitigate Them" (Google's own practice, selling nothing here, self-reported) | Hermetic tests own their temp and environment | f22: the fence world owns its temp |
| A (the other way) | Luo et al. (2014), same | Some environment-dependent failures are REAL defects, and suppressing them hides bugs | Accepted. cl730 is not "repaired" but asked. The f22 fix keeps every live-store plant RED |

## Reconciliation

The code (what runs) moved: CL-698, CL-721 and CL-733 each landed after the gate that reads them. The vault (what
was ruled) is unchanged for every gate except cl730, whose ruled design (CL-667) the gate's W1 contradicts. The
research (what is known) says shared-state seams fail without a defect, and that one fails WITH one should not be
explained away. Where they disagree, the cause is unbuilt intent: no mechanism ties a gate's seam to code that
lands after it.

## Built, and re-run (dated 2026-11-18, after the build)

- Part 1, c25bcc44: mc_spawn_provenance bare = --all. The CL-512 and CL-322 carries are retired.
- Part 2 makes five changes:
  - mc_f21 clears `di._clear_caches()` per world.
  - mc_cl313 reads `unanchored_section` whole.
  - mc_cl400 checks `live_as_predicted` as the invariant.
  - mc_f65 takes `--run-on` and reads the new reader shape.
  - mc_f22 points `tempfile.tempdir` at each fence world's scratch. The wrong-site plant keeps the SYSTEM temp
    (`SYSTEM_TEMP`, read at import). Without that, the first build turned cl464's I6 RED: the plant's source
    landed in scratch, so the plant was caught. That is a plant the redirect must not reshape.
- mc_f91 is BUDGETED under addendum 984's rule at 2,809 s (3 x 936.2).

Re-run through `release_gates.run_gates` in wt-A6, dated 2026-11-18:

| Gate | Result |
|---|---|
| mc_cl400 | GREEN, 9.8 s |
| mc_f21 | GREEN, 74.3 s |
| mc_cl313 | GREEN, 77.3 s |
| mc_f65 | GREEN, 203.9 s, live leg RAN on 10 series |
| mc_spawn_provenance | GREEN, 0.5 s |
| mc_cl134 | GREEN, 18.2 s |
| mc_cl464 | GREEN, 7 of 7, 264.2 s |
| mc_f22 | FENCE GREEN, 3 of 3 plants RED; FX RED in the worktree only |

f22's FX RED is environment, not CL-832. A worktree carries no live stores (S16-S17), so `cost_blocks_for` reads
`FileNotFoundError: ... data\prospecting\targeting_table.json`. Run read-only against the live tree's stores, FX is
GREEN: 4 of 4 relations right, 3 of 3 plants RED, 122 non-FX blocks. The close read f22 GREEN at base in its estate
copy.

**Left for a ruling: cl730 only.** Its W1 counts G3, the ruled design, as a violation. It goes through the four
steps as its own ask.

**Limit.** f91's time grows with the assignments ledger, at about 6.4 s per OPEN cluster. The first TIMEOUT under its
budget re-opens this, as for every budgeted gate.

## Simulation leg

Each gate is its own simulation (`scripts/mc_<slug>.py`, R24 literal), run here with its plants RED and its twin GREEN
on the fixed seeds. The fixed-arm results are recorded at the build commit.

**Agreement:** the measurement, the gates' own plants and the research agree that five of the reds are stale seams
and not regressions. They DISAGREE on cl730, where the gate counts as a violation what the vault ruled as design,
so cl730 goes to a ruling, not a build.
