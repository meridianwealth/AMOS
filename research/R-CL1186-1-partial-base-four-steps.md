# R-CL1186-1 — may the release gate compare against a base side that ran only part of its suite? (F352-RELEASE-GATE-KEPT-KINDS, session A8, worktree wt-A8, 2026-12-24)

Four steps complete: results in section 11.

Row CL-1186 (vault `05-build/open-items.md`; audit R06, W02.03 / W02.04). Moved into F352 by A4 on
2026-12-21 as a kept kind under addendum 1798 ("live orders or money, order path": the release gate decides
which code the standing loops run). The ask is Hussain's; this note brings it READY. amos-assistant,
2026-12-24: *"Yes, start CL-1186's four steps and bring the ask when it's READY."*

## 1. Route (R4)

The claim, with its file and quote: `adaptive_apex/governance/suite_compare.py` `compare` guards an EMPTY
base only — *"if base is not None and not base: ... status=NONE ... 'nothing selected at base: nothing
measured, never PASS'"* — and builds regressions only from `suspects(base, cand)`, *"Items GREEN at base and
anything else (or absent) at candidate"*. Nothing reads how much of its own suite the base side ran.
`tools/release.py` `_gate_body` then takes `new = [x["item"] for x in compared["regressions"]]`.

1. Own cached data: the release stamps (section 6.1). Answers: the defect happened once, on the adopted
   release r20261207-0ba5bb7.
2. The docstring: `suite_compare`'s module docstring states the rule *"a side with no result file reads
   INCOMPLETE (CL-366's rule, kept)"* — a side that ran partially HAS a result file, so the rule's intent
   (a side that did not finish measures nothing) is not reached by its letter. An **unbuilt intent**.
3. Provenance and scope: CL-370 (R-CL244-12, ruled addendum 869) built the comparison; its scope names no
   partial side. Clause (b): silence is not an explanation.
4. Consumer: `cmd_adopt` refuses only `g != "PASS"` without `--interim`. A partial base whose few items
   are GREEN reads PASS (section 6.2), so a release could adopt PLAINLY on a comparison that measured almost
   nothing. The claim SURVIVES the routing.

## 2. Differential

- D1 (the row's): the comparison accepts a partial base as comparable. Evidence: section 6.2, PASS on a
  9-GREEN 10-item base with an unseen regression.
- D2: the base side ran in an export missing files (an export defect, not a comparison defect). Not
  separable on the record: the base run's raw output was in a removed temporary export (the row: *"Cause
  of the base side's 10-item collection: NOT measured"*). Whatever the cause, D1 is the mechanism that let
  it through; D2 stays a named unknown, not a premise.
- D3: the display hid it (top-level FAIL from the mc gates masked UNGATED). True (section 6.1, 0ba5bb7:
  gate FAIL, comparison UNGATED, NEW failures 0), but a display fix leaves D1's PASS path open.

## 3. Gap (R3)

Missing: any reading of whether each side ran the suite it collected. Today, in its absence, a side that
reports a fraction of its tests is compared as if whole: with no GREEN item it reads UNGATED (carried only
when no regression and no mc FAIL), with some GREEN items it reads PASS, and `NEW failures: none` is printed
either way.

## 4. Classification (drill step 6)

A release-gate verdict is the order path's gate (the code the standing loops run): a kept kind (addendum
1798), and any tolerance on a count is a NEW NUMBER in a decision path. STOP: the choice is Hussain's. No
build before his ruling.

## 5. Pre-mortem

- A rule keyed to "fewer than the base's own earlier count" refuses a healthy base because a lane's
  deselection list moved by one test (measured: 12,485 vs 12,484, section 6.1).
- A rule keyed to a ratio against the candidate refuses a healthy release that added many tests (the
  healthy ratio ran 0.84 to 0.90, section 6.1).
- A collect-only witness disagrees with the run for a reason that is not a partial run (serial lane,
  retry, an item that errors at collection), and refuses every release.
- Display only: the next partial base with some GREEN items adopts plainly.

## 6. Step 1: each option broken alone on our stores

### 6.1 The stores (census, derived from data)

Every `RELEASE.json` under `C:/dev/AdaptiveApex/releases` (18 folders), read by
`research/data/R-CL1186/stamps_census.py`, record `research/data/R-CL1186/stamps_census.txt`. Eight builds
carry a suite comparison:

| release | base | base collected | candidate collected | the base commit's OWN candidate count when it was built | comparison |
|---|---|---|---|---|---|
| r20261027-21e165f | r20261017-556c49d | 9,495 | 10,610 | none stamped (first release) | FAIL |
| r20261028-8b3c5e4 | r20261017-556c49d | 9,495 | 10,938 | none stamped | FAIL |
| r20261028-c10a975 | r20261017-556c49d | 9,495 | 10,871 | none stamped | FAIL |
| r20261029-dad8600 | r20261028-c10a975 | 10,871 | 11,134 | 10,871 | FAIL |
| r20261111-b88fad4 | r20261028-c10a975 | 10,871 | 12,484 | 10,871 | FAIL |
| r20261118-9af1181 | r20261111-b88fad4 | 12,485 | 14,871 | 12,484 | FAIL |
| r20261119-784e31a | r20261118-9af1181 | 14,871 | 15,619 | 14,871 | FAIL |
| **r20261207-0ba5bb7** | r20261118-9af1181 | **10** | 18,505 | **14,871** | **UNGATED** |
| r20261223-7f9cd1f | r20261207-0ba5bb7 | 18,505 | 20,799 | 18,505 | FAIL |

Findings: (a) in six of six healthy builds with a reference, the base side collected what that commit
collected as its own candidate, exactly in five and +1 in one; (b) the one bad base ran 10 of 14,871
(0.07%) in 64.3 s against healthy base runs of 693 to 9,909 s; (c) base/candidate ratio in healthy builds
ranged 0.840 (12,485 / 14,871) to 0.894 (9,495 / 10,610); (d) the base side's exit code was 1 in every
build, healthy or not, so the exit code separates nothing.

### 6.2 What the comparison says of a partial base, on HEAD's own function

`research/data/R-CL1186/partial_base_reads.py` (record `partial_base_reads.txt`) calls `SC.compare` at
d7ebd8760 with a candidate of 18,505 items carrying one real regression (t3):

- full base: **FAIL**, 1 regression (correct);
- 10-item base, none GREEN (0ba5bb7's shape): **UNGATED**, 0 regressions;
- 10-item base, 9 GREEN, t3 never reached: **PASS**, 0 regressions. A plain `adopt` accepts PASS.

### 6.3 The options, each broken alone

- **K0 status quo.** Breaks on 6.2: PASS on a partial base with an unseen regression.
- **K1 display only:** print the comparison's own status and both collected counts beside NEW failures.
  Breaks on 6.2 too: the verdict is still PASS and a plain adopt still takes it. Necessary, not sufficient.
- **K2 the base's own earlier count:** the base side must collect at least what its commit collected as a
  candidate, within a tolerance t. With t = 0 all six healthy builds pass (12,485 against 12,484 is one
  MORE), but that +1 shows the count drifts between builds of the same commit, so a one-test drift the
  other way would refuse a healthy base. Needs a stamped reference
  (none for the first three builds) and a number. Separates 6.1's bad build by four orders of magnitude.
- **K3 a same-call witness:** each side's reported items must equal that same side's own `--collect-only`
  count under the same argv in the same call; fewer reported reads INCOMPLETE, naming the shortfall. No
  tunable number; one collect pass per side costs 38 s wall for 21,214 items at HEAD 53fdf224
  (`research/data/R-CL1186/collect_only_head.txt`), against healthy base runs of 693 to 9,909 s. Unbroken on 6.1 so far; its
  risk is the pre-mortem's third bullet, to be broken in step 4.
- **K4 a ratio against the candidate:** base / candidate below r reads INCOMPLETE. Healthy ratios fell to
  0.840; any r is a tuned number that a large test-adding release crosses. Breaks on 6.1(c).

### 6.4 K3's own risk, planted (measured 2026-12-24, before step 2)

`research/data/R-CL1186/k3_xdist_plant/` (README carries both runs; planted files kept as `.py.txt`):

- A crashed xdist worker's item IS reported (as `error`), skipped items are reported, and a collection error
  adds one entry: JUnit held 12 entries for "11 tests collected, 1 error". So in a run that finishes, the
  report holds every collected item, and a K3 witness reads equal (the pre-mortem's third bullet does not
  fire on a crash or a skip; a collection error must be counted on both sides alike).
- Once xdist stops replacing crashed workers (`--max-worker-restart` exhausted), the rest is never reported:
  51 collected, 13 reported, exit 1, 2.67 s. That is 0ba5bb7's base signature (10 of 14,871, exit 1,
  64.3 s). It is NOT proof of that side's cause, whose output is gone (D2 stays unknown); it is proof that
  K3 separates a truncated side and that the exit code (1 in both) does not.

## 7. Step 2: sources, fetched and quoted

Read by a research leg on 2026-12-24 (one question: detecting a partial side in an item-by-item gate, and
whether it may be a baseline). Every A row was read in full at its URL; code rows were read on the default
branch, and the installed versions were checked here afterwards: pytest 9.0.3 and pytest-xdist 3.8.0
(`py -3.14 -m pip show`; `requirements-dev.txt` line 34 pins no xdist version). In 3.8.0's
`xdist/dsession.py` the default restart cap `numprocesses * 4` is present and master's
`_report_tests_not_run` is absent (checked by `inspect.getsource`, 2026-12-24).

| Grade | Source | Read | Quote (section) | Scope |
|---|---|---|---|---|
| A | pytest docs, Exit codes, https://docs.pytest.org/en/stable/reference/exit-codes.html | in full | "Exit code 1: Tests were collected and run but some of the tests failed"; "Exit code 5: No tests were collected" | says nothing of HOW MANY collected items ran: exit 1 covers a whole run and a truncated one alike (our census: exit 1 on all nine bases) |
| A | pytest `src/_pytest/main.py` `_main`, https://raw.githubusercontent.com/pytest-dev/pytest/main/src/_pytest/main.py | the functions | `if session.testsfailed: return ExitCode.TESTS_FAILED` / `elif session.testscollected == 0: return ExitCode.NO_TESTS_COLLECTED` | main branch; the exit code is decided by any failure, never by completeness |
| A | pytest-xdist docs, When tests crash, https://pytest-xdist.readthedocs.io/en/stable/crash.html | in full | "If a test crashes a worker, pytest-xdist will automatically restart that worker and report the test's failure." | silent on tests still pending once restarts run out |
| A | pytest-xdist `src/xdist/dsession.py`, https://raw.githubusercontent.com/pytest-dev/pytest-xdist/master/src/xdist/dsession.py | the functions | `result = config.option.numprocesses * 4`; `msg = f"maximum crashed workers reached: {self._max_worker_restart}"` ... `self.triggershutdown()`; master only: `not_run = [nodeid for nodeid in self._collected_ids if nodeid not in self._reported_ids]` (terminal summary) | the not-run list is terminal-only on master and absent in our 3.8.0; nothing writes it to JUnit |
| A | pytest `src/_pytest/junitxml.py` `LogXML`, https://raw.githubusercontent.com/pytest-dev/pytest/main/src/_pytest/junitxml.py | the functions | `numtests = (self.stats["passed"] + self.stats["failure"] + self.stats["skipped"] + self.stats["error"] - self.cnt_double_fail_tests)`; "We need to open new testcase in case we have failure in call and error in teardown in order to follow junit schema." | a testcase opens only for an item that REPORTED; one item can yield two testcase elements, so a witness must count distinct node ids, not elements |
| A | pytest-xdist docs, Known limitations, https://pytest-xdist.readthedocs.io/en/stable/known-limitations.html | in full | "It is not possible to have tests that differ in order or their amount across workers." | collection that varies by process (unordered parametrisation) already breaks xdist itself; a separate collect-only process is exposed to the same variation |
| A | Bazel Test Encyclopedia, https://bazel.build/reference/test-encyclopedia | in full | "In order to catch early exit, a test may create a file at the path specified by TEST_PREMATURE_EXIT_FILE" ... "it will assume that the test exited prematurely and mark it as having failed." | target-level, not case-level; completeness is detected by a positive signal, never by a tolerance |
| A | Bazel commit 797325f7, https://bazel.googlesource.com/bazel/+/797325f77839b1e141d4fe19d816ab6307ee8234 | in full | "NO_STATUS would not allow us to distinguish cancelled tests from tests that were not run in the first place." | a design statement: not-run keeps its own status, never merged into pass or fail |
| A | pytest docs, Handling test failures, https://docs.pytest.org/en/stable/how-to/failures.html (ARGUES THE OTHER WAY) | in full | "To stop the testing process after the first (N) failures:" (`-x`, `--maxfail=2`) | pytest treats a deliberately truncated run as normal, exit 1 and no completeness mark: "fewer reported than collected" is not by itself proof of a crash. It does not say such a run is a comparable baseline |
| A | Memon et al. 2017, "Taming Google-Scale Continuous Testing", ICSE-SEIP, doi 10.1109/ICSE-SEIP.2017.16 | NOT USED: PDF undecodable at both mirrors | — | — |
| A | Gligoric, Eloussi, Marinov 2015, "Practical Regression Test Selection with Dynamic File Dependencies", ISSTA (Ekstazi) | NOT USED: 404 and empty fetches; the intended other-way source (a dependency-chosen subset is safe) | — | — |
| A | Elsner et al. 2021, ISSTA (RTS in CI, "unsafe RTS") | NOT USED: fetch blocked | — | — |

**Graded leg.** Decided on the A rows read in full; nothing leaned on B or C. What they support:

1. Neither the exit code nor the JUnit `tests` count records completeness (rows 1, 2, 5). A truncated side
   leaves only the ABSENCE of items as evidence, which is what K3 reads.
2. K3 in the form the sources support: the run's REPORTED distinct node ids against that same side's
   COLLECTED node ids, by count of distinct ids (row 5: elements over-count), with the enumeration's
   process variation named (row 6). `suite_compare.outcomes_from_junit` already keys by node id, so its
   `len` is the distinct-id count.
3. Bazel's design (rows 7, 8) keeps "not run" a status of its own and detects it positively, never by a
   tolerance. No read source discusses K2's tolerance or K4's ratio: any value for either is unsourced.
4. Against: `-x`/`--maxfail` (row 9) make a short side legitimate in pytest's own terms. Our SUITE_ARGV
   passes neither (`tools/release.py` line 95), so a short side in the gate is never deliberate; K3 must
   still name its shortfall rather than call it a crash.
5. Open, carried to step 3: the observed "10 reported, exit 1" is NOT explained by the read sources. With
   `-n 16` xdist's default cap is 64 restarts and every crash reports its item, so exhausting it should
   report at least 65 items; a collection error is exit 2. The mechanism stays unknown (D2); K3 does not
   depend on it.

## 8. Step 3: options refined, and the recommendation

### 8.1 The options after the sources

- **K0 status quo.** A partial side with GREEN items reads PASS (6.2) and a plain adopt takes it. Dropped.
- **K1 display.** The printed gate line carries the comparison's own status and both sides' collected
  (and, under K3, enumerated) counts. Dropped as a remedy alone (6.3), KEPT as a part of every remedy:
  0ba5bb7's UNGATED was hidden behind the mc gates' FAIL.
- **K2 the base commit's own earlier count, tolerance t.** No source supplies t (7, point 3); the census
  shows drift of +1 between builds of one commit (6.1); no reference exists for the first release's
  commit. Refined to **K2' ADVISORY**: record the base side's count beside the base release's stamped
  candidate count, and print the gap; never a verdict. It costs nothing and gives the adopting human a
  second, independent reading.
- **K3 the same-call witness.** Refined to **K3'**: in `run_compared`, before each side's run, the same
  side's `--collect-only -q` with the SAME argv and deselections (the pool's, plus the serial tail's
  enumeration), read as a set of distinct node ids; after the run, a side whose REPORTED distinct ids
  (`len(outcomes)`, already keyed by id) are fewer than its ENUMERATED ids reads **INCOMPLETE**, the
  comparison's existing word for a side that did not finish (CL-366's rule extended from "no result file"
  to "a result file short of its own enumeration"), with the shortfall's count and its first 20 ids. Both
  sides are witnessed: a short candidate today reads FAIL with every unreached item MISSING, which is a
  refusal for the wrong reason. An enumeration that itself fails (exit not 0) is recorded and the side
  reads INCOMPLETE (no witness, no comparison). A witness that over-reports (reported ids not in the
  enumeration, row 6's process variation) is NAMED and does not move the status: only a shortfall does.
- **K4 a ratio against the candidate.** Healthy ratios fell to 0.840 (6.1); no source supplies r. Dropped.

### 8.2 RECOMMENDATION: K3' + K1 + K2' (advisory)

K3' decides, K1 makes the decision visible on the line Hussain reads, K2' is a second reading that never
decides. **What it does that the check does not require:** it witnesses the CANDIDATE too, so a truncated
candidate reads INCOMPLETE rather than a FAIL listing thousands of false regressions; it records the
shortfall's ids, so the next partial side names where the run stopped (the evidence D2 lacked); and it
adds no tunable number.

What it does not do: it does not explain or prevent the truncation (D2 stays open), and `--interim`
still adopts an INCOMPLETE gate as today (ruled path, untouched). It does not change CL-422's rule (a
NEW item never moves the status) or CL-370's regression definition.

### 8.3 Break-test before adopting (addendum 411's seven items)

1. **Reused holdout.** 0ba5bb7 found the defect; step 4's gate must not be scored on it alone. Its worlds
   plant truncation at many points (from 0.07% to 99.9% of the suite), on either side, with and without a
   regression in the unreached part, and healthy worlds with id variation and +1 / -1 count drift.
2. **Hindsight labels.** The planted truth (truncated or not) is fixed by construction before the
   verdict is read; the gate never infers it from the outcome.
   *Dated note, 2026-12-24 (session A8):* round 1's gate BROKE this item: it labelled a world truncated from its cell's name, so `round(0.999 x 500) = 500` was scored truncated when nothing was unreported (section 10). Round 2 reads the truth from the world (amendment 9.1, 5f05c0f4); the item holds from round 2 on. Left as written above, corrected here.
3. **Small N per cell.** One real incident and nine real comparisons. The gate's verdict rests on planted
   worlds, at least 60 per cell (the count A4's R-CL1468-3 gate used, chosen a priori for comparability),
   reported per cell.
4. **Uncounted trials.** Five options (K0-K4) and three refinements (K2', K3', K1) counted here; the gate
   scores K0, K2 (t = 0, 1, 10), K3', K4 (r = 0.84, 0.90) side by side, all pre-registered.
5. **Cost differences.** K3' adds one collect-only pass per side: 38 s for 21,214 items (6.3), about 76 s
   per gate against base runs of 693 to 9,909 s. K1, K2': none.
6. **A settled ruling it re-opens.** CL-370 (R-CL244-12, ruled addendum 869) defines the comparison and
   CL-366's INCOMPLETE word. K3' extends INCOMPLETE's scope from "no result file" to "short of its own
   enumeration": an extension of a ruled rule's scope, which is why this goes to Hussain rather than being
   self-resolved. It re-opens no clause: the regression, FLAKY, UNSTABLE and blind-spot rules are unchanged.
7. **An existing module it duplicates.** `tools/capability_inventory.py --check` for "collect-only",
   "collect_only" and "partial run" matched nothing; "incomplete" matched modules for bar completeness,
   fees, ledger staging, the live lane and promotion, none of which reads a test side's completeness.
   `promotion.py`'s verdict judges failures against a carried list, not a base side, so it does not share
   this hole (read 2026-12-24, its `Verdict` and `accepted_problems`). No grep of the code found any
   `collect-only` call. K3' lives in `suite_compare`, the owner, and duplicates nothing.

Nothing broke that could not be made honest; K2 and K4 were dropped as deciders (no sourced number), K2'
kept advisory.

## 9. Step 4: pre-registration (committed alone, before the gate)

**Gate:** `scripts/mc_r_cl1186_1_partial_base.py`, committed ALONE after this section. It prints one JSON
object to stdout and writes nothing; the results commit saves that output under
`artifacts/mc_r_cl1186_1/`. Seeds: fixed 1186 and 20261224, plus one fresh 32-bit seed drawn from the OS
at run time and printed. Every number below is fixed before the gate exists.

**Same path.** Every policy reads the SAME synthetic world through the repo's own
`adaptive_apex.governance.suite_compare.compare` (no retries, no quarantine). The policies differ only in
the guard placed in front of that call:
- **K0** (today): `compare(base_reported, cand_reported)`.
- **K3'** (recommended): INCOMPLETE when either side's reported distinct ids are fewer than that side's
  enumerated ids; otherwise K0.
- **K2(t)**, t in {0, 1, 10}: INCOMPLETE when the base side's reported count is below the base commit's
  earlier recorded count minus t; otherwise K0.
- **K4(r)**, r in {0.84, 0.90}: INCOMPLETE when base reported / candidate reported is below r; otherwise K0.
A verdict of PASS is what a plain adopt takes (`tools/release.py` `cmd_adopt`); anything else refuses it.

**Worlds.** A suite of n items, n in {500, 5,000, 15,000} (chosen a priori to span a small module set to
our suite's order of magnitude: 21,214 at HEAD). At base every item is GREEN except a blind spot of 1%
(failed). The candidate is the base plus 10% NEW items (the census's healthy growth ran 3% to 20%,
section 6.1), all GREEN. A **regression** is one base-GREEN item that fails at the candidate. A
**truncated** side reports only a fraction f of its items, f in {0.0007, 0.01, 0.5, 0.9, 0.999}, plus a
cell where it reports all but ONE item; which items go unreported is drawn uniformly (xdist worksteal
order is not a prefix). The earlier recorded count (K2's reference) equals the base's true count.

Cells, 60 worlds each (chosen a priori, the count R-CL1468-3's gate used):
- T(side, f, reg): truncated side in {base, candidate}, each f above, regression in {none, in the
  reported part, in the unreported part}.
- H-clean: nothing truncated, no regression.
- H-reg: nothing truncated, one regression.
- H-drift-minus: healthy, but K2's reference reads ONE more than the base's true count (the +1 the census
  measured, 12,485 vs 12,484, in the direction that hurts).
- H-grow: healthy, candidate is the base plus 25% NEW items (base / candidate = 0.80, below the census's
  healthy low of 0.840, a release that adds many tests).
- H-ids: healthy, but 2% of a side's enumerated ids differ in spelling from its reported ids with equal
  counts (section 7 row 6: process variation in parametrised ids).

**Scored per policy and cell:**
- MISSED: worlds with a regression whose verdict is PASS.
- UNMEASURED: worlds with a truncated side whose verdict is PASS.
- REFUSED: healthy worlds (H-*) without a regression whose verdict is not PASS.
- In H-reg the right verdict is FAIL; in T cells with the regression in the REPORTED part on the candidate
  side, any non-PASS is right.

**Criteria (all on every seed):**
- **C1 (K3' green):** MISSED = 0 and UNMEASURED = 0 in every T cell; REFUSED = 0 in H-clean, H-drift-minus,
  H-grow and H-ids; H-reg reads FAIL in 60 of 60.
- **C2 (K0 plant red):** K0 UNMEASURED >= 55 of 60 in every T(base, f, none) cell with f >= 0.01, and
  K0 MISSED >= 55 of 60 in every T(base, f, regression-unreported) cell with f <= 0.5. (Expected: K0 reads
  PASS on any partial base with GREEN items; 0ba5bb7's own shape is the f = 0.0007 cell.)
- **C3 (K2 plants):** K2(0) REFUSED >= 55 of 60 in H-drift-minus; K2(10) UNMEASURED >= 55 of 60 in
  T(base, all-but-one, none) at every n.
- **C4 (K4 plants):** K4(0.84) and K4(0.90) REFUSED >= 55 of 60 in H-grow; K4(0.84) UNMEASURED >= 55 of 60
  in T(base, 0.999, none) and T(base, all-but-one, none).
- **C5 (recorded, not gating):** in T(candidate, f, none) cells, the share K0 reads FAIL and the mean count
  of its MISSING "regressions", against K3' reading INCOMPLETE.

**Prediction:** C1-C4 hold on all three seeds; K0's UNMEASURED is 60 of 60 in every truncated-base cell; K3'
is the only policy with zero in all four scored counts.

**What the gate cannot show, stated in advance.** It scores the decision rule on synthetic worlds. It
does not show that a real side's `--collect-only` enumeration equals what its run would report when the run
finishes: that rests on section 6.4's plant and section 7 rows 4 to 6. It is owed again at BUILD on the real
suite, once, if Hussain rules K3': enumeration against a real run's JUnit at the build commit, both counts
recorded. A mismatch there stops the build.

### 9.1 Pre-registration amendment, round 2 (committed alone, before the round-2 gate)

Round 1 (section 10) failed on two GATE defects. Both are fixed here, in the worlds only. **C1 to C5, the
policies, the cells, the seeds and the 60 worlds per cell are unchanged, word for word.**

- **A truncated side reports between 1 and its size minus 1 items:** `keep = min(size - 1, max(1,
  floor(f x size)))`. Round 1 used `round(f x size)`, which gave 500 of 500 at f = 0.999 and 0 of 500 at
  f = 0.0007. Section 9 says a truncated side "reports only a fraction f of its items". A side that
  reports all its items is not truncated, and a side that reports none is the existing NONE path, which
  `compare` already refuses (`"nothing selected at base: nothing measured, never PASS"`). At n = 500 the
  f = 0.0007 cell now reports 1 item. That is the nearest a 500-item suite comes to 0ba5bb7's 10 of
  14,871.
- **The truth is read from the world, never from the cell:** a world counts as truncated when at least one
  of a side's items is unreported, and as carrying a regression when its plant was applied.

Seeds: the fixed 1186 and 20261224, plus one NEW fresh seed drawn at run time. Round 1's fresh seed is
not reused. The round-2 gate is the round-1 gate with exactly these two edits, committed alone after
this section. Its record goes to `artifacts/mc_r_cl1186_1/round2_<gate commit>.json`.

**Prediction (round 2):** C1 to C4 hold on all three seeds. K3' has zero in all four scored counts. K0's
UNMEASURED is 60 of 60 in every truncated-base cell.

## 10. Step 4: results, round 1 (gate b692eb52 against the pre-registration ad77b7f0)

`py -3.14 scripts/mc_r_cl1186_1_partial_base.py`, seeds 1186, 20261224 and fresh 1744084481; record
`artifacts/mc_r_cl1186_1/round1_b692eb52.json`. **Verdict: RED** on all three seeds: C3 and C4 hold, and
C1 and C2 each fail in exactly ONE cell, the same cell on every seed. Every other cell meets its criteria.

- **C1 fails in T(base, 0.999, none) at n = 500:** K3' reads PASS in 60 of 60 worlds, which are scored as
  UNMEASURED. The cause is a defect in the gate, not in K3'. `round(0.999 x 500)` is 500, so no item was
  left unreported, and the world was scored as truncated only because its CELL said so. The truth label
  came from the cell's name, not from the world: the HINDSIGHT-LABEL item of section 8.3, broken in the
  gate itself. K3' read those sides as complete because they were.
- **C2 fails in T(base, 0.0007, unreported) at n = 500:** K0 MISSED is 0 of 60. `round(0.0007 x 500)` is 0,
  so the base reported nothing, and `compare`'s own empty-base guard reads NONE, never PASS. The
  plant's expected value was wrong for a base with no items. K0 does not see the regression there either;
  it refuses for a different reason.

Neither failure touches a cell where a side was really truncated. Across those cells, K3' has MISSED = 0
and UNMEASURED = 0 on every seed, and K0 reads PASS on every partial base that had GREEN items. Round 1 is
recorded RED as run. It is not re-scored, and its criteria are not edited. Round 2 (section 9.1) amends
the pre-registration in its own commit, before the corrected gate exists.

## 11. Step 4: results, round 2 (gate 3525e28e against the pre-registration ad77b7f0 as amended by 5f05c0f4)

`py -3.14 scripts/mc_r_cl1186_1_partial_base.py`, seeds 1186, 20261224 and the new fresh seed 3037748383;
record `artifacts/mc_r_cl1186_1/round2_3525e28e.json`. **Verdict: GREEN.** C1, C2, C3 and C4 hold on all
three seeds, as predicted in 9.1.

Totals over every cell, seed 1186 (7,346 worlds; the other two seeds are within 9 on every count; worlds
whose plant had no item to act on are skipped, as section 9 specified):

| policy | MISSED | UNMEASURED | REFUSED (healthy) |
|---|---|---|---|
| K0 (today) | 1,076 | 2,173 | 0 |
| **K3'** | **0** | **0** | **0** |
| K2(0) | 0 | 17 | 180 |
| K2(1) | 236 | 493 | 0 |
| K2(10) | 296 | 613 | 0 |
| K4(0.84) | 356 | 733 | 180 |
| K4(0.90) | 356 | 733 | 180 |

- K3' is the only policy with no error of any kind. It has zero in all three counts on every seed.
- K0 reads PASS on a partial base in 60 of 60 worlds in every truncated-base cell (C2). This includes
  f = 0.0007, the nearest cell to 0ba5bb7. It misses the regression in every world whose regressed item
  the base never reported, but for 2: on seed 20261224, at n = 500 and f = 0.0007, 58 of 60 worlds are
  MISSED. Those cells' bases reported a single item, so where that item was a failing one K0 cannot read
  PASS. This is not a cause measured in the record; the record holds only the count.
- K2(0)'s 180 refusals are H-drift-minus (3 x 60): a reference one count high refuses every healthy base.
  Its 17 UNMEASURED are truncated candidates, which a base-only rule cannot see.
- Raising t to 1 or 10 removes the refusals and lets short bases through (C3).
- K4 refuses every release that grew 25% (H-grow) and passes a base at 0.999 or all-but-one (C4).
- **C5 (recorded, not gating), n = 15,000, a truncated candidate with no regression:** K0 reads FAIL in
  60 of 60 worlds at every f from 0.0007 to 0.999. The mean count of its MISSING "regressions" runs from
  14,840.3 at f = 0.0007 down to 15.3 at f = 0.999. These are refusals for a false reason: a list of
  regressions that never happened.
- In the all-but-one cell, K0 reads FAIL in 54 of 60. In the other 6 worlds the one unreported item was a
  NEW test, so K0 read PASS (UNMEASURED). K3' reads all 60 INCOMPLETE.

**Simulation leg:** scripts/mc_r_cl1186_1_partial_base.py (R24 literal; plants K0, K2(0), K2(10), K4; green
K3'; same path through `suite_compare.compare`; fixed and fresh seeds). It shows the decision rule only. The
equality of a real side's enumeration with its finished report rests on 6.4 and section 7 rows 4 to 6, and
is owed again at build (9, last paragraph).

## 12. Reconciliation (code, vault, research) and triangulation

- **Code (what runs):** `compare` guards only an empty base. A partial base with GREEN items reads PASS
  (6.2), and a plain adopt takes PASS.
- **Vault and ledger (what was ruled):** CL-370 (R-CL244-12) and CL-366 say a side with no result file
  measures nothing and reads INCOMPLETE. The cause is an UNBUILT INTENT: the rule's purpose (a side that
  did not finish measures nothing) was written for the one case seen then.
- **Research (what is known):** pytest's exit code and the JUnit count do not record completeness. xdist
  reports a crashed item, but nothing reports the items it never ran. Bazel keeps "not run" as a status of
  its own and detects it positively. No source supplies a tolerance or a ratio.

**Agreement:** the three legs AGREE that a side which did not run what it collected has measured nothing.
They also agree that the only sourced detector is the side's own enumeration in the same call. The census
(base equal to its commit's own count in every healthy build), the plant (51 collected, 13 reported,
exit 1) and the gate (K3' zero errors in 7,346 worlds a seed) point the same way. They DISAGREE on one point,
kept open: the read sources do not explain 0ba5bb7's "10 reported, exit 1". xdist's default cap of 64
restarts should report at least 65 items. K3' does not depend on that cause, and the build owes a
real-suite check of the enumeration's equality before it lands.

## 13. The ask, as it goes to Hussain through amos-assistant

- **R-CL1186-1:** Should the release gate's suite comparison read **INCOMPLETE** (refusing a plain adopt,
  as today's INCOMPLETE does) whenever either side reported fewer tests than it collected in the same call,
  naming the shortfall? The gate line would also show the comparison's own status and both sides' counts,
  with the base commit's earlier count printed beside it but never deciding. **Recommendation K3' + K1 +
  K2' (advisory): yes.** Basis: CL-366's "no result file" rule extended to "short of its own enumeration"
  (12), the census (6.1), the plant (6.4), the sources (7), and the gate GREEN in round 2 (11). It adds no
  tunable number and about 76 s a gate. `--interim` is untouched.

*Dated note, 2026-12-24 (session A8):* `tools/refetch_check.py` read all nine A rows of section 7 SUMMARY-ONLY (its fetcher summarises; record `R-CL1186-1-partial-base-four-steps.refetch.json`). The four code rows' quotes were then checked against the INSTALLED source, pytest 9.0.3 and pytest-xdist 3.8.0: every quoted line is present, and master's `_report_tests_not_run` is absent, as section 7 states (`research/data/R-CL1186/installed_source_quotes.txt`). `tools/verify_claims.py`: 0 WRONG, 20 VERIFIED, 20 UNVERIFIABLE, 2 LEAD (record `R-CL1186-1-partial-base-four-steps.verify.json`).
