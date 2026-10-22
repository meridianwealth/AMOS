# Stop and promote: when to stop building and push live first (step 6 of the split)

Date: 2026-10-22. Session: adaptive-apex-oneclick-prod (this session), named by Hussain ("yes", relayed by amos-assistant). Scope words, verbatim: *"research for stop and promote thoroughly, create a plan to build, break test the plan and then perfect it and close the gaps"*. Research and plan only. **Nothing was built.** Companion: `research/SPLIT-breaktest.md` (steps 2 to 5 and the ten further questions).

Labels: **MEASURED** = I ran it, and the command or script is named; **SOURCE** = a published practice, URL given (quotes are near-verbatim from a fetch tool's summary, so check the wording at the URL before a ledger cites it); **INFERRED** = reasoning, not observed. R1 basis is stated beside every figure.

Every simulation ran on a copy of the real git history in the scratchpad. Nothing wrote to the live repo, `data/`, `artifacts/` or `releases/`. Scripts (scratchpad `bt/`): `s6_classify.py`, `s6_simulate.py`, `s6_hybrid.py`, `s6_urgent.py`, `s6_consistent.py`, `s6_single_landing.py`. Input: `git log --since=2026-09-22 --no-merges --name-only` (read-only), with the CL-358 commits fb81af0 and dd25f05 excluded.

## 0. The gap, named before the plan (R3)

**What is missing:** a rule that says "stop building here and push this live first", plus a reading that says how far behind live is. Today a release is cut only when someone remembers to cut one.

**What happens without it** (MEASURED, 2026-10-22):
- Live runs `r20261017-556c49d`. HEAD is 158 commits ahead of it (`git rev-list 556c49d..HEAD`).
- Of those 158 commits, 8 are money-path, 13 decision-path, 29 health, 77 governance and 27 research (classifier below). 21 of them change code that the loops run.
- Over 30 days, the observed lag peaked at 170 unreleased loop-code commits. The oldest unreleased commit was 644 h old.
- Only 1 of 4 releases built so far has passed its gate, and it passed against itself.

## 1. Research

### 1.1 Published practice (SOURCE)

| Practice | Rule for stop/promote | Gate | Urgent fix while a release waits | How it avoids deadlock |
|---|---|---|---|---|
| Release train (Chrome, Firefox) | The calendar decides. "Chrome ships a new milestone ... every two weeks" (chromium release_cycle.md); "Features which are not code complete by branch point should be punted to the following milestone." | branch cut, then stabilisation | "Merge criteria become more strict as the stable release date approaches" (chromium merge_request.md); Firefox ships off-cadence "chemspills" | "main-first": "all code should land on main then roll out to stable users" |
| SAFe | "Develop on cadence. Release on demand." (framework.scaledagile.com/release-on-demand) | per release | on demand | releases are decoupled from the work |
| Trunk-based development, release branch | the release is "a snapshot of a chosen point on trunk", cut "just in time" (trunkbaseddevelopment.com/branch-for-release) | per release | "fix it there [trunk] with a test", then "cherry-pick that to the release branch" | the fix travels alone, not with the trunk around it |
| Google release engineering | "branch from the mainline at a specific revision"; "Bug fixes are submitted to the mainline and then cherry picked into the branch" (sre.google/sre-book/release-engineering) | per release; each cherry-pick is approved | cherry-pick | same |
| Continuous delivery | any build that passes all automated tests "can then be deployed on demand"; "nobody should check in more work on a broken commit stage" (continuousdelivery.com/implementing/patterns) | the deployment pipeline's stages | revert to "the last-known good build" (martinfowler.com/articles/continuousIntegration.html) | revert always restores a promotable state |
| Merge queue | each change is tested against the latest branch plus the queue ahead, "ensuring the branch is never broken" (GitHub docs, merge queue) | per change | jump the queue, at the cost of "a full rebuild of all in-progress pull requests" | a failed change leaves the queue |
| Shopify Shipit | `ci.blocking` disallows deploys if checks fail on any commit being deployed; `deploy.max_commits` caps a deploy (github.com/Shopify/shipit-engine) | per deploy | lock/unlock | batch cap |
| SRE error-budget freeze | a freeze triggered by evidence: "halt all changes and releases other than P0 issues or security fixes" (sre.google/workbook/error-budget-policy) | the SLO | the carve-out is written into the freeze | P0 and security fixes are exempt |
| Kanban / DORA | a WIP limit is "the maximum number of work items allowed at a time" (kanban.university/kanban-guide); "make each change as small as possible" and "Any batch of code that takes longer than a week to complete and check is too big" (dora.dev) | — | — | — |
| Criticism of freezes | queued changes "all get shipped days later ... MUCH harder to debug ... in a muddled blob" (charity.wtf, 2019-05-01) | — | — | — |

Synthesis (SOURCE): every practice uses one of four routes around deadlock: (1) fix on trunk and cherry-pick only the fix; (2) exempt urgent classes from the freeze; (3) revert to the last good state; (4) let urgent work jump the queue. **None of them lets a freeze apply to the fix the freeze is waiting for.** UNVERIFIED: the original Hoare "not rocket science" post (returned 404; quoted via a secondary page), the Uber SubmitQueue paper (snippet only), and the Accelerate book's statistics (not fetched). No source I found measures "undeployed commits" as a risk metric. DORA's change lead time is the closest.

### 1.2 The estate's own facts (MEASURED unless marked)

Classifier (`s6_classify.py`), chosen a priori from the paths the loops run. A commit takes the highest class among its files, in the order money > decision > health > governance > research.
- money: `adaptive_apex/execution/`, `adaptive_apex/connectors/`, the live, kill, account-lock, order, submit, venue, reconcile and inflight modules in `adaptive_apex/runtime/`, the five order-capable scripts, `config/cost*`
- decision: the rest of `adaptive_apex/runtime/`, plus `testing/`, `research/` (the package), `prospecting/`, `series/`, `data_vendors/`, the loop scripts, and `config/`
- health: `adaptive_apex/health/`, `alerts/`, `reporting/`
- governance: `adaptive_apex/governance/`, `tools/`, the ledger, `CLAUDE.md`, `FIX_DRILL.md`
- research: all other paths (research notes, `mc_*` gates, tests only, artifacts)

Its limit: a file's path stands in for its role, and the classifier was not checked against a hand-labelled set. Treat class counts as ±10% (INFERRED).

| Fact | Value | Basis |
|---|---|---|
| Commits, 30 days | 832 (median 26/day, max 89) | git log |
| By class | money 68, decision 122, health 136, governance 419, research 87 | classifier |
| Commits changing loop-run code (money/decision .py outside tests/gates) | 190 | classifier |
| Builds (subject carries F/CL/L/I id) | 219; money 20, decision 64 | subject ids. **Noisy**: an id mentioned in a later subject extends that build's span |
| Parallel open builds | peak 21; money/decision median 8, max 15 | build spans |
| Hours with NO money/decision build open | 2 of 720 | build spans |
| Builds landing loop code in more than one commit | 25 of 84; first-to-last median 46.7 h, p90 273.5 h | `s6_single_landing.py` input |
| Concurrent build pairs sharing a non-registry file | 198; 127 of them on loop code | `s6_urgent.py` |
| Sessions committing | 9 named | subjects |
| Release suite time | 440 / 452 / 602 / 788 s | each `RELEASE.json` `gate.suite.seconds` |
| Simulation-gate time (0f2d6e1, 186 selected) | 17,909 gate-seconds; 8 TIMEOUT at 900 s | `RELEASE.json` `gate.mc_gates` |
| Sealed suite time in this break-test | 336 s (sandbox data) / 471 s (live-data copy), 10,015 collected | `SPLIT-breaktest.md` §2 |

Tools that already exist, which the plan reuses (READ): `tools/release.py` (build / verify / inventory / adopt / rollback; `build --commit` takes ANY commit); `adaptive_apex/governance/release.py` (export proven byte for byte, junctions, state); `deploy_gate.py` (restart only onto committed code); the release stamps; `tools/fold_clusters.py` tiers; `tools/assignments.py` and `tools/fold_claim.py` (who holds which files); `FIX_DRILL.md`; `window_restart` (restarts only the strategies a release changes).

## 2. The plan to build (provisional, not built)

### 2a. The promotion rule: options for Hussain to rule one by one

All options are measured on the same 30 days with a 3 h gate (8 h shown where it matters). **Lag** means unreleased loop-code commits, measured hourly.

| # | Option | Releases / 30 d | Lag mean | Lag max | Oldest unreleased max | Builds held | Verdict of the break-test |
|---|---|---|---|---|---|---|---|
| R0 | Today (observed) | 1 | 66.8 | 170 | 644 h | — | the gap |
| O1 | **Inventory cap**: cut when 10 unreleased loop-code commits OR the oldest is 72 h old | 18 | 4.9 (6.1 at 8 h) | 19 (25) | 74 h | 0 | survives |
| O2 | **Daily train**: cut at 08:00 UTC if anything is unreleased | 30 | 4.7 (6.0) | 17 (20) | 26 h (31) | 0 | survives |
| O3 | Weekly train (Monday 08:00) | 4 | 22.3 | 61 (70) | 167 h | 0 | survives, but 4x O1's lag |
| O4 | Cut when a money/decision build closes | 37 | 5.8 (9.8) | 35 (39) | 216 h | 0 | weak tail: loop code outside named builds waits days |
| O5 | **Strict WIP**: no new money/decision build until the previous is live | 84 | 57.7 | 169 | 605 h | 83, median 3,835 h | **FAILS**: infeasible at this rate. The serial delay cascades for months |
| **R6** | **Hybrid (recommended)**: O1's triggers OR the 08:00 slot; while a cut is in its gate, new money/decision builds are held; release-fix and urgent lanes exempt; plus the single-landing rule (§4) | 28 | **2.9** (4.3) | 20 | 26 h (34) | 13, median 1.2 h, max 3.0 h (38 at 8 h, median 4.3 h) | **survives** after the §4 revision |

(MEASURED: `s6_simulate.py` for R0 and O1 to O5, `s6_hybrid.py` and `s6_single_landing.py` for R6.)

Each option is written so Hussain can rule it alone.
- **O1, inventory cap.** Recommended as R6's trigger. N = 10 and A = 72 h are chosen a priori. N is about one third of the observed daily loop-code rate (190 in 29 days, so about 6.5 a day, rounded up to cover burst days). A is anchored to DORA's one-week bound, divided by about 2. Basis: Kanban's WIP limit and Shipit's `max_commits`.
- **O2, daily train.** An acceptable alternative. It costs one adoption a day, so up to one loop restart a day. Gray's maintenance-outage finding argues for fewer restarts (`R-CL244-release-model.md` §5). `window_restart` limits each adoption to the strategies whose decisions changed.
- **O3, weekly train.** Not recommended. Lag stays at about 22 commits on average.
- **O4, cut on build close.** Not recommended.
- **O5, strict WIP.** Rejected by measurement.
- **R6, hybrid.** Recommended. The hold lasts only while a cut is in its gate, which is hours, not a standing freeze.

### 2b. A nightly readiness question (proposed `HC.release.readiness`, shadow first)

Each night it reads, from records only:
- the lag: commits, loop-code commits, and the age of the oldest unreleased commit, by class;
- the unreleased commits touching money/decision paths, by name;
- whether any open build has landed loop code in more than one commit (a single-landing breach);
- whether a hold is in force, and who started a held-class build inside it (§3, ignore plant);
- **would a release cut now pass?** It runs the regression-only gate (step 4) on a sealed export of HEAD against the current release, in one environment and in one run (SPLIT-breaktest §4).

Files:
- `adaptive_apex/governance/change_class.py`, new, ~120 lines. The path classifier, with a test that every tracked path classifies.
- `adaptive_apex/health/release_readiness.py`, new, ~250 lines.
- Registration in the detector register and the v10 master naming (the four-checks checklist).
- An alert rule line in `adaptive_apex/alerts/rules.py`: P2 when a trigger fires, P1 when the lag breaches 2N.

Cost: the would-pass leg is two sealed suite runs, measured at 336 to 471 s each, plus the selected simulation gates.

### 2c. A build-start check (claim tooling)

The check is `tools/fold_claim.py` with `claim`. It also runs from `tools/assignments.py` when work is handed out. When a hold is in force and the claimed files classify money/decision, it **refuses**, unless the claim names a lane:
- `--lane release-fix CUT-<id>`: the fix the failing cut waits on;
- `--lane urgent <ruling or fault id>`: cut on top of the LIVE release (§2d).

The hold state lives in a new `data/governance/promotion_hold.json`, written only by the cut and the adopt. A warning alone is not enough: in the ignore plant all 13 hold-time builds went ahead (MEASURED, §3), so the claim must refuse. Because a session can still commit without claiming, the nightly question also **detects**: it names every money/decision commit landed inside a hold window by a build without a lane.

Files:
- `adaptive_apex/governance/promotion_hold.py`, new, ~200 lines.
- `tools/fold_claim.py`, about 40 lines.
- `tools/assignments.py`, about 20 lines.
- `FIX_DRILL.md`, a dated addition.

### 2d. "Go live cleanly": checkable criteria

A release goes live cleanly when ALL of these read true. Each can be checked from a record.

1. **Built from trunk**, or from a hotfix branch rooted at the live release whose fix commit is also on trunk (trunk-first, SOURCE: TBD, Google SRE). Check: `git merge-base --is-ancestor`, read-only.
2. **Export proven** byte for byte against its commit (exists: `tree_check`).
3. **Regression-only gate PASS**: no test or gate that is GREEN at the base is RED or SKIPPED at the candidate, with both run in one sealed environment in one run. **Collected is recorded on both** (the four stamps today all say `collected: null`).
4. **Replay** reads NONE or UNCHANGED, or each CHANGED strategy is named and its window restarted (exists).
5. **Money-path singletons** (kill switch, account lock, order journal) resolve to the live root, not the cwd (new: SPLIT-breaktest §3, MEASURED split).
6. **Data checkpoint** recorded at adopt, before any loop restarts (step 5).
7. **Previous release retained**, so `rollback` can act (today `previous` is null, so rollback refuses).
8. **Adopt recorded with the operator's word**, quoted, not a free-text `--by` (SPLIT-breaktest Q9).
9. **Every pid on the new release** within one `ensure` cycle, and every loop whose closure changed restarted (exists: the pid file `release` field).
10. **The next nightly grades with identity**: its run record names the release graded and the code it ran on (step 2, revised).

### 2e. Dependence on step 4 (the regression-only gate)

Stop-and-promote **cannot work without step 4**. Under today's absolute gate, 0 of 2 candidates built after the first release passed (MEASURED: stamps 0f2d6e1, 2cda514). Every cut would fail, every hold would last until a gate passes, and that is the deadlock twin: lag mean 37.5, oldest 409 h, the release-fix needing 401 h (MEASURED, `s6_urgent.py`).

If step 4 fails or is not ruled, the plan degrades as follows:
- the hold becomes **fail-open after its gate's time limit**: if no verdict arrives by 2x the measured gate time, the hold lifts and a P1 alert fires. A hold must never become a standing freeze.
- adopt is permitted only as `--interim`, with Hussain's quoted word.
- the readiness question keeps reporting the lag either way, so the gap stays visible.

## 3. Break-test of the plan (MEASURED, sealed simulation)

| Plant | Twin (healthy) | Result |
|---|---|---|
| A cut **fails its gate** on 2026-10-05; the fix is a decision build in the release-fix lane | the same day with a passing gate | Plant: no deadlock, lag mean 3.2, holds 14, max 4.2 h. Twin: 3.1, 13, 2.6 h. **Survives** |
| The same failure, **with no release-fix lane** | — | **Deadlock**: lag mean 39.3, max 128, 59 builds held, median 227 h. The lane is required, never optional |
| An **urgent money-path fix** ready inside the failing hold (2026-10-05 23:00), urgent lane cut on top of the LIVE release | an urgent fix with no hold in force | Plant: 5.0 h to live. Twin: 5.0 h. **Survives**: the lane makes the hold invisible to the fix |
| The urgent fix with **no urgent lane** | — | 17.0 h to live, waiting out the hold |
| The urgent fix with no urgent lane AND no release-fix lane | — | 400.8 h to live. Deadlock |
| **Two clusters touch the same module** | — | History: 127 concurrent build pairs shared a loop-code file. A time-based cut (O1/O2) would have **split** a build in 25 of 30 daily cuts. A "consistent cut" (pull the cut back before any open build's first loop-code commit) **FAILS**: overlapping builds chain the pull-back for a mean 243 h, so lag mean 69, max 173, which is as bad as today |
| **A session ignores the hold** | all sessions honour it | Plant: 13 builds started inside holds; the warn-only rule held nothing. **The check must refuse at claim AND the nightly must detect**; the twin holds the same 13 for a median 0.9 h |

The plants and twins all ran on one input (the real 30 days), and each pair differs by one condition.

## 4. Perfecting it: what the break-test changed, and the reruns

1. **A single-landing rule is added.** The two-clusters case showed that no time-based cut is safe while a build lands its loop code over days, and that the consistent cut cannot fix it. The fix is the continuous-delivery rule that every trunk commit is releasable (SOURCE: continuousdelivery.com; DORA "as small as possible"): **a build lands its money/decision code in ONE commit**, and a later correction is a new build. The rerun (`s6_single_landing.py`) moved 52 loop-code commits to their build's landing and then cut no build in half by construction: R6 lag mean 2.9, max 20, 13 builds held for a median 1.2 h, no deadlock; the failing-gate plant stays at 3.0 (no deadlock), and the twin without a lane still deadlocks (37.5), so the lane stays required. Enforcement: `tools/safe_commit.py` refuses a second loop-code commit from a build whose claim already landed one, unless named `--lane release-fix` or as a new build (new, ~60 lines). The nightly names any breach.
2. **The release-fix lane is mandatory, not an option** (deadlock measured without it).
3. **The urgent lane cuts on top of the LIVE release, never on trunk.** The fix commit must also land on trunk first (criterion 1). `tools/release.py build --commit` already accepts any commit, so this needs no new mechanism, only the hotfix-branch convention and the trunk-first check (INFERRED from READ).
4. **The hold is fail-open on a time limit** (§2e), so step 4's failure cannot turn it into a standing freeze.
5. **The check refuses and the nightly detects** (the ignore plant).

## 5. Gaps left, and why they cannot be closed now

- **G-S1. Build boundaries are inferred from subject ids.** Spans are inflated wherever an id is quoted in later subjects (for example CL-244 across weeks). The single-landing rule needs a declared build id on each commit (a `Build:` trailer from `safe_commit`), which does not exist yet. Until it does, the readiness question can only approximate breaches.
- **G-S2. Gate time is not measured for a small release.** 17,909 gate-seconds was a 151-commit batch. A one-day release selects fewer gates by import closure, but nobody has measured how many. The 3 h and 8 h figures are bracketing assumptions (chosen a priori).
- **G-S3. Adoption needs Hussain's word every time.** At 28 releases in 30 days, that is about one adoption a day. Without a standing authorisation class for low-risk releases (his ruling), O1/O2/R6 are bounded by his availability, and the simulated lag is a lower bound.
- **G-S4. Restart cost per adoption is unmeasured.** Each adoption restarts the windows whose decisions changed. How many restarts a day the loops tolerate, given creation sweeps that take hours, is unmeasured.
- **G-S5. Everything depends on step 4.** See §2e.

## 6. Rulings this asks for (Hussain's; none resolved here)

- **R-SP-1, the promotion rule**: O1, O2, O3 or R6 (recommended). O4 and O5 are not recommended; O5 fails its break-test.
- **R-SP-2, the triggers**: N = 10 unreleased loop-code commits and A = 72 h (chosen a priori, basis §2a), or other values.
- **R-SP-3, the single-landing rule** for money/decision code (§4.1), enforced at commit.
- **R-SP-4, the two lanes**: release-fix and urgent, and who may name an urgent lane.
- **R-SP-5, a standing authorisation class** for adopting a release that passes all ten §2d criteria with no money-path commit in it, so promotion is not bounded by one person's availability.
