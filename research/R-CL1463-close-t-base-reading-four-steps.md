# R-CL1463-1 — the close's T check has no base reading

F347-CLOSE-T-BASE-READING, row CL-1463. Session A12, worktree wt-A12,
2026-12-22. Four steps, one commit each. Researched at 9fbd3b36.

**Four-step: step 1 of 4**

**Why this note exists.** CL-1463 was split out of CL-1223 (F257, session A9,
vault 23fbe81, `Residual: CL-1463`). Its own ruling cell: *"YES — re-opens
R-F91-7 (RATIFIED) and CL-706's terms; four steps to READY, then ask through
amos-assistant; never built provisionally"*. The dispatcher handed it to A12 on
2026-12-22 (batch B-2026-12-22) with the standing ruling-held text, *"build the
recommendation PROVISIONAL ... only a kept kind waits at the ask"*. The two
disagree. By R4 clause (a) that disagreement is itself a finding: it is put to
amos-assistant with this note, and nothing is built until it is answered.

## The question

The code, `adaptive_apex/governance/handoff_check.py` `_judge_reds`: *"R-F91-7
(RATIFIED, E0-E6): each red is excused only by an OPEN fault row that passes
`judge_excuse`"*. `_check_tests` fails T on every red at the run's head that
`_judge_reds` leaves unowned. G, by contrast (CL-421, RULED at addendum 937):
*"RED on both is NAMED with its fault id and never blocks; RED on the fold and
GREEN on the base blocks the close as the fold's own regression."*

**The question for Hussain:** should T go on failing a close on every red no
exact-node OPEN row owns (R-F91-7, as ratified), or should T, like G, read
where a red stood before and after the fold, and block only on a red the fold
is the cause of?

Not in question: R-F91-7's exact-node excuse itself (kept in every option),
red_cause's labels (CL-599, never a verdict), CL-1457's door drafts (F74),
CL-946's batched close (shadow, gates only).

## 1. Step 1 — each option broken alone on the stores

### Route (R4)

Defect claim, with its file and quote: `adaptive_apex/governance/handoff_check.py`
`_check_tests` returns *"N failing test(s) of this cluster's selection"* for
every red `_judge_reds` leaves unowned. Step 1 (our own data) answered:
`data/governance/close_queue.jsonl` in the live tree, read by
`research/measure_cl1223_close_yield.py` and this note's
`research/measure_cl1463_base_reading.py`. Step 2 (the failing thing's own
docstring) bounds it: `red_cause.py` says *"A rule that excused a red because
it is 'red at HEAD as well' would have passed F142 wrongly"* (F142's own VAULT
row turned the red), so any base reading must hold the vault at the base too.
Step 6 (the ledger): R-F91-7 RATIFIED 2026-10-19 under addendum 785
(*"A red that no row names ... still fails"*, `research/R-F91-session-accountability.md`);
CL-861 FIXED 2026-11-19 (addendum 1341): every run starts at the working-line
tip.

### What exists (S3)

`tools/capability_inventory.py --check` on "base reading", "red at base",
"culprit", "rerun at head":
- `adaptive_apex/governance/red_cause.py` + `red_cause_probe.py` (CL-599): a
  per-red bisection from the hand-out day to the run's head, over code AND
  vault, in a clean `HeadWorktree`; labels OWN / PEER / ENV / UNKNOWN; at most
  `MAX_REDS = 4` reds a close; *"It never changes a verdict"*.
- `handoff_check.rerun_at_head` (CL-325): reds re-run at HEAD in a worktree;
  a red green there is dropped as LIVE_ONLY. **The one place T already drops a
  red no row owns**, on the ground that the code at HEAD is green.
- G's base reading (CL-421) and attribution by (parent, commit) pairs (CL-441).
- `adaptive_apex/governance/batch_close.py` (CL-946, SHADOW): a night's gate
  reds against the previous night; *gates only*, closes nothing.
- `adaptive_apex/governance/red_routing.py` (CL-958) and CL-1457's drafts:
  name and draft unowned standing reds for the door; excuse nothing.
- `adaptive_apex/governance/suite_lanes.py` (CL-378): the live-state manifest
  `tests/live_state_tests.json` (138 entries).

### Measured on this tree

Derived from data: the live `close_queue.jsonl` (2,536 rows),
`promotion_acts.jsonl` (42 nights, from 2026-12-07) and
`assignments/assignments.jsonl` (hand dates), read 2026-12-22 ~20:30Z.
Outputs: `research/cl1463/base_reading_since_2026-11-25.txt`,
`research/cl1463/base_reading_since_2026-12-14.txt`.

- Since 2026-11-25: 112 finished, **CLOSED 2**, NOT_CLOSED 93, DIED 16,
  REFUSED 1. 3 of 93 name an OWN red. T is the only failing check in 60.
- Since 2026-12-14 (CL-1463's own measurement date): 40 finished, **CLOSED 0**,
  NOT_CLOSED 36 (T alone 28, 1 with an OWN red). Submit to finish median 24.3
  days (p90 29.2).
- The test reds of the 60 T-only closes, by class: ENV 119 · first seen in a
  nightly only ON OR AFTER the submit 111 · in no nightly 110 · PEER 18 · red in
  a nightly BEFORE the hand 14 · located red at the hand-out day 5.
- Located causes over all NOT_CLOSED since 11-25: 226 "not located: over the
  4-red budget", 161 ENV, 31 over the probe budget, 11 "probe at the window's
  start could not run", 5 "already red at the window's start".
- The reds concentrate: `tests/test_health_freshness_wire.py` (two nodes) ENV
  in 28 closes each, and in **no** register row and not in the live-state
  manifest; `tests/test_cl1104_scheduled_store_writes.py::test_no_scheduled_process_gains_an_in_place_write`
  unlocated in 24 (rows CL-1104, CL-1418, CL-1475 name the file).

### The options, each broken alone

| | Option | What it would clear (upper bound: G, A, R never ran on a T-failed close) | Breaks |
|---|---|---|---|
| K | As ratified: only an exact-node OPEN row excuses; CL-1457's drafts feed the door | nothing by itself; 0 of 40 CLOSED since 12-14 | needs a row per standing red: 79 distinct ENV nodes and 143 distinct unlocated ones since 11-25; a row the closer logs is refused (LOGGER_IS_CLOSER), so no close can unblock itself |
| B | The row's own proposal, G's pattern: re-run each red at the fold's BASE; red at both is named, never blocks; green at base blocks | 3 of 60 (since 11-25), 2 of 28 (since 12-14) | the run is at the TIP (CL-861), 20+ days after the fold; a red a peer landed after the submit reads GREEN at the fold's base and so BLOCKS as "the fold's own": in 24 of 60 closes every red not cleared by B (or ENV) is one first seen after the submit |
| S | Read T at the head the session submitted (undo CL-861 for T only) | the post-submit reds (24 of 60 alone) | brings back CL-861's measured defect: reds fixed between submit and run fail the close (F125-…-200: 7 reds already fixed at HEAD); and G, A, R would read a different commit from T |
| W | Three points: re-run each red at the fold's base and at the submitted head (code and vault, clean worktree); block only a red that is red at the submitted head AND green at the base; every other red is NAMED with its reading | 29 of 60 (since 11-25), 21 of 28 (since 12-14): every red ENV, red before the hand, or first seen after the submit | two extra probes per red (about 35 s each plus the node, CL-878); excuses a red no row owns, which R-F91-7 refuses; a fold's own red turned by a VAULT edit must be read with the vault at base and head, or it passes (F142) |
| O | OWN-only: block only a red red_cause locates OWN | at most 57 of 60 | 221 reds since 11-25 were never located (over the 4-red budget); an unlocated red of the fold's own would PASS. Fails open on an unknown. **Refused here: cannot be made honest without locating every red.** |

**What the breaks say.** The row's own option B is the wrong reading for this
queue: the close does not read the fold's head, it reads the tip weeks later,
so "red at base" misses the reds that dominate the failures, which arrived
AFTER the fold. Only W separates the three times a red can begin (before the
hand, inside the fold, after the submit). ENV reds (119) are reds the code
does not have at the same commits; W reads them green at the submitted head in
a clean worktree, so they never block, by the same ground CL-325 already uses.

### Differential (step 4 of the drill)

- **D1. T reads one point in time** (the tip) and has no reading of when a red
  began. Separates from D2 by: the post-submit class (111 reds) is present in
  closes with no unowned standing red at all.
- **D2. Standing reds have no row** (CL-1457's gap, F74). Real, and K's only
  route; but a row cannot reach a red that arrived after the submit and before
  the run, which is most of them.
- **D3. The close reads a live-linked tree** (ENV: 119 reds; 67 of the ENV
  causes since 11-25 are *"red in the close's linked tree and green in an
  unlinked clean tree"*), and the live-state manifest misses
  `test_health_freshness_wire.py`. Real; a separate gap; logged through the
  door, not built here.

### Gap (R3), named

What is missing: a reading of WHEN each T red began relative to the fold
(before the hand, inside the fold, after the submit). What the system does
today in its absence: it reads one point, the tip at the run's start, and
fails the close on every red there that no exact-node row owns, whoever
caused it; red_cause measures who did, and is barred from the verdict.

### Classification (step 6)

The remedy changes the close's verdict and re-opens R-F91-7 (RATIFIED) and
the terms CL-706's per-commit record was built on. It adds no money, order,
universe or compliance path and no number in a trading decision path. By the
row's ruling cell it is Hussain's word, asked with these four steps READY.

### Pre-mortem (step 7)

Assume W was built and failed in a month. Why?
1. A fold's own red was turned by its VAULT commit and read red at base with
   the live vault: it passed (F142's case). *Answer:* both probes read the
   vault at that point's commit, as red_cause's already do.
2. A flaky red read green at the submitted head and passed. *Answer:* a red
   green at the submitted head is re-run once more there and must stay green
   (red_cause's confirming re-run).
3. The extra probes doubled the close's run time and the queue grew. *Answer:*
   measure probe seconds per red on the record before the build (CL-878's
   `Cause.seconds`); cap by count, and a red over the cap BLOCKS (fails closed),
   never passes.

FILES. `research/R-CL1463-close-t-base-reading-four-steps.md` (this note),
`research/measure_cl1463_base_reading.py`, `research/cl1463/base_reading_since_2026-11-25.txt`,
`research/cl1463/base_reading_since_2026-12-14.txt`.

## 2. Step 2 — graded sources, full text, at each break

~~**Four-step: step 1 of 4**~~ *(struck 2026-12-22: step 2 landed)*
**Four-step: step 2 of 4**

The question put to the sources: when a gate runs a change's tests on a moving tip long after the change was submitted, how do large CI systems decide whether a red is the change's, already failing, or a later commit's; and what is known of the risk of excusing reds that were already failing. Fetched and read by a research-leg agent on 2026-12-22, full text only (addendum 1833). Quotes are verbatim; the fetch tool caps a quote at about 125 characters, so some are fragments and are marked so.

| Grade | Source | Read | Bears on |
|---|---|---|---|
| A | Henderson, Dorward, Nickell, Johnston, Kondareddy, "Flake Aware Culprit Finding", ICST 2023 Industry Track (Google), https://hackthology.com/flake-aware-culprit-finding.html | full text, sections 1-7 | attribution as a search; flakes |
| A | Habchi, Haben, Papadakis, Cordy, Le Traon, "A Qualitative Study on the Sources, Impacts, and Mitigation Strategies of Flaky Tests", arXiv 2112.04919 (interviews), https://ar5iv.labs.arxiv.org/html/2112.04919 | full text | AGAINST: reruns and quarantine hide faults |
| E | Haben, Habchi, Papadakis, Cordy, Le Traon, "The Importance of Discerning Flaky from Fault-triggering Test Failures: A Case Study on the Chromium CI", arXiv 2302.10594, https://ar5iv.labs.arxiv.org/html/2302.10594 | full text | AGAINST: excusing by history drops real regressions |
| B | Machalica, Samylkin, Porth, Chandra, "Predictive Test Selection", arXiv 1810.05286, https://ar5iv.labs.arxiv.org/html/1810.05286 (Meta measuring its own CI; Meta sells no CI product, its interest is its own engineering cost) | full text | known-green base |
| B | Machalica et al., "Probabilistic flakiness", Engineering at Meta, 2020-12-10, https://engineering.fb.com/2020/12/10/developer-tools/probabilistic-flakiness/ (self-published; same interest) | full text | a pass is evidence, a fail a hint |
| C | Chromium `recipes/recipe_modules/chromium_tests/steps.py`, HEAD, https://chromium.googlesource.com/chromium/tools/build/+/HEAD/recipes/recipe_modules/chromium_tests/steps.py (the vendor's own tool specification; measures nothing) | first 100,000 of 120,152 characters | the closest real practice: with and without the patch at the same tip |
| C | GitLab Docs, "Unit test reports", https://docs.gitlab.com/ci/testing/unit_test_reports/ (GitLab sells the feature) | full text | baseline categories |
| C | Maeda, GitLab blog, 2019-09-11, https://about.gitlab.com/blog/how-to-avoid-broken-master-with-pipelines-for-merge-requests (marketing for a GitLab feature) | full text | stale-base failure mode |

NOT USED: no full text could be read this run (abstract or metadata only, or the fetch failed). Memon et al. 2017 ICSE-SEIP (doi 10.1109/ICSE-SEIP.2017.16); Parry et al. TOSEM 31(1) (doi 10.1145/3476105); Luo et al. FSE 2014; Lam et al. ICSE 2020; Ananthanarayanan et al. EuroSys 2019 (doi 10.1145/3302424.3303970); Najafi, Rigby, Shang FSE 2019; Ziftci and Reardon ICSE-SEIP 2017; Lampel et al. FSE 2021; Micco 2016 (Google Testing Blog); the GitLab handbook's broken-master section. Each is abstract only — NOT USED. If any is wanted, it is asked of amos-assistant (addendum 1833).

### Quotes, with what each does and does not establish

**Henderson et al. 2023 (A).**
> "Figuring out which version introduced the breakage is called culprit finding."

> "Approximately 60% of the items had a culprit version and 40% did not (as these were caused by a flaky failure)."

> ~~"At Google we consider the passing status of a test to be 100% reliable."~~ *(struck 2026-12-22: the raw text goes on, so the period was not the source's:)* "At Google we consider the passing status of a test to be 100% reliable" (fragment; the sentence continues "and therefore version (a) cannot be a ...")

Establishes: Google attributes a red by SEARCHING between a last pass and a first fail, and treats a pass as reliable and a fail as noisy; 40% of its ~13,600 evaluated breakages had no culprit. Does not establish: anything about reds already red at a change's base; it does not discuss excusing them. Bears on B, W and O: a single extra run is not a reading of a flaky red (pre-mortem 2).

**Habchi et al. (A, interviews), against.**
> "with reruns, you do not understand the issue and you can ignore actual problems"

> "developers lose trust in test suites, disregard their signals and integrate features containing real failures" (fragment)

Establishes: practitioners report that reruns and quarantine let real failures through. Does not establish: a rate.

**Haben et al. (E, Chromium data), against.**
> "Flaky tests have a strong fault-triggering capability, i.e., more than 1/3 of all regression faults are triggered by a test that exhibits flaky behaviour at some point in time."

> "Nonetheless, 1,768 (76.2%) out of the 2,320 fault-triggering failures are mislabeled as flaky."

Establishes: on Chromium, excusing a red because of the test's history drops real regressions (over a third of regression faults come through such tests). The 76.2% is the error of flakiness CLASSIFIERS, not of a rerun-at-base rule, and is not read as one. Bears on every option that excuses: an excuse must rest on a reading at a stated commit, never on the test's past.

**Machalica et al., Meta (B).**
> "which guarantees reported test failures to indicate diff introducing a regression." (fragment; the patch is first rebased onto a master "known to pass all automated tests")

> "Tickets are created for failing tests, which are then triaged either to their respective owners or authors of breaking changes."

Establishes: Meta avoids the attribution question by testing on a known-green base, and routes the leaks of periodic full runs to owners by ticket. Does not cover: a base that moves for weeks. Bears on K: its ticket route is CL-1457's drafts; on a red base no change can be tested clean.

**Meta blog (B).**
> "A passing test indicates the absence of corresponding regression, while a failure is merely a hint to run the test again."

**Chromium recipe (C, the vendor's own specification): the closest practice to this question.**
> "Tests that fail in 'without patch' should be ignored, since they're failing without the CL patched in." (fragment)

> "when a 'without patch' test fails with a different status, don't ignore it." (fragment)

Establishes: Chromium excuses a red by re-running it at the SAME tip with the change REMOVED, and only when the without-patch run fails the same way. It never compares against the change's old base. Does not establish: a measured miss rate.

**GitLab Docs (C).**
> "Existing failures: Tests that failed on both branches."

Establishes: a red on both the change's branch and the target's baseline is reported as an existing failure; whether it may merge is set elsewhere (not reached).

### What the sources say against the step-1 options

- **None of the practices read compares a change against a base weeks older than the tip** (B, W). Chromium reads with and without the patch at the same tip; GitLab reads a baseline on the target near merge; Meta tests on a known-green base; Google searches last-pass to first-fail. A base weeks old is exactly what option B reads, and what the step-1 measurement found fails.
- **A new option the sources supply, not in step 1: X, the red at the tip without the fold.** Re-run each red at the tip with the fold's own commits reverted (code AND vault, F142), in a clean unlinked worktree; red there with the same failure is not the fold's and is named; green there blocks. It reads PRE and POST reds in one probe at the commit the close actually reads, which is what B and W approximate with older points. To be broken in step 3: a fold that does not revert cleanly on the tip, and the same-status condition.
- **Against every excusing option** (Haben, Habchi): an excuse must rest on a reading at a stated commit, with the same failure, never on a test's history or on one green re-run. W's 10.7% flaky pass in the dev run (seeds 1-3, declared dev and not counted) is this warning measured on our own model.
- **For K's route** (Meta): reds that leak are routed to owners by ticket. That is CL-1457's drafts. It does not make a close on a red tip closable.

### Reconciliation (step 9 of the drill)

Code (what runs): T reads the tip once and drops only a red green on one re-run at HEAD (CL-325). Vault (what was ruled): R-F91-7 RATIFIED; G's base reading RULED (937); CL-861 moved every run to the tip. Research (what is known): attribution is read at the commit under test, with and without the change (Chromium) or by a search (Google); no practice reads a weeks-old base. **Where they disagree, and why:** G's ruled base reading was designed when a close ran at the fold's own head (before CL-861). CL-861 moved the run to the tip without moving G's base, so "red at base" stopped meaning "older than the fold". That is a ruled design whose premise later work moved (an overturned assumption, addendum 411 cause 3). It is named here for the ask, and not changed here (R3: nothing about a ruled check is changed in the act of a build).

## 3. Step 3 — refine, and the recommendation

~~**Four-step: step 2 of 4**~~ *(struck 2026-12-22: step 3 landed)*
**Four-step: step 3 of 4**

### X, the sources' option, broken on our stores

Measured with `research/measure_cl1463_revert_on_tip.py` (read-only: `git merge-tree --write-tree` and dangling `commit-tree` objects, no ref, index or file touched), over the 28 T-only NOT_CLOSED closes since 2026-12-14. Output: `research/cl1463/revert_on_tip_since_2026-12-14.txt`. **0 of 28 folds revert cleanly on the tip their close read.** The first conflict comes after 0 to 13 of the fold's commits. By `handoff_check.fold_commits`' own rule (the session's `Commit-Session` commits since the hand), a fold is 29 to 375 commits, because one session builds many hands between a hand and its close. Chromium's practice assumes a patch that can be removed. Ours cannot, so X is **refused: it cannot be made honest here.**

### The comparator corrected

Step 1 named K (as ratified) as today's policy. Today's code is K plus CL-325: each red is re-run once at HEAD, and a red green there is dropped as LIVE_ONLY with no row. Call that **K325**. It already excuses a red on one green re-run, which Habchi et al. warn against. Every option below is compared with K325, not with a K that never runs.

### W refined (W3)

W3 refines W against the sources (Chromium's same-failure rule; Habchi and Haben against excusing on one re-run) and the pre-mortem:
1. Each unexcused red (R-F91-7 is applied first and unchanged) is re-run at the **base**: the code at the fold's hand, with the vault at that commit (F142), in a clean UNLINKED worktree. If it is red there with the same failure reason, it is **named as older than the fold**, never blocking.
2. Otherwise it is re-run at the **submitted head** (the `at_head` the session submitted, vault at the submit), clean and unlinked. Red there **blocks**.
3. If it is green there, it is re-run there once more. Red on that re-run **blocks**. Green twice means it is **named as arrived after the submit**, never blocking.
4. A close with more reds than red_cause's existing cap (`MAX_REDS = 4`, reused so that no new number enters) **blocks: it fails closed**, as today.
5. Every named red is carried on the verdict and passed to CL-1457's draft route. Nothing is excused silently.

What W3 does that the check does not require: it names WHEN each red began (before the hand, inside the fold, after the submit) on the close's verdict. That is the evidence an owner needs, and red_cause today records it only as a label that is barred from the verdict.

### Dev run of the gate under construction

Seeds 1-3, declared dev and not counted. Fresh seeds are pre-registered in step 4. The model is `scripts/mc_cl1463_t_three_point.py`, which is committed alone after the pre-registration. Rates are over seeded closes with a known origin per red:

| Policy | false pass (a close with an own red that passes) | false block (a close with no own red that blocks) |
|---|---|---|
| K | 0.000 | 1.000 |
| K325 (today) | 0.006 | 1.000 |
| B (the row's own) | 0.020 | 0.787 |
| W | 0.115 | 0.000 |
| W3 | 0.045 | 0.277 |
| O | 0.237 | 0.000 |

The flaky own red is where W3's false passes come from: a red that fails a fraction q of runs and reads green twice at the submitted head, (1-q)^2 per red. The false blocks all come from the cap.

### Break-test (step 14), on W3

- **Reused holdout:** the 28 and 60 closes are the description; the gate is judged on fresh seeds, and its world shares are frozen from step 1's counts before any scored run.
- **Hindsight labels:** a record red's origin is not known. The live record is used only for shares and upper bounds, and every rate is from seeded worlds with known truth.
- **Small N per cell:** OWN reds are 3 of 93 closes in the record. The false-pass rate is a MODEL figure, and the model's flaky share (5%) is chosen a priori, not measured. Stated as such.
- **Uncounted trials:** policies tried in development: K, K325, B, W, W2, W3, O, plus X on the stores. All seven model policies are counted in step 4.
- **Cost differences:** two to three extra probes per red, measured at 156 s median per probe (p90 4,327 s; `research/cl1463/probe_cost_since_2026-11-25.txt`). With at most 4 reds (the cap), that is at most 12 probes, about 31 minutes at the median per close.
- **A settled ruling it re-opens: YES.** It re-opens R-F91-7 (a red no row names still fails). It also bears on CL-706's terms, and on G's ruled base reading, whose premise CL-861 moved (step 2, Reconciliation). This is why it is an ask.
- **An existing module it duplicates:** none. It reuses red_cause's probe (`HeadWorktree` at a code commit over a saved vault) and its cap; it adds a decision red_cause is barred from.

### The recommendation

**Recommend W3, as an ask of Hussain, not a build.** The trade it puts to him, on the model:
- Today (K325) blocks every close that carries a red it did not cause: 0 of 40 CLOSED since 12-14.
- W3 blocks 28% of such closes, all at the cap, and passes about 4.5% of closes that carry a flaky red of their own.

No practice read reads a weeks-old base. W3 reads two points the close already has (the hand and the submitted head), with Chromium's same-failure rule and a second re-run where K325 does one.

If he declines W3, the fallback is **K325 kept**, with CL-1457's drafts as the only route. That leaves today's yield unchanged, which is the finding.

**A second question for him, apart from this one:** G's ruled base reading assumed a close runs at the fold's head. CL-861 moved runs to the tip. This note names the moved premise and builds nothing on it.

## 4. Step 4 — pre-registration (committed alone, before the gate is committed)

**Four-step: step 4 of 4, pre-registration.**

**The gate:** `scripts/mc_cl1463_t_three_point.py`, R24 literal `"R-CL1463-1"`. It is committed alone, in its own commit after this one, and is not edited before the results. It holds the seven policies of step 3 (K, K325, B, W, W2, W3, O) exactly as described there, and the world model of its docstring. World shares are frozen from step 1's counts: OWN_CODE 0.03, OWN_VAULT 0.01, PRE 0.20, POST 0.38, ENV 0.33, FLAKY_OWN 0.05, jittered ×U(0.5, 1.5) per world. Reds per close are drawn from (1, 2, 3, 4, 4, 5, 8, 14), shaped a priori on the measured median of 4 and p90 of 14. q ~ U(0.2, 0.9). The cap is MAX_REDS = 4.

**Runs:** `--plants`, then `--seeds 101-140 --worlds 50 --closes 40` (the fixed seed range), then `--seeds 201-240 --worlds 50 --closes 40` (the fresh range). Seeds 1-3 were dev and are not counted.

**Plants, each RED for the policy named and GREEN for its twin (all must hold, or the gate is RED):**
- P1 a close with one OWN_VAULT red (F142): B passes it (wrong), W3 blocks it.
- P2 a close with one POST red: B blocks it, W3 passes it.
- P3 a close with one PRE red: K325 blocks it, W3 passes it.
- P4 a close with one OWN_CODE red: every policy blocks it (W3 included).
- P5 a close with six PRE reds (over the cap): W3 blocks it (fails closed).
- P6 a close with one ENV red: K325 blocks it, W3 passes it.

**Criteria for "the recommendation holds"** (chosen a priori in this section, after the dev run of seeds 1-3; that order is stated, not hidden). Each must hold on BOTH seed ranges:
- H1: W3's false-block rate is ≤ 0.40 and at least 0.50 below K325's.
- H2: W3's false-pass rate is ≤ 0.08.
- H3: W3's false-pass rate is ≤ W's (the refinement is no worse than what it refines).

**Verdict:** GREEN if every plant and H1-H3 hold on both ranges, else RED with each failing clause named. A GREEN does not adopt anything. It states that step 3's recommendation holds on the model, for the ask. The decision is Hussain's (R-F91-7 RATIFIED).

**Results** go in their own section, citing this pre-registration's commit.

## 5. Step 4 — results, against the pre-registration 28d8d348

~~**Four-step: step 3 of 4**~~ *(struck 2026-12-22: step 4 results landed)*

The gate is `scripts/mc_cl1463_t_three_point.py` at be78e56d, committed alone after the pre-registration 28d8d348 and not edited since. Its records are in `artifacts/mc_cl1463_t_three_point/`: `plants.json`, `seeds_101_140.json`, `seeds_201_240.json`.

**Plants:** P1 to P6 all hold. That is GREEN. B passes F142's vault-turned red and W3 blocks it. B blocks a post-submit red and W3 names it. K325 blocks a pre-existing red and an ENV red, and W3 names both. Every policy blocks an own code red. W3 blocks six reds over the cap.

| Policy | false pass, 101-140 | false block, 101-140 | false pass, 201-240 | false block, 201-240 |
|---|---|---|---|---|
| K | 0.000 | 1.000 | 0.000 | 1.000 |
| K325 (today) | 0.008 | 1.000 | 0.009 | 1.000 |
| B (the row's own) | 0.018 | 0.764 | 0.019 | 0.763 |
| W | 0.103 | 0.000 | 0.102 | 0.000 |
| W2 | 0.133 | 0.000 | 0.134 | 0.000 |
| **W3** | **0.049** | **0.260** | **0.052** | **0.260** |
| O | 0.244 | 0.000 | 0.245 | 0.000 |

**Criteria:** H1 holds on both ranges (0.260 ≤ 0.40, and 0.74 below K325). H2 holds (0.049 and 0.052 ≤ 0.08). H3 holds (≤ W's 0.103 and 0.102). **VERDICT GREEN on both ranges.** Trials counted: seven policies, two seed ranges and the plants. The dev seeds 1-3 were not counted.

**What this establishes, and what it does not.** On the model, W3 frees about three in four of the closes that today block on reds they did not cause. It costs about one close in twenty, among those carrying a flaky red of their own, passing that red. The flaky share (5%) and q's range are chosen a priori and are not measured. The record has 3 OWN reds in 93 closes, too few to measure them. The pass rate is therefore a model figure, and that limit goes to Hussain with it.

**The ask, READY for amos-assistant (R-CL1463-1):** adopt W3 for the close's T check, or keep K325. W3 re-opens R-F91-7 (RATIFIED, addendum 785) and bears on CL-706's terms. Nothing is built until he rules.

*Dated note, 2026-12-22 ~21:10Z (session A12, at amos-assistant's hand check under FIX_DRILL's 2026-12-22 rule):* **every step-2 source was re-fetched RAW and every quote checked verbatim.** Step 2's agent read summaries, and the refetch record (7eb922cc) read none of the eight verbatim. Each page was fetched with curl into an empty scratch folder, stripped of tags (Chromium's file is base64 from `?format=TEXT`, decoded), whitespace-normalised and checked by `research/verify_cl1463_verbatim.py`. The output is `research/cl1463/verbatim_check_2026-12-22.json`. Raw bytes, sha256 prefix:

| Source | URL fetched | sha256 (raw) | Quotes verbatim |
|---|---|---|---|
| S01 Henderson et al. 2023 | https://hackthology.com/flake-aware-culprit-finding.html | a8782924ed62c2cf | 3 of 3: "culprit finding." has a tag before its period; the "100% reliable" sentence continues in the source, so that quote is a fragment, corrected above |
| S02 Habchi et al. | https://ar5iv.labs.arxiv.org/html/2112.04919 | e556e0216c5c06fc | 2 of 2 |
| S03 Haben et al. | https://ar5iv.labs.arxiv.org/html/2302.10594 | dc7dc43fd4c6fcbb | 2 of 2: "1/3" is MathML on the page (`1 / 3 
icefrac{{1}}{{3}}`), the words around it are exact |
| S04 Machalica et al. | https://ar5iv.labs.arxiv.org/html/1810.05286 | a2609e53bb3c2eaf | 2 of 2 |
| S05 Meta blog | https://engineering.fb.com/2020/12/10/developer-tools/probabilistic-flakiness/ | 6da95d4c60a89a26 | 1 of 1 |
| S06 Chromium steps.py | https://chromium.googlesource.com/chromium/tools/build/+/HEAD/recipes/recipe_modules/chromium_tests/steps.py?format=TEXT | 45feb59ad03890c6 (decoded: 134,563 characters, read whole) | 2 of 2 |
| S07 GitLab Docs | https://docs.gitlab.com/ci/testing/unit_test_reports/ | e405305908d078e4 | 1 of 1 |
| S08 GitLab blog | https://about.gitlab.com/blog/how-to-avoid-broken-master-with-pipelines-for-merge-requests/ | f55fb803ee5db21d | no quote in the note; the step-2 reading is confirmed in the raw text: "it ran on a source (feature) branch which could be based on an outdated version of master" and "pipelines run on merge commits, instead of source branches, before the actual merge happens" |

**The last 20,152 characters of Chromium's file, read now.** They hold the Skylab suite's run. Its without-patch pass re-runs exactly the with-patch failures (`runtime_override_tests = [... for t in failures]` under `if suffix == 'without patch'`), and is never retried (`runtime_no_retry=is_without_patch`). This agrees with step 2's reading: Chromium excuses a red by re-running it at the same tip without the patch. Nothing in the tail changes step 3's recommendation. X stays refused on our stores (0 of 28 folds revert cleanly), whatever Chromium does with its own.

No figure, rate or recommendation in steps 3 and 4 moves. The one correction is the S01 quote's ending, struck above.

## 6. The build (F347 hand #3, session A12, 2026-12-23): W3 as RULED

*R-CL1463-1 RULED by Hussain, 2026-12-23, "yes", ledger addendum 1905 (02db3b6a): W3, steps (1) to (5) as section 3 states them. G's base reading against CL-861 is NOT ruled and nothing here builds on it.*

**The gap (R3), as built.** T read one point in time, the tip (CL-861), and failed a close on every red no exact-node OPEN row owns. Nothing read when a red began. **What the mechanism does that the check does not require:** it names on the verdict when each red began (older than the fold, or arrived after the submit), with the reading that says so, and prints each as a `NAMED RED` line the close queue keeps (`finished` row `named`), where CL-1457's drafter counts it as a close's reading of a standing red (`tools/standing_drafts.py` `close_reads`).

**Where each step lives.**
- (1)-(4): `adaptive_apex/governance/t_three_point.py` `judge` (pure). Same failure = pytest's reason equal after `normalise` masks only the tree roots and object addresses; an unrecorded reason is never the same. Cap = `red_cause.MAX_REDS` (4), reused.
- The two points: `red_cause_probe.three_points`. Base = the newest first-parent code and vault commits before the hand-out day (the window start `close_causes` already reads). Submitted head = the commit the SESSION submitted (`close_queue.submitted_point`: the original `submitted` row's `at_head`, never a `repinned` tip, and for a ruled re-run the original's), with the vault's newest commit before the submit's instant.
- The probe: `red_cause_probe.reason_probe`, a clean UNLINKED worktree (`HeadWorktree(link=False)`) over a committed vault copy at the point's vault commit; ABSENT when the commit lacks the node (CL-1348).
- The wiring: `handoff_check._check_tests` calls `_three_point` after `_judge_reds` on both of T's paths (the HEAD-worktree path and the CL-325 path); R-F91-7 is applied first and unchanged. `verify(submitted_at=, submitted_t=)` builds `default_three_point`; without a submitted head (a close off the queue, a planted run) T reads exactly as before. `tools/handoff_check.py --submitted-at/--submitted-t`; `tools/close_queue.py`'s runner passes them.
- Fails closed: over the cap, an unknown submitted head, or a point that cannot be run, blocks.

**Proof.**
- `tests/test_cl1463_t_three_point.py`: 13 collected, 13 passed. On HEAD b00d3788 (with only the new pure module added, so the reds are the wiring's): 11 failed, 2 passed (the twin, which calls `_check_tests` as every caller before W3 did, and the normaliser). Output: the scratchpad run, recorded in the addendum.
- Neighbours on the synced tree (b0067bbba plus this build): `test_cl1463_t_three_point`, `test_cl1563_noted_reader_line`, `test_f91_session_accountability`, `test_cl891_close_phase_split`: 161 collected, 161 passed.
- Focused: `research/cl1463/focused_build.txt`.

### Break test F347-CLOSE-T-BASE-READING#1
- attack the check's own claim :: `research/cl1463/break_test_w3_sweep2_out.txt` (W3's claim "a red not older than the fold passes only green twice or absent at the submitted head; every red is named or blocks; over the cap all block", attacked on 80,000 seeded worlds over every probe state: 0 violations; the first run's 4,271-4,395 were the checker reading the probe list after judge had consumed it, kept in `research/cl1463/break_test_w3_out.txt`)
- include files I did not write :: `research/cl1463/break_test_w3_out.txt` (real `reason_probe` runs on `tests/test_cl1393_repeated_stamps.py` and `tests/test_health_freshness_wire.py` at the real base a169eae487 and submitted head b00d378894: green at both, unlinked; the latter is the file measured ENV-red in 28 closes)
- vary the world size :: `research/cl1463/break_test_w3.py` (worlds of 0 to MAX_REDS+3 reds; over the cap every red blocks and no probe is made, also `tests/test_cl1463_t_three_point.py::test_plant_more_reds_than_the_cap_block_without_a_probe`)
- try the obvious fix and show it is wrong :: `research/cl1463/break_test_w3_sweep2_out.txt` (B, base only: a red arrived after the submit blocks; one green re-run at the submitted head passes a flaky own red at q=0.3 70.2% of the time, W3's second run 49.0% = (1-q)^2)
- run it where I did not write the tests :: `research/cl1463/break_test_w3_out.txt` (three_points on the real repository and the real vault for this hand: base a169eae487 / vault a1ef58d21f, submit b00d378894 / vault 01a0f1b315; the probe on the real tree, not a stub)
- reproduce on the unchanged code first :: `tests/test_cl1463_t_three_point.py` (11 RED on HEAD b00d3788 with the pure module added, the twin green there)
- walk it on the AST, not on a string :: `research/cl1463/break_test_w3.py` (the AST of `_check_tests`: 2 calls to `_judge_reds`, 2 to `_three_point`, so no path judges reds without the three points)

**Stated limits.**
- No real red reached the probe in the break test, so the same-failure comparison on a REAL reason is proved only on planted reasons. The first live closes will be its first real reading.
- A red that fails only in the close's linked tree reads green at the unlinked submitted head and is named "arrived after the submit". That is the ENV class the ruling's trade accepted; its detail says "green twice at the submitted head", the reading, not a cause.
- The base runs the test file as it stood at the base: a test the fold changed is read in its old form there. Inherent to W3 as ruled.
- The 4.5% false-pass figure rests on the model's a-priori 5% flaky share (addendum 1905 LEFTOVERS), not on a measurement.

**Simulation leg:** scripts/mc_cl1463_t_three_point.py (the pre-registered gate of section 4, GREEN on both ranges; the build adds no figure).
