# R-CL993 — the K03 "regression" of 2026-11-29 is a benchmark run from a worktree, whose copy carried no live stores (F20)

Session A8, worktree wt-A8, 2026-11-30. Routed at bee20dfa. Cluster F20-HEALTH-ESTATE; row CL-993, logged by A1
through the door (0af89396, vault cf591ccd, class K05). **Route only. No build.** The row was released to the
pool on 2026-11-30 (dispatcher batch B-2026-11-30) before a build began, and this note is what the next holder
starts from.

**Four-step: not begun (route only).**

**Simulation leg (planted run):** tests/test_cl993_benchmark_live_stores.py

That test is NOT WRITTEN: it is the planned plant-and-twin file for the build in section 5, named here so the next
holder writes it under this name. No figure, threshold or policy moves. The confirming replay (section 3) is a
benchmark run, not a test.

## 1. Route (R4)

**The claim, with its file and quote.** `artifacts/health_benchmark/history.jsonl`, row of 2026-11-29 (head
9343e67e, commit d2eb8a15): *"regressions": ["K03 seed 1: was CAUGHT, now MISSED — adaptive_apex/research/
fold_agreement.py with a passing test and no caller anywhere"]*. `tests/` `test_the_recorded_history_holds_no_regression`
reads that row and is red.

1. **Our own cached data.** The same history file. Every K03 row on record (measured, this tree):
   - 2026-10-02, at f993ac3, 9226ec2, 65bdba2 and 4ac572b: MISSED, or INDISCRIMINATE (the detector did not exist yet).
   - 2026-10-02, at aa9131e: NOTICED or SHADOW first; then **CAUGHT on seed 1**, by
     `CAPABILITY/50/HC.reach AMBER: 1 built and not reached since the record of 2026-10-02:
     adaptive_apex/research/fold_agreement.py (module, in no closure)`.
   - 2026-10-03, at a355fd5 and 382b157: CAUGHT (seed 20261003, by HC.reach).
   - 2026-10-04, at ece0ecc: **K03 not planted.** Those two runs planted K17 and K18 only.
   - 2026-11-29, at 9343e67e: MISSED on seed 1 and on fresh seed 20261129. **Evidence empty**: no receipt
     named the module at all, not even a shadow one.

   *Correction to the row's text.* The row says the 2026-10-04 row (ece0ecc) caught K03 on seed 1. It did not plant
   K03. The last catch on seed 1 is 2026-10-02 at aa9131e.

2. **The failing thing's own docstring.** `adaptive_apex/health/reach.py` lines 26-31: *"the lists are RECORDED the
   first night, and what the nightly raises is a module or a function that has JOINED them since"*, and line 43:
   *"The first night raises nothing: it records."* The record is `data/health/reach_state.json`, which is a live
   store (`reach_receipt`, `state = _load(state_path)`; `first = state is None` → `SKIPPED "recorded tonight,
   nothing to compare with yet"`). A SKIPPED first-night receipt names no module, so `judge` finds no alarm naming
   the plant: MISSED.

   `scripts/run_health_benchmark.py` lines 19-22: *"It reads the live estate and writes only a temporary directory"*.

3. **Provenance and its scope.** The 2026-11-29 row was measured *"by A1 in worktree wt-A1 at 9343e67e"*, as the
   register row and the commit say. The runner copies **its own tree**: line 46 has
   `REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))`, and line 136 has
   `bm.make_estate_copy(REPO, base)`. `make_estate_copy` takes `data/` whole from that root (`COPY_DIRS`,
   `adaptive_apex/health/benchmark.py`). Under ARCH-06 §28.F a worktree carries no link onto the live stores
   (CLAUDE.md S16-S17), so **the copy held only wt-A1's git-tracked residue of `data/`**. Measured 2026-11-30:

   | tree | `data/health` entries | `data/loop_state` entries | `data/health/reach_state.json` |
   |---|---|---|---|
   | live (`Adaptive_Apex_OneClick_Prod`) | 104 | 46 | present (12,557 bytes, 2026-11-30 02:35) |
   | wt-A1 | 6 | 10 | absent |
   | wt-A8 | — | — | absent |

   The run was valid for its own copy and is not a measurement of the estate. **R4 clause (c): the absence of the
   store explains the absence of a catch; it says nothing about whether HC.reach still catches.**

4. **Who consumes the value.** `bm.regressions(previous, fixed_rows)` in the runner, which wrote the false REGRESSION
   line into the row, and the test named above. The dispatcher and the close route read the test.

5. **The store that records what happened.** The same row explains its other anomalies the same way:
   - 13 of 18 classes are NOT PLANTED (*"no candidate target in this copy"*). Their planters need live stores
     the copy did not carry. On 2026-10-03 the same classes planted 2 of 2.
   - The unplanted control took 481.4 s. Every earlier control took 55.7 to 103.5 s.
   - K18 MISSED is not new: it was MISSED on 2026-10-04 at ece0ecc too.

6. **The ledger.** Not reached; the routing answered at step 5.

**Two owners disagree (R4 (a)), and that is the finding.** The runner's docstring says it reads the live estate. Its
code reads whatever tree it is run from. ARCH-06 §28.F names one resolver for "where is the live tree", and the
runner does not ask it: `adaptive_apex/governance/live_root.py` `live_root`, which answers the main tree from a
linked worktree.

**No peer change is implicated.** HC.reach (`reach.py`) and `plant_k03` are not the cause. The cause is the run's
environment, together with a runner that predates §28.F worktrees (ruled 2026-10-28) and was never brought onto them.

## 2. Gap (R3), stated before any build

**What is missing.** The benchmark runner has no notion of where the live stores are. It never refuses, or flags,
a copy that holds none of them. **What the system does today in its absence.** A run from any session worktree
(the normal place a session works since §28.F) copies a store-less tree. The nightly in that copy runs its first night
on every stateful check. The benchmark records MISSED and NOT PLANTED as if they were measurements, and writes a false
REGRESSION into an append-only record that a test reads.

Mechanisms already in the estate that the build should reuse, not duplicate (S3):
- `adaptive_apex/governance/live_root.py` `live_root(root)`, the §28.F resolver.
- `adaptive_apex/governance/gate_copy.py` (F119 / CL-605). It already runs a gate in an estate copy *"FROM A
  SESSION'S OWN TREE"*, with the session's code and the live stores. Read it before choosing the shape.

## 3. Confirmation (owed; started, not finished by A8)

A replay of K03 seed 1 that copies the LIVE tree (`--no-record`, so read-only on live) was started by A8 at bee20dfa.
It ran the wt-A8 runner with `REPO` set to the live tree, `--classes K03 --seeds 1 --no-fresh`. **Its result is not in
this note.** The next holder re-runs it before building. The prediction, stated before the result: K03 seed 1 graded
CAUGHT by HC.reach, naming `adaptive_apex/research/fold_agreement.py`. If it is MISSED from the live tree as well,
this routing is wrong and the detector is the suspect.

## 4. Classification

None of the delegation interval's stop classes applies (money, orders, universe, compliance, §51/§46.3, an
append-only rewrite, an external send, or a new number in a decision path). The false row in `history.jsonl` is
append-only: it is corrected by a later row and a dated note, never by editing it.

## 5. The build this route points to (for the next holder; not adopted)

1. The runner copies **stores from `live_root(REPO)`** and code from `REPO`, so a session tests its own code against
   the live stores. Or it reuses `gate_copy`'s export-plus-copy if that fits.
2. Each history row records the tree its stores came from, and whether that tree is the live one.
3. A run whose store root is not the live tree is refused, unless `--no-record` is given. `bm.regressions` also skips
   any earlier row that was not taken on the live stores.
4. After the build: a valid re-run row from the live stores, and a dated correction naming d2eb8a15's REGRESSION as
   a worktree artefact.

Plant and twin for the build: a fixture tree with a linked-worktree `.git` file and no `data/health`. The runner must
refuse to record (plant RED on HEAD). The same fixture with stores resolved through `live_root` must record (twin GREEN).

Pre-mortem, one line: the fix fails in a month if a release (`RELEASE.json`, a `data/` junction) or the close's
clean-worktree layout reads as "not live" and every scheduled benchmark refuses. Test both roots.

**Agreement:** code (the runner reads its own tree), record (the row says wt-A1; the store counts) and docstring
(reach's first night names nothing) agree on the cause. The only disagreement is the runner's docstring against
its code, which is the finding.

---

## 6. Build record (session A8, 2026-11-30, at base 0f29ed8f; the dispatcher's hand, batch B-2026-11-30)

*Dated note, 2026-11-30, A8:* sections 1-5 were written as a route-only note. The row came back to A8 the same
day and is built here. The line "**Four-step: not begun (route only).**" above stands: the build moves no figure,
threshold or policy, so no four-step ask is owed (section 4).

## 7. Differential

Three candidate gaps, and what separates them:

- **G1, the run's environment (adopted).** The copy held no live store, so HC.reach ran a first night.
  Evidence for it: wt-A1 had 6 `data/health` entries against the live tree's 104, and no `reach_state.json`
  (section 1, step 3). 13 of 18 classes were NOT PLANTED for want of a store, where 2 of 2 planted on
  2026-10-03. The control took 481.4 s against 55.7-103.5 s. The miss's evidence was empty: no receipt named
  the module at all, which is what a SKIPPED first night produces.
- **G2, HC.reach regressed.** `adaptive_apex/health/reach.py` changed once after the last catch: 92ecfb4d,
  2026-10-07 (F30 / CL-129, the census read verified through `ReachView`). That is a real change on the path
  that caught K03. What separates it from G1: a K03 run on the LIVE stores (section 8). G1 predicts CAUGHT,
  G2 predicts MISSED. G2 also predicts a SHADOW or a non-alarm receipt naming the module; the 11-29 row had no
  receipt naming it at all.
- **G3, the planter or its target moved.** The target text is identical on 10-02 and 11-29
  ("adaptive_apex/research/fold_agreement.py with a passing test and no caller anywhere"), and `plant_k03`
  has no commit since 10-02 (`git log -L` over its lines, measured on this tree). G3 is ruled out by the record.

## 8. Own measurement: the confirmation on the live stores

*Dated result, 2026-12-01 03:44Z (session A8).* **The prediction FAILED: K03 seed 1 is MISSED on the live stores
too.** The run was `py -3.14 scripts/run_health_benchmark.py --classes K03 --seeds 1 --no-fresh` from wt-A8 at
72805209, with code from wt-A8 and stores from the live tree ("live stores: True"). The control took 6590.9 s and
produced 1306 receipts. Noise was 1 receipt. Evidence was empty, and the run recorded the REGRESSION again
(`artifacts/health_benchmark/history.jsonl`, the row with `"head": "72805209"`). By section 3's own rule, **this
routing was wrong about the K03 miss**, and the detector is the suspect.

**The detector, routed on the stores (measured on this tree and the live one).**
- I planted K03 seed 1 into the kept live-stores control copy and called `reach.survey` and
  `reach.reach_receipt(read_only=True)` directly (`scratchpad k03_probe.py`). `fold_agreement.py` IS in the
  survey's unreached list. It is NOT in the record's (`reach_state.json`, recorded_on 2026-10-02, 105 modules
  unreached). So it is a new module, and the receipt reads **AMBER, "208 built and not reached since the record
  of 2026-10-02"**.
- `reach_receipt` names only the first 6 of those (`named[:6]` + "(+N more)"). Sorted, `adaptive_apex/research/
  fold_agreement.py` comes after compliance, data_vendors, execution and governance. **The plant is inside the
  alarm, but no receipt text names it**, so `bm.judge` finds no alarm naming the plant: MISSED.
- **The live estate's own record of what the detector did** (`data/health/harness_ledger.jsonl`, `HC.reach`):
  AMBER every night since 2026-10-04. The count was 6 on 10-04, then 79 (10-09), 111 (10-14), 128 (10-24),
  135 (11-03), 144 (11-08), 181 (11-17) and 205 (11-22 to 11-27). The record "shrinks as things are wired; it
  never grows by itself" (reach.py), so every module built since 2026-10-02 and not reached is re-alarmed
  nightly. The comment at the nightly's call site says *"The backlog is recorded, not re-alarmed"*
  (`scripts/run_health_checker.py`, step 6j). **R4 (a): two owners disagree.** The intent is that only what joins
  is raised. The code raises everything that has joined since one fixed night, 59 nights ago.
- The benchmark caught K03 on 2026-10-02 and 10-03 because the list was then empty, or nearly so. It has been
  unable to since about 10-04. Nobody ran it until 11-29.

**Correction of sections 1-3 and 7 (R4 step skipped, named for the LEARN step):** step 5, *the store that records
what actually happened*, was answered from the benchmark's history and the copy's store counts. **The live store
of what the detector itself said, `harness_ledger.jsonl`, was not read.** Reading it would have shown a
saturated AMBER at once. The worktree finding stands on its own evidence: 13 of 18 classes NOT PLANTED, a first
night on every stateful check, 481 s against 6590.9 s. It is a REAL second defect, and 72805209 fixes it. **It is
not the cause of the K03 miss.** G1 is retained as a separate defect. G2 is confirmed in a form not listed: not
the 10-07 change, but **G4, a saturated alarm**. The record never re-bases, and the receipt truncates at 6, so a
new instance is undistinguishable from 205 standing ones.

**What CL-993 now owes (not built here; R3: a build that does not move the verdict is the finding).** HC.reach
must name what joined SINCE THE LAST NIGHT apart from the standing backlog. The likely shape is a per-night diff
against the previous report (`REPORT_BASENAME`), keeping the 10-02 record as the backlog count, with the new
names listed first and never truncated away. It also needs a route for the 205-module backlog itself: wire, retire,
or acknowledge each one. Some of the 205 may be false. `entries()` lists 16 `scripts/` files and no `tools/`, and
some of the named modules (`governance/append_census.py`, `governance/claude_md_mapping.py`) are, by their
names, tools-side. That shape is a policy for an alarm, so it goes through the four steps before any code.

**Measured limit, carried:** one nightly in a live-stores copy took 6590.9 s and 8830.4 s on 2026-11-30,
against 55.7-103.5 s in October. A full benchmark run (about 40 nightlies, 3 at a time) is now about a day
or more.

**Agreement (revised):** code (`named[:6]`, a record that never re-bases), the live detector record
(`harness_ledger.jsonl`, AMBER at 205) and the planted probe (in the list, not in the text) agree on the K03
cause. The only disagreement is the call-site comment against `reach_receipt`'s code, which is the finding.

## 9. Research, graded

| Grade | Source | What it says here | How it was read |
|---|---|---|---|
| B | git-worktree(1), section DETAILS (the git project's own manual; it sells nothing, but it is a specification, not a peer-reviewed study) | A linked worktree's `.git` is a file naming its git dir. That dir's `commondir` leads to the main tree's `.git`. Per-worktree files are separate, and the working tree's untracked files are not shared. So a worktree's `data/` holds only what git tracks there | Read in full earlier for `live_root.main_tree_of` (F119 / CL-428). Not re-read today |
| A | Luo, Hariri, Eloussi & Marinov, "An Empirical Analysis of Flaky Tests", FSE 2014; replicated in kind by Eck et al., FSE 2019 | A test's verdict that depends on state outside the code under test is one of the main causes of verdicts that move with no code change (their categories include test-order dependency and resource/environment dependency) | Abstract and category table, from memory; **not re-read today**. Used only for the class of defect, no figure taken |
| B | Winters, Manshreck & Wright, *Software Engineering at Google*, O'Reilly 2020, ch. 14 "Larger Testing" (Google practitioners; the book sells Google's practice and the authors' standing) | **Argues the other way.** Prefer hermetic tests. Production data in a test trades reproducibility for fidelity | Chapter read at section level earlier (cited in `gate_copy.py`'s LIMITS); not re-read today |

Decided on: the git specification (the file layout `live_root` reads) and the record itself. The A source gives
the defect its class and nothing more. The B source arguing the other way shapes the limits in section 10.

## 10. Reconciliation

- **Code against vault.** The code (the runner) copied the tree it was run from. The vault and ARCH-06 §28.F
  rule that a worktree carries no live stores and that `live_root` is the ONE resolver of the live tree. The
  runner predates §28.F and was never brought onto it: **an unbuilt intent**. Its own docstring ("It reads the live
  estate") is a **stale document** against its code.
- **Research against both.** The hermeticity argument (Winters et al.) says a benchmark should not read live
  state at all. This estate rules the opposite on purpose: the benchmark measures the checker against the estate
  as it stands (the runner's docstring; `make_estate_copy` copies the stores). The cost the source names
  (reproducibility) is already paid and measured: two unplanted controls per run (`noise_keys`), and every
  plant in one run reads ONE copy. Nothing here overturns that ruling. The build only makes the copy the live one.
- **Why the three disagreed.** The worktree model came after the runner. Nobody re-pointed the runner's store
  root, and its sibling copiers were missed too: `scripts/fix_blast.py` (the drill's own step 18 blast) and
  `scripts/run_aimed_plants.py` (CL-812).

## 11. Pre-mortem

"Assume this fix failed in a month: why?"
1. A release (`RELEASE.json`, `data/` a junction) reads as not live, and every scheduled benchmark refuses.
   Covered: `stores_root` answers a release with its stamp's live tree (`live_root`), and `is_live_tree` maps a
   release to its live tree (`_live_tree_of`).
2. The close's clean worktree or a sealed suite runs the runner and refuses. No close runs the benchmark (it is a
   one-to-two-hour run). The tests use fixtures. Checked: no caller of the runner outside `scripts/`, the yaml and docs.
3. The worktree has edited a TRACKED file under `data/`, and the copy silently takes the live one instead. That is
   stated as a limit: the stores are the live tree's, by design.
4. A run reads live stores mid-write. This was already true of every main-tree run, and it is covered by
   `_seed_tamper_baseline`'s read-before-copy and the two-control noise count.
5. fix_blast's two copies diverge. Both now take `data/` from the same root (a plant covers the before-copy).

## 12. What the build does that the check does not require (R3)

The red check is one test reading the newest row's `regressions`. Turning it green needs only a new row. The build
also:
- puts every copier on the live stores from any worktree, including the drill's own blast;
- refuses to record a store-less run at all (exit 4);
- records the store root and code root on every row;
- keeps a store-less row out of the ratchet. Read whole, the 11-29 MISSED overwrote the 10-02 CAUGHT for the same
  (klass, seed, target), so a REAL later fall of K03 would have passed silently. That masking is the larger
  defect, and no test read it.

**Files.** `adaptive_apex/health/benchmark.py`: `STORE_DIRS`, `LIVE_STORES_UNPROVEN_FROM`, `stores_root`,
`stores_are_live`, `record_refusal`, `on_live_stores` and `ratchet_previous`; `make_estate_copy` gains `stores=`.
`scripts/run_health_benchmark.py`: the refusal, the store root on the row, and the ratchet over live rows.
`scripts/fix_blast.py`: `make_before` takes `stores=`. `scripts/run_aimed_plants.py`: docstring.
`tests/test_cl993_benchmark_live_stores.py`: 11 tests. On base 0f29ed8f, 10 are RED: every plant, plus the twins
that call the new functions, which fail on AttributeError. The behavioural twin is GREEN. On the build, 11 are GREEN.

**Provenance of the one constant.** `LIVE_STORES_UNPROVEN_FROM = "2026-10-28"` was chosen a priori from ARCH-06
§28.F's ruling date (ledger addendum 932), and checked against the record: every row before it planted the
store-reading classes, and the one row after it is the wt-A1 run. It is a cut-off for reading legacy rows. It
is no figure in a decision path.
