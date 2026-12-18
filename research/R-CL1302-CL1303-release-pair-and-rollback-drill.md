# R-CL1302 / R-CL1303: the release pair (shadow before adopt) and the rollback drill

Session A10, worktree wt-A10, F119-S28-RELEASE-FLOW (batch B-2026-12-18, Hussain "approved"), 2026-12-18.
The hand's rows are CL-953, CL-960, CL-1027, CL-1031, CL-1298, CL-1302 and CL-1303.
- CL-953, CL-960, CL-1027 and CL-1031 were FIXED by A14 (e79c909f, 163df207, df1eaa00).
- CL-1298's own act is an answer that is Hussain's. `research/R-CL1298-promotion-shadow-line.md` reads READY on
  `tools/ask_readiness.py` (recommendation D'). CL-1382, the inlet, is FIXED (f7c4de8c).
- This note covers CL-1302 and CL-1303.

## Route (R4)

**CL-1302.** The claim: *"New code is adopted by every loop at once with no staged rollout: there is no canary,
no partial adoption and no shadow run of the candidate release beside the current one"*.
- Step 2 (the owner's docstring), `tools/release.py` line 52: *"rollback   current and previous swap. Same
  mechanism, one word."*
- `adopt` (line 47-50): *"the live tree's release state names this release CURRENT and the `releases/current`
  junction is re-pointed. The manager inside the release does the restarts at its next `ensure`"*.
- `scripts/daemon_manager.py` `release_action`: *"a running loop is REPLACED when it runs OTHER code than this
  release"*, so every loop moves at once.
- What exists before the switch:
  - the build gate (the suite and changed modules' MC gates, run inside the release);
  - `inventory`, which runs each loop of a non-adopted release once on an estate copy (CL-960);
  - the decision replay, which reports and does not gate.
- None of them runs the candidate's loops beside the current release's loops on the same stores and names a
  loop that the current release runs and the candidate does not.
- Step 5 (the store): `data/governance/release_acts.jsonl` has 15 rows and 5 adopts, every one typed by hand.
  `artifacts/release_inventory/` holds no record for r20261207-0ba5bb7, the release adopted 2026-12-07.
- The claim SURVIVES. Clause (b) applies: the steps found no mechanism.

**CL-1303.** The claim: *"Rollback has never been drilled ... nothing periodically proves that rolling back to the
previous release restores every loop"*.
- Step 2, `adaptive_apex/governance/release.py` `rollback`: *"Swap current and previous. A rollback with no
  previous is refused."* It verifies the previous folder only at the moment of rollback.
- Step 5, the chain: there is one rollback (row 10, 2026-11-19, by '<reason>'), followed by a re-adopt (row 11).
- `artifacts/release_inventory/r20261118-9af1181/` holds ONE run, `2026-11-19T020848.json`.
  - It was made against the LIVE root, before CL-960, when 9af1181 was the candidate.
  - Of its 15 loops, 14 ended `exit 0` or `terminated at budget`, and `shared_watch` ended `exit 2`.
- Nothing has run the previous release's loops on the stores as they stand since it stopped being current
  (2026-12-07). The claim SURVIVES.

## Check what exists (S3)

`tools/capability_inventory.py --check` was run on six terms. What it found:
- **rollback:** 13 modules. The live ones are `adopt_authority`, `release` and `release_env`.
- **drill:** 51 modules, none about releases.
- **canary:** 5 modules: data canaries and alert content, none about releases.
- **decision replay:** `scripts/replay_decisions.py` and `tools/promote.py`.
- **shadow run:** no module.
- **staged:** `deploy_gate` is the working-tree preflight, not a release stage.

What the build reuses:
- `tools/release.py inventory` (the hermetic one-pass run per loop);
- `path_inventory.InventoryResult.ended`;
- `release.verify`;
- `release_env.launch_python` and `release_env.verify`;
- `adopt_authority.append_act`.

## Differential

- **G1, no comparison.** Each release's loops are run alone. A loop the current release runs and the other
  release fails is never NAMED as a difference.
  - Evidence for it: the inventory record has per-loop `ended`, and nothing reads two records against each other.
- **G2, no periodic proof.** Even a comparison made by hand goes stale at the next adoption. Nothing nightly says
  whether tonight's rollback could be taken.
  - Evidence for it: `HC.release.authority` reads acts, not readiness. No question reads `previous`'s verify or
    its interpreter.
- **G3, the canary proper (partial adoption, one loop first).** A mechanism change to who and when.
  - The row says it needs a ruling only if staging changes who may adopt or when, and partial adoption does
    exactly that.
  - Evidence against building it now: there is one host and no traffic to split. The sources make partial
    exposure a limit on ORDER-sending algorithms (RTS 6 Art 8 and Art 5(6); FINRA "pilot phase of limited
    size"). Our standing loops send no orders except the executor.
- G1 and G2 are buildable without a ruling. G3 is an ask: see section 3.

## Gap (R3)

**What is missing.** Two things:
- a reading of two releases' loops run one pass each on estate copies, which names every loop one release runs
  and the other fails;
- a nightly answer to "can a rollback be taken tonight, and would it restore every loop?".

**What the system does today in their absence.**
- Adoption moves all 15 loops at once on the build gate's word.
- A rollback is first exercised on the night it is needed. The one rollback on record was an accident.

**What the mechanism does that the rows' checks do not require.**
- The same comparison serves both rows, from one pair of records:
  - before an adoption, the candidate is read against the current release (CL-1302's shadow);
  - after an adoption, the previous release is read against the current one (CL-1303's drill).
- The nightly leg re-runs the cheap legs every night (previous verifies, its interpreter verifies, the swap
  rehearsed on a copy of the state and chain), so readiness is proved continuously, not once.

## Classification

- None of the delegation interval's halts applies: no money, no venue order, no universe, no compliance, no
  §51/§46.3 amendment and no append-only rewrite.
- No NEW NUMBER enters a decision path. The freshness rule is event-keyed ("since the current release was
  adopted"), not a day count. The reading is a health question born in SHADOW (H68), and it gates nothing.
- Health-checker upgrades need no ruling (Hussain, 2026-10-05).
- G3, partial adoption, WOULD change when a release reaches every loop. It is not built. It is put as
  R-CL1302-1 (section 3).

## Pre-mortem

Assume the build failed in a month. Why?
1. **The copy is not production.** A hermetic one-pass run on an estate copy without intraday bars missed a
   rollback failure that live data would have shown (Principles of Chaos; AWS REL13: "Never exercise failovers
   in production" is listed as an anti-pattern).
   - Mitigation: the reading says what it ran on, and it calls a pass "starts and runs one pass on a copy",
     never "rollback proven".
2. **The nightly rehearsal left junctions behind.** A crashed rehearsal left junctions in a temp folder, and a
   cleaner deleted through them into `releases/` (the S17 hazard).
   - Mitigation: the rehearsal makes NO junction. It writes only a copied state file and a copied chain, and the
   junction step is recorded, not taken.
3. **The pair goes stale.** A record from before the adoption was read as a drill of the new pair.
   - Mitigation: a record counts only if it is dated on or after the day the current release was adopted.
4. **One-pass flake.** A loop's one pass failed on vendor or load conditions under both releases.
   - Mitigation: a loop failing under BOTH releases is SAME_FAIL, never a rollback finding. Only a difference
     is named.
5. **Two hours of machine per pair, under memory pressure** (the 2026-12-14 kill).
   - Mitigation: the inventories run only on request (`tools/rollback_drill.py run --with-loops`). The nightly
     only reads their records.

## 1. Research, graded (two research legs, 2026-12-18; their full reports are summarised here)

| Grade | # | Source | Quote | Scope |
|---|---|---|---|---|
| B | S1 | Google SRE Workbook, "Canarying Releases", https://sre.google/workbook/canarying-releases/ | "We define canarying as a partial and time-limited deployment of a change in a service and its evaluation"; "make sure the canary duration at minimum spans the duration of a single work unit" | fleet with traffic to split; the work-unit rule transfers to batch loops |
| B | S2 | Google SRE book, "Release Engineering", https://sre.google/sre-book/release-engineering/ | "fit the deployment process to the risk profile of a given service" | fleet |
| regulatory (no measurement); used as B | S3 | FINRA Regulatory Notice 15-09, https://www.finra.org/rules-guidance/notices/15-09 | "deploying new algorithmic strategies in a pilot phase of limited size, increasing only as results are confirmed"; "archiving code versions in a retrievable manner"; "testing in a development environment that is segregated from production" | order-sending algorithms; suggested "where feasible"; no rollback drill or frequency |
| regulatory; used as B | S4 | RTS 6 (2017/589) Art 7, 8, 14, UK-retained text, https://www.legislation.gov.uk/eur/2017/589/article/14 | Art 14(4) "review and test its business continuity arrangements on an annual basis"; Art 7 testing "separated from its production environment"; Art 8 limits before deployment | investment firms placing orders; Art 5(6) limits 2-5 to algorithms leading to execution; the EU text was not fetched |
| B (sells Google Cloud). **ARGUES THE OTHER WAY** | S5 | Google CRE, "Practicalities of dark launches", https://cloud.google.com/blog/products/gcp/cre-life-lessons-practicalities-of-dark-launches | with writes disabled "you're not getting a full measurement"; "each query costs twice as much" | request/response services; on one host the 2x is contention with the live loops |
| B (sells Elastic Disaster Recovery). **ARGUES THE OTHER WAY** on rehearsing only on a copy | S6 | AWS Well-Architected REL13-BP03, https://docs.aws.amazon.com/wellarchitected/latest/reliability-pillar/rel_planning_for_recovery_dr_tested.html | "the only error recovery that works is the path you test frequently"; "you still need to regularly exercise that failure in production" | multi-site cloud failover; the point about an unexercised path transfers |
| peer-reviewed, artifact reproduced, not independently replicated: below A, and the figures are SECOND-HAND | S7 | Zhang et al., "Understanding and Detecting Software Upgrade Failures in Distributed Systems", SOSP 2021, DOI 10.1145/3477132.3483577 | about two thirds of upgrade failures come from data syntax or semantics; "~90% ... can be triggered by testing consecutive versions" | upgrades in mixed-version distributed systems; the persistent-data share transfers to one host |
| C (project policy). **ARGUES THE OTHER WAY** on rollback itself | S8 | OpenStack spec, "no downward SQL migration", https://opendev.org/openstack/openstack-specs/src/commit/90b7e9302a361aed79a943c88dd3feaa4d50184c/specs/no-downward-sql-migration.rst | "Performing a downgrade of the schema with such data manipulation can lead to inconsistent or broken state" | databases; our stores are append-only files read by both versions |
| NOT USED as a quote: the PDF did not decode in either leg. Already carried second-hand in `research/R-CL616-role-7-release-operator.md` | S9 | SEC Knight order 34-70694 | | |
| E | E1 | Whether the hermetic copy predicts what a real swap does | worth pre-registering when a real rollback next occurs: compare the drill's reading with what the loops actually did | |

**What the sources settle and what they do not.**
- **Decide on A:** there is no A. S7 is the strongest. It says the failures that matter are the old and new
  code meeting the other version's data, and that consecutive versions trigger almost all of them. That is
  exactly the pair this build compares: previous against current, on today's stores.
- **B shapes:**
  - S1's work-unit rule: a one-pass run per loop is the work unit.
  - S3 and S4 want testing segregated from production: the hermetic copy.
  - S5 and S6 argue that a copy gives false assurance. That limit is carried in the reading's own words.
- **Nothing requires a canary.** S4 Art 8's limited exposure is for algorithms leading to order execution.
- **No frequency figure has a basis.** RTS 6's "annual" is stated without one. The build uses the event key
  ("since the current release was adopted") rather than a day count, so no number is chosen.

## Reconciliation (code, vault, research)

- **Code:** adopt and rollback are one junction swap plus a restart.
- **Vault (the row):** asks for staging and a drill.
- **Research:**
  - staging, as a traffic split, has no single-host analogue;
  - the defect class that matters is version against data (S7);
  - a rehearsal on a copy is weaker than production (S5, S6), but production rollback drills on a trading
    estate are an operator act.
- **Why they disagree.** The row's "canary" is fleet vocabulary (an assumption that does not transfer). The
  vault's intent ("prove the previous restores every loop") is unbuilt intent.
- **The reconciled picture:**
  - a two-release comparison on estate copies, which serves both rows;
  - a nightly readiness reading;
  - partial adoption put to Hussain, not built.

**Simulation leg (planted run):** tests/test_cl1303_rollback_drill.py (no figure, threshold or policy moves: the reading is event-keyed and born in shadow). Sellers: S1 and S2 Google (Google Cloud), S5 Google (Google Cloud), S6 AWS (Elastic Disaster Recovery).

**Agreement:** the research (S7: consecutive versions against the same data) and the measurement (no run of either release on today's stores) agree that the pair is the unit to read; they DISAGREE on where to read it (S5, S6 want production; the build reads a copy, said in its own words).

## Measured on this tree (2026-12-18, read-only)

- `releases.json`: current r20261207-0ba5bb7, previous r20261118-9af1181.
- `release.verify(previous)`: ok, 1.6 s. `release_env.verify(_env/d444991f2ac3817a)`: OK, 5.6 s. Both releases
  launch on that same interpreter.
- The LOOPS tables of current and previous are identical: 15 loops, none only in current.
- The previous release's only loop run is 2026-11-19, live root, `shared_watch` exit 2. There is no run of
  either release on today's stores, and none of 0ba5bb7 at all.

## 2. The build (2026-12-18)

**What was built.**
- `adaptive_apex/governance/rollback_drill.py`:
  - `compare` reads two releases' one-pass runs loop by loop. A loop failing under BOTH releases is SAME_FAIL
    and never a finding.
  - `pair_reading` takes the newest run of each commit dated on or after the current release's adoption.
  - `static_legs` checks that the previous release and its interpreter verify, then runs `rehearse_swap`, which
    applies `release.rollback` to a COPY of the state and chain. It makes no junction: the new `point`/`verify`
    seams record the junction step instead of taking it.
  - `reading` combines the static legs and the pair.
- `tools/rollback_drill.py`:
  - `read`;
  - `run --with-loops`, which asks `tools/release.py inventory` for one pass per loop of each release, on that
    release's own interpreter;
  - `run --candidate COMMIT`, the shadow before an adoption.
- The nightly question `HC.release.rollback` (`release_promotion.rollback_receipt`, step 6zi2):
  - it was registered with the detector gate as F119d, in SHADOW;
  - its registration day was added to the shadow exit.

**What the mechanism does that the rows' checks do not require.**
- One comparison serves both rows and reads both directions.
- The cheap legs re-run every night, so readiness is proved continuously, not once.

**Proof.**
- `tests/test_cl1303_rollback_drill.py`: 16 tests, 16 passed. The plants cannot import on 08a9955e, where
  `rollback_drill.py` is absent.
- The live smoke on 2026-12-18 read the live estate. It found:
  - the previous release verifies;
  - its interpreter is OK;
  - the swap was rehearsed with the act chained as row 15;
  - AMBER UNDRILLED.
- Afterwards the live `releases.json` still named current r20261207-0ba5bb7, the live chain still held 15 rows,
  and `releases/current` still resolved to 0ba5bb7.

**LIMITS, stated.**
- A copy is not production (S5, S6), and the reading says so.
- CL-1302 is BUILT IN PART:
  - the shadow before an adoption exists on request (`run --candidate`), and the nightly names a pair that
    differs;
  - REQUIRING it before `adopt`, and partial adoption (a canary), change when a release reaches the loops,
    which the row makes Hussain's;
  - neither is built, and CL-1302 stays OPEN for that four-step ask.
- `tools/release.py` is held by A4 (F118), so `adopt` does not print the pair yet.
- No loop run of either release was made today. The first `run --with-loops` is owed when the machine is free
  (about 45 minutes per release at the 180 s budget).

**Focused set, 2026-12-18.**
- First run: 1134 collected, 1132 passed. Both reds were OWN, and both are fixed:
  - `tests/test_cl1104_scheduled_store_writes.py`: the rehearsal's scratch copy now goes through
    `durable_replace.write_bytes`;
  - `tests/test_health_spec_true_up.py`: `HC.release.rollback` is now named in `amos_health_checker_v10.yaml`
    (dated append; the build MD regenerated unchanged).
- Rerun: the two red files with the new tests, 26 collected, 26 passed. Then focused on the master and the
  module, 73 collected, 73 passed.
- Live lane: 4 collected, 4 passed.
