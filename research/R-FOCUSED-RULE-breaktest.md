# R-FOCUSED-RULE: break test of the focused-test rule (ledger 20690e1e; FIX_DRILL dated rule 3b1e0c61)

Session A1, 2026-11-13, worktree wt-A1. Asked by amos-assistant on Hussain's "do it", because the rule went
live before being break-tested. Research only: nothing is built here.

**The rule under test.** Before landing, a builder runs only its own new and changed tests, its gate and
plants, and `test_select.direct` of each changed path. The close (`handoff_check.select_tests`: the closure
plus the CL-677 folder scanners) stays the full gate.

## 1. Pre-registration (written and committed BEFORE the attribution below is computed)

**What had been seen before this was written:** the record formats, the number of close runs (82), how many
carry a red-cause label (22), and that 25 runs have a failing test line and 27 a failing gate line. No run had
been attributed to its fold, and no focused set had been computed.

**The unit.** One close run in `data/governance/close_runs`.

**A MISS.** A red the close found that:
- (i) is the fold's OWN regression: red at the fold's head, and introduced by the fold's own commits,
  read from the run's own words ("FOLD: GREEN->RED", red-cause OWN), or, where the run carries no label,
  green at the fold's base on re-run;
- (ii) is NOT in the focused set computed from the fold's own changed paths at its base: its new and changed
  tests, the gates it changed, and `test_select.direct` of each changed path.

A red owned by another fault, another session's lines (PEER) or the environment (ENV) is not a miss. It is
counted separately, under (c) below.

**The miss rate.** Close runs with at least one miss, over close runs that reached their test and gate
checks.

**THE THRESHOLD, fixed now:**
- The miss rate is MATERIAL when the lower end of its Wilson 95% interval is at least **5%**. A miss in 1 build
  in 20 is too many for a gate that is the only full check.
- The miss rate is a CONCERN, reported but not acted on alone, when the point estimate is at least **15%** and
  the interval is too wide to call material.
- Basis, chosen a priori: the close's NOT CLOSED rate today is the comparison, and 5% is a third of the
  smallest NOT CLOSED rate a slow queue tolerates without visible backlog. This is a judgement, stated as
  such.

**THE DECISION, fixed now:**
1. Not material: **KEEP** the rule as it is.
2. Material, and at least two thirds of the misses fall in ONE named set that is cheap to run (for example
   the CL-677 folder scanners): **ADD that set** to the focused set.
3. Material and dispersed: **ADJUST** to the closure set for changes to shared infrastructure only (files
   imported by more than a stated number of test files), and focused otherwise.

**Also measured, not part of the decision:**
- (b) the extra close load from misses: misses times the median close duration;
- (c) how often a landed red reached a peer's close before its owner's close reported (PEER labels and "another
  OPEN fault owns" lines);
- the time saved per build: closure-set duration against focused-set duration.

## 2. Results (computed after section 1 was committed at 474494a1)

### 2.1 The replay

- **Source:** every close run in `data/governance/close_runs` that has a submission in `close_queue.jsonl`:
  73 runs, 2026-11-06 to 2026-11-12. 68 reached their test and gate checks: 36 CLOSED, 32 NOT CLOSED. 5 were
  incomplete.
- **Each fold's changed paths:** read from the commits naming its cluster in the 4 days before its close,
  up to the head it was pinned at.
- **Its focused set:** its changed tests, plus `test_select.direct` of its changed code, on today's index.
  Stated limit: today's index, not the index at each base.
- **Every failing test outside the focused set** (25 of them) was PROBED with the estate's own clean-worktree
  probe (`red_cause_probe.default_probe`):
  - at the fold's head;
  - at the parent of its first commit;
  - then at each of its own commits in order, until the one that turned it red.
- **Gates** were attributed from the close's own per-commit marker ("FOLD: <sha> GREEN->RED").

### 2.2 The fold's own reds outside its focused set (the pre-registered MISS)

| Close | Red | Turned red by | Would the OLD closure set have caught it? | Would the folder scanners? |
|---|---|---|---|---|
| F140-20261110T010958Z-13 | gate `scripts/mc_cl554_suite_time.py` | F140's 9b48c0b8 | no (gates were never in the pre-landing run) | no |
| F142-20261112T103508Z-73 | gates `mc_cl584_one_point_station.py` and `mc_f102_averaged_trading.py` | F142's 0e571f0d | no | no |
| F155-20261111T154622Z-49 | `tests/test_health_benchmark.py` | F155's bc971918, a fold that changed `id_registry.py` and a test, while the census reads the vault | no | no |
| F22-20261111T205801Z-67 | `tests/test_git_env_census.py` | F22's c86d3ad1 | no | **yes** |

- **Pre-registered miss rate: 4 of 68 closes, 5.9%, Wilson 95% [2.3%, 14.2%].** The lower bound is under 5%
  and the point estimate under 15%, so by the rule fixed in section 1 it is **NOT MATERIAL and not a
  concern.**
- **The rule CHANGE's own miss rate, focused against the old closure set: 0 of 68, Wilson 95% [0.0%, 5.3%].**
  None of the four would have been caught before landing under the old rule either. The gates were never in a
  builder's pre-landing run, and the two tests were outside the closure set.

### 2.3 Every other out-of-focus red was not the fold's

Of the 25 probed failing tests:
- 2 were the fold's own (above);
- 3 were red before the fold started;
- 1 fold had no own commits in the window;
- 3 did not reproduce in a clean worktree (live state or flake);
- **16 were turned red by another session's commit** (examples: b8eacb1c, 8eb2bd46, a8334b7c, a7123a7b,
  74b4e29d), landed while the old closure rule was in force.

Four failing tests fell INSIDE their fold's focused set, so focused would have caught them whoever caused
them. One was F153's own (`test_cl395_void_reach.py`, labelled OWN by the close).

### 2.4 The named failure modes

- **(a) The folder-scanner census tests surface late: REAL, SMALL.**
  - One of 68 closes (F22) had an own red that only the scanners would have found: 1.5%, Wilson [0.3%, 7.9%].
  - Adding the scanners to the focused set costs a median of **35 extra test files and about 25 serial
    minutes on every build** (p90 29). That is about 1,700 serial minutes across 68 builds to save one
    resubmit.
  - It is also NOT new: the old closure set did not include them either.
- **(b) More close failures mean more resubmits: NO INCREASE MEASURED.**
  - Each resubmit costs a median close run of **89 minutes** of a gate slot, plus a median queue wait of
    **187 minutes** before it starts (68 runs, 70 waits), so about 4.5 hours of the owner's wall time.
  - The upper bound on the rule's added misses is 5.3% of builds. That is at most about 5 minutes of gate time
    per build in expectation (0.053 x 89).
- **(c) A landed red is taken by peers before its owner's close reports: THE LARGEST COST, and NOT caused by
  the focused rule.**
  - **28 of 32 NOT CLOSED runs** failed only on reds that were not their own.
  - Every red attributed to a peer in this replay landed while builders were still running the full closure
    set before landing. The closure set did not stop them, because the reds were in census tests outside
    every closure.
- **(d) Also shown by the replay:**
  - The focused set is not small. Its median is **71 serial test-minutes** (p75 87), because a few slow files
    sit one import step from widely imported governance modules (the done-index rebuilds, CL-698). The
    closure's median is 189.
  - Three of the four own misses came from GATES, which no pre-landing rule covers. The gates are where the
    misses are, not the tests.

### 2.5 Time saved

**About 113 serial test-minutes per build** at the median: 189 for the closure set against 71 for the focused
set. Measured from `data/governance/test_durations.jsonl`, the newest duration per file, over the 66 folds
with code changes. Every closure file had a measured duration.

## 3. Decision, by the pre-registered rule

- **KEEP the focused rule as it is.**
- The pre-registered miss rate is not material (5.9%, lower bound 2.3%).
- The rule change's own miss rate is 0 of 68.
- No named set carries two thirds of the misses: the folder scanners carry 1 of 4.

**Two things the replay points at, outside this decision, for amos-assistant to route:**
1. **The misses are in GATES.** A builder could run the gates whose import closure reaches its changed
   files, the selection the close already makes (`handoff_check`'s gate selection), before landing. Not
   measured here, and it would need its own break test.
2. **The close failures are mostly OTHER sessions' census reds (28 of 32 NOT CLOSED).** That is where close
   load goes, and it is independent of this rule.

## 4. Break test of this replay itself

- **Reused data:** the pre-registration was written after seeing the aggregate counts, as section 1 says, and
  before any attribution.
- **Today's index for old folds:** a test renamed since could be mis-placed. The folds are 1 to 7 days old.
- **A fold's commits read by its cluster number in the message:** a fold commit without that number is
  missed, which would undercount its changed paths and so OVERCOUNT misses. That direction is conservative.
- **The probe at a commit runs over the vault as of the close.** A red that depended on the vault's state at
  another time reads as not reproduced, which is how 3 of 25 read.
- **Small N:** 68 closes and 4 misses. The interval is stated beside every rate.
