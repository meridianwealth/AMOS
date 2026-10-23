# R-CL358 — harnesses that can write what they measure (F22's last four rows)

Session adaptive-apex-oneclick-prod-2f, 2026-10-23; cluster F22-HARNESS-HYGIENE, re-handed from prod-c5
(Hussain: *"let 2f do it then"*, recorded by amos-assistant). Rows: CL-358, CL-365, CL-366, CL-357.
Every figure below carries its basis in the same breath (R1).

## 0. The four rows, and what each turned out to be

| Row | Fault, as logged | What the research found |
|---|---|---|
| CL-358 | the benchmark ran the nightly with `GIT_DIR` = the LIVE `.git`; fb81af0 "base" and a rewritten live `.git/config` | confirmed and reproduced in a sealed world; the route is wider than three launchers — 41 files build scratch repositories and inherit whatever environment they get |
| CL-365 | a release whose changed modules no gate imports reads PASS | confirmed; and the row's own example is partly the OLD CLOSURE's artefact: 60 gates RUN `contracts/__init__.py`, and the old closure selected 0 of them |
| CL-366 | selected gates with no result read PASS | confirmed; 48 of 48 replayed lost-result trials read PASS on the old reading |
| CL-357 | an emitter test reads the live estate and went red | the test's premise expired AND the live record exposes a contradiction between CR-007 (signed) and the emitter's gate — two owners, so the second half is logged as its own row, not decided here |

## 1. CL-358 — the git route

**The gap, named (R3).** Nothing stopped a harness EXPORTING the live `GIT_DIR` to a child, and nothing
stopped a scratch-repository builder INHERITING one. The only scrub in the estate was F100's private
`vault_path._GIT_ENV_SCRUB`, local to the vault copy. What the system did in the gap's absence: a scratch
`git init` / `git config user t` / `git commit -m base` inside an estate copy landed on the live branch.

### 1.1 Sources, graded

| Grade | Source | What it says (quoted) | Used for |
|---|---|---|---|
| A | git manual, `git(1)` — the tool's normative specification; every clause used here was reproduced on this machine (§1.3) | `GIT_DIR` *"turns off the repository discovery"*; `GIT_CEILING_DIRECTORIES` *"will not exclude ... a GIT_DIR set on the command line or in the environment"* | why an inherited GIT_DIR overrides `-C` and `cwd`, and why a ceiling alone cannot help |
| A | git manual, `git-clone(1)` | `--local`: objects *"hardlinked to save space when possible"*; `--shared`: *"a possibly dangerous operation ... the cloned repository will become corrupt"*; `--bare`: *"branch heads at the remote are copied directly to corresponding local branch heads"* | the private clone: hardlinks, never alternates; bare so every branch keeps its name |
| A | git manual, `git-rev-parse(1)` `--local-env-vars` | *"List the GIT_* environment variables that are local to the repository"* | the scrub must cover at least this list (pinned in `tests/test_git_env.py`) |
| B | git's own test harness, `t/test-lib.sh` (the practitioner's own harness; open source, sells nothing) | unsets every `GIT_` variable except a keep-list (`GIT_TRACE`, `GIT_DEBUG`, `GIT_TEST`, ...); sets `GIT_CEILING_DIRECTORIES="$TRASH_DIRECTORY/.."` | the scrub rule (stricter than `--local-env-vars`) and the scratch ceiling |
| B | *Software Engineering at Google*, ch. 14 (practitioner book; the publisher sells the book) | hermetic tests vs fidelity: a test environment that shares state with production is fast and faithful and can corrupt it | the trade-off the private clone resolves |

**The source that argues the other way.** The benchmark's own docstring chose the live `GIT_DIR`
deliberately, *"so the sections that need a history are not dark in the copy"*, and SWE-at-Google ch. 14
makes the general case: isolating a test from real state costs fidelity. A plain scrub would have made
every git-reading question in the copy dark. That argument is right about the cost and wrong about the
remedy: a repository OF ITS OWN gives the copy the same history without the live repository.

### 1.2 Reconciliation — code, vault, research

- **Code** showed what runs: three launchers export the live `GIT_DIR`; `scripts/mc_f21_commit_route.py`'s
  `World` pops only `GIT_INDEX_FILE` and runs `init` / `config user.name t` / `config core.autocrlf false` /
  `commit -m base` — the exact identity and settings fb81af0 and the poisoned config carried (prod-c5's read,
  reproduced here).
- **Vault** showed what was intended: fault row CL-358 and CL-156's class (*"a measurement harness must not
  be able to write what it measures"*); amos-assistant's definition of done (one helper everywhere, a census,
  a watcher, sealed plants and twins, the three runners working again).
- **Research** showed what works: git's own harness scrubs all `GIT_*` and ceilings discovery.
- **Why they disagreed**: the launchers' choice rested on an assumption the code never checked — that the
  nightly only READS git. `live_stores.is_live_tree`'s docstring (2026-10-12) had already found one writer
  in exactly this route and fixed only that writer.

### 1.3 Measured on this tree (2026-10-23)

- a `--bare --local` clone of the live repo takes 0.73 / 0.74 / 0.85 s (three runs) and copies no object
  bytes: `fsutil hardlink list` shows the pack is ONE file with two names; the live `.git` is 660 MB.
- the census (`git_env.census`) at the pre-fold commit 90f30fb: **102 findings in 42 files** — 96 git calls in
  scratch-repo builders with an environment not from the helper, 6 `GIT_DIR` / `GIT_WORK_TREE` setters.
  After the fold: **0**.
- the copy's history through its own clone: HEAD, every branch, the commit count and the porcelain status all
  equal the source's (gate G4, every run).

### 1.4 The design

1. `adaptive_apex/governance/git_env.py` — `scrubbed` (git's harness rule), `scratch_env` (plus the
   ceiling), `pointed` (the ONE way to set `GIT_DIR`, refusing the live git dir), `private_clone` (a copy's
   own repository at `<copy>/.git`: bare `--local`, made non-bare, `origin` removed, index read from HEAD,
   marked), and `census`.
2. The three launchers give each copy a private clone and the child NO `GIT_DIR`. Discovery finds the
   copy's own repository, so a scrub further down cannot make the copy dark, and every git write lands in
   the copy.
3. `live_stores.is_live_tree` reads the clone's mark as "not live", so the copy's nightly keeps every
   "never in an estate copy" branch it had (no evidence snapshot, no breadth record, no assignment reopen).
4. Every one of the 41 scratch-repo builders and the vault copy take their environment from the helper;
   the hand-off verifier's pytest run and the release gate's runner do too.
5. `conftest.py` scrubs the pytest process at import, so no test or child can inherit a repository.
6. `adaptive_apex/governance/repo_watch.py` fingerprints the live repository around the suite, the
   benchmark, fix_blast and the release gates (REPORT mode).

**What it does that the check does not require (R3).** The fault row asks only that the benchmark stop
writing the live repo. The build also closes the route for an inherited `GIT_DIR` from OUTSIDE the estate
(a shell, a hook), fixes the inner writer itself, keeps the copy's history (fidelity), refuses a future
launcher that points at the live git dir, and DETECTS any route nobody has named yet.

### 1.5 Break test and simulation — `scripts/mc_cl358_git_isolation.py`

Sealed: a FAKE live repository in a temporary directory; the real repository is only read. Eight
invariants fixed before the first run; seeds 20261023 and 7, plus fresh 4242.

| Invariant | Plant (must alarm) | Twin (must stay quiet) | Result |
|---|---|---|---|
| G1/G2 LAUNCH | old launcher env + the World builder: the fake live repo reads SUSPECT with COMMIT_UNROUTED, CONFIG_CHANGED, WORKTREE_SET (fb81af0, reproduced) | private clone + scrubbed env: CLEAN, and "base" is in the builder's own scratch | as required |
| G3 INHERIT | a parent already carrying `GIT_DIR`: the unconverted builder rewrites the live config | the builder on `scratch_env`: CLEAN | as required |
| G4 FIDELITY | — | HEAD, branches, count, status equal; no origin; `is_live_tree` False on the copy, True on the source | as required |
| G5 POINTED | `pointed` on the live git dir refuses | on a scratch git dir it passes | as required |
| G6 WATCH | unrouted commit, `core.worktree`, rewound ref, deleted ref: SUSPECT by name | routed commit, evidence snapshot, notes move, store write: CLEAN | 8 of 8 acts, every seed |
| G7 CENSUS | an unscrubbed builder and a setter are found | their twins and the working tree: 0 | pre-fold 102, working tree 0 |
| G8 SCRUB | — | every `GIT_*` gone but the keep-list | as required |

**Found by running (first run, recorded):** G1 read RED because the plant's scratch directory sat OUTSIDE the
copy, where an inherited work tree refuses `git add` — the incident's scratch sat inside the copy (the
harness's working directory). The arm was corrected to match the incident, and the plant then reproduced all
three findings. The oracle was not loosened.

### 1.6 The runners, working again (measured)

- `tests/test_health_nightly_smoke.py`, deselected from every suite since 2026-10-22, ran the REAL nightly
  in an estate copy carrying its own clone: **1 passed in 507 s** (2026-10-23, 11:01-11:10). Across the run
  the live `.git/config` hash was unchanged (4ae3453c...), `core.worktree` stayed unset, and the live HEAD
  moved once — amos-assistant's routed addendum 858, landed mid-run — which the suite's watcher recorded
  as COMMIT_ROUTED, EXPECTED: the watcher's discrimination, on real data rather than a planted world.
- `scripts/run_health_benchmark.py`, the incident's own route, held since fb81af0, ran with `--classes K01
  --seeds 1 --no-fresh --no-record` (2026-10-23, 4,060 s: control A 1,361 s and 649 receipts, then K01 and its
  twin): exit 0, K01 CAUGHT (1 of 1 planted). Across the run the live `.git/config` hash was unchanged
  (4ae3453c...), `core.worktree` and `user.name` stayed unset in the live config, and the eight commits the
  live branch gained in the window were all `Commit-Route: safe_commit` commits by other sessions and this
  one; the benchmark's own watcher row reads CLEAN with eight COMMIT_ROUTED, EXPECTED findings and nothing
  SUSPECT. Before the fold the same command committed "base" onto the live branch and set `core.worktree`.
  `scripts/fix_blast.py` takes the same clone and scrub but was NOT run end to end: its blast is a full
  nightly per plant (hours); its code path is the benchmark's, and the census and G-arms cover it.

### 1.7 Limits, stated

- The census reads git argv written as a list literal starting `"git"`; an argv built elsewhere and passed by
  name is not seen.
- The watcher names WHAT changed, not WHICH process: a peer's plain `git commit` during a suite reads SUSPECT
  too, correctly, and `HC.governance.commit_route` names the same commit nightly.
- REPORT mode only. Promoting the watcher to a refusal is its own act once the record shows what a quiet run
  looks like (R-CL358-1 below).
- A process started outside the estate that SETS (not inherits) `GIT_DIR` itself is the census's business
  only inside this tree.

## 2. CL-365 and CL-366 — the release gate's reading

**The gap, named (R3).** `reading()` counted failures, never completions, and a change nothing checked read
PASS. Four mechanisms, not one: (1) no completeness check, (2) no vacuity check, (3) the `ungated` list
silently dropped every `__init__.py`, (4) the import closure omitted the package `__init__.py` files Python
runs, so a changed `__init__` selected no gate even when 60 gates run it.

### 2.1 Sources, graded

| Grade | Source | What it says | Used for |
|---|---|---|---|
| A | Rothermel and Harrold, *A safe, efficient regression test selection technique*, ACM TOSEM 1997 (peer-reviewed; the safe-RTS definition, replicated across the RTS literature) | a safe technique selects every test that may reveal a fault in the change; selecting none is SAFE when no test reaches it | the argument the OTHER way (below) |
| A | Gligoric et al., *Practical regression test selection with dynamic file dependencies*, ISSTA 2015 | file-dependency selection is safe only over every dependency | the transitive closure, and why package `__init__` files belong in it |
| A | Ivankovic, Petrovic, Just, Fraser, *Code coverage at Google*, ESEC/FSE 2019 (peer-reviewed; one company, not independently replicated) | *"Google does not enforce any code coverage thresholds across the entire codebase"*; changelist coverage is surfaced at review | partial coverage is NAMED, never a block |
| B | Test Anything Protocol v14 specification (community standard; sells nothing) | *"A Harness must treat a TAP stream lacking a plan as a failed test"*; fewer test points than planned *"is not a successful test run"* | INCOMPLETE: the selection is the plan |

**The source that argues the other way, and the reconciliation.** Safe-RTS literature holds that an empty
selection is CORRECT: no existing test can reveal a fault in code no test reaches. That is true for the
question RTS answers (which tests to rerun) and is exactly why an empty selection says NOTHING about the
change for the question a release gate answers (may this be adopted). The reconciled reading: the selection
stays as it is (safe); the VERDICT on an empty or all-unsignalling selection is UNGATED, never PASS — which is
also R-SP-5's criterion 3 as ruled in addendum 853: *"an empty selection reads UNGATED, missing results
INCOMPLETE"*.

### 2.2 The design

`reading()` reads FAIL, INCOMPLETE (a selected gate without a known verdict, named), NONE (nothing changed
that a gate is owed for), UNGATED (code changed and no gate ran GREEN), else PASS — with `ungated`,
`coverage`, `missing` and `unplanned` beside it. Changed code also counts non-gate `scripts/*.py` (the loop
and tool code a release runs); a gate that imports one by its top-level name reaches it. `tools/release.py`
carries UNGATED and INCOMPLETE up, so a plain `adopt` refuses them and `--interim` names the act, as it
already does for UNRUN.

### 2.3 Measured and simulated — `scripts/mc_cl365_366_release_reading.py`

The pre-fold module is loaded from git beside the built one; the branch's real first-parent history is cut
as a release at the last commit of each day; every selected gate is given the best result its signal
allows. Run over 30 days (28 windows), seeds 20261023, 7 and fresh 31337:

- **H1 (the rows):** the old reading gives PASS on all three cases; the new reads INCOMPLETE for the
  `contracts/__init__.py` change (60 gates selected — the old closure selected 0), INCOMPLETE for the
  kill_switch change (13 of 13 missing), UNGATED for a change to `adaptive_apex/alerts/telegram.py`, a
  module no gate reaches. **Found by running:** the first run read H1 RED because its oracle copied the
  row's premise that no gate reaches `contracts/__init__.py`; the amendment is stated in the gate's
  docstring, and the premise is recorded here as the old closure's artefact.
- **H2:** no window reads PASS with no selected gate GREEN.
- **H3:** the new reading creates no PASS the old did not give (it only ever withholds one).
- **H4:** 48 of 48 lost-result trials read PASS on the old reading and INCOMPLETE, naming exactly the
  removed gate, on the new.
- **H5, the burden (recorded, never thresholded):** of 28 daily windows, the old reading gave 28 PASS; the
  new gives 24 PASS, 3 NONE (ledger-only days) and 1 UNGATED. Four old passes were vacuous. Counting
  `scripts/` raises the ungated names listed from 143 to 292 across the 28 windows, and blocks nothing by
  itself.

Measured on this tree: 201 of 674 `adaptive_apex` modules are reached by no simulation gate (2026-10-23).

## 3. CL-357 — the emitter test

**R4's routing, run in order:**
1. our cached data: `data/receipts/chain.jsonl` verifies VALID end to end (`receipts.verify`); it holds 11
   fill, 2 run, 2 lesson and 1 drill rows.
2. the failing test's docstring: *"no receipt store exists (MX-07 / CR-018), so a non-empty learned ledger
   would be fabricated"* — the premise is false since addendum 283.
3. provenance and scope: CR-007 (signed) — *"A learning event is emitted ONLY when all five are true: a named
   component changed a parameter or a label; the evidence is citable (window, n, source); a downstream effect
   is nameable; a receipt exists; and the change is reproducible from the ledger"*; CR-018 — *"Until rcp
   exists, emit nothing — an empty learning ledger is honest"*.
4. the consumer: the charter page's learning ring, which *"animates only while a lesson is <= 3 days old, so
   motion cannot imply learning that did not happen"*.
5. the store that records what happened: both live learned rows are `LESSON-T1|S-BG-12567|2026-10-21` and
   `-22`, a decay monitor's *"none crossed, score fell"*, whose own required response reads *"Not a
   retirement on this reading"* — no parameter or label changed.
6. the ledger: addendum 283 wired lessons through the gate as an engineering reading and predicted *"0
   qualify (no REAL lesson names a response_route)"*; that prediction expired when REAL lessons began naming
   routes.

**The finding (clause a): a contradiction between two owners.** `learned_gate` checks five KEYS
(who/what/ev/eff/rcp); CR-007 requires five CONDITIONS, and the gate enforces neither "a component changed a
parameter or a label" nor "reproducible from the ledger". Two existing pins encode the gate's reading
(`tests/test_receipts_chain.py::test_invariant_4...` and `tests/test_l_emitter.py::test_cr007_gate...`).
Changing the emitter here would change those checks in the same act (R3 forbids it) and would decide between
a signed contract and another track's build — Hussain's. So:

- **CL-357 (this fold):** the test now plants its own root — no chain omits the key, a chain with no
  qualifying receipt emits `[]` — and its stale premise is struck in place. It no longer reads a store it
  does not plant.
- **The contradiction:** logged through the fault door as its own row, Needs a ruling: YES, with the
  recommendation below (R-CL357-A).

## 4. Rulings and provisionals

- **R-CL358-1 (self-resolved, provisional):** the watcher runs in REPORT mode only; promotion to a refusal
  waits for the record. Break test: G6 (8 acts x 3 seeds) and `tests/test_repo_watch.py` (12 cases).
- **R-CL365-1 (self-resolved, provisional):** UNGATED and INCOMPLETE are carried up to the release gate,
  so a plain `adopt` refuses them and `--interim` names the act. Basis: ruling 1's own words (*"each changed
  module's simulation gate passing"*) and R-SP-5 criterion 3. Break test: H1-H5; burden 1 UNGATED of 28 days.
- **R-CL365-2 (self-resolved, provisional):** changed non-gate `scripts/*.py` count as changed code and
  are listed UNGATED unless a gate reaches them; package `__init__.py` files are in the closure. Break test:
  `tests/test_release_gates.py` (11 new cases); H3 shows no new pass is created.
- **R-CL357-1 (self-resolved, provisional):** the CL-357 test's repair keeps its meaning (empty until a
  qualifying receipt) on a planted root, and does not decide what qualifies.
- **R-CL357-A (Hussain's, raised):** recommendation — the gate enforces CR-007's text: a learned entry names
  the component, the parameter or label, its old and new values, and the ledger row that reproduces it; a
  lesson that records an observation and changes nothing is not emitted, and the ledger reads `[]` until a
  receipted change exists (CR-018's *"an empty learning ledger is honest"*). Untested beyond the R4 read
  above: its break test is owed with the build it would authorise. *(Logged through the door 2026-10-23 as
  CL-381, cluster F110-LEARNED-GATE-CR007, vault 3a2951d, code 243610d.)*

### 4a. R-CL357-A / CL-381, break-tested (2026-10-23, on the live estate, before presentation)

- **B1, replay of the live chain.** The receipt chain holds 16 rows (11 fill, 2 run, 2 lesson, 1 drill)
  and verifies VALID. The current gate publishes 2 of 2 lessons. Under (a) it publishes 0 of 2: both are
  a decay monitor's "none crossed, score fell", whose own required response says no retirement, so no
  parameter or label changed.
- **B2, the counter-case: is (a) a dead door?** No, and this is the finding the break test adds.
  `adaptive_apex/reporting/failure_learning.py` `lines`, read on the same day from each mechanism's own
  record, reads `learned` with a measured effect for:
  - the judge's family fade, 1 named;
  - the allocator's redirected budget, 23 finds in 18,470 focus looks against 0 in 364,317 shadow looks;
  - the fabric's shadow promotions, 74 challenges with a 78% incumbent win share.

  These ARE parameter and label changes, and NONE reaches the learned ledger under either reading, because
  `_learned` chains lesson receipts only. So (b) publishes observations and misses the changes, while (a)
  publishes nothing until a change is receipted.
- **B3, what (a) costs the moment it lands.** The learning ring goes from 2 rows to 0 at once. CR-018
  calls that state honest ("an empty learning ledger is honest; unreceipted entries are not"); the page
  shows a still ring where it showed motion.
- **The proposal as amended by the break test:** (a), CR-007's text, AND, as its build, the change
  events `failure_learning` already reads as learned are offered to the gate as receipted CHANGE rows,
  each naming:
  - the component;
  - the parameter or label;
  - the old and new values;
  - the ledger row that reproduces it.

  The ledger then fills with real learning instead of observations, and stays [] only for mechanisms that
  have not changed anything.
- **Known gap:** which of the three producers records the old value today is not measured here; the
  build owes that per producer, and a producer that cannot name its old value cannot qualify.
- **Separate issue, not this ruling:** `failure_learning` calls a lesson closed by its resolution rule
  "learned" (633 closed). That is a third reading of the same word, and the build should name it rather
  than reconcile it silently.

**Agreement:** the three legs agree on CL-358's mechanism — the git manual says an inherited `GIT_DIR`
overrides discovery, the census measured 102 sites exposed to it on our tree, and the sealed simulation
reproduced fb81af0 under the old route and nothing under the new. On CL-365 / CL-366 the legs agree on the
fix and DISAGREE on one premise: the fault row (and the gate's first oracle) said no gate reaches
`contracts/__init__.py`; the replay measured 60, which the corrected closure explains, so the measurement
governs. On CL-357 the legs agree that the test's premise expired and disagree with each other about what
qualifies as learning, which is why that half is Hussain's.
