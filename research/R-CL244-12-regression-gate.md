# R-CL244-12 — the regression-only release gate: base and candidate in ONE run (CL-370)

*Session adaptive-apex-oneclick-prod-2f, 2026-10-23. Handed by Hussain ("let 2f solve f22 fully", relayed by
amos-assistant) after prod-c5 ran the break test and left it unscored. This note re-verifies prod-c5's runs,
scores them, attacks the rule and this session's own build of it (CL-370, prepared and unlanded), and
proposes the ruling. Nothing here is built into the estate until Hussain rules.*

## 0. The question, in plain terms

A release is adopted onto the standing loops only when its gate reads PASS. Ruling 1's gate clause says
"no new test failure since the last release". Today `tools/release.py` `_gate_body` reads that clause as
"the candidate's failed test names minus the failed names STAMPED on the previous release". The stamp was
recorded days earlier, on other data, with `collected` null on every stamp. R-CL244-12 is the proposed
reading of the clause. It went provisional, prod-c5 began its break test, and the rule needs a ruling
before CL-370 (the build) may land.

## 1. Sources, graded

| Grade | Source | What it says, read here | Used for |
|---|---|---|---|
| A | Rothermel and Harrold, "Analyzing regression test selection techniques", IEEE TSE 22(8), 1996/7 (as cited in `adaptive_apex/governance/release_gates.py`) | a safe selection runs every test that can reach a change; an EMPTY selection is safe and measures nothing | NONE and UNGATED are never PASS |
| A | Thorve, Sreshtha, Meng, "An Empirical Study of Flaky Tests in Android Apps", ICSME 2018 (read from the authors' PDF) | "Network. 6 commits (8%) were about flakiness caused by the network"; "Similar to prior work [Luo et al. 2014], we observed Concurrency (and/or Async Wait) and Network as reasons for flakiness"; retry is one of the developers' fixes (4 of 77) | the network is a known source of flips, and denying it is not exotic |
| A | Lam, Winter, Wei, Xie, Marinov, Bell, "Understanding Reproducibility and Characteristics of Flaky Tests Through Test Reruns in Java Projects", ISSRE 2020 (read from the NSF PAR PDF) | suites re-run 4,000 times; "over 85% of the flaky tests have a failure rate lower than the mean, resulting in the overall median below 0.5%"; "Many NOD tests may fail rather infrequently (e.g., once in 4000 test runs)" | **COUNTER-SOURCE:** one retry filters flaky FALSE regressions well, and CANNOT catch a rarely-failing REAL regression |
| B | prod-18, research/SPLIT-breaktest.md section 4 (this estate's own sealed runs, 2026-10-22) | matched environment: 0 noise; mismatched data roots: 121 false regressions on identical code (60 GREEN->SKIP); a regression inside a base failure is invisible (115 to 173 base failures) | the conditions the rule must hold |
| B | Google's TAP practice (Micco 2016, Google Testing Blog; Memon et al., ICSE-SEIP 2017, bibliographic details confirmed, the rerun passage NOT re-read here) | flaky failures are re-run before a culprit is named | the retry is industry practice, B only |

## 2. Re-verifying prod-c5's runs before trusting them (measured)

prod-c5's scratchpad, read-only. Seven drives (twin, p1, p2, pskip, pmiss, flaky, env) each ran 56 test
files (939 items) and, for five of them, 15 gates. Each drive alternated the base and the candidate item by
item, inside sealed exports under an allow-list environment and an audit-hook write guard. All seven
started 14:04:25 and finished 14:06 to 14:16. Each wrote its record, and every record has results for all
56 files on both sides.

- **HEAD.** The seals were cut at 95e251d (12:00); HEAD at scoring is 7a79b2c. The rule is a property of
  the comparison, not of that code, and nothing between those commits touches the planted modules
  (`kill_switch.py`, `fee_ladder.py`) or the tests the plants reach. Not re-run.
- **The guard held.** The guard writes a per-tag log only on a refusal; none exists for the seven tags.
  Its own probe log shows it refusing a live write and a git call aimed at the live tree. The live
  repository fingerprint moved between start and end, `62d7c9d2` to `63f86212`, because sessions
  committed in the window (this one included). It fingerprints the live `.git`, not the seals.
- **The base is quiet.** The seven independent base runs agree on all 939 items: 0 items differ.
- **DOUBTFUL, and re-run: pskip's retry.** Both retries returned `tests="0"`. The quoted parametrised ids
  (`["x"]`) were mangled through bash and the Windows command line, so pytest matched nothing, and all 29
  suspects lost their retry. Re-run in this session with the same seals, environment and guard, but
  python called with a LIST argv (`rg12/rerun_pskip_retry.py` in this session's scratchpad): 29 of 29
  matched on both sides; base GREEN 29, candidate SKIP 29. The verdict did not move, because an
  unretried suspect counts; the retry evidence did.
- **A flip prod-c5 left unexplained, traced.** The twin is identical code, yet two
  `tests/test_index_membership.py` items read RED at base and GREEN at candidate. The two seals' `data/`
  and `artifacts/` agree byte for byte, apart from one file a gate run wrote. The base's failure message:
  `urllib.error.HTTPError: HTTP Error 429: Too Many Requests`. The test fetches a public web page. **The
  network is an input no fingerprint holds.** In this order it was a harmless reverse flip. In the other
  order it is a false regression, and a same-run retry under the same rate limit is likely to keep it.

## 3. Scored (simulation leg; this session's `rg12/score2.py`, record `score2.json`)

Four readings per run:
- **HEAD**: today's `_gate_body` for the suite; `release_gates.reading` on the candidate alone for the
  gates.
- **OLD**: R-CL244-12 as first proposed, GREEN at base and RED at candidate.
- **REVISED**: prod-c5's `rg12.verdict`.
- **CL-370**: this session's build, after the fixes in §4.

| Run, clause | A correct gate says | HEAD | OLD | REVISED | CL-370 |
|---|---|---|---|---|---|
| twin, suite | PASS | PASS | PASS | PASS (blind 25) | PASS (blind 25) |
| twin, gates | PASS | **FAIL** (a gate already RED at base) | PASS | PASS | PASS |
| p1 money path, suite | FAIL | FAIL | FAIL 17 | FAIL 17 | FAIL 17 |
| p1, gates | FAIL | FAIL | FAIL 3 | FAIL 3 | FAIL 3 |
| pskip, suite | FAIL | **PASS** | **PASS** | FAIL 29 | FAIL 29 |
| pmiss, suite | FAIL | **PASS** | **PASS** | FAIL 4 | FAIL 4 |
| flaky, suite | FLAKY | **FAIL** | **FAIL** | FLAKY | FLAKY |
| flaky, gates | FLAKY | **FAIL** | **FAIL** | FLAKY | FLAKY |
| env (data emptied), suite | INCOMPARABLE | **FAIL** | **FAIL 14** | INCOMPARABLE | INCOMPARABLE |
| env, gates | INCOMPARABLE | **FAIL** | **PASS** | INCOMPARABLE | INCOMPARABLE |
| p2 cost, suite | PASS, blind | PASS | PASS | PASS (blind) | PASS (blind) |
| p2, gates | see the oracle note | FAIL (the standing red) | PASS | PASS | PASS |

Comparator plants (prod-c5's set, re-run in `score2.py`): every one reads as the rule says.
- empty selection: NONE;
- missing result: INCOMPLETE;
- a regression with no retry: FAIL;
- timeout at candidate: FAIL;
- unlisted flake: FLAKY;
- quarantined flake: PASS, named;
- all red at base: UNGATED;
- environment mismatch: INCOMPARABLE.

**The retry bound** (closed form, matched by a 200,000-trial simulation at seed 20261023): a real
regression failing with probability p per run is COUNTED p² of the time and SURFACED (FLAKY) p of the time.

| p | counted | surfaced |
|---|---|---|
| 1.0 | 1.0 | 1.0 |
| 0.9 | 0.81 | 0.9 |
| 0.5 | 0.25 | 0.5 |
| 0.2 | 0.04 | 0.2 |

With Lam et al.'s measured median flaky failure rate below 0.5%, a regression that is itself intermittent
at those rates is invisible to ANY one-run gate. That is a property of sampling, not of this rule.

### 3.1 Every plant the rule misses, and every oracle that is wrong (adversarial)

- **P2 (cost, `fee_ladder.py`) is missed, and the plant's oracle is wrong to expect "FAIL?" on the
  gates.** The one test that reaches the planted check,
  `test_a_ladder_disagreeing_with_a_measured_fee_raises_addendum_360s_shape`, already FAILS at base in the
  seal. Every fee-ladder test GREEN at base stays GREEN at candidate, and `mc_fee_ladder` reads GREEN on
  both sides. No item GREEN at base exercises the planted line, so no regression rule can catch it. It is
  in the blind spot by name, which is the rule's stated limit. prod-18 measured the same on 2026-10-22.
- **The flaky plant fails exactly once, deterministically.** It is a fair stand-in for a wall-clock flip
  and NOT for a regression failing with p < 1. The retry bound above is the honest statement for those.
- **pskip's retry evidence was void in the original runs** (§2). Its oracle (FAIL) holds on the re-run.
- **The env plant empties `data/`**, so its fingerprint differs by SIZE. A difference of CONTENT at
  equal size would pass prod-c5's size-based fingerprint. CL-370 resolves the data junction and records
  the network; neither hashes content (§6).

### 3.2 What the attack found in THIS session's build (CL-370), each fixed with its plant first

1. **A void retry turned regressions into PASS.** A retry that matched nothing returned an empty result.
   CL-370 read each asked item as "base retry missing", classed it UNSTABLE (not counted), and the gate
   read PASS on a real regression. That is pskip's failure turned into a false negative. Fixed: an item a
   retry did not report was NOT RETRIED, and counts. Plant:
   `test_plant_a_void_retry_never_turns_regressions_into_unstable`.
2. **One missing item voided the whole candidate retry.** pytest refuses a batch containing an id it
   cannot find. Fixed: the candidate retry asks only for items present at candidate; a missing item
   counts unretried.
3. **No FLAKY, NONE or UNGATED.** The first build named a flake and read PASS. Fixed to the REVISED order:
   INCOMPARABLE, NONE, INCOMPLETE, FAIL, FLAKY, UNGATED, PASS. Only a test on a NAMED quarantine list may
   read PASS after a flake, and it is still named.
4. **The network.** `adaptive_apex/governance/suite_net_guard.py` refuses every non-loopback connection
   while `AMOS_SUITE_NO_NETWORK=1`, which the gate sets on both sides through the root conftest. The
   fingerprint records `network: denied`. Plant:
   `test_plant_the_network_is_denied_on_both_sides_and_loopback_is_not`.

Quoted parametrised ids reach pytest exactly in CL-370 (a list argv, no shell). Plant:
`test_end_to_end_a_retry_reaches_parametrised_ids_with_quotes_and_brackets`.

## 4. Own measurement on the estate (D): the cost of denying the network

The full suite was run in the shared tree on 2026-10-23 with the same guard loaded as a pytest plugin from
this session's scratchpad (`-p rg12_netdeny`, xdist 16), so every worker refused non-loopback connections.
It was diffed by failing node id against the run at 7a79b2c an hour earlier.

- **Result:** 10,141 collected; 17 failed, 10,115 passed, 9 skipped. The 7a79b2c reference was 13 failed,
  the starting baseline.
- **Exactly TWO tests need the network:**
  - `tests/test_index_membership.py` `test_the_live_log_yields_both_kinds_of_one_sided_row`
  - `tests/test_index_membership.py` `test_reconstructed_rosters_are_the_size_of_the_index`

  Both fetch a public web page, and they are the twin's flip. That is the whole cost: two items move into
  the named blind spot, and in exchange the gate cannot be flipped by a rate limit.
- **Two more new reds were NOT the guard.** Both fail the same way without it, and both come from another
  session's uncommitted work in the shared tree:
  - `tests/test_f98_store_writes.py` names `release.export`'s two in-place writes. Every standing loop now
    reaches them, because an untracked `governance/run_identity.py` imports `release.blob_id`.
  - `tests/test_decline_staleness.py` reports two modules ARRIVED.

  Both were reported to their session.

## 5. The rule, as proposed for the ruling

1. Base (the previous release's COMMIT) and candidate are exported beside each other onto the SAME data
   and run in ONE gate call, with the network denied on both sides. Each side's fingerprint is
   interpreter, packages, data root, vault commit and network. A mismatch reads INCOMPARABLE, never PASS
   or FAIL.
2. The order (the first that applies wins): INCOMPARABLE; NONE (nothing selected); INCOMPLETE (a side has
   no results); FAIL; FLAKY; UNGATED (nothing GREEN at base); PASS. Only PASS adopts plainly; every other
   word needs `--interim`, which names the act.
3. A REGRESSION is an item GREEN at base and failed, error, timeout, skipped or missing at candidate, still
   so after ONE same-run retry of that item on each side. An item a retry did not report counts.
4. A first-try failure the candidate retry clears is FLAKY, and one whose base retry fails is UNSTABLE.
   Both are named and never counted. Unless the item is on the named quarantine list, the gate reads
   FLAKY and a person looks.
5. The BLIND SPOT is every item not GREEN at base, reported by count and by name beside every verdict.
   `collected` is recorded on both sides from the result file.

## 6. Known gaps

- **Intermittent regressions** are counted p² and surfaced p (§3). A rarely-failing regression passes any
  one-run gate.
- **The blind spot is real coverage lost.** 25 of 939 items in the break test's selection; 115 to 173
  across the whole suite in prod-18's runs. Shrinking the base's own failures is the only remedy, and it
  is separate work.
- **The fingerprint does not hash data content.** Both sides read the SAME junction target in sequence,
  so content cannot differ between them unless a test writes a store mid-run. prod-18 measured 0 noise
  back to back, but that is one measurement.
- **Above 200 suspects nothing is retried item by item.** An environment-sized difference is not
  flakiness; those suspects stand, counted and named.
- **The quarantine list starts empty.** Adding to it is a named act with a reason; who may add is part of
  this ruling's question.

**Agreement:** the three legs agree.
- The graded sources (A: Rothermel and Harrold, Thorve et al., Lam et al.; B: prod-18) give the
  conditions.
- prod-c5's sealed runs, re-verified and scored here as the simulation leg, show HEAD wrong on 7 of 12
  clauses and the old rule on 6, and the revised rule (and CL-370 after §3.2's fixes) right on every
  clause a rule can see.
- Our own measurement found the network flip and sizes its cost.

They DISAGREE in one place, and the disagreement is recorded rather than smoothed: the B sources treat a
single retry as sufficient, and Lam et al. (A) shows it cannot catch a rarely-failing regression. The rule
states that limit as a known gap instead of claiming detection it does not have.

## 7. The first real comparison, run after the ruling (2026-10-23, before CL-370 landed)

R-CL244-12 RULED option (A) with the quarantine rule (addendum 869). The setup:
- base: the CURRENT release's commit, 556c49d (r20261017);
- candidate: HEAD, d5f2c34;
- both exported by the release exporter and proven against their commits, linked to ONE estate copy;
- both suites run in one call by CL-370's code, with the network denied by the gate's own plugin.

Runner and record: `real_compare.py` and `real_compare.json` in this session's scratchpad.

| Measure | Result |
|---|---|
| Fingerprints | identical (`network: denied` on both sides) |
| Collected | 9,495 base, 10,161 candidate (677 new items) |
| Noise | **0 flaky, 0 unstable** |
| Blind spot | 182 (142 failed, 40 skipped at base) |
| Verdict | **FAIL, 12 regressions** |
| Total time | 1,603 s (the estate copy and two exports 26 s, the two suites 519 s and 575 s) |
| Live repository | `.git/config` unchanged |

**The twelve, routed:**
- **Eleven are MISSING at candidate, and every one is a deliberate retirement on the record:**
  - F97's commit 83185644 (addendum 817) retired the scorecard workbook, and with it `reconcile_authorities` and the grey writer's boundary class: `tests/test_tester_intake.py`'s TestReconciliation (3) and `tests/test_grey_writer.py`'s TestBoundary (5);
  - F14's ruled venue calendars (addenda 768 and 800) registered three venues that a `tests/test_bar_completeness.py` parameter listed as unregistered (3).

  The ruled rule counts a vanished test as a regression on purpose, so a deliberate retirement reads FAIL until a person adopts with `--interim` and names it. That is the rule working, recorded here as its first measured cost.
- **One is a real regression, in this session's own fourth fold.** `tests/test_health_nightly_smoke.py` failed on both tries at candidate: `git_env.private_clone` refused a release ("is not a git working tree"), because a release is a non-git export. The nightly smoke test and the health benchmark could not run from a release, which is where the standing loops run. The base passed only because its older code borrowed the live repository's git directory, the CL-358 incident itself. Fixed before the fold: a release's stamp names its repository and commit, and the copy clones that repository at THAT commit. Plant: `tests/test_git_env.py` `test_a_private_clone_of_a_release_reads_its_commit_from_the_stamp`, RED before the fix with the same message.

**Agreement, as of this section:** the real run agrees with the sealed runs on the noise (0) and on the blind spot's order of magnitude. Its one real regression was a defect the gate exists to catch, found by the gate's first run.
