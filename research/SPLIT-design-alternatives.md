# The code/data split: design alternatives for the release model

Date: 2026-10-22. Read-only research. Nothing in the repo was changed; no suite, benchmark, release build or daemon was run.
Basis tags (R1): **[E:file]** derived from the estate's records, file named; **[W:n]** borrowed practice, source n in section 9; **[A]** chosen a priori, reasoning given. Estate reasoning and borrowed practice are kept in separate rows or paragraphs.

## 1. Where Hussain's suspicion is right

The current split separates **code** and leaves **state** shared. Evidence:

- A release's `data/` and `artifacts/` are junctions onto the working copy's, by design (R-CL244-2) [E: adaptive_apex/governance/release.py `JUNCTIONS = ("data", "artifacts")`; research/R-CL244-release-model.md §9]. So the loops, the suite run "inside the release", the sessions' tests, the nightly checker and every `scripts/mc_*.py` gate address one set of mutable stores.
- Tests have no data isolation layer: no `tests/conftest.py` exists, and 119 files under `adaptive_apex/` and `scripts/` build `data/` paths from a root literal [E: Glob/grep on the tree, 2026-10-22]. The estate's own record: "143 gates still rewrite their record in place" inside a candidate, which is why gates now run on a hermetic copy [E: ledger addendum 835].
- Rollback is "state changes only: current and previous swap" [E: release.py docstring]. It cannot undo what a bad release wrote. CL-167 snapshots exist for the dedup/evidence classes only, weekly [E: CLAUDE.md, 2026-10-12 pointer].
- The gate measures the environment more than the code. 29 of the first release's 38 suite failures "fail ONLY in a release" because an export has no `.git` [E: R-CL244 §8]. On 2026-10-20 the candidate 0f2d6e1 read FAIL on 9 suite failures "all environmental" and 40 RED + 8 TIMEOUT simulation gates, of which "about ten need git history", three need the vendor key, 18 read RED in their own words [E: ledger 835 dated note]. Ruling 1 "read literally ... cannot pass on a real release here" [E: same].
- Consequence: lag. The current release is r20261017-556c49d, adopted 2026-10-19 [E: data/governance/releases.json]; `git rev-list --count 556c49d..HEAD` = 151 [E: measured now]. Three later releases (3ced892, 0f2d6e1, 2cda514 folders) exist; none adopted [E: ls releases; releases.json history has one adopt].
- Identity gap: the nightly checker runs from the working copy [task statement], so a nightly receipt cannot name the code that produced it, while loop rows carry the release id [E: R-CL244 §10, addendum 788].
- The harness itself is a shared-state hazard: `scripts/run_health_benchmark.py::_env` sets `GIT_DIR` to the LIVE `.git` with `GIT_WORK_TREE` = scratch copy; a git write in the copy committed the copy's tree to the live branch (fb81af0, repaired as dd25f05) [E: script lines 69-70; ledger 846, CL-358].

Where the suspicion is **not** quite right: the split's code half works. The export is byte-proven against its commit (`tree_check`), the stamp is on rows, stand-down prevents two managers [E: R-CL244 §8, six of six plants RED]. The defect is not "the split"; it is that **promotion is tied to one monolithic, environmentally-failing gate, and state is not part of the release's contract**.

## 2. Criteria (derived before comparing)

| # | Criterion | Why (basis) |
|---|---|---|
| C1 | A decision path is reproducible from a commit plus a named data checkpoint | ARCH-06 §39 "reproducible from a clean release manifest" [E: R-CL244 §5]; a stamp that names code but not state reproduces half |
| C2 | A bad release cannot corrupt data the next release (or rollback) reads | rollback is code-only [E: release.py]; Dumitraș & Narasimhan: failures come from upgrade procedure [E: R-CL244 §5, carried] |
| C3 | Development, tests and gates cannot write live stores | 143 in-place gate writers; CL-358; CL-167 [E above] |
| C4 | Promotion often enough that lag stays small (target: days, tens of commits) | 151 commits measured; Rossi et al./Accelerate (small batches localise failure) [W:7, carried E: R-CL244 §5]; Gray: maintenance caused a third of outages argues for FEWER restarts, so the unit must be cheap and per-loop, not frequent big-bang [E: R-CL244 §5] |
| C5 | Money path stays safe: no unreviewed code places orders; kill switch and order lock unaffected | HALT classes, account_lock, kill switch [E: CLAUDE.md] |
| C6 | Gate signal is about the candidate's code, not the environment | 29/38, 9 "all environmental" [E: above] |
| C7 | One operator, Windows, no new daemon/infrastructure he must babysit | Task statement; junction chosen because no privilege needed [E: R-CL244 §3.1] |
| C8 | Incremental: each step shippable and reversible, no big-bang | R-CL244 pre-mortem 3 (two managers) shows cutover hazards [E] ; [A] estate has 12 loops, 9 sessions |
| C9 | Cost: modules touched stays tractable | [A] more surface = more shared-tree conflicts (nine sessions committing) |

## 3. Candidate designs

### A. Current design, honestly assessed

Code frozen per release; data/artifacts shared by junction; gate = suite in release vs previous release's failing set + replay + changed-module sim gates; adopt by Hussain.

| Criterion | Reading |
|---|---|
| C1 | Code yes (stamp); data no: the same commit yields different decisions as stores drift, with no checkpoint named |
| C2 | No: a bad release writes the one store set. Mitigations: CL-167 floors catch shrink/rewind only; weekly snapshots |
| C3 | No: tests, gates, sessions share the stores; only gates were moved to hermetic copies (addendum 835) |
| C4 | Failing: 151 behind |
| C5 | Good: probe arm, stand-down, replay |
| C6 | Poor: environmental noise; R-CL244-12 (compare to base) is the fix in flight but doubles gate time (17,909 gate-seconds measured) |
| C7 | Good |

New failure modes already seen: two managers (pre-mortem 3), junction `resolve()` escape (R2), frozen config read stale (§10). Verdict: right code half, missing data half and a gate that cannot pass.

### B. Separate data roots

**Idea.** Live stores live outside the working copy at a path writable only by the release's processes (e.g. `C:\dev\AdaptiveApex\live-data\`, ACL: write for the service account that runs the manager, read-only for sessions' interactive user). The working copy's `data/` becomes either fixtures or a read-only snapshot mount; tests and sessions get a different root. One-way promotion applies to schema (migrations), not to data content.

**Mechanism choice [A].** 694 repo-relative `data/` literals exist [E: R-CL244 §? addendum 717 cited in live_root.py "694 of them"]. Rewriting all to a function is large; instead keep literals and make `data` in each root a junction onto a different target: release `data` -> live-data (as today, but target moved out of the tree); working copy `data` -> a sandbox root (copy of a snapshot, writable, disposable). That reuses the proven junction and `live_root` code.

**Touches.** `adaptive_apex/governance/live_root.py` (state path `releases.json` currently under `data/governance`, would move to live-data), `release.py` (`link_to`), `live_stores.py` (the CL-167 home/guard currently assumes live == working tree `.git`; 619 lines), `store_floor.py`, `deploy_gate.py`, `tools/evidence_snapshot.py`, `scripts/daemon_manager.py` (870 lines), the nightly (`scripts/run_full_assurance.py`), `.gitignore` block. Plus a `tools/sandbox_data.py` (new, small) to refresh the sandbox from the newest snapshot. Rough size: 8-12 files, ~600-900 lines, large test/census impact (record-writer censuses reference `data/` paths).

**Problems it solves.** C3 fully if ACLs enforce it (a test cannot write what it cannot open; borrowed: 12-factor strict separation of config/state from code [W:5], and Fowler's "private database per developer" [W:6]). C2 partly: bad release still corrupts live-data, but sessions can no longer be the corruption source. Not C1/C2 alone.

**New failure modes.** (1) Sessions lose the ability to inspect real state conveniently (stores live elsewhere); many scripts (`tools/data_gaps.py`, `register.py`, health reporting, alerts digest reading live stores) are operator/session reads — they need a read-only path. (2) Sandbox staleness: a test passing on a snapshot of last week may fail on today's data (the opposite of today's silent coupling, but surfaces as "works in sandbox"). (3) ACL setup on Windows is operator-run, fragile; a mis-set ACL fails open. (4) Evidence-snapshot branch and store_floor assume paths under git's common dir [E: store_floor.py docstring].

**Break-test.** Hermetic estate copy, no `.git`, `GIT_DIR`/`GIT_WORK_TREE`/`GIT_*` scrubbed, never pointing at live (see §6 for the standard harness). Plants: P-B1 a test that appends to `data/tester/*.jsonl` from the working copy root must either fail or land in the sandbox with live-data byte-identical (hash before/after); P-B2 a gate record rewrite in `artifacts/`; twin: same act from inside the release must succeed. P-B3 sandbox junction deleted -> tests must fail loudly, not fall back to live.

**Reject if.** More than a small fraction of existing scripts need the live path for ordinary read-only work (measure: count of tools/scripts that read live stores in a week of session history), or ACL enforcement cannot be verified from the sessions' own account.

### C. Staging/canary on a copy of live data; per-loop adoption

**Idea.** A candidate release (any commit) runs a **shadow instance** of selected loops against a copy of live data, with orders disabled, for a bounded period, and its decisions are compared to the current release's. Adoption then is per loop.

**Estate fit.** Much exists: `replay_decisions.py` + `window_restart.diff_replays` already compare signals between releases on cached bars (30 bars, 15 legs) [E: R-CL244 §6]; `release.inventory` already runs each loop for one pass under an audit hook against a hermetic copy [E: §3.2]; the manager is already keyed by release id. What is new is **duration** (hours/days not 180 s), a shadow data root (a rolling copy of live stores, refreshed from snapshot, with a "no order, no external write" mode), and a **comparison** of outputs beyond signals (tester progress rows, judged rows, alerts that would fire).

**Borrowed practice.** Google SRE: canary = "partial and time-limited deployment ... and its evaluation", compare canary and control separately, size to be representative, run one canary at a time [W:3]; noninteractive systems need a canary at least one work unit long [W:3] — this estate's work units are a creation sweep (hours) and a nightly. Dark launching: run new behaviour, compare, return only the old result [W:4]. Blue-green: idle environment as staging for the next release; keep previous intact for rollback [W:2].

**Touches.** `tools/release.py` (new `canary` act), `daemon_manager.py` (a second, labelled instance set with separate pid dir; stand-down rules must allow exactly one canary), `scripts/weekly_probe.py`/`crypto_probe_run.py` (must hard-refuse in canary), every order-capable path (`execution/live_kraken_adapter.py`, `runtime/live_lifecycle.py`, IBKR transport) — a single NO_ORDERS switch honoured at the transport edge, `adaptive_apex/alerts/` (canary must not send Telegram), a comparison module (new, ~300 lines on top of `window_restart`). Size: 10-15 files, 1,000-1,500 lines.

**Problems it solves.** C2/C4/C6: the gate becomes "ran for N hours on real-shaped data, decisions agree or differ in explained ways" instead of "suite equals previous failing set". C5 improves (the first contact with live data is order-less). Does not give C3 by itself.

**New failure modes.** (1) The canary's no-orders guarantee is a *single point of safety*: a missed transport path sends a real order from a "shadow" process (the Knight Capital shape cited in [W:6]). (2) Shared infrastructure confounds results (SRE caveat [W:3]): canary and control compete for vendor rate limits (EODHD) and CPU. (3) Cost: doubles vendor calls; the creation loop is expensive. (4) Time-of-day effects in before/after comparisons [W:3]. (5) Copy staleness: the canary's data diverges from live minutes after copy, so decisions differ for data reasons — compare on same-day cached bars as the replay does [E: §6 limit].

**Break-test.** Plants: P-C1 a candidate with a planted sign-flipped signal rule must read CHANGED/RED; twin: byte-identical code reads UNCHANGED (this is existing invariant R5 [E: R-CL244 §0]). P-C2 a candidate that calls the order transport with a fake gateway (a recording stub, never a real venue) must record zero send calls in canary mode and one in live mode. P-C3 a candidate that writes outside the shadow root fails the audit hook. Environment: hermetic copy, fake venue stubs only; never real Kraken/IBKR credentials in the env (scrub `.env`).

**Reject if.** The no-orders guarantee cannot be proved by a census of every order-sending call site (analogous to the existing 71-site write census [E: addendum 832]), or canary runs take longer than the release cadence they were to improve.

### D. Small frequent releases; compare to base only; auto-canary one loop

**Idea.** Release per day or per merge batch (urgent fixes already supported [E: R-CL244 ruling 2 "plus urgent fixes"]). Gate reads **regressions against the previous release only** (R-CL244-12: FAIL only on GREEN at base and RED at candidate). First adoption of a release goes to **one low-risk loop** (e.g. `kappa_collector`, `cost_sensitivity`, `fill_capture`, `venue_fees`), then others after a clean interval; money-path loops (`executor`, `tester` T1, `alerts`) last.

**Basis.** Smaller batches localise failure [W:7, carried] and make base-comparison cheap because the diff is small; R-CL244-12's logic mirrors the suite gate's new-failure rule [E: ledger 835]. Gate selection by transitive imports already exists (186 gates for 91 modules; a 3-module release selects far fewer) [E: ledger 835], so gate time scales with change size — a frequency argument in D's favour: the 17,909 gate-seconds was a 151-commit batch.

**Touches.** `tools/release.py` (`gate`: base run; per-loop adopt), `release.py`/`live_root.release_state` (state records a per-loop current release), `daemon_manager.release_action` and `_stand_down` (currently one release for all twelve loops; per-loop mapping breaks the "one current" invariant, and shared modules mean loop X on release N imports a store schema written by loop Y on release N+1), `release_gates.py`. Size: 5-7 files, ~400-600 lines.

**Problems it solves.** C4 directly; C6 via base comparison; blast radius limited. Does not solve C2/C3: a day-old canary loop and a newer loop write one store set with different code, **increasing** cross-version data-compat risk unless E exists (the expand-contract concern [W:1]).

**New failure modes.** Version skew between loops that share stores (tester writes, alerts reads). More adopts = more restarts (Gray). More operator approvals: adoption needs Hussain's word [E: ledger 835], so frequency collides with C7 — requires a standing pre-authorisation class (his ruling) for low-risk loops.

**Break-test.** Plants: P-D1 candidate with a planted regression in a module with one gate: gate must read FAIL only when the gate is GREEN at base (twin: gate RED at base and RED at candidate must pass-with-note). P-D2 skew: loop X on N+1 writes a row format loop Y on N cannot parse; expect a compat check RED. P-D3 gate timeouts: a 900 s TIMEOUT at base and candidate must be NO_SIGNAL, not FAIL.

**Reject if.** Measured gate time per small release is still hours, or per-loop adoption produces a skew defect the compat check cannot see.

### E. Versioned data layer (schema versions, declared read/write ranges, explicit migrations, rollback paired with a checkpoint)

**Idea.** Every live store carries a schema version (header row or sidecar). A release stamp declares per store `reads: [vmin..vmax]`, `writes: vN`. Changing a row shape = a numbered migration in code, applied explicitly at adopt, using expand-contract (write both shapes, then retire) [W:1][W:6]. Adopt takes a **checkpoint** of the stores the release writes (hash + copy or CL-167 evidence snapshot, on demand); rollback = swap release **and** restore/replay from the checkpoint for stores where the candidate wrote.

**Estate fit.** Already present in fragments: bitemporal cost registry with `known_by` [E: CLAUDE.md Cost section]; store_floor length+tail-hash floors per guarded store; evidence snapshots with hashes (`governance/evidence_snapshot.py`); append-only rule for most stores (jsonl, so "restore" = truncate to the checkpoint's byte length — cheap and verifiable, since append-only stores only grow). Append-only makes E far cheaper here than for an RDBMS: a checkpoint is `(path, length, tail-hash)`, exactly what `store_floor` already computes [E: store_floor.py docstring].

**Touches.** `store_floor.py` (extend floor to a named checkpoint set), `live_stores.py` (class table already knows D/E/K/R/L/M/S; add a `schema` column), `release.py` stamp (`reads/writes` declarations), `tools/release.py adopt/rollback` (checkpoint + truncate-restore), a `store_schema.py` registry (new). Non-append stores (class-tagged control/derived JSON files such as `strategy_metrics.json`, replaced whole via durable_replace [E: addendum 832]) need copy-on-checkpoint. Size: 6-9 files, ~600-900 lines, plus declaring versions for how many stores? (`data/` has 31 top-level dirs; not counted per store: **unverified**).

**Problems it solves.** C1 (stamp + checkpoint = reproducible), C2 (rollback restores data), and makes D's skew checkable. Does not by itself solve C3/C4/C6.

**New failure modes.** (1) Truncate-restore **discards legitimate rows written by non-candidate writers** between checkpoint and rollback (the live record of fills, paper trades, orders is irreplaceable — the paper book is the main evidence source). So restore must be scoped to the candidate's writers, i.e. needs per-row `release` tags, which exist on most rows [E: addendum 788] but not all. Real orders/fills must never be rolled back: they are venue facts. (2) Migration bugs corrupt data silently; needs a dry-run on a copy (C's shadow root). (3) Declaration drift: a store version nobody bumped.

**Break-test.** P-E1 candidate writes a malformed row to a planted store, rollback must restore that store to the checkpoint and leave a peer writer's row appended in the interim (twin: not removed). P-E2 candidate declares reads v1 but store is v2: adopt refuses. P-E3 rollback on a store with a venue-fill row must refuse to remove it.

**Reject if.** The release tag coverage on rows is too low to attribute writes (measure fraction of rows in the top 20 stores with a `release` key).

## 4. Problem-by-design table

| Known problem | A | B data roots | C canary | D small + base-compare | E versioned data |
|---|---|---|---|---|---|
| 150 commits lag | not handled; gate fails on environment | indirect: hermetic sandbox makes the gate cleaner | partial: replaces the suite as the signal | **direct** (frequency + base compare) | none |
| Benchmark inherited GIT_DIR, wrote live repo (CL-358) | no | indirect only; real fix is harness scrubbing (§7 step 1) | canary harness must scrub too | none | none |
| Tests/gates write live stores | no | **direct** (different root, ACL) | no (runs against a copy; helps gates) | no | no |
| Rollback cannot undo written data | no | no | partial (finds it before adopt) | no | **direct** |
| Nightly code identity not recorded | no | no | no | no | partial (stamp reads/writes) — best fixed by a one-line stamp, §7 step 2 |

## 5. Comparison against criteria

Scores: ++ strong, + helps, 0 none, - harms. Judgement derived from the sections above; no weights applied, because weights are Hussain's call (HALT: governance).

| Criterion | A | B | C | D | E |
|---|---|---|---|---|---|
| C1 reproducible | + | 0 | 0 | 0 | ++ |
| C2 bad release can't corrupt | 0 | + | + | - (skew) | ++ |
| C3 dev/tests can't write live | 0 | ++ | 0 | 0 | 0 |
| C4 small lag | - | + | + | ++ | 0 |
| C5 money safe | + | + | + (if no-orders proven) / - (if not) | + | + |
| C6 gate about code | - | + | ++ | ++ | 0 |
| C7 operator/Windows | ++ | + | 0 | + (needs pre-auth) | + |
| C8 incremental | n/a | + | + | ++ | + |
| C9 cost (small=good) | ++ | - | - | + | 0 |

Reading: no single design covers C2, C3, C4 together. B owns C3, D owns C4/C6, E owns C1/C2, C owns C6/C5 pre-contact. The choice is therefore a combination, ordered by cheapest-reversible first.

## 6. Safe break-test environment (common to all)

Estate copy in a scratch folder with **no `.git`** (as the existing hermetic inventory does [E: R-CL244 §3.2]); child processes launched with an explicit env built from an allow-list, `GIT_DIR`, `GIT_WORK_TREE`, `GIT_INDEX_FILE`, `GIT_COMMON_DIR`, `GIT_CEILING_DIRECTORIES` handling: unset the first four and set `GIT_CEILING_DIRECTORIES` to the scratch parent so a stray `git` cannot ascend to a repo; no `.env`; fake venue stubs; junction targets inside the scratch only, asserted by a pre-flight that resolves every junction and refuses if any target is outside scratch. Before/after SHA-256 manifest of the **live** `data/`, `artifacts/` and `.git/config`+`HEAD` taken by a read-only observer; the break-test fails if the live manifest changes. [A: the observer is independent of the system under test; CL-358 shows an in-harness isolation claim was false.] Git behaviour: `GIT_DIR` takes precedence over discovery [W:8 — unverified wording; see section 8].

## 7. Recommended combination and migration path

Recommendation (derived from §5, not taste): **D + E-lite, with B's isolation for tests first, and C only as a later per-loop shadow.** Rationale: the cheapest way to cut the estate's three measured harms (lag, shared writes, irrecoverable data) is (i) make the gate comparable to base and small, (ii) make tests unable to touch live, (iii) pair adopt with a checkpoint. C is the most expensive and adds a new order-safety surface; defer it until D is routine.

Ordered steps; each independently shippable and reversible; none needs a cutover:

1. **Harness hygiene (hours).** Scrub `GIT_*` in `scripts/run_health_benchmark.py::_env` and any scratch-copy runner; add the live-manifest observer (§6). Reversible: revert the file. Closes CL-358's mechanism. (Owned by CL-358's session; state the dependency.)
2. **Record the nightly's code identity (small).** Add `code_identity` (live_root) to nightly receipts. Reversible: drop the key.
3. **Tests get a sandbox data root (B-lite).** A pytest plugin (new `tests/conftest.py`) that, before collection, points the working copy's `data`/`artifacts` at a temp sandbox via the same junction method *for the test process only*, with a fail-closed assertion that any resolved write path is inside the sandbox. Start in **report mode** (log writes that would have hit live) for a week; enforce afterwards. Reversible: delete the conftest. Caveat: 119 path sites and the many tests reading real store content will fail in the sandbox until given snapshot fixtures — measure the count first.
4. **Gate compares to base (R-CL244-12) and selects small.** Needs Hussain's ruling (it is PROVISIONAL, not built, and changes how ruling 1 is read [E: ledger 835]). Reversible: one flag.
5. **Checkpoint at adopt (E-lite).** `adopt` records `(path, length, tail-hash)` for stores the candidate's loops write, using `store_floor`'s existing computation; `rollback` offers a **dry-run** diff first and removes only rows carrying the candidate's `release` tag; refuses venue-fill/order rows. Reversible: ignore the checkpoint file.
6. **Cadence.** Build and adopt small releases (urgent-fix path already exists) starting with the low-risk loops; money-path loops adopt only with a replay NONE-or-UNCHANGED reading. Needs Hussain's standing authorisation class for low-risk loops (his ruling), else frequency stays bounded by his availability.
7. **Optional later: per-loop shadow (C)** for the creation loop only (no orders in that loop to begin with, so lowest safety cost) before generalising.
8. **Optional later: move live data root out of tree (B full)**, only if step 3 shows sessions still reach live stores.

## 8. What I could not verify

- Per-store counts: how many stores carry a `release` key on every row, and the number of stores needing a schema column (not measured; the stores were not read).
- Whether tests would pass in a sandbox: not run (suite forbidden); the 119-file figure is path-literal presence, not write sites.
- The ACL behaviour of Windows junctions with a restricted account (B's enforcement); not tested.
- That `GIT_CEILING_DIRECTORIES` plus unsetting `GIT_DIR` suffices to stop a stray git ascending; stated from git's documented behaviour, not run here. I did not fetch git's documentation in this session, so [W:8] is cited from general knowledge and should be checked before it is relied on.
- The number of order-sending call sites in the tree (needed to price C); not counted.
- The exact lag measure: 151 commits is `git rev-list` count; hours or file-level drift not computed.
- Whether the 29/38 environmental failures have shrunk since; only the ledger's 2026-10-20 reading was used.
- The sources are summaries returned by a fetch tool, not full-text reads; quotes are as returned.

## 9. Sources

1. Martin Fowler, "Parallel Change" (expand and contract): https://martinfowler.com/bliki/ParallelChange.html
2. Martin Fowler, "Blue Green Deployment": https://martinfowler.com/bliki/BlueGreenDeployment.html
3. Google SRE Workbook, "Canarying Releases": https://sre.google/workbook/canarying-releases/
4. Martin Fowler, "Dark Launching": https://martinfowler.com/bliki/DarkLaunching.html
5. The Twelve-Factor App, "Config": https://12factor.net/config
6. Martin Fowler, "Feature Toggles" (Knight Capital warning): https://martinfowler.com/articles/feature-toggles.html ; and "Evolutionary Database Design" (versioned migrations, private DB per developer): https://martinfowler.com/articles/evodb.html
7. Carried from the estate's own grading: Rossi et al., FSE 2016; Forsgren, Humble, Kim, Accelerate 2018; Gray 1985; Dumitraș & Narasimhan 2009 (research/R-CL244-release-model.md §5; not re-fetched).
8. git documentation for `GIT_DIR`, `GIT_WORK_TREE`, `GIT_CEILING_DIRECTORIES` (git(1) environment variables) — NOT fetched; see section 8.

Estate files read: CLAUDE.md; research/R-CL244-release-model.md; adaptive_apex/governance/{release,live_root,store_floor,deploy_gate}.py (heads); tools/release.py (docstring); scripts/run_health_benchmark.py lines 55-85; data/governance/releases.json; ledger addenda 835 and 846 (excerpts). Not read in full: live_stores.py, daemon_manager.py.

## 10. Items that are Hussain's (not resolved here)

R-CL244-12 (gate reading), the adopt of any release, a standing authorisation class for low-risk loop adoption, and any ACL/ownership change are governance or operator calls. Everything above is a design recommendation, provisional.
